#!/usr/bin/env python3
"""构建《组合数学 2023 真题超详精解与五大盲区押题补丁》（16 页高密紧凑 390 风格）A4 双面 PDF."""

from __future__ import annotations

import argparse
import html
import importlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from typing import Any

from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject

PATCH_DIR = Path(__file__).resolve().parent
REPO_ROOT = PATCH_DIR.parents[2]
KATEX_DIR = REPO_ROOT / "tools" / "vendor" / "katex"
STYLE_CSS = PATCH_DIR / "style.css"
PRINT_DIR = REPO_ROOT / "组合数学" / "print"
DEFAULT_OUTPUT = PRINT_DIR / "组合数学2023真题超详精解与五大盲区押题补丁.pdf"
DEFAULT_CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

A4_W = 595.2755905511812
A4_H = 841.8897637795276
TOTAL_EXPECTED_PAGES = 16

GENERATOR_MODULES = [
    "gen_orig_and_tables",
    "gen_variants_and_back",
]

THEME_META = {
    "theme-orig": {"badge": "2023 真题超详精解", "group": "第一部分：2023 真题全 10 题超详精解（p.1–4）"},
    "theme-tbl": {"badge": "五大盲区暴力速查", "group": "第二部分：2023 真题暴露五大盲区暴力表（p.5–9）"},
    "theme-var": {"badge": "20 道高危升级改题", "group": "第三部分：2023 真题 20 道升级改题超详解（p.10–15）"},
    "theme-back": {"badge": "★ 封底考前防坑清单", "group": "第四部分：封底十大防丢冤枉分清单（p.16）"},
}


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
    raise SystemExit("需要安装 Google Chrome 以渲染 PDF。")


def _verify_katex_vendor() -> tuple[Path, Path, Path]:
    css = KATEX_DIR / "katex.min.css"
    js = KATEX_DIR / "katex.min.js"
    auto = KATEX_DIR / "auto-render.min.js"
    if not (css.is_file() and js.is_file() and auto.is_file() and (KATEX_DIR / "fonts").is_dir()):
        raise SystemExit(f"缺少离线 KaTeX 资源：{KATEX_DIR}")
    return css, js, auto


def load_pages() -> list[dict[str, Any]]:
    if str(PATCH_DIR) not in sys.path:
        sys.path.insert(0, str(PATCH_DIR))
    pages: list[dict[str, Any]] = []
    for mod_name in GENERATOR_MODULES:
        mod = importlib.import_module(mod_name)
        items = mod.generate_pages()
        pages.extend(items)
    pages.sort(key=lambda x: int(x["page_num"]))
    nums = [int(p["page_num"]) for p in pages]
    if nums != list(range(1, TOTAL_EXPECTED_PAGES + 1)):
        raise ValueError(f"页码不完整或重复：实际={nums}，预期=1..{TOTAL_EXPECTED_PAGES}")
    return pages


def _render_sheet_html(page: dict[str, Any]) -> str:
    pnum = int(page["page_num"])
    parity = "sheet-odd" if pnum % 2 == 1 else "sheet-even"
    theme = str(page["theme"])
    sid = html.escape(str(page["id"]))

    if page.get("is_backcover"):
        return (
            f'<section class="sheet {parity} {theme}" data-page="{pnum}" data-id="{sid}">'
            f'<div class="sheet-body">{page["body_html"]}</div>'
            f'<footer class="page-footer">'
            f'<span><strong>《组合数学 2023 真题超详精解与五大盲区押题补丁》</strong>· Python 100% 暴力验算</span>'
            f'<span>第 {pnum} / {TOTAL_EXPECTED_PAGES} 页（封底 · 偶页）</span>'
            f'</footer>'
            f'</section>'
        )

    badge = html.escape(str(page.get("badge", THEME_META[theme]["badge"])))
    title = html.escape(str(page["title"]))
    subtitle = html.escape(str(page.get("subtitle", "")))
    return (
        f'<section class="sheet {parity} {theme}" data-page="{pnum}" data-id="{sid}">'
        f'<header class="page-header">'
        f'<div class="ph-left">'
        f'<span class="ph-badge">{badge}</span>'
        f'<span class="ph-title">{title}</span>'
        f'<span class="ph-sub">{subtitle}</span>'
        f'</div>'
        f'<div class="ph-page">p.{pnum} / {TOTAL_EXPECTED_PAGES}</div>'
        f'</header>'
        f'<div class="sheet-body">{page["body_html"]}</div>'
        f'<footer class="page-footer">'
        f'<span>USST 组合数学（12000431）· 2023 真题与五大盲区加急补丁（第 4 册超薄夹页）· Python 100% 暴力验算</span>'
        f'<span>第 {pnum} 页（{"奇页·左装订" if pnum % 2 == 1 else "偶页·右装订"}）</span>'
        f'</footer>'
        f'</section>'
    )


def _build_document(sheet_htmls: list[str]) -> str:
    katex_css, katex_js, auto_js = _verify_katex_vendor()
    body = "\n".join(sheet_htmls)
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<title>组合数学2023真题超详精解与五大盲区押题补丁</title>
<link rel="stylesheet" href="{katex_css.resolve().as_uri()}" />
<link rel="stylesheet" href="{STYLE_CSS.resolve().as_uri()}" />
<script defer src="{katex_js.resolve().as_uri()}"></script>
<script defer src="{auto_js.resolve().as_uri()}"></script>
<script>
document.addEventListener("DOMContentLoaded", function () {{
  if (typeof renderMathInElement === "function") {{
    renderMathInElement(document.body, {{
      delimiters: [
        {{left: "$$", right: "$$", display: true}},
        {{left: "\\\\[", right: "\\\\]", display: true}},
        {{left: "$", right: "$", display: false}},
        {{left: "\\\\(", right: "\\\\)", display: false}}
      ],
      throwOnError: false,
      strict: "ignore",
      ignoredTags: ["script", "noscript", "style", "textarea", "pre", "code", "svg"]
    }});
  }}
}});

window.addEventListener("load", function () {{
  document.querySelectorAll("section.sheet").forEach(function (sheet) {{
    var pnum = sheet.getAttribute("data-page") || "?";
    var sid = sheet.getAttribute("data-id") || "?";
    var alerts = [];
    var targets = [sheet];
    sheet.querySelectorAll(".sheet-body, .pcard, .panel").forEach(function (el) {{
      targets.push(el);
    }});
    targets.forEach(function (el) {{
      var sh = Math.ceil(el.scrollHeight);
      var ch = Math.ceil(el.clientHeight);
      var sw = Math.ceil(el.scrollWidth);
      var cw = Math.ceil(el.clientWidth);
      var tag = el.className.split(" ")[0] || "el";
      if (sh > ch + 4) alerts.push("V:" + tag + ":" + sh + ">" + ch);
      if (sw > cw + 6) alerts.push("H:" + tag + ":" + sw + ">" + cw);
    }});
    if (alerts.length > 0) {{
      var div = document.createElement("div");
      div.className = "overflow-sentinel";
      div.textContent = "OVERFLOW_ALERT|p=" + pnum + "|id=" + sid + "|" + alerts.slice(0, 6).join(",");
      sheet.appendChild(div);
    }}
  }});
}});
</script>
</head>
<body>
{body}
</body>
</html>
"""


def build_pdf(output_path: Path = DEFAULT_OUTPUT, allow_overflow: bool = False) -> Path:
    chrome = _find_chrome()
    _verify_katex_vendor()
    pages = load_pages()
    doc_html = _build_document([_render_sheet_html(p) for p in pages])
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with TemporaryDirectory(prefix="patch2023-") as tmp_dir:
        tmp = Path(tmp_dir)
        html_path = tmp / "patch2023.html"
        raw_pdf = tmp / "patch2023_raw.pdf"
        html_path.write_text(doc_html, encoding="utf-8")

        res = subprocess.run(
            [
                chrome,
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--allow-file-access-from-files",
                "--no-pdf-header-footer",
                "--virtual-time-budget=15000",
                f"--print-to-pdf={raw_pdf}",
                html_path.resolve().as_uri(),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode != 0 or not raw_pdf.is_file():
            raise RuntimeError(f"Chrome 渲染失败:\n{res.stderr}")

        reader = PdfReader(raw_pdf)
        if len(reader.pages) != len(pages):
            raise ValueError(f"页数不符：预期 {len(pages)} 页，实际 {len(reader.pages)} 页")

        writer = PdfWriter()
        overflows: list[str] = []
        for pdf_page, spec in zip(reader.pages, pages):
            pdf_page.mediabox.lower_left = (0, 0)
            pdf_page.mediabox.upper_right = (A4_W, A4_H)
            pdf_page.cropbox.lower_left = (0, 0)
            pdf_page.cropbox.upper_right = (A4_W, A4_H)
            txt = pdf_page.extract_text() or ""
            if "KaTeX parse error" in txt:
                raise ValueError(f"p.{spec['page_num']} ({spec['id']}) 检测到 KaTeX parse error！")
            if "OVERFLOW_ALERT" in txt:
                for line in txt.splitlines():
                    if "OVERFLOW_ALERT" in line:
                        overflows.append(line.strip())
            writer.add_page(pdf_page)

        if overflows:
            print("⚠️ 检测到 DOM 溢出：")
            for o in overflows:
                print("  ", o)
            if not allow_overflow:
                raise SystemExit(f"中止：共 {len(overflows)} 处溢出")

        # 二级书签
        group_nodes: dict[str, Any] = {}
        bm_cnt = 0
        for p in pages:
            pidx = int(p["page_num"]) - 1
            theme = str(p["theme"])
            if theme not in group_nodes:
                group_nodes[theme] = writer.add_outline_item(title=THEME_META[theme]["group"], page_number=pidx)
                bm_cnt += 1
            writer.add_outline_item(
                title=f"p.{p['page_num']} · {p['title']}",
                page_number=pidx,
                parent=group_nodes[theme],
            )
            bm_cnt += 1

        writer.add_metadata(
            {
                "/Title": "组合数学2023真题超详精解与五大盲区押题补丁",
                "/Author": "USST 组合数学开卷速查工程",
                "/Subject": "2023真题10题超详精解 + 五大盲区暴力速查表 + 20道高危升级改题",
            }
        )
        writer.create_viewer_preferences()
        writer.viewer_preferences.duplex = NameObject("/DuplexFlipLongEdge")
        writer.viewer_preferences.print_scaling = NameObject("/None")

        with output_path.open("wb") as fh:
            writer.write(fh)

    size_mb = output_path.stat().st_size / (1024 * 1024)
    print(f"✅ 构建完成：{output_path} | {len(pages)} 页（8 张双面 A4）| {size_mb:.2f} MB | 书签 {bm_cnt} | 溢出 0")
    return output_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("-o", "--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--allow-overflow", action="store_true")
    args = parser.parse_args()
    build_pdf(output_path=args.output, allow_overflow=args.allow_overflow)
