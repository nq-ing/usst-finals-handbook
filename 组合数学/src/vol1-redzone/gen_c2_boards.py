"""Generate Module C2 (54 single-page problems) for USST Combinatorics Vol. 1.

C2 · 棋盘多项式与禁位排列（式 6.2–6.5）极限图鉴
- C2A (24): PPT3 S54–58 原棋盘与 3×3 / 4×4 / 5×5 经典禁区图鉴
- C2B (12): PPT3 例 6.4 教师排课 / 任务分配邻域变式
- C2C (8) : PPT3 红绿骰 6×6 重排分块邻域（含 4×4、5×5）
- C2D (10): 矩形 m×n 空位单射 + 教材 3.10 原料禁配 + 命中多项式 H(t) 专练

Every single problem is 100% cross-verified by brute-force itertools.permutations
enumeration (both N_0 and the complete hit distribution h_0..h_m).
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import html
import itertools
import math
from typing import Iterable
import xml.etree.ElementTree as ET

MODULE_CODE = "C2"
MODULE_TITLE = "C2 · 棋盘多项式与禁位排列（式 6.2–6.5）极限图鉴"

SUPERSCRIPTS = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")
SUBSCRIPTS = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")

# Restrained academic block palette (fill, stroke, text)
BLOCK_PALETTE = [
    ("#dbeafe", "#1d4ed8", "#1e3a8a"),  # blue
    ("#dcfce7", "#15803d", "#14532d"),  # green
    ("#fef3c7", "#b45309", "#78350f"),  # amber
    ("#ede9fe", "#6d28d9", "#4c1d95"),  # violet
    ("#fce7f3", "#be185d", "#831843"),  # rose
    ("#e0f2fe", "#0369a1", "#0c4a6e"),  # sky
]


def to_sup(n: int) -> str:
    return str(n).translate(SUPERSCRIPTS)


def to_sub(n: int) -> str:
    return str(n).translate(SUBSCRIPTS)


def fmt_int(n: int) -> str:
    return f"{n:,}" if abs(n) >= 10000 else str(n)


# ==================== Exact Polynomial Arithmetic ====================

def poly_trim(p: list[int]) -> list[int]:
    out = list(p)
    while len(out) > 1 and out[-1] == 0:
        out.pop()
    return out if out else [0]


def poly_add(a: list[int], b: list[int]) -> list[int]:
    n = max(len(a), len(b))
    res = [(a[i] if i < len(a) else 0) + (b[i] if i < len(b) else 0) for i in range(n)]
    return poly_trim(res)


def poly_mul(a: list[int], b: list[int]) -> list[int]:
    res = [0] * (len(a) + len(b) - 1)
    for i, ca in enumerate(a):
        if ca == 0:
            continue
        for j, cb in enumerate(b):
            if cb == 0:
                continue
            res[i + j] += ca * cb
    return poly_trim(res)


def poly_shift_x(p: list[int]) -> list[int]:
    return poly_trim([0] + list(p))


def poly_mul_all(polys: Iterable[list[int]]) -> list[int]:
    acc = [1]
    for p in polys:
        acc = poly_mul(acc, p)
    return acc


def poly_to_latex(p: list[int], var: str = "x") -> str:
    p = poly_trim(p)
    terms: list[str] = []
    for k, c in enumerate(p):
        if c == 0:
            continue
        sign = "+" if c > 0 else "-"
        ac = abs(c)
        if k == 0:
            body = str(ac)
        elif k == 1:
            body = var if ac == 1 else f"{ac}{var}"
        else:
            body = f"{var}^{{{k}}}" if ac == 1 else f"{ac}{var}^{{{k}}}"
        if not terms:
            terms.append(body if c > 0 else f"-{body}")
        else:
            terms.append(f" {sign} {body}")
    return "".join(terms) if terms else "0"


def poly_to_unicode(p: list[int], var: str = "x") -> str:
    p = poly_trim(p)
    terms: list[str] = []
    for k, c in enumerate(p):
        if c == 0:
            continue
        sign = "+" if c > 0 else "−"
        ac = abs(c)
        if k == 0:
            body = str(ac)
        elif k == 1:
            body = var if ac == 1 else f"{ac}{var}"
        else:
            body = f"{var}{to_sup(k)}" if ac == 1 else f"{ac}{var}{to_sup(k)}"
        if not terms:
            terms.append(body if c > 0 else f"−{body}")
        else:
            terms.append(f"{sign}{body}")
    return "".join(terms) if terms else "0"


# ==================== Exact Rook Polynomial & Board Analysis ====================

def rook_poly(cells: Iterable[tuple[int, int]]) -> list[int]:
    """Exact rook polynomial R(C, x) via row-by-row column-bitmask DP."""
    cell_set = sorted(set(cells))
    if not cell_set:
        return [1]
    rows = sorted({r for r, _ in cell_set})
    cols = sorted({c for _, c in cell_set})
    col_idx = {c: i for i, c in enumerate(cols)}
    row_cols: dict[int, list[int]] = {r: [] for r in rows}
    for r, c in cell_set:
        row_cols[r].append(col_idx[c])

    # DP state: col_mask -> list of counts by rook count k
    # Actually popcount(col_mask) == k, so dict[mask, count] is exact!
    dp: dict[int, int] = {0: 1}
    for r in rows:
        ndp = dict(dp)
        for mask, cnt in dp.items():
            for ci in row_cols[r]:
                bit = 1 << ci
                if not (mask & bit):
                    nmask = mask | bit
                    ndp[nmask] = ndp.get(nmask, 0) + cnt
        dp = ndp

    max_k = min(len(rows), len(cols))
    coeffs = [0] * (max_k + 1)
    for mask, cnt in dp.items():
        coeffs[bin(mask).count("1")] += cnt
    return poly_trim(coeffs)


def find_blocks(cells: Iterable[tuple[int, int]]) -> list[list[tuple[int, int]]]:
    """Partition cells into row/column connected components (independent blocks)."""
    cell_list = sorted(set(cells))
    if not cell_list:
        return []
    by_row: dict[int, list[tuple[int, int]]] = {}
    by_col: dict[int, list[tuple[int, int]]] = {}
    for cell in cell_list:
        r, c = cell
        by_row.setdefault(r, []).append(cell)
        by_col.setdefault(c, []).append(cell)

    visited: set[tuple[int, int]] = set()
    blocks: list[list[tuple[int, int]]] = []
    for start in cell_list:
        if start in visited:
            continue
        comp: list[tuple[int, int]] = []
        q = deque([start])
        visited.add(start)
        while q:
            cur = q.popleft()
            comp.append(cur)
            r, c = cur
            for nxt in by_row[r] + by_col[c]:
                if nxt not in visited:
                    visited.add(nxt)
                    q.append(nxt)
        blocks.append(sorted(comp))

    # Order larger blocks first, tie-break by top-left coordinate
    blocks.sort(key=lambda b: (-len(b), min(b)))
    return blocks


def classify_block(block: list[tuple[int, int]]) -> tuple[str, bool]:
    """Return (Chinese shape label, is_basic_building_block)."""
    k = len(block)
    if k == 0:
        return "空棋盘", True
    if k == 1:
        return "独立单格", True
    rows = sorted({r for r, _ in block})
    cols = sorted({c for _, c in block})
    nr, nc = len(rows), len(cols)
    if nr == 1:
        return f"同行 {nc} 格", True
    if nc == 1:
        return f"同列 {nr} 格", True
    if k == nr * nc:
        return f"满 {nr}×{nc} 块", True
    if nr == 2 and nc == 2 and k == 3:
        return "3 格 L 形", True

    # Check conflict graph (edges between cells sharing row or col)
    # Only a simple path/cycle if every row has <= 2 cells and every col has <= 2 cells
    row_cnt = {r: 0 for r in rows}
    col_cnt = {c: 0 for c in cols}
    for r, c in block:
        row_cnt[r] += 1
        col_cnt[c] += 1
    if max(row_cnt.values()) <= 2 and max(col_cnt.values()) <= 2:
        # Connected component with max degree <= 2 is either a path or a cycle
        degs = [row_cnt[r] + col_cnt[c] - 2 for r, c in block]
        if all(d == 2 for d in degs):
            return f"{k} 格闭环 C{to_sub(k)}", True
        if degs.count(1) == 2 and all(d in (1, 2) for d in degs):
            return f"{k} 格阶梯链", True

    return f"{k} 格连通块", False


def delete_cell(cells: Iterable[tuple[int, int]], s: tuple[int, int]) -> list[tuple[int, int]]:
    return sorted(c for c in cells if c != s)


def delete_row_col(cells: Iterable[tuple[int, int]], s: tuple[int, int]) -> list[tuple[int, int]]:
    sr, sc = s
    return sorted((r, c) for r, c in cells if r != sr and c != sc)


def choose_pivot(cells: Iterable[tuple[int, int]]) -> tuple[int, int]:
    """Select optimal bridge/pivot cell s=(r,c) for Eq (6.2)/(6.3) reduction."""
    cell_list = sorted(set(cells))
    assert cell_list
    best_s = cell_list[0]
    best_score = None

    row_cnt: dict[int, int] = {}
    col_cnt: dict[int, int] = {}
    for r, c in cell_list:
        row_cnt[r] = row_cnt.get(r, 0) + 1
        col_cnt[c] = col_cnt.get(c, 0) + 1

    for s in cell_list:
        c_minus = delete_cell(cell_list, s)
        c_del = delete_row_col(cell_list, s)
        b_minus = find_blocks(c_minus)
        b_del = find_blocks(c_del)
        all_basic_m = all(classify_block(b)[1] for b in b_minus)
        all_basic_d = all(classify_block(b)[1] for b in b_del)
        max_m = max((len(b) for b in b_minus), default=0)
        max_d = max((len(b) for b in b_del), default=0)
        deg = row_cnt[s[0]] + col_cnt[s[1]] - 2
        splits = 1 if len(b_minus) >= 2 else 0

        # Prefer: both branches immediately basic, true bridge split, small max block, high degree
        score = (
            1 if (all_basic_m and all_basic_d) else 0,
            splits,
            (1 if all_basic_m else 0) + (1 if all_basic_d else 0),
            len(b_minus),
            -(max_m + max_d),
            deg,
            -s[0],
            -s[1],
        )
        if best_score is None or score > best_score:
            best_score = score
            best_s = s
    return best_s


def compute_block_reorder(
    m: int, n: int, cells: list[tuple[int, int]]
) -> tuple[list[int], list[int], list[list[tuple[int, int]]]]:
    """Return (row_order, col_order, blocks) placing every block contiguously on the diagonal."""
    blocks = find_blocks(cells)
    row_order: list[int] = []
    col_order: list[int] = []
    used_rows: set[int] = set()
    used_cols: set[int] = set()
    for blk in blocks:
        b_rows = sorted({r for r, _ in blk})
        b_cols = sorted({c for _, c in blk})
        row_order.extend(b_rows)
        col_order.extend(b_cols)
        used_rows.update(b_rows)
        used_cols.update(b_cols)
    for r in range(m):
        if r not in used_rows:
            row_order.append(r)
    for c in range(n):
        if c not in used_cols:
            col_order.append(c)
    return row_order, col_order, blocks


def hit_distribution(m: int, n: int, r_coeffs: list[int]) -> tuple[list[int], list[int], int]:
    """Compute S_k, hit counts h_0..h_d, and N_0=h_0 for m×n board (m <= n)."""
    assert m <= n
    d = len(r_coeffs) - 1
    S = [r_coeffs[k] * math.perm(n - k, m - k) for k in range(d + 1)]
    N0 = sum(((-1) ** k) * S[k] for k in range(d + 1))

    # Expand H(t) = sum_{k=0}^d S_k (t-1)^k
    h = [0] * (d + 1)
    for k in range(d + 1):
        for j in range(k + 1):
            h[j] += S[k] * math.comb(k, j) * ((-1) ** (k - j))

    # Cross-check binomial inversion formula
    for j in range(d + 1):
        h_inv = sum(((-1) ** (k - j)) * math.comb(k, j) * S[k] for k in range(j, d + 1))
        assert h[j] == h_inv
    assert h[0] == N0
    assert sum(h) == math.perm(n, m)
    return S, h, N0


def brute_force_verify(m: int, n: int, cells: list[tuple[int, int]], r_coeffs: list[int], h: list[int], N0: int) -> None:
    """Exhaustively enumerate all P(n, m) injections via itertools.permutations and assert exact match."""
    assert m <= n <= 6, f"Expected n <= 6 for brute-force verification, got {m}×{n}"
    cell_set = set(cells)

    # 1. Verify r_1 and r_2 hand-check identity
    r1 = len(cell_set)
    assert r_coeffs[0] == 1
    assert (r_coeffs[1] if len(r_coeffs) > 1 else 0) == r1
    row_counts: dict[int, int] = {}
    col_counts: dict[int, int] = {}
    for r, c in cell_set:
        row_counts[r] = row_counts.get(r, 0) + 1
        col_counts[c] = col_counts.get(c, 0) + 1
    same_row = sum(math.comb(v, 2) for v in row_counts.values())
    same_col = sum(math.comb(v, 2) for v in col_counts.values())
    r2_expected = math.comb(r1, 2) - same_row - same_col
    assert (r_coeffs[2] if len(r_coeffs) > 2 else 0) == r2_expected

    # 2. Verify block product theorem (Eq 6.4)
    blocks = find_blocks(cells)
    if blocks:
        assert poly_mul_all(rook_poly(b) for b in blocks) == r_coeffs

    # 3. Verify surgery recurrence (Eq 6.2/6.3) on chosen pivot
    if cells:
        s = choose_pivot(cells)
        lhs = poly_add(rook_poly(delete_cell(cells, s)), poly_shift_x(rook_poly(delete_row_col(cells, s))))
        assert lhs == r_coeffs

    # 4. Brute-force enumerate all injections
    bf_hits = [0] * (m + 1)
    for perm in itertools.permutations(range(n), m):
        hits = sum(1 for r, c in enumerate(perm) if (r, c) in cell_set)
        bf_hits[hits] += 1

    assert bf_hits[0] == N0, f"N0 mismatch: formula={N0}, bf={bf_hits[0]}"
    for j in range(m + 1):
        expected = h[j] if j < len(h) else 0
        assert bf_hits[j] == expected, f"h_{j} mismatch: formula={expected}, bf={bf_hits[j]}"


# ==================== Cell Naming & Symbolic Explanation ====================

_SUB_TO_ASCII = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")


def tex_label(lbl: str) -> str:
    """Convert row/col label to KaTeX-safe math token."""
    if len(lbl) == 2 and lbl[0].isascii() and lbl[1] in "₀₁₂₃₄₅₆₇₈₉":
        return f"{lbl[0]}_{lbl[1].translate(_SUB_TO_ASCII)}"
    if any(ord(ch) > 127 for ch in lbl):
        return f"\\text{{{lbl}}}"
    return lbl


def tex_label_set(labels: list[str]) -> str:
    return "\\{" + ",".join(tex_label(x) for x in labels) + "\\}"


def cell_name(cell: tuple[int, int], row_labels: list[str], col_labels: list[str], compact: bool = False) -> str:
    r, c = cell
    rl, cl = row_labels[r], col_labels[c]
    if compact:
        return f"({rl},{cl})"
    return f"({tex_label(rl)},{tex_label(cl)})"


def format_block_formula_note(block: list[tuple[int, int]]) -> str:
    """Short LaTeX explanation of a basic block's rook polynomial."""
    p = rook_poly(block)
    p_str = poly_to_latex(p)
    label, is_basic = classify_block(block)
    if not is_basic:
        return p_str
    k = len(block)
    rows = sorted({r for r, _ in block})
    cols = sorted({c for _, c in block})
    nr, nc = len(rows), len(cols)
    if k == 0:
        return "1"
    if k == 1:
        return "1 + x"
    if nr == 1 or nc == 1:
        return f"1 + {k}x"
    if k == nr * nc:
        return p_str
    if nr == 2 and nc == 2 and k == 3:
        return "1 + 3x + x^{2}"
    if "阶梯链" in label:
        return f"{p_str}"
    if "闭环" in label:
        return f"{p_str}"
    return p_str


def explain_block_reduction(
    cells: list[tuple[int, int]],
    row_labels: list[str],
    col_labels: list[str],
    pivot_override: tuple[int, int] | None = None,
    force_surgery: bool = False,
) -> tuple[str, tuple[int, int] | None]:
    """Build concise, zero-leap Step 2 HTML showing Eq (6.4) block product and/or Eq (6.2)/(6.3) surgery."""
    r_full = rook_poly(cells)
    r_full_tex = poly_to_latex(r_full)
    blocks = find_blocks(cells)

    # Case 1: Multiple independent blocks (Eq 6.4)
    if len(blocks) >= 2 and not force_surgery:
        lines: list[str] = []
        block_polys: list[list[int]] = []
        block_desc_parts: list[str] = []
        bridge_used: tuple[int, int] | None = None

        for idx, blk in enumerate(blocks, start=1):
            bp = rook_poly(blk)
            block_polys.append(bp)
            b_label, is_basic = classify_block(blk)
            b_rows = [row_labels[r] for r in sorted({r for r, _ in blk})]
            b_cols = [col_labels[c] for c in sorted({c for _, c in blk})]
            rc_tag = f"行 ${tex_label_set(b_rows)}$、列 ${tex_label_set(b_cols)}$"
            if is_basic:
                extra = ""
                if "阶梯链" in b_label and len(blk) >= 4:
                    L = len(blk)
                    extra = f"（链长 ${L}$，由 $r_k=\\binom{{{L}-k+1}}{{k}}$）"
                elif "闭环" in b_label:
                    L = len(blk)
                    extra = f"（环长 ${L}$，由 $r_k=\\frac{{{L}}}{{k}}\\binom{{{L}-k-1}}{{k-1}}$）"
                block_desc_parts.append(
                    f"$C_{idx}$（{b_label}，{rc_tag}{extra}）：$R(C_{idx},x)={poly_to_latex(bp)}$"
                )
            else:
                # Apply Eq (6.2)/(6.3) inside this bridged block!
                s = pivot_override if (pivot_override and pivot_override in blk) else choose_pivot(blk)
                bridge_used = s
                bm = delete_cell(blk, s)
                bd = delete_row_col(blk, s)
                rm = rook_poly(bm)
                rd = rook_poly(bd)
                assert poly_add(rm, poly_shift_x(rd)) == bp
                bm_blocks = find_blocks(bm)
                bd_blocks = find_blocks(bd)
                bm_fac = "\\cdot".join(f"({poly_to_latex(rook_poly(x))})" for x in bm_blocks) if len(bm_blocks) >= 2 else poly_to_latex(rm)
                bd_fac = "\\cdot".join(f"({poly_to_latex(rook_poly(x))})" for x in bd_blocks) if len(bd_blocks) >= 2 else poly_to_latex(rd)
                s_tex = cell_name(s, row_labels, col_labels)
                block_desc_parts.append(
                    f"$C_{idx}$（{len(blk)} 格桥接块，{rc_tag}）：选桥格 $s={s_tex}$ 用式 (6.2) 拆解，"
                    f"$R(C_{idx}-s)={bm_fac}={poly_to_latex(rm)}$，$R(C'_{idx})={bd_fac}={poly_to_latex(rd)}$，"
                    f"故 $R(C_{idx},x)=({poly_to_latex(rm)})+x({poly_to_latex(rd)})={poly_to_latex(bp)}$"
                )

        lines.append(
            f"<strong>按式 (6.4) 独立分块</strong>：将禁格按共行/共列关系划分为 ${len(blocks)}$ 个互不共行、互不共列的独立块："
            + "；".join(block_desc_parts)
            + "。"
        )
        prod_sym = "".join(f"R(C_{i},x)" for i in range(1, len(blocks) + 1))
        prod_factors = "".join(f"({poly_to_latex(bp)})" for bp in block_polys)
        one_line_blk = f"R(C,x)=\\prod_{{t=1}}^{{{len(blocks)}}} R(C_t,x)={prod_sym}={prod_factors}={r_full_tex}"
        if len(one_line_blk) > 88:
            eq_blk = (
                f"$$\\begin{{aligned}} R(C,x)&=\\prod_{{t=1}}^{{{len(blocks)}}} R(C_t,x)={prod_sym} \\\\ "
                f"&={prod_factors}={r_full_tex} \\end{{aligned}}$$"
            )
        else:
            eq_blk = f"$${one_line_blk}$$"
        lines.append(f'<div class="formula-box">{eq_blk}</div>')
        return "".join(lines), bridge_used

    # Case 2: Single connected component -> Surgery Eq (6.2)/(6.3)
    s = pivot_override if (pivot_override and pivot_override in cells) else choose_pivot(cells)
    c_minus = delete_cell(cells, s)
    c_del = delete_row_col(cells, s)
    rm = rook_poly(c_minus)
    rd = rook_poly(c_del)
    assert poly_add(rm, poly_shift_x(rd)) == r_full

    s_tex = cell_name(s, row_labels, col_labels)
    bm_blocks = find_blocks(c_minus)
    bd_blocks = find_blocks(c_del)

    def _describe_branch(b_cells: list[tuple[int, int]], b_blocks: list[list[tuple[int, int]]], poly_val: list[int], tag: str) -> str:
        if not b_cells:
            return f"${tag}=\\varnothing \\Rightarrow R({tag},x)=1$"
        if len(b_blocks) == 1:
            blk = b_blocks[0]
            lbl, is_basic = classify_block(blk)
            if is_basic:
                extra = ""
                if "阶梯链" in lbl and len(blk) >= 4:
                    L = len(blk)
                    extra = f"（$r_k=\\binom{{{L}-k+1}}{{k}}$）"
                return f"${tag}$ 为{lbl}{extra}，$R({tag},x)={poly_to_latex(poly_val)}$"
            # One extra nested surgery step
            s2 = choose_pivot(blk)
            s2_tex = cell_name(s2, row_labels, col_labels)
            rm2 = rook_poly(delete_cell(blk, s2))
            rd2 = rook_poly(delete_row_col(blk, s2))
            return (
                f"${tag}$ 再对 $s_2={s2_tex}$ 拆解："
                f"$R({tag},x)=({poly_to_latex(rm2)})+x({poly_to_latex(rd2)})={poly_to_latex(poly_val)}$"
            )
        # Multiple blocks in branch
        desc = " ⊔ ".join(f"{classify_block(b)[0]} $({poly_to_latex(rook_poly(b))})$" for b in b_blocks)
        facs = "".join(f"({poly_to_latex(rook_poly(b))})" for b in b_blocks)
        return f"${tag}$ 断为 {len(b_blocks)} 个独立块（{desc}），$R({tag},x)={facs}={poly_to_latex(poly_val)}$"

    m_desc = _describe_branch(c_minus, bm_blocks, rm, "C-s")
    d_desc = _describe_branch(c_del, bd_blocks, rd, "C_{\\hat{i},\\hat{j}}")

    rm_tex = poly_to_latex(rm)
    rd_tex = poly_to_latex(rd)
    x_rd_tex = poly_to_latex(poly_shift_x(rd))
    one_line_surg = f"R(C,x)=({rm_tex})+x({rd_tex})=({rm_tex})+({x_rd_tex})={r_full_tex}"
    if len(one_line_surg) > 88:
        eq_surg = (
            f"$$\\begin{{aligned}} R(C,x)&=({rm_tex})+x({rd_tex}) \\\\ "
            f"&=({rm_tex})+({x_rd_tex})={r_full_tex} \\end{{aligned}}$$"
        )
    else:
        eq_surg = f"$${one_line_surg}$$"
    html_out = (
        f"<strong>按式 (6.2)/(6.3) 选格删行列拆解</strong>：选取桥接/核心禁格 $s={s_tex}$，"
        f"套用 $R(C,x)=R(C-s,x)+x\\cdot R(C_{{\\hat{{i}},\\hat{{j}}}},x)$："
        f"<br>• <em>不落车（删 $s$）</em>：{m_desc}；"
        f"<br>• <em>落车（删 $s$ 所在整行与整列）</em>：{d_desc}。"
        f'<div class="formula-box">{eq_surg}</div>'
    )
    return html_out, s


# ==================== High-Precision Inline SVGs (680 x 135) ====================

def _svg_grid_base(
    x0: float,
    y0: float,
    m: int,
    n: int,
    cell_sz: float,
    row_labels: list[str],
    col_labels: list[str],
    row_order: list[int] | None = None,
    col_order: list[int] | None = None,
) -> list[str]:
    r_ord = row_order if row_order is not None else list(range(m))
    c_ord = col_order if col_order is not None else list(range(n))
    w = n * cell_sz
    h = m * cell_sz
    out: list[str] = []
    # White background & outer frame
    out.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{w:.1f}" height="{h:.1f}" fill="#ffffff" stroke="#64748b" stroke-width="1"/>')
    # Grid lines
    for i in range(1, m):
        yy = y0 + i * cell_sz
        out.append(f'<line x1="{x0:.1f}" y1="{yy:.1f}" x2="{x0+w:.1f}" y2="{yy:.1f}" stroke="#e2e8f0" stroke-width="0.8"/>')
    for j in range(1, n):
        xx = x0 + j * cell_sz
        out.append(f'<line x1="{xx:.1f}" y1="{y0:.1f}" x2="{xx:.1f}" y2="{y0+h:.1f}" stroke="#e2e8f0" stroke-width="0.8"/>')
    # Column labels
    lbl_fs = 8.0 if cell_sz >= 17 else (7.3 if cell_sz >= 15 else 6.8)
    for j, orig_c in enumerate(c_ord):
        cx = x0 + (j + 0.5) * cell_sz
        out.append(
            f'<text x="{cx:.1f}" y="{y0 - 3.2:.1f}" text-anchor="middle" font-size="{lbl_fs:.1f}" '
            f'font-weight="700" fill="#475569">{html.escape(col_labels[orig_c])}</text>'
        )
    # Row labels
    for i, orig_r in enumerate(r_ord):
        cy = y0 + (i + 0.5) * cell_sz + lbl_fs * 0.34
        out.append(
            f'<text x="{x0 - 4.2:.1f}" y="{cy:.1f}" text-anchor="end" font-size="{lbl_fs:.1f}" '
            f'font-weight="700" fill="#475569">{html.escape(row_labels[orig_r])}</text>'
        )
    return out


def render_surgery_svg(
    m: int,
    n: int,
    cells: list[tuple[int, int]],
    pivot: tuple[int, int],
    row_labels: list[str],
    col_labels: list[str],
) -> str:
    """Render 3-panel surgery diagram: C (with bridge s) = (C-s) + x * C_{hat i, hat j}."""
    max_dim = max(m, n)
    cell_sz = 20.0 if max_dim <= 4 else (16.5 if max_dim == 5 else 14.0)
    gw = n * cell_sz
    gh = m * cell_sz
    gy = 28.0 + (86.0 - gh) / 2.0

    # Panel centers
    p1_cx, p2_cx, p3_cx = 104.0, 326.0, 566.0
    x1 = p1_cx - gw / 2.0 + 6.0
    x2 = p2_cx - gw / 2.0 + 6.0
    x3 = p3_cx - gw / 2.0 + 6.0

    c_minus = delete_cell(cells, pivot)
    c_del = delete_row_col(cells, pivot)
    bm_blocks = find_blocks(c_minus)
    bd_blocks = find_blocks(c_del)
    rm_uni = poly_to_unicode(rook_poly(c_minus))
    rd_uni = poly_to_unicode(rook_poly(c_del))
    rfull_uni = poly_to_unicode(rook_poly(cells))

    # Map cells to block colors for C-s and C_del
    cm_color: dict[tuple[int, int], tuple[str, str, str]] = {}
    for idx, blk in enumerate(bm_blocks):
        pal = BLOCK_PALETTE[idx % len(BLOCK_PALETTE)]
        for c in blk:
            cm_color[c] = pal

    cd_color: dict[tuple[int, int], tuple[str, str, str]] = {}
    for idx, blk in enumerate(bd_blocks):
        pal = BLOCK_PALETTE[(idx + 2) % len(BLOCK_PALETTE)]
        for c in blk:
            cd_color[c] = pal

    parts: list[str] = [
        '<svg viewBox="0 0 680 135" width="100%" xmlns="http://www.w3.org/2000/svg" '
        'style="font-family:\'PingFang SC\',\'Hiragino Sans GB\',sans-serif;">',
        '<rect x="0" y="0" width="680" height="135" rx="4" fill="#ffffff"/>',
    ]

    # Subtle panel framing cards
    for px, pw, bg, bd in [
        (6, 196, "#fffbfc", "#fecdd3"),
        (228, 196, "#f8fbff", "#bfdbfe"),
        (468, 206, "#fffbeb", "#fde68a"),
    ]:
        parts.append(f'<rect x="{px}" y="3" width="{pw}" height="129" rx="5" fill="{bg}" stroke="{bd}" stroke-width="0.9"/>')

    # --- Panel 1: Original Board C ---
    s_lbl = f"({row_labels[pivot[0]]},{col_labels[pivot[1]]})"
    parts.append(f'<text x="{p1_cx:.1f}" y="15" text-anchor="middle" font-size="9.2" font-weight="800" fill="#881337">原禁格棋盘 C（选格 s）</text>')
    parts.extend(_svg_grid_base(x1, gy, m, n, cell_sz, row_labels, col_labels))
    for r, c in cells:
        rx = x1 + c * cell_sz + 1.0
        ry = gy + r * cell_sz + 1.0
        cw = cell_sz - 2.0
        if (r, c) == pivot:
            parts.append(f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{cw:.1f}" height="{cw:.1f}" rx="2" fill="#be123c" stroke="#7f1030" stroke-width="1.3"/>')
            parts.append(
                f'<text x="{rx+cw/2:.1f}" y="{ry+cw*0.68:.1f}" text-anchor="middle" '
                f'font-size="{max(8.5, cell_sz*0.54):.1f}" font-weight="800" fill="#ffffff">s</text>'
            )
        else:
            parts.append(f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{cw:.1f}" height="{cw:.1f}" rx="1.8" fill="#fecdd3" stroke="#9f1239" stroke-width="0.9"/>')
            parts.append(
                f'<text x="{rx+cw/2:.1f}" y="{ry+cw*0.66:.1f}" text-anchor="middle" '
                f'font-size="{max(7.2, cell_sz*0.44):.1f}" font-weight="700" fill="#9f1239">×</text>'
            )
    parts.append(f'<text x="{p1_cx:.1f}" y="126.5" text-anchor="middle" font-size="8.0" font-weight="700" fill="#881337">s={html.escape(s_lbl)} → R={html.escape(rfull_uni)}</text>')

    # Operator "="
    parts.append('<text x="215" y="74" text-anchor="middle" font-size="16" font-weight="900" fill="#9f1239">=</text>')

    # --- Panel 2: C - s ---
    parts.append(f'<text x="{p2_cx:.1f}" y="15" text-anchor="middle" font-size="9.2" font-weight="800" fill="#1e3a8a">不落车 C − s（删去 s）</text>')
    parts.extend(_svg_grid_base(x2, gy, m, n, cell_sz, row_labels, col_labels))
    for r, c in c_minus:
        fill, stroke, txt = cm_color[(r, c)]
        rx = x2 + c * cell_sz + 1.0
        ry = gy + r * cell_sz + 1.0
        cw = cell_sz - 2.0
        parts.append(f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{cw:.1f}" height="{cw:.1f}" rx="1.8" fill="{fill}" stroke="{stroke}" stroke-width="0.95"/>')
    # Mark deleted s with crisp red X
    sx = x2 + pivot[1] * cell_sz
    sy = gy + pivot[0] * cell_sz
    pad = cell_sz * 0.24
    parts.append(f'<line x1="{sx+pad:.1f}" y1="{sy+pad:.1f}" x2="{sx+cell_sz-pad:.1f}" y2="{sy+cell_sz-pad:.1f}" stroke="#dc2626" stroke-width="1.6"/>')
    parts.append(f'<line x1="{sx+cell_sz-pad:.1f}" y1="{sy+pad:.1f}" x2="{sx+pad:.1f}" y2="{sy+cell_sz-pad:.1f}" stroke="#dc2626" stroke-width="1.6"/>')
    parts.append(f'<text x="{p2_cx:.1f}" y="126.5" text-anchor="middle" font-size="8.0" font-weight="700" fill="#1d4ed8">R(C−s) = {html.escape(rm_uni)}</text>')

    # Operator "+ x·"
    parts.append('<text x="446" y="74" text-anchor="middle" font-size="13.5" font-weight="900" fill="#9f1239">+ x·</text>')

    # --- Panel 3: C_{\hat{i}, \hat{j}} ---
    parts.append(f'<text x="{p3_cx:.1f}" y="15" text-anchor="middle" font-size="9.2" font-weight="800" fill="#92400e">落车删行删列 C′（删行{html.escape(row_labels[pivot[0]])}列{html.escape(col_labels[pivot[1]])}）</text>')
    parts.extend(_svg_grid_base(x3, gy, m, n, cell_sz, row_labels, col_labels))
    # Shaded struck row & col
    sr, sc = pivot
    parts.append(f'<rect x="{x3:.1f}" y="{gy + sr*cell_sz:.1f}" width="{gw:.1f}" height="{cell_sz:.1f}" fill="#fee2e2" opacity="0.82"/>')
    parts.append(f'<rect x="{x3 + sc*cell_sz:.1f}" y="{gy:.1f}" width="{cell_sz:.1f}" height="{gh:.1f}" fill="#fee2e2" opacity="0.82"/>')
    parts.append(f'<line x1="{x3:.1f}" y1="{gy+(sr+0.5)*cell_sz:.1f}" x2="{x3+gw:.1f}" y2="{gy+(sr+0.5)*cell_sz:.1f}" stroke="#dc2626" stroke-width="1.2" stroke-dasharray="3 2"/>')
    parts.append(f'<line x1="{x3+(sc+0.5)*cell_sz:.1f}" y1="{gy:.1f}" x2="{x3+(sc+0.5)*cell_sz:.1f}" y2="{gy+gh:.1f}" stroke="#dc2626" stroke-width="1.2" stroke-dasharray="3 2"/>')
    # Rook badge at pivot
    pcx = x3 + (sc + 0.5) * cell_sz
    pcy = gy + (sr + 0.5) * cell_sz
    parts.append(f'<circle cx="{pcx:.1f}" cy="{pcy:.1f}" r="{cell_sz*0.38:.1f}" fill="#be123c"/>')
    parts.append(f'<text x="{pcx:.1f}" y="{pcy + cell_sz*0.16:.1f}" text-anchor="middle" font-size="{max(6.8, cell_sz*0.42):.1f}" font-weight="800" fill="#ffffff">车</text>')
    # Surviving cells
    for r, c in c_del:
        fill, stroke, txt = cd_color[(r, c)]
        rx = x3 + c * cell_sz + 1.0
        ry = gy + r * cell_sz + 1.0
        cw = cell_sz - 2.0
        parts.append(f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{cw:.1f}" height="{cw:.1f}" rx="1.8" fill="{fill}" stroke="{stroke}" stroke-width="1.1"/>')
    parts.append(f'<text x="{p3_cx:.1f}" y="126.5" text-anchor="middle" font-size="8.0" font-weight="700" fill="#92400e">R(C′) = {html.escape(rd_uni)}</text>')

    parts.append("</svg>")
    return "".join(parts)


def render_block_svg(
    m: int,
    n: int,
    cells: list[tuple[int, int]],
    row_labels: list[str],
    col_labels: list[str],
    highlight_bridge: tuple[int, int] | None = None,
) -> str:
    """Render block-decomposition / row-col reorder diagram: Original C -> Reordered Blocks -> Product Card."""
    row_order, col_order, blocks = compute_block_reorder(m, n, cells)
    reordered = (row_order != list(range(m))) or (col_order != list(range(n)))
    rfull_uni = poly_to_unicode(rook_poly(cells))

    max_dim = max(m, n)
    cell_sz = 20.0 if max_dim <= 4 else (16.5 if max_dim == 5 else 13.8)
    gw = n * cell_sz
    gh = m * cell_sz
    gy = 28.0 + (86.0 - gh) / 2.0

    p1_cx, p2_cx = 104.0, 340.0
    x1 = p1_cx - gw / 2.0 + 6.0
    x2 = p2_cx - gw / 2.0 + 6.0

    cell_to_blk: dict[tuple[int, int], int] = {}
    for idx, blk in enumerate(blocks):
        for c in blk:
            cell_to_blk[c] = idx

    parts: list[str] = [
        '<svg viewBox="0 0 680 135" width="100%" xmlns="http://www.w3.org/2000/svg" '
        'style="font-family:\'PingFang SC\',\'Hiragino Sans GB\',sans-serif;">',
        '<rect x="0" y="0" width="680" height="135" rx="4" fill="#ffffff"/>',
        '<rect x="6" y="3" width="194" height="129" rx="5" fill="#fffbfc" stroke="#fecdd3" stroke-width="0.9"/>',
        '<rect x="242" y="3" width="194" height="129" rx="5" fill="#f8fbff" stroke="#bfdbfe" stroke-width="0.9"/>',
        '<rect x="446" y="3" width="228" height="129" rx="5" fill="#f8fafc" stroke="#cbd5e1" stroke-width="0.9"/>',
    ]

    # --- Panel 1: Original Board C ---
    parts.append(f'<text x="{p1_cx:.1f}" y="15" text-anchor="middle" font-size="9.0" font-weight="800" fill="#881337">原禁格棋盘 C（按连通块着色）</text>')
    parts.extend(_svg_grid_base(x1, gy, m, n, cell_sz, row_labels, col_labels))
    for r, c in cells:
        bidx = cell_to_blk[(r, c)]
        fill, stroke, txt = BLOCK_PALETTE[bidx % len(BLOCK_PALETTE)]
        rx = x1 + c * cell_sz + 1.0
        ry = gy + r * cell_sz + 1.0
        cw = cell_sz - 2.0
        if highlight_bridge and (r, c) == highlight_bridge:
            parts.append(f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{cw:.1f}" height="{cw:.1f}" rx="1.8" fill="#be123c" stroke="#7f1030" stroke-width="1.3"/>')
            parts.append(f'<text x="{rx+cw/2:.1f}" y="{ry+cw*0.68:.1f}" text-anchor="middle" font-size="{max(7.8, cell_sz*0.5):.1f}" font-weight="800" fill="#ffffff">s</text>')
        else:
            parts.append(f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{cw:.1f}" height="{cw:.1f}" rx="1.8" fill="{fill}" stroke="{stroke}" stroke-width="0.95"/>')
            parts.append(f'<text x="{rx+cw/2:.1f}" y="{ry+cw*0.67:.1f}" text-anchor="middle" font-size="{max(6.8, cell_sz*0.42):.1f}" font-weight="800" fill="{txt}">{bidx+1}</text>')
    parts.append(f'<text x="{p1_cx:.1f}" y="126.5" text-anchor="middle" font-size="7.8" font-weight="700" fill="#475569">{m}×{n} 棋盘 · 共 {len(cells)} 禁格 / {len(blocks)} 独立块</text>')

    # Arrow between Panel 1 and Panel 2
    arrow_lbl = "重排行/列" if reordered else "式(6.4)分块"
    parts.append('<line x1="205" y1="68" x2="233" y2="68" stroke="#1d4ed8" stroke-width="2"/>')
    parts.append('<polygon points="237,68 230,63.5 230,72.5" fill="#1d4ed8"/>')
    parts.append(f'<text x="221" y="58" text-anchor="middle" font-size="7.2" font-weight="800" fill="#1d4ed8">{arrow_lbl}</text>')

    # --- Panel 2: Reordered Block-Diagonal Board ---
    p2_title = "重排行/列后的分块对角矩阵" if reordered else "独立分块对角结构（互不共行列）"
    parts.append(f'<text x="{p2_cx:.1f}" y="15" text-anchor="middle" font-size="9.0" font-weight="800" fill="#1e3a8a">{p2_title}</text>')
    parts.extend(_svg_grid_base(x2, gy, m, n, cell_sz, row_labels, col_labels, row_order, col_order))
    r_pos = {orig_r: new_i for new_i, orig_r in enumerate(row_order)}
    c_pos = {orig_c: new_j for new_j, orig_c in enumerate(col_order)}

    # Draw cells in reordered coordinates
    for r, c in cells:
        nr, nc = r_pos[r], c_pos[c]
        bidx = cell_to_blk[(r, c)]
        fill, stroke, txt = BLOCK_PALETTE[bidx % len(BLOCK_PALETTE)]
        rx = x2 + nc * cell_sz + 1.0
        ry = gy + nr * cell_sz + 1.0
        cw = cell_sz - 2.0
        if highlight_bridge and (r, c) == highlight_bridge:
            parts.append(f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{cw:.1f}" height="{cw:.1f}" rx="1.8" fill="#be123c" stroke="#7f1030" stroke-width="1.3"/>')
            parts.append(f'<text x="{rx+cw/2:.1f}" y="{ry+cw*0.68:.1f}" text-anchor="middle" font-size="{max(7.8, cell_sz*0.5):.1f}" font-weight="800" fill="#ffffff">s</text>')
        else:
            parts.append(f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{cw:.1f}" height="{cw:.1f}" rx="1.8" fill="{fill}" stroke="{stroke}" stroke-width="0.95"/>')

    # Draw crisp dashed block frames around each contiguous diagonal block
    for idx, blk in enumerate(blocks):
        rs = [r_pos[r] for r, _ in blk]
        cs = [c_pos[c] for _, c in blk]
        bx = x2 + min(cs) * cell_sz + 0.4
        by = gy + min(rs) * cell_sz + 0.4
        bw = (max(cs) - min(cs) + 1) * cell_sz - 0.8
        bh = (max(rs) - min(rs) + 1) * cell_sz - 0.8
        _, stroke, _ = BLOCK_PALETTE[idx % len(BLOCK_PALETTE)]
        parts.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="2" fill="none" stroke="{stroke}" stroke-width="1.4" stroke-dasharray="3 2"/>')

    # Note empty rows/cols if any
    used_r = len({r for r, _ in cells})
    used_c = len({c for _, c in cells})
    if used_r < m or used_c < n:
        emp_note = f"余 {m-used_r} 空行 / {n-used_c} 空列（仍计 {m}×{n}）"
    else:
        emp_note = "各块行列完全不交 ⇒ 多项式连乘"
    parts.append(f'<text x="{p2_cx:.1f}" y="126.5" text-anchor="middle" font-size="7.6" font-weight="700" fill="#1e3a8a">{emp_note}</text>')

    # --- Panel 3: Summary Card ---
    parts.append('<text x="560" y="16" text-anchor="middle" font-size="9.0" font-weight="800" fill="#0f172a">式 (6.4) 独立分块多项式连乘</text>')
    parts.append('<line x1="454" y1="22" x2="666" y2="22" stroke="#cbd5e1" stroke-width="0.8"/>')

    y_cur = 36.0
    row_step = min(19.0, 68.0 / max(1, len(blocks)))
    for idx, blk in enumerate(blocks):
        fill, stroke, txt = BLOCK_PALETTE[idx % len(BLOCK_PALETTE)]
        lbl, is_basic = classify_block(blk)
        bp_uni = poly_to_unicode(rook_poly(blk))
        tag_lbl = lbl if is_basic else f"桥接块(删s)"
        parts.append(f'<rect x="454" y="{y_cur - 9.5:.1f}" width="21" height="12.5" rx="2.5" fill="{fill}" stroke="{stroke}" stroke-width="0.9"/>')
        parts.append(f'<text x="464.5" y="{y_cur - 0.5:.1f}" text-anchor="middle" font-size="7.6" font-weight="800" fill="{txt}">C{to_sub(idx+1)}</text>')
        line_txt = f"{tag_lbl}: {bp_uni}"
        parts.append(f'<text x="480" y="{y_cur - 0.5:.1f}" font-size="7.9" font-weight="700" fill="#1e293b">{html.escape(line_txt)}</text>')
        y_cur += row_step

    # Final product box at bottom of Panel 3
    parts.append('<rect x="453" y="102" width="214" height="24" rx="3.5" fill="#eff6ff" stroke="#93c5fd" stroke-width="1"/>')
    parts.append(f'<text x="560" y="112" text-anchor="middle" font-size="7.2" font-weight="700" fill="#1d4ed8">R(C,x) = Π R(Cᵢ,x) 展开结果</text>')
    fsize = 8.4 if len(rfull_uni) <= 24 else 7.5
    parts.append(f'<text x="560" y="122.5" text-anchor="middle" font-size="{fsize:.1f}" font-weight="900" fill="#0f172a">{html.escape(rfull_uni)}</text>')

    parts.append("</svg>")
    return "".join(parts)


# ==================== Problem Builder ====================

@dataclass
class BoardSpec:
    pid: str
    subfamily: str
    title: str
    source_ref: str
    m: int
    n: int
    cells: list[tuple[int, int]]  # 0-indexed
    row_labels: list[str]
    col_labels: list[str]
    statement_html: str
    params_tag: str
    mode: str = "auto"  # "auto" | "surgery" | "block"
    pivot_override: tuple[int, int] | None = None
    is_dice: bool = False
    is_hit_focus: bool = False
    ask_h1: bool = False
    extra_pitfall: str = ""
    visual_caption_override: str = ""


def _build_steps_and_check(spec: BoardSpec) -> tuple[str, str, str, str, str]:
    """Compute exact math, brute-force verify, and produce (answer_short, visual_svg, visual_caption, steps_html, check_html)."""
    m, n = spec.m, spec.n
    cells = sorted(set(spec.cells))
    r_coeffs = rook_poly(cells)
    S, h, N0 = hit_distribution(m, n, r_coeffs)
    brute_force_verify(m, n, cells, r_coeffs, h, N0)

    blocks = find_blocks(cells)
    d = len(r_coeffs) - 1
    r_uni = poly_to_unicode(r_coeffs)

    # Decide SVG mode & Step 2 reduction mode
    if spec.mode == "surgery" or (spec.mode == "auto" and len(blocks) == 1):
        force_surgery = True
    else:
        force_surgery = False

    step2_html, bridge_s = explain_block_reduction(
        cells, spec.row_labels, spec.col_labels, pivot_override=spec.pivot_override, force_surgery=force_surgery
    )

    if force_surgery:
        assert bridge_s is not None
        visual_svg = render_surgery_svg(m, n, cells, bridge_s, spec.row_labels, spec.col_labels)
        s_lbl = f"({spec.row_labels[bridge_s[0]]},{spec.col_labels[bridge_s[1]]})"
        visual_caption = spec.visual_caption_override or (
            f"图解：选桥格 $s={cell_name(bridge_s, spec.row_labels, spec.col_labels)}$ 按式 (6.2)/(6.3) 手术拆解，"
            f"得 $R(C,x)={poly_to_latex(r_coeffs)}$。"
        )
    else:
        visual_svg = render_block_svg(m, n, cells, spec.row_labels, spec.col_labels, highlight_bridge=bridge_s)
        visual_caption = spec.visual_caption_override or (
            f"图解：原棋盘按行列连通关系分出 ${len(blocks)}$ 个独立块（虚线框），"
            + (f"其中桥接块再删 $s={cell_name(bridge_s, spec.row_labels, spec.col_labels)}$，" if bridge_s else "")
            + f"按式 (6.4) 连乘得 $R(C,x)={poly_to_latex(r_coeffs)}$。"
        )

    # Validate SVG XML well-formedness!
    ET.fromstring(visual_svg)

    # --- Step 1: Build association matrix / forbidden board ---
    cell_list_tex = ",\\;".join(cell_name(c, spec.row_labels, spec.col_labels) for c in cells)
    empty_rows = [spec.row_labels[r] for r in range(m) if all(cr != r for cr, _ in cells)]
    empty_cols = [spec.col_labels[c] for c in range(n) if all(cc != c for _, cc in cells)]
    empty_note = ""
    if empty_rows or empty_cols:
        parts_e = []
        if empty_rows:
            parts_e.append(f"无禁行 ${tex_label_set(empty_rows)}$")
        if empty_cols:
            parts_e.append(f"无禁列 ${tex_label_set(empty_cols)}$")
        empty_note = f"（注意：{'、'.join(parts_e)}不可省去，总规模仍按 ${m}\\times {n}$ 计！）"

    if m == n:
        model_note = f"建立 ${n}\\times {n}$ 禁格棋盘 $C$（共 ${len(cells)}$ 个禁格）：${cell_list_tex}${empty_note}。"
    else:
        model_note = (
            f"建立 ${m}\\times {n}$ 矩形禁格棋盘 $C$（${m}$ 行对象单射到 ${n}$ 列位置，允许 ${n-m}$ 个空位，"
            f"共 ${len(cells)}$ 个禁格）：${cell_list_tex}${empty_note}。"
        )
    if spec.is_dice:
        model_note += f" 先固定配对关系（红点数→绿点数，属 ${n}$ 阶排列），最后再乘 ${n}!={fmt_int(math.factorial(n))}$ 计入 ${n}$ 轮投掷先后顺序。"

    # --- Step 3: Inclusion-Exclusion Eq (6.5) with EVERY term explicitly expanded ---
    if m == n:
        sym_formula = f"N_0 = \\sum_{{k=0}}^{{{d}}} (-1)^k r_k ({n}-k)!"
        sym_terms = []
        prod_terms = []
        val_terms = []
        for k in range(d + 1):
            sgn = "" if k == 0 else (" + " if k % 2 == 0 else " - ")
            rk = r_coeffs[k]
            fac = math.factorial(n - k)
            sym_terms.append(f"{sgn}{rk}\\cdot {n-k}!" if k > 0 else f"{n}!")
            prod_terms.append(f"{sgn}{rk}\\times {fac}" if k > 0 else f"{fac}")
            val_terms.append(f"{sgn}{S[k]}")
        step3_eq = (
            f"$$ {sym_formula} = {''.join(sym_terms)} $$"
            f"$$ = {''.join(prod_terms)} = {''.join(val_terms)} = \\mathbf{{{N0}}} $$"
        )
        step3_head = f"<strong>代入式 (6.5) 禁位排列公式</strong>（读出系数 $r_0,\\dots,r_{d}={', '.join(str(x) for x in r_coeffs)}$，总阶数 $n={n}$）："
    else:
        sym_formula = f"N_0 = \\sum_{{k=0}}^{{{d}}} (-1)^k r_k P({n}-k,{m}-k)"
        sym_terms = []
        prod_terms = []
        val_terms = []
        for k in range(d + 1):
            sgn = "" if k == 0 else (" + " if k % 2 == 0 else " - ")
            rk = r_coeffs[k]
            pk = math.perm(n - k, m - k)
            sym_terms.append(f"{sgn}{rk}\\cdot P({n-k},{m-k})" if k > 0 else f"P({n},{m})")
            prod_terms.append(f"{sgn}{rk}\\times {pk}" if k > 0 else f"{pk}")
            val_terms.append(f"{sgn}{S[k]}")
        step3_eq = (
            f"$$ {sym_formula} = {''.join(sym_terms)} $$"
            f"$$ = {''.join(prod_terms)} = {''.join(val_terms)} = \\mathbf{{{N0}}} $$"
        )
        step3_head = f"<strong>代入矩形单射容斥公式</strong>（读出 $r_0,\\dots,r_{d}={', '.join(str(x) for x in r_coeffs)}$，其余 ${m}-k$ 行单射到 ${n}-k$ 列有 $P({n}-k,{m}-k)$ 种）："

    dice_extra = ""
    if spec.is_dice:
        n_fac = math.factorial(n)
        ordered_total = n_fac * N0
        dice_extra = (
            f"<div><strong>双口径汇总</strong>：① 红绿点数一一配对集合数 $N_0 = \\mathbf{{{N0}}}$；"
            f"② 计入 ${n}$ 轮投掷先后顺序的有序记录数 $= {n}!\\cdot N_0 = {n_fac}\\times {N0} = \\mathbf{{{fmt_int(ordered_total)}}}$。</div>"
        )

    h1_extra = ""
    if spec.ask_h1:
        h1_terms_sym = []
        h1_terms_val = []
        for k in range(1, d + 1):
            sgn = "" if k == 1 else (" + " if (k - 1) % 2 == 0 else " - ")
            h1_terms_sym.append(f"{sgn}{k}S_{k}" if k > 1 else "S_1")
            h1_terms_val.append(f"{sgn}{k}\\times {S[k]}" if k > 1 else f"{S[k]}")
        h1_val = h[1] if len(h) > 1 else 0
        h1_extra = (
            f"<div><strong>附问「恰好命中 1 格」$h_1$</strong>："
            f"$h_1 = \\sum_{{k=1}}^{{{d}}} (-1)^{{k-1}}\\binom{{k}}{{1}}S_k = {''.join(h1_terms_sym)} = {''.join(h1_terms_val)} = \\mathbf{{{h1_val}}}$。</div>"
        )

    step3_html = f'{step3_head}<div class="formula-box">{step3_eq}</div>{dice_extra}{h1_extra}'

    # --- Step 4: Exact Hit Distribution H(t) ---
    s_list_str = ",\\;".join(f"S_{k}={S[k]}" for k in range(d + 1))
    ht_shift_terms = []
    for k in range(d + 1):
        if S[k] == 0:
            continue
        if k == 0:
            ht_shift_terms.append(f"{S[0]}")
        elif k == 1:
            ht_shift_terms.append(f" + {S[1]}(t-1)")
        else:
            ht_shift_terms.append(f" + {S[k]}(t-1)^{{{k}}}")
    ht_expanded = poly_to_latex(h, var="t")
    h_full_list = [h[j] if j < len(h) else 0 for j in range(m + 1)]
    h_sum_expr = "+".join(str(x) for x in h_full_list)
    total_space = math.perm(n, m)
    total_space_sym = f"{n}!" if m == n else f"P({n},{m})"

    # Compact term table for instant lookup
    cols_k = list(range(m + 1))
    th_k = "".join(f"<th>$k={k}$</th>" for k in cols_k)
    td_r = "".join(f"<td>{r_coeffs[k] if k <= d else 0}</td>" for k in cols_k)
    td_S = "".join(f"<td>{S[k] if k <= d else 0}</td>" for k in cols_k)
    td_h = "".join(f"<td><strong>{h_full_list[k]}</strong></td>" for k in cols_k)
    term_tbl = (
        '<table class="term-table"><thead><tr><th>指标</th>'
        + th_k
        + '<th>合计 / 核对</th></tr></thead><tbody>'
        + f'<tr><td>棋盘系数 $r_k$</td>{td_r}<td>$R(1)={sum(r_coeffs)}$</td></tr>'
        + f'<tr><td>重交和 $S_k$</td>{td_S}<td>$N_0={N0}$</td></tr>'
        + f'<tr class="sum-row"><td>恰好命中 $h_k$</td>{td_h}<td>${h_sum_expr}={total_space}$ ✓</td></tr>'
        + "</tbody></table>"
    )

    ht_shift_str = "".join(ht_shift_terms)
    one_line_ht = f"H(t)=\\sum_{{k=0}}^{{{d}}} S_k(t-1)^k = {ht_shift_str} = {ht_expanded}"
    if len(one_line_ht) > 90:
        eq_ht = (
            f"$$\\begin{{aligned}} H(t)&=\\sum_{{k=0}}^{{{d}}} S_k(t-1)^k = {ht_shift_str} \\\\ "
            f"&= {ht_expanded} \\end{{aligned}}$$"
        )
    else:
        eq_ht = f"$${one_line_ht}$$"

    step4_html = (
        f"<strong>附：恰好命中分布 $H(t)$（二项反演）</strong>：由 ${s_list_str}$，命中多项式"
        f'<div class="formula-box">{eq_ht}</div>'
        + term_tbl
        + f"故恰好命中 $0,1,\\dots,{m}$ 个禁格的方案数依次为 $({', '.join(str(x) for x in h_full_list)})$，验证 $H(1)={h_sum_expr}={total_space}={total_space_sym}$ ✓。"
    )

    steps_html = (
        '<ol class="step-list">'
        f"<li><strong>建立禁格棋盘</strong>：{model_note}</li>"
        f"<li>{step2_html}</li>"
        f"<li>{step3_html}</li>"
        f"<li>{step4_html}</li>"
        "</ol>"
    )

    # --- Check / Verification Bar ---
    r1 = len(cells)
    row_cnt: dict[int, int] = {}
    col_cnt: dict[int, int] = {}
    for r, c in cells:
        row_cnt[r] = row_cnt.get(r, 0) + 1
        col_cnt[c] = col_cnt.get(c, 0) + 1
    sr_pairs = sum(math.comb(v, 2) for v in row_cnt.values())
    sc_pairs = sum(math.comb(v, 2) for v in col_cnt.values())
    r2_val = r_coeffs[2] if len(r_coeffs) > 2 else 0
    check_parts = [
        f"<strong>3 秒核验</strong>：① $r_1={r1}$（禁格总数 ✓）；",
        f"② $r_2=\\binom{{{r1}}}{{2}} - {sr_pairs}\\text{{(同行对)}} - {sc_pairs}\\text{{(同列对)}} = {math.comb(r1,2)}-{sr_pairs}-{sc_pairs}={r2_val}$ ✓；",
        f"③ 命中分布总和 $\\sum h_j = {total_space} = {total_space_sym}$ ✓。",
    ]
    if spec.extra_pitfall:
        check_parts.append(f" <strong>踩坑提醒</strong>：{spec.extra_pitfall}")
    check_html = "".join(check_parts)

    # --- Short answer ---
    if spec.is_dice:
        ordered_total = math.factorial(n) * N0
        answer_short = f"配对 {N0}；有序 {fmt_int(ordered_total)}"
    elif spec.is_hit_focus:
        answer_short = f"h=({','.join(str(x) for x in h_full_list)})"
    elif spec.ask_h1:
        answer_short = f"N₀={N0}；h₁={h_full_list[1]}"
    else:
        answer_short = f"N₀={N0} · R={r_uni}"

    return answer_short, visual_svg, visual_caption, steps_html, check_html


def _make_teacher_table(row_labels: list[str], col_labels: list[str], cells: list[tuple[int, int]]) -> str:
    cset = set(cells)
    ths = "".join(f"<th>{html.escape(c)}</th>" for c in col_labels)
    rows_html = []
    for r, rl in enumerate(row_labels):
        tds = []
        for c in range(len(col_labels)):
            if (r, c) in cset:
                tds.append('<td style="background:#ffe4e6;color:#9f1239;font-weight:800;">禁</td>')
            else:
                tds.append('<td style="color:#64748b;">可</td>')
        rows_html.append(f"<tr><td><strong>{html.escape(rl)}</strong></td>{''.join(tds)}</tr>")
    return (
        '<table class="term-table" style="margin-top:1.1mm;max-width:118mm;">'
        f"<thead><tr><th>教师＼课程</th>{ths}</tr></thead>"
        f"<tbody>{''.join(rows_html)}</tbody></table>"
    )


def _pairs_1idx(cells: list[tuple[int, int]]) -> str:
    return "、".join(f"$({r+1},{c+1})$" for r, c in sorted(cells))


# ==================== 54 Problem Definitions ====================

def _build_all_specs() -> list[BoardSpec]:
    specs: list[BoardSpec] = []

    R3 = ["1", "2", "3"]
    R4 = ["1", "2", "3", "4"]
    R5 = ["1", "2", "3", "4", "5"]
    R6 = ["1", "2", "3", "4", "5", "6"]

    # =========================================================================
    # C2A · PPT3 原棋盘与 3×3 / 4×4 / 5×5 经典禁区图鉴（24 题）
    # =========================================================================
    sub_a = "C2A · PPT3 原棋盘与经典禁区"

    # --- 3×3 (4 题: C2A-01 .. C2A-04) ---
    specs.extend([
        BoardSpec(
            pid="C2A-01", subfamily=sub_a,
            title="PPT3 S54/S57 · 3×3 缺 1 角 3 格 L 形禁区",
            source_ref="PPT3 S54 & S57上 · 基本积木 L 形",
            m=3, n=3, cells=[(0, 0), (0, 1), (1, 0)],
            row_labels=R3, col_labels=R3,
            params_tag="3×3 · 3格L形 · 无禁第3行 · 式6.2",
            mode="surgery", pivot_override=(0, 0),
            statement_html="在 $3\\times 3$ 棋盘上（3 个不同对象排入 3 个编号位置），禁格组成缺 1 角的 3 格 L 形：$(1,1),(1,2),(2,1)$（第 3 行、第 3 列无禁格）。求棋盘多项式 $R(C,x)$、合法排列数 $N_0$ 及恰好命中分布 $H(t)$。",
            extra_pitfall="第 3 行无禁格但仍计 $n=3$，切勿误代入 $2!$；3 格 L 形 $1+3x+x^2$ 为考场必背基本积木。",
        ),
        BoardSpec(
            pid="C2A-02", subfamily=sub_a,
            title="PPT3 S57 下 · 3×3 L 形加对角单格（主对角+1 格）",
            source_ref="PPT3 S57下 · 原棋盘分块",
            m=3, n=3, cells=[(0, 0), (1, 0), (1, 1), (2, 2)],
            row_labels=R3, col_labels=R3,
            params_tag="3×3 · L+对角4格 · 式6.4分块",
            mode="block",
            statement_html="求 PPT3 第 57 页下方原棋盘的棋盘多项式与 $3$ 阶禁位排列数：禁格为 $(1,1),(2,1),(2,2),(3,3)$（即主对角线 3 格再加 $(2,1)$ 形成 L 形与独立对角单格）。同时给出完整命中分布 $H(t)$。",
            extra_pitfall="$(3,3)$ 既不与 L 形同行也不共列，可直接按式 (6.4) 乘 $(1+x)$。",
        ),
        BoardSpec(
            pid="C2A-03", subfamily=sub_a,
            title="PPT3 S56 上 · 3×3 五格阶梯斜带禁区",
            source_ref="PPT3 S56上 · 5格阶梯原棋盘",
            m=3, n=3, cells=[(0, 0), (0, 1), (1, 1), (1, 2), (2, 2)],
            row_labels=R3, col_labels=R3,
            params_tag="3×3 · 5格阶梯斜带 · 式6.2拆解",
            mode="surgery", pivot_override=(1, 1),
            statement_html="求 PPT3 第 56 页上方 5 格阶梯原棋盘 $C=\\{(1,1),(1,2),(2,2),(2,3),(3,3)\\}$ 在 $3\\times 3$ 排列中的棋盘多项式 $R(C,x)$、合法排列数 $N_0$ 与命中分布 $H(t)$。",
            extra_pitfall="选正中桥格 $(2,2)$ 一步将 5 链断成两段独立 2 格块 $(1+2x)^2$，比删端点快一倍！",
        ),
        BoardSpec(
            pid="C2A-04", subfamily=sub_a,
            title="3×3 全 1 行加 1 格（全行禁零解边界验算）",
            source_ref="3×3 边界警报 · 全行禁 N₀=0",
            m=3, n=3, cells=[(0, 0), (0, 1), (0, 2), (1, 1)],
            row_labels=R3, col_labels=R3,
            params_tag="3×3 · 全1行+1格 · N₀=0边界",
            mode="surgery", pivot_override=(0, 1),
            statement_html="在 $3\\times 3$ 棋盘上，禁止第 1 行全部 3 格 $(1,1),(1,2),(1,3)$ 及第 2 行中格 $(2,2)$（共 4 格呈倒 T 形）。求 $R(C,x)$，用式 (6.5) 严格验证 $N_0=0$ 并求完整命中分布 $H(t)$。",
            extra_pitfall="第 1 行全部禁止时直观必有 $N_0=0$，但 $h_1,h_2$ 仍非零且 $\\sum h_j=6$，可用于反向校验多项式！",
        ),
    ])

    # --- 4×4 (12 题: C2A-05 .. C2A-16) ---
    specs.extend([
        BoardSpec(
            pid="C2A-05", subfamily=sub_a,
            title="PPT3 S54/S58 · 4×4 四格 Z 形阶梯链（含空行空列）",
            source_ref="PPT3 S54 & S58 · 4格Z/阶梯",
            m=4, n=4, cells=[(0, 0), (0, 1), (1, 1), (1, 2)],
            row_labels=R4, col_labels=R4,
            params_tag="4×4 · 4格Z阶梯 · 2空行1空列",
            mode="surgery", pivot_override=(1, 1),
            statement_html="在 $4\\times 4$ 棋盘上，禁格组成 PPT3 S54/S58 的 4 格 Z 形阶梯：$(1,1),(1,2),(2,2),(2,3)$（第 3、4 行与第 4 列无禁格）。求 $R(C,x)$、合法排列数 $N_0$ 与命中分布 $H(t)$。",
            extra_pitfall="4 格阶梯链 $1+4x+3x^2$ 是极高频子块；第 3、4 行空着但容斥阶乘仍从 $4!=24$ 起步！",
        ),
        BoardSpec(
            pid="C2A-06", subfamily=sub_a,
            title="PPT3 S56 下 · 4×4 六格阶梯链（例 6.4 骨架）",
            source_ref="PPT3 S56下 · 6格阶梯原棋盘",
            m=4, n=4, cells=[(0, 0), (0, 1), (1, 1), (1, 2), (2, 2), (2, 3)],
            row_labels=R4, col_labels=R4,
            params_tag="4×4 · 6格阶梯 · r=(1,6,10,4)",
            mode="surgery", pivot_override=(1, 1),
            statement_html="求 PPT3 第 56 页下方 6 格阶梯原棋盘 $C=\\{(1,1),(1,2),(2,2),(2,3),(3,3),(3,4)\\}$ 在 $4\\times 4$ 排列中的 $R(C,x)$、合法排列数 $N_0$ 及完整命中分布 $H(t)$。",
            extra_pitfall="6 格阶梯链恰是 PPT3 例 6.4 教师排课（转置平移后）的核心棋盘：$R=1+6x+10x^2+4x^3,\\;N_0=4$。",
        ),
        BoardSpec(
            pid="C2A-07", subfamily=sub_a,
            title="4×4 七格满阶梯链（贯通 4 行 4 列）",
            source_ref="阶梯链家族 · m=7",
            m=4, n=4, cells=[(0, 0), (0, 1), (1, 1), (1, 2), (2, 2), (2, 3), (3, 3)],
            row_labels=R4, col_labels=R4,
            params_tag="4×4 · 7格满阶梯 · m=7",
            mode="surgery", pivot_override=(1, 2),
            statement_html="在 $4\\times 4$ 棋盘上，禁格为贯通对角与次对角的 7 格满阶梯链：$(1,1),(1,2),(2,2),(2,3),(3,3),(3,4),(4,4)$。用式 (6.2)/(6.3) 拆解求 $R(C,x)$、$N_0$ 及 $H(t)$。",
            extra_pitfall="选正中桥格 $(2,3)$ 将 7 链对称断为两段 3 格 L 形 $(1+3x+x^2)^2$，算得最快且不易漏项！",
        ),
        BoardSpec(
            pid="C2A-08", subfamily=sub_a,
            title="4×4 嵌入 6 格闭环 C₆（3×3 双对角循环）",
            source_ref="环棋盘家族 · C₆ 嵌入 4×4",
            m=4, n=4, cells=[(0, 0), (0, 1), (1, 1), (1, 2), (2, 2), (2, 0)],
            row_labels=R4, col_labels=R4,
            params_tag="4×4 · 6格闭环C₆ · 无禁第4行",
            mode="surgery", pivot_override=(2, 0),
            statement_html="在 $4\\times 4$ 棋盘上，前 3 行 3 列构成循环双对角 6 格环 $C_6=\\{(1,1),(1,2),(2,2),(2,3),(3,3),(3,1)\\}$（第 4 行与第 4 列无禁格）。选一格断环求 $R(C_6,x)$、$N_0$ 与 $H(t)$。",
            extra_pitfall="6 格环删 1 格变 5 链，删行列变 3 链（注意环上相邻两格同时被划去！），勿把 $C'$ 误算成 4 链！",
        ),
        BoardSpec(
            pid="C2A-09", subfamily=sub_a,
            title="4×4 围坐 8 格闭环 C₈（Ménage 核心棋盘）",
            source_ref="PPT3 S65–66 · 夫妻围坐环 C₈",
            m=4, n=4, cells=[(0, 0), (0, 1), (1, 1), (1, 2), (2, 2), (2, 3), (3, 3), (3, 0)],
            row_labels=R4, col_labels=R4,
            params_tag="4×4 · 8格闭环C₈ · U₄=2",
            mode="surgery", pivot_override=(3, 0),
            statement_html="在 $4\\times 4$ 棋盘上，禁格构成 4 对夫妻围坐的核心 8 格闭环 $C_8=\\{(1,1),(1,2),(2,2),(2,3),(3,3),(3,4),(4,4),(4,1)\\}$。用式 (6.2)/(6.3) 断环求 $R(C_8,x)$、$U_4=N_0$ 与命中分布 $H(t)$。",
            extra_pitfall="背牢 8 格环系数 $(1,8,20,16,2)$ 与 $U_4=2$；若问无编号圆桌 4 对夫妻交替围坐，最后还须乘 $3!=6$ 得 12！",
        ),
        BoardSpec(
            pid="C2A-10", subfamily=sub_a,
            title="PPT3 S58 · 4×4 满 2×3 矩形禁块（含 2 无禁行）",
            source_ref="PPT3 S58 · 满 2×3 原棋盘",
            m=4, n=4, cells=[(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2)],
            row_labels=R4, col_labels=R4,
            params_tag="4×4 · 满2×3块 · 2空行1空列",
            mode="surgery", pivot_override=(0, 0),
            statement_html="在 $4\\times 4$ 棋盘上，禁格构成 PPT3 第 58 页的满 $2\\times 3$ 矩形块：第 1、2 行的第 1、2、3 列全部禁止（共 6 禁格，第 3、4 行与第 4 列无禁格）。用式 (6.2)/(6.3) 推导 $R(C,x)$ 并求 $N_0$ 与 $H(t)$。",
            extra_pitfall="满 $p\\times q$ 块通式 $r_k=\\binom{p}{k}\\binom{q}{k}k!$，对 $2\\times 3$ 直接得 $1+6x+6x^2$，最高次为 $\\min(2,3)=2$。",
        ),
        BoardSpec(
            pid="C2A-11", subfamily=sub_a,
            title="4×4 满 2×2 加独立 1×2 块（含无禁第 4 行）",
            source_ref="速查 p.26 Step 2B · 独立分块原型",
            m=4, n=4, cells=[(0, 0), (0, 1), (1, 0), (1, 1), (2, 2), (2, 3)],
            row_labels=R4, col_labels=R4,
            params_tag="4×4 · 满2×2⊔1×2 · 无禁第4行",
            mode="block",
            statement_html="在 $4\\times 4$ 棋盘上，左上角第 1–2 行与第 1–2 列为满 $2\\times 2$ 禁块，第 3 行第 3–4 列为 $1\\times 2$ 禁块，第 4 行无禁格。用式 (6.4) 分块求 $R(C,x)$、$N_0$ 与命中分布 $H(t)$。",
            extra_pitfall="两块行集 $\\{1,2\\}\\cap\\{3\\}=\\varnothing$、列集 $\\{1,2\\}\\cap\\{3,4\\}=\\varnothing$，方可直接相乘；第 4 行虽空仍用 $n=4$。",
        ),
        BoardSpec(
            pid="C2A-12", subfamily=sub_a,
            title="4×4 两块共列桥接（1 桥格连通反例）",
            source_ref="B8 变式 · 共列不可直乘",
            m=4, n=4, cells=[(0, 0), (0, 1), (1, 0), (1, 1), (2, 1), (2, 2)],
            row_labels=R4, col_labels=R4,
            params_tag="4×4 · 2×2+共列桥格 · 式6.2",
            mode="surgery", pivot_override=(2, 1),
            statement_html="把上题的 $1\\times 2$ 禁块左移一列变为 $(3,2),(3,3)$，与左上满 $2\\times 2$ 块共享第 2 列（共 6 禁格，第 4 行无禁格）。对比说明为何不可直接相乘，并用式 (6.2)/(6.3) 求 $R(C,x)$、$N_0$ 与 $H(t)$。",
            extra_pitfall="与 C2A-11 同为 6 禁格，但因 $(3,2)$ 与左上块共第 2 列，$r_2$ 从 10 降为 8，$N_0$ 从 4 骤降为 2！",
        ),
        BoardSpec(
            pid="C2A-13", subfamily=sub_a,
            title="4×4 中心十字形 5 格禁区",
            source_ref="4×4 经典几何形 · 十字交叉",
            m=4, n=4, cells=[(0, 1), (1, 0), (1, 1), (1, 2), (2, 1)],
            row_labels=R4, col_labels=R4,
            params_tag="4×4 · 十字形5格 · 中心s拆解",
            mode="surgery", pivot_override=(1, 1),
            statement_html="在 $4\\times 4$ 棋盘上，禁格组成以 $(2,2)$ 为中心的 5 格十字形：$(1,2),(2,1),(2,2),(2,3),(3,2)$（第 4 行、第 4 列无禁格）。选中心格拆解求 $R(C,x)$、$N_0$ 及 $H(t)$。",
            extra_pitfall="十字中心 $(2,2)$ 覆盖全部其余禁格：落车后 $C'=\\varnothing$，不落车后立刻断成 $(1+2x)^2$！",
        ),
        BoardSpec(
            pid="C2A-14", subfamily=sub_a,
            title="4×4 T 形 5 格禁区（第 1 行 3 格加中轴 2 格）",
            source_ref="4×4 经典几何形 · T形禁区",
            m=4, n=4, cells=[(0, 0), (0, 1), (0, 2), (1, 1), (2, 1)],
            row_labels=R4, col_labels=R4,
            params_tag="4×4 · T形5格 · 交点s拆解",
            mode="surgery", pivot_override=(0, 1),
            statement_html="在 $4\\times 4$ 棋盘上，禁格组成 5 格 T 形：横杠 $(1,1),(1,2),(1,3)$ 加竖杆 $(2,2),(3,2)$（第 4 行与第 4 列无禁格）。求 $R(C,x)$、$N_0$ 与命中分布 $H(t)$。",
            extra_pitfall="T 形与十字形同为 5 格且中心度最高，重排行 1、2 后其实与 C2A-13 完全同构！故 $R$ 与 $N_0$ 必一致。",
        ),
        BoardSpec(
            pid="C2A-15", subfamily=sub_a,
            title="4×4 嵌入缺角 3×3（8 格大块，含无禁第 4 行）",
            source_ref="4×4 稠密禁区 · 缺角3×3",
            m=4, n=4, cells=[(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (2, 0), (2, 1)],
            row_labels=R4, col_labels=R4,
            params_tag="4×4 · 缺角3×3(8格) · 空第4行",
            mode="surgery", pivot_override=(2, 0),
            statement_html="在 $4\\times 4$ 棋盘上，前 3 行 3 列仅保留右下角 $(3,3)$ 可用，其余 8 格全部禁止（第 4 行与第 4 列无禁格）。求 $R(C,x)$、合法排列数 $N_0$ 及命中分布 $H(t)$。",
            extra_pitfall="也可用补减验算：满 $3\\times 3$ 为 $1+9x+18x^2+6x^3$，减去含 $(3,3)$ 的 $x(1+4x+2x^2)$ 即得 $1+8x+14x^2+4x^3$！",
        ),
        BoardSpec(
            pid="C2A-16", subfamily=sub_a,
            title="4×4 反主对角缺 1 格（等价相邻禁位 Q₄=D₄+D₃）",
            source_ref="教材 3.34 (B3a) · 缺1对角格",
            m=4, n=4, cells=[(0, 3), (1, 2), (2, 1)],
            row_labels=R4, col_labels=R4,
            params_tag="4×4 · 反主对角缺1格 · Q₄=11",
            mode="block",
            statement_html="在 $4\\times 4$ 棋盘上，禁止反主对角线上的前 3 格 $(1,4),(2,3),(3,2)$，允许 $(4,1)$（共 3 个互不同行同列的禁格）。用式 (6.4) 与式 (6.5) 求 $N_0$，并说明为何等于 $D_4+D_3$。",
            extra_pitfall="列反序后即为对角线缺 1 格，恰与有向相邻禁位 $Q_4=D_4+D_3=9+2=11$ 完全等价！",
        ),
    ])

    # --- 5×5 (8 题: C2A-17 .. C2A-24) ---
    specs.extend([
        BoardSpec(
            pid="C2A-17", subfamily=sub_a,
            title="5×5 三独立块连乘（满 2×2 + L 形 + 单格）",
            source_ref="5×5 经典分块 · 三块独立",
            m=5, n=5, cells=[(0, 0), (0, 1), (1, 0), (1, 1), (2, 2), (2, 3), (3, 2), (4, 4)],
            row_labels=R5, col_labels=R5,
            params_tag="5×5 · 2×2⊔L形⊔单格 · 8禁格",
            mode="block",
            statement_html="在 $5\\times 5$ 棋盘上，禁格分为 3 个独立区域：满 $2\\times 2$ 块 $\\{1,2\\}\\times\\{1,2\\}$、3 格 L 形 $\\{(3,3),(3,4),(4,3)\\}$ 与单格 $(5,5)$（共 8 禁格）。求 $R(C,x)$、$N_0$ 与命中分布 $H(t)$。",
            extra_pitfall="三块多项式连乘时建议先乘 $(1+4x+2x^2)(1+3x+x^2)$ 再乘 $(1+x)$，每步用 $R(1)$ 系数和复核！",
        ),
        BoardSpec(
            pid="C2A-18", subfamily=sub_a,
            title="5×5 双块单桥接连通（满 2×2 借 1 桥连 L 形）",
            source_ref="B8b 邻域 · 5×5单桥拆解",
            m=5, n=5, cells=[(0, 0), (0, 1), (1, 0), (1, 1), (2, 1), (2, 2), (2, 3), (3, 3)],
            row_labels=R5, col_labels=R5,
            params_tag="5×5 · 双块单桥接 · s=(3,2)",
            mode="surgery", pivot_override=(2, 1),
            statement_html="在 $5\\times 5$ 棋盘上，左上满 $2\\times 2$ 块 $\\{1,2\\}\\times\\{1,2\\}$ 与右下 3 格 L 形 $\\{(3,3),(3,4),(4,4)\\}$ 被桥接格 $(3,2)$ 连成一片（共 8 禁格，第 5 行、第 5 列空）。选桥格拆解求 $R(C,x)$、$N_0$ 与 $H(t)$。",
            extra_pitfall="识别桥格 $(3,2)$ 是提速关键：删掉它立刻裂成已知基本块 $2\\times 2$ 与 L 形，一步出答案！",
        ),
        BoardSpec(
            pid="C2A-19", subfamily=sub_a,
            title="5×5 七格阶梯链（含无禁第 5 行第 5 列）",
            source_ref="阶梯链家族 · 5×5嵌入m=7",
            m=5, n=5, cells=[(0, 0), (0, 1), (1, 1), (1, 2), (2, 2), (2, 3), (3, 3)],
            row_labels=R5, col_labels=R5,
            params_tag="5×5 · 7格阶梯 · 与4×4对比",
            mode="surgery", pivot_override=(1, 2),
            statement_html="将 C2A-07 的 7 格阶梯链 $\\{(1,1),(1,2),(2,2),(2,3),(3,3),(3,4),(4,4)\\}$ 嵌入 $5\\times 5$ 棋盘（第 5 行与第 5 列无禁格）。求 $R(C,x)$、$N_0$ 与 $H(t)$，并与 $4\\times 4$ 时的 $N_0$ 对比。",
            extra_pitfall="$R(C,x)$ 与 $4\\times 4$ 时完全相同，但容斥阶乘升为 $5!,4!,3!,2!,1!$，$N_0$ 由 3 飙升至 19！",
        ),
        BoardSpec(
            pid="C2A-20", subfamily=sub_a,
            title="5×5 八格阶梯链（第 5 行无禁格）",
            source_ref="阶梯链家族 · m=8",
            m=5, n=5, cells=[(0, 0), (0, 1), (1, 1), (1, 2), (2, 2), (2, 3), (3, 3), (3, 4)],
            row_labels=R5, col_labels=R5,
            params_tag="5×5 · 8格阶梯 · 空第5行",
            mode="surgery", pivot_override=(2, 2),
            statement_html="在 $5\\times 5$ 棋盘上，禁格组成 8 格阶梯链：$(1,1),(1,2),(2,2),(2,3),(3,3),(3,4),(4,4),(4,5)$（第 5 行无禁格）。用式 (6.2)/(6.3) 拆解求 $R(C,x)$、$N_0$ 及 $H(t)$。",
            extra_pitfall="长 8 阶梯链可用通式 $r_k=\\binom{9-k}{k}$ 1 秒核验：$r=(1,8,21,20,5)$！",
        ),
        BoardSpec(
            pid="C2A-21", subfamily=sub_a,
            title="5×5 双对角缺 2 格（断成 5 链 + 3 链双独立块）",
            source_ref="环裂变分块 · 双对角缺2格",
            m=5, n=5, cells=[(0, 0), (0, 1), (1, 1), (1, 2), (2, 2), (3, 3), (3, 4), (4, 4)],
            row_labels=R5, col_labels=R5,
            params_tag="5×5 · 双对角缺2格 · 5链⊔3链",
            mode="block",
            statement_html="在 $5\\times 5$ 棋盘上，由循环双对角 10 格环删去 $(3,4)$ 与 $(5,1)$ 两格，剩余 8 个禁格：$(1,1),(1,2),(2,2),(2,3),(3,3)$ 与 $(4,4),(4,5),(5,5)$。用式 (6.4) 求 $R(C,x)$、$N_0$ 与 $H(t)$。",
            extra_pitfall="删去两处断点后 10 格环恰好裂成行集 $\\{1,2,3\\}$ 与 $\\{4,5\\}$ 互不交的 5 格链与 3 格链！",
        ),
        BoardSpec(
            pid="C2A-22", subfamily=sub_a,
            title="5×5 满 2×3 块加独立 1×2 块（含 2 无禁行）",
            source_ref="PPT3 S58 延伸 · 2×3⊔1×2",
            m=5, n=5, cells=[(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (2, 3), (2, 4)],
            row_labels=R5, col_labels=R5,
            params_tag="5×5 · 满2×3⊔1×2 · 2无禁行",
            mode="block",
            statement_html="在 $5\\times 5$ 棋盘上，禁格由左上满 $2\\times 3$ 块（第 1–2 行 × 第 1–3 列）与第 3 行第 4–5 列的 $1\\times 2$ 块组成（共 8 禁格，第 4、5 行无禁格）。求 $R(C,x)$、$N_0$ 及 $H(t)$。",
            extra_pitfall="满 $2\\times 3$ 最高仅能放 2 车，加 $1\\times 2$ 最高放 3 车，故容斥只展开到 $k=3$（勿硬凑 $k=4,5$）！",
        ),
        BoardSpec(
            pid="C2A-23", subfamily=sub_a,
            title="5×5 两对角满 2×2 块加单格（双对双胞胎错排原型）",
            source_ref="B6 变式延伸 · 双2×2⊔单格",
            m=5, n=5, cells=[(0, 0), (0, 1), (1, 0), (1, 1), (2, 2), (2, 3), (3, 2), (3, 3), (4, 4)],
            row_labels=R5, col_labels=R5,
            params_tag="5×5 · 两满2×2⊔单格 · 9禁格",
            mode="block",
            statement_html="5 名学生（两对双胞胎与 1 名普通学生）归还 5 份作业，每人不能拿自己的且每对双胞胎不能互拿对方。对应 $5\\times 5$ 棋盘两个满 $2\\times 2$ 块加 $(5,5)$ 单格（共 9 禁格）。求 $R(C,x)$、$N_0$ 与 $H(t)$。",
            extra_pitfall="$(1+4x+2x^2)^2=1+8x+20x^2+16x^3+4x^4$ 建议先算平方再乘 $(1+x)$，并用 $R(1)=7^2\\times 2=98$ 核对！",
        ),
        BoardSpec(
            pid="C2A-24", subfamily=sub_a,
            title="5×5 含 2 无禁行的局部 7 格桥接禁区",
            source_ref="空行陷阱专练 · 5×5局部禁区",
            m=5, n=5, cells=[(0, 0), (0, 1), (1, 1), (1, 2), (2, 1), (2, 2), (2, 3)],
            row_labels=R5, col_labels=R5,
            params_tag="5×5 · 2空行1空列 · 7格桥接",
            mode="surgery", pivot_override=(2, 1),
            statement_html="在 $5\\times 5$ 棋盘上，仅前 3 行有禁格：第 1 行禁 1,2；第 2 行禁 2,3；第 3 行禁 2,3,4（共 7 禁格，第 4、5 行与第 5 列均无禁格）。用式 (6.2)/(6.3) 化简求 $R(C,x)$、$N_0$ 与 $H(t)$。",
            extra_pitfall="局部禁区仅占 $3\\times 4$ 角落，但 2 个无禁行仍参加 5 阶全排，容斥系数是 $5!,4!,3!,2!$ 而非 $3!$！",
        ),
    ])

    # =========================================================================
    # C2B · PPT3 例 6.4 教师排课 / 任务分配邻域变式（12 题）
    # =========================================================================
    sub_b = "C2B · 教师排课 / 任务分配邻域"
    T4 = ["张", "王", "李", "赵"]
    S4 = ["数", "理", "化", "英"]
    T5 = ["张", "王", "李", "赵", "钱"]
    S5 = ["数", "理", "化", "英", "生"]

    c2b_defs = [
        (
            "C2B-01", "PPT3 例 6.4 原题 · 四教师四课（6 格阶梯，附求 h₁）",
            "PPT3 S63–64 例6.4 (B7 原题)",
            4, 4, T4, S4, [(0, 1), (1, 1), (1, 2), (2, 2), (2, 3), (3, 3)],
            "4师4课 · 例6.4原题 · N₀=4,h₁=8", "surgery", (1, 1), True,
            "张、王、李、赵四位教师各教数学、物理、化学、英语中的一门，每人一门、每门一人。禁教表如下。求：(1) 全部满足限制的排课方案数 $N_0$；(2) 恰好 1 位教师教到禁课的方案数 $h_1$（B7 变式 2）。",
            "原题 6 禁格成单链，$R=1+6x+10x^2+4x^3$；$N_0=4$、$h_1=8$ 务必熟记以便考场秒核！",
        ),
        (
            "C2B-02", "例 6.4 变式 · 删去「李禁化」断成双独立块（B7 变式 1）",
            "PPT3 例6.4 变式 · B7 变式1",
            4, 4, T4, S4, [(0, 1), (1, 1), (1, 2), (2, 3), (3, 3)],
            "4师4课 · 5禁格断链 · 式6.4分块", "block", None, False,
            "在例 6.4 排课表中，取消「李禁化学」这一限制（剩余 5 个禁格见表）。求棋盘多项式 $R(C,x)$、合法排课数 $N_0$ 与完整命中分布。",
            "删去桥接格（李,化）后，原 6 链瞬间断成 3 格 L 形与 2 格同列块，直接相乘得 $N_0=6$。",
        ),
        (
            "C2B-03", "例 6.4 变式 · 删去「赵禁英」（出现无禁行赵）",
            "PPT3 例6.4 邻域 · 无禁行陷阱",
            4, 4, T4, S4, [(0, 1), (1, 1), (1, 2), (2, 2), (2, 3)],
            "4师4课 · 5格阶梯 · 赵无禁课", "surgery", (1, 2), False,
            "在例 6.4 排课表中，允许赵教英语（即赵可任教全部四门课，剩余 5 个禁格见表）。求合法排课数 $N_0$ 及命中分布。",
            "赵无禁课但仍需承担一门课，总人数仍为 $n=4$（从 $4!=24$ 起算），切忌降成 $3!$！",
        ),
        (
            "C2B-04", "例 6.4 变式 · 增 1 格「张禁数」成 7 格阶梯",
            "PPT3 例6.4 邻域 · 增格7链",
            4, 4, T4, S4, [(0, 0), (0, 1), (1, 1), (1, 2), (2, 2), (2, 3), (3, 3)],
            "4师4课 · 7格阶梯 · 增张禁数", "surgery", (1, 2), False,
            "在例 6.4 基础上，额外增加「张不能教数学」（共 7 个禁格，组成贯通 4 师 4 课的 7 格阶梯链）。求合法排课数 $N_0$ 与命中分布。",
            "增加 1 个端点禁格使 6 链延长为 7 链，$N_0$ 由 4 降至 3；可用 $r_k=\\binom{8-k}{k}$ 复核。",
        ),
        (
            "C2B-05", "例 6.4 变式 · 增 1 格「张禁英」成共列闭环（7 禁格）",
            "PPT3 例6.4 邻域 · 增格成环",
            4, 4, T4, S4, [(0, 1), (0, 3), (1, 1), (1, 2), (2, 2), (2, 3), (3, 3)],
            "4师4课 · 7禁格成环 · s=(张,英)", "surgery", (0, 3), False,
            "在例 6.4 基础上，额外增加「张不能教英语」（共 7 个禁格见表）。注意新增格与原链首尾共列，用式 (6.2)/(6.3) 求 $N_0$ 与命中分布。",
            "选新增格 $s=(\\text{张},\\text{英})$ 拆解最省事：$C-s$ 直接复用原例 6.4 的 $1+6x+10x^2+4x^3$！",
        ),
        (
            "C2B-06", "例 6.4 变式 · 增 2 格「张禁数、赵禁数」闭合为 8 格环",
            "PPT3 例6.4 邻域 · 8禁格闭环C₈",
            4, 4, T4, S4, [(0, 0), (0, 1), (1, 1), (1, 2), (2, 2), (2, 3), (3, 3), (3, 0)],
            "4师4课 · 8禁格闭环 · N₀=2", "surgery", (3, 0), True,
            "四位教师每人恰禁用两门课且首尾相接（见下表，共 8 个禁格组成闭环 $C_8$）。求：(1) 全合规方案数 $N_0$；(2) 恰好 1 位教师教到禁课的方案数 $h_1$。",
            "8 格环每人恰 2 禁课，恰与 4 对夫妻围坐的男士禁格环完全同构：$N_0=2,\\;h_1=8$！",
        ),
        (
            "C2B-07", "4 教师 6 禁格双独立块（满 2×2 + 1×2，附求 h₁）",
            "4师4课变式 · 独立块+h₁专练",
            4, 4, T4, S4, [(0, 0), (0, 1), (1, 0), (1, 1), (2, 2), (2, 3)],
            "4师4课 · 6禁格分块 · 附求h₁", "block", None, True,
            "张、王均不能教数学与物理，李不能教化学与英语，赵四门课皆可任教（共 6 个禁格见表）。求：(1) 合法排课方案数 $N_0$；(2) 恰好 1 位教师教到禁课的方案数 $h_1$。",
            "本题与例 6.4 同样是 4 师 6 禁格且 $R(C,x)$ 同为 $1+6x+10x^2+4x^3$，故 $N_0$ 与 $h_1$ 完全相同！",
        ),
        (
            "C2B-08", "4 教师 5 禁格（满 2×2 + 独立单格，赵无禁课）",
            "4师4课变式 · 5禁格双块",
            4, 4, T4, S4, [(0, 0), (0, 1), (1, 0), (1, 1), (2, 2)],
            "4师4课 · 5禁格 · 2×2⊔单格", "block", None, False,
            "张、王均不能教数学与物理，李不能教化学，赵四门课皆可任教（共 5 个禁格见表）。求合法排课数 $N_0$ 及命中分布 $H(t)$。",
            "满 $2\\times 2$ 与（李,化）互不共行列，直接乘 $(1+x)$；直观也可先给张、王分化/英（2 种）再排李、赵。",
        ),
        (
            "C2B-09", "4 教师 7 禁格（桥接格连通 2×2 与单格，另含独立格）",
            "4师4课变式 · 7禁格桥接",
            4, 4, T4, S4, [(0, 0), (0, 1), (1, 0), (1, 1), (2, 1), (2, 2), (3, 3)],
            "4师4课 · 7禁格 · 桥接+独立格", "block", (2, 1), False,
            "四位教师禁教条件如下表：张、王禁数/理，李禁理/化，赵禁英（共 7 个禁格）。其中（李,理）与张、王共列，先分块再对桥格拆解，求 $N_0$ 与命中分布。",
            "先用式 (6.4) 拆出独立单格（赵,英），再对 6 格连通块选桥格（李,理）用式 (6.2) 拆解，层次最清！",
        ),
        (
            "C2B-10", "5 教师 5 课 · 双独立块分块（含无禁行钱）",
            "5师5课扩展 · B8b 排课版",
            5, 5, T5, S5, [(0, 0), (0, 1), (1, 1), (2, 2), (2, 3), (3, 3), (3, 4)],
            "5师5课 · 7禁格 · 3链⊔4链", "block", None, False,
            "张、王、李、赵、钱五位教师承担数、理、化、英、生五门课，禁教条件见下表（共 7 个禁格，钱老师无禁课）。用式 (6.4) 分块求合法排课数 $N_0$ 及命中分布。",
            "两块分别占 $\\{\\text{张,王}\\}\\times\\{\\text{数,理}\\}$ 与 $\\{\\text{李,赵}\\}\\times\\{\\text{化,英,生}\\}$，完全独立；钱行虽空仍用 $n=5$！",
        ),
        (
            "C2B-11", "5 教师 5 课 · 桥接格连通拆解（9 禁格，附求 h₁）",
            "5师5课扩展 · 桥接+h₁",
            5, 5, T5, S5, [(0, 0), (0, 1), (1, 0), (1, 1), (2, 1), (2, 2), (2, 3), (3, 3), (4, 4)],
            "5师5课 · 9禁格 · 桥接+附求h₁", "block", (2, 1), True,
            "五位教师排五门课的禁教条件如下表（共 9 禁格）。其中（李,理）把张/王的 $2\\times 2$ 块与李/赵的 L 形连成一片，（钱,生）独立。求：(1) 全合规方案数 $N_0$；(2) 恰好 1 位教师教到禁课的方案数 $h_1$。",
            "先剥离独立单格（钱,生），再对 8 格主块选桥格（李,理）用式 (6.2) 一步拆回基本积木！",
        ),
        (
            "C2B-12", "5 教师 5 课 · 含 2 无禁行局部 6 格阶梯（与例 6.4 对比）",
            "5师5课扩展 · 2空行阶梯对比",
            5, 5, T5, S5, [(0, 0), (0, 1), (1, 1), (1, 2), (2, 2), (2, 3)],
            "5师5课 · 6格阶梯 · 2无禁行", "surgery", (1, 1), False,
            "五位教师承担五门课，仅张、王、李三人有禁教条件（构成与例 6.4 同构的 6 格阶梯，见表），赵、钱两位教师均无任何禁课。求合法排课数 $N_0$ 并说明与 4 教师原题的本质差异。",
            "棋盘多项式仍为 $1+6x+10x^2+4x^3$，但总人数为 $n=5$，代入 $5!,4!,3!,2!$ 得 $N_0=28$（非原题 4）！",
        ),
    ]

    for (pid, title, sref, m, n, rl, cl, cells, ptag, mode, piv, ask_h1, stmt_intro, pitfall) in c2b_defs:
        specs.append(BoardSpec(
            pid=pid, subfamily=sub_b, title=title, source_ref=sref,
            m=m, n=n, cells=cells, row_labels=rl, col_labels=cl,
            params_tag=ptag, mode=mode, pivot_override=piv, ask_h1=ask_h1,
            statement_html=stmt_intro + _make_teacher_table(rl, cl, cells),
            extra_pitfall=pitfall,
        ))

    # =========================================================================
    # C2C · PPT3 红绿骰 6×6 重排分块邻域（8 题）
    # =========================================================================
    sub_c = "C2C · 红绿骰重排分块邻域"

    c2c_defs = [
        (
            "C2C-01", "PPT3 S67–69 原题 · 6 面红绿骰（7 禁对，重排分块）",
            "PPT3 S67–69 · 红绿骰原题 (B7a)",
            6, [(0, 1), (1, 0), (1, 4), (2, 3), (3, 0), (3, 4), (5, 5)],
            "6×6红绿骰 · 7禁对 · 双口径", None,
            "同时掷红、绿两颗六面骰 6 轮，两颗骰子各自恰好出现 1 至 6 各一次。按（红点数, 绿点数）记有序对，禁止出现 $(1,2),(2,1),(2,5),(3,4),(4,1),(4,5),(6,6)$ 共 7 组配对。求：(1) 合法红绿配对集合数 $N_0$；(2) 计入 6 轮投掷先后顺序的有序记录数。",
            "行列重排不改变 $R(C,x)$！务必看清题问「配对数 $N_0=192$」还是「六轮有序记录 $6!\\cdot 192=138,240$」；若再删 $(6,6)$（B7a 变式 1）则 $N_0=220$、有序 $158,400$。",
        ),
        (
            "C2C-02", "6 面红绿骰变式 · 5 禁对（重排为 L 形 + 2 单格）",
            "PPT3 红绿骰邻域 · 5禁对",
            6, [(0, 3), (1, 0), (1, 4), (3, 4), (5, 2)],
            "6×6红绿骰 · 5禁对 · L⊔两单格", None,
            "同时掷红、绿六面骰 6 轮（各面恰现一次），禁止出现 5 组有序对：$(1,4),(2,1),(2,5),(4,5),(6,3)$。通过重排行、列写出分块棋盘多项式，求配对数 $N_0$ 与六轮有序记录数。",
            "行 2,4 与列 1,5 聚拢为 3 格 L 形，(1,4) 与 (6,3) 独立，第 3,5 行空着仍计 $n=6$！",
        ),
        (
            "C2C-03", "6 面红绿骰变式 · 8 禁对（重排为满 2×2 + L 形 + 单格）",
            "PPT3 红绿骰邻域 · 8禁对三块",
            6, [(0, 1), (0, 5), (1, 0), (1, 4), (2, 3), (3, 0), (3, 4), (4, 1)],
            "6×6红绿骰 · 8禁对 · 2×2⊔L⊔单", None,
            "同时掷红、绿六面骰 6 轮（各面恰现一次），禁止出现 8 组有序对：$(1,2),(1,6),(2,1),(2,5),(3,4),(4,1),(4,5),(5,2)$。重排行/列分块求 $R(C,x)$、配对数 $N_0$ 及六轮有序记录数。",
            "原矩阵看似散乱，按行 $(2,4,1,5,3,6)$、列 $(1,5,2,6,4,3)$ 重排后立刻露出三大标准积木！",
        ),
        (
            "C2C-04", "6 面红绿骰变式 · 8 禁对（增桥格 (1,5) 连通需式 6.2 拆解）",
            "PPT3 红绿骰邻域 · 8禁对桥接",
            6, [(0, 1), (0, 4), (1, 0), (1, 4), (2, 3), (3, 0), (3, 4), (5, 5)],
            "6×6红绿骰 · 8禁对 · 桥格(1,5)", (0, 4),
            "在 PPT3 红绿骰原题 7 组禁对基础上，额外禁止 $(1,5)$（共 8 禁对：$(1,2),(1,5),(2,1),(2,5),(3,4),(4,1),(4,5),(6,6)$）。重排行/列后识别桥接格并用式 (6.2) 拆解，求配对数 $N_0$ 与六轮有序记录数。",
            "新增 $(1,5)$ 同时与 $(1,2)$ 同行、与 $(2,5),(4,5)$ 同列，把原 $2\\times 2$ 块与 $(1,2)$ 焊在一起，必须先删桥格 $s=(1,5)$！",
        ),
        (
            "C2C-05", "6 面红绿骰变式 · 8 禁对（重排为满 2×3 块 + 2 单格）",
            "PPT3 红绿骰邻域 · 8禁对2×3",
            6, [(0, 2), (1, 0), (1, 3), (1, 4), (2, 5), (3, 0), (3, 3), (3, 4)],
            "6×6红绿骰 · 8禁对 · 满2×3⊔两单", None,
            "同时掷红、绿六面骰 6 轮（各面恰现一次），禁止出现 8 组有序对：$(1,3),(2,1),(2,4),(2,5),(3,6),(4,1),(4,4),(4,5)$。重排行/列分块求 $R(C,x)$、配对数 $N_0$ 与六轮有序记录数。",
            "红点 2,4 与绿点 1,4,5 聚成满 $2\\times 3$ 块 $(1+6x+6x^2)$，切勿把 $r_2$ 误写成 $2$（应为 $\\binom{2}{2}\\binom{3}{2}2!=6$）！",
        ),
        (
            "C2C-06", "4 面红绿骰 · 4×4 重排分块（5 禁对）",
            "红绿骰降维 · 4面骰5禁对",
            4, [(0, 2), (1, 0), (1, 3), (2, 1), (3, 0)],
            "4×4四面骰 · 5禁对 · L⊔两单", None,
            "同时掷红、绿两颗正四面体骰（面值 1–4）共 4 轮，两颗骰子均恰现 1 至 4 各一次。禁止出现有序对 $(1,3),(2,1),(2,4),(3,2),(4,1)$ 共 5 组。求合法配对数 $N_0$ 与 4 轮有序记录数 $4!\\cdot N_0$。",
            "4 面骰规模虽小但同样要区分「配对数 $N_0$」与「计 4 轮先后顺序 $4!\\cdot N_0$」双口径！",
        ),
        (
            "C2C-07", "5 面红绿骰 · 5×5 重排分块（6 禁对：2×2 + 2 单格）",
            "红绿骰中阶 · 5面骰6禁对",
            5, [(0, 2), (1, 0), (1, 4), (2, 1), (3, 0), (3, 4)],
            "5×5五面骰 · 6禁对 · 2×2⊔两单", None,
            "同时掷红、绿两颗五面骰（面值 1–5）共 5 轮，各自恰现 1 至 5 各一次。禁止出现 6 组有序对：$(1,3),(2,1),(2,5),(3,2),(4,1),(4,5)$。重排行/列求配对数 $N_0$ 与 5 轮有序记录数 $5!\\cdot N_0$。",
            "行 2,4 与列 1,5 合并成满 $2\\times 2$ 块，剩余 $(1,3),(3,2)$ 独立，第 5 行空着但总数仍按 5 阶计！",
        ),
        (
            "C2C-08", "5 面红绿骰 · 5×5 重排分块（7 禁对：满 2×2 + 3 格 L 形）",
            "红绿骰中阶 · 5面骰7禁对",
            5, [(0, 1), (0, 3), (1, 0), (1, 4), (2, 1), (3, 0), (3, 4)],
            "5×5五面骰 · 7禁对 · 2×2⊔L形", None,
            "同时掷红、绿两颗五面骰 5 轮（各面恰现一次），禁止出现 7 组有序对：$(1,2),(1,4),(2,1),(2,5),(3,2),(4,1),(4,5)$。重排行/列拆成满 $2\\times 2$ 与 3 格 L 形两独立块，求配对数 $N_0$ 与 5 轮有序记录数。",
            "5 阶容斥配 7 禁对，$R=(1+4x+2x^2)(1+3x+x^2)$；记住第 5 行与第 3 列全无禁对也不可省去！",
        ),
    ]

    for (pid, title, sref, n, cells, ptag, piv, stmt, pitfall) in c2c_defs:
        rl = [str(i + 1) for i in range(n)]
        specs.append(BoardSpec(
            pid=pid, subfamily=sub_c, title=title, source_ref=sref,
            m=n, n=n, cells=cells, row_labels=rl, col_labels=rl,
            params_tag=ptag, mode="block", pivot_override=piv, is_dice=True,
            statement_html=stmt, extra_pitfall=pitfall,
        ))

    # =========================================================================
    # C2D · 矩形 m×n 空位 + 教材 3.10 原料禁配 + 命中多项式 H(t) 专练（10 题）
    # =========================================================================
    sub_d = "C2D · 矩形空位、原料禁配与命中分布"

    # --- 矩形 m 人选 n 位 (4 题: C2D-01 .. C2D-04) ---
    specs.extend([
        BoardSpec(
            pid="C2D-01", subfamily=sub_d,
            title="矩形棋盘 3×4 · 三人选四班次（允许 1 空位）",
            source_ref="矩形单射容斥 · (m,n)=(3,4)",
            m=3, n=4, cells=[(0, 0), (0, 1), (1, 1), (1, 2), (2, 3)],
            row_labels=["A", "B", "C"], col_labels=R4,
            params_tag="3×4矩形 · 1空位 · P(4-k,3-k)",
            mode="block",
            statement_html="A、B、C 三人各选 1–4 号中的一个不同班次（允许 1 个班次空着）。已知 A 禁 1、2 号，B 禁 2、3 号，C 禁 4 号（共 5 禁格）。用矩形单射容斥公式求合法分配数 $N_0$ 及命中分布 $H(t)$。",
            extra_pitfall="人数 $m=3<n=4$ 时绝对不能套 $(3-k)!$，必须换成单射数 $P(4-k,3-k)=24,6,2,1$！",
        ),
        BoardSpec(
            pid="C2D-02", subfamily=sub_d,
            title="矩形棋盘 3×5 · B9 原题：三人选五班次（允许 2 空位）",
            source_ref="B9 原题 · (m,n)=(3,5)",
            m=3, n=5, cells=[(0, 0), (0, 1), (1, 1), (2, 3)],
            row_labels=["A", "B", "C"], col_labels=R5,
            params_tag="3×5矩形 · B9原题 · N₀=23",
            mode="block",
            statement_html="A、B、C 三人各选 1–5 号中的一个不同班次，允许 2 个班次空着。A 禁 1、2 号，B 禁 2 号，C 禁 4 号（共 4 禁格）。求棋盘多项式 $R(C,x)$、合法分配数 $N_0$ 及命中分布 $H(t)$。",
            extra_pitfall="固定 $k$ 个禁格后剩 $3-k$ 人选 $5-k$ 班次，对应 $P(5,3)=60,P(4,2)=12,P(3,1)=3,P(2,0)=1$，与 B9 答案 23 完全一致！",
        ),
        BoardSpec(
            pid="C2D-03", subfamily=sub_d,
            title="矩形棋盘 4×5 · 四任务配五机位（1 空位 + 桥接拆解）",
            source_ref="矩形单射容斥 · (m,n)=(4,5)",
            m=4, n=5, cells=[(0, 0), (0, 1), (1, 0), (1, 1), (2, 1), (2, 2), (3, 4)],
            row_labels=["T₁", "T₂", "T₃", "T₄"], col_labels=R5,
            params_tag="4×5矩形 · 7禁格桥接 · P(5-k,4-k)",
            mode="block", pivot_override=(2, 1),
            statement_html="四项任务 $T_1,T_2,T_3,T_4$ 各分配到 1–5 号中的一台不同机器（1 台机器空闲）。禁配为 $T_1,T_2$ 均禁 1、2 号，$T_3$ 禁 2、3 号，$T_4$ 禁 5 号（共 7 禁格）。先分块再拆桥格求 $N_0$ 与命中分布。",
            extra_pitfall="第 4 列虽无禁格但属于 5 台可选机器之一，单射系数依次为 $P(5,4)=120,24,6,2,1$！",
        ),
        BoardSpec(
            pid="C2D-04", subfamily=sub_d,
            title="矩形棋盘 4×6 · 四班组配六场地（2 空位 + 满 2×3 块）",
            source_ref="矩形单射容斥 · (m,n)=(4,6)",
            m=4, n=6, cells=[(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (2, 3), (2, 4), (3, 4)],
            row_labels=["甲", "乙", "丙", "丁"], col_labels=R6,
            params_tag="4×6矩形 · 2×3⊔L形 · P(6-k,4-k)",
            mode="block",
            statement_html="甲、乙、丙、丁四个班组各选 1–6 号中的一个不同场地（允许 2 个场地空着）。甲、乙均禁 1、2、3 号，丙禁 4、5 号，丁禁 5 号（共 9 禁格）。求 $R(C,x)$、合法分配数 $N_0$ 与命中分布。",
            extra_pitfall="总样本空间是 $P(6,4)=360$（不是 $4!=24$ 也不是 $6!=720$），每层乘 $P(6-k,4-k)=360,60,12,3,1$！",
        ),
    ])

    # --- 教材 3.10 原料-产品禁配 (4 题: C2D-05 .. C2D-08) ---
    specs.extend([
        BoardSpec(
            pid="C2D-05", subfamily=sub_d,
            title="教材 3.10 原题（B8a）· 三种材料配三种产品",
            source_ref="教材第4版 p.162 习题3.10 (B8a 原题)",
            m=3, n=3, cells=[(0, 1), (0, 2), (1, 1), (2, 0)],
            row_labels=["I", "II", "III"], col_labels=["A", "B", "C"],
            params_tag="教材3.10原题 · 3×3 · N₀=1",
            mode="block",
            statement_html="用 A、B、C 三种材料分别做产品 I、II、III 的原料，每种材料只供一种产品。已知 I 禁用 B、C，II 禁用 B，III 禁用 A。用棋盘多项式求合法安排数 $N_0$，并附直接推理交叉验算。",
            extra_pitfall="与 B8a 口径完全一致：直观推得唯一解 I→A, II→C, III→B，棋盘法算出 $6-8+4-1=1$ 完美印证！",
        ),
        BoardSpec(
            pid="C2D-06", subfamily=sub_d,
            title="教材 3.10 变式 1（B8a 共列反例）· III 改禁 B 致无解",
            source_ref="教材 3.10 变式 · B8a 变式1",
            m=3, n=3, cells=[(0, 1), (0, 2), (1, 1), (2, 1)],
            row_labels=["I", "II", "III"], col_labels=["A", "B", "C"],
            params_tag="教材3.10共列反例 · 3×3 · N₀=0",
            mode="surgery", pivot_override=(0, 1),
            statement_html="把教材习题 3.10 中的「III 禁用 A」改为「III 禁用 B」（即 I 禁 B、C，II 禁 B，III 禁 B）。说明为何不能再分块相乘，用式 (6.2) 求 $R(C,x)$ 并验证 $N_0=0$。",
            extra_pitfall="直观解释：I 只能用 A，剩 B、C 但 II、III 均禁 B 导致抢 C 无解；棋盘式 $6-8+2=0$ 精准捕捉！",
        ),
        BoardSpec(
            pid="C2D-07", subfamily=sub_d,
            title="教材 3.10 扩容变式 2 · 四产品配四材料（分块相乘）",
            source_ref="教材 3.10 邻域 · 4×4原料禁配",
            m=4, n=4, cells=[(0, 1), (0, 2), (1, 1), (1, 2), (2, 0), (2, 3), (3, 3)],
            row_labels=["I", "II", "III", "IV"], col_labels=["A", "B", "C", "D"],
            params_tag="4产品×4材料 · 满2×2⊔L形 · 7禁格",
            mode="block",
            statement_html="用 A、B、C、D 四种材料分别生产产品 I、II、III、IV（一一对应）。已知 I、II 均禁用 B、C；III 禁用 A、D；IV 禁用 D（共 7 禁格）。重排列序后按式 (6.4) 分块求 $R(C,x)$、$N_0$ 与命中分布。",
            extra_pitfall="重排列序为 B,C,A,D 后立刻分成 $\\{\\text{I,II}\\}\\times\\{\\text{B,C}\\}$ 满 $2\\times 2$ 与 $\\{\\text{III,IV}\\}\\times\\{\\text{A,D}\\}$ 的 3 格 L 形！",
        ),
        BoardSpec(
            pid="C2D-08", subfamily=sub_d,
            title="教材 3.10 扩容变式 3 · 四原料配五仓库（矩形空仓 + 桥接）",
            source_ref="教材 3.10 邻域 · 4×5仓库禁配",
            m=4, n=5, cells=[(0, 0), (0, 1), (1, 1), (1, 2), (2, 2), (2, 3), (3, 1), (3, 4)],
            row_labels=["I", "II", "III", "IV"], col_labels=["A", "B", "C", "D", "E"],
            params_tag="4原料×5仓库 · 8禁格桥接 · 单射",
            mode="surgery", pivot_override=(3, 1),
            statement_html="四种原料 I、II、III、IV 分别存入 A、B、C、D、E 五个仓库中的不同仓库（允许 1 仓空置）。禁存条件：I 禁 A、B；II 禁 B、C；III 禁 C、D；IV 禁 B、E（共 8 禁格）。用式 (6.2) 拆桥格并代入矩形单射容斥求 $N_0$。",
            extra_pitfall="选桥格 $s=(\\text{IV},B)$ 立刻把 $C-s$ 拆成 6 格阶梯链与独立单格 $(\\text{IV},E)$，再配 $P(5-k,4-k)$！",
        ),
    ])

    # --- 命中多项式 H(t) 全分布专练 (2 题: C2D-09 .. C2D-10) ---
    specs.extend([
        BoardSpec(
            pid="C2D-09", subfamily=sub_d,
            title="命中多项式 H(t) 专练（n=4，B11a 原题：5 格阶梯全分布）",
            source_ref="B11a 原题 · 命中多项式 H(t)",
            m=4, n=4, cells=[(0, 0), (0, 1), (1, 1), (1, 2), (2, 2)],
            row_labels=R4, col_labels=R4,
            params_tag="n=4 · 命中多项式H(t) · h=(5,9,9,1,0)",
            mode="surgery", pivot_override=(1, 1), is_hit_focus=True, ask_h1=True,
            statement_html="4 人分配到 4 个编号位置，所有分配均允许，其中 $(1,1),(1,2),(2,2),(2,3),(3,3)$ 五格为「标记格」（落入一标记格记一次命中）。求命中多项式 $H(t)=\\sum S_k(t-1)^k$ 及恰好命中 $0,1,2,3,4$ 格的完整分布，并验算 $H(1)=4!$。",
            extra_pitfall="展开 $H(t)$ 时切记 $(t-1)^k$ 的二项式交替符号；$H(0)=h_0=5$ 即普通全避开禁位答案，$H(1)=24$ 必验！",
        ),
        BoardSpec(
            pid="C2D-10", subfamily=sub_d,
            title="命中多项式 H(t) 专练（n=5 · 满 2×2 + 3 格 L 形全分布）",
            source_ref="命中多项式 H(t) · n=5 高阶全分布",
            m=5, n=5, cells=[(0, 0), (0, 1), (1, 0), (1, 1), (2, 2), (2, 3), (3, 3)],
            row_labels=R5, col_labels=R5,
            params_tag="n=5 · 命中多项式H(t) · 7标记格",
            mode="block", is_hit_focus=True, ask_h1=True,
            statement_html="5 人分配到 5 个编号位置，标记格由满 $2\\times 2$ 块 $\\{1,2\\}\\times\\{1,2\\}$ 与 3 格 L 形 $\\{(3,3),(3,4),(4,4)\\}$ 组成（共 7 个标记格，第 5 行、第 5 列无标记）。求完整命中多项式 $H(t)$ 与 $h_0,h_1,h_2,h_3,h_4,h_5$，并验证 $\\sum h_j=5!=120$。",
            extra_pitfall="最多只能同时放 4 枚互不同行同列的车（$r_5=0$），故 $h_5=0$；可用高位反扣 $h_4=S_4,\\;h_3=S_3-4h_4$ 双重核验！",
        ),
    ])

    return specs


def generate_problems() -> list[dict]:
    """Generate all 54 verified C2 single-page problems."""
    specs = _build_all_specs()
    problems: list[dict] = []
    seen_ids: set[str] = set()

    for spec in specs:
        assert spec.pid not in seen_ids, f"Duplicate problem id: {spec.pid}"
        seen_ids.add(spec.pid)
        answer_short, visual_svg, visual_caption, steps_html, check_html = _build_steps_and_check(spec)
        problems.append({
            "id": spec.pid,
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": spec.subfamily,
            "layout": "single",
            "params_tag": spec.params_tag,
            "title": spec.title,
            "source_ref": spec.source_ref,
            "answer_short": answer_short,
            "statement_html": spec.statement_html,
            "visual_svg": visual_svg,
            "visual_caption": visual_caption,
            "steps_html": steps_html,
            "check_html": check_html,
        })

    assert len(problems) == 54, f"Expected 54 C2 problems, got {len(problems)}"
    return problems


if __name__ == "__main__":
    probs = generate_problems()
    required_keys = {
        "id", "module", "module_title", "subfamily", "layout", "params_tag",
        "title", "source_ref", "answer_short", "statement_html",
        "visual_svg", "visual_caption", "steps_html", "check_html",
    }
    by_sub: dict[str, int] = {}
    for p in probs:
        assert set(p.keys()) == required_keys, f"Key mismatch in {p['id']}: {set(p.keys()) ^ required_keys}"
        assert p["module"] == "C2"
        assert p["layout"] == "single"
        assert p["visual_svg"].startswith("<svg ") and p["visual_svg"].endswith("</svg>")
        ET.fromstring(p["visual_svg"])
        assert '<ol class="step-list">' in p["steps_html"]
        by_sub[p["subfamily"]] = by_sub.get(p["subfamily"], 0) + 1

    print(f"C2 verified: {len(probs)} problems (100% brute-force permutations & SVG XML checked)")
    for k, v in by_sub.items():
        print(f"  - {k}: {v}")
    # Print a quick spot-check of iconic answers
    spot = {p["id"]: p["answer_short"] for p in probs}
    for pid in ("C2A-01", "C2A-02", "C2A-03", "C2A-06", "C2A-09", "C2B-01", "C2B-02", "C2C-01", "C2D-02", "C2D-05", "C2D-06", "C2D-09"):
        print(f"  [{pid}] {spot[pid]}")
