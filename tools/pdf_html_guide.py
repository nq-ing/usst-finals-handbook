"""Render HTML+SVG+KaTeX quick-reference guides to vector A4 PDFs via Headless Chrome."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

from pypdf import PdfReader, PdfWriter
from reportlab.lib.pagesizes import A4

WIDTH, HEIGHT = A4
TOOLS_DIR = Path(__file__).resolve().parent
KATEX_DIR = TOOLS_DIR / "vendor" / "katex"
DEFAULT_CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

_SHEET_OPEN_RE = re.compile(r"<section\b([^>]*\bclass\s*=\s*(['\"])[^'\"]*\bsheet\b[^'\"]*\2[^>]*)>", re.IGNORECASE)
_BOOKMARK_ATTR_RE = re.compile(r"""\bdata-bookmark\s*=\s*(['"])(.*?)\1""", re.IGNORECASE)
_CLASS_ATTR_RE = re.compile(r"""\bclass\s*=\s*(['"])(.*?)\1""", re.IGNORECASE)
_REF_RE = re.compile(r"\{\{(ref|refnum):([a-zA-Z0-9_-]+):(\d+)(?:-(\d+))?\}\}")
_ANY_PLACEHOLDER_RE = re.compile(r"\{\{[^}]+\}\}")


def _find_chrome() -> str:
    env_chrome = os.getenv("CHROME_BIN")
    if env_chrome and Path(env_chrome).is_file():
        return env_chrome
    if DEFAULT_CHROME.is_file():
        return str(DEFAULT_CHROME)
    for name in ("google-chrome", "chromium", "chromium-browser"):
        found = shutil.which(name)
        if found:
            return found
    raise SystemExit("渲染 HTML 速查 PDF 需要安装 Google Chrome（/Applications/Google Chrome.app）。")


def _load_guide_spec(source: Path) -> tuple[str, Path | None, list[Path], int | None]:
    """Return (title, stylesheet_path, part_html_paths, expected_pages)."""
    if source.suffix == ".json":
        spec = json.loads(source.read_text(encoding="utf-8"))
        base = source.parent
        title = spec.get("title", source.stem)
        stylesheet = base / spec["stylesheet"] if spec.get("stylesheet") else None
        parts = [base / part for part in spec["parts"]]
        expected = spec.get("expected_pages")
        return title, stylesheet, parts, expected
    if source.suffix == ".html":
        sibling_css = source.parent / "style.css"
        return source.stem, sibling_css if sibling_css.is_file() else None, [source], None
    raise ValueError(f"{source}: 不支持的 HTML 速查入口格式")


def _read_parts_html(source: Path) -> tuple[str, Path | None, str, int | None]:
    title, stylesheet, parts, expected = _load_guide_spec(source)
    missing = [str(p) for p in parts if not p.is_file()]
    if missing:
        raise FileNotFoundError(f"HTML 速查缺少分片文件: {', '.join(missing)}")
    if stylesheet is not None and not stylesheet.is_file():
        raise FileNotFoundError(f"HTML 速查缺少样式表: {stylesheet}")
    combined = "\n".join(part.read_text(encoding="utf-8") for part in parts)
    return title, stylesheet, combined, expected


def count_html_guide_pages(source: Path) -> int:
    """Count `<section class="sheet ...">` pages without invoking Chrome."""
    _, _, body, expected = _read_parts_html(source)
    count = len(_SHEET_OPEN_RE.findall(body))
    if not count:
        raise ValueError(f"{source}: 未找到任何 <section class=\"sheet\"> 页面")
    if expected is not None and count != expected:
        raise ValueError(f"{source}: 预期 {expected} 页速查，实际找到 {count} 个 .sheet")
    return count


def extract_html_guide_bookmarks(source: Path) -> list[tuple[int, str]]:
    """Extract optional `data-bookmark` labels from each `.sheet` in order."""
    _, _, body, _ = _read_parts_html(source)
    bookmarks: list[tuple[int, str]] = []
    for idx, match in enumerate(_SHEET_OPEN_RE.finditer(body), start=1):
        attrs = match.group(1)
        bm = _BOOKMARK_ATTR_RE.search(attrs)
        if bm and bm.group(2).strip():
            bookmarks.append((idx, bm.group(2).strip()))
    return bookmarks


def resolve_html_refs(html_text: str, sections: dict | None, *, source_name: str = "html-guide") -> str:
    """Replace `{{ref:section_id:page[-end]}}` and `{{refnum:...}}` with final combined PDF pages."""
    def _replace(match: re.Match[str]) -> str:
        kind, sec_id, first_s, last_s = match.groups()
        first = int(first_s)
        last = int(last_s) if last_s else first
        if last < first:
            raise ValueError(f"{source_name}: 倒序跨节引用 {match.group(0)}")
        if sections is None:
            num_str = str(first) if first == last else f"{first}–{last}"
        else:
            if sec_id not in sections:
                raise ValueError(f"{source_name}: 未知跨节引用目标 '{sec_id}' ({match.group(0)})")
            sec = sections[sec_id]
            p1 = sec.page(first) + 1
            p2 = sec.page(last) + 1
            num_str = str(p1) if p1 == p2 else f"{p1}–{p2}"
        return f"p.{num_str}" if kind == "ref" else num_str

    resolved = _REF_RE.sub(_replace, html_text)
    leftover = _ANY_PLACEHOLDER_RE.findall(resolved)
    if leftover:
        raise ValueError(f"{source_name}: 存在无法解析的模板占位符: {', '.join(leftover[:5])}")
    return resolved


def _inject_duplex_classes(body_html: str, *, start_page: int, duplex: bool) -> tuple[str, int]:
    """Tag each `<section class="sheet ...">` with `sheet-odd`/`sheet-even` and page metadata."""
    counter = 0

    def _annotate(match: re.Match[str]) -> str:
        nonlocal counter
        counter += 1
        combined_page = start_page + counter - 1
        attrs = match.group(1)
        parity = ("sheet-odd" if combined_page % 2 else "sheet-even") if duplex else "sheet-single"

        def _add_cls(cls_match: re.Match[str]) -> str:
            quote, classes = cls_match.group(1), cls_match.group(2)
            tokens = [t for t in classes.split() if t not in {"sheet-odd", "sheet-even", "sheet-single"}]
            tokens.append(parity)
            return f'class={quote}{" ".join(tokens)}{quote}'

        new_attrs = _CLASS_ATTR_RE.sub(_add_cls, attrs, count=1)
        return f'<section{new_attrs} data-local-page="{counter}" data-combined-page="{combined_page}">'

    updated = _SHEET_OPEN_RE.sub(_annotate, body_html)
    return updated, counter


def _verify_katex_vendor() -> tuple[Path, Path, Path]:
    css = KATEX_DIR / "katex.min.css"
    js = KATEX_DIR / "katex.min.js"
    auto = KATEX_DIR / "auto-render.min.js"
    fonts_dir = KATEX_DIR / "fonts"
    if not (css.is_file() and js.is_file() and auto.is_file() and fonts_dir.is_dir()):
        raise SystemExit(
            f"缺少离线 KaTeX 资源（{KATEX_DIR}）。请确保 katex.min.css / katex.min.js / auto-render.min.js 与 fonts/*.woff2 存在。"
        )
    return css, js, auto


def _build_document_html(title: str, stylesheet: Path | None, body_html: str) -> str:
    katex_css, katex_js, auto_js = _verify_katex_vendor()
    style_link = f'<link rel="stylesheet" href="{stylesheet.resolve().as_uri()}">' if stylesheet else ""
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>{title}</title>
<link rel="stylesheet" href="{katex_css.resolve().as_uri()}">
<style>@page {{ size: 210mm 297mm; margin: 0; }}</style>
{style_link}
<script src="{katex_js.resolve().as_uri()}"></script>
<script src="{auto_js.resolve().as_uri()}"></script>
<script>
document.addEventListener("DOMContentLoaded", function () {{
  if (typeof renderMathInElement === "function") {{
    renderMathInElement(document.body, {{
      delimiters: [
        {{ left: "$$", right: "$$", display: true }},
        {{ left: "$", right: "$", display: false }},
        {{ left: "\\\\(", right: "\\\\)", display: false }},
        {{ left: "\\\\[", right: "\\\\]", display: true }}
      ],
      throwOnError: false,
      strict: false,
      ignoredTags: ["script", "noscript", "style", "textarea", "pre", "code", "svg"]
    }});
  }}
}});
</script>
</head>
<body>
{body_html}
</body>
</html>
"""


def _normalize_pdf_to_a4(raw_pdf: Path, target_pdf: Path, expected_pages: int) -> None:
    """Normalize Chrome's rounded A4 mediabox to exact ReportLab A4 and verify page count & KaTeX."""
    reader = PdfReader(raw_pdf)
    if len(reader.pages) != expected_pages:
        raise ValueError(
            f"HTML 速查 Chrome 输出页数不符：预期 {expected_pages} 页，实际 {len(reader.pages)} 页（可能有页面溢出换行！）"
        )
    writer = PdfWriter()
    has_katex_font = False
    for idx, page in enumerate(reader.pages, start=1):
        w = float(page.mediabox.width)
        h = float(page.mediabox.height)
        if abs(w - WIDTH) > 2.0 or abs(h - HEIGHT) > 2.0:
            raise ValueError(f"HTML 速查第 {idx} 页尺寸异常: {w:.2f}×{h:.2f} pt（非 A4）")
        page.mediabox.lower_left = (0, 0)
        page.mediabox.upper_right = (WIDTH, HEIGHT)
        page.cropbox.lower_left = (0, 0)
        page.cropbox.upper_right = (WIDTH, HEIGHT)
        resources = page.get("/Resources")
        if resources and "/Font" in resources:
            for font_ref in resources["/Font"].values():
                font_obj = font_ref.get_object()
                base_font = str(font_obj.get("/BaseFont", ""))
                if "KaTeX" in base_font:
                    has_katex_font = True
        writer.add_page(page)
    # Check that no raw `$...$` math failure or KaTeX error text leaked.
    raw_text = "\n".join(page.extract_text() or "" for page in reader.pages)
    if "KaTeX parse error" in raw_text:
        raise ValueError("HTML 速查存在 KaTeX 公式语法错误（检测到 KaTeX parse error）")
    if "$" in raw_text and not has_katex_font:
        raise ValueError("HTML 速查中的 KaTeX 数学公式未正常渲染（未检测到 KaTeX 字体嵌入）")
    writer.write(target_pdf)


def render_html_guide(
    source: Path,
    target: Path,
    *,
    sections: dict | None = None,
    start_page: int = 1,
    duplex: bool = False,
) -> int:
    """Render an HTML guide manifest or HTML file to an exact A4 PDF at `target`."""
    title, stylesheet, body_html, expected = _read_parts_html(source)
    resolved_body = resolve_html_refs(body_html, sections, source_name=source.name)
    annotated_body, sheet_count = _inject_duplex_classes(resolved_body, start_page=start_page, duplex=duplex)
    if expected is not None and sheet_count != expected:
        raise ValueError(f"{source}: 预期 {expected} 页，实际 {sheet_count} 页")

    doc_html = _build_document_html(title, stylesheet, annotated_body)
    chrome = _find_chrome()
    with TemporaryDirectory(prefix="usst-html-guide-") as tmp_dir:
        tmp = Path(tmp_dir)
        html_path = tmp / "guide.html"
        raw_pdf = tmp / "raw.pdf"
        html_path.write_text(doc_html, encoding="utf-8")
        result = subprocess.run(
            [
                chrome,
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--allow-file-access-from-files",
                "--no-pdf-header-footer",
                "--virtual-time-budget=10000",
                f"--print-to-pdf={raw_pdf}",
                html_path.resolve().as_uri(),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0 or not raw_pdf.is_file():
            raise RuntimeError(
                f"Chrome Headless 渲染 HTML 速查失败（code={result.returncode}）:\n{result.stderr}"
            )
        _normalize_pdf_to_a4(raw_pdf, target, sheet_count)
    return sheet_count
