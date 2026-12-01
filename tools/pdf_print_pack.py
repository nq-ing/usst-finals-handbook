"""Assemble a single A4 print pack from editable sections and original sources."""

from dataclasses import dataclass
from io import BytesIO
from itertools import groupby
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from PIL import Image, ImageChops
from pypdf import PdfReader, PdfWriter
from pypdf.annotations import Link
from pypdf.generic import DecodedStreamObject, DictionaryObject, Fit, NameObject, NumberObject, RectangleObject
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
class PrintSheet:
    first: int  # zero-based source page, inclusive
    stop: int
    frames: tuple
    columns: int


def _print_sheets(count, grid, overrides, *, trimmed):
    def span(first, stop, dimensions):
        frames = _grid_frames(*dimensions, trimmed=trimmed) if dimensions else (BODY_FRAME,)
        columns = dimensions[0] if dimensions else 1
        return [PrintSheet(page, min(page + len(frames), stop), frames, columns)
                for page in range(first, stop, len(frames))]

    sheets = []
    start = 0
    for override in overrides:
        first, last = override["pages"]
        if not start < first <= last <= count:
            raise ValueError(f"缩印范围须有序、不重叠且在原稿页数内：{first}–{last}")
        sheets.extend(span(start, first - 1, grid))
        sheets.extend(span(first - 1, last, override["grid"]))
        start = last
    sheets.extend(span(start, count, grid))
    return tuple(sheets)


@dataclass(frozen=True)
class Section:
    source: Path
    title: str
    start: int  # zero-based page in the combined PDF
    count: int
    bookmarks: list
    originals: tuple = ()
    sheets: tuple[PrintSheet, ...] = ()
    printed_pages: tuple[int, ...] = ()
    unit: str = "页"
    trimmed: bool = False
    preserve_links: bool = False
    embed_pages: bool = False

    def page(self, local_page):
        if self.printed_pages:
            if local_page not in self.printed_pages:
                raise ValueError(f"{self.source.name}: 未选印原书第 {local_page} 页")
            ordinal = self.printed_pages.index(local_page)
        else:
            end = len(self.originals) if self.originals else self.count
            if not 1 <= local_page <= end:
                raise ValueError(f"{self.source.name}: 没有第 {local_page} 页")
            ordinal = local_page - 1
        if not self.sheets:
            return self.start + ordinal
        return self.start + next(index for index, sheet in enumerate(self.sheets)
                                 if sheet.first <= ordinal < sheet.stop)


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
    page = _index_start(config) + len(sheets)
    for group in config["groups"]:
        for entry in group["sections"]:
            source = course / entry["file"]
            originals = ()
            print_sheets = ()
            printed_pages = ()
            grid = entry.get("page_grid", group.get("page_grid"))
            overrides = entry.get("page_grid_overrides", ())
            trimmed = entry.get("trim_white_margins", group.get("trim_white_margins", False))
            slides = source.suffix.lower() in PRESENTATIONS
            if source.suffix == ".xml":
                count = len(ET.parse(source).getroot().findall("page"))
            elif source.suffix == ".txt":
                count = 1
            elif source.suffix == ".pdf" or slides:
                pdf_path = native_pdf(
                    source, entry["slide_count"], hide_master_from=entry.get("hide_master_from", 0)
                ) if slides else source
                white_master = entry.get("print_white", False)
                background = entry.get("print_background")
                extra_margins = entry.get("extra_slide_margins")
                if white_master or background or extra_margins:
                    print_source = staging / f"{entry['id']}-print.pdf"
                    print_slide_pdf(pdf_path, print_source, white_master=white_master,
                                    background=background, extra_margins=extra_margins)
                    pdf_path = print_source
                pdf = PdfReader(pdf_path)
                if any(page.rotation % 360 for page in pdf.pages):
                    # Normalize on writer-owned pages before measuring ink or merging.
                    normalized = PdfWriter(clone_from=pdf)
                    for original in normalized.pages:
                        if original.rotation % 360:
                            original.transfer_rotation_to_content()
                    pdf_path = staging / f"{entry['id']}-upright.pdf"
                    normalized.write(pdf_path)
                    pdf = PdfReader(pdf_path)
                if ranges := entry.get("printed_pages"):
                    if overrides:
                        raise ValueError(f"{source.name}: 选印页码与按原稿页序混排不能同时使用")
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
                expected = entry.get("slide_count" if slides else "page_count")
                if expected is not None and len(originals) != expected:
                    raise ValueError(f"{source.name}: 预期 {expected} 个原页，实际 {len(originals)} 个")
                print_sheets = _print_sheets(len(originals), grid, overrides, trimmed=trimmed)
                count = len(print_sheets)
            else:
                raise ValueError(f"不支持的打印源文件 {source.name}")
            if not count or entry["id"] in sections:
                raise ValueError(f"空分册或重复分册 {entry['id']}")
            sections[entry["id"]] = Section(
                source, entry["title"], page, count, entry.get("bookmarks", []),
                originals, print_sheets, printed_pages,
                unit=entry.get("unit", "张" if slides else "页"), trimmed=trimmed,
                preserve_links=entry.get("preserve_links", False),
                embed_pages=entry.get("embed_pages", False),
            )
            page += count
    return config, sheets, sections, page


def _text(canvas, x, y, value, size=11, *, color=INK, bold=False, right=False):
    canvas.setFillColor(color)
    canvas.setFont("Handbook-Bold" if bold else "Handbook", size)
    draw = canvas.drawRightString if right else canvas.drawString
    draw(x, y, value)


def _tint(color, proportion):
    return linearlyInterpolatedColor(white, color, 0, 1, proportion)


def _header(canvas, course):
    _text(canvas, LEFT, HEIGHT - 39, course, 9, color=MUTED)


def _footer(canvas, number, total):
    _text(canvas, WIDTH - 8 * mm, 32, f"{number} / {total}", 9, color=MUTED, right=True)


def _draw_tab(canvas, number, label, y, color):
    x, width = WIDTH - 13.5 * mm, 7.5 * mm
    height = (20 if number is not None else 9) + 10.5 * len(label)
    canvas.setFillColor(_tint(color, 0.12))
    canvas.setStrokeColor(color)
    canvas.setLineWidth(0.5)
    canvas.roundRect(x, y - height, width, height, 3, fill=1)
    canvas.setFillColor(color)
    canvas.rect(x + width - 3.2, y - height, 3.2, height, stroke=0, fill=1)
    canvas.setFont("Handbook-Bold", 8.5)
    if number is not None:
        canvas.drawCentredString(x + 9.5, y - 10, f"{number:02}")
    for i, char in enumerate(label):
        canvas.drawCentredString(x + 9.5, y - (22 if number is not None else 13) - i * 10.5, char)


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


def _index_start(config):
    return 2 if config.get("topic_tree", True) else 1


def _index_groups(sheets, start_page):
    starts = [(title, index) for index, (title, _, part, _) in enumerate(sheets, start_page) if part == 0]
    ends = [start - 1 for _, start in starts[1:]] + [len(sheets) + start_page - 1]
    return [(title, start, end) for (title, start), end in zip(starts, ends, strict=True)]


def _index_text(canvas, x, y, text, width, size, *, color=INK, bold=False):
    font = "Handbook-Bold" if bold else "Handbook"
    if stringWidth(text, font, size) > width:
        raise ValueError(f"索引栏放不下 {text}")
    _text(canvas, x, y, text, size, color=color, bold=bold)


def _navigation_title(canvas, course, title, color, subtitle):
    _header(canvas, course)
    canvas.setStrokeColor(color)
    canvas.setLineWidth(1.2)
    canvas.line(LEFT, HEIGHT - 49, RIGHT, HEIGHT - 49)
    _text(canvas, LEFT, HEIGHT - 86, title, 24, color=color, bold=True)
    _text(canvas, LEFT, HEIGHT - 108, subtitle, 9.5, color=MUTED)


def _draw_contents(canvas, course, config, sheets, sections):
    color = HexColor(INDEX_COLORS[0])
    default_note = "以页脚连续页码查找。缩印从左到右、从上到下阅读，每面下方标原书页码或原稿序号。"
    _navigation_title(canvas, course, "目录", color, config.get("contents_note", default_note))
    links = []
    index_groups = _index_groups(sheets, _index_start(config))
    _text(canvas, LEFT, HEIGHT - 137, "索引", 12, color=color, bold=True)
    if config.get("topic_tree", True):
        _text(canvas, RIGHT, HEIGHT - 137, "考点树 · 第 2 页", 10, color=HexColor("#894054"), bold=True, right=True)
        links.append(((RIGHT - 100, HEIGHT - 142, RIGHT, HEIGHT - 122), 1))
    columns = min(2, len(index_groups))
    cell = (RIGHT - LEFT - (columns - 1) * 18) / columns
    for i, (title, start, end) in enumerate(index_groups):
        x = LEFT + (i % columns) * (cell + 18)
        y = HEIGHT - 158 - 18 * (i // columns)
        shade = HexColor(INDEX_COLORS[i % len(INDEX_COLORS)])
        _index_text(canvas, x, y, title, cell - 52, 9.5)
        _text(canvas, x + cell - (8 if columns == 1 else 0), y,
              _page_range(start + 1, end + 1), 9.5, color=shade, bold=True, right=True)
        links.append(((x, y - 4, x + cell, y + 12), start))

    y = HEIGHT - 168 - 18 * ((len(index_groups) + 1) // 2)
    if config.get("absolute_page_numbers"):
        _text(canvas, LEFT, y + 1, "课件与附录", 12, color=color, bold=True)
        _text(canvas, RIGHT - 8, y + 1, "合订页码", 9, color=MUTED, right=True)
        y -= 24
    for number, group in enumerate(config["groups"], 1):
        entries = _group_sections(group, sections)
        first, last = entries[0], entries[-1]
        color = HexColor(group["color"])
        canvas.setFillColor(_tint(color, 0.09))
        canvas.roundRect(LEFT, y - 5, RIGHT - LEFT, 21, 2, stroke=0, fill=1)
        title = group["title"] if config.get("absolute_page_numbers") else f"{number:02}  {group['title']}"
        _text(canvas, LEFT + 8, y + 1, title, 10.5, color=color, bold=True)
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
    _navigation_title(canvas, "组合数学", "考点树", rose, "上半页查纪要点名的重点，下半页按 PPT 章节进入分章索引。")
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
    groups = _index_groups(sheets, 2)[2:]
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


def _draw_topic_sheet(canvas, course, sheet, sections, labels, section_colors, *, note=None, absolute=False):
    title, group, part, topics = sheet
    color = HexColor(INDEX_COLORS[group % len(INDEX_COLORS)])
    heading = f"{title}（续）" if part else title
    if note is None:
        note = "按右侧的总册页码翻查。"
        if any(section.originals for section in sections.values()):
            note = "右侧为总册页码。「书」是教材印刷页，「原」是课件张号或讲义的原页序。"
    _navigation_title(canvas, course, heading, color, note)
    _text(canvas, RIGHT, HEIGHT - 83, "返回总目录", 9, color=color, right=True)
    _draw_tab(canvas, None if absolute else 0, "索引", HEIGHT - 18 * mm, HexColor(INDEX_COLORS[0]))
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
                if not absolute:
                    caption += f" · 书 {_page_range(first, last)}"
            elif section.originals and not absolute:
                caption += f" · 原 {_page_range(first, last)}"
            _index_text(canvas, x, base - 11, caption, link_width - 2, 8.0, color=MUTED)
            _index_text(canvas, x, base - 24, f"{_page_range(start + 1, end + 1)} 页",
                        link_width - 2, 9.5, color=section_colors[key], bold=True)
            links.append(((x - 2, base - 27, x + link_width - 2, base), start))
    return links


def _front_pages(course, config, sheets, sections, total):
    section_colors = {
        entry["id"]: HexColor(group["color"])
        for group in config["groups"]
        for entry in group["sections"]
    }
    buffer = BytesIO()
    canvas = Canvas(buffer, pagesize=A4, invariant=True)
    links = [_draw_contents(canvas, course, config, sheets, sections)]
    _footer(canvas, 1, total)
    canvas.showPage()
    if config.get("topic_tree", True):
        links.append(_draw_topic_tree(canvas, sheets, sections))
        _footer(canvas, 2, total)
        canvas.showPage()
    for index, sheet in enumerate(sheets, _index_start(config) + 1):
        links.append(_draw_topic_sheet(canvas, course, sheet, sections, config["index_labels"], section_colors,
                                       note=config.get("index_note"), absolute=config.get("absolute_page_numbers", False)))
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
    box = original.cropbox
    scale, left, bottom = _fit_frame(box, frame)
    x = left - float(box.left) * scale
    y = bottom - float(box.bottom) * scale
    # Source annotations use the original document's destinations.
    annotations = original.pop("/Annots", None)
    try:
        target.merge_transformed_page(original, (scale, 0, 0, scale, x, y))
    finally:
        if annotations is not None:
            original[NameObject("/Annots")] = annotations


def _place_original_form(writer, target, original, frame):
    # Keep the source page's local coordinate system for PDF patterns and shadings.
    box = original.cropbox
    contents = original.get_contents()
    form = DecodedStreamObject()
    form.set_data(contents.get_data() if contents is not None else b"")
    form.update({
        NameObject("/Type"): NameObject("/XObject"),
        NameObject("/Subtype"): NameObject("/Form"),
        NameObject("/FormType"): NumberObject(1),
        NameObject("/BBox"): RectangleObject(box),
        NameObject("/Resources"): original.get("/Resources", DictionaryObject()).get_object().clone(writer),
    })
    if "/Group" in original:
        form[NameObject("/Group")] = original.raw_get("/Group").clone(writer)
    forms = target["/Resources"].setdefault(NameObject("/XObject"), DictionaryObject())
    name = NameObject(f"/HandbookSlide{len(forms) + 1}")
    forms[name] = writer._add_object(form.flate_encode())

    scale, left, bottom = _fit_frame(box, frame)
    x = left - float(box.left) * scale
    y = bottom - float(box.bottom) * scale
    placement = f"q {scale:.10f} 0 0 {scale:.10f} {x:.8f} {y:.8f} cm {name} Do Q\n".encode("ascii")
    previous = target.get_contents()
    combined = DecodedStreamObject()
    combined.set_data((previous.get_data() if previous is not None else b"") + placement)
    target.replace_contents(combined)


def _add_original_links(writer, section):
    placements = {}
    for index, sheet in enumerate(section.sheets, section.start):
        for page, frame in zip(section.originals[sheet.first:sheet.stop], sheet.frames):
            scale, left, bottom = _fit_frame(page.cropbox, frame)
            placements[page.indirect_reference.idnum] = (index, scale, left, bottom, page)

    for index, scale, left, bottom, page in placements.values():
        dx = left - float(page.cropbox.left) * scale
        dy = bottom - float(page.cropbox.bottom) * scale
        for ref in page.get("/Annots", ()):
            annotation = ref.get_object()
            if annotation.get("/Subtype") != "/Link":
                continue
            x0, y0, x1, y1 = map(float, annotation["/Rect"])
            rectangle = (x0 * scale + dx, y0 * scale + dy, x1 * scale + dx, y1 * scale + dy)
            action = annotation.get("/A", {})
            if action.get("/S") == "/URI":
                link = Link(rect=rectangle, border=[0, 0, 0], url=str(action["/URI"]))
            else:
                destination = annotation.get("/Dest")
                if action.get("/S") == "/GoTo":
                    destination = action["/D"]
                if not isinstance(destination, list) or not hasattr(destination[0], "idnum"):
                    raise ValueError(f"{section.source.name}: 无法保留原稿链接 {annotation.get('/Subtype')}")
                target, target_scale, target_left, target_bottom, target_page = placements[destination[0].idnum]
                width = float(target_page.cropbox.width) * target_scale
                height = float(target_page.cropbox.height) * target_scale
                viewport = Fit.fit_rectangle(target_left, target_bottom, target_left + width, target_bottom + height)
                link = Link(rect=rectangle, border=[0, 0, 0], target_page_index=target, fit=viewport)
            writer.add_annotation(index, link)


def _append_section(writer, section, temporary, render):
    if section.source.suffix == ".xml":
        part = temporary / f"section-{section.start}.pdf"
        render(section.source, part, page_offset=section.start)
        reader = PdfReader(part)
        bookmarks = [(reader.get_destination_page_number(item) + 1, item.title) for item in reader.outline]
        writer.append(reader, import_outline=False)
        return bookmarks

    if section.originals:
        for sheet in section.sheets:
            target = writer.add_blank_page(WIDTH, HEIGHT)
            for original, frame in zip(section.originals[sheet.first:sheet.stop], sheet.frames):
                if section.embed_pages:
                    _place_original_form(writer, target, original, frame)
                else:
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


def _add_navigation(writer, course, config, sections, total, front_count):
    buffer = BytesIO()
    canvas = Canvas(buffer, pagesize=A4, invariant=True)
    absolute = config.get("absolute_page_numbers", False)
    for number, group in enumerate(config["groups"], start=1):
        color = HexColor(group["color"])
        label = group["label"]
        y = HEIGHT - (35 + 26 * (number - 1)) * mm
        for section in _group_sections(group, sections):
            for page in range(section.start, section.start + section.count):
                sheet = section.sheets[page - section.start] if section.sheets else None
                if section.source.suffix != ".xml":
                    _header(canvas, course)
                    source_label = section.title
                    if sheet and not absolute:
                        first, last = sheet.first + 1, sheet.stop
                        if section.printed_pages:
                            numbers = section.printed_pages[first - 1:last]
                            source_label += f" · 印刷页 {_printed_ranges(numbers)}"
                        else:
                            numbers = range(first, last + 1)
                            source_label += f" · 原稿第 {_page_range(first, last)} {section.unit}"
                    if sheet and len(sheet.frames) > 1 and not absolute:
                        canvas.setFillColor(MUTED)
                        canvas.setFont("Handbook", 7.8)
                        for ordinal, source_number, frame in zip(range(first, last + 1), numbers, sheet.frames):
                            box = section.originals[ordinal - 1].cropbox
                            scale, left, bottom = _fit_frame(box, frame)
                            canvas.drawCentredString(left + float(box.width) * scale / 2, bottom - 9, f"{source_number:02}")
                    _text(canvas, LEFT, 32, source_label, 8, color=MUTED)
                if sheet and len(sheet.frames) > 1:
                    _draw_grid_dividers(canvas, sheet.frames, sheet.columns, trimmed=section.trimmed)
                _footer(canvas, page + 1, total)
                _draw_tab(canvas, None if absolute else number, label, y, color)
                canvas.showPage()
    canvas.save()
    for page, overlay in zip(writer.pages[front_count:], PdfReader(buffer).pages, strict=True):
        page.merge_page(overlay)


def build_print_pack(manifest, output, render):
    config, sheets, sections, total = prepare(manifest, output.parent)
    course = config.get("course_title", manifest.parent.parent.name)
    index_start = _index_start(config)
    writer = PdfWriter()
    front, links = _front_pages(course, config, sheets, sections, total)
    for page in front:
        writer.add_page(page)
    writer.add_outline_item(title="目录", page_number=0)
    if config.get("topic_tree", True):
        writer.add_outline_item(title="考点树", page_number=1)
    index_outline = writer.add_outline_item(title="索引", page_number=index_start)
    for title, start, _ in _index_groups(sheets, index_start):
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
    _add_navigation(writer, course, config, sections, total, len(front))
    for section in sections.values():
        if section.preserve_links:
            _add_original_links(writer, section)
    for page, annotations in enumerate(links):
        for rect, index in annotations:
            writer.add_annotation(page, Link(rect=rect, target_page_index=index))
    writer.add_metadata({"/Title": course, "/Subject": "A4 合订打印版"})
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
            with_contents = ET.parse(section.source).getroot().get("contents", "true") == "true"
            expected = list(range(section.start, section.start + section.count)) if with_contents else []
            if destinations(section.start) != expected:
                raise ValueError(f"{section.title} 分册目录链接有误")
    group_pages = [pdf.get_destination_page_number(item) for item in pdf.outline if not isinstance(item, list)]
    if group_pages != [*range(index_start + 1), *(sections[group["sections"][0]["id"]].start for group in config["groups"])]:
        raise ValueError("总册书签链接有误")
    return manifest.parent.parent / "print" / config["filename"]
