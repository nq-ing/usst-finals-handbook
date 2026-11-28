#!/usr/bin/env python3
"""Render the Markdown handbooks to searchable A4 PDFs with Pandoc and Chrome."""

import html
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
SOURCES = (
    "courses/combinatorics/quick-reference.md",
    "courses/combinatorics/practice.md",
    "courses/combinatorics/mock-exam.md",
    "courses/combinatorics/solutions.md",
    "courses/computational-intelligence/handbook.md",
    "courses/software-development/handbook.md",
    "courses/political-theory/handbook.md",
)
PAGE_BREAK = "<!-- pagebreak -->"
GITHUB = "https://github.com/nq-ing/usst-finals-handbook/blob/main/"
MAC_CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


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


def render_html(pandoc: str, source: Path, css: str) -> str:
    markdown = source.read_text(encoding="utf-8")
    title = html.escape(markdown.splitlines()[0].removeprefix("# "))
    base = GITHUB + source.parent.relative_to(ROOT).as_posix() + "/"
    sections = []
    for section in markdown.split(PAGE_BREAK):
        body = subprocess.run(
            [pandoc, "--from=gfm+tex_math_dollars", "--to=html5", "--mathml"],
            input=section,
            text=True,
            capture_output=True,
            check=True,
        ).stdout
        sections.append(f'<section class="sheet">{body}</section>')
    body = "\n".join(sections)
    return f"""<!doctype html>
<html lang="zh-Hans">
<meta charset="utf-8">
<base href="{base}">
<title>{title}</title>
<style>{css}</style>
<body>{body}</body>
</html>"""


def main() -> None:
    pandoc = get_pandoc()
    chrome = get_chrome()
    css = ROOT.joinpath("tools", "print.css").read_text(encoding="utf-8")
    with TemporaryDirectory(prefix="usst-finals-") as temporary:
        staging = Path(temporary)
        for entry in SOURCES:
            source = ROOT / entry
            document = staging / "print.html"
            document.write_text(render_html(pandoc, source, css), encoding="utf-8")
            preview = staging / "print.pdf"
            subprocess.run(
                [
                    chrome,
                    "--headless",
                    "--no-first-run",
                    "--no-pdf-header-footer",
                    f"--user-data-dir={staging / 'chrome'}",
                    f"--print-to-pdf={preview}",
                    document.as_uri(),
                ],
                check=True,
            )
            shutil.copyfile(preview, source.with_suffix(".pdf"))
            print(source.with_suffix(".pdf").relative_to(ROOT), flush=True)


if __name__ == "__main__":
    main()
