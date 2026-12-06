"""Render a Variant-A Swiss Editorial Master TOC from a structured JSON specification."""

import html
from io import BytesIO
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from reportlab.lib.colors import HexColor, linearlyInterpolatedColor, white
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

WIDTH, HEIGHT = A4
LEFT, RIGHT = 19 * mm, WIDTH - 10 * mm
CONTENT = RIGHT - LEFT
TOP = HEIGHT - 17 * mm
BOTTOM = 22.5 * mm

INK = HexColor("#181c22")
MUTED = HexColor("#525a65")
DOTTED = HexColor("#b8c2cc")
PRIMARY = HexColor("#1958a3")


def _tint(color, amount):
    return linearlyInterpolatedColor(white, color, 0, 1, amount)


def _fmt_range(a, b):
    return str(a) if a == b else f"{a}–{b}"


def _split_entry(text):
    """Split an entry into (bold_title, detail, badge_tag)."""
    tag = None
    for kw, label in (("原题", "原题"), ("手算", "手算"), ("勘误", "勘误"), ("截断", "补全"), ("C++", "代码")):
        if kw in text:
            tag = label
            break

    if "：" in text:
        head, tail = text.split("：", 1)
        return head.strip(), tail.strip(), tag
    if "·" in text and text.startswith("题 "):
        head, tail = text.split("·", 1)
        return head.strip(), tail.strip(), tag
    if "、" in text:
        prefix, rest = text.split("、", 1)
        if prefix in (
            "一", "二", "三", "四", "五", "六", "七", "八", "九", "十",
            "十一", "十二", "十三", "十四", "十五", "十六", "十七", "十八", "十九", "二十", "二十一",
        ):
            return text.strip(), "", tag
        if len(prefix) <= 16:
            return prefix.strip(), rest.strip(), tag
    return text.strip(), "", tag


def _make_para(markup, size=9.0, leading=12.6, color=INK):
    style = ParagraphStyle(
        "DetailedToc",
        fontName="Handbook",
        fontSize=size,
        leading=leading,
        textColor=color,
        alignment=TA_LEFT,
        wordWrap="CJK",
    )
    return Paragraph(markup, style)


def _draw_pill(canvas, x, y, text, color):
    width = stringWidth(text, "Handbook-Bold", 7.2) + 8
    canvas.saveState()
    canvas.setFillColor(_tint(color, 0.13))
    canvas.setStrokeColor(_tint(color, 0.36))
    canvas.setLineWidth(0.4)
    canvas.roundRect(x, y - 1.5, width, 10.5, 2.2, fill=1, stroke=1)
    canvas.setFillColor(color)
    canvas.setFont("Handbook-Bold", 7.2)
    canvas.drawString(x + 4, y + 1.1, text)
    canvas.restoreState()
    return width


def _validate_spec(spec, course_dir, config):
    expected = {}
    for group in config["groups"]:
        for entry in group["sections"]:
            sid = entry["id"]
            src = course_dir / entry["file"]
            if src.suffix == ".json":
                continue
            if src.suffix == ".xml":
                expected[sid] = len(ET.parse(src).getroot().findall("page"))
            else:
                expected[sid] = entry.get("slide_count") or entry.get("page_count")

    covered = {sid: set() for sid in expected}
    for part in spec["parts"]:
        for sec in part["sections"]:
            sid = sec["id"]
            if sid not in expected:
                raise ValueError(f"detailed-toc: unknown section {sid}")
            for _, a, b in sec["rows"]:
                if not 1 <= a <= b <= expected[sid]:
                    raise ValueError(f"detailed-toc: {sid} range {a}–{b} out of 1..{expected[sid]}")
                covered[sid].update(range(a, b + 1))

    for sid, count in expected.items():
        missing = set(range(1, count + 1)) - covered[sid]
        if missing:
            raise ValueError(f"detailed-toc: {sid} missing pages {sorted(missing)}")


def render_detailed_toc(
    source: Path,
    config: dict,
    sections: dict,
    output: Path | None = None,
    *,
    start_page: int = 1,
    page_shift=None,
):
    """Lay out Variant A Detailed Master TOC.

    When `sections` maps section IDs to prepared `Section` objects (or dummy count stubs
    during fixed-point preparation), returns `(page_count, bookmarks, page_links)` where
    `page_links` is a list of per-page `(rect, target_zero_based_page)` pairs.
    """
    spec = json.loads(source.read_text(encoding="utf-8"))
    if output is None:
        _validate_spec(spec, source.parent.parent, config)

    group_colors = {
        entry["id"]: HexColor(group["color"])
        for group in config["groups"]
        for entry in group["sections"]
    }

    buffer = BytesIO()
    canvas = Canvas(str(output) if output is not None else buffer, pagesize=A4, invariant=True)

    page_links = []
    current_links = []
    bookmarks = []
    current_shift = 0.0

    def _start_page():
        nonlocal current_shift
        page_num = start_page + len(page_links)
        current_shift = page_shift(page_num) if page_shift else 0.0
        if current_shift:
            canvas.translate(current_shift, 0)
        canvas.setStrokeColor(PRIMARY)
        canvas.setLineWidth(1.4)
        canvas.line(LEFT, TOP, RIGHT, TOP)
        return TOP - 12

    def finish_page(label=None):
        nonlocal current_links
        page_links.append(current_links)
        current_links = []
        canvas.showPage()
        if label:
            bookmarks.append((len(page_links) + 1, label))

    y = _start_page()
    bookmarks.append((1, spec.get("title", "全册完整详细目录")))

    # Hero header on first page
    canvas.setFont("Handbook-Bold", 21)
    canvas.setFillColor(PRIMARY)
    canvas.drawString(LEFT, y - 16, spec.get("title", "全册完整详细目录"))
    canvas.setFont("Handbook", 9.3)
    canvas.setFillColor(MUTED)
    canvas.drawString(LEFT, y - 34, spec.get("subtitle", ""))
    y -= 50

    last_part = None
    for part in spec["parts"]:
        part_title = part["part_title"]
        part_drawn = False

        for sec in part["sections"]:
            sid = sec["id"]
            section = sections[sid]
            color = group_colors[sid]
            is_xml = section.source.suffix == ".xml"
            unit = "节" if is_xml else ("页" if section.unit == "页" else "张")

            first_p = section.start + 1
            last_p = section.start + section.count
            span_txt = f"总册 {_fmt_range(first_p, last_p)} 页"

            rows = list(sec["rows"])
            cont = False
            while rows:
                need_part = (not part_drawn) and (part_title != last_part)
                bar_h = 20
                header_need = (18 if need_part else 0) + bar_h + 26
                if y - header_need < BOTTOM:
                    finish_page(f"详目 · {sec['heading'].split('（')[0]}")
                    y = _start_page()

                if need_part:
                    if last_part is not None and y < TOP - 20:
                        y -= 4
                    canvas.setFont("Handbook-Bold", 9.5)
                    canvas.setFillColor(MUTED)
                    canvas.drawString(LEFT, y - 10, part_title)
                    y -= 18
                    last_part = part_title
                    part_drawn = True

                # Section tinted bar with 3pt left stripe
                bar_title = f"{sec['heading']}（续）" if cont else sec["heading"]
                canvas.setFillColor(_tint(color, 0.085))
                canvas.roundRect(LEFT, y - bar_h, CONTENT, bar_h, 2.5, fill=1, stroke=0)
                canvas.setFillColor(color)
                canvas.rect(LEFT, y - bar_h, 3, bar_h, fill=1, stroke=0)
                canvas.setFont("Handbook-Bold", 10.4)
                canvas.drawString(LEFT + 9, y - 13.5, bar_title)
                canvas.setFont("Handbook-Bold", 9.4)
                canvas.drawRightString(RIGHT - 8, y - 13.5, span_txt)
                current_links.append(((LEFT + current_shift, y - bar_h, RIGHT + current_shift, y), section.start))
                y -= bar_h + 6

                while rows:
                    raw_text, a, b = rows[0]
                    title, detail, tag = _split_entry(raw_text)
                    orig_str = f"{unit} {_fmt_range(a, b)}"
                    pa = section.page(a) + 1
                    pb = section.page(b) + 1
                    page_str = f"{_fmt_range(pa, pb)} 页"

                    tag_reserve = (stringWidth(tag, "Handbook-Bold", 7.2) + 14) if tag else 0
                    right_col_w = 114 + tag_reserve
                    text_w = CONTENT - 14 - right_col_w

                    markup = f"<b>{html.escape(title)}</b>"
                    if detail:
                        markup += f" <font color='#525a65'>· {html.escape(detail)}</font>"
                    para = _make_para(markup, 9.0, 12.6, INK)
                    _, ph = para.wrap(text_w, 200)
                    row_h = ph + 5.2

                    if y - row_h < BOTTOM:
                        cont = True
                        finish_page(f"详目 · {sec['heading'].split('（')[0]}（续）")
                        y = _start_page()
                        break

                    para.drawOn(canvas, LEFT + 8, y - ph)
                    baseline = y - 10.0

                    leader_x0 = LEFT + 8 + text_w + 4
                    leader_x1 = RIGHT - 108 - tag_reserve
                    if leader_x1 > leader_x0 + 6:
                        canvas.setStrokeColor(DOTTED)
                        canvas.setLineWidth(0.55)
                        canvas.setDash(1, 2.5)
                        canvas.line(leader_x0, baseline + 2.5, leader_x1, baseline + 2.5)
                        canvas.setDash()

                    if tag:
                        pw = stringWidth(tag, "Handbook-Bold", 7.2) + 8
                        _draw_pill(canvas, RIGHT - 106 - pw, baseline, tag, color)

                    canvas.setFont("Handbook", 8.2)
                    canvas.setFillColor(MUTED)
                    canvas.drawRightString(RIGHT - 62, baseline, orig_str)
                    canvas.setFont("Handbook-Bold", 9.3)
                    canvas.setFillColor(color)
                    canvas.drawRightString(RIGHT - 4, baseline, page_str)

                    current_links.append(((LEFT + current_shift, y - row_h + 1, RIGHT + current_shift, y), section.page(a)))
                    y -= row_h
                    rows.pop(0)

            y -= 6

    page_links.append(current_links)
    canvas.showPage()
    canvas.save()
    return len(page_links), bookmarks, page_links
