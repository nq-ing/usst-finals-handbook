#!/usr/bin/env python3
"""构建单本合一总册《组合数学终极预测{N}题》（覆盖 C1–C8 全四章 8 大模块）A4 双面印刷 PDF.

特性：
- 按顺序动态导入全部 7 个生成器（覆盖 C1–C8 共 8 大模块）：
  gen_c1_menage / gen_c2_boards / gen_c3_derangements / gen_c4_c5_relative_pie /
  gen_c6_pigeon_ramsey / gen_c7_gf_recurrence / gen_c8_counting_bijection
  （支持 --only c1|c2|c3|c4|c5|c4c5|c6|c7|c8 局部试跑，默认全量加载）。
- 动态统计 total_problems，自动生成封面大标题、全部页面页眉标题与默认输出文件名
  `组合数学/print/组合数学终极预测{total_problems}题.pdf`。
- 智能排页：layout='single' 占 1 页 .sheet-single；layout='double' 按同模块两两配对占 1 页 .sheet-double
  （严禁跨模块混拼）。
- 分批调用 Headless Chrome (--headless=new) + 离线 KaTeX 渲染，逐批校验：
  1) 精确页数一致；2) 精确 A4 尺寸；3) 零 KaTeX parse error；4) 零 .sheet/.sheet-body/.problem-card 溢出。
- 合并后用 pypdf 注入目录点击跳转内部链接、三级侧边栏书签，以及双面长边翻页 /ViewerPreferences。
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import html
import importlib
import math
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

VOL_DIR = Path(__file__).resolve().parent
REPO_ROOT = VOL_DIR.parents[2]
KATEX_DIR = REPO_ROOT / "tools" / "vendor" / "katex"
STYLE_CSS = VOL_DIR / "style.css"
PRINT_DIR = REPO_ROOT / "组合数学" / "print"
DEFAULT_CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


def default_output_pdf(total_problems: int) -> Path:
    return PRINT_DIR / f"组合数学终极预测{total_problems}题.pdf"


# Exact A4 in PDF points (595.2756 x 841.8898 pt)
A4_W = 595.2755905511812
A4_H = 841.8897637795276

TOC_ROWS_PER_PAGE = 36
INTERNAL_GOTO_PREFIX = "http://vol1.local/goto/"
_GOTO_RE = re.compile(r"^http://vol1\.local/goto/(\d+)$")

GENERATOR_SPECS: list[tuple[str, tuple[str, ...]]] = [
    ("gen_c1_menage", ("c1",)),
    ("gen_c2_boards", ("c2",)),
    ("gen_c3_derangements", ("c3",)),
    ("gen_c4_c5_relative_pie", ("c4", "c5", "c4c5")),
    ("gen_c6_pigeon_ramsey", ("c6",)),
    ("gen_c7_gf_recurrence", ("c7",)),
    ("gen_c8_counting_bijection", ("c8",)),
]

SINGLE_MODULE_TAGS = {"c1", "c2", "c3", "c4", "c5", "c6", "c7", "c8"}

REQUIRED_KEYS = (
    "id",
    "module",
    "module_title",
    "subfamily",
    "layout",
    "params_tag",
    "title",
    "source_ref",
    "answer_short",
    "statement_html",
    "visual_svg",
    "visual_caption",
    "steps_html",
    "check_html",
)

MODULE_META: dict[str, dict[str, str]] = {
    "C1": {"css": "mod-c1", "chip": "mod-chip-c1", "short": "C1 夫妻围坐", "focus": "男女交替/非交替/圆桌/编号/直线/恰t对/单侧"},
    "C2": {"css": "mod-c2", "chip": "mod-chip-c2", "short": "C2 棋盘多项式", "focus": "式(6.2)-(6.5) 删格拆解/分块/教师排课/红绿骰/命中"},
    "C3": {"css": "mod-c3", "chip": "mod-chip-c3", "short": "C3 错排与固定点", "focus": "完全错排/两轮重分/部分禁位/双胞胎棋盘/阶乘矩"},
    "C4": {"css": "mod-c4", "chip": "mod-chip-c4", "short": "C4 相对禁位", "focus": "连续禁模式例6.2/有向无向圆桌相邻禁位例6.3"},
    "C5": {"css": "mod-c5", "chip": "mod-chip-c5", "short": "C5 容斥基础", "focus": "整除容斥/满射Stirling/欧拉函数/容斥筛素数"},
    "C6": {"css": "mod-c6", "chip": "mod-chip-c6", "short": "C6 鸽巢与Ramsey", "focus": "Ramsey反例与递推/彩砖矩形/几何切割/Schur/比赛/ES"},
    "C7": {"css": "mod-c7", "chip": "mod-chip-c7", "short": "C7 母函数与递推", "focus": "骰子OGF/约束方程与硬币/5与0奇偶状态/特征根与共振"},
    "C8": {"css": "mod-c8", "chip": "mod-chip-c8", "short": "C8 基础计数与双射", "focus": "九人六入口/格路反射Catalan/含0含1余数/Prüfer/康托"},
}


@dataclass
class SheetPlan:
    kind: str  # "cover" | "toc" | "single" | "double"
    page_num: int
    module: str  # "TOC" | "C1" | ...
    module_title: str
    problems: list[dict[str, Any]]
    toc_rows: list[tuple[dict[str, Any], int]] | None = None
    toc_page_idx: int = 0
    toc_page_total: int = 0


# ==================== Chrome & KaTeX Helpers ====================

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
    raise SystemExit("需要安装 Google Chrome（/Applications/Google Chrome.app）以渲染矢量 PDF。")


def _verify_katex_vendor() -> tuple[Path, Path, Path]:
    css = KATEX_DIR / "katex.min.css"
    js = KATEX_DIR / "katex.min.js"
    auto = KATEX_DIR / "auto-render.min.js"
    fonts_dir = KATEX_DIR / "fonts"
    if not (css.is_file() and js.is_file() and auto.is_file() and fonts_dir.is_dir()):
        raise SystemExit(f"缺少离线 KaTeX 资源：{KATEX_DIR}")
    return css, js, auto


# ==================== Problem Loading & Pagination ====================

def load_problems(only_tokens: set[str] | None) -> list[dict[str, Any]]:
    if str(VOL_DIR) not in sys.path:
        sys.path.insert(0, str(VOL_DIR))

    all_probs: list[dict[str, Any]] = []
    for mod_name, tags in GENERATOR_SPECS:
        if only_tokens is not None and not (only_tokens.intersection(tags) or mod_name in only_tokens):
            continue
        mod = importlib.import_module(mod_name)
        if not hasattr(mod, "generate_problems"):
            raise RuntimeError(f"{mod_name} 缺少 generate_problems() 函数")
        items = mod.generate_problems()
        if not isinstance(items, list):
            raise RuntimeError(f"{mod_name}.generate_problems() 必须返回 list[dict]")
        select_all_in_mod = (
            only_tokens is None
            or mod_name in only_tokens
            or any(t in only_tokens for t in tags if t not in SINGLE_MODULE_TAGS)
        )
        for item in items:
            missing = [k for k in REQUIRED_KEYS if k not in item]
            if missing:
                raise ValueError(f"{mod_name} 题目 {item.get('id', '?')} 缺少必需字段: {missing}")
            if not select_all_in_mod:
                m_low = str(item["module"]).lower()
                if m_low not in only_tokens:
                    continue
            all_probs.append(item)

    if not all_probs:
        raise SystemExit("未加载到任何题目，请检查 --only 参数或生成器模块。")

    # 校验题号唯一性
    seen_ids: set[str] = set()
    for p in all_probs:
        pid = str(p["id"])
        if pid in seen_ids:
            raise ValueError(f"检测到重复题号: {pid}")
        seen_ids.add(pid)

    # 统一替换为大白话考场检索标签（剔除晦涩内部符号）
    import plain_tags
    plain_tags.apply_plain_tags(all_probs)
    return all_probs


def plan_sheets(problems: list[dict[str, Any]]) -> tuple[list[SheetPlan], dict[str, int], list[dict[str, Any]]]:
    """生成全书排页计划，返回 (all_sheets, prob_id -> page_num, module_summary_list)."""
    # 1) 按模块分组，保持原模块首次出现顺序
    module_order: list[str] = []
    by_mod: dict[str, list[dict[str, Any]]] = {}
    for p in problems:
        m = str(p["module"]).upper()
        if m not in by_mod:
            module_order.append(m)
            by_mod[m] = []
        by_mod[m].append(p)

    # 2) 先排正文页（尚未分配页码）
    content_drafts: list[tuple[str, str, str, list[dict[str, Any]]]] = []
    for m in module_order:
        mod_probs = by_mod[m]
        mod_title = str(mod_probs[0]["module_title"])
        double_buf: list[dict[str, Any]] = []

        def _flush_double() -> None:
            if double_buf:
                content_drafts.append(("double", m, mod_title, list(double_buf)))
                double_buf.clear()

        for p in mod_probs:
            layout = str(p.get("layout", "single")).strip().lower()
            if layout == "single":
                _flush_double()
                content_drafts.append(("single", m, mod_title, [p]))
            elif layout == "double":
                double_buf.append(p)
                if len(double_buf) == 2:
                    _flush_double()
            else:
                raise ValueError(f"题目 {p['id']} 使用了未知 layout={layout!r}（仅允许 'single' 或 'double'）")
        _flush_double()

    # 3) 构造带子家族分组分隔条的目录项并分页（防分组标题孤立在页底）
    raw_toc_items: list[tuple[Any, ...]] = []
    last_group_key: tuple[str, str] | None = None
    for p in problems:
        m = str(p["module"]).upper()
        sub = str(p.get("subfamily", "")).strip() or str(p["module_title"])
        gkey = (m, sub)
        if gkey != last_group_key:
            mod_short = MODULE_META.get(m, {}).get("short", m)
            raw_toc_items.append(("group", m, f"{mod_short} ｜ {sub}"))
            last_group_key = gkey
        raw_toc_items.append(("prob", p))

    max_rows = TOC_ROWS_PER_PAGE
    toc_raw_chunks: list[list[tuple[Any, ...]]] = []
    cur_chunk: list[tuple[Any, ...]] = []
    for item in raw_toc_items:
        # 若当前页只剩 1 行空间且下一条是分组标题，先换页避免孤立分组行
        if item[0] == "group" and len(cur_chunk) >= max_rows - 1:
            toc_raw_chunks.append(cur_chunk)
            cur_chunk = []
        elif len(cur_chunk) >= max_rows:
            toc_raw_chunks.append(cur_chunk)
            cur_chunk = []
        cur_chunk.append(item)
    if cur_chunk:
        toc_raw_chunks.append(cur_chunk)

    toc_pages = max(1, len(toc_raw_chunks))
    front_count = 1 + toc_pages

    # 4) 给正文页分配精确 1-based 页码，建立题号 -> 页码映射
    prob_page_map: dict[str, int] = {}
    content_sheets: list[SheetPlan] = []
    for idx, (kind, m, mod_title, plist) in enumerate(content_drafts):
        pnum = front_count + idx + 1
        for p in plist:
            prob_page_map[str(p["id"])] = pnum
        content_sheets.append(
            SheetPlan(
                kind=kind,
                page_num=pnum,
                module=m,
                module_title=mod_title,
                problems=plist,
            )
        )

    # 5) 汇总各模块统计（用于封面总览表）
    module_summaries: list[dict[str, Any]] = []
    for m in module_order:
        mod_probs = by_mod[m]
        pages = [prob_page_map[str(p["id"])] for p in mod_probs]
        n_single = sum(1 for p in mod_probs if p["layout"] == "single")
        n_double = sum(1 for p in mod_probs if p["layout"] == "double")
        module_summaries.append({
            "module": m,
            "module_title": mod_probs[0]["module_title"],
            "count": len(mod_probs),
            "start_page": min(pages),
            "end_page": max(pages),
            "page_span": max(pages) - min(pages) + 1,
            "n_single": n_single,
            "n_double": n_double,
        })

    # 6) 构造封面页 + 目录页
    all_sheets: list[SheetPlan] = []
    all_sheets.append(
        SheetPlan(
            kind="cover",
            page_num=1,
            module="TOC",
            module_title="封面与全书总览",
            problems=[],
        )
    )
    for t_idx, raw_chunk in enumerate(toc_raw_chunks):
        resolved_chunk: list[Any] = []
        for item in raw_chunk:
            if item[0] == "group":
                resolved_chunk.append(item)
            else:
                p = item[1]
                resolved_chunk.append(("prob", p, prob_page_map[str(p["id"])]))
        all_sheets.append(
            SheetPlan(
                kind="toc",
                page_num=2 + t_idx,
                module="TOC",
                module_title=f"全书参数速查目录（{t_idx + 1}/{toc_pages}）",
                problems=[],
                toc_rows=resolved_chunk,
                toc_page_idx=t_idx + 1,
                toc_page_total=toc_pages,
            )
        )
    all_sheets.extend(content_sheets)
    return all_sheets, prob_page_map, module_summaries


# ==================== HTML Rendering ====================

def _esc(text: Any) -> str:
    return html.escape(str(text), quote=True)


def _mod_css_class(module: str) -> str:
    return MODULE_META.get(module.upper(), {}).get("css", "mod-toc")


def _mod_chip_class(module: str) -> str:
    return MODULE_META.get(module.upper(), {}).get("chip", "mod-chip-c1")


def _render_running_header(total_problems: int, mod_label: str, param_label: str) -> str:
    return (
        '<header class="running-header">'
        f'<div class="rh-left">组合数学终极预测{total_problems}题</div>'
        '<div class="rh-right">'
        f'<span class="rh-mod">{_esc(mod_label)}</span>'
        f'<span class="rh-param">{_esc(param_label)}</span>'
        '</div>'
        '</header>'
    )


def _render_running_footer(left_note: str, page_num: int, total_pages: int) -> str:
    return (
        '<footer class="running-footer">'
        f'<span class="rf-left">{_esc(left_note)}</span>'
        f'<span class="rf-page">第 {page_num} / {total_pages} 页</span>'
        '</footer>'
    )


def _render_cover_sheet(
    sheet: SheetPlan,
    total_problems: int,
    total_pages: int,
    toc_pages: int,
    module_summaries: list[dict[str, Any]],
) -> str:
    parity = "sheet-odd" if sheet.page_num % 2 == 1 else "sheet-even"
    rows_html: list[str] = []
    for ms in module_summaries:
        m = ms["module"]
        chip_cls = _mod_chip_class(m)
        focus = MODULE_META.get(m, {}).get("focus", "")
        mode_str = (
            "全单页大题"
            if ms["n_double"] == 0
            else ("全双题紧凑" if ms["n_single"] == 0 else f"单页 {ms['n_single']} + 双题 {ms['n_double']}")
        )
        rows_html.append(
            "<tr>"
            f'<td><span class="mod-chip {chip_cls}">{_esc(m)}</span></td>'
            f'<td><strong>{_esc(ms["module_title"])}</strong><span class="mod-focus-sub">{_esc(focus)}</span></td>'
            f'<td style="text-align:center;font-weight:800;">{ms["count"]} 题</td>'
            f'<td style="text-align:center;font-size:7.2pt;color:#334155;">{mode_str}</td>'
            f'<td style="text-align:center;">'
            f'<a class="cover-jump-pill" href="{INTERNAL_GOTO_PREFIX}{ms["start_page"]}">p.{ms["start_page"]}–{ms["end_page"]}</a>'
            "</td>"
            "</tr>"
        )

    toc_jump = f'<a class="cover-jump-pill" href="{INTERNAL_GOTO_PREFIX}2">p.2–{1 + toc_pages}</a>'

    header = _render_running_header(total_problems, "封面与全书总览", f"全书 {total_problems} 题 · 共 {total_pages} 页")
    footer = _render_running_footer(
        f"USST 组合数学（12000431）· 组合数学终极预测{total_problems}题 · 全书数值与反例经 Python 严格验算",
        sheet.page_num,
        total_pages,
    )

    body = (
        '<div class="sheet-body">'
        '<div class="cover-hero">'
        '<span class="cover-kicker">USST 组合数学 (12000431) · 全四章考场开卷终极母题预测总册</span>'
        f'<h1 class="cover-title">组合数学终极预测{total_problems}题</h1>'
        '<p class="cover-subtitle">全四章 PPT 原例邻域笛卡尔积爆破 · 含完整步骤与矢量图示</p>'
        '</div>'
        '<div class="cover-stats">'
        f'<div class="stat-card"><div class="stat-num">{total_problems}</div><div class="stat-label">全书精准预测题数</div></div>'
        f'<div class="stat-card"><div class="stat-num">{len(module_summaries)}</div><div class="stat-label">全四章核心专题模块</div></div>'
        f'<div class="stat-card"><div class="stat-num">{total_pages}</div><div class="stat-label">A4 双面装订总页数</div></div>'
        '<div class="stat-card"><div class="stat-num">100%</div><div class="stat-label">Python 精确验算率</div></div>'
        '</div>'
        '<div class="cover-overview-wrap">'
        f'<h2 class="cover-section-title">全书模块导航与页码总览（参数速查目录见 {toc_jump}）</h2>'
        '<table class="module-overview-table">'
        '<thead><tr><th style="width:8%;">模块</th><th style="width:50%;">专题名称与核心考点覆盖</th>'
        '<th style="width:11%;text-align:center;">题量</th><th style="width:16%;text-align:center;">版式密度</th>'
        '<th style="width:15%;text-align:center;">点击跳转页码</th></tr></thead>'
        f'<tbody>{"".join(rows_html)}</tbody>'
        '</table>'
        '</div>'
        '<div class="cover-guide-grid">'
        '<div class="guide-box">'
        '<h3>考场 10 秒查题流程</h3>'
        '<ul>'
        '<li><strong>第一步（判模块）：</strong>围坐→<code>C1</code>，棋盘/排课/红绿骰→<code>C2</code>，错排/双胞胎→<code>C3</code>，相对禁位→<code>C4</code>，容斥基础→<code>C5</code>，鸽巢/Ramsey→<code>C6</code>，OGF/递推→<code>C7</code>，基础计数/格路/Prüfer/康托→<code>C8</code>。</li>'
        '<li><strong>第二步（核口径）：</strong>翻到前置目录页（p.2 起），按「参数速判标签」核对是否编号、允许空盒、直线/圆桌、弱/严边界、恰好或至少。</li>'
        '<li><strong>第三步（照抄骨架）：</strong>直达目标页，所有 $\\sum/\\prod$ 均已写出完整逐项展开与具体数值，按考题参数对号代入即可满分。</li>'
        '</ul>'
        '</div>'
        '<div class="guide-box">'
        '<h3>双面装订与校验说明</h3>'
        '<ul>'
        '<li><strong>印刷装订：</strong>精确 A4 双面长边翻页版式，奇数页左留 <code>16mm</code> 装订边，偶数页右留 <code>16mm</code> 装订边，支持 100% 实际大小无缩放打印。</li>'
        '<li><strong>零算术错误保障：</strong>全书系数、容斥逐项、递推通项、格路 DP、Prüfer 编解码与 Ramsey 反例图均经 Python 精确算法或暴力穷举断言通过。</li>'
        '<li><strong>阅读导航：</strong>电子版目录与本页页码胶囊均支持一键点击跳转，侧边栏提供「模块 → 子家族 → 题目」完整三级 PDF 书签。</li>'
        '</ul>'
        '</div>'
        '</div>'
        '<div class="cover-formula-strip">'
        '<div class="strip-title">全四章高频核对公式速锚（开卷第一眼确认）</div>'
        '<div>'
        '• <strong>Ch1 队列/格路/树：</strong>有序进 $m$ 口 $\\binom{n+m-1}{m-1}n!$（非空 $\\binom{n-1}{m-1}n!$）；弱边界格路 $\\binom{a+b}{a}-\\binom{a+b}{a+1}$；Prüfer 码长 $n-2$（$\\deg(v)=\\mathrm{cnt}(v)+1$）<br>'
        '• <strong>Ch2 母函数/递推：</strong>$(1-x)^{-k}=\\sum\\binom{n+k-1}{k-1}x^n$；重根 $r$ 配 $(A+Bn)r^n$，共振乘 $n^s$；偶个 5 联立分母 $(1-10x)(1-8x)$<br>'
        '• <strong>Ch3 棋盘/错排/围坐：</strong>$R(C)=R(C-s)+xR(C_{\\hat i,\\hat j})$；$N_0=\\sum_{k=0}^n(-1)^k r_k(n-k)!$；Ménage 无编号 $(n-1)!U_n$、编号 $2n!U_n$<br>'
        '• <strong>Ch4 鸽巢/Ramsey：</strong>$R(3,3)=6,\\;R(3,4)=9,\\;R(3,5)=14,\\;R(4,4)=18,\\;R(3,3,3)=17$；$R(p,q)\\le R(p-1,q)+R(p,q-1)$（均偶减 1）'
        '</div>'
        '</div>'
        '</div>'
    )
    return (
        f'<section class="sheet sheet-cover mod-toc {parity}" data-page="{sheet.page_num}" data-id="COVER">'
        f"{header}{body}{footer}"
        "</section>"
    )


def _render_toc_sheet(sheet: SheetPlan, total_problems: int, total_pages: int) -> str:
    parity = "sheet-odd" if sheet.page_num % 2 == 1 else "sheet-even"
    rows_html: list[str] = []
    for entry in (sheet.toc_rows or []):
        if entry[0] == "group":
            _, gm, glabel = entry
            chip_cls = _mod_chip_class(gm)
            rows_html.append(
                '<tr class="toc-group-row">'
                f'<td colspan="4"><span class="toc-group-dot {chip_cls}"></span>{_esc(glabel)}</td>'
                "</tr>"
            )
            continue
        _, p, pnum = entry
        m = str(p["module"]).upper()
        chip_cls = _mod_chip_class(m)
        href = f"{INTERNAL_GOTO_PREFIX}{pnum}"
        rows_html.append(
            "<tr>"
            f'<td class="toc-col-id"><a class="pdf-jump" href="{href}"><span class="toc-id-badge {chip_cls}">{_esc(p["id"])}</span></a></td>'
            f'<td class="toc-col-param"><a class="pdf-jump" href="{href}">{_esc(p["params_tag"])}</a></td>'
            f'<td class="toc-col-ans"><a class="pdf-jump" href="{href}"><strong>{_esc(p["answer_short"])}</strong></a></td>'
            f'<td class="toc-col-page"><a class="pdf-jump toc-page-link" href="{href}">p.{pnum}</a></td>'
            "</tr>"
        )
    header = _render_running_header(
        total_problems,
        f"参数速查目录 ({sheet.toc_page_idx}/{sheet.toc_page_total})",
        "按大类分组与题面说明 3 秒定位",
    )
    footer = _render_running_footer(
        f"组合数学终极预测{total_problems}题 · 全书速查目录（点击任意行或页码直达）",
        sheet.page_num,
        total_pages,
    )
    body = (
        '<div class="sheet-body">'
        '<div class="toc-banner">'
        f'<h2>全书题目速查目录（第 {sheet.toc_page_idx} / {sheet.toc_page_total} 页）</h2>'
        f'<span>共 {total_problems} 题 · 点击行内任意位置直接跳转目标页</span>'
        '</div>'
        '<table class="toc-table">'
        '<thead><tr>'
        '<th class="toc-col-id">题号</th>'
        '<th class="toc-col-param">题目速查说明（题型 · 规模 · 关键条件）</th>'
        '<th class="toc-col-ans">最终精确答案</th>'
        '<th class="toc-col-page">页码</th>'
        '</tr></thead>'
        f'<tbody>{"".join(rows_html)}</tbody>'
        '</table>'
        '</div>'
    )
    return (
        f'<section class="sheet sheet-toc mod-toc {parity}" data-page="{sheet.page_num}" data-id="TOC-{sheet.toc_page_idx}">'
        f"{header}{body}{footer}"
        "</section>"
    )


def _render_problem_card(p: dict[str, Any]) -> str:
    visual_svg = (p.get("visual_svg") or "").strip()
    visual_caption = (p.get("visual_caption") or "").strip()
    visual_html = ""
    if visual_svg:
        cap_html = f'<div class="visual-caption">{visual_caption}</div>' if visual_caption else ""
        visual_html = f'<div class="prob-visual">{visual_svg}{cap_html}</div>'

    check_raw = (p.get("check_html") or "").strip()
    check_html = (
        f'<div class="prob-check"><span class="check-badge">校验 / 避坑</span>{check_raw}</div>'
        if check_raw
        else ""
    )

    return (
        f'<article class="problem-card" data-prob-id="{_esc(p["id"])}">'
        '<div class="prob-header">'
        '<div class="prob-head-main">'
        '<div class="prob-title-row">'
        f'<span class="prob-id">{_esc(p["id"])}</span>'
        f'<h2 class="prob-title">{_esc(p["title"])}</h2>'
        '</div>'
        '<div class="prob-meta-row">'
        f'<span class="param-pill">{_esc(p["params_tag"])}</span>'
        f'<span class="source-tag">出处：{_esc(p["source_ref"])}</span>'
        '</div>'
        '</div>'
        '<div class="prob-answer-box">'
        '<span class="ans-label">最终精确答案</span>'
        f'<span class="ans-val">{_esc(p["answer_short"])}</span>'
        '</div>'
        '</div>'
        f'<div class="prob-statement"><span class="stmt-badge">题面</span>{p["statement_html"]}</div>'
        f"{visual_html}"
        '<div class="prob-steps">'
        '<div class="section-label">标准满分推导与逐项展开</div>'
        f'<div class="steps-content">{p["steps_html"]}</div>'
        '</div>'
        f"{check_html}"
        "</article>"
    )


def _render_content_sheet(sheet: SheetPlan, total_problems: int, total_pages: int) -> str:
    parity = "sheet-odd" if sheet.page_num % 2 == 1 else "sheet-even"
    mod_cls = _mod_css_class(sheet.module)
    layout_cls = "sheet-single" if sheet.kind == "single" else "sheet-double"
    ids_label = " + ".join(str(p["id"]) for p in sheet.problems)
    param_label = (
        str(sheet.problems[0]["params_tag"])
        if len(sheet.problems) == 1
        else " / ".join(f"{p['id']} ({p['params_tag']})" for p in sheet.problems)
    )
    subfams = []
    for p in sheet.problems:
        sf = str(p["subfamily"])
        if sf not in subfams:
            subfams.append(sf)
    footer_left = f"{sheet.module_title}  |  {' ; '.join(subfams)}"
    header = _render_running_header(total_problems, MODULE_META.get(sheet.module, {}).get("short", sheet.module), param_label)
    footer = _render_running_footer(footer_left, sheet.page_num, total_pages)
    cards = "".join(_render_problem_card(p) for p in sheet.problems)
    return (
        f'<section class="sheet {layout_cls} {mod_cls} {parity}" '
        f'data-page="{sheet.page_num}" data-id="{_esc(ids_label)}">'
        f"{header}"
        f'<div class="sheet-body">{cards}</div>'
        f"{footer}"
        "</section>"
    )


def _build_batch_document(title: str, sheets_html: list[str]) -> str:
    katex_css, katex_js, auto_js = _verify_katex_vendor()
    body = "\n".join(sheets_html)
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>{_esc(title)}</title>
<link rel="stylesheet" href="{katex_css.resolve().as_uri()}">
<link rel="stylesheet" href="{STYLE_CSS.resolve().as_uri()}">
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

window.addEventListener("load", function () {{
  var sheets = document.querySelectorAll("section.sheet");
  sheets.forEach(function (sheet) {{
    var pnum = sheet.getAttribute("data-page") || "?";
    var sid = sheet.getAttribute("data-id") || "?";
    var alerts = [];
    var checkTargets = [sheet];
    sheet.querySelectorAll(".sheet-body, .problem-card").forEach(function (el) {{
      checkTargets.push(el);
    }});
    checkTargets.forEach(function (el) {{
      var sh = Math.ceil(el.scrollHeight);
      var ch = Math.ceil(el.clientHeight);
      var sw = Math.ceil(el.scrollWidth);
      var cw = Math.ceil(el.clientWidth);
      var tag = el.getAttribute("data-prob-id") || el.className.split(" ")[0];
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
      div.textContent = "OVERFLOW_ALERT|p=" + pnum + "|id=" + sid + "|" + alerts.join(",");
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


# ==================== Chrome Batched Rendering & PDF Assembly ====================

def _render_batch_pdf(
    chrome: str,
    batch_idx: int,
    batch_sheets: list[SheetPlan],
    batch_html_chunks: list[str],
    title: str,
    out_pdf: Path,
    *,
    keep_html_dir: Path | None = None,
) -> tuple[int, list[str]]:
    """渲染单批 HTML 为 PDF，校验页数、尺寸、KaTeX 错误与溢出，返回 (页数, 溢出警告列表)."""
    doc_html = _build_batch_document(f"{title} - Batch {batch_idx}", batch_html_chunks)
    with TemporaryDirectory(prefix=f"vol1-batch-{batch_idx}-") as tmp_dir:
        tmp = Path(tmp_dir)
        html_path = tmp / f"batch_{batch_idx:02d}.html"
        raw_pdf = tmp / f"batch_{batch_idx:02d}_raw.pdf"
        html_path.write_text(doc_html, encoding="utf-8")
        if keep_html_dir is not None:
            keep_html_dir.mkdir(parents=True, exist_ok=True)
            (keep_html_dir / f"batch_{batch_idx:02d}.html").write_text(doc_html, encoding="utf-8")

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
            raise RuntimeError(
                f"Batch {batch_idx} Chrome 渲染失败 (code={result.returncode}):\n{result.stderr}"
            )

        reader = PdfReader(raw_pdf)
        expected = len(batch_sheets)
        if len(reader.pages) != expected:
            raise ValueError(
                f"Batch {batch_idx} 页数不符：预期 {expected} 页（p.{batch_sheets[0].page_num}–{batch_sheets[-1].page_num}），"
                f"实际输出 {len(reader.pages)} 页！"
            )

        writer = PdfWriter()
        has_katex_font = False
        has_math_pages = any(s.kind in ("single", "double", "cover") for s in batch_sheets)
        overflow_hits: list[str] = []

        for local_i, (page, plan) in enumerate(zip(reader.pages, batch_sheets), start=1):
            w = float(page.mediabox.width)
            h = float(page.mediabox.height)
            if abs(w - A4_W) > 2.5 or abs(h - A4_H) > 2.5:
                raise ValueError(
                    f"Batch {batch_idx} 第 {local_i} 页（全书 p.{plan.page_num}）尺寸异常: {w:.2f}×{h:.2f} pt"
                )
            page.mediabox.lower_left = (0, 0)
            page.mediabox.upper_right = (A4_W, A4_H)
            page.cropbox.lower_left = (0, 0)
            page.cropbox.upper_right = (A4_W, A4_H)

            resources = page.get("/Resources")
            if resources and "/Font" in resources:
                for font_ref in resources["/Font"].values():
                    font_obj = font_ref.get_object()
                    if "KaTeX" in str(font_obj.get("/BaseFont", "")):
                        has_katex_font = True

            txt = page.extract_text() or ""
            if "KaTeX parse error" in txt:
                raise ValueError(f"全书第 {plan.page_num} 页检测到 KaTeX parse error！")
            if "OVERFLOW_ALERT" in txt:
                for line in txt.splitlines():
                    if "OVERFLOW_ALERT" in line:
                        overflow_hits.append(line.strip())

            writer.add_page(page)

        if has_math_pages and not has_katex_font:
            raise ValueError(f"Batch {batch_idx} 未检测到 KaTeX 字体嵌入，公式可能未正确渲染！")

        with out_pdf.open("wb") as fh:
            writer.write(fh)
        return expected, overflow_hits


def _rewrite_internal_goto_links(writer: PdfWriter, total_pages: int) -> int:
    """将 Chrome 导出的 http://vol1.local/goto/<N> 外部 URI 注释替换为真实内部页码跳转 Link."""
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
                    rect_arr = obj.get("/Rect")
                    rect = (
                        float(rect_arr[0]),
                        float(rect_arr[1]),
                        float(rect_arr[2]),
                        float(rect_arr[3]),
                    )
                    new_links.append((rect, target_1based - 1))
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


def _inject_bookmarks(
    writer: PdfWriter,
    sheets: list[SheetPlan],
    problems: list[dict[str, Any]],
    prob_page_map: dict[str, int],
) -> int:
    """注入三级侧边栏 PDF 书签：封面/目录 + 模块 → 子家族 → 题目."""
    count = 0
    writer.add_outline_item(title="封面与全书总览", page_number=0)
    count += 1
    toc_sheets = [s for s in sheets if s.kind == "toc"]
    if toc_sheets:
        writer.add_outline_item(title="全书参数速查目录", page_number=toc_sheets[0].page_num - 1)
        count += 1

    mod_nodes: dict[str, Any] = {}
    sub_nodes: dict[tuple[str, str], Any] = {}
    for p in problems:
        m = str(p["module"]).upper()
        sf = str(p["subfamily"])
        pidx = prob_page_map[str(p["id"])] - 1
        if m not in mod_nodes:
            mod_nodes[m] = writer.add_outline_item(title=str(p["module_title"]), page_number=pidx)
            count += 1
        if (m, sf) not in sub_nodes:
            sub_nodes[(m, sf)] = writer.add_outline_item(title=sf, page_number=pidx, parent=mod_nodes[m])
            count += 1
        writer.add_outline_item(
            title=f"{p['id']} · {p['title']}",
            page_number=pidx,
            parent=sub_nodes[(m, sf)],
        )
        count += 1
    return count


def build_volume(
    *,
    only_tokens: set[str] | None = None,
    output_path: Path | None = None,
    batch_size: int = 36,
    keep_html_dir: Path | None = None,
    allow_overflow: bool = False,
) -> Path:
    problems = load_problems(only_tokens)
    total_problems = len(problems)
    sheets, prob_page_map, module_summaries = plan_sheets(problems)
    total_pages = len(sheets)
    toc_pages = sum(1 for s in sheets if s.kind == "toc")
    doc_title = f"组合数学终极预测{total_problems}题"

    if output_path is None:
        if only_tokens is None:
            output_path = default_output_pdf(total_problems)
        else:
            tag = "_".join(sorted(only_tokens))
            output_path = VOL_DIR / f"_preview_{tag}.pdf"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # 渲染全部 .sheet HTML
    sheet_htmls: list[str] = []
    for s in sheets:
        if s.kind == "cover":
            sheet_htmls.append(_render_cover_sheet(s, total_problems, total_pages, toc_pages, module_summaries))
        elif s.kind == "toc":
            sheet_htmls.append(_render_toc_sheet(s, total_problems, total_pages))
        else:
            sheet_htmls.append(_render_content_sheet(s, total_problems, total_pages))

    chrome = _find_chrome()
    num_batches = math.ceil(total_pages / batch_size)
    print(
        f"[build] 开始构建：{doc_title} | 共 {total_problems} 题，{total_pages} 页（封面 1 + 目录 {toc_pages} + 正文 {total_pages - 1 - toc_pages}），分 {num_batches} 批渲染"
    )

    all_overflows: list[str] = []
    with TemporaryDirectory(prefix="vol1-merge-") as merge_tmp:
        merge_dir = Path(merge_tmp)
        batch_pdfs: list[Path] = []
        for b_idx in range(num_batches):
            start = b_idx * batch_size
            end = min(total_pages, start + batch_size)
            b_sheets = sheets[start:end]
            b_htmls = sheet_htmls[start:end]
            b_pdf = merge_dir / f"batch_{b_idx + 1:02d}.pdf"
            rendered_cnt, overflows = _render_batch_pdf(
                chrome,
                b_idx + 1,
                b_sheets,
                b_htmls,
                doc_title,
                b_pdf,
                keep_html_dir=keep_html_dir,
            )
            batch_pdfs.append(b_pdf)
            all_overflows.extend(overflows)
            status = f"OK ({rendered_cnt} 页)" if not overflows else f"WARN ({len(overflows)} 处溢出)"
            print(f"  [batch {b_idx + 1}/{num_batches}] p.{b_sheets[0].page_num}–{b_sheets[-1].page_num} -> {status}")

        if all_overflows:
            msg = "检测到以下页面内部溢出：\n" + "\n".join(f"  - {o}" for o in all_overflows)
            if not allow_overflow:
                raise RuntimeError(msg)
            print("[WARN]", msg)

        # 合并所有批次 PDF
        writer = PdfWriter()
        writer.pdf_header = "%PDF-1.7"
        preferences = writer.create_viewer_preferences()
        preferences[NameObject("/Duplex")] = NameObject("/DuplexFlipLongEdge")
        preferences[NameObject("/PrintScaling")] = NameObject("/None")

        for b_pdf in batch_pdfs:
            reader = PdfReader(b_pdf)
            for page in reader.pages:
                writer.add_page(page)

        assert len(writer.pages) == total_pages, f"合并页数异常: {len(writer.pages)} != {total_pages}"

        link_cnt = _rewrite_internal_goto_links(writer, total_pages)
        bm_cnt = _inject_bookmarks(writer, sheets, problems, prob_page_map)
        writer.add_metadata({
            "/Title": doc_title,
            "/Author": "USST 组合数学终极预测构建引擎",
            "/Subject": f"USST 组合数学 (12000431) 全四章终极预测单本合一总册（共 {total_problems} 题）",
        })

        with output_path.open("wb") as fh:
            writer.write(fh)

    print(
        f"[build] 构建成功 -> {output_path} | 总题数={total_problems} | 总页数={total_pages} | "
        f"目录内部链接={link_cnt} | 侧边栏书签={bm_cnt} | /DuplexFlipLongEdge & /PrintScaling=/None 已写入"
    )
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description="构建单本合一总册《组合数学终极预测{N}题》（C1–C8）A4 双面 PDF")
    parser.add_argument(
        "--only",
        type=str,
        default=None,
        help="仅构建指定模块（逗号分隔，如 c1、c4c5 或 c6,c7,c8），默认全量导入全部 7 个生成器（C1–C8）",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="自定义输出 PDF 路径（全量构建默认输出至 组合数学/print/组合数学终极预测{N}题.pdf）",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=36,
        help="每批调用 Chrome 渲染的页数（默认 36，建议 35–40）",
    )
    parser.add_argument(
        "--keep-html",
        type=Path,
        default=None,
        help="可选：保存每批调试 HTML 到指定目录",
    )
    parser.add_argument(
        "--allow-overflow",
        action="store_true",
        help="仅打印溢出告警而不中止构建（用于调试视觉排版）",
    )
    args = parser.parse_args()

    only_tokens: set[str] | None = None
    if args.only:
        only_tokens = {tok.strip().lower() for tok in args.only.split(",") if tok.strip()}

    build_volume(
        only_tokens=only_tokens,
        output_path=args.output,
        batch_size=args.batch_size,
        keep_html_dir=args.keep_html,
        allow_overflow=args.allow_overflow,
    )


if __name__ == "__main__":
    main()
