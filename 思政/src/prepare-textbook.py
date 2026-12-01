# /// script
# requires-python = ">=3.11"
# dependencies = ["pypdf"]
# ///
"""Keep the downloaded textbook and label its numbered pages for the print pack."""

import argparse
from hashlib import file_digest
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from pypdf import PdfReader, PdfWriter
from pypdf.constants import PageLabelStyle


ORIGINALS = Path(__file__).resolve().parent.parent / "references" / "原件"
ORIGINAL = ORIGINALS / "高教社2024版教材-下载原件.pdf"
LABELLED = ORIGINALS / "高教社2024版教材-印刷页标记.pdf"


def checksum(path):
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, nargs="?", default=ORIGINAL, help="下载完成的教材 PDF")
    parser.add_argument("--first", type=int, required=True, help="印刷第 1 页对应的 PDF 页序（从 1 起）")
    parser.add_argument("--last", type=int, required=True, help="最后一个印刷页号")
    args = parser.parse_args()

    if args.source.suffix.lower() != ".pdf" or not args.source.is_file():
        parser.error("请指定下载完成的 PDF")
    reader = PdfReader(args.source)
    first = args.first - 1
    last = first + args.last - 1
    if not 0 <= first <= last < len(reader.pages):
        parser.error("印刷页范围超出原 PDF")

    ORIGINALS.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=ORIGINALS) as directory:
        staging = Path(directory)
        if ORIGINAL.exists():
            if args.source.resolve() != ORIGINAL and checksum(ORIGINAL) != checksum(args.source):
                parser.error(f"原件目录已有不同的文件：{ORIGINAL.name}")
        else:
            original = staging / ORIGINAL.name
            copyfile(args.source, original)
            original.replace(ORIGINAL)

        writer = PdfWriter(clone_from=reader)
        if first:
            writer.set_page_label(0, first - 1, prefix="卷首–")
        writer.set_page_label(first, last, style=PageLabelStyle.DECIMAL, start=1)
        if last + 1 < len(reader.pages):
            writer.set_page_label(last + 1, len(reader.pages) - 1, prefix="卷末–")
        labelled = staging / LABELLED.name
        writer.write(labelled)
        result = PdfReader(labelled).page_labels
        if result[first:last + 1] != [str(number) for number in range(1, args.last + 1)]:
            raise ValueError("教材副本的印刷页标记有误")
        labelled.replace(LABELLED)
    print(f"教材原件 {ORIGINAL.name} · {len(reader.pages)} 个 PDF 页 · 印刷第 1–{args.last} 页")


if __name__ == "__main__":
    main()
