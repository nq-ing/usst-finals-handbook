#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["reportlab>=4.4,<5", "matplotlib>=3.10,<4", "pypdf>=5,<8", "Pillow>=9"]
# ///
"""Build the course print deliverables with ReportLab and pypdf."""

import argparse
import html
import os
from pathlib import Path
import re
import shutil
from tempfile import NamedTemporaryFile, TemporaryDirectory
from urllib.parse import quote, urljoin
from xml.etree import ElementTree as ET

from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, Table, TableStyle

from pdf_formulas import Formula, equation
from pdf_print_pack import DIVIDER_COLOR, DIVIDER_WEIGHT, FOOTER_Y, LEFT, RIGHT, build_print_pack, draw_tab, duplex_body_shift

ROOT = Path(__file__).resolve().parents[1]
REPO_URL = "https://github.com/nq-ing/usst-finals-handbook/blob/main/"
WIDTH, HEIGHT = A4
TOP = HEIGHT - 17 * mm
BOTTOM = 21 * mm
CONTENT = RIGHT - LEFT
INK = colors.HexColor("#181c22")
MUTED = colors.HexColor("#41464e")
ALIGN = {"left": TA_LEFT, "center": TA_CENTER, "right": TA_RIGHT}


def register_fonts():
    for name, variable, mac_file in (
        ("Handbook", "HANDBOOK_FONT", "STHeiti Light.ttc"),
        ("Handbook-Bold", "HANDBOOK_BOLD_FONT", "STHeiti Medium.ttc"),
    ):
        path = os.getenv(variable)
        if path:
            font = TTFont(name, path)
        else:
            mac_font = Path("/System/Library/Fonts") / mac_file
            if not mac_font.is_file():
                raise SystemExit(f"Set {variable} to a TrueType (.ttf) font covering Simplified Chinese.")
            font = TTFont(name, str(mac_font), subfontIndex=1)
        pdfmetrics.registerFont(font)
    pdfmetrics.registerFontFamily("Handbook", normal="Handbook", bold="Handbook-Bold")


def tint(color, amount):
    return colors.linearlyInterpolatedColor(colors.white, color, 0, 1, amount)


class HandbookCanvas(Canvas):
    def drawImage(self, image, x, y, width=None, height=None, **options):
        if isinstance(image, Formula):
            self.saveState()
            self.setFillColor(INK)
            self.setStrokeColor(INK)
            image.draw(self, x, y + image.depth)
            self.restoreState()
            return width, height
        return super().drawImage(image, x, y, width, height, **options)


class PageLayout:
    def __init__(self, canvas, source, page, number, total, page_offset, *, sections=None):
        self.canvas = canvas
        self.source = source
        self.page = page
        self.number = number
        self.total = total
        self.page_offset = page_offset
        self.sections = sections
        self.y = TOP - 10
        self.accent = colors.HexColor(page.attrib["color"])
        self.base_url = REPO_URL + source.parent.relative_to(ROOT).as_posix() + "/"

    def decoration(self, course, *, duplex=False):
        canvas = self.canvas
        canvas.setFillColor(MUTED)
        canvas.setFont("Handbook", 9)
        canvas.drawString(LEFT, TOP + 9, course)
        canvas.setStrokeColor(self.accent)
        canvas.setLineWidth(1.4)
        canvas.line(LEFT, TOP, RIGHT, TOP)

        if self.page_offset or duplex:
            return
        canvas.setFillColor(MUTED)
        canvas.setFont("Handbook", 8.5)
        canvas.drawString(LEFT, FOOTER_Y, "nq-ing / usst-finals-handbook  ·  CC BY 4.0")
        canvas.drawRightString(WIDTH - 8 * mm, FOOTER_Y, f"{self.number} / {self.total}")

        label = self.page.attrib["label"]
        draw_tab(canvas, self.number - 1, self.total, self.number, label, self.accent, fill_tint=0.10)

    def paragraph(self, element, size=11, *, leading=16.2, color=INK, bold=False, align=TA_LEFT):
        formulas = []

        def inline(node):
            markup = html.escape(re.sub(r"\s+", " ", node.text or ""))
            for child in node:
                if child.tag == "m":
                    formulas.append(equation(child.text.strip(), size + 0.25))
                    markup += f'<onDraw name="formula" label="{len(formulas) - 1}"/>'
                elif child.tag == "strong":
                    markup += f"<b>{inline(child)}</b>"
                elif child.tag == "a":
                    url = urljoin(self.base_url, child.attrib["href"])
                    link = html.escape(quote(url, safe=":/?#[]@!$&'()*+,;=%"), quote=True)
                    markup += f'<a href="{link}" color="{self.accent.hexval()}" underline="1">{inline(child)}</a>'
                elif child.tag == "br":
                    markup += "<br/>"
                elif child.tag == "pageref":
                    first = int(child.attrib["first"])
                    last = int(child.get("last", first))
                    if not 1 <= first <= last <= self.total:
                        raise ValueError(f"{self.source}: invalid page reference {first}–{last}")
                    markup += str(first + self.page_offset)
                    if first != last:
                        markup += f"–{last + self.page_offset}"
                elif child.tag == "xref":
                    sec_id = child.attrib["section"]
                    first = int(child.attrib["page"])
                    last = int(child.get("last", first))
                    if last < first:
                        raise ValueError(f"{self.source}: invalid xref range {sec_id}:{first}–{last}")
                    if self.sections is not None:
                        if sec_id not in self.sections:
                            raise ValueError(f"{self.source}: unknown xref section '{sec_id}'")
                        sec = self.sections[sec_id]
                        p1 = sec.page(first) + 1
                        p2 = sec.page(last) + 1
                        num_str = str(p1) if p1 == p2 else f"{p1}–{p2}"
                    else:
                        num_str = str(first) if first == last else f"{first}–{last}"
                    label = child.get("label")
                    inner = inline(child)
                    if label is not None:
                        text = html.escape(label.replace("{p}", num_str))
                    elif inner:
                        text = f"{inner}（第 {num_str} 页）"
                    else:
                        text = f"第 {num_str} 页"
                    markup += f'<font color="{self.accent.hexval()}"><b>{text}</b></font>'
                else:
                    raise ValueError(f"{self.source}: unsupported inline <{child.tag}>")
                markup += html.escape(re.sub(r"\s+", " ", child.tail or ""))
            return markup.strip() if node is element else markup

        style = ParagraphStyle(
            "Handbook", fontName="Handbook-Bold" if bold else "Handbook",
            fontSize=size, leading=leading, textColor=color, alignment=align,
            wordWrap="CJK", autoLeading="max",
        )
        paragraph = Paragraph(inline(element), style)
        # ReportLab's inline image slots handle layout and wrapping. Intercept
        # their drawing call to paint vector math instead of a bitmap.
        for fragment in paragraph.frags:
            callback = getattr(fragment, "cbDefn", None)
            if callback and getattr(callback, "name", None) == "formula":
                formula = formulas[int(callback.label)]
                callback.kind = "img"
                callback.image = formula
                callback.width = formula.width
                callback.height = formula.height
                callback.valign = -formula.depth
                fragment.text = "\uFFFC"
        return paragraph

    def place(self, flowable, *, inset=0, gap=6):
        width = CONTENT - inset
        _, height = flowable.wrap(width, self.y - BOTTOM)
        self.y -= height
        self.check_space()
        flowable.drawOn(self.canvas, LEFT + inset, self.y)
        self.y -= gap

    def check_space(self):
        if self.y < BOTTOM:
            raise ValueError(
                f"{self.source.relative_to(ROOT)} page {self.number} overflows by "
                f"{BOTTOM - self.y:.1f} pt"
            )

    def contents(self, pages):
        canvas = self.canvas
        canvas.setFont("Handbook-Bold", 10)
        canvas.setFillColor(MUTED)
        self.y -= 10
        canvas.drawString(LEFT, self.y, "目录与关键词索引")
        self.y -= 5
        width = (CONTENT - 7) / 2
        for i, page in enumerate(pages):
            accent = colors.HexColor(page.attrib["color"])
            x = LEFT + (i % 2) * (width + 7)
            y = self.y - 30 * (i // 2) - 26
            canvas.setFillColor(tint(accent, 0.08))
            canvas.roundRect(x, y, width, 26, 2.5, fill=1, stroke=0)
            canvas.setFillColor(accent)
            canvas.rect(x, y, 3, 26, fill=1, stroke=0)
            canvas.setFont("Handbook-Bold", 9.3)
            canvas.drawString(x + 8, y + 15, page.attrib["label"])
            canvas.drawRightString(x + width - 8, y + 15, f"第 {i + 1 + self.page_offset} 页")
            canvas.setFont("Handbook", 8.6)
            canvas.setFillColor(MUTED)
            keywords = page.attrib["keywords"]
            if pdfmetrics.stringWidth(keywords, "Handbook", 8.6) > width - 16:
                raise ValueError(f"{self.source}: index keywords too long on page {i + 1}")
            canvas.drawString(x + 8, y + 4, keywords)
            canvas.linkRect("", f"page-{i + 1}", (x, y, x + width, y + 26), thickness=0)
        self.y -= 30 * ((len(pages) + 1) // 2) + 8

    def table(self, element):
        rows = []
        for row in element.findall("./*/tr"):
            rows.append([
                self.paragraph(cell, 10.2, leading=14.5, bold=cell.tag == "th",
                               color=self.accent if cell.tag == "th" else INK,
                               align=ALIGN[cell.get("align", "left")])
                for cell in row
            ])
        columns = len(rows[0])
        # Use the widest unwrapped cell in each column as its preferred width,
        # then distribute space sublinearly so a single long cell can't dominate.
        natural = []
        for column in zip(*rows):
            widths = []
            for cell in column:
                cell.wrap(5000, 1000)
                widths.append(max(cell.getActualLineWidths0(), default=0))
            natural.append(max(26, max(widths) + 12) ** 0.76)
        if len(natural) != columns or any(len(row) != columns for row in rows):
            raise ValueError(f"{self.source}: uneven table on page {self.number}")
        table = Table(rows, colWidths=[CONTENT * width / sum(natural) for width in natural])
        table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f4f6f8")]),
            ("BACKGROUND", (0, 0), (-1, 0), tint(self.accent, 0.10)),
            ("LINEABOVE", (0, 0), (-1, 0), 0.85, self.accent),
            ("LINEBELOW", (0, 0), (-1, 0), 0.85, self.accent),
            ("LINEBELOW", (0, 1), (-1, -1), 0.35, colors.HexColor("#94a0aa")),
        ]))
        self.y -= 3
        self.place(table, gap=8)

    def content_block(self, element, index):
        tag = element.tag
        if tag == "h1":
            self.place(self.paragraph(element, 22, leading=28, bold=True), gap=6)
        elif tag == "h2":
            first = not index
            size = 19 if first else 14.5
            self.y -= 0 if first else 6
            self.place(self.paragraph(element, size, leading=size * 1.3, bold=True, color=self.accent))
        elif tag == "h3":
            if element.get("divider") == "true":
                self.canvas.saveState()
                self.canvas.setStrokeColor(DIVIDER_COLOR)
                self.canvas.setLineWidth(DIVIDER_WEIGHT)
                self.canvas.line(LEFT, self.y, RIGHT, self.y)
                self.canvas.restoreState()
            self.y -= 3
            self.place(self.paragraph(element, 11.7, leading=16, bold=True), gap=4)
        elif tag == "p":
            subtitle = self.number == 1 and index == 1
            self.place(self.paragraph(element, 10 if subtitle else 11, color=MUTED if subtitle else INK))
        elif tag in {"ul", "ol"}:
            for i, item in enumerate(element, start=int(element.get("start", "1"))):
                self.canvas.setFont("Handbook", 10)
                self.canvas.setFillColor(INK)
                marker = f"{i}." if tag == "ol" else "•"
                self.canvas.drawString(LEFT + 1, self.y - 11, marker)
                self.place(self.paragraph(item), inset=16, gap=3)
            self.y -= 3
        elif tag == "blockquote":
            paragraph = self.paragraph(element.find("p"))
            _, height = paragraph.wrap(CONTENT - 17, self.y - BOTTOM)
            canvas = self.canvas
            canvas.setFillColor(tint(self.accent, 0.055))
            canvas.rect(LEFT, self.y - height - 8, CONTENT, height + 8, fill=1, stroke=0)
            canvas.setFillColor(self.accent)
            canvas.rect(LEFT, self.y - height - 8, 1.6, height + 8, fill=1, stroke=0)
            self.y -= 4
            self.place(paragraph, inset=11, gap=12)
        elif tag == "eq":
            formula = equation(element.text.strip(), 12)
            if formula.width > CONTENT:
                raise ValueError(f"{self.source}: equation too wide on page {self.number}")
            self.y -= formula.height + 4
            self.check_space()
            self.canvas.setFillColor(INK)
            self.canvas.setStrokeColor(INK)
            formula.draw(self.canvas, LEFT + 4, self.y + formula.depth)
            self.y -= 9
        elif tag == "table":
            self.table(element)
        else:
            raise ValueError(f"{self.source}: unsupported block <{tag}>")


def build(source, target, *, page_offset=0, duplex=False, sections=None):
    document = ET.parse(source).getroot()
    pages = document.findall("page")
    course = document.attrib["course"]
    with_contents = document.get("contents", "true") == "true"
    canvas = HandbookCanvas(str(target), pagesize=A4, invariant=True)
    canvas.setTitle(pages[0].findtext("h1"))
    canvas.setAuthor("nq-ing")
    canvas.setSubject(course)
    for number, page in enumerate(pages, start=1):
        key = f"page-{number}"
        canvas.bookmarkPage(key)
        canvas.addOutlineEntry(f'{page.attrib["label"]} · 第 {number + page_offset} 页', key)
        if duplex:
            canvas.translate(duplex_body_shift(number + page_offset), 0)
        layout = PageLayout(canvas, source, page, number, len(pages), page_offset, sections=sections)
        layout.decoration(course, duplex=duplex)
        for index, block in enumerate(page):
            layout.content_block(block, index)
            if with_contents and number == 1 and index == 1:
                layout.contents(pages)
        canvas.showPage()
    canvas.save()

    pdf = PdfReader(target)
    if len(pdf.pages) != len(pages):
        raise ValueError(f"{source}: PDF page count mismatch")
    if any(abs(float(page.mediabox.width) - WIDTH) > 0.01 or
           abs(float(page.mediabox.height) - HEIGHT) > 0.01 for page in pdf.pages):
        raise ValueError(f"{source}: PDF pages must be A4 portrait")
    bookmarks = [pdf.get_destination_page_number(item) for item in pdf.outline]
    if bookmarks != list(range(len(pages))):
        raise ValueError(f"{source}: PDF page or bookmark count mismatch")
    index_links = [
        dest[0] for annotation in pdf.pages[0].get("/Annots", [])
        if (dest := annotation.get_object().get("/Dest")) is not None
    ]
    if index_links != ([page.indirect_reference for page in pdf.pages] if with_contents else []):
        raise ValueError(f"{source}: incomplete links in the contents")


def main():
    courses = sorted({source.parent.parent.name for source in ROOT.glob("*/src/*.xml")})
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--course", choices=courses, help="仅生成指定课程")
    course = parser.parse_args().course
    register_fonts()
    with TemporaryDirectory(prefix="usst-pdfs-") as temporary:
        staging = Path(temporary)
        rendered = []
        for name in [course] if course else courses:
            directory = ROOT / name
            manifest = directory / "src/print-pack.json"
            if manifest.is_file():
                output = staging / f"{name}.pdf"
                target = build_print_pack(manifest, output, build)
                rendered.append((output, target))
                continue
            for source in sorted((directory / "src").glob("*.xml")):
                output = staging / f"{name}-{source.stem}.pdf"
                build(source, output)
                target = directory / "print" / source.with_suffix(".pdf").name
                rendered.append((output, target))

        for output, target in rendered:
            target.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(dir=target.parent, prefix=".print-", suffix=".tmp", delete=False) as tmp:
                candidate = Path(tmp.name)
            try:
                shutil.copyfile(output, candidate)
                candidate.replace(target)
            finally:
                candidate.unlink(missing_ok=True)
            print(target.relative_to(ROOT))


if __name__ == "__main__":
    main()
