#!/usr/bin/env python3
"""Render the Markdown handbooks to searchable A4 PDFs with Pandoc and Chrome."""

from dataclasses import dataclass
import html
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from urllib.parse import urljoin

from pypdf import PdfReader, PdfWriter

ROOT = Path(__file__).resolve().parents[1]
PAGE_BREAK = "<!-- pagebreak -->"
GITHUB = "https://github.com/nq-ing/usst-finals-handbook/blob/main/"
MAC_CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
MATH = "组合数学"
BLUE = "#1958a3"
TEAL = "#007569"
PURPLE = "#6643a5"
ORANGE = "#9c4b0f"
WINE = "#9b3152"
OLIVE = "#516e24"


@dataclass(frozen=True)
class Section:
    label: str
    keywords: str
    color: str


@dataclass(frozen=True)
class Document:
    source: str
    course: str
    sections: tuple[Section, ...]


DOCUMENTS = (
    Document("courses/combinatorics/quick-reference.md", MATH, (
        Section("相对限制", "捆绑、插空、交换对称", BLUE),
        Section("禁位错排", "绝对禁位、容斥、固定点", TEAL),
        Section("棋盘化简", "棋盘多项式、分块、选格", PURPLE),
        Section("圆桌命中", "夫妻围坐、间隙、恰好命中", ORANGE),
    )),
    Document("courses/combinatorics/practice.md", MATH, (
        Section("专题题目", "练习 1–6 · 建模、棋盘、圆桌", BLUE),
    )),
    Document("courses/combinatorics/mock-exam.md", MATH, (
        Section("前五题", "第 1–5 题 · 先后、错排、容斥、分块", BLUE),
        Section("后五题", "第 6–10 题 · 棋盘递推、命中、圆桌", PURPLE),
    )),
    Document("courses/combinatorics/solutions.md", MATH, (
        Section("专题解答", "练习 1–6、限时卷第 1–2 题评分", BLUE),
        Section("卷中解答", "第 3–8 题 · 错排、容斥、棋盘、圆桌", PURPLE),
        Section("卷末解答", "第 9–10 题 · 六位偶数、连块位置", ORANGE),
    )),
    Document("courses/computational-intelligence/handbook.md", "计算智能及其应用", (
        Section("搜索优化", "答题框架、遗传算法、粒子群", TEAL),
        Section("推理评估", "模糊控制、神经网络、分类指标", BLUE),
    )),
    Document("courses/software-development/handbook.md", "软件开发理论与技术", (
        Section("需求设计", "用例、模块、时序、ATM 场景", PURPLE),
        Section("测试过程", "等价类、边界值、覆盖、开发过程", TEAL),
    )),
    Document("courses/political-theory/handbook.md", "新时代中国特色社会主义理论与实践", (
        Section("章节定位", "参考版导论和第 1–10 章、题库索引", WINE),
        Section("论述答题", "设问类型、答题提纲、材料分析", OLIVE),
    )),
)


def get_pandoc() -> str:
    if pandoc := shutil.which("pandoc"):
        return pandoc
    try:
        import pypandoc
    except ImportError as error:
        raise SystemExit("Install Pandoc or run with pypandoc-binary.") from error
    return pypandoc.get_pandoc_path()


def get_chrome() -> str:
    if chrome := os.environ.get("CHROME_BIN"):
        return chrome
    for name in ("google-chrome", "chromium", "chromium-browser"):
        if chrome := shutil.which(name):
            return chrome
    if MAC_CHROME.is_file():
        return str(MAC_CHROME)
    raise SystemExit("Install Chrome/Chromium or set CHROME_BIN.")


def style(section: Section) -> str:
    return f'--accent:{section.color}'


def render_contents(sections: tuple[Section, ...]) -> str:
    items = [
        f'<a href="#page-{i}" style="{style(section)}">'
        f'<strong>{html.escape(section.label)}</strong><b>第 {i} 页</b>'
        f'<span>{html.escape(section.keywords)}</span></a>'
        for i, section in enumerate(sections, start=1)
    ]
    return '<nav class="contents" aria-label="目录与关键词索引"><h2>目录与关键词索引</h2>' + "".join(items) + "</nav>"


def render_html(pandoc: str, document: Document, css: str) -> str:
    source = ROOT / document.source
    markdown = source.read_text(encoding="utf-8")
    title = html.escape(markdown.splitlines()[0].removeprefix("# "))
    base = GITHUB + source.parent.relative_to(ROOT).as_posix() + "/"
    course_header = json.dumps(document.course, ensure_ascii=False)
    parts = markdown.split(PAGE_BREAK)
    if len(parts) != len(document.sections):
        raise ValueError(f"{source.name}: {len(parts)} sections for {len(document.sections)} tabs")

    sections = []
    for i, (part, section) in enumerate(zip(parts, document.sections), start=1):
        body = subprocess.run(
            [pandoc, "--from=gfm+tex_math_dollars", "--to=html5", "--mathml"],
            input=part,
            text=True,
            capture_output=True,
            check=True,
        ).stdout
        body = re.sub(
            r'<a href="([^"]+)"',
            lambda match: f'<a href="{html.escape(urljoin(base, html.unescape(match[1])), quote=True)}"',
            body,
        )
        if i == 1:
            before, separator, after = body.partition("</p>")
            if not separator:
                raise ValueError(f"{source.name}: add a subtitle before the table of contents")
            body = before + separator + render_contents(document.sections) + after

        offset = 16 + (i - 1) * 26
        tab = (
            f'<aside class="page-tab" style="top:{offset}mm">'
            f'<span>{i:02}</span><strong>{html.escape(section.label)}</strong></aside>'
        )
        sections.append(
            f'<section id="page-{i}" class="sheet" style="{style(section)}">{tab}{body}</section>'
        )
    body = "\n".join(sections)
    return f"""<!doctype html>
<html lang="zh-Hans">
<meta charset="utf-8">
<title>{title}</title>
<style>{css}
@page {{ @top-left {{ content: {course_header}; }} }}</style>
<body>{body}</body>
</html>"""


def add_bookmarks(source: Path, destination: Path, document: Document) -> None:
    reader = PdfReader(source)
    if len(reader.pages) != len(document.sections):
        raise ValueError(f"{document.source}: expected {len(document.sections)} A4 pages, got {len(reader.pages)}")

    writer = PdfWriter(clone_from=reader)
    for i, section in enumerate(document.sections):
        color = tuple(int(section.color[start:start+2], 16) / 255 for start in (1, 3, 5))
        writer.add_outline_item(f"{section.label} · 第 {i + 1} 页", i, color=color)
    with destination.open("wb") as output:
        writer.write(output)


def main() -> None:
    pandoc = get_pandoc()
    chrome = get_chrome()
    css = ROOT.joinpath("tools", "print.css").read_text(encoding="utf-8")
    with TemporaryDirectory(prefix="usst-finals-") as temporary:
        staging = Path(temporary)
        rendered = []
        for i, document in enumerate(DOCUMENTS):
            html_path = staging / "print.html"
            html_path.write_text(render_html(pandoc, document, css), encoding="utf-8")
            preview = staging / f"chrome-{i}.pdf"
            subprocess.run(
                [
                    chrome,
                    "--headless",
                    "--no-first-run",
                    "--no-pdf-header-footer",
                    f"--user-data-dir={staging / 'chrome'}",
                    f"--print-to-pdf={preview}",
                    html_path.as_uri(),
                ],
                check=True,
            )
            complete = staging / f"handbook-{i}.pdf"
            add_bookmarks(preview, complete, document)
            target = ROOT.joinpath(document.source).with_suffix(".pdf")
            rendered.append((complete, target))

        for complete, target in rendered:
            shutil.copyfile(complete, target)
            print(target.relative_to(ROOT), flush=True)


if __name__ == "__main__":
    main()
