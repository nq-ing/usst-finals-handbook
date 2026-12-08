#!/usr/bin/env python3
"""构建《组合数学全科可枚举大观与速查周期表》（32 页舒展大字桌边薄册）A4 双面印刷 PDF.

特性：
- 严格 32 页（双面 16 张 A4）：
  - p.1：封面与全书 32 页 1 秒点击跳转总目录 + 3 秒查表法
  - p.2：黄金封二（1–7 格全宇宙 67 棋盘行列指纹 1 秒纯文字速查总表，含 7 组碰撞辨析）
  - p.3–15：板块一（棋盘多项式全宇宙周期表、完整命中分布 h_t、20 大棋盘、分块连乘展开）
  - p.16–18：板块二（错排/部分禁位/双胞胎/相邻四口径/夫妻围坐五口径与命中/禁串拓扑）
  - p.19–22：板块三（1–7 阶 25 棵树与 23 度序列/整数分拆与 Catalan/格路球盒/康托倍数与四算法）
  - p.23–26：板块四（2–5 骰子与五大硬币/有界方程与 25 母函数字典/漂亮整数根与共振/数字 5·0 与 Fib）
  - p.27–31：板块五（Ramsey·彩砖·Schur/15 类鸽巢与小学壳/1–300 素数与欧拉/恒等式与双阶乘/幂次大表）
  - p.32：黄金封底（翻面免掀书超大字杨辉三角 n≤20 + 阶乘 0!–12! + 2^k/3^k 速查条）
- 离线 KaTeX + Headless Chrome 分批渲染 + 自动 DOM 纵/横向溢出拦截 + A4 精确尺寸 + 内部跳转链接 + 二级书签 + 双面长边装订。
"""

from __future__ import annotations

import argparse
import html
import importlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from typing import Any

from pypdf import PdfReader, PdfWriter
from pypdf.annotations import Link
from pypdf.generic import ArrayObject, NameObject

ATLAS_DIR = Path(__file__).resolve().parent
REPO_ROOT = ATLAS_DIR.parents[2]
KATEX_DIR = REPO_ROOT / "tools" / "vendor" / "katex"
STYLE_CSS = ATLAS_DIR / "style.css"
PRINT_DIR = REPO_ROOT / "组合数学" / "print"
DEFAULT_OUTPUT = PRINT_DIR / "组合数学全科可枚举大观与速查周期表.pdf"
DEFAULT_CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

A4_W = 595.2755905511812
A4_H = 841.8897637795276

INTERNAL_GOTO_PREFIX = "http://atlas.local/goto/"
_GOTO_RE = re.compile(r"^http://atlas\.local/goto/(\d+)$")

TOTAL_EXPECTED_PAGES = 32

PART_META: dict[str, dict[str, str]] = {
    "part-cover": {"badge": "封面导航", "name": "封面与全书 1 秒总目录"},
    "part-1": {"badge": "板块一 · 棋盘周期表", "name": "板块一：棋盘多项式全宇宙周期表（p.2–15）"},
    "part-2": {"badge": "板块二 · 排列限制", "name": "板块二：排列限制全景大表（p.16–18）"},
    "part-3": {"badge": "板块三 · 树·分拆·康托", "name": "板块三：标号树 / 分拆 / 格路 / 康托（p.19–22）"},
    "part-4": {"badge": "板块四 · 母函数与递推", "name": "板块四：母函数 / 骰子 / 硬币 / 递推（p.23–26）"},
    "part-5": {"badge": "板块五 · 极值与算术", "name": "板块五：鸽巢 Ramsey / 数论 / 无计算器大表（p.27–32）"},
}

GENERATOR_MODULES = [
    "gen_part1_boards",
    "gen_part2_part3",
    "gen_part4_part5",
]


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
    raise SystemExit("需要安装 Google Chrome 以渲染矢量 PDF。")


def _verify_katex_vendor() -> tuple[Path, Path, Path]:
    css = KATEX_DIR / "katex.min.css"
    js = KATEX_DIR / "katex.min.js"
    auto = KATEX_DIR / "auto-render.min.js"
    fonts_dir = KATEX_DIR / "fonts"
    if not (css.is_file() and js.is_file() and auto.is_file() and fonts_dir.is_dir()):
        raise SystemExit(f"缺少离线 KaTeX 资源：{KATEX_DIR}")
    return css, js, auto


def load_content_pages() -> list[dict[str, Any]]:
    if str(ATLAS_DIR) not in sys.path:
        sys.path.insert(0, str(ATLAS_DIR))
    pages: list[dict[str, Any]] = []
    for mod_name in GENERATOR_MODULES:
        mod = importlib.import_module(mod_name)
        if not hasattr(mod, "generate_pages"):
            raise RuntimeError(f"{mod_name} 缺少 generate_pages() 函数")
        items = mod.generate_pages()
        if not isinstance(items, list):
            raise RuntimeError(f"{mod_name}.generate_pages() 必须返回 list[dict]")
        pages.extend(items)
    pages.sort(key=lambda x: int(x["page_num"]))
    nums = [int(p["page_num"]) for p in pages]
    expected = list(range(2, TOTAL_EXPECTED_PAGES + 1))
    if nums != expected:
        raise ValueError(f"正文页码不完整或有重复：实际={nums}，预期={expected}")
    return pages


def _render_cover_page(content_pages: list[dict[str, Any]]) -> dict[str, Any]:
    by_part: dict[str, list[dict[str, Any]]] = {f"part-{i}": [] for i in range(1, 6)}
    for p in content_pages:
        by_part[p["part"]].append(p)

    def _sec_block(part_key: str, title: str, page_span: str) -> str:
        items_html = []
        for p in by_part[part_key]:
            pnum = int(p["page_num"])
            gold_cls = " gold-row" if pnum in (2, 32) else ""
            prefix = "★ " if pnum in (2, 32) else ""
            sub_txt = html.escape(str(p.get("toc_short", p.get("subtitle", ""))))
            t_txt = html.escape(str(p.get("toc_title", p["title"])))
            items_html.append(
                f'<li class="toc-item{gold_cls}">'
                f'<a href="{INTERNAL_GOTO_PREFIX}{pnum}">'
                f'<span><span class="ti-title">{prefix}{t_txt}</span>'
                f'<span class="ti-sub">{sub_txt}</span></span>'
                f'<span class="ti-pg">p.{pnum}</span>'
                f'</a></li>'
            )
        return (
            f'<div class="toc-section {part_key}">'
            f'<div class="toc-sec-head"><span>{html.escape(title)}</span>'
            f'<span class="pages">{html.escape(page_span)}</span></div>'
            f'<ul class="toc-list">{"".join(items_html)}</ul>'
            f'</div>'
        )

    left_col = (
        _sec_block("part-1", "板块一 · 棋盘多项式全宇宙周期表（含黄金封二）", "p.2–15")
        + _sec_block("part-2", "板块二 · 排列限制全景大表", "p.16–18")
    )
    right_col = (
        _sec_block("part-3", "板块三 · 标号树 / 分拆 / 格路 / 康托", "p.19–22")
        + _sec_block("part-4", "板块四 · 母函数 / 骰子 / 硬币 / 递推", "p.23–26")
        + _sec_block("part-5", "板块五 · 鸽巢 Ramsey / 数论 / 算术（含黄金封底）", "p.27–32")
    )

    body_html = f"""
<div class="cover-hero">
  <div class="cover-kicker">USST 组合数学（12000431）· 纸质开卷期末考 · 第 3 册桌边常驻速查薄册</div>
  <h1 class="cover-title">组合数学全科可枚举大观与速查周期表</h1>
  <p class="cover-subtitle">1–7 格 67 种连通棋盘全宇宙 · 1–6 格完整命中分布 · 全四章 12 大可枚举结构 · 无计算器救命算术大表（Python 100% 暴力验算）</p>
  <div class="cover-pills">
    <span class="cover-pill gold">★ 封二 p.2：67 棋盘指纹 1 秒索引</span>
    <span class="cover-pill gold">★ 封底 p.32：杨辉三角 n≤20 + 阶乘免翻书计算器</span>
    <span class="cover-pill">精确 32 页 = 16 张双面 A4</span>
    <span class="cover-pill">大字舒展排版 · 零跨页截断</span>
  </div>
</div>

<div class="cover-guide-box">
  <div class="guide-step">
    <h4>① 3 秒新棋盘查表法（封二 p.2）</h4>
    任何原创禁格棋盘先拆独立连通块（式 6.4）。每块数出各非空行、列的禁格数并降序排列得指纹（如 <code>(3,2,1)×(2,2,1,1)</code>），<strong>1–7 格必在封二 67 种全宇宙中</strong>；遇红标 <code>⚠ 辨析</code> 组按 1 句口诀秒分；8–10 格删 1 桥格即跌入 1–7 格！
  </div>
  <div class="guide-step g2">
    <h4>② 桌边免手算分工（与前两册配合）</h4>
    <strong>主册 152 页</strong>看原 PPT 与方法；<strong>390 题总册</strong>看完整过程模板；<strong>本册 32 页</strong>直接摊在草稿纸旁——查 $R(C,x)$、命中分布 $h_t$、分块乘积、骰子、素数、$\\varphi(n)$、康托倍数 $c\\cdot k!$、幂次与杨辉三角，彻底消灭无计算器算术失误。
  </div>
  <div class="guide-step g3">
    <h4>③ 黄金封底免掀书用法（封底 p.32）</h4>
    本册双面装订后，<strong>直接把册子翻到背面（p.32）</strong>就是超大字杨辉三角 $\\binom{{n}}{{k}}$（$n\\le 20$）+ $0!\\text{{–}}12!$ + $2^k/3^k$ 速查条；做大题验算时不用翻页，一翻面就是纸质科学计算器！
  </div>
</div>

<div class="toc-grid">
  <div class="toc-col">{left_col}</div>
  <div class="toc-col">{right_col}</div>
</div>
"""
    return {
        "page_num": 1,
        "id": "cover",
        "part": "part-cover",
        "title": "封面与全书 1 秒总目录",
        "subtitle": "全 32 页速查总导航",
        "bookmark_group": "封面导航",
        "body_html": body_html,
        "is_cover": True,
    }


def _render_sheet_html(page: dict[str, Any]) -> str:
    pnum = int(page["page_num"])
    parity = "sheet-odd" if pnum % 2 == 1 else "sheet-even"
    part = str(page["part"])
    sid = html.escape(str(page["id"]))

    if page.get("is_cover"):
        return (
            f'<section class="sheet {parity} {part}" data-page="{pnum}" data-id="{sid}">'
            f'<div class="sheet-body">{page["body_html"]}</div>'
            f'<div class="page-footer">'
            f'<span><strong>《组合数学全科可枚举大观与速查周期表》</strong>· USST 2026-12-08 开卷考第 3 册</span>'
            f'<span>第 1 / {TOTAL_EXPECTED_PAGES} 页（封面 · 奇页）</span>'
            f'</div>'
            f'</section>'
        )

    if page.get("is_backcover"):
        return (
            f'<section class="sheet {parity} {part}" data-page="{pnum}" data-id="{sid}">'
            f'<div class="sheet-body">{page["body_html"]}</div>'
            f'<div class="page-footer">'
            f'<span><strong>【黄金封底】</strong>直接翻面免掀书使用 · 组合数对称律 $\\binom{{n}}{{k}}=\\binom{{n}}{{n-k}}$ · Python 100% 精确验算</span>'
            f'<span>第 {pnum} / {TOTAL_EXPECTED_PAGES} 页（封底 · 偶页）</span>'
            f'</div>'
            f'</section>'
        )

    badge = html.escape(str(page.get("badge", PART_META[part]["badge"])))
    title = html.escape(str(page["title"]))
    subtitle = html.escape(str(page.get("subtitle", "")))
    footer_note = str(page.get("footer_note", "USST 组合数学（12000431）第 3 册《全科可枚举大观与速查周期表》· Python 100% 暴力验算"))

    return (
        f'<section class="sheet {parity} {part}" data-page="{pnum}" data-id="{sid}">'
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
        f'<span>{footer_note}</span>'
        f'<span>第 {pnum} 页（{"奇页·左装订" if pnum % 2 == 1 else "偶页·右装订"}）</span>'
        f'</footer>'
        f'</section>'
    )


def _build_batch_document(doc_title: str, sheet_htmls: list[str]) -> str:
    katex_css, katex_js, auto_js = _verify_katex_vendor()
    body = "\n".join(sheet_htmls)
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<title>{html.escape(doc_title)}</title>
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
  var sheets = document.querySelectorAll("section.sheet");
  sheets.forEach(function (sheet) {{
    var pnum = sheet.getAttribute("data-page") || "?";
    var sid = sheet.getAttribute("data-id") || "?";
    var alerts = [];
    var targets = [sheet];
    sheet.querySelectorAll(".sheet-body, .board-card, .big-card, .panel").forEach(function (el) {{
      targets.push(el);
    }});
    targets.forEach(function (el) {{
      var sh = Math.ceil(el.scrollHeight);
      var ch = Math.ceil(el.clientHeight);
      var sw = Math.ceil(el.scrollWidth);
      var cw = Math.ceil(el.clientWidth);
      var tag = el.className.split(" ")[0] || "el";
      if (sh > ch + 4) {{
        alerts.push("V:" + tag + ":" + sh + ">" + ch);
      }}
      if (sw > cw + 6) {{
        alerts.push("H:" + tag + ":" + sw + ">" + cw);
      }}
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


def _render_batch_pdf(
    chrome: str,
    batch_idx: int,
    batch_pages: list[dict[str, Any]],
    out_pdf: Path,
) -> tuple[int, list[str]]:
    sheet_htmls = [_render_sheet_html(p) for p in batch_pages]
    doc_html = _build_batch_document(f"组合数学全科可枚举大观与速查周期表 - Batch {batch_idx}", sheet_htmls)
    with TemporaryDirectory(prefix=f"atlas-batch-{batch_idx}-") as tmp_dir:
        tmp = Path(tmp_dir)
        html_path = tmp / f"batch_{batch_idx:02d}.html"
        raw_pdf = tmp / f"batch_{batch_idx:02d}_raw.pdf"
        html_path.write_text(doc_html, encoding="utf-8")

        result = subprocess.run(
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
        if result.returncode != 0 or not raw_pdf.is_file():
            raise RuntimeError(f"Batch {batch_idx} Chrome 渲染失败:\n{result.stderr}")

        reader = PdfReader(raw_pdf)
        expected = len(batch_pages)
        if len(reader.pages) != expected:
            raise ValueError(
                f"Batch {batch_idx} 页数不符：预期 {expected} 页（p.{batch_pages[0]['page_num']}–{batch_pages[-1]['page_num']}），"
                f"实际输出 {len(reader.pages)} 页！"
            )

        writer = PdfWriter()
        overflow_hits: list[str] = []
        for local_i, (pdf_page, page_spec) in enumerate(zip(reader.pages, batch_pages), start=1):
            w = float(pdf_page.mediabox.width)
            h = float(pdf_page.mediabox.height)
            if abs(w - A4_W) > 2.5 or abs(h - A4_H) > 2.5:
                raise ValueError(f"p.{page_spec['page_num']} 尺寸异常: {w:.2f}×{h:.2f}")
            pdf_page.mediabox.lower_left = (0, 0)
            pdf_page.mediabox.upper_right = (A4_W, A4_H)
            pdf_page.cropbox.lower_left = (0, 0)
            pdf_page.cropbox.upper_right = (A4_W, A4_H)

            txt = pdf_page.extract_text() or ""
            if "KaTeX parse error" in txt:
                raise ValueError(f"p.{page_spec['page_num']} ({page_spec['id']}) 检测到 KaTeX parse error！")
            if "OVERFLOW_ALERT" in txt:
                for line in txt.splitlines():
                    if "OVERFLOW_ALERT" in line:
                        overflow_hits.append(line.strip())
            writer.add_page(pdf_page)

        with out_pdf.open("wb") as fh:
            writer.write(fh)
        return expected, overflow_hits


def _rewrite_internal_goto_links(writer: PdfWriter, total_pages: int) -> int:
    converted = 0
    for page_idx, page in enumerate(writer.pages):
        annots = page.get("/Annots")
        if not annots:
            continue
        new_links: list[tuple[tuple[float, float, float, float], int]] = []
        keep_annots = ArrayObject()
        for ref in annots:
            obj = ref.get_object()
            uri_match = None
            if obj.get("/Subtype") == "/Link":
                action = obj.get("/A")
                if action and "/URI" in action:
                    uri_match = _GOTO_RE.match(str(action["/URI"]))
            if uri_match:
                target_1based = int(uri_match.group(1))
                if 1 <= target_1based <= total_pages:
                    r = obj.get("/Rect")
                    new_links.append(((float(r[0]), float(r[1]), float(r[2]), float(r[3])), target_1based - 1))
                    converted += 1
                    continue
            keep_annots.append(ref)
        if new_links:
            if len(keep_annots) > 0:
                page[NameObject("/Annots")] = keep_annots
            else:
                del page[NameObject("/Annots")]
            for rect, target_idx in new_links:
                writer.add_annotation(
                    page_number=page_idx,
                    annotation=Link(rect=rect, border=[0, 0, 0], target_page_index=target_idx),
                )
    return converted


def _inject_bookmarks(writer: PdfWriter, all_pages: list[dict[str, Any]]) -> int:
    count = 0
    part_nodes: dict[str, Any] = {}
    for p in all_pages:
        pidx = int(p["page_num"]) - 1
        part = str(p["part"])
        if part == "part-cover":
            writer.add_outline_item(title="封面与全书 1 秒总目录", page_number=0)
            count += 1
            continue
        if part not in part_nodes:
            part_nodes[part] = writer.add_outline_item(title=PART_META[part]["name"], page_number=pidx)
            count += 1
        writer.add_outline_item(
            title=f"p.{p['page_num']} · {p['title']}",
            page_number=pidx,
            parent=part_nodes[part],
        )
        count += 1
    return count


def build_atlas(output_path: Path = DEFAULT_OUTPUT, batch_size: int = 16, allow_overflow: bool = False) -> Path:
    chrome = _find_chrome()
    _verify_katex_vendor()
    content_pages = load_content_pages()
    cover_page = _render_cover_page(content_pages)
    all_pages = [cover_page] + content_pages
    assert len(all_pages) == TOTAL_EXPECTED_PAGES, f"总页数必须为 {TOTAL_EXPECTED_PAGES}，实际 {len(all_pages)}"

    output_path.parent.mkdir(parents=True, exist_ok=True)
    all_overflows: list[str] = []

    with TemporaryDirectory(prefix="atlas-merge-") as merge_tmp:
        merge_dir = Path(merge_tmp)
        batch_pdfs: list[Path] = []
        for idx in range(0, len(all_pages), batch_size):
            b_idx = idx // batch_size + 1
            b_pages = all_pages[idx : idx + batch_size]
            b_pdf = merge_dir / f"batch_{b_idx:02d}.pdf"
            cnt, ov = _render_batch_pdf(chrome, b_idx, b_pages, b_pdf)
            print(f"[Batch {b_idx}] 渲染成功: {cnt} 页 (p.{b_pages[0]['page_num']}–{b_pages[-1]['page_num']}), 溢出={len(ov)}")
            all_overflows.extend(ov)
            batch_pdfs.append(b_pdf)

        if all_overflows:
            print("⚠️ 检测到 DOM 溢出告警：")
            for hit in all_overflows:
                print("  ", hit)
            if not allow_overflow:
                raise SystemExit(f"构建中止：共 {len(all_overflows)} 处溢出，请调优布局后重试（或传 --allow-overflow 预览）。")

        writer = PdfWriter()
        for b_pdf in batch_pdfs:
            r = PdfReader(b_pdf)
            for pg in r.pages:
                writer.add_page(pg)

        link_cnt = _rewrite_internal_goto_links(writer, len(all_pages))
        bm_cnt = _inject_bookmarks(writer, all_pages)
        writer.add_metadata(
            {
                "/Title": "组合数学全科可枚举大观与速查周期表",
                "/Author": "USST 组合数学开卷速查工程",
                "/Subject": "USST 12000431 组合数学期末开卷考第3册（32页双面桌边速查周期表）",
            }
        )
        writer.create_viewer_preferences()
        writer.viewer_preferences.duplex = NameObject("/DuplexFlipLongEdge")
        writer.viewer_preferences.print_scaling = NameObject("/None")

        with output_path.open("wb") as fh:
            writer.write(fh)

    size_mb = output_path.stat().st_size / (1024 * 1024)
    print(f"✅ 构建完成：{output_path} | {len(all_pages)} 页（16 张双面 A4）| {size_mb:.2f} MB | 内链 {link_cnt} | 书签 {bm_cnt}")
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description="构建《组合数学全科可枚举大观与速查周期表》32 页 PDF")
    parser.add_argument("-o", "--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--allow-overflow", action="store_true")
    args = parser.parse_args()
    build_atlas(output_path=args.output, batch_size=args.batch_size, allow_overflow=args.allow_overflow)


if __name__ == "__main__":
    main()
