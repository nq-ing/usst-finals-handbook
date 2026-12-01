#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["Pillow>=9", "reportlab>=4.4,<5"]
# ///
"""Build this course's print pack from the downloaded originals."""

from pathlib import Path
import os
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

SRC = Path(__file__).resolve().parent
COURSE = SRC.parent
ORIGINALS = COURSE / "references" / "原件"
CONVERSIONS = ORIGINALS / "打印转换"
DIAGRAM = "atm-class-diagram.png"
DETAIL_WIDTH = 520
DETAIL_HEIGHT = 730
ACCENT = HexColor("#176d61")
MUTED = HexColor("#41464e")


def register_detail_fonts():
    for name, env, mac in (
        ("Detail", "HANDBOOK_FONT", "STHeiti Light.ttc"),
        ("Detail-Bold", "HANDBOOK_BOLD_FONT", "STHeiti Medium.ttc"),
    ):
        path = os.getenv(env)
        default = Path("/System/Library/Fonts") / mac
        if not path and not default.is_file():
            raise SystemExit(f"请用 {env} 指定简体中文 TrueType 字体。")
        pdfmetrics.registerFont(TTFont(name, path or str(default), subfontIndex=0 if path else 1))


def draw_detail(image, output, title, rows):
    canvas = Canvas(str(output), pagesize=(DETAIL_WIDTH, DETAIL_HEIGHT), invariant=True)
    canvas.setFillColor(ACCENT)
    canvas.setFont("Detail-Bold", 23)
    canvas.drawString(12, 691, title)
    canvas.setFillColor(MUTED)
    canvas.setFont("Detail", 10)
    canvas.drawString(12, 669, "取自个人提交原图。跨区域的连线见完整类图。")
    top = 639
    for row in rows:
        row_bottom = top
        for caption, bounds, left, width in row:
            panel = image.crop(bounds)
            height = width * panel.height / panel.width
            bottom = top - 10 - height
            if bottom < 12 or left + width > DETAIL_WIDTH - 12:
                raise ValueError(f"{title} · {caption} 超出放大页的可用区域")
            canvas.setFillColor(ACCENT)
            canvas.setFont("Detail-Bold", 12)
            canvas.drawString(left, top, caption)
            canvas.drawImage(ImageReader(panel), left, bottom, width=width, height=height)
            row_bottom = min(row_bottom, bottom)
        top = row_bottom - 27
    canvas.save()


def export_diagram(source):
    register_detail_fonts()
    with Image.open(source) as original, TemporaryDirectory(dir=CONVERSIONS) as pending:
        if original.size != (2000, 1880):
            raise ValueError("ATM 类图原始尺寸变化，请重新核对放大区域。")
        image = original.convert("RGB")
        work = Path(pending)
        full = work / "ATM 类图原图.pdf"
        canvas = Canvas(str(full), pagesize=image.size, invariant=True)
        canvas.drawImage(ImageReader(image), 0, 0, width=image.width, height=image.height)
        canvas.save()

        draw_detail(image, work / "ATM 界面与控制放大图.pdf", "业务界面与控制", (
            (("四个业务界面", (766, 624, 1605, 825), 12, 496),),
            (("插卡、读卡、验证密码、取款控制", (98, 826, 974, 1039), 12, 496),),
            (("存款、转账、查询账户信息、退卡控制", (975, 820, 1818, 1039), 12, 496),),
        ))
        draw_detail(image, work / "ATM 实体类与关系放大图.pdf", "实体类与关系图例", (
            (("银行服务器、ATM 机、银行账户", (505, 1154, 1246, 1726), 12, 496),),
            (
                ("类与关系图例", (158, 1629, 432, 1835), 12, 238),
                ("客户", (1015, 247, 1315, 570), 289, 180),
            ),
        ))
        for pdf in work.glob("*.pdf"):
            pdf.replace(CONVERSIONS / pdf.name)


def main():
    if not (ORIGINALS / DIAGRAM).is_file():
        raise SystemExit(f"缺少 {ORIGINALS / DIAGRAM}。下载入口见 references/来源.md。")
    CONVERSIONS.mkdir(exist_ok=True)
    export_diagram(ORIGINALS / DIAGRAM)
    subprocess.run(["uv", "run", COURSE.parent / "tools" / "build-pdfs.py", "--course", COURSE.name],
                   cwd=COURSE.parent, check=True)


if __name__ == "__main__":
    main()
