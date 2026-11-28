"""Assemble a single A4 print pack from editable sections and original sources."""

from dataclasses import dataclass
from io import BytesIO
from itertools import groupby
import json
from math import ceil
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from PIL import Image, ImageChops
from pypdf import PdfReader, PdfWriter
from pypdf.annotations import Link
from reportlab.lib.colors import HexColor, linearlyInterpolatedColor, white
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

from pdf_powerpoint import native_pdf, print_slide_pdf

WIDTH, HEIGHT = A4
LEFT, RIGHT = 17 * mm, WIDTH - 16 * mm
INK = HexColor("#181c22")
MUTED = HexColor("#41464e")
DIVIDER_COLOR = HexColor("#9CACB6")
DIVIDER_WEIGHT = 0.5
BODY_FRAME = (9 * mm, 17 * mm, RIGHT, HEIGHT - 21 * mm)
TRIMMED_BODY_FRAME = (7 * mm, 16 * mm, WIDTH - 15 * mm, HEIGHT - 17 * mm)
PRESENTATIONS = {".ppt", ".pptx"}
INDEX_COLORS = ("#27607f", "#7c3e72", "#176d61", "#8b4c1f")
INDEX_ROWS_PER_PAGE = 21


def _grid_frames(columns, rows, *, trimmed=False):
    left, bottom, right, top = TRIMMED_BODY_FRAME if trimmed else BODY_FRAME
    gap = (3 if trimmed else 5) * mm
    width = (right - left - (columns - 1) * gap) / columns
    height = (top - bottom) / rows
    caption_space = (3.5 if trimmed else 4) * mm
    top_space = (1 if trimmed else 2) * mm
    return tuple(
        (x, y + caption_space, x + width, y + height - top_space)
        for y in (top - (row + 1) * height for row in range(rows))
        for x in (left + column * (width + gap) for column in range(columns))
    )


@dataclass(frozen=True)
class Topic:
    title: str
    cue: str
    references: tuple


def _index_sheets(path):
    groups = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        if line.startswith("# "):
            groups.append((line[2:], []))
            continue
        try:
            title, cue, sources = (field.strip() for field in line.split("|"))
            references = []
            for source in sources.split(","):
                key, pages = source.split(":")
                first, _, last = pages.partition("-")
                start, end = int(first), int(last or first)
                if end < start:
                    raise ValueError(f"倒序页码 {pages}")
                references.append((key, start, end))
            if not title or not cue or not 1 <= len(references) <= 3:
                raise ValueError("每条需要标题、检索词与一至三个去处")
            groups[-1][1].append(Topic(title, cue, tuple(references)))
        except (ValueError, IndexError) as error:
            raise ValueError(f"{path.name}:{number}: {error}") from error
    if not groups or any(not topics for _, topics in groups):
        raise ValueError(f"{path.name}: 索引缺少条目")
    return [
        (title, group, start // INDEX_ROWS_PER_PAGE, topics[start:start + INDEX_ROWS_PER_PAGE])
        for group, (title, topics) in enumerate(groups)
        for start in range(0, len(topics), INDEX_ROWS_PER_PAGE)
    ]


@dataclass(frozen=True)
class Section:
    source: Path
    title: str
    start: int  # zero-based page in the combined PDF
    count: int
    bookmarks: list
    originals: tuple = ()
    frames: tuple = (BODY_FRAME,)
    printed_pages: tuple[int, ...] = ()

    @property
    def per_sheet(self):
        return len(self.frames)

    def page(self, local_page):
        if self.printed_pages:
            if local_page not in self.printed_pages:
                raise ValueError(f"{self.source.name}: 未选印原书第 {local_page} 页")
            return self.start + self.printed_pages.index(local_page) // self.per_sheet
        end = len(self.originals) if self.originals else self.count
        if not 1 <= local_page <= end:
            raise ValueError(f"{self.source.name}: 没有第 {local_page} 页")
        return self.start + (local_page - 1) // self.per_sheet


def _trim_white_margins(source, pages, staging, *, scan_edges=None):
    renderer = shutil.which("pdftoppm")
    if not renderer:
        raise SystemExit("检测 PDF 白边需要 Poppler 的 pdftoppm 命令。")
    padding = 1.5 * mm
    dpi = 160
    with TemporaryDirectory(dir=staging) as directory:
        output = Path(directory) / "page"
        subprocess.run(
            [renderer, "-cropbox", "-hide-annotations", "-r", str(dpi), "-png", str(source), str(output)],
            check=True,
        )
        images = sorted(output.parent.glob("page-*.png"), key=lambda file: int(file.stem.split("-")[-1]))
        for page, image_path in zip(pages, images, strict=True):
            if page.rotation % 360:
                page.transfer_rotation_to_content()
            with Image.open(image_path) as image:
                width, height = image.size
                mask = ImageChops.invert(image.convert("RGB"))
                if scan_edges:
                    # Exclude scanner marks in the verified blank border before finding the ink.
                    l, b, r, t = (round(edge / 25.4 * dpi) for edge in scan_edges)
                    mask = mask.crop((l, t, width - r, height - b))
                else:
                    l, t = 0, 0
                bounds = mask.getbbox()
            if bounds is None:
                continue
            x0, y0, x1, y1 = bounds
            box = page.cropbox
            left, bottom, right, top = map(float, box)
            x_scale, y_scale = (right - left) / width, (top - bottom) / height
            # Measure the visible ink with Poppler, then crop the original PDF in points.
            box.lower_left = (
                max(left, left + (x0 + l) * x_scale - padding),
                max(bottom, top - (y1 + t) * y_scale - padding),
            )
            box.upper_right = (
                min(right, left + (x1 + l) * x_scale + padding),
                min(top, top - (y0 + t) * y_scale + padding),
            )


def prepare(manifest, staging):
    course = manifest.parent.parent
    config = json.loads(manifest.read_text(encoding="utf-8"))
    sheets = _index_sheets(manifest.parent / config["topic_index"])
    sources = [course / entry["file"] for group in config["groups"] for entry in group["sections"]]
    for source in sources:
        if not source.is_file():
            name = source.relative_to(course)
            raise SystemExit(f"缺少打印原件 {name}。下载入口见 {course.name}/references/来源.md。")
    sections = {}
    page = 2 + len(sheets)
    for group in config["groups"]:
        for entry in group["sections"]:
            source = course / entry["file"]
            originals = ()
            frames = (BODY_FRAME,)
            printed_pages = ()
            slides = source.suffix.lower() in PRESENTATIONS
            if source.suffix == ".xml":
                count = len(ET.parse(source).getroot().findall("page"))
            elif source.suffix == ".txt":
                count = 1
            elif source.suffix == ".pdf" or slides:
                pdf_path = native_pdf(source, entry["slide_count"]) if slides else source
                white_master = entry.get("print_white", False)
                extra_margins = entry.get("extra_slide_margins")
                if white_master or extra_margins:
                    print_source = staging / f"{entry['id']}-print.pdf"
                    print_slide_pdf(pdf_path, print_source, white_master=white_master, extra_margins=extra_margins)
                    pdf_path = print_source
                pdf = PdfReader(pdf_path)
                trimmed = group.get("trim_white_margins", False)
                if ranges := entry.get("printed_pages"):
                    labels = pdf.page_labels
                    printed_pages = tuple(n for first, last in ranges for n in range(first, last + 1))
                    if printed_pages != tuple(sorted(set(printed_pages))):
                        raise ValueError(f"{source.name}: 选印页码须按顺序且不可重复")
                    selected = [str(n) for n in printed_pages]
                    missing = [n for n in selected if labels.count(n) != 1]
                    if missing:
                        raise ValueError(f"{source.name}: 找不到唯一的原书页码 {', '.join(missing)}")
                    originals = tuple(pdf.pages[labels.index(n)] for n in selected)
                    if trimmed:
                        # Rasterize only the selected pages. Placement still uses the original PDF pages.
                        selection = PdfWriter()
                        for original in originals:
                            selection.add_page(original, excluded_keys=["/Annots"])
                        pdf_path = staging / f"{entry['id']}-selected.pdf"
                        selection.write(pdf_path)
                else:
                    originals = tuple(pdf.pages)
                if trimmed:
                    _trim_white_margins(pdf_path, originals, staging, scan_edges=entry.get("scan_edge_mm"))
                grid = group.get("page_grid")
                if grid:
                    frames = _grid_frames(*grid, trimmed=trimmed)
                if slides:
                    expected = entry["slide_count"]
                    if len(originals) != expected:
                        raise ValueError(f"{source.name}: 源稿有 {expected} 张，PowerPoint 导出 {len(originals)} 张")
                count = ceil(len(originals) / len(frames))
            else:
                raise ValueError(f"不支持的打印源文件 {source.name}")
            if not count or entry["id"] in sections:
                raise ValueError(f"空分册或重复分册 {entry['id']}")
            sections[entry["id"]] = Section(source, entry["title"], page, count,
                                            entry.get("bookmarks", []), originals, frames, printed_pages)
            page += count
    return config, sheets, sections, page


def _text(canvas, x, y, value, size=11, *, color=INK, bold=False, right=False):
    canvas.setFillColor(color)
    canvas.setFont("Handbook-Bold" if bold else "Handbook", size)
    draw = canvas.drawRightString if right else canvas.drawString
    draw(x, y, value)


def _tint(color, proportion):
    return linearlyInterpolatedColor(white, color, 0, 1, proportion)


def _header(canvas):
    _text(canvas, LEFT, HEIGHT - 39, "组合数学", 9, color=MUTED)


def _footer(canvas, number, total):
    _text(canvas, WIDTH - 8 * mm, 32, f"{number} / {total}", 9, color=MUTED, right=True)


def _draw_tab(canvas, number, label, y, color):
    x, width, height = WIDTH - 13.5 * mm, 7.5 * mm, 20 + 10.5 * len(label)
    canvas.setFillColor(_tint(color, 0.12))
    canvas.setStrokeColor(color)
    canvas.setLineWidth(0.5)
    canvas.roundRect(x, y - height, width, height, 3, fill=1)
    canvas.setFillColor(color)
    canvas.rect(x + width - 3.2, y - height, 3.2, height, stroke=0, fill=1)
    canvas.setFont("Handbook-Bold", 8.5)
    canvas.drawCentredString(x + 9.5, y - 10, f"{number:02}")
    for i, char in enumerate(label):
        canvas.drawCentredString(x + 9.5, y - 22 - i * 10.5, char)


def _group_sections(group, sections):
    return [sections[entry["id"]] for entry in group["sections"]]


def _page_range(first, last):
    return str(first) if first == last else f"{first}–{last}"


def _printed_ranges(numbers):
    spans = []
    for _, group in groupby(enumerate(numbers), key=lambda item: item[1] - item[0]):
        run = [number for _, number in group]
        spans.append(_page_range(run[0], run[-1]))
    return "、".join(spans)


def _index_groups(sheets):
    starts = [(title, index) for index, (title, _, part, _) in enumerate(sheets, 2) if part == 0]
    ends = [start - 1 for _, start in starts[1:]] + [len(sheets) + 1]
    return [(title, start, end) for (title, start), end in zip(starts, ends, strict=True)]


def _index_text(canvas, x, y, text, width, size, *, color=INK, bold=False):
    font = "Handbook-Bold" if bold else "Handbook"
    if stringWidth(text, font, size) > width:
        raise ValueError(f"索引栏放不下 {text}")
    _text(canvas, x, y, text, size, color=color, bold=bold)


def _navigation_title(canvas, title, color, subtitle):
    _header(canvas)
    canvas.setStrokeColor(color)
    canvas.setLineWidth(1.2)
    canvas.line(LEFT, HEIGHT - 49, RIGHT, HEIGHT - 49)
    _text(canvas, LEFT, HEIGHT - 86, title, 24, color=color, bold=True)
    _text(canvas, LEFT, HEIGHT - 108, subtitle, 9.5, color=MUTED)


def _draw_contents(canvas, config, sheets, sections):
    color = HexColor(INDEX_COLORS[0])
    _navigation_title(canvas, "目录", color, "以页脚连续页码查找。缩印从左到右、从上到下阅读，每面下方标原书页码或原稿序号。")
    links = []
    index_groups = _index_groups(sheets)
    _text(canvas, LEFT, HEIGHT - 137, "索引", 12, color=color, bold=True)
    _text(canvas, RIGHT, HEIGHT - 137, "考点树 · 第 2 页", 10, color=HexColor("#894054"), bold=True, right=True)
    links.append(((RIGHT - 100, HEIGHT - 142, RIGHT, HEIGHT - 122), 1))
    cell = (RIGHT - LEFT - 18) / 2
    for i, (title, start, end) in enumerate(index_groups):
        x = LEFT + (i % 2) * (cell + 18)
        y = HEIGHT - 158 - 18 * (i // 2)
        shade = HexColor(INDEX_COLORS[i % len(INDEX_COLORS)])
        _index_text(canvas, x, y, title, cell - 52, 9.5)
        _text(canvas, x + cell, y, _page_range(start + 1, end + 1), 9.5, color=shade, bold=True, right=True)
        links.append(((x, y - 4, x + cell, y + 12), start))

    y = HEIGHT - 168 - 18 * ((len(index_groups) + 1) // 2)
    for number, group in enumerate(config["groups"], 1):
        entries = _group_sections(group, sections)
        first, last = entries[0], entries[-1]
        color = HexColor(group["color"])
        canvas.setFillColor(_tint(color, 0.09))
        canvas.roundRect(LEFT, y - 5, RIGHT - LEFT, 21, 2, stroke=0, fill=1)
        _text(canvas, LEFT + 8, y + 1, f"{number:02}  {group['title']}", 10.5, color=color, bold=True)
        _text(canvas, RIGHT - 8, y + 1, _page_range(first.start + 1, last.start + last.count),
              10, color=color, bold=True, right=True)
        links.append(((LEFT, y - 5, RIGHT, y + 16), first.start))
        y -= 23
        if len(entries) > 1:
            for entry in entries:
                _index_text(canvas, LEFT + 22, y, entry.title, RIGHT - LEFT - 90, 9.5)
                _text(canvas, RIGHT - 8, y, _page_range(entry.start + 1, entry.start + entry.count),
                      9, color=MUTED, right=True)
                links.append(((LEFT, y - 3, RIGHT, y + 11), entry.start))
                y -= 15
            y -= 8
    if y < 51:
        raise ValueError("目录空间不足")
    return links


def _draw_topic_tree(canvas, sheets, sections):
    rose = HexColor("#894054")
    teal = HexColor(INDEX_COLORS[0])
    _navigation_title(canvas, "考点树", rose, "上半页查纪要点名的重点，下半页按 PPT 章节进入分章索引。")
    _text(canvas, RIGHT, HEIGHT - 83, "目录 · 第 1 页", 9, color=rose, right=True)
    links = [((RIGHT - 75, HEIGHT - 87, RIGHT, HEIGHT - 71), 0)]
    _draw_tab(canvas, 0, "索引", HEIGHT - 18 * mm, teal)
    spine, x = LEFT + 9, LEFT + 24
    canvas.setFillColor(_tint(rose, .055))
    canvas.roundRect(LEFT, 389, RIGHT - LEFT, 308, 6, stroke=0, fill=1)
    _text(canvas, x, 673, "11 月 24 日纪要点名", 15, color=rose, bold=True)
    _text(canvas, x, 651, "纪要预计这组内容至少涉及 3 道相关题。", 10, color=rose)
    branches = (
        ("有限制排列、错排", "绝对限制（对象与位置）、相对限制（相邻或顺序）、固定点", ((19, 30), (59, 64))),
        ("棋盘的表示与多项式", "文字约束 → 关联矩阵 → 互不冲突的禁格", ((36, 44),)),
        ("棋盘化简", "选格与删格 → (6.2)、(6.3)，行列独立分块 → (6.4)", ((48, 48), (49, 49), (53, 53))),
        ("应用 · 夫妻围坐", "排定一组 → 间隙编号 → 圈出配偶相邻的禁格", ((65, 66),)),
    )
    ppt = sections["ppt-3"]
    canvas.setStrokeColor(_tint(rose, .55))
    canvas.setLineWidth(.85)
    canvas.line(spine, 497, spine, 630)
    for i, (title, detail, slides) in enumerate(branches):
        y = 626 - i * 44
        canvas.line(spine, y + 4, x - 5, y + 4)
        _text(canvas, x, y, title, 12, color=rose, bold=True)
        _text(canvas, x, y - 18, detail, 9.8)
        caption = "、".join(_page_range(first, last) for first, last in slides)
        _text(canvas, RIGHT - 11, y, f"PPT 3 原 {caption} 张", 9, color=rose, right=True)
        spans = tuple(dict.fromkeys((ppt.page(first), ppt.page(last)) for first, last in slides))
        for n, (start, end) in enumerate(spans):
            px = RIGHT - 11 - 67 * (len(spans) - n - 1)
            _text(canvas, px, y - 18, f"第 {_page_range(start + 1, end + 1)} 页", 9, color=rose, right=True)
            links.append(((px - 60, y - 21, px, y - 6), start))
    _text(canvas, x, 441, "纪要第 2–4 页原称「节」，暂按 PPT 公式编号对照。第 24、26、38、63 张另有同号例题。", 9, color=MUTED)
    _text(canvas, x, 424, "纪要转写为「带进位」，课件对应主题写作「禁位排列」。", 9, color=MUTED)
    b = sections["worked-b"].start
    _text(canvas, x, 405, f"纪要重点预测题 · 第 {b + 1} 页", 9, color=rose)
    links.append(((x, 398, x + 156, 416), b))
    _text(canvas, x, 358, "课件复习导航", 15, color=teal, bold=True)
    groups = _index_groups(sheets)[2:]
    chapters = ("基本计数与模型", "母函数与递推", "容斥与禁位", "鸽巢与 Ramsey")
    if len(groups) != 2 * len(chapters):
        raise ValueError("考点树应对应八组分章细目")
    canvas.setStrokeColor(_tint(teal, .5))
    canvas.line(spine, 123, spine, 337)
    for i, chapter in enumerate(chapters):
        y = 333 - i * 61
        canvas.line(spine, y + 4, x - 5, y + 4)
        _text(canvas, x, y, f"PPT {i + 1} · {chapter}", 11.5, color=teal, bold=True)
        for row, (title, start, end) in enumerate(groups[2 * i:2 * i + 2]):
            yy = y - 17 - row * 15
            _text(canvas, x + 14, yy, title, 9.7)
            _text(canvas, RIGHT - 10, yy, _page_range(start + 1, end + 1), 10, color=teal, bold=True, right=True)
            links.append(((x + 10, yy - 3, RIGHT, yy + 11), start))
    _text(canvas, LEFT, 81, "纪要预计全卷约 10 题、100 分。今年是否安排小学数学题待确认。", 9.3, color=MUTED)
    return links


def _draw_topic_sheet(canvas, sheet, sections, labels, section_colors):
    title, group, part, topics = sheet
    color = HexColor(INDEX_COLORS[group % len(INDEX_COLORS)])
    heading = f"{title}（续）" if part else title
    _navigation_title(canvas, heading, color, "右侧为总册页码。「书」是教材印刷页，「原」是课件张号或讲义、样章的原 PDF 页序。")
    _text(canvas, RIGHT, HEIGHT - 83, "目录 · 第 1 页", 9, color=color, right=True)
    _draw_tab(canvas, 0, "索引", HEIGHT - 18 * mm, HexColor(INDEX_COLORS[0]))
    links = [((RIGHT - 73, HEIGHT - 86, RIGHT, HEIGHT - 72), 0)]

    left_width = 221
    link_width = (RIGHT - LEFT - left_width) / 3
    y = HEIGHT - 126
    for i, topic in enumerate(topics):
        base = y - 31 * i
        if i % 2 == 0:
            canvas.setFillColor(_tint(color, 0.058))
            canvas.rect(LEFT, base - 30, RIGHT - LEFT, 31, stroke=0, fill=1)
        _index_text(canvas, LEFT + 7, base - 11, topic.title, left_width - 16, 10.2, bold=True)
        _index_text(canvas, LEFT + 7, base - 24, topic.cue, left_width - 16, 8.6, color=MUTED)
        for column, (key, first, last) in enumerate(topic.references):
            section = sections[key]
            start, end = section.page(first), section.page(last)
            x = LEFT + left_width + column * link_width
            caption = labels[key]
            if section.printed_pages:
                if any(number not in section.printed_pages for number in range(first, last + 1)):
                    raise ValueError(f"{topic.title}: 原书页码范围含未选印页 {first}–{last}")
                caption += f" · 书 {_page_range(first, last)}"
            elif section.per_sheet > 1:
                caption += f" · 原 {_page_range(first, last)}"
            _index_text(canvas, x, base - 11, caption, link_width - 2, 8.0, color=MUTED)
            _index_text(canvas, x, base - 24, f"{_page_range(start + 1, end + 1)} 页",
                        link_width - 2, 9.5, color=section_colors[key], bold=True)
            links.append(((x - 2, base - 27, x + link_width - 2, base), start))
    return links


def _front_pages(config, sheets, sections, total):
    section_colors = {
        entry["id"]: HexColor(group["color"])
        for group in config["groups"]
        for entry in group["sections"]
    }
    buffer = BytesIO()
    canvas = Canvas(buffer, pagesize=A4, invariant=True)
    links = [_draw_contents(canvas, config, sheets, sections)]
    _footer(canvas, 1, total)
    canvas.showPage()
    links.append(_draw_topic_tree(canvas, sheets, sections))
    _footer(canvas, 2, total)
    canvas.showPage()
    for index, sheet in enumerate(sheets, 3):
        links.append(_draw_topic_sheet(canvas, sheet, sections, config["index_labels"], section_colors))
        _footer(canvas, index, total)
        canvas.showPage()
    canvas.save()
    return PdfReader(buffer).pages, links


def _fit_frame(box, frame):
    left, bottom, right, top = frame
    width, height = float(box.width), float(box.height)
    scale = min((right - left) / width, (top - bottom) / height)
    return scale, (left + right - width * scale) / 2, (bottom + top - height * scale) / 2


def _place_original(target, original, frame):
    if original.rotation % 360:
        original.transfer_rotation_to_content()
    box = original.cropbox
    scale, left, bottom = _fit_frame(box, frame)
    x = left - float(box.left) * scale
    y = bottom - float(box.bottom) * scale
    # Source annotations use the original document's destinations.
    original.pop("/Annots", None)
    target.merge_transformed_page(original, (scale, 0, 0, scale, x, y))


def _append_section(writer, section, temporary, render):
    if section.source.suffix == ".xml":
        part = temporary / f"section-{section.start}.pdf"
        render(section.source, part, page_offset=section.start)
        reader = PdfReader(part)
        bookmarks = [(reader.get_destination_page_number(item) + 1, item.title) for item in reader.outline]
        writer.append(reader, import_outline=False)
        return bookmarks

    if section.originals:
        for first in range(0, len(section.originals), section.per_sheet):
            target = writer.add_blank_page(WIDTH, HEIGHT)
            for original, frame in zip(section.originals[first:first + section.per_sheet], section.frames):
                _place_original(target, original, frame)
    else:
        buffer = BytesIO()
        canvas = Canvas(buffer, pagesize=A4, invariant=True)
        _text(canvas, LEFT, HEIGHT - 91, section.title, 17, bold=True)
        _text(canvas, LEFT, HEIGHT - 114, "授课教师发布文本 · 原始公式与符号照录", 10, color=MUTED)
        text = canvas.beginText(LEFT, HEIGHT - 150)
        text.setFont("Courier", 10)
        text.setLeading(16)
        text.textLines(section.source.read_text(encoding="utf-8"))
        canvas.drawText(text)
        canvas.save()
        writer.add_page(PdfReader(buffer).pages[0])
    return section.bookmarks


def _draw_grid_dividers(canvas, frames, columns, *, trimmed):
    left, bottom, right, top = TRIMMED_BODY_FRAME if trimmed else BODY_FRAME
    canvas.saveState()
    canvas.setStrokeColor(DIVIDER_COLOR)
    canvas.setLineWidth(DIVIDER_WEIGHT)
    for column in range(1, columns):
        center = (frames[column - 1][2] + frames[column][0]) / 2
        canvas.line(center, bottom + 0.6 * mm, center, top - 0.65 * mm)
    for _, _, _, content_top in frames[columns::columns]:
        y = content_top + 0.88 * mm
        canvas.line(left - 0.45 * mm, y, right + 0.45 * mm, y)
    canvas.restoreState()


def _add_navigation(writer, config, sections, total, front_count):
    buffer = BytesIO()
    canvas = Canvas(buffer, pagesize=A4, invariant=True)
    for number, group in enumerate(config["groups"], start=1):
        color = HexColor(group["color"])
        label = group["label"]
        y = HEIGHT - (35 + 26 * (number - 1)) * mm
        for section in _group_sections(group, sections):
            slides = section.source.suffix.lower() in PRESENTATIONS
            for page in range(section.start, section.start + section.count):
                if section.source.suffix != ".xml":
                    _header(canvas)
                    source_label = section.title
                    if section.per_sheet > 1:
                        first = (page - section.start) * section.per_sheet + 1
                        last = min(first + section.per_sheet - 1, len(section.originals))
                        if section.printed_pages:
                            numbers = section.printed_pages[first - 1:last]
                            source_label += f" · 印刷页 {_printed_ranges(numbers)}"
                        else:
                            numbers = range(first, last + 1)
                            unit = "张" if slides else "页"
                            source_label += f" · 原稿第 {_page_range(first, last)} {unit}"
                        canvas.setFillColor(MUTED)
                        canvas.setFont("Handbook", 7.8)
                        for ordinal, source_number, frame in zip(range(first, last + 1), numbers, section.frames):
                            box = section.originals[ordinal - 1].cropbox
                            scale, left, bottom = _fit_frame(box, frame)
                            canvas.drawCentredString(left + float(box.width) * scale / 2, bottom - 9, f"{source_number:02}")
                    _text(canvas, LEFT, 32, source_label, 8, color=MUTED)
                if section.per_sheet > 1:
                    _draw_grid_dividers(canvas, section.frames, group["page_grid"][0],
                                        trimmed=group.get("trim_white_margins", False))
                _footer(canvas, page + 1, total)
                _draw_tab(canvas, number, label, y, color)
                canvas.showPage()
    canvas.save()
    for page, overlay in zip(writer.pages[front_count:], PdfReader(buffer).pages, strict=True):
        page.merge_page(overlay)


def build_print_pack(manifest, output, render):
    config, sheets, sections, total = prepare(manifest, output.parent)
    writer = PdfWriter()
    front, links = _front_pages(config, sheets, sections, total)
    for page in front:
        writer.add_page(page)
    writer.add_outline_item(title="目录", page_number=0)
    writer.add_outline_item(title="考点树", page_number=1)
    index_outline = writer.add_outline_item(title="索引", page_number=2)
    for title, start, _ in _index_groups(sheets):
        writer.add_outline_item(title=title, page_number=start, parent=index_outline)
    bookmarks = {
        section.start: _append_section(writer, section, output.parent, render)
        for section in sections.values()
    }
    for group in config["groups"]:
        entries = _group_sections(group, sections)
        parent = writer.add_outline_item(title=group["title"], page_number=entries[0].start)
        for section in entries:
            heading = parent
            if len(entries) > 1:
                heading = writer.add_outline_item(title=section.title, page_number=section.start, parent=parent)
            for local_page, label in bookmarks[section.start]:
                writer.add_outline_item(title=label, page_number=section.page(local_page), parent=heading)
    _add_navigation(writer, config, sections, total, len(front))
    for page, annotations in enumerate(links):
        for rect, index in annotations:
            writer.add_annotation(page, Link(rect=rect, target_page_index=index))
    writer.add_metadata({"/Title": "组合数学", "/Subject": "A4 合订打印版"})
    writer.write(output)
    pdf = PdfReader(output)
    if len(pdf.pages) != total:
        raise ValueError("总册页数有误")
    if any(abs(float(page.mediabox.width) - WIDTH) > 0.01 or
           abs(float(page.mediabox.height) - HEIGHT) > 0.01 for page in pdf.pages):
        raise ValueError("总册存在非 A4 页面")
    refs = {page.indirect_reference.idnum: index for index, page in enumerate(pdf.pages)}

    def destinations(index):
        return [
            refs[dest[0].idnum] for a in pdf.pages[index].get("/Annots", [])
            if (dest := a.get_object().get("/Dest")) is not None
        ]

    for page, annotations in enumerate(links):
        if destinations(page) != [index for _, index in annotations]:
            raise ValueError(f"第 {page + 1} 页目录或索引链接有误")
    for section in sections.values():
        if section.source.suffix == ".xml":
            if destinations(section.start) != list(range(section.start, section.start + section.count)):
                raise ValueError(f"{section.title} 分册目录链接有误")
    group_pages = [pdf.get_destination_page_number(item) for item in pdf.outline if not isinstance(item, list)]
    if group_pages != [0, 1, 2, *(sections[group["sections"][0]["id"]].start for group in config["groups"])]:
        raise ValueError("总册书签链接有误")
    return manifest.parent.parent / "print" / config["filename"]
