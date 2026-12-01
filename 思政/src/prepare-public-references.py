# /// script
# requires-python = ">=3.11"
# dependencies = ["pypdf"]
# ///
"""Fetch the three public documents and prepare PDF page labels for printing."""

from hashlib import sha256
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from pypdf import PdfReader, PdfWriter
from pypdf.constants import PageLabelStyle


ORIGINALS = Path(__file__).resolve().parent.parent / "references" / "原件"
SOURCES = (
    (
        "二十大报告-上海普陀.pdf",
        "https://www.shpt.gov.cn/zhengwu/zcwj-ycljdzhzw/2024/107/175512/00c1adadca0f4f349cec0b9c13a86f95.pdf",
        "4433dbaa859bec8a9f770b50f81388dc92e89fbd2e55ed56baa10735f8318fcb",
        62,
    ),
    (
        "理论学习参考第5期-福建省药监局.pdf",
        "https://yjj.scjgj.fujian.gov.cn/ztzl/jgdj/xxyd/202605/P020260526571753964169.pdf",
        "7d6e172066482402958e5798d7d355e98d0acfae36d642d8da8723f95b6e6a36",
        87,
    ),
    (
        "十五五规划纲要-国家发改委.pdf",
        "https://www.ndrc.gov.cn/fggz/fzzlgh/gjfzgh/202603/U020260317369114704096.pdf",
        "29b3c70720b1faff458a123cb29672ee2ee8874a53b6d4a91f402a73f6945027",
        140,
    ),
)


def verify(path, digest, page_count):
    if sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"原件校验值变化，请复核来源和当前页序：{path.name}")
    if len(PdfReader(path).pages) != page_count:
        raise ValueError(f"原件页数异常：{path.name}")


def label_pages(source_name, filename, first_printed, last_printed, staging):
    reader = PdfReader(ORIGINALS / source_name)
    writer = PdfWriter(clone_from=reader)
    writer.set_page_label(first_printed, last_printed, style=PageLabelStyle.DECIMAL, start=1)
    writer.set_page_label(0, first_printed - 1, prefix="卷首–")
    prepared = staging / filename
    writer.write(prepared)
    prepared.replace(ORIGINALS / filename)


def main():
    ORIGINALS.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=ORIGINALS) as temporary:
        staging = Path(temporary)
        for name, url, digest, page_count in SOURCES:
            destination = ORIGINALS / name
            if not destination.is_file():
                download = staging / name
                subprocess.run(
                    ["curl", "-fLsS", "--max-time", "45", "--retry", "2", url, "-o", str(download)],
                    check=True,
                )
                verify(download, digest, page_count)
                download.replace(destination)
            else:
                verify(destination, digest, page_count)
        # The reform collection has one cover page. The plan has a cover and
        # four pages of Roman-numbered contents.
        label_pages(SOURCES[1][0], "三中全会决定-印刷页标记.pdf", 1, 86, staging)
        label_pages(SOURCES[2][0], "十五五规划纲要-印刷页标记.pdf", 5, 139, staging)


if __name__ == "__main__":
    main()
