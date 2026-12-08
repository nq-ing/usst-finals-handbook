#!/usr/bin/env python3
"""Generate C3 problems for Vol. 1 (PPT3 Red-Zone Blast):
C3 · 错排 D_n、固定点、部分禁位与双胞胎全笛卡尔积 (58 problems total).

Subfamilies:
  - C3A (12 double): 完全错排 D_n (n=4..9) + 两轮重分 n!*D_n (n=4..9, incl. PPT3 S23 n=7)
  - C3B (18 double): 恰好 j 人归位 (n=5..8, j=1..3) + 至少 j 人归位 (n=5..7, j=1..2)
  - C3C (18 double): 甲必归乙必不归恰 j 人归位 (6, incl. B4) + 仅 m 人禁归位余自由 (6) + 仅检查甲乙 (6, incl. B5)
  - C3D (7 single):  1 对双胞胎 (N=4..7) + 2 对双胞胎 (N=4..6), each with block rook-board SVG
  - C3E (3 single):  固定点阶乘矩 r=1 (E[K]=1), r=2 (Var(K)=1), general r (ordered & unordered), with SVGs

Layout balance:
  - 48 double problems -> 24 full A4 pages
  - 10 single problems -> 10 full A4 pages
"""

from __future__ import annotations

import itertools
import math
import re
from typing import Any

MODULE_ID = "C3"
MODULE_TITLE = "C3 · 错排 D_n、固定点、部分禁位与双胞胎全笛卡尔积"


# ---------------------------------------------------------------------------
# Exact combinatorics helpers
# ---------------------------------------------------------------------------

def fact(n: int) -> int:
    return math.factorial(n)


def comb(n: int, k: int) -> int:
    if k < 0 or k > n:
        return 0
    return math.comb(n, k)


def derangement(n: int) -> int:
    """Exact derangement number D_n via inclusion-exclusion."""
    if n < 0:
        raise ValueError("n must be >= 0")
    total = 0
    nf = fact(n)
    for k in range(n + 1):
        term = nf // fact(k)
        total += term if k % 2 == 0 else -term
    return total


def poly_mul(p: list[int], q: list[int]) -> list[int]:
    """Multiply two polynomials represented as coefficient lists [c0, c1, ...]."""
    res = [0] * (len(p) + len(q) - 1)
    for i, a in enumerate(p):
        if a == 0:
            continue
        for j, b in enumerate(q):
            res[i + j] += a * b
    return res


def poly_pow(p: list[int], exp: int) -> list[int]:
    res = [1]
    for _ in range(exp):
        res = poly_mul(res, p)
    return res


def rook_pie(n: int, coeffs: list[int]) -> int:
    """Evaluate sum_{k=0}^{deg} (-1)^k r_k (n-k)!."""
    total = 0
    for k, rk in enumerate(coeffs):
        if k > n:
            break
        term = rk * fact(n - k)
        total += term if k % 2 == 0 else -term
    return total


def fmt_int(n: int) -> str:
    """Format integer for answer_short (comma-separated when >= 10000)."""
    return f"{n:,}" if abs(n) >= 10000 else str(n)


def fmt_tex_int(n: int) -> str:
    """Format integer cleanly in LaTeX (plain digits, easy to read)."""
    return str(n)


def poly_to_tex(coeffs: list[int]) -> str:
    """Format polynomial coefficient list into standard LaTeX string."""
    parts: list[str] = []
    for k, c in enumerate(coeffs):
        if c == 0:
            continue
        if k == 0:
            parts.append(str(c))
        elif k == 1:
            parts.append("x" if c == 1 else f"{c}x")
        else:
            parts.append(f"x^{k}" if c == 1 else f"{c}x^{k}")
    return "+".join(parts) if parts else "0"


def signed_sum_tex(terms: list[tuple[int, str]], *, per_line: int = 0) -> str:
    """Build signed expression from [(sign (+1/-1), body_str), ...], optionally wrapping."""
    out: list[str] = []
    for idx, (sgn, body) in enumerate(terms):
        if idx == 0:
            out.append(body if sgn >= 0 else f"-{body}")
        else:
            sep = r"\\&" if (per_line > 0 and idx % per_line == 0) else ""
            out.append(f"{sep}+{body}" if sgn >= 0 else f"{sep}-{body}")
    return "".join(out)


def derangement_frac_expansion_tex(n: int) -> str:
    """Return 1 - 1/1! + 1/2! - ... + (-1)^n/n!."""
    items: list[tuple[int, str]] = [(1, "1")]
    for k in range(1, n + 1):
        items.append((1 if k % 2 == 0 else -1, rf"\frac{{1}}{{{k}!}}"))
    return signed_sum_tex(items)


def derangement_int_terms_tex(n: int, *, per_line: int = 0) -> str:
    """Return n! - n!/1! + n!/2! - ... numeric expansion."""
    nf = fact(n)
    items: list[tuple[int, str]] = []
    for k in range(n + 1):
        val = nf // fact(k)
        items.append((1 if k % 2 == 0 else -1, str(val)))
    return signed_sum_tex(items, per_line=per_line)


def pie_binom_fact_tex(n: int, m: int) -> tuple[str, str]:
    """Return (symbolic_binom_terms, numeric_terms) for sum_{k=0}^m (-1)^k C(m,k)(n-k)!."""
    sym_items: list[tuple[int, str]] = []
    num_items: list[tuple[int, str]] = []
    for k in range(m + 1):
        sgn = 1 if k % 2 == 0 else -1
        c = comb(m, k)
        rem = n - k
        val = c * fact(rem)
        if k == 0:
            sym_items.append((sgn, f"{n}!"))
        elif c == 1:
            sym_items.append((sgn, f"{rem}!"))
        else:
            sym_items.append((sgn, rf"\binom{{{m}}}{{{k}}}\cdot {rem}!"))
        num_items.append((sgn, str(val)))
    return signed_sum_tex(sym_items), signed_sum_tex(num_items)


def make_problem(
    *,
    pid: str,
    subfamily: str,
    layout: str,
    params_tag: str,
    title: str,
    source_ref: str,
    answer_short: str,
    statement_html: str,
    steps_html: str,
    check_html: str,
    visual_svg: str = "",
    visual_caption: str = "",
) -> dict[str, Any]:
    return {
        "id": pid,
        "module": MODULE_ID,
        "module_title": MODULE_TITLE,
        "subfamily": subfamily,
        "layout": layout,
        "params_tag": params_tag,
        "title": title,
        "source_ref": source_ref,
        "answer_short": answer_short,
        "statement_html": statement_html.strip(),
        "visual_svg": visual_svg.strip(),
        "visual_caption": visual_caption.strip(),
        "steps_html": steps_html.strip(),
        "check_html": check_html.strip(),
    }


# ---------------------------------------------------------------------------
# SVG generators for C3D (block rook boards) & C3E (double-counting visuals)
# ---------------------------------------------------------------------------

def render_twin_board_svg(n_total: int, n_pairs: int, coeffs: list[int]) -> str:
    """Render an N x N forbidden-position chessboard + block-product schematic SVG.

    No '$' delimiters inside SVG (KaTeX ignores <svg>); pure Unicode math labels.
    """
    m_ord = n_total - 2 * n_pairs
    # Build labels
    labels: list[str] = []
    if n_pairs == 1:
        labels.extend(["a", "b"])
    else:
        labels.extend(["a₁", "a₂", "b₁", "b₂"])
    for idx in range(1, m_ord + 1):
        labels.append(str(idx))

    # Board geometry (left side)
    cell = 26 if n_total <= 6 else 22
    board_px = cell * n_total
    ox = 48
    oy = 36

    # Determine forbidden cells and block membership
    def cell_kind(r: int, c: int) -> str:
        for p in range(n_pairs):
            lo, hi = 2 * p, 2 * p + 1
            if lo <= r <= hi and lo <= c <= hi:
                return f"twin{p + 1}"
        if r == c and r >= 2 * n_pairs:
            return "ord"
        return "ok"

    parts: list[str] = []
    parts.append(
        '<svg viewBox="0 0 680 222" width="100%" xmlns="http://www.w3.org/2000/svg" '
        'style="font-family: \'PingFang SC\', \'Hiragino Sans GB\', \'Helvetica Neue\', sans-serif;">'
    )
    # Outer card background
    parts.append(
        '<rect x="2" y="2" width="676" height="218" rx="8" fill="#f8fafc" '
        'stroke="#cbd5e1" stroke-width="1"/>'
    )
    # Left panel header
    parts.append(
        f'<text x="{ox + board_px / 2:.1f}" y="17" text-anchor="middle" '
        'font-size="10.5" font-weight="700" fill="#0f766e">'
        f'{n_total}×{n_total} 禁位棋盘（行=收件人，列=原主）</text>'
    )
    # Axis hints
    parts.append(
        f'<text x="{ox - 24}" y="{oy + board_px / 2:.1f}" text-anchor="middle" '
        'font-size="9" fill="#64748b" '
        f'transform="rotate(-90 {ox - 24} {oy + board_px / 2:.1f})">收件人</text>'
    )

    # Column headers & row headers
    for i, lab in enumerate(labels):
        cx = ox + i * cell + cell / 2
        cy = oy + i * cell + cell / 2
        is_twin = i < 2 * n_pairs
        col_fill = "#9f1239" if (i < 2) else ("#1d4ed8" if is_twin else "#0f766e")
        parts.append(
            f'<text x="{cx:.1f}" y="{oy - 5}" text-anchor="middle" '
            f'font-size="9.5" font-weight="700" fill="{col_fill}">{lab}</text>'
        )
        parts.append(
            f'<text x="{ox - 6}" y="{cy + 3.5:.1f}" text-anchor="end" '
            f'font-size="9.5" font-weight="700" fill="{col_fill}">{lab}</text>'
        )

    # Cells
    for r in range(n_total):
        for c in range(n_total):
            x = ox + c * cell
            y = oy + r * cell
            kind = cell_kind(r, c)
            if kind == "twin1":
                fill, stroke = "#ffe4e6", "#fda4af"
                sym, sym_col = "×", "#be123c"
            elif kind == "twin2":
                fill, stroke = "#dbeafe", "#93c5fd"
                sym, sym_col = "×", "#1d4ed8"
            elif kind == "ord":
                fill, stroke = "#ccfbf1", "#5eead4"
                sym, sym_col = "×", "#0f766e"
            else:
                fill, stroke = "#ffffff", "#e2e8f0"
                sym, sym_col = "·", "#cbd5e1"
            parts.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" '
                f'fill="{fill}" stroke="{stroke}" stroke-width="0.9"/>'
            )
            fsize = 12.5 if sym == "×" else 11
            parts.append(
                f'<text x="{x + cell / 2:.1f}" y="{y + cell / 2 + 4.2:.1f}" '
                f'text-anchor="middle" font-size="{fsize}" font-weight="700" '
                f'fill="{sym_col}">{sym}</text>'
            )

    # Outer border of board
    parts.append(
        f'<rect x="{ox}" y="{oy}" width="{board_px}" height="{board_px}" '
        'fill="none" stroke="#475569" stroke-width="1.2"/>'
    )

    # Highlight independent block frames
    for p in range(n_pairs):
        bx = ox + 2 * p * cell
        by = oy + 2 * p * cell
        bcol = "#be123c" if p == 0 else "#1d4ed8"
        parts.append(
            f'<rect x="{bx + 1}" y="{by + 1}" width="{2 * cell - 2}" height="{2 * cell - 2}" '
            f'fill="none" stroke="{bcol}" stroke-width="2" stroke-dasharray="3.5 2"/>'
        )
    for k in range(m_ord):
        idx = 2 * n_pairs + k
        bx = ox + idx * cell
        by = oy + idx * cell
        parts.append(
            f'<rect x="{bx + 1}" y="{by + 1}" width="{cell - 2}" height="{cell - 2}" '
            'fill="none" stroke="#0f766e" stroke-width="1.6"/>'
        )

    # Legend under board
    ly = oy + board_px + 15
    if ly > 212:
        ly = 212
    parts.append(
        f'<rect x="{ox}" y="{ly - 8}" width="10" height="10" fill="#ffe4e6" stroke="#be123c" stroke-width="1"/>'
        f'<text x="{ox + 14}" y="{ly}" font-size="8.6" fill="#334155">双胞胎2×2满禁块</text>'
    )
    if m_ord > 0:
        parts.append(
            f'<rect x="{ox + 96}" y="{ly - 8}" width="10" height="10" fill="#ccfbf1" stroke="#0f766e" stroke-width="1"/>'
            f'<text x="{ox + 110}" y="{ly}" font-size="8.6" fill="#334155">普通对角单格</text>'
        )

    # Right side: Independent Block Decomposition Diagram
    rx = 264
    rw = 402
    parts.append(
        f'<rect x="{rx}" y="14" width="{rw}" height="194" rx="7" fill="#ffffff" '
        'stroke="#cbd5e1" stroke-width="1"/>'
    )
    parts.append(
        f'<text x="{rx + rw / 2:.1f}" y="32" text-anchor="middle" '
        'font-size="10.8" font-weight="800" fill="#0f766e">'
        '独立分块定理（式 6.4）：各块互不共行同列 ⇒ 多项式直乘</text>'
    )

    # Factor cards row
    cards: list[tuple[str, str, str, str, str]] = [
        ("B₁ (a,b)", "2×2 满禁块", "1 + 4x + 2x²", "#fff1f2", "#be123c"),
    ]
    if n_pairs == 2:
        cards.append(("B₂ (b₁,b₂)", "2×2 满禁块", "1 + 4x + 2x²", "#eff6ff", "#1d4ed8"))
    if m_ord > 0:
        ord_label = f"{m_ord} 个孤立单格"
        ord_poly = "1 + x" if m_ord == 1 else f"(1 + x){chr(0x00B2) if m_ord == 2 else (chr(0x00B3) if m_ord == 3 else ('⁴' if m_ord == 4 else '⁵'))}"
        cards.append((f"单格 ×{m_ord}", ord_label, ord_poly, "#f0fdfa", "#0f766e"))

    # Fix B1 title when 2 pairs
    if n_pairs == 2:
        cards[0] = ("B₁ (a₁,a₂)", "2×2 满禁块", "1 + 4x + 2x²", "#fff1f2", "#be123c")

    n_cards = len(cards)
    card_w = 112 if n_cards == 3 else (152 if n_cards == 2 else 220)
    gap = 18
    total_cw = n_cards * card_w + (n_cards - 1) * gap
    start_x = rx + (rw - total_cw) / 2
    card_y = 44
    card_h = 56
    for idx, (ctitle, csub, cpoly, bg, border) in enumerate(cards):
        cx = start_x + idx * (card_w + gap)
        parts.append(
            f'<rect x="{cx:.1f}" y="{card_y}" width="{card_w}" height="{card_h}" rx="6" '
            f'fill="{bg}" stroke="{border}" stroke-width="1.3"/>'
        )
        parts.append(
            f'<text x="{cx + card_w / 2:.1f}" y="{card_y + 16}" text-anchor="middle" '
            f'font-size="9.5" font-weight="800" fill="{border}">{ctitle}</text>'
        )
        parts.append(
            f'<text x="{cx + card_w / 2:.1f}" y="{card_y + 30}" text-anchor="middle" '
            'font-size="8.6" fill="#475569">' + csub + "</text>"
        )
        parts.append(
            f'<text x="{cx + card_w / 2:.1f}" y="{card_y + 47}" text-anchor="middle" '
            f'font-size="10.2" font-weight="800" fill="#0f172a">{cpoly}</text>'
        )
        if idx < n_cards - 1:
            mx = cx + card_w + gap / 2
            parts.append(
                f'<text x="{mx:.1f}" y="{card_y + 34}" text-anchor="middle" '
                'font-size="14" font-weight="800" fill="#64748b">×</text>'
            )

    # Downward arrow to R(x) coefficient bar
    mid_x = rx + rw / 2
    parts.append(
        f'<line x1="{mid_x:.1f}" y1="103" x2="{mid_x:.1f}" y2="119" '
        'stroke="#0f766e" stroke-width="1.6"/>'
        f'<polygon points="{mid_x - 4:.1f},117 {mid_x + 4:.1f},117 {mid_x:.1f},124" fill="#0f766e"/>'
    )

    # Coefficient strip table for r_0 .. r_N
    n_cols = len(coeffs)
    tbl_w = rw - 24
    tbl_x = rx + 12
    tbl_y = 128
    col_w = tbl_w / n_cols
    parts.append(
        f'<rect x="{tbl_x}" y="{tbl_y}" width="{tbl_w}" height="46" rx="5" '
        'fill="#f8fafc" stroke="#94a3b8" stroke-width="0.9"/>'
    )
    parts.append(
        f'<line x1="{tbl_x}" y1="{tbl_y + 21}" x2="{tbl_x + tbl_w}" y2="{tbl_y + 21}" '
        'stroke="#cbd5e1" stroke-width="0.9"/>'
    )
    sub_digits = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
    for k, rk in enumerate(coeffs):
        kx = tbl_x + k * col_w
        if k > 0:
            parts.append(
                f'<line x1="{kx:.1f}" y1="{tbl_y}" x2="{kx:.1f}" y2="{tbl_y + 46}" '
                'stroke="#e2e8f0" stroke-width="0.8"/>'
            )
        r_lab = "r" + str(k).translate(sub_digits)
        parts.append(
            f'<text x="{kx + col_w / 2:.1f}" y="{tbl_y + 14}" text-anchor="middle" '
            f'font-size="9.2" font-weight="700" fill="#0f766e">{r_lab}</text>'
        )
        parts.append(
            f'<text x="{kx + col_w / 2:.1f}" y="{tbl_y + 37}" text-anchor="middle" '
            f'font-size="10.2" font-weight="800" fill="#0f172a">{rk}</text>'
        )

    # Bottom summary formula line inside right panel
    ans = rook_pie(n_total, coeffs)
    parts.append(
        f'<text x="{mid_x:.1f}" y="196" text-anchor="middle" '
        'font-size="9.6" font-weight="700" fill="#334155">'
        f'代入式 (6.5)：Σ (−1)ᵏ · rₖ · ({n_total}−k)!  =  {fmt_int(ans)}</text>'
    )

    parts.append("</svg>")
    return "\n".join(parts)


def render_c3e_r1_svg() -> str:
    """Double-counting schematic for r=1 fixed-point moment + n=4 distribution bars."""
    # n=4 distribution: D_4(0)=9, D_4(1)=8, D_4(2)=6, D_4(3)=0, D_4(4)=1
    return """<svg viewBox="0 0 680 205" width="100%" xmlns="http://www.w3.org/2000/svg" style="font-family: 'PingFang SC', 'Hiragino Sans GB', sans-serif;">
  <rect x="2" y="2" width="676" height="201" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>
  <!-- Left: Double counting box -->
  <rect x="14" y="14" width="356" height="177" rx="7" fill="#ffffff" stroke="#0f766e" stroke-width="1.2"/>
  <rect x="14" y="14" width="356" height="24" rx="7" fill="#0f766e"/>
  <rect x="14" y="28" width="356" height="10" fill="#0f766e"/>
  <text x="192" y="30" text-anchor="middle" font-size="10.5" font-weight="800" fill="#ffffff">双重计数对象：集合 T₁ = { (σ, i) : σ ∈ Sₙ 且 σ(i) = i }</text>

  <rect x="26" y="48" width="154" height="84" rx="6" fill="#f0fdfa" stroke="#5eead4" stroke-width="1"/>
  <text x="103" y="64" text-anchor="middle" font-size="9.8" font-weight="800" fill="#0f766e">法一：先选排列 σ</text>
  <text x="103" y="80" text-anchor="middle" font-size="8.8" fill="#334155">按固定点数 k 分组</text>
  <text x="103" y="95" text-anchor="middle" font-size="8.8" fill="#334155">每类有 Dₙ(k) 个排列</text>
  <text x="103" y="110" text-anchor="middle" font-size="8.8" fill="#334155">每个贡献 k 个固定点 i</text>
  <text x="103" y="125" text-anchor="middle" font-size="9.8" font-weight="800" fill="#0f172a">⇒ Σ k · Dₙ(k)</text>

  <text x="192" y="96" text-anchor="middle" font-size="16" font-weight="900" fill="#be123c">=</text>

  <rect x="204" y="48" width="154" height="84" rx="6" fill="#eff6ff" stroke="#93c5fd" stroke-width="1"/>
  <text x="281" y="64" text-anchor="middle" font-size="9.8" font-weight="800" fill="#1d4ed8">法二：先选标记 i</text>
  <text x="281" y="80" text-anchor="middle" font-size="8.8" fill="#334155">先定被标固定点 i：n 种</text>
  <text x="281" y="95" text-anchor="middle" font-size="8.8" fill="#334155">强制 σ(i) = i 锁死</text>
  <text x="281" y="110" text-anchor="middle" font-size="8.8" fill="#334155">其余 n−1 元任排：(n−1)!</text>
  <text x="281" y="125" text-anchor="middle" font-size="9.8" font-weight="800" fill="#0f172a">⇒ n · (n−1)! = n!</text>

  <rect x="26" y="142" width="332" height="38" rx="6" fill="#fffbeb" stroke="#fcd34d" stroke-width="1"/>
  <text x="192" y="158" text-anchor="middle" font-size="9.5" font-weight="800" fill="#92400e">推论（等概率随机排列）：除以总排列数 n!</text>
  <text x="192" y="173" text-anchor="middle" font-size="9.5" font-weight="700" fill="#0f172a">E[K] = (1 / n!) · Σ k·Dₙ(k) = n! / n! = 1 （对一切 n ≥ 1 恒成立）</text>

  <!-- Right: n=4 visual bar chart -->
  <rect x="382" y="14" width="284" height="177" rx="7" fill="#ffffff" stroke="#cbd5e1" stroke-width="1"/>
  <text x="524" y="32" text-anchor="middle" font-size="10.2" font-weight="800" fill="#0f766e">n = 4 分布与一阶加权验证（4! = 24）</text>
  <!-- Bar chart baseline y=132 -->
  <line x1="404" y1="132" x2="652" y2="132" stroke="#64748b" stroke-width="1"/>
  <!-- Bars: k=0..4, D4(k)=9,8,6,0,1; k*D4(k)=0,8,12,0,4 -->
  <!-- k=0 -->
  <rect x="414" y="78" width="16" height="54" fill="#99f6e4" stroke="#0f766e" stroke-width="0.8"/>
  <text x="422" y="74" text-anchor="middle" font-size="8.5" font-weight="700" fill="#0f766e">9</text>
  <rect x="432" y="132" width="16" height="0" fill="#fda4af"/>
  <text x="440" y="128" text-anchor="middle" font-size="8.5" font-weight="700" fill="#be123c">0</text>
  <text x="431" y="146" text-anchor="middle" font-size="9" font-weight="700" fill="#334155">k=0</text>
  <!-- k=1 -->
  <rect x="462" y="84" width="16" height="48" fill="#99f6e4" stroke="#0f766e" stroke-width="0.8"/>
  <text x="470" y="80" text-anchor="middle" font-size="8.5" font-weight="700" fill="#0f766e">8</text>
  <rect x="480" y="84" width="16" height="48" fill="#fda4af" stroke="#be123c" stroke-width="0.8"/>
  <text x="488" y="80" text-anchor="middle" font-size="8.5" font-weight="700" fill="#be123c">8</text>
  <text x="479" y="146" text-anchor="middle" font-size="9" font-weight="700" fill="#334155">k=1</text>
  <!-- k=2 -->
  <rect x="510" y="96" width="16" height="36" fill="#99f6e4" stroke="#0f766e" stroke-width="0.8"/>
  <text x="518" y="92" text-anchor="middle" font-size="8.5" font-weight="700" fill="#0f766e">6</text>
  <rect x="528" y="60" width="16" height="72" fill="#fda4af" stroke="#be123c" stroke-width="0.8"/>
  <text x="536" y="56" text-anchor="middle" font-size="8.5" font-weight="700" fill="#be123c">12</text>
  <text x="527" y="146" text-anchor="middle" font-size="9" font-weight="700" fill="#334155">k=2</text>
  <!-- k=3 -->
  <text x="566" y="128" text-anchor="middle" font-size="8.5" font-weight="700" fill="#0f766e">0</text>
  <text x="584" y="128" text-anchor="middle" font-size="8.5" font-weight="700" fill="#be123c">0</text>
  <text x="575" y="146" text-anchor="middle" font-size="9" font-weight="700" fill="#334155">k=3</text>
  <!-- k=4 -->
  <rect x="606" y="126" width="16" height="6" fill="#99f6e4" stroke="#0f766e" stroke-width="0.8"/>
  <text x="614" y="122" text-anchor="middle" font-size="8.5" font-weight="700" fill="#0f766e">1</text>
  <rect x="624" y="108" width="16" height="24" fill="#fda4af" stroke="#be123c" stroke-width="0.8"/>
  <text x="632" y="104" text-anchor="middle" font-size="8.5" font-weight="700" fill="#be123c">4</text>
  <text x="623" y="146" text-anchor="middle" font-size="9" font-weight="700" fill="#334155">k=4</text>

  <!-- Legend & sums -->
  <rect x="404" y="156" width="10" height="9" fill="#99f6e4" stroke="#0f766e" stroke-width="0.8"/>
  <text x="418" y="164" font-size="8.4" fill="#334155">D₄(k)：9+8+6+0+1 = 24</text>
  <rect x="404" y="171" width="10" height="9" fill="#fda4af" stroke="#be123c" stroke-width="0.8"/>
  <text x="418" y="179" font-size="8.4" fill="#334155">k·D₄(k)：0+8+12+0+4 = 24 ⇒ E[K]=1</text>
</svg>"""


def render_c3e_r2_svg() -> str:
    """Ordered 2-marker double-counting & variance derivation flowchart SVG."""
    return """<svg viewBox="0 0 680 202" width="100%" xmlns="http://www.w3.org/2000/svg" style="font-family: 'PingFang SC', 'Hiragino Sans GB', sans-serif;">
  <rect x="2" y="2" width="676" height="198" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>
  <!-- Left: Ordered pair double counting -->
  <rect x="14" y="14" width="374" height="174" rx="7" fill="#ffffff" stroke="#0f766e" stroke-width="1.2"/>
  <rect x="14" y="14" width="374" height="24" rx="7" fill="#0f766e"/>
  <rect x="14" y="28" width="374" height="10" fill="#0f766e"/>
  <text x="201" y="30" text-anchor="middle" font-size="10.3" font-weight="800" fill="#ffffff">双重计数对象：T₂ = { (σ, (i₁, i₂)) : i₁ ≠ i₂, σ(i₁)=i₁, σ(i₂)=i₂ }</text>

  <rect x="24" y="48" width="162" height="82" rx="6" fill="#f0fdfa" stroke="#5eead4" stroke-width="1"/>
  <text x="105" y="64" text-anchor="middle" font-size="9.6" font-weight="800" fill="#0f766e">法一：按排列 σ 分组</text>
  <text x="105" y="80" text-anchor="middle" font-size="8.6" fill="#334155">恰有 k 个固定点 ⇒ 有序选 2 个</text>
  <text x="105" y="95" text-anchor="middle" font-size="8.6" fill="#334155">k(k−1) 种（k=0,1 时自动为 0）</text>
  <text x="105" y="114" text-anchor="middle" font-size="9.6" font-weight="800" fill="#0f172a">Σ k(k−1)·Dₙ(k)</text>

  <text x="201" y="94" text-anchor="middle" font-size="16" font-weight="900" fill="#be123c">=</text>

  <rect x="216" y="48" width="162" height="82" rx="6" fill="#eff6ff" stroke="#93c5fd" stroke-width="1"/>
  <text x="297" y="64" text-anchor="middle" font-size="9.6" font-weight="800" fill="#1d4ed8">法二：先选有序对 (i₁, i₂)</text>
  <text x="297" y="80" text-anchor="middle" font-size="8.6" fill="#334155">选 (i₁, i₂) 互异：n(n−1) 种</text>
  <text x="297" y="95" text-anchor="middle" font-size="8.6" fill="#334155">余下 n−2 元任排：(n−2)! 种</text>
  <text x="297" y="114" text-anchor="middle" font-size="9.6" font-weight="800" fill="#0f172a">n(n−1)(n−2)! = n!</text>

  <rect x="24" y="139" width="354" height="39" rx="6" fill="#fff1f2" stroke="#fda4af" stroke-width="1"/>
  <text x="201" y="155" text-anchor="middle" font-size="9.3" font-weight="800" fill="#9f1239">⚠ 关键边界条件：必须要求 n ≥ 2 ！</text>
  <text x="201" y="170" text-anchor="middle" font-size="8.7" fill="#334155">若 n = 1，不存在互异 (i₁, i₂)，E[K(K−1)] = 0，K ≡ 1 ⇒ Var(K) = 0 ≠ 1</text>

  <!-- Right: Variance flow -->
  <rect x="400" y="14" width="266" height="174" rx="7" fill="#ffffff" stroke="#cbd5e1" stroke-width="1"/>
  <text x="533" y="32" text-anchor="middle" font-size="10.2" font-weight="800" fill="#0f766e">从下降阶乘矩直推 Var(K)（n ≥ 2）</text>

  <rect x="416" y="42" width="110" height="34" rx="5" fill="#f0fdfa" stroke="#0f766e" stroke-width="1"/>
  <text x="471" y="56" text-anchor="middle" font-size="8.6" fill="#475569">一阶矩 (r=1)</text>
  <text x="471" y="70" text-anchor="middle" font-size="9.8" font-weight="800" fill="#0f766e">E[K] = 1</text>

  <rect x="540" y="42" width="110" height="34" rx="5" fill="#eff6ff" stroke="#1d4ed8" stroke-width="1"/>
  <text x="595" y="56" text-anchor="middle" font-size="8.6" fill="#475569">二阶阶乘矩 (r=2)</text>
  <text x="595" y="70" text-anchor="middle" font-size="9.6" font-weight="800" fill="#1d4ed8">E[K(K−1)] = 1</text>

  <line x1="471" y1="76" x2="533" y2="95" stroke="#64748b" stroke-width="1.2"/>
  <line x1="595" y1="76" x2="533" y2="95" stroke="#64748b" stroke-width="1.2"/>

  <rect x="424" y="95" width="218" height="34" rx="5" fill="#fffbeb" stroke="#f59e0b" stroke-width="1.1"/>
  <text x="533" y="110" text-anchor="middle" font-size="9" fill="#92400e">恒等式 K² = K(K−1) + K</text>
  <text x="533" y="123" text-anchor="middle" font-size="9.6" font-weight="800" fill="#0f172a">E[K²] = 1 + 1 = 2</text>

  <line x1="533" y1="129" x2="533" y2="142" stroke="#0f766e" stroke-width="1.5"/>
  <polygon points="529,140 537,140 533,146" fill="#0f766e"/>

  <rect x="424" y="147" width="218" height="32" rx="5" fill="#0f766e"/>
  <text x="533" y="167" text-anchor="middle" font-size="10.2" font-weight="800" fill="#ffffff">Var(K) = E[K²] − (E[K])² = 2 − 1 = 1</text>
</svg>"""


def render_c3e_general_svg() -> str:
    """General r-th factorial moment double-counting + ordered vs unordered table for n=4."""
    return """<svg viewBox="0 0 680 205" width="100%" xmlns="http://www.w3.org/2000/svg" style="font-family: 'PingFang SC', 'Hiragino Sans GB', sans-serif;">
  <rect x="2" y="2" width="676" height="201" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>
  <!-- Left: General r double counting -->
  <rect x="14" y="14" width="350" height="177" rx="7" fill="#ffffff" stroke="#0f766e" stroke-width="1.2"/>
  <rect x="14" y="14" width="350" height="24" rx="7" fill="#0f766e"/>
  <rect x="14" y="28" width="350" height="10" fill="#0f766e"/>
  <text x="189" y="30" text-anchor="middle" font-size="10.2" font-weight="800" fill="#ffffff">一般 r 阶（0 ≤ r ≤ n）：有序 r-标记 vs 无序 r-子集</text>

  <!-- Ordered row -->
  <rect x="24" y="46" width="330" height="58" rx="6" fill="#f0fdfa" stroke="#5eead4" stroke-width="1"/>
  <text x="34" y="62" font-size="9.4" font-weight="800" fill="#0f766e">① 有序 r 元标记组 (i₁, …, iᵣ)</text>
  <text x="34" y="78" font-size="8.7" fill="#334155">先排列：Σ k(k−1)⋯(k−r+1)·Dₙ(k)</text>
  <text x="34" y="94" font-size="8.7" fill="#0f172a" font-weight="700">先标记：P(n,r) · (n−r)! = [n!/(n−r)!] · (n−r)! = n!</text>

  <!-- Divide by r! arrow -->
  <text x="189" y="118" text-anchor="middle" font-size="9.2" font-weight="800" fill="#be123c">↓ 消去 r 个标记的内部顺序：两端同除以 r! ↓</text>

  <!-- Unordered row -->
  <rect x="24" y="124" width="330" height="57" rx="6" fill="#eff6ff" stroke="#93c5fd" stroke-width="1"/>
  <text x="34" y="140" font-size="9.4" font-weight="800" fill="#1d4ed8">② 无序 r 元固定点子集 {i₁, …, iᵣ}（二项矩）</text>
  <text x="34" y="156" font-size="8.7" fill="#334155">先排列：Σ C(k, r)·Dₙ(k)　　先选子集：C(n, r)·(n−r)! = n!/r!</text>
  <text x="34" y="172" font-size="8.7" fill="#0f172a" font-weight="700">随机排列期望：E[C(K, r)] = 1/r! （r &gt; n 时恒为 0）</text>

  <!-- Right: n=4 complete r=0..4 verification table -->
  <rect x="376" y="14" width="290" height="177" rx="7" fill="#ffffff" stroke="#cbd5e1" stroke-width="1"/>
  <text x="521" y="32" text-anchor="middle" font-size="10.2" font-weight="800" fill="#0f766e">n = 4 全阶验证（D₄(0..4) = 9, 8, 6, 0, 1）</text>

  <!-- Table header -->
  <rect x="386" y="42" width="270" height="22" fill="#e2e8f0"/>
  <text x="406" y="57" text-anchor="middle" font-size="8.8" font-weight="800" fill="#0f172a">r</text>
  <text x="486" y="57" text-anchor="middle" font-size="8.8" font-weight="800" fill="#0f766e">有序 Σ k_(r)·D₄(k)</text>
  <text x="604" y="57" text-anchor="middle" font-size="8.8" font-weight="800" fill="#1d4ed8">无序 Σ C(k,r)·D₄(k)</text>

  <!-- Rows r=0..4 -->
  <line x1="386" y1="64" x2="656" y2="64" stroke="#cbd5e1" stroke-width="0.8"/>
  <text x="406" y="80" text-anchor="middle" font-size="8.8" font-weight="700" fill="#334155">0</text>
  <text x="486" y="80" text-anchor="middle" font-size="8.5" fill="#0f172a">9+8+6+0+1 = 24</text>
  <text x="604" y="80" text-anchor="middle" font-size="8.5" fill="#1d4ed8">24 / 0! = 24</text>

  <line x1="386" y1="88" x2="656" y2="88" stroke="#e2e8f0" stroke-width="0.8"/>
  <text x="406" y="104" text-anchor="middle" font-size="8.8" font-weight="700" fill="#334155">1</text>
  <text x="486" y="104" text-anchor="middle" font-size="8.5" fill="#0f172a">0+8+12+0+4 = 24</text>
  <text x="604" y="104" text-anchor="middle" font-size="8.5" fill="#1d4ed8">24 / 1! = 24</text>

  <line x1="386" y1="112" x2="656" y2="112" stroke="#e2e8f0" stroke-width="0.8"/>
  <text x="406" y="128" text-anchor="middle" font-size="8.8" font-weight="700" fill="#334155">2</text>
  <text x="486" y="128" text-anchor="middle" font-size="8.5" fill="#0f172a">0+0+12+0+12 = 24</text>
  <text x="604" y="128" text-anchor="middle" font-size="8.5" fill="#1d4ed8">24 / 2! = 12</text>

  <line x1="386" y1="136" x2="656" y2="136" stroke="#e2e8f0" stroke-width="0.8"/>
  <text x="406" y="152" text-anchor="middle" font-size="8.8" font-weight="700" fill="#334155">3</text>
  <text x="486" y="152" text-anchor="middle" font-size="8.5" fill="#0f172a">0+0+0+0+24 = 24</text>
  <text x="604" y="152" text-anchor="middle" font-size="8.5" fill="#1d4ed8">24 / 3! = 4</text>

  <line x1="386" y1="160" x2="656" y2="160" stroke="#e2e8f0" stroke-width="0.8"/>
  <text x="406" y="176" text-anchor="middle" font-size="8.8" font-weight="700" fill="#334155">4</text>
  <text x="486" y="176" text-anchor="middle" font-size="8.5" fill="#0f172a">0+0+0+0+24 = 24</text>
  <text x="604" y="176" text-anchor="middle" font-size="8.5" fill="#1d4ed8">24 / 4! = 1</text>

  <rect x="386" y="42" width="270" height="141" fill="none" stroke="#94a3b8" stroke-width="0.9"/>
  <line x1="426" y1="42" x2="426" y2="183" stroke="#cbd5e1" stroke-width="0.8"/>
  <line x1="548" y1="42" x2="548" y2="183" stroke="#cbd5e1" stroke-width="0.8"/>
</svg>"""


# ---------------------------------------------------------------------------
# Subfamily generators
# ---------------------------------------------------------------------------

def _gen_c3a(counter: list[int]) -> list[dict[str, Any]]:
    """C3A: 12 double problems (6 single-round D_n + 6 two-round n!*D_n)."""
    subfamily = "C3A · 完全错排与两轮重分"
    probs: list[dict[str, Any]] = []

    single_contexts = {
        4: ("4 封不同的信装入 4 个写好地址的信封", "信装信封", "每封信都装错信封"),
        5: ("5 名同学把 5 份作业交回后互批", "作业互批", "没人拿到自己的作业"),
        6: ("6 位客人寄存了 6 件不同的大衣，离开时随机领取", "取错大衣", "每人拿到的都不是自己的大衣"),
        7: ("7 名评委对 7 份不同匿名稿件做第一轮交叉复审", "稿件交叉审", "每人都不审自己负责的稿件"),
        8: ("8 个编号为 1–8 的球放入编号为 1–8 的 8 个盒中（每盒一球）", "球盒全错位", "每个球的编号与盒号均不同"),
        9: ("9 名员工将 9 张不同工牌打乱后每人重领一张", "工牌全错领", "所有人都拿不到自己的原工牌"),
    }

    for n in (4, 5, 6, 7, 8, 9):
        counter[0] += 1
        pid = f"C3-{counter[0]:02d}"
        dn = derangement(n)
        d1 = derangement(n - 1)
        d2 = derangement(n - 2)
        nf = fact(n)
        ctx, short_ctx, cond = single_contexts[n]

        frac_exp = derangement_frac_expansion_tex(n)
        int_exp = derangement_int_terms_tex(n, per_line=6 if n >= 8 else 0)
        sign_str = "+1" if n % 2 == 0 else "-1"
        one_step_prod = n * d1

        statement_html = (
            f"将{ctx}，要求{cond}（即对一切 $i\\in\\{{1,\\dots,{n}\\}}$ 均有 $\\sigma(i)\\ne i$）。"
            f"求合法的分配方案总数 $D_{n}$。"
        )
        steps_html = (
            f'<ol class="step-list">'
            f"<li><strong>判口径与公式：</strong>每人（每元）均不可归位，即标准的 ${n}$ 元完全错排数 $D_{n}$。"
            f"设坏事件 $A_i=\\{{\\sigma(i)=i\\}}$，由容斥原理："
            f"$$D_{n}={n}!\\sum_{{k=0}}^{{{n}}}\\frac{{(-1)^k}}{{k!}}=\\sum_{{k=0}}^{{{n}}}(-1)^k\\binom{{{n}}}{{k}}({n}-k)!$$</li>"
            f"<li><strong>逐项展开与算值：</strong>代入 ${n}!={nf}$，"
            f"$$\\begin{{aligned}}D_{n}&={n}!\\left({frac_exp}\\right)\\\\"
            f"&={int_exp}=\\boxed{{{dn}}}.\\end{{aligned}}$$</li>"
            f"</ol>"
        )
        nearest_e = int(math.floor(nf / math.e + 0.5))
        assert nearest_e == dn
        check_html = (
            f"<strong>双重递推复核：</strong>"
            f"① 二阶递推 $D_{n}=({n}-1)(D_{{{n-1}}}+D_{{{n-2}}})={n-1}\\times({d1}+{d2})={n-1}\\times{d1+d2}={dn}$；"
            f"② 一阶递推 $D_{n}={n}D_{{{n-1}}}+(-1)^{n}={n}\\times{d1}{sign_str}={one_step_prod}{sign_str}={dn}$；"
            f"③ 最近整数 $\\lfloor {n}!/e+\\tfrac{{1}}{{2}}\\rfloor={nearest_e}$，三路全合。"
        )

        probs.append(
            make_problem(
                pid=pid,
                subfamily=subfamily,
                layout="double",
                params_tag=f"单轮完全错排 | n={n} ({short_ctx})",
                title=f"{n} 元完全错排 D_{n}（{short_ctx}）",
                source_ref="PPT3 S19–23 · 完全错排基本型",
                answer_short=fmt_int(dn),
                statement_html=statement_html,
                visual_svg="",
                visual_caption="",
                steps_html=steps_html,
                check_html=check_html,
            )
        )

    two_round_contexts = {
        4: ("4 名编辑分两轮校对 4 份不同文稿", "PPT3 S23 变式（n=4）"),
        5: ("5 名工程师分两轮测试 5 台不同样机", "PPT3 S23 变式（n=5）"),
        6: ("6 名学生分两轮汇报 6 个不同课题", "PPT3 S23 变式（n=6）"),
        7: ("7 名审稿人分两轮审阅 7 本不同的书", "PPT3 S23 原题（7人审7书）"),
        8: ("8 名质检员分两轮抽检 8 批不同产品", "PPT3 S23 变式（n=8）"),
        9: ("9 名助教分两轮批改 9 组不同实验报告", "PPT3 S23 变式（n=9）"),
    }

    for n in (4, 5, 6, 7, 8, 9):
        counter[0] += 1
        pid = f"C3-{counter[0]:02d}"
        nf = fact(n)
        dn = derangement(n)
        d1 = derangement(n - 1)
        ans = nf * dn
        ctx, src = two_round_contexts[n]
        int_exp = derangement_int_terms_tex(n, per_line=6 if n >= 8 else 0)
        sign_str = "+1" if n % 2 == 0 else "-1"
        tag_extra = " · PPT3 S23原题" if n == 7 else ""

        statement_html = (
            f"{ctx}。第一轮每人任领 1 项且互不相同，第二轮全部重新分配，要求每人两轮领到的不是同一项。"
            f"问<strong>两轮合计</strong>共有多少种不同的有序分配方案？"
        )
        dn_eq = (
            f"$$\\begin{{aligned}}D_{n}&=\\sum_{{k=0}}^{{{n}}}(-1)^k\\frac{{{n}!}}{{k!}}\\\\"
            f"&={int_exp}={dn}.\\end{{aligned}}$$"
            if n >= 8
            else f"$$D_{n}=\\sum_{{k=0}}^{{{n}}}(-1)^k\\frac{{{n}!}}{{k!}}={int_exp}={dn}.$$"
        )
        steps_html = (
            f'<ol class="step-list">'
            f"<li><strong>拆成两步（首轮自由 × 次轮错排）：</strong>"
            f"第一轮无任何禁位，${n}$ 人领 ${n}$ 项共有 ${n}!={nf}$ 种；"
            f"固定第一轮结果后，第二轮等价于相对第一轮的全错排，有 $D_{n}$ 种。</li>"
            f"<li><strong>展开 $D_{n}$：</strong>{dn_eq}</li>"
            f"<li><strong>乘法原理汇总：</strong>"
            f"$$n!\\cdot D_n={n}!\\cdot D_{n}={nf}\\times{dn}=\\boxed{{{ans}}}.$$</li>"
            f"</ol>"
        )
        check_html = (
            f"<strong>口径警报 &amp; 复核：</strong>"
            f"$D_{n}={n}D_{{{n-1}}}+(-1)^{n}={n}\\times{d1}{sign_str}={dn}$ 核对无误。"
            f"<strong>易错对比：</strong>若题目改说「第一轮分配结果已给定，只求第二轮重分方案数」，"
            f"则<strong>不乘 ${n}!$</strong>，答案直接为 $D_{n}={dn}$！"
        )

        probs.append(
            make_problem(
                pid=pid,
                subfamily=subfamily,
                layout="double",
                params_tag=f"两轮重分 | n={n}{tag_extra}",
                title=f"{n} 人两轮重分不同 n!·D_{n}" + ("（PPT3 S23 原题）" if n == 7 else ""),
                source_ref=src,
                answer_short=fmt_int(ans),
                statement_html=statement_html,
                visual_svg="",
                visual_caption="",
                steps_html=steps_html,
                check_html=check_html,
            )
        )

    return probs


def _gen_c3b(counter: list[int]) -> list[dict[str, Any]]:
    """C3B: 18 double problems (12 exact-j fixed points + 6 at-least-j fixed points)."""
    subfamily = "C3B · 恰好/至少归位"
    probs: list[dict[str, Any]] = []

    # 12 problems: exact j in {1, 2, 3} for n in {5, 6, 7, 8}
    for n in (5, 6, 7, 8):
        for j in (1, 2, 3):
            counter[0] += 1
            pid = f"C3-{counter[0]:02d}"
            m = n - j
            c_nj = comb(n, j)
            dm = derangement(m)
            ans = c_nj * dm
            int_exp = derangement_int_terms_tex(m)

            # Build binomial numerical expansion C(n,j) = n(n-1)... / j!
            num_prod = r"\cdot".join(str(n - t) for t in range(j))
            den_prod = str(fact(j)) if j > 1 else "1"
            c_calc = f"\\frac{{{num_prod}}}{{{den_prod}}}={c_nj}" if j > 1 else f"{n}"

            statement_html = (
                f"将 ${n}$ 份属于不同人的文件重新发还给这 ${n}$ 人（每人一份），"
                f"要求<strong>恰好有 ${j}$ 人</strong>拿回自己的文件，其余 ${m}$ 人均未拿回自己的文件。求合法发法数 $D_{n}({j})$。"
            )
            steps_html = (
                f'<ol class="step-list">'
                f"<li><strong>判口径与建模：</strong>「恰好 ${j}$ 人归位」按归位者子集 $S$（$|S|={j}$）互斥分类："
                f"先选定归位集 $S$，再让余下 ${m}$ 人全部错排，公式为 $D_{n}({j})=\\binom{{{n}}}{{{j}}}D_{{{m}}}$。</li>"
                f"<li><strong>计算归位集选法：</strong>$\\binom{{{n}}}{{{j}}}={c_calc}$。</li>"
                f"<li><strong>展开余下 ${m}$ 人错排并相乘：</strong>"
                f"$$D_{{{m}}}=\\sum_{{k=0}}^{{{m}}}(-1)^k\\frac{{{m}!}}{{k!}}={int_exp}={dm},$$"
                f"$$D_{n}({j})=\\binom{{{n}}}{{{j}}}D_{{{m}}}={c_nj}\\times{dm}=\\boxed{{{ans}}}.$$</li>"
                f"</ol>"
            )

            extra_check = ""
            if j == 1:
                dn = derangement(n)
                sgn = "+1" if n % 2 == 0 else "-1"
                extra_check = f"；且 $j=1$ 满足 $D_{n}(1)={n}D_{{{n-1}}}=D_{n}-(-1)^{n}={dn}-({sgn})={ans}$"
            elif m >= 2:
                d_prev = derangement(m - 1)
                sgn_m = "+1" if m % 2 == 0 else "-1"
                extra_check = f"；一阶递推验 $D_{{{m}}}={m}D_{{{m-1}}}+(-1)^{m}={m}\\times{d_prev}{sgn_m}={dm}$"

            check_html = (
                f"<strong>复核与口诀：</strong>「恰好 ${j}$ 人归位」无需再套外层容斥——"
                f"选定 $S$ 后余下 ${m}$ 人全错排已把各归位集彻底互斥隔开{extra_check}。"
            )

            probs.append(
                make_problem(
                    pid=pid,
                    subfamily=subfamily,
                    layout="double",
                    params_tag=f"恰好归位 | n={n}, j={j}",
                    title=f"{n} 人中恰好 {j} 人归位 C({n},{j})·D_{m}",
                    source_ref="PPT3 S19–23 · 部分错排 D_n(j)",
                    answer_short=fmt_int(ans),
                    statement_html=statement_html,
                    visual_svg="",
                    visual_caption="",
                    steps_html=steps_html,
                    check_html=check_html,
                )
            )

    # 6 problems: at least j=1 and at least j=2 for n in {5, 6, 7}
    for n in (5, 6, 7):
        nf = fact(n)
        dn = derangement(n)
        dn1 = derangement(n - 1)
        int_exp_n = derangement_int_terms_tex(n)
        int_exp_n1 = derangement_int_terms_tex(n - 1)

        # j >= 1
        counter[0] += 1
        pid1 = f"C3-{counter[0]:02d}"
        ans1 = nf - dn
        # Direct PIE sum_{k=1}^n (-1)^{k-1} n!/k!
        direct_terms = signed_sum_tex(
            [(1 if (k - 1) % 2 == 0 else -1, str(nf // fact(k))) for k in range(1, n + 1)]
        )
        # Sum of exact t=1..n
        exact_list_1 = [comb(n, t) * derangement(n - t) for t in range(1, n + 1)]
        assert sum(exact_list_1) == ans1
        exact_sum_1_str = "+".join(str(x) for x in exact_list_1)

        probs.append(
            make_problem(
                pid=pid1,
                subfamily=subfamily,
                layout="double",
                params_tag=f"至少归位 | n={n}, j≥1",
                title=f"{n} 人中至少 1 人归位（补集法 n!−D_{n}）",
                source_ref="PPT3 S19–23 · 错排补集型",
                answer_short=fmt_int(ans1),
                statement_html=(
                    f"${n}$ 人各自随机取回一件标有姓名的物品，求<strong>至少有 1 人</strong>拿回自己物品的分配方案数。"
                ),
                steps_html=(
                    f'<ol class="step-list">'
                    f"<li><strong>取补集（反面 = 无人归位）：</strong>"
                    f"全排列共 ${n}!={nf}$ 种，反面为完全错排 $D_{n}$，故所求为 "
                    f"$N_{{\\ge 1}}=n!-D_n=\\sum_{{k=1}}^{{{n}}}(-1)^{{k-1}}\\binom{{{n}}}{{k}}({n}-k)!$。</li>"
                    f"<li><strong>逐项展开 $D_{n}$ 并作差：</strong>"
                    f"$$D_{n}=\\sum_{{k=0}}^{{{n}}}(-1)^k\\frac{{{n}!}}{{k!}}={int_exp_n}={dn},$$"
                    f"$$N_{{\\ge 1}}={n}!-D_{n}={nf}-{dn}=\\boxed{{{ans1}}}.$$</li>"
                    f"</ol>"
                ),
                check_html=(
                    f"<strong>双路验算：</strong>"
                    f"① 直接容斥展开 ${direct_terms}={ans1}$；"
                    f"② 按恰好归位人数求和 $\\sum_{{t=1}}^{{{n}}}D_{n}(t)={exact_sum_1_str}={ans1}$；"
                    f"补集「至多 0 人归位」即 $D_{n}={dn}$。"
                ),
            )
        )

        # j >= 2
        counter[0] += 1
        pid2 = f"C3-{counter[0]:02d}"
        exact1 = n * dn1
        at_most_1 = dn + exact1
        ans2 = nf - at_most_1
        exact_list_2 = [comb(n, t) * derangement(n - t) for t in range(2, n + 1)]
        assert sum(exact_list_2) == ans2
        exact_sum_2_str = "+".join(str(x) for x in exact_list_2)

        probs.append(
            make_problem(
                pid=pid2,
                subfamily=subfamily,
                layout="double",
                params_tag=f"至少归位 | n={n}, j≥2",
                title=f"{n} 人中至少 2 人归位（n!−D_{n}−{n}D_{n-1}）",
                source_ref="PPT3 S19–23 · 错排双层补集",
                answer_short=fmt_int(ans2),
                statement_html=(
                    f"${n}$ 人各自随机取回一件标有姓名的物品，求<strong>至少有 2 人</strong>拿回自己物品的分配方案数"
                    f"（并顺带给出补集「至多 1 人归位」的值）。"
                ),
                steps_html=(
                    f'<ol class="step-list">'
                    f"<li><strong>取补集（反面 = 至多 1 人归位）：</strong>"
                    f"「至少 2 人归位」的反面是「0 人归位」或「恰 1 人归位」，即 "
                    f"$N_{{\\ge 2}}=n!-D_n-\\binom{{n}}{{1}}D_{{n-1}}=n!-D_n-nD_{{n-1}}$。</li>"
                    f"<li><strong>分别展开 $D_{n}$ 与 $D_{{{n-1}}}$：</strong>"
                    f"$$\\begin{{aligned}}D_{n}&={int_exp_n}={dn},\\\\"
                    f"D_{{{n-1}}}&={int_exp_n1}={dn1}\\implies {n}D_{{{n-1}}}={n}\\times{dn1}={exact1}.\\end{{aligned}}$$</li>"
                    f"<li><strong>作差得解：</strong>"
                    f"$N_{{\\ge 2}}={nf}-{dn}-{exact1}={nf}-{at_most_1}=\\boxed{{{ans2}}}$（至多 1 人归位为 ${at_most_1}$）。</li>"
                    f"</ol>"
                ),
                check_html=(
                    f"<strong>分类加和验算：</strong>"
                    f"$\\sum_{{t=2}}^{{{n}}}\\binom{{{n}}}{{t}}D_{{{n}-t}}={exact_sum_2_str}={ans2}$。"
                    f"注意 $D_{n}$ 与 ${n}D_{{{n-1}}}$ 仅差 $1$（${dn}$ vs ${exact1}$），考场可一眼自检！"
                ),
            )
        )

    return probs


def _gen_c3c(counter: list[int]) -> list[dict[str, Any]]:
    """C3C: 18 double problems (6 B4-family + 6 m-restricted-rest-free + 6 B5-family)."""
    subfamily = "C3C · 指定人员/部分禁位/仅查两人"
    probs: list[dict[str, Any]] = []

    # Subgroup 1 (6 problems): 甲必归、乙必不归且总恰 j 人归位
    b4_params = [(5, 2), (6, 2), (6, 3), (7, 2), (7, 3), (8, 2)]
    for n, j in b4_params:
        counter[0] += 1
        pid = f"C3-{counter[0]:02d}"
        m = n - j
        choose_other = comb(n - 2, j - 1)
        dm = derangement(m)
        ans = choose_other * dm
        int_exp = derangement_int_terms_tex(m)
        is_b4 = (n == 7 and j == 2)
        src = "B4 原题 · PPT3 S19–23" if is_b4 else f"B4 变式 · PPT3 S19–23 (n={n}, j={j})"
        tag_extra = " · B4原题" if is_b4 else ""

        # Partition check of total C(n, j) into 4 甲/乙 classes
        c_both = comb(n - 2, j - 2)
        c_only_a = comb(n - 2, j - 1)
        c_only_b = comb(n - 2, j - 1)
        c_none = comb(n - 2, j)
        c_tot = comb(n, j)
        assert c_both + c_only_a + c_only_b + c_none == c_tot

        c_calc = (
            f"\\frac{{{n-2}\\cdot{n-3}}}{{2}}={choose_other}"
            if j - 1 == 2
            else str(choose_other)
        )

        statement_html = (
            f"${n}$ 个不同的包分别还给 ${n}$ 人（每人一个）。要求<strong>恰好有 ${j}$ 人</strong>拿回原包，"
            f"其中<strong>甲必须拿回，乙不得拿回</strong>。求合法还法数。"
        )
        steps_html = (
            f'<ol class="step-list">'
            f"<li><strong>锁定归位集合 $S$：</strong>总归位集 $S$ 满足 $|S|={j}$ 且 $\\text{{甲}}\\in S,\\;\\text{{乙}}\\notin S$。"
            f"故只需从除甲、乙外的 ${n-2}$ 人中再选 ${j-1}$ 人加入 $S$，有 $\\binom{{{n-2}}}{{{j-1}}}={c_calc}$ 种。</li>"
            f"<li><strong>其余 ${m}$ 人完全错排：</strong>固定 $S$ 中 ${j}$ 人归位后，余下 ${m}$ 人（<strong>天然包含乙</strong>）全不得归位："
            f"$$D_{{{m}}}=\\sum_{{k=0}}^{{{m}}}(-1)^k\\frac{{{m}!}}{{k!}}={int_exp}={dm}.$$</li>"
            f"<li><strong>相乘得解：</strong>"
            f"$\\binom{{{n-2}}}{{{j-1}}}D_{{{m}}}={choose_other}\\times{dm}=\\boxed{{{ans}}}$。</li>"
            f"</ol>"
        )
        check_html = (
            f"<strong>防重复限制 &amp; 四分区复核：</strong>乙已在错排的 ${m}$ 人里，绝不可对乙再另扣！"
            f"无个别限制的 $\\binom{{{n}}}{{{j}}}={c_tot}$ 按甲乙拆为 "
            f"${c_both}(\\text{{同归}})+{c_only_a}(\\text{{仅甲}})+{c_only_b}(\\text{{仅乙}})+{c_none}(\\text{{皆不}})={c_tot}$，"
            f"故本题恰占总恰 ${j}$ 归位数 ${c_tot*dm}$ 的 $\\frac{{{c_only_a}}}{{{c_tot}}}$。"
        )

        probs.append(
            make_problem(
                pid=pid,
                subfamily=subfamily,
                layout="double",
                params_tag=f"甲归乙不归 | n={n}, j={j}{tag_extra}",
                title=f"{n} 人恰 {j} 归位（甲必归、乙必不归）" + (" [B4原题]" if is_b4 else ""),
                source_ref=src,
                answer_short=fmt_int(ans),
                statement_html=statement_html,
                visual_svg="",
                visual_caption="",
                steps_html=steps_html,
                check_html=check_html,
            )
        )

    # Subgroup 2 (6 problems): 仅 m 人禁归位、余 n-m 人完全自由
    part_params = [(5, 3), (6, 3), (6, 4), (7, 4), (7, 5), (8, 4)]
    for n, m in part_params:
        counter[0] += 1
        pid = f"C3-{counter[0]:02d}"
        free_cnt = n - m
        coeffs = [comb(m, k) for k in range(m + 1)]
        ans = rook_pie(n, coeffs)
        sym_exp, num_exp = pie_binom_fact_tex(n, m)
        poly_str = poly_to_tex(coeffs)

        # Recurrence check: F(n, m) = F(n, m-1) - F(n-1, m-1)
        f_nm1 = rook_pie(n, [comb(m - 1, k) for k in range(m)])
        f_n1m1 = rook_pie(n - 1, [comb(m - 1, k) for k in range(m)])
        assert f_nm1 - f_n1m1 == ans
        dn = derangement(n)
        nf = fact(n)

        statement_html = (
            f"将编号为 $1,\\dots,{n}$ 的 ${n}$ 件物品分给对应的 ${n}$ 人（每人一件）。"
            f"仅要求<strong>前 ${m}$ 人均不得拿到自己的物品</strong>，其余 ${free_cnt}$ 人完全自由（拿到与否不限）。求合法分配数 $F({n},{m})$。"
        )
        steps_html = (
            f'<ol class="step-list">'
            f"<li><strong>判口径（部分禁位容斥）：</strong>仅设受限的 ${m}$ 个坏事件 $A_i=\\{{\\sigma(i)=i\\}}$ ($i=1,\\dots,{m}$)。"
            f"任取 $k$ 个同时发生有 $\\binom{{{m}}}{{k}}$ 种，余下 ${n}-k$ 人自由全排 $({n}-k)!$ 种，故 $S_k=\\binom{{{m}}}{{k}}({n}-k)!$。</li>"
            f"<li><strong>完整容斥展开：</strong>"
            f"$$\\begin{{aligned}}F({n},{m})&=\\sum_{{k=0}}^{{{m}}}(-1)^k\\binom{{{m}}}{{k}}({n}-k)!\\\\"
            f"&={sym_exp}\\\\"
            f"&={num_exp}=\\boxed{{{ans}}}.\\end{{aligned}}$$</li>"
            f"<li><strong>等价棋盘视角：</strong>禁格仅为前 ${m}$ 个互不同行同列的对角单格，"
            f"$R(x)=(1+x)^{{{m}}}={poly_str}$，代入式 (6.5) $\\sum (-1)^k r_k({n}-k)!$ 与上式完全一致。</li>"
            f"</ol>"
        )
        check_html = (
            f"<strong>递推与夹逼复核：</strong>"
            f"满足 $F({n},{m})=F({n},{m-1})-F({n-1},{m-1})={f_nm1}-{f_n1m1}={ans}$；"
            f"且合理落在全错排与全排列之间：$D_{n}={dn} \\lt {ans} \\lt {n}!={nf}$。"
        )

        probs.append(
            make_problem(
                pid=pid,
                subfamily=subfamily,
                layout="double",
                params_tag=f"部分禁位 | n={n}, 仅m={m}人禁归",
                title=f"{n} 人中仅 {m} 人禁归位、余 {free_cnt} 人自由",
                source_ref=f"PPT3 S19–23 & S51 · 部分禁位容斥/棋盘 R=(1+x)^{m}",
                answer_short=fmt_int(ans),
                statement_html=statement_html,
                visual_svg="",
                visual_caption="",
                steps_html=steps_html,
                check_html=check_html,
            )
        )

    # Subgroup 3 (6 problems): 仅检查甲乙二人（其余 n-2 人完全自由不限）
    for n in (6, 7, 8):
        nf = fact(n)
        fn1 = fact(n - 1)
        fn2 = fact(n - 2)
        ans_exact1 = 2 * (fn1 - fn2)
        ans_none = nf - 2 * fn1 + fn2
        assert fn2 + ans_exact1 + ans_none == nf

        # Variant A: 恰 1 人归位
        counter[0] += 1
        pid_e1 = f"C3-{counter[0]:02d}"
        is_b5 = (n == 8)
        src_e1 = "B5 原题 · PPT3 S7–12" if is_b5 else f"B5 变式 · 仅查甲乙恰 1 归位 (n={n})"
        tag_e1 = f"仅查甲乙恰1归 | n={n}" + (" · B5原题" if is_b5 else "")

        probs.append(
            make_problem(
                pid=pid_e1,
                subfamily=subfamily,
                layout="double",
                params_tag=tag_e1,
                title=f"{n} 人仅查甲乙：恰 1 人归位（余 {n-2} 人不限）" + (" [B5原题]" if is_b5 else ""),
                source_ref=src_e1,
                answer_short=fmt_int(ans_exact1),
                statement_html=(
                    f"${n}$ 人各领一本互不相同的旧书（每本原属其中一人）。"
                    f"要求<strong>甲、乙二人中恰好有 1 人</strong>拿回自己的书，其余 ${n-2}$ 人是否拿回完全不限。求合法发法数。"
                ),
                steps_html=(
                    f'<ol class="step-list">'
                    f"<li><strong>判口径（绝非错排！）：</strong>其余 ${n-2}$ 人无禁位，故固定后直接用阶乘而非 $D_{{n-k}}$。"
                    f"设 $A=\\{{\\text{{甲归位}}\\}},\\;B=\\{{\\text{{乙归位}}\\}}$, 则 $|A|=|B|={n-1}!={fn1}$，$|A\\cap B|={n-2}!={fn2}$。</li>"
                    f"<li><strong>计算恰 1 人归位：</strong>「甲归乙不归」有 ${n-1}!-{n-2}!={fn1}-{fn2}={fn1-fn2}$ 种，对称乘 $2$："
                    f"$$|A\\triangle B|=|A|+|B|-2|A\\cap B|=2\\bigl[({n}-1)!-({n}-2)!\\bigr]=2({fn1}-{fn2})=\\boxed{{{ans_exact1}}}.$$</li>"
                    f"</ol>"
                ),
                check_html=(
                    f"<strong>全划分核对：</strong>两人都归 ${fn2}$ + 恰 1 人归 ${ans_exact1}$ + 均不归 ${ans_none}"
                    f" = {nf} = {n}!$。<strong>与 B4 分界：</strong>余人自由用阶乘，全员限制才用错排 $D_k$！"
                ),
            )
        )

        # Variant B: 均不归位
        counter[0] += 1
        pid_no = f"C3-{counter[0]:02d}"
        probs.append(
            make_problem(
                pid=pid_no,
                subfamily=subfamily,
                layout="double",
                params_tag=f"仅查甲乙均不归 | n={n}",
                title=f"{n} 人仅查甲乙：均不归位（余 {n-2} 人不限）",
                source_ref=f"B5 变式 · 两事件补集/棋盘 R=(1+x)² (n={n})",
                answer_short=fmt_int(ans_none),
                statement_html=(
                    f"${n}$ 人各领一本互不相同的旧书（每本原属其中一人）。"
                    f"要求<strong>甲、乙二人都不得</strong>拿回自己的书，其余 ${n-2}$ 人完全不限。求合法发法数。"
                ),
                steps_html=(
                    f'<ol class="step-list">'
                    f"<li><strong>判口径与两事件容斥：</strong>设 $A=\\{{\\text{{甲归位}}\\}},\\;B=\\{{\\text{{乙归位}}\\}}$，其余 ${n-2}$ 人不限。"
                    f"所求为 $|\\overline{{A}}\\cap\\overline{{B}}|=n!-|A|-|B|+|A\\cap B|$（等价棋盘 $R(x)=(1+x)^2=1+2x+x^2$）。</li>"
                    f"<li><strong>逐项代入阶乘算值：</strong>${n}!={nf},\\;{n-1}!={fn1},\\;{n-2}!={fn2}$，"
                    f"$$\\begin{{aligned}}|\\overline{{A}}\\cap\\overline{{B}}|&={n}!-2\\cdot {n-1}!+{n-2}!\\\\"
                    f"&={nf}-2\\times{fn1}+{fn2}={nf}-{2*fn1}+{fn2}=\\boxed{{{ans_none}}}.\\end{{aligned}}$$</li>"
                    f"</ol>"
                ),
                check_html=(
                    f"<strong>化简复核 &amp; 分区验算：</strong>提公因式得 "
                    f"$({n}^2-3\\cdot{n}+3)({n}-2)!={n*n-3*n+3}\\times{fn2}={ans_none}$；"
                    f"与同归 ${fn2}$、恰 1 归 ${ans_exact1}$ 相加恰为 ${nf}={n}!$。"
                ),
            )
        )

    return probs


def _gen_c3d(counter: list[int]) -> list[dict[str, Any]]:
    """C3D: 7 single problems (4 one-pair twins N=4..7 + 3 two-pair twins N=4..6) with SVGs."""
    subfamily = "C3D · 双胞胎分块棋盘错排"
    probs: list[dict[str, Any]] = []

    block_2x2 = [1, 4, 2]

    # Subgroup 1: 1 pair of twins, N in {4, 5, 6, 7}
    for n_total in (4, 5, 6, 7):
        counter[0] += 1
        pid = f"C3-{counter[0]:02d}"
        m_ord = n_total - 2
        ord_poly = poly_pow([1, 1], m_ord)
        coeffs = poly_mul(block_2x2, ord_poly)
        ans = rook_pie(n_total, coeffs)
        dn = derangement(n_total)
        nf = fact(n_total)

        svg = render_twin_board_svg(n_total, 1, coeffs)
        cap = (
            f"图 {pid}：1 对双胞胎（a,b 构成 2×2 满禁块）+ {m_ord} 名普通学生（对角单格）的 "
            f"{n_total}×{n_total} 分块棋盘与多项式直乘分解。"
        )

        # Build detailed coefficient convolution table HTML
        coef_rows: list[str] = []
        for k, rk in enumerate(coeffs):
            c0 = comb(m_ord, k)
            c1 = comb(m_ord, k - 1)
            c2 = comb(m_ord, k - 2)
            assert c0 + 4 * c1 + 2 * c2 == rk
            calc_parts = []
            if c0:
                calc_parts.append(f"{c0}")
            if c1:
                calc_parts.append(f"4\\cdot{c1}")
            if c2:
                calc_parts.append(f"2\\cdot{c2}")
            calc_str = "+".join(calc_parts) if calc_parts else "0"
            rem = n_total - k
            rem_f = fact(rem)
            term_val = rk * rem_f
            sgn_str = "+" if k % 2 == 0 else "-"
            coef_rows.append(
                f"<tr><td>${k}$</td><td>${calc_str} = \\mathbf{{{rk}}}$</td>"
                f"<td>${rem}!={rem_f}$</td><td>${sgn_str}{rk}\\times{rem_f}={sgn_str}{term_val}$</td></tr>"
            )

        # Build Formula (6.5) symbolic and numeric lines
        sym_65 = signed_sum_tex(
            [(1 if k % 2 == 0 else -1, f"{rk}\\cdot{n_total - k}!" if k > 0 else f"{n_total}!")
             for k, rk in enumerate(coeffs)]
        )
        num_65 = signed_sum_tex(
            [(1 if k % 2 == 0 else -1, str(rk * fact(n_total - k)))
             for k, rk in enumerate(coeffs)]
        )

        ord_tex = poly_to_tex(ord_poly)
        full_tex = poly_to_tex(coeffs)
        ratio_pct = 100.0 * ans / nf
        is_orig_note = "（对应 B6 / 南大作业 2.1 之具体规模）" if n_total in (5, 6) else ""

        statement_html = (
            f"共 ${n_total}$ 名学生，其中含 <strong>1 对双胞胎</strong>（记为 $a,b$）与 ${m_ord}$ 名普通学生（记为 $1,\\dots,{m_ord}$）。"
            f"老师将 ${n_total}$ 份作业一一退还，每人一份，要求<strong>每人都拿不到自己的作业</strong>，"
            f"且<strong>双胞胎 $a,b$ 也不能互相拿到对方的作业</strong>。求合法退还方案总数 $T$。"
        )
        steps_html = (
            f'<ol class="step-list">'
            f"<li><strong>画禁格并分块（式 6.4）：</strong>以行=收件人、列=作业原主建 ${n_total}\\times{n_total}$ 棋盘。"
            f"双胞胎 $a,b$ 禁 $(a,a),(a,b),(b,a),(b,b)$，形成 1 个满 $2\\times 2$ 方块 $B_1$（放 0/1/2 个互不攻击车各有 $1,4,2$ 法，"
            f"故 $R(B_1,x)=1+4x+2x^2$）；其余 ${m_ord}$ 名普通学生形成 ${m_ord}$ 个对角孤立单格，每格 $1+x$。"
            f"各块互不共行同列，直接相乘："
            f'<div class="formula-box">$$\\begin{{aligned}}R(x)&=(1+4x+2x^2)(1+x)^{{{m_ord}}}=(1+4x+2x^2)({ord_tex})\\\\'
            f"&={full_tex}.\\end{{aligned}}$$</div></li>"
            f"<li><strong>逐项读出系数 $r_k$ 并代入棋盘容斥（式 6.5）：</strong>"
            f"由 $r_k=\\binom{{{m_ord}}}{{k}}+4\\binom{{{m_ord}}}{{k-1}}+2\\binom{{{m_ord}}}{{k-2}}$，逐项计算下表："
            f'<table class="term-table">'
            f"<thead><tr><th>$k$</th><th>系数 $r_k$ 展开计算</th><th>$({n_total}-k)!$</th><th>式 (6.5) 贡献 $(-1)^k r_k({n_total}-k)!$</th></tr></thead>"
            f"<tbody>{''.join(coef_rows)}"
            f'<tr class="sum-row"><td colspan="3">逐项代数和（合法退还方案数 $T$）</td><td>$\\mathbf{{{ans}}}$</td></tr>'
            f"</tbody></table></li>"
            f"<li><strong>容斥汇总求最终值：</strong>"
            f'<div class="formula-box">$$\\begin{{aligned}}T&=\\sum_{{k=0}}^{{{n_total}}}(-1)^k r_k({n_total}-k)!={sym_65}\\\\'
            f"&={num_65}=\\boxed{{{ans}}}.\\end{{aligned}}$$</div></li>"
            f"</ol>"
        )

        extra_intuition = ""
        if n_total == 4:
            extra_intuition = "直接组合复核：双胞胎 $a,b$ 只能领 $1,2$ 的作业（$2!=2$ 种），普通生 $1,2$ 只能领 $a,b$ 的作业（$2!=2$ 种），共 $2\\times 2=4$ 种，完全一致！"
        else:
            extra_intuition = (
                f"比完全错排 $D_{n_total}={dn}$ 少了 ${dn - ans}$ 种（即在全错排中扣除了「$a$ 拿 $b$」或「$b$ 拿 $a$」的情形）。"
            )

        check_html = (
            f"<strong>交叉核验 &amp; 极限提醒：</strong>{extra_intuition}"
            f"合法概率 $T/{n_total}!={ans}/{nf}\\approx {ratio_pct:.2f}\\%$（随人数增大由夹逼定理趋近 $e^{{-1}}\\approx 36.79\\%$）。"
            f"所有系数已满足 $R(1)=7\\cdot 2^{{{m_ord}}}={sum(coeffs)}$ 校验！"
        )

        probs.append(
            make_problem(
                pid=pid,
                subfamily=subfamily,
                layout="single",
                params_tag=f"1对双胞胎 | N={n_total} (普通{m_ord}人)",
                title=f"1 对双胞胎 + {m_ord} 名普通学生禁互领错排（共 {n_total} 人）",
                source_ref=f"B6 · 南京大学作业 2.1 / PPT3 S51–53{is_orig_note}",
                answer_short=fmt_int(ans),
                statement_html=statement_html,
                visual_svg=svg,
                visual_caption=cap,
                steps_html=steps_html,
                check_html=check_html,
            )
        )

    # Subgroup 2: 2 pairs of twins, N in {4, 5, 6}
    two_block = poly_mul(block_2x2, block_2x2)  # [1, 8, 20, 16, 4]
    assert two_block == [1, 8, 20, 16, 4]

    for n_total in (4, 5, 6):
        counter[0] += 1
        pid = f"C3-{counter[0]:02d}"
        m_ord = n_total - 4
        ord_poly = poly_pow([1, 1], m_ord)
        coeffs = poly_mul(two_block, ord_poly)
        ans = rook_pie(n_total, coeffs)
        dn = derangement(n_total)
        nf = fact(n_total)

        svg = render_twin_board_svg(n_total, 2, coeffs)
        cap = (
            f"图 {pid}：2 对双胞胎（两个独立 2×2 满禁块 B₁, B₂）"
            + (f"+ {m_ord} 名普通学生（对角单格）" if m_ord > 0 else "（无普通学生）")
            + f"的 {n_total}×{n_total} 分块棋盘与多项式直乘分解。"
        )

        # Detailed coefficient table
        coef_rows = []
        for k, rk in enumerate(coeffs):
            calc_parts = []
            check_s = 0
            for j, bj in enumerate(ord_poly):
                idx_tb = k - j
                if 0 <= idx_tb < len(two_block):
                    tb = two_block[idx_tb]
                    check_s += tb * bj
                    calc_parts.append(f"{tb}" if bj == 1 else f"{tb}\\cdot{bj}")
            assert check_s == rk
            calc_str = "+".join(calc_parts) if calc_parts else "0"
            rem = n_total - k
            rem_f = fact(rem)
            term_val = rk * rem_f
            sgn_str = "+" if k % 2 == 0 else "-"
            coef_rows.append(
                f"<tr><td>${k}$</td><td>${calc_str} = \\mathbf{{{rk}}}$</td>"
                f"<td>${rem}!={rem_f}$</td><td>${sgn_str}{rk}\\times{rem_f}={sgn_str}{term_val}$</td></tr>"
            )

        sym_65 = signed_sum_tex(
            [(1 if k % 2 == 0 else -1, f"{rk}\\cdot{n_total - k}!" if k > 0 else f"{n_total}!")
             for k, rk in enumerate(coeffs)]
        )
        num_65 = signed_sum_tex(
            [(1 if k % 2 == 0 else -1, str(rk * fact(n_total - k)))
             for k, rk in enumerate(coeffs)]
        )
        two_block_tex = poly_to_tex(two_block)
        ord_tex = poly_to_tex(ord_poly)
        full_tex = poly_to_tex(coeffs)

        ord_desc = f"以及 ${m_ord}$ 名普通学生" if m_ord > 0 else "（无普通学生）"
        ord_factor_desc = (
            f"再与 ${m_ord}$ 个独立对角单格的 $(1+x)^{{{m_ord}}}={ord_tex}$ 相乘"
            if m_ord > 0
            else "无额外普通单格，故直接即为总棋盘多项式"
        )
        is_b6v2 = (n_total == 6)

        statement_html = (
            f"共 ${n_total}$ 名学生，包含 <strong>2 对双胞胎</strong>（第一对 $a_1,a_2$，第二对 $b_1,b_2$）{ord_desc}。"
            f"老师将 ${n_total}$ 份作业一一退还，每人一份，要求每人拿不到自己的作业，且<strong>任一对双胞胎之间也不能互领对方作业</strong>。"
            f"求合法退还方案总数 $T$。"
        )
        steps_html = (
            f'<ol class="step-list">'
            f"<li><strong>独立分块建棋盘多项式（式 6.4）：</strong>"
            f"两对双胞胎分别占互不相交的行/列集 $\\{{a_1,a_2\\}}$ 与 $\\{{b_1,b_2\\}}$，形成两个独立 $2\\times 2$ 满禁块 $B_1,B_2$，"
            f"各贡献 $1+4x+2x^2$。先平方得 $(1+4x+2x^2)^2=1+8x+(16+4)x^2+16x^3+4x^4={two_block_tex}$。"
            f"{ord_factor_desc}："
            f'<div class="formula-box">$$R(x)=(1+4x+2x^2)^2(1+x)^{{{m_ord}}}={full_tex}.$$</div></li>'
            f"<li><strong>逐项计算 $r_k$ 与式 (6.5) 各项：</strong>"
            f'<table class="term-table">'
            f"<thead><tr><th>$k$</th><th>系数 $r_k$ 卷积计算</th><th>$({n_total}-k)!$</th><th>式 (6.5) 贡献 $(-1)^k r_k({n_total}-k)!$</th></tr></thead>"
            f"<tbody>{''.join(coef_rows)}"
            f'<tr class="sum-row"><td colspan="3">逐项代数和（合法退还方案数 $T$）</td><td>$\\mathbf{{{ans}}}$</td></tr>'
            f"</tbody></table></li>"
            f"<li><strong>容斥汇总求最终值：</strong>"
            f'<div class="formula-box">$$\\begin{{aligned}}T&=\\sum_{{k=0}}^{{{n_total}}}(-1)^k r_k({n_total}-k)!={sym_65}\\\\'
            f"&={num_65}=\\boxed{{{ans}}}.\\end{{aligned}}$$</div></li>"
            f"</ol>"
        )

        if n_total == 4:
            intuition = "直接组合复核：$a_1,a_2$ 只能领 $b_1,b_2$ 的作业（$2!=2$ 种），$b_1,b_2$ 只能领 $a_1,a_2$ 的作业（$2!=2$ 种），故 $2\\times 2=4$ 种，与容斥完美一致！"
        else:
            one_pair_ans = rook_pie(n_total, poly_mul(block_2x2, poly_pow([1, 1], n_total - 2)))
            intuition = (
                f"单调性复核：2 对双胞胎（${ans}$）$\\lt$ 1 对双胞胎（${one_pair_ans}$）$\\lt$ 完全错排 $D_{n_total}={dn}$，约束越紧方案越少！"
            )

        check_html = (
            f"<strong>多项式系数和 &amp; 单调性复核：</strong>"
            f"$R(1)=7^2\\cdot 2^{{{m_ord}}}={49 * (2 ** m_ord)}={sum(coeffs)}$（全部系数和核对无误）。"
            f"{intuition}"
        )

        probs.append(
            make_problem(
                pid=pid,
                subfamily=subfamily,
                layout="single",
                params_tag=f"2对双胞胎 | N={n_total} (普通{m_ord}人)" + (" · B6变式2" if is_b6v2 else ""),
                title=f"2 对双胞胎 + {m_ord} 名普通学生禁互领错排（共 {n_total} 人）" + (" [B6变式2]" if is_b6v2 else ""),
                source_ref="B6 变式 2 · PPT3 S51–53" if is_b6v2 else f"B6 扩展 · 2 对双胞胎分块棋盘 (N={n_total})",
                answer_short=fmt_int(ans),
                statement_html=statement_html,
                visual_svg=svg,
                visual_caption=cap,
                steps_html=steps_html,
                check_html=check_html,
            )
        )

    return probs


def _gen_c3e(counter: list[int]) -> list[dict[str, Any]]:
    """C3E: 3 single problems on fixed-point factorial moments & E[K], Var(K) (Textbook 3.36(4))."""
    subfamily = "C3E · 固定点阶乘矩与期望方差"
    probs: list[dict[str, Any]] = []

    # Precompute n=4 distribution for exact insertion
    d4 = [comb(4, k) * derangement(4 - k) for k in range(5)]
    assert d4 == [9, 8, 6, 0, 1]

    # Problem 1: r=1 -> sum k D_n(k) = n!, E[K] = 1
    counter[0] += 1
    pid1 = f"C3-{counter[0]:02d}"
    probs.append(
        make_problem(
            pid=pid1,
            subfamily=subfamily,
            layout="single",
            params_tag="固定点阶乘矩 | r=1, E[K]=1",
            title="一阶固定点矩证明与期望 E[K]=1（教材 3.36(4) r=1）",
            source_ref="教材第 4 版 p.164 习题 3.36(4) · B5a (r=1)",
            answer_short="Σk·D_n(k)=n!，E[K]=1",
            statement_html=(
                "设 $D_n(k)$ 表示 $n$ 元排列中恰好有 $k$ 个固定点（即满足 $\\sigma(i)=i$ 的 $i$ 恰有 $k$ 个）的排列数（$n\\ge 1$）。"
                "（1）证明一阶加权恒等式 $\\sum_{k=1}^{n} k\\,D_n(k)=n!$；"
                "（2）由此推导出均匀随机 $n$ 元排列的固定点数 $K$ 的期望 $E[K]$；"
                "（3）列出 $n=4$ 的全排列分布表进行逐项数值验算。"
            ),
            visual_svg=render_c3e_r1_svg(),
            visual_caption=f"图 {pid1}：一阶固定点矩双计数构造（先选排列 vs 先选标记）及 n=4 分布柱状核验。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>双计数证明 $\\sum_{k=1}^n k D_n(k)=n!$：</strong>"
                "构造标记对集合 $\\mathcal{T}_1=\\{(\\sigma,i):\\sigma\\in S_n,\\;i\\in\\{1,\\dots,n\\},\\;\\sigma(i)=i\\}$，用两种方式数 $|\\mathcal{T}_1|$："
                "<ul>"
                "<li><em>法一（按排列 $\\sigma$ 分组）：</em>恰有 $k$ 个固定点的排列共 $D_n(k)$ 个，每个排列可选出 $k$ 个固定点作为 $i$，故 "
                "$|\\mathcal{T}_1|=\\sum_{k=0}^{n} k\\,D_n(k)=0\\cdot D_n(0)+1\\cdot D_n(1)+2\\cdot D_n(2)+\\cdots+n\\cdot D_n(n)=\\sum_{k=1}^{n}k\\,D_n(k)$。</li>"
                "<li><em>法二（先选标记 $i$，再补全排列）：</em>先选定被标记的固定点 $i$（$n$ 种），强制 $\\sigma(i)=i$，其余 $n-1$ 个元素自由全排列（$(n-1)!$ 种），"
                "故 $|\\mathcal{T}_1|=n\\cdot(n-1)!=n!$。</li>"
                "</ul>"
                "两法计数同一集合，立即得 $\\sum_{k=1}^{n} k\\,D_n(k)=n!$。</li>"
                "<li><strong>推导出期望 $E[K]=1$：</strong>均匀随机取 $\\sigma\\in S_n$，每个排列概率 $\\frac{1}{n!}$，故"
                '<div class="formula-box">$$E[K]=\\sum_{k=0}^{n}k\\cdot P(K=k)=\\frac{1}{n!}\\sum_{k=1}^{n}k\\,D_n(k)=\\frac{n!}{n!}=\\boxed{1}\\quad(\\forall n\\ge 1).$$</div></li>'
                "<li><strong>$n=4$ 全排列分布表逐项验算（$4!=24$）：</strong>由 $D_4(k)=\\binom{4}{k}D_{4-k}$："
                '<table class="term-table">'
                "<thead><tr><th>固定点数 $k$</th><th>$0$</th><th>$1$</th><th>$2$</th><th>$3$</th><th>$4$</th><th>合计</th></tr></thead>"
                "<tbody>"
                "<tr><td>$D_4(k)=\\binom{4}{k}D_{4-k}$</td><td>$1\\cdot 9=9$</td><td>$4\\cdot 2=8$</td><td>$6\\cdot 1=6$</td><td>$4\\cdot 0=0$</td><td>$1\\cdot 1=1$</td><td>$\\mathbf{24=4!}$</td></tr>"
                '<tr class="sum-row"><td>加权项 $k\\cdot D_4(k)$</td><td>$0\\cdot 9=0$</td><td>$1\\cdot 8=8$</td><td>$2\\cdot 6=12$</td><td>$3\\cdot 0=0$</td><td>$4\\cdot 1=4$</td><td>$\\mathbf{24=4!}$</td></tr>'
                "</tbody></table>"
                "逐项求和 $0+8+12+0+4=24=4!$，从而 $E[K]=24/24=1$，完全吻合！</li>"
                "</ol>"
            ),
            check_html=(
                "<strong>代数法另证 &amp; 考场提示：</strong>"
                "亦可用吸收恒等式 $k D_n(k)=k\\binom{n}{k}D_{n-k}=n\\binom{n-1}{k-1}D_{(n-1)-(k-1)}=n D_{n-1}(k-1)$，"
                "对 $k=1\\dots n$ 求和即得 $n\\sum_{j=0}^{n-1}D_{n-1}(j)=n(n-1)!=n!$。考场遇固定点期望，切忌硬算 $D_n(k)$，直接「先选标记再自由排」或指示变量 $K=\\sum I_i$！"
            ),
        )
    )

    # Problem 2: r=2 -> sum k(k-1) D_n(k) = n!, Var(K) = 1 (n>=2)
    counter[0] += 1
    pid2 = f"C3-{counter[0]:02d}"
    probs.append(
        make_problem(
            pid=pid2,
            subfamily=subfamily,
            layout="single",
            params_tag="固定点阶乘矩 | r=2, Var(K)=1",
            title="二阶下降阶乘矩证明与方差 Var(K)=1（教材 3.36(4) r=2）",
            source_ref="教材第 4 版 p.164 习题 3.36(4) · B5a 变式 1 (r=2)",
            answer_short="Σk(k-1)D_n(k)=n!，Var(K)=1 (n≥2)",
            statement_html=(
                "设 $n\\ge 2$，$D_n(k)$ 为 $n$ 元排列中恰有 $k$ 个固定点的排列数。"
                "（1）证明二阶下降阶乘矩恒等式 $\\sum_{k=2}^{n} k(k-1)D_n(k)=n!$；"
                "（2）结合 $E[K]=1$，推导均匀随机 $n$ 元排列的固定点数 $K$ 的二阶矩 $E[K^2]$ 与方差 $\\mathrm{Var}(K)$；"
                "（3）用 $n=4$ 逐项数值验算，并说明为何必须要求 $n\\ge 2$。"
            ),
            visual_svg=render_c3e_r2_svg(),
            visual_caption=f"图 {pid2}：有序二元固定点标记双计数及 Var(K)=1 推导链路（含 n=1 边界警示）。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>双计数证明 $\\sum_{k=2}^n k(k-1)D_n(k)=n!$（$n\\ge 2$）：</strong>"
                "构造集合 $\\mathcal{T}_2=\\{(\\sigma,(i_1,i_2)):\\sigma\\in S_n,\\;i_1\\ne i_2,\\;\\sigma(i_1)=i_1,\\;\\sigma(i_2)=i_2\\}$："
                "<ul>"
                "<li><em>法一（按排列 $\\sigma$ 分组）：</em>恰有 $k$ 个固定点的排列中，有序选出 2 个互异固定点 $(i_1,i_2)$ 有 $k(k-1)$ 种"
                "（$k=0,1$ 时乘积自然为 $0$），故 $|\\mathcal{T}_2|=\\sum_{k=0}^{n}k(k-1)D_n(k)=\\sum_{k=2}^{n}k(k-1)D_n(k)$。</li>"
                "<li><em>法二（先选有序标记对 $(i_1,i_2)$）：</em>因 $n\\ge 2$，依次选互异的 $i_1,i_2$ 有 $n(n-1)$ 种，"
                "锁死 $\\sigma(i_1)=i_1,\\sigma(i_2)=i_2$ 后余下 $n-2$ 元任意排列有 $(n-2)!$ 种，故 $|\\mathcal{T}_2|=n(n-1)(n-2)!=n!$。</li>"
                "</ul>"
                "两法相等即证 $\\sum_{k=2}^{n}k(k-1)D_n(k)=n!$。</li>"
                "<li><strong>推导二阶矩与方差：</strong>除以 $n!$ 得二阶下降阶乘矩 $E[K(K-1)]=\\frac{n!}{n!}=1$。"
                "利用 $K^2=K(K-1)+K$ 及线性性："
                '<div class="formula-box">$$E[K^2]=E[K(K-1)]+E[K]=1+1=2,\\qquad \\mathrm{Var}(K)=E[K^2]-(E[K])^2=2-1^2=\\boxed{1}\\quad(n\\ge 2).$$</div></li>'
                "<li><strong>$n=4$ 逐项数值验算（$D_4(0..4)=9,8,6,0,1$）：</strong>"
                '<div class="formula-box">$$\\begin{aligned}\\sum_{k=2}^{4}k(k-1)D_4(k)&=2\\cdot 1\\cdot 6+3\\cdot 2\\cdot 0+4\\cdot 3\\cdot 1=12+0+12=24=4!,\\\\'
                "\\sum_{k=0}^{4}k^2 D_4(k)&=0^2\\cdot 9+1^2\\cdot 8+2^2\\cdot 6+3^2\\cdot 0+4^2\\cdot 1=0+8+24+0+16=48=2\\cdot 4!.\\end{aligned}$$</div>"
                "于是 $E[K(K-1)]=24/24=1$，$E[K^2]=48/24=2$，$\\mathrm{Var}(K)=2-1^2=1$，完全验证！</li>"
                "</ol>"
            ),
            check_html=(
                "<strong>边界警报（$n=1$ 为何不适用）：</strong>"
                "证明要求 $r=2\\le n$ 才能选出互异对 $(i_1,i_2)$。当 $n=1$ 时唯一排列恒有 $K\\equiv 1$，"
                "此时 $\\sum k(k-1)D_1(k)=0\\ne 1!$，且 $\\mathrm{Var}(K)=0$！写结论务必标明「$n\\ge 2$」。"
            ),
        )
    )

    # Problem 3: General r (0 <= r <= n), ordered + unordered binomial variant
    counter[0] += 1
    pid3 = f"C3-{counter[0]:02d}"
    probs.append(
        make_problem(
            pid=pid3,
            subfamily=subfamily,
            layout="single",
            params_tag="固定点阶乘矩 | 一般r阶 (有序+无序)",
            title="一般 r 阶固定点阶乘矩完整证明与无序二项矩变式（教材 3.36(4)）",
            source_ref="教材第 4 版 p.164 习题 3.36(4) · B5a 完整版",
            answer_short="有序=n!，无序=n!/r! (0≤r≤n)",
            statement_html=(
                "设 $D_n(k)$ 为 $n$ 元排列中恰有 $k$ 个固定点的排列数，对任意整数 $0\\le r\\le n$："
                "（1）证明有序下降阶乘矩恒等式 $\\sum_{k=r}^{n} k(k-1)\\cdots(k-r+1)\\,D_n(k)=n!$（约定 $r=0$ 时空乘积为 $1$，$k\\lt r$ 时权重为 $0$）；"
                "（2）证明其无序变式（二项矩）$\\sum_{k=r}^{n}\\binom{k}{r}D_n(k)=\\frac{n!}{r!}$ 并给出 $r\\gt n$ 时的取值。"
            ),
            visual_svg=render_c3e_general_svg(),
            visual_caption=f"图 {pid3}：一般 r 阶有序标记与无序子集双计数对照，及 n=4, r=0..4 全阶数值校验。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>（1）有序 $r$-标记双计数证明：</strong>"
                "令 $\\mathcal{T}_r=\\{(\\sigma,(i_1,\\dots,i_r)):\\sigma\\in S_n,\\;i_1,\\dots,i_r\\text{ 互异且 }\\sigma(i_t)=i_t\\;(1\\le t\\le r)\\}$。"
                "（$r=0$ 时唯一空元组对应每个排列，$|\\mathcal{T}_0|=\\sum_{k=0}^n D_n(k)=n!$ 显然成立。）对 $1\\le r\\le n$："
                "<ul>"
                "<li><em>法一（按排列分组）：</em>恰有 $k$ 个固定点的排列共 $D_n(k)$ 个，从中依次取 $r$ 个互异固定点有下降阶乘 "
                "$k^{\\underline{r}}=k(k-1)\\cdots(k-r+1)$ 种（$k\\lt r$ 时含因子 $0$），总计 $|\\mathcal{T}_r|=\\sum_{k=r}^{n}k^{\\underline{r}}\\,D_n(k)$。</li>"
                "<li><em>法二（先选有序 $r$-元组）：</em>从 $\\{1,\\dots,n\\}$ 中依次选 $r$ 个互异位置作固定点，有 "
                "$P(n,r)=n(n-1)\\cdots(n-r+1)=\\frac{n!}{(n-r)!}$ 种；固定后余下 $n-r$ 元任意排列有 $(n-r)!$ 种，故 "
                "$|\\mathcal{T}_r|=\\frac{n!}{(n-r)!}\\cdot(n-r)!=n!$。</li>"
                "</ul>"
                '两法相等即证：<div class="formula-box">$$\\sum_{k=r}^{n}k(k-1)\\cdots(k-r+1)\\,D_n(k)=\\boxed{n!}\\quad(0\\le r\\le n).$$</div></li>'
                "<li><strong>代数迭代另证（备选）：</strong>反复运用 $k D_n(k)=n D_{n-1}(k-1)$ 共 $r$ 次得 $k^{\\underline{r}}D_n(k)=n^{\\underline{r}}D_{n-r}(k-r)$，"
                "对 $k=r\\dots n$ 求和（令 $j=k-r$）：$n^{\\underline{r}}\\sum_{j=0}^{n-r}D_{n-r}(j)=\\frac{n!}{(n-r)!}\\cdot(n-r)!=n!$。</li>"
                "<li><strong>（2）无序变式（二项矩）与 $r\\gt n$ 边界：</strong>"
                "将 $r$ 个被选固定点改为<strong>无序子集</strong>（不区分先后），每个无序 $r$-子集恰对应 $r!$ 个有序元组，两端同除 $r!$："
                '<div class="formula-box">$$\\sum_{k=r}^{n}\\binom{k}{r}D_n(k)=\\frac{1}{r!}\\sum_{k=r}^{n}k^{\\underline{r}}D_n(k)=\\boxed{\\frac{n!}{r!}}\\quad(0\\le r\\le n),$$</div>'
                "亦即 $E\\!\\left[\\binom{K}{r}\\right]=\\frac{1}{r!}$。若 $r\\gt n$，没有任何排列拥有 $r$ 个固定点，求和为空，结果恒为 $\\mathbf{0}$。</li>"
                "</ol>"
            ),
            check_html=(
                "<strong>全阶速验（$n=4$）&amp; 泊松极限联系：</strong>"
                "对 $n=4$（$D_4(0..4)=9,8,6,0,1$），$r=0..4$ 时有序矩依次均为 $24=4!$，无序二项矩依次为 "
                "$24,24,12,4,1$（恰为 $4!/r!$），而 $r=5$ 时为 $0$。注：$E[K^{\\underline{r}}]=1$ 恰与均值 $\\lambda=1$ 的泊松分布 $\\mathrm{Poisson}(1)$ 各阶阶乘矩一致！"
            ),
        )
    )

    return probs


# ---------------------------------------------------------------------------
# Public entrypoint
# ---------------------------------------------------------------------------

def generate_problems() -> list[dict[str, Any]]:
    """Generate all 58 C3 problems in canonical order (C3A..C3E)."""
    counter = [0]
    problems: list[dict[str, Any]] = []
    problems.extend(_gen_c3a(counter))
    problems.extend(_gen_c3b(counter))
    problems.extend(_gen_c3c(counter))
    problems.extend(_gen_c3d(counter))
    problems.extend(_gen_c3e(counter))
    return problems


# ---------------------------------------------------------------------------
# Comprehensive brute-force & structural verification suite
# ---------------------------------------------------------------------------

def _brute_derangement(n: int) -> int:
    return sum(1 for p in itertools.permutations(range(n)) if all(p[i] != i for i in range(n)))


def _brute_exact_fixed(n: int, j: int) -> int:
    return sum(1 for p in itertools.permutations(range(n)) if sum(p[i] == i for i in range(n)) == j)


def _brute_at_least_fixed(n: int, j: int) -> int:
    return sum(1 for p in itertools.permutations(range(n)) if sum(p[i] == i for i in range(n)) >= j)


def _brute_b4(n: int, j: int) -> int:
    """p[0]==0 (甲归), p[1]!=1 (乙不归), total fixed == j."""
    return sum(
        1
        for p in itertools.permutations(range(n))
        if p[0] == 0 and p[1] != 1 and sum(p[i] == i for i in range(n)) == j
    )


def _brute_m_restricted(n: int, m: int) -> int:
    """First m people cannot get their own item; remaining n-m free."""
    return sum(1 for p in itertools.permutations(range(n)) if all(p[i] != i for i in range(m)))


def _brute_b5_exact1(n: int) -> int:
    return sum(1 for p in itertools.permutations(range(n)) if (p[0] == 0) ^ (p[1] == 1))


def _brute_b5_none(n: int) -> int:
    return sum(1 for p in itertools.permutations(range(n)) if p[0] != 0 and p[1] != 1)


def _brute_twins(n_total: int, n_pairs: int) -> int:
    """Every person forbidden own item; each twin pair (2p, 2p+1) also forbidden each other."""
    forbidden: set[tuple[int, int]] = {(i, i) for i in range(n_total)}
    for pair in range(n_pairs):
        a, b = 2 * pair, 2 * pair + 1
        forbidden.add((a, b))
        forbidden.add((b, a))
    return sum(
        1
        for p in itertools.permutations(range(n_total))
        if all((i, p[i]) not in forbidden for i in range(n_total))
    )


def _verify_math_by_bruteforce() -> None:
    """Brute-force verify EVERY n <= 7 problem family with itertools.permutations."""
    # 1. C3A: D_n for n=1..7 & two-round n!*D_n
    for n in range(1, 8):
        bf = _brute_derangement(n)
        assert derangement(n) == bf, f"D_{n} mismatch: {derangement(n)} vs {bf}"
        if n >= 2:
            assert derangement(n) == (n - 1) * (derangement(n - 1) + derangement(n - 2))
            assert derangement(n) == n * derangement(n - 1) + (-1) ** n
    # Direct two-round pair enumeration for n=4 (24*24=576 pairs)
    perms4 = list(itertools.permutations(range(4)))
    two_round_4 = sum(
        1 for p1 in perms4 for p2 in perms4 if all(p1[i] != p2[i] for i in range(4))
    )
    assert two_round_4 == fact(4) * derangement(4) == 216
    # Verify n=8, 9 via both recurrences & PIE
    for n in (8, 9):
        dn = derangement(n)
        assert dn == (n - 1) * (derangement(n - 1) + derangement(n - 2))
        assert dn == n * derangement(n - 1) + (-1) ** n
    assert derangement(7) == 1854 and fact(7) * derangement(7) == 9344160

    # 2. C3B: exact j in {1,2,3} for n=5,6,7; at least j in {1,2} for n=5,6,7
    for n in (5, 6, 7):
        for j in (1, 2, 3):
            bf = _brute_exact_fixed(n, j)
            formula = comb(n, j) * derangement(n - j)
            assert formula == bf, f"Exact fixed ({n},{j}): {formula} vs {bf}"
        bf_ge1 = _brute_at_least_fixed(n, 1)
        assert fact(n) - derangement(n) == bf_ge1
        bf_ge2 = _brute_at_least_fixed(n, 2)
        assert fact(n) - derangement(n) - n * derangement(n - 1) == bf_ge2

    # 3. C3C: B4 family, m-restricted family, B5 family (all n <= 7)
    for n, j in [(5, 2), (6, 2), (6, 3), (7, 2), (7, 3)]:
        bf = _brute_b4(n, j)
        formula = comb(n - 2, j - 1) * derangement(n - j)
        assert formula == bf, f"B4 ({n},{j}): {formula} vs {bf}"
    assert comb(5, 1) * derangement(5) == 220  # B4 original

    for n, m in [(5, 3), (6, 3), (6, 4), (7, 4), (7, 5)]:
        bf = _brute_m_restricted(n, m)
        formula = rook_pie(n, [comb(m, k) for k in range(m + 1)])
        assert formula == bf, f"Part restricted ({n},{m}): {formula} vs {bf}"
    # Verify (8,4) via recurrence F(8,4) = F(8,3) - F(7,3)
    f84 = rook_pie(8, [comb(4, k) for k in range(5)])
    f83 = rook_pie(8, [comb(3, k) for k in range(4)])
    f73 = rook_pie(7, [comb(3, k) for k in range(4)])
    assert f84 == f83 - f73

    for n in (6, 7):
        assert 2 * (fact(n - 1) - fact(n - 2)) == _brute_b5_exact1(n)
        assert fact(n) - 2 * fact(n - 1) + fact(n - 2) == _brute_b5_none(n)
    assert 2 * (fact(7) - fact(6)) == 8640  # B5 original

    # 4. C3D: 1 pair twins (N=4,5,6,7) & 2 pairs twins (N=4,5,6) — ALL 7 brute-forced!
    block = [1, 4, 2]
    for n_total in (4, 5, 6, 7):
        coeffs = poly_mul(block, poly_pow([1, 1], n_total - 2))
        formula = rook_pie(n_total, coeffs)
        bf = _brute_twins(n_total, 1)
        assert formula == bf, f"1-pair twins N={n_total}: {formula} vs {bf}"

    two_block = poly_mul(block, block)
    for n_total in (4, 5, 6):
        coeffs = poly_mul(two_block, poly_pow([1, 1], n_total - 4))
        formula = rook_pie(n_total, coeffs)
        bf = _brute_twins(n_total, 2)
        assert formula == bf, f"2-pair twins N={n_total}: {formula} vs {bf}"
    assert rook_pie(6, poly_mul(two_block, poly_pow([1, 1], 2))) == 116  # B6 var 2

    # 5. C3E: Factorial & binomial moments brute-forced for n=1..6, r=0..n+1
    for n in range(1, 7):
        dist = [0] * (n + 1)
        for p in itertools.permutations(range(n)):
            dist[sum(p[i] == i for i in range(n))] += 1
        for k in range(n + 1):
            assert dist[k] == comb(n, k) * derangement(n - k)
        for r in range(n + 2):
            ord_sum = sum(math.perm(k, r) * dist[k] for k in range(n + 1))
            unord_sum = sum(comb(k, r) * dist[k] for k in range(n + 1))
            if r <= n:
                assert ord_sum == fact(n)
                assert unord_sum == fact(n) // fact(r)
            else:
                assert ord_sum == 0 and unord_sum == 0


def _verify_schema_and_html(problems: list[dict[str, Any]]) -> None:
    """Verify contract schema, layout counts, KaTeX delimiters, and SVG hygiene."""
    required_keys = {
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
    }
    assert len(problems) == 58, f"Expected 58 problems, got {len(problems)}"
    double_cnt = sum(1 for p in problems if p["layout"] == "double")
    single_cnt = sum(1 for p in problems if p["layout"] == "single")
    assert double_cnt == 48 and single_cnt == 10, f"Layout counts mismatch: double={double_cnt}, single={single_cnt}"

    seen_ids: set[str] = set()
    bad_ctrl_re = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")

    for p in problems:
        assert set(p.keys()) == required_keys, f"{p.get('id')}: key mismatch"
        assert p["id"] not in seen_ids, f"Duplicate id: {p['id']}"
        seen_ids.add(p["id"])
        assert p["module"] == MODULE_ID
        assert p["module_title"] == MODULE_TITLE
        assert p["layout"] in ("double", "single")

        for field in ("title", "params_tag", "source_ref", "answer_short", "statement_html", "steps_html", "check_html"):
            val = p[field]
            assert isinstance(val, str) and val.strip(), f"{p['id']}.{field} empty"
            assert not bad_ctrl_re.search(val), f"{p['id']}.{field} has stray control char (broken LaTeX escape!)"

        # Check balanced $ delimiters in HTML fields
        for field in ("statement_html", "steps_html", "check_html"):
            txt = p[field]
            # Strip $$ pairs first, then count remaining $
            assert txt.count("$$") % 2 == 0, f"{p['id']}.{field} unbalanced $$"
            rem = txt.replace("$$", "")
            assert rem.count("$") % 2 == 0, f"{p['id']}.{field} unbalanced $"
            # Check no bare < or > inside math segments
            math_segs = re.findall(r"\$\$(.*?)\$\$|\$(.*?)\$", txt, flags=re.S)
            for m1, m2 in math_segs:
                seg = m1 or m2
                assert "<" not in seg and ">" not in seg, f"{p['id']}.{field} has bare < or > in math: {seg}"

        if p["layout"] == "single":
            svg = p["visual_svg"]
            assert svg.startswith("<svg ") and svg.endswith("</svg>"), f"{p['id']}: invalid SVG"
            assert "$" not in svg, f"{p['id']}: SVG must not contain '$' (KaTeX ignores <svg>)"
            assert p["visual_caption"], f"{p['id']}: missing visual_caption"
        else:
            assert p["visual_svg"] == "", f"{p['id']}: double problem should not carry heavy SVG"


if __name__ == "__main__":
    _verify_math_by_bruteforce()
    all_problems = generate_problems()
    _verify_schema_and_html(all_problems)

    by_sub: dict[str, int] = {}
    for item in all_problems:
        by_sub[item["subfamily"]] = by_sub.get(item["subfamily"], 0) + 1
    print("C3 verified: 58 problems (48 double -> 24 pages, 10 single -> 10 pages)")
    for k, v in by_sub.items():
        print(f"  - {k}: {v}")
