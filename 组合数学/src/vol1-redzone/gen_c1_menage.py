#!/usr/bin/env python3
"""C1 · 夫妻围坐 Ménage 与环形禁区全笛卡尔积（38 题，全部 layout='single'）.

所有数值由 Python 精确计算，并在 n = 2, 3, 4 上使用 itertools.permutations
暴力穷举对全部 6 类口径（C1A–C1F）执行 assert 交叉验证。
"""

from __future__ import annotations

import itertools
import math
from typing import Any

MODULE = "C1"
MODULE_TITLE = "C1 · 夫妻围坐 Ménage 与环形禁区全笛卡尔积"


# ==================== Exact Combinatorial Engine ====================

def comb(n: int, k: int) -> int:
    return math.comb(n, k) if 0 <= k <= n else 0


def fact(n: int) -> int:
    return math.factorial(n)


def r_path(m: int, k: int) -> int:
    """m 格链（相邻格同行或同列）上放 k 个互不攻击车的方案数 r_k(P_m) = C(m-k+1, k)."""
    if k == 0:
        return 1
    if m <= 0 or k < 0 or k > (m + 1) // 2:
        return 0
    return comb(m - k + 1, k)


def r_cycle_2n(n: int, k: int) -> int:
    """2n 格偶环 C_{2n} 的棋盘多项式系数 r_k(C_{2n}) = (2n / (2n-k)) * C(2n-k, k)."""
    if k == 0:
        return 1
    if k < 0 or k > n:
        return 0
    val = (2 * n) * comb(2 * n - k, k) // (2 * n - k)
    # 同步核对式 (6.2)/(6.3) 断环公式：R(C_{2n}) = R(P_{2n-1}) + x R(P_{2n-3})
    split_val = r_path(2 * n - 1, k) + r_path(2 * n - 3, k - 1)
    assert val == split_val, f"Cycle split mismatch at n={n}, k={k}: {val} != {split_val}"
    return val


def menage_U(n: int) -> int:
    """Ménage 数 U_n = sum_{k=0}^n (-1)^k r_k(C_{2n}) (n-k)!."""
    return sum(((-1) ** k) * r_cycle_2n(n, k) * fact(n - k) for k in range(n + 1))


def menage_hit(n: int, t: int) -> int:
    """女士已固定时，恰好 t 对夫妻相邻的男士排法数 h_t = sum_{k=t}^n (-1)^{k-t} C(k,t) r_k (n-k)!."""
    return sum(
        ((-1) ** (k - t)) * comb(k, t) * r_cycle_2n(n, k) * fact(n - k)
        for k in range(t, n + 1)
    )


def derangement_D(n: int) -> int:
    """经典错排数 D_n = sum_{k=0}^n (-1)^k C(n,k) (n-k)!."""
    return sum(((-1) ** k) * comb(n, k) * fact(n - k) for k in range(n + 1))


def c1a_ans(n: int) -> int:
    """男女交替·无编号圆桌（仅去旋转）: (n-1)! U_n."""
    return fact(n - 1) * menage_U(n)


def c1b_ans(n: int) -> int:
    """男女交替·编号座椅: 2 * n! * U_n."""
    return 2 * fact(n) * menage_U(n)


def c1c_ans(n: int) -> int:
    """不要求男女交替·无编号圆桌: sum_{k=0}^n (-1)^k C(n,k) 2^k (2n-k-1)!."""
    return sum(((-1) ** k) * comb(n, k) * (2 ** k) * fact(2 * n - k - 1) for k in range(n + 1))


def c1d_ans(n: int) -> int:
    """不要求男女交替·编号座椅圆桌: 2n * sum_{k=0}^n (-1)^k C(n,k) 2^k (2n-k-1)!."""
    return (2 * n) * c1c_ans(n)


def c1e_ans(n: int) -> int:
    """不要求男女交替·直线排成一排: sum_{k=0}^n (-1)^k C(n,k) 2^k (2n-k)!."""
    return sum(((-1) ** k) * comb(n, k) * (2 ** k) * fact(2 * n - k) for k in range(n + 1))


def c1f_exact_t_ans(n: int, t: int) -> int:
    """男女交替·无编号圆桌·恰好 t 对夫妻相邻: (n-1)! h_t."""
    return fact(n - 1) * menage_hit(n, t)


def c1f_oneside_ans(n: int) -> int:
    """男女交替·无编号圆桌·仅禁止丈夫在妻子顺时针一侧: (n-1)! D_n."""
    return fact(n - 1) * derangement_D(n)


def verify_all_formulas() -> None:
    """在 n = 2, 3, 4 上使用 itertools.permutations 暴力穷举校验全部 6 类口径公式."""
    for n in (2, 3, 4):
        # 人员编号: 女士 0..n-1, 丈夫 n..2n-1, 夫妻 i 为 (i, i+n)
        # 1) 无编号圆桌（仅去旋转）：固定 W_1 (0) 在位置 0，全排列余下 2n-1 人
        bf_c1a = 0
        bf_c1c = 0
        bf_t1 = 0
        bf_t2 = 0
        bf_oneside = 0
        for tail in itertools.permutations(range(1, 2 * n)):
            arr = (0,) + tail
            adj = 0
            for idx in range(2 * n):
                a, b = arr[idx], arr[(idx + 1) % (2 * n)]
                if abs(a - b) == n:
                    adj += 1
            if adj == 0:
                bf_c1c += 1
            # 男女交替：女士在所有偶数位 0,2,...,2n-2
            if all(arr[i] < n for i in range(0, 2 * n, 2)):
                if adj == 0:
                    bf_c1a += 1
                if adj == 1:
                    bf_t1 += 1
                if adj == 2:
                    bf_t2 += 1
                # 单侧禁邻：丈夫 i+n 不能紧挨在妻子 i 的顺时针一侧（位置 pos(W)+1）
                if all(arr[(i + 1) % (2 * n)] != arr[i] + n for i in range(0, 2 * n, 2)):
                    bf_oneside += 1

        assert bf_c1a == c1a_ans(n), f"C1A fail n={n}: {bf_c1a} != {c1a_ans(n)}"
        assert bf_c1c == c1c_ans(n), f"C1C fail n={n}: {bf_c1c} != {c1c_ans(n)}"
        assert bf_t1 == c1f_exact_t_ans(n, 1), f"C1F(t=1) fail n={n}: {bf_t1} != {c1f_exact_t_ans(n, 1)}"
        assert bf_t2 == c1f_exact_t_ans(n, 2), f"C1F(t=2) fail n={n}: {bf_t2} != {c1f_exact_t_ans(n, 2)}"
        assert bf_oneside == c1f_oneside_ans(n), f"C1F(1side) fail n={n}: {bf_oneside} != {c1f_oneside_ans(n)}"

        # 2) 编号圆桌 & 直线排成一排：对全部 (2n)! 排列穷举
        bf_c1b = 0
        bf_c1d = 0
        bf_c1e = 0
        for arr in itertools.permutations(range(2 * n)):
            adj_circ = sum(1 for i in range(2 * n) if abs(arr[i] - arr[(i + 1) % (2 * n)]) == n)
            if adj_circ == 0:
                bf_c1d += 1
                even_w = all(arr[i] < n for i in range(0, 2 * n, 2))
                odd_w = all(arr[i] < n for i in range(1, 2 * n, 2))
                if even_w or odd_w:
                    bf_c1b += 1
            adj_line = sum(1 for i in range(2 * n - 1) if abs(arr[i] - arr[i + 1]) == n)
            if adj_line == 0:
                bf_c1e += 1

        assert bf_c1b == c1b_ans(n), f"C1B fail n={n}: {bf_c1b} != {c1b_ans(n)}"
        assert bf_c1d == c1d_ans(n), f"C1D fail n={n}: {bf_c1d} != {c1d_ans(n)}"
        assert bf_c1e == c1e_ans(n), f"C1E fail n={n}: {bf_c1e} != {c1e_ans(n)}"

    # 额外复核 n = 3..8 的 Ménage 递推与命中分布和 sum_t h_t = n!
    for n in range(3, 9):
        hits = [menage_hit(n, t) for t in range(n + 1)]
        assert sum(hits) == fact(n), f"Hit sum mismatch n={n}: {sum(hits)} != {fact(n)}"
        assert hits[0] == menage_U(n)
        if n >= 4:
            lhs = (n - 2) * menage_U(n)
            rhs = n * (n - 2) * menage_U(n - 1) + n * menage_U(n - 2) + 4 * ((-1) ** (n + 1))
            assert lhs == rhs, f"Menage recurrence mismatch n={n}: {lhs} != {rhs}"
        assert c1e_ans(n) > c1d_ans(n), f"Line must exceed numbered circle for n={n}"


# ==================== Formatting Helpers ====================

def fmt(v: int) -> str:
    """文本/表格千位分隔格式."""
    return f"{v:,}"


def mfmt(v: int) -> str:
    """KaTeX 数学模式千位分隔格式（逗号用 {,} 防止额外间距）."""
    return f"{v:,}".replace(",", "{,}")


def fmt_poly(coeffs: list[int]) -> str:
    """将系数列表 [r_0, r_1, ..., r_n] 格式化为 LaTeX 多项式."""
    terms: list[str] = []
    for k, c in enumerate(coeffs):
        if c == 0:
            continue
        if k == 0:
            terms.append(mfmt(c))
        elif k == 1:
            terms.append("x" if c == 1 else f"{mfmt(c)}x")
        else:
            terms.append(f"x^{k}" if c == 1 else f"{mfmt(c)}x^{k}")
    return " + ".join(terms) if terms else "0"


def signed_series(items: list[tuple[int, str]], *, per_line: int = 0) -> str:
    """将 [(sign, expr), ...] 拼成带正负号的 LaTeX 逐项展开；超过 per_line 项时自动换行对齐."""
    if per_line <= 0 or len(items) <= per_line:
        out: list[str] = []
        for idx, (sgn, expr) in enumerate(items):
            if idx == 0:
                out.append(expr if sgn >= 0 else f"-{expr}")
            else:
                out.append(f" + {expr}" if sgn >= 0 else f" - {expr}")
        return "".join(out)
    lines: list[str] = []
    for start in range(0, len(items), per_line):
        chunk = items[start : start + per_line]
        seg: list[str] = []
        for offset, (sgn, expr) in enumerate(chunk):
            gidx = start + offset
            if gidx == 0:
                seg.append(expr if sgn >= 0 else f"-{expr}")
            else:
                seg.append(f" + {expr}" if sgn >= 0 else f" - {expr}")
        lines.append("&" + "".join(seg))
    return "\\begin{aligned}" + " \\\\ ".join(lines) + "\\end{aligned}"


# ==================== SVG Diagram Builders ====================

def _svg_round_table(
    n: int,
    cx: float,
    cy: float,
    radius: float,
    *,
    numbered: bool = False,
    one_sided: bool = False,
    highlight_hit: int = 0,
    caption_top: str = "",
) -> str:
    """绘制左侧圆桌（男女交替：W_1..W_n 与空位 g_1..g_n）."""
    parts: list[str] = []
    if caption_top:
        parts.append(
            f'<text x="{cx:.1f}" y="14" text-anchor="middle" font-size="10.5" '
            f'font-weight="700" fill="#7f1030">{caption_top}</text>'
        )
    # 桌面圆
    parts.append(
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{radius:.1f}" '
        f'fill="#fff8f9" stroke="#9f1239" stroke-width="1.4"/>'
    )
    inner_r = max(14.0, radius * 0.44)
    parts.append(
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{inner_r:.1f}" '
        f'fill="#ffffff" stroke="#fecdd3" stroke-width="0.9" stroke-dasharray="3,2"/>'
    )
    center_lbl = f"2n={2*n} 席" if numbered else f"n={n} 对"
    parts.append(
        f'<text x="{cx:.1f}" y="{cy + 3.5:.1f}" text-anchor="middle" '
        f'font-size="9.5" font-weight="700" fill="#9f1239">{center_lbl}</text>'
    )

    total_seats = 2 * n
    node_r = 9.8 if n <= 5 else (8.4 if n == 6 else (7.6 if n == 7 else 6.8))
    font_s = 8.4 if n <= 5 else (7.4 if n == 6 else (6.7 if n == 7 else 6.1))
    seat_r = radius + node_r + 3.0

    coords: list[tuple[float, float]] = []
    for s in range(total_seats):
        angle = -math.pi / 2 + 2 * math.pi * s / total_seats
        x = cx + seat_r * math.cos(angle)
        y = cy + seat_r * math.sin(angle)
        coords.append((x, y))

    # 标注 H_1 的禁坐弧线（或单侧禁邻）
    x_w1, y_w1 = coords[0]
    x_g1, y_g1 = coords[1]
    x_gn, y_gn = coords[-1]
    # W1 -> g1 禁边
    parts.append(
        f'<line x1="{x_w1:.1f}" y1="{y_w1:.1f}" x2="{x_g1:.1f}" y2="{y_g1:.1f}" '
        f'stroke="#be123c" stroke-width="2.2" stroke-dasharray="2.5,1.5"/>'
    )
    if not one_sided:
        parts.append(
            f'<line x1="{x_w1:.1f}" y1="{y_w1:.1f}" x2="{x_gn:.1f}" y2="{y_gn:.1f}" '
            f'stroke="#be123c" stroke-width="2.2" stroke-dasharray="2.5,1.5"/>'
        )
    else:
        # 逆时针侧允许：用绿色细实线提示
        parts.append(
            f'<line x1="{x_w1:.1f}" y1="{y_w1:.1f}" x2="{x_gn:.1f}" y2="{y_gn:.1f}" '
            f'stroke="#0f766e" stroke-width="1.6"/>'
        )

    # 若恰好命中 t=1/2，标绿弧提示命中夫妻
    for h_idx in range(highlight_hit):
        wi = 2 * h_idx
        gi = (2 * h_idx + 1) % total_seats
        xa, ya = coords[wi]
        xb, yb = coords[gi]
        parts.append(
            f'<line x1="{xa:.1f}" y1="{ya:.1f}" x2="{xb:.1f}" y2="{yb:.1f}" '
            f'stroke="#0f766e" stroke-width="2.6"/>'
        )

    for s in range(total_seats):
        x, y = coords[s]
        is_w = (s % 2 == 0)
        idx_num = s // 2 + 1
        if is_w:
            is_anchor = (s == 0 and not numbered)
            fill = "#9f1239" if is_anchor else "#be123c"
            stroke = "#4c0519" if is_anchor else "#9f1239"
            lbl = f"W{idx_num}"
            parts.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{node_r:.1f}" '
                f'fill="{fill}" stroke="{stroke}" stroke-width="1.1"/>'
            )
            parts.append(
                f'<text x="{x:.1f}" y="{y + font_s * 0.36:.1f}" text-anchor="middle" '
                f'font-size="{font_s:.1f}" font-weight="700" fill="#ffffff">{lbl}</text>'
            )
        else:
            is_forb_h1 = (s == 1) or (s == total_seats - 1 and not one_sided)
            fill = "#ffe4e6" if is_forb_h1 else "#f8fafc"
            stroke = "#be123c" if is_forb_h1 else "#64748b"
            lbl = f"g{idx_num}"
            parts.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{node_r:.1f}" '
                f'fill="{fill}" stroke="{stroke}" stroke-width="1.1" stroke-dasharray="2.5,1.5"/>'
            )
            parts.append(
                f'<text x="{x:.1f}" y="{y + font_s * 0.36:.1f}" text-anchor="middle" '
                f'font-size="{font_s:.1f}" font-weight="700" fill="#1e293b">{lbl}</text>'
            )
        if numbered:
            # 在外侧标座椅编号 1..2n
            angle = -math.pi / 2 + 2 * math.pi * s / total_seats
            nx = cx + (seat_r + node_r + 6.0) * math.cos(angle)
            ny = cy + (seat_r + node_r + 6.0) * math.sin(angle)
            parts.append(
                f'<text x="{nx:.1f}" y="{ny + 2.5:.1f}" text-anchor="middle" '
                f'font-size="6.8" font-weight="700" fill="#475569">#{s+1}</text>'
            )
    return "\n".join(parts)


def _svg_board_c2n(
    n: int,
    x0: float,
    y0: float,
    board_px: float,
    *,
    one_sided: bool = False,
    mark_break: bool = True,
    highlight_hits: int = 0,
    title: str = "",
) -> str:
    """绘制 n x n 环形禁格棋盘 C_{2n}（或单侧主对角线棋盘）."""
    parts: list[str] = []
    cell = board_px / n
    if title:
        parts.append(
            f'<text x="{x0 + board_px / 2:.1f}" y="14" text-anchor="middle" '
            f'font-size="10.5" font-weight="700" fill="#7f1030">{title}</text>'
        )

    # 列标 g1..gn 与行标 H1..Hn
    lbl_fs = 8.4 if n <= 5 else (7.6 if n <= 6 else 6.8)
    for j in range(n):
        cx = x0 + (j + 0.5) * cell
        parts.append(
            f'<text x="{cx:.1f}" y="{y0 - 4:.1f}" text-anchor="middle" '
            f'font-size="{lbl_fs:.1f}" font-weight="700" fill="#334155">g{j+1}</text>'
        )
    for i in range(n):
        cy = y0 + (i + 0.5) * cell + lbl_fs * 0.35
        parts.append(
            f'<text x="{x0 - 5:.1f}" y="{cy:.1f}" text-anchor="end" '
            f'font-size="{lbl_fs:.1f}" font-weight="700" fill="#334155">H{i+1}</text>'
        )

    # 绘制网格与禁格
    for i in range(n):
        for j in range(n):
            rx = x0 + j * cell
            ry = y0 + i * cell
            is_diag = (i == j)
            is_prev = (j == (i - 1) % n)
            is_forb = is_diag if one_sided else (is_diag or is_prev)
            is_s = mark_break and (not one_sided) and (i == 0 and j == 0)
            is_hit = (highlight_hits > 0) and is_diag and (i < highlight_hits)

            if is_hit:
                fill = "#0f766e"
                stroke = "#115e59"
            elif is_s:
                fill = "#be123c"
                stroke = "#7f1030"
            elif is_forb:
                fill = "#fecdd3"
                stroke = "#9f1239"
            else:
                fill = "#ffffff"
                stroke = "#cbd5e1"

            parts.append(
                f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{cell:.1f}" height="{cell:.1f}" '
                f'fill="{fill}" stroke="{stroke}" stroke-width="{1.1 if is_forb else 0.65}"/>'
            )
            if is_hit:
                parts.append(
                    f'<text x="{rx + cell/2:.1f}" y="{ry + cell/2 + lbl_fs*0.36:.1f}" '
                    f'text-anchor="middle" font-size="{lbl_fs:.1f}" font-weight="800" fill="#ffffff">★</text>'
                )
            elif is_s:
                parts.append(
                    f'<text x="{rx + cell/2:.1f}" y="{ry + cell/2 + lbl_fs*0.36:.1f}" '
                    f'text-anchor="middle" font-size="{lbl_fs:.1f}" font-weight="800" fill="#ffffff">s</text>'
                )
            elif is_forb:
                parts.append(
                    f'<text x="{rx + cell/2:.1f}" y="{ry + cell/2 + lbl_fs*0.35:.1f}" '
                    f'text-anchor="middle" font-size="{lbl_fs*0.95:.1f}" font-weight="700" fill="#9f1239">×</text>'
                )
    return "\n".join(parts)


def svg_menage_pair(
    n: int,
    *,
    numbered: bool = False,
    one_sided: bool = False,
    highlight_hit: int = 0,
) -> str:
    """生成 C1A / C1B / C1F 双联图：左侧圆桌 + 右侧禁格棋盘 + 右侧拆解摘要."""
    left_title = (
        f"编号圆桌（2 种奇偶席 × n! 女士）"
        if numbered
        else (
            f"单侧禁邻（仅禁顺时针邻位）"
            if one_sided
            else (
                f"圆桌男女交替（恰 {highlight_hit} 对相邻）"
                if highlight_hit > 0
                else f"无编号圆桌（固定 W1 消旋转）"
            )
        )
    )
    board_title = (
        f"{n}×{n} 主对角禁格（n={n} 格互不冲突）"
        if one_sided
        else f"{n}×{n} 环形禁格棋盘 C_{2*n}（共 {2*n} 禁格）"
    )
    radius = 32.0 if not numbered else 27.5
    table_svg = _svg_round_table(
        n,
        cx=118.0,
        cy=80.0,
        radius=radius,
        numbered=numbered,
        one_sided=one_sided,
        highlight_hit=highlight_hit,
        caption_top=left_title,
    )
    board_px = 104.0
    board_svg = _svg_board_c2n(
        n,
        x0=286.0,
        y0=30.0,
        board_px=board_px,
        one_sided=one_sided,
        mark_break=(not one_sided and highlight_hit == 0),
        highlight_hits=highlight_hit,
        title=board_title,
    )

    # 中间映射箭头
    arrow = (
        '<line x1="210" y1="80" x2="246" y2="80" stroke="#9f1239" stroke-width="1.6"/>'
        '<polygon points="246,76 254,80 246,84" fill="#9f1239"/>'
        '<text x="230" y="72" text-anchor="middle" font-size="8" font-weight="700" fill="#9f1239">建禁格</text>'
    )

    # 右侧结构说明卡片
    rx = 414
    if one_sided:
        r_lines = [
            f"单侧禁格：每行每列仅 1 格",
            f"n={n} 个禁格完全独立",
            f"式 (6.4) 分块乘积：",
            f"R(C, x) = (1 + x)^{n}",
            f"退化为经典错排 D_{n} = {fmt(derangement_D(n))}",
            f"总排法 = ({n-1})! · D_{n}",
        ]
    elif highlight_hit > 0:
        hits = [menage_hit(n, t) for t in range(n + 1)]
        dist_str = ", ".join(f"h{t}={hits[t]}" for t in range(min(n + 1, 5)))
        if n >= 5:
            dist_str += ", ..."
        r_lines = [
            f"环形禁区 C_{2*n}（r_1={2*n}）",
            f"命中反演公式（恰命中 t={highlight_hit}）：",
            f"h_{highlight_hit} = Σ (-1)^(k-{highlight_hit}) C(k,{highlight_hit}) r_k ({n}-k)!",
            f"h_{highlight_hit} = {fmt(menage_hit(n, highlight_hit))}（固定女士后）",
            f"分布：{dist_str}",
            f"验算：Σ h_t = {n}! = {fmt(fact(n))}",
        ]
    else:
        r_lines = [
            f"选格 s=(H1,g1) 断环（式 6.2/6.3）：",
            f"• 删 s → 剩余 {2*n-1} 格链 P_{2*n-1}",
            f"• 选 s → 删同行列 2 邻格 → 链 P_{2*n-3}",
            f"R(C_{2*n}, x) = R(P_{2*n-1}) + x R(P_{2*n-3})",
            f"U_{n} = {fmt(menage_U(n))}",
            (
                f"编号座椅：2 × {n}! × U_{n}"
                if numbered
                else f"无编号圆桌：({n-1})! × U_{n}"
            ),
        ]

    box_parts = [
        f'<rect x="{rx}" y="22" width="254" height="114" rx="6" fill="#fff8f9" stroke="#fecdd3" stroke-width="1"/>',
        f'<rect x="{rx}" y="22" width="254" height="20" rx="6" fill="#ffe4e6"/>',
        f'<text x="{rx+10}" y="35.5" font-size="9.2" font-weight="800" fill="#7f1030">核心结构与公式骨架</text>',
    ]
    for idx, line in enumerate(r_lines):
        ly = 56 + idx * 13.5
        weight = "700" if idx >= 4 else "600"
        col = "#9f1239" if idx == 4 else "#1e293b"
        box_parts.append(
            f'<text x="{rx+10}" y="{ly:.1f}" font-size="8.4" font-weight="{weight}" fill="{col}">{line}</text>'
        )

    return (
        f'<svg viewBox="0 0 680 144" width="100%" xmlns="http://www.w3.org/2000/svg">'
        f'<rect x="0" y="0" width="680" height="144" fill="#ffffff"/>'
        f"{table_svg}{arrow}{board_svg}{''.join(box_parts)}"
        f"</svg>"
    )


def svg_bundle_model(n: int, mode: str) -> str:
    """生成 C1C / C1D / C1E 配偶捆绑容斥结构图."""
    # mode in {"unnumbered_circle", "numbered_circle", "line"}
    parts: list[str] = [
        '<rect x="0" y="0" width="680" height="138" fill="#ffffff"/>'
    ]
    if mode in ("unnumbered_circle", "numbered_circle"):
        numbered = (mode == "numbered_circle")
        cx, cy, r = 135.0, 82.0, 32.0
        title = (
            f"不限交替 · 编号圆桌（2n={2*n} 编号位）"
            if numbered
            else f"不限交替 · 无编号圆桌（仅去旋转）"
        )
        parts.append(
            f'<text x="{cx:.1f}" y="14" text-anchor="middle" font-size="10.2" '
            f'font-weight="700" fill="#7f1030">{title}</text>'
        )
        parts.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#fff8f9" '
            f'stroke="#9f1239" stroke-width="1.4"/>'
        )
        parts.append(
            f'<text x="{cx:.1f}" y="{cy-2:.1f}" text-anchor="middle" font-size="9" '
            f'font-weight="800" fill="#9f1239">2n-k 个对象</text>'
        )
        parts.append(
            f'<text x="{cx:.1f}" y="{cy+11:.1f}" text-anchor="middle" font-size="8" '
            f'fill="#475569">圆排列 (2n-k-1)!</text>'
        )

        # 画 2 个示意夫妻捆绑块 + 若干单人节点围在圆周上
        k_demo = 2
        slots = 6
        for idx in range(slots):
            ang = -math.pi / 2 + 2 * math.pi * idx / slots
            px = cx + (r + 15.5) * math.cos(ang)
            py = cy + (r + 15.5) * math.sin(ang)
            if idx < k_demo:
                # 捆绑夫妻胶囊
                parts.append(
                    f'<rect x="{px-21:.1f}" y="{py-9:.1f}" width="42" height="18" rx="9" '
                    f'fill="#be123c" stroke="#7f1030" stroke-width="1"/>'
                )
                parts.append(
                    f'<text x="{px:.1f}" y="{py+3:.1f}" text-anchor="middle" '
                    f'font-size="7.8" font-weight="700" fill="#ffffff">[W{idx+1}H{idx+1}]</text>'
                )
            else:
                parts.append(
                    f'<circle cx="{px:.1f}" cy="{py:.1f}" r="9.5" fill="#f1f5f9" '
                    f'stroke="#64748b" stroke-width="1"/>'
                )
                lbl = "…" if idx == slots - 1 else f"p{idx-k_demo+1}"
                parts.append(
                    f'<text x="{px:.1f}" y="{py+3:.1f}" text-anchor="middle" '
                    f'font-size="7.8" font-weight="700" fill="#1e293b">{lbl}</text>'
                )

        # 右侧说明框
        rx = 285
        if numbered:
            lines = [
                f"1. 旋转轨道定理（Z_{2*n} 自由作用）：",
                f"   2n={2*n} 人互不相同，任一圆桌排法顺时针旋转",
                f"   恰好产生 {2*n} 个互不相同的编号座椅排法。",
                f"2. 边界 k=n={n} 严格验算：",
                f"   全捆绑成 {n} 对 → 编号位有 2 种奇偶配对 × {n}! × 2^{n}",
                f"   = 2·{n}!·2^{n} = {2*n}·({n-1})!·2^{n}，与通项 100% 吻合！",
                f"3. 统一公式：N_编圆 = {2*n} · Σ (-1)^k C({n},k) 2^k ({2*n}-k-1)!",
            ]
        else:
            lines = [
                f"1. 坏事件 A_i：第 i 对夫妻 (W_i, H_i) 相邻。",
                f"2. 指定 k 对相邻（0 ≤ k ≤ {n}）：",
                f"   • 选 k 对：C({n}, k)；每对块内顺序 WH / HW：共 2^k",
                f"   • 其余 {2*n}-2k 人散排 → 总计 {2*n}-k 个对象围圆桌",
                f"   • 无编号圆桌（仅去旋转）：({2*n}-k-1)! 种排法",
                f"3. 当 k=n={n} 时仍有 {n} ≥ 3 个块，({n-1})!·2^{n} 严格成立。",
                f"4. 公式：N_圆 = Σ (-1)^k C({n},k) 2^k ({2*n}-k-1)!",
            ]
        parts.append(
            f'<rect x="{rx}" y="14" width="382" height="114" rx="6" fill="#fff8f9" stroke="#fecdd3" stroke-width="1"/>'
        )
        parts.append(
            f'<rect x="{rx}" y="14" width="382" height="20" rx="6" fill="#ffe4e6"/>'
        )
        parts.append(
            f'<text x="{rx+10}" y="27.5" font-size="9.2" font-weight="800" fill="#7f1030">'
            f'配偶捆绑容斥建模与边界核验（n={n}）</text>'
        )
        for idx, ln in enumerate(lines):
            ly = 47 + idx * 12.2
            w = "700" if idx == len(lines) - 1 else "500"
            c = "#9f1239" if idx == len(lines) - 1 else "#1e293b"
            parts.append(
                f'<text x="{rx+10}" y="{ly:.1f}" font-size="8.2" font-weight="{w}" fill="{c}">{ln}</text>'
            )
    else:
        # Linear row diagram
        parts.append(
            f'<text x="155" y="16" text-anchor="middle" font-size="10.2" font-weight="700" fill="#7f1030">'
            f'直线排成一排（位置 1 .. {2*n}，首尾不相邻）</text>'
        )
        # Draw linear slots
        y_box = 54
        items = [
            ("[W1 H1]", True, "2种"),
            ("p1", False, ""),
            ("[W2 H2]", True, "2种"),
            ("p2", False, ""),
            ("…", False, ""),
            (f"位 {2*n}", False, ""),
        ]
        x_cur = 18
        for txt, is_blk, sub in items:
            w = 56 if is_blk else 36
            fill = "#be123c" if is_blk else "#f1f5f9"
            stroke = "#7f1030" if is_blk else "#64748b"
            tcol = "#ffffff" if is_blk else "#1e293b"
            parts.append(
                f'<rect x="{x_cur}" y="{y_box}" width="{w}" height="24" rx="5" '
                f'fill="{fill}" stroke="{stroke}" stroke-width="1"/>'
            )
            parts.append(
                f'<text x="{x_cur + w/2:.1f}" y="{y_box + 15.5}" text-anchor="middle" '
                f'font-size="8.4" font-weight="700" fill="{tcol}">{txt}</text>'
            )
            if sub:
                parts.append(
                    f'<text x="{x_cur + w/2:.1f}" y="{y_box - 4}" text-anchor="middle" '
                    f'font-size="7.5" font-weight="700" fill="#9f1239">{sub}</text>'
                )
            x_cur += w + 6
        # Bracket showing 2n-k objects
        parts.append(
            '<line x1="18" y1="88" x2="290" y2="88" stroke="#9f1239" stroke-width="1.2"/>'
            '<line x1="18" y1="84" x2="18" y2="88" stroke="#9f1239" stroke-width="1.2"/>'
            '<line x1="290" y1="84" x2="290" y2="88" stroke="#9f1239" stroke-width="1.2"/>'
            f'<text x="154" y="102" text-anchor="middle" font-size="8.6" font-weight="700" fill="#9f1239">'
            f'共 2n-k = {2*n}-k 个对象 → 直线全排列 ({2*n}-k)!</text>'
        )
        parts.append(
            f'<text x="154" y="118" text-anchor="middle" font-size="8" fill="#475569">'
            f'注意：位置 1 与位置 {2*n} 不相连，严格大于编号圆桌（C1D）</text>'
        )

        rx = 312
        lines = [
            f"1. 坏事件 A_i：第 i 对夫妻在直线中相邻（共 {n} 个事件）。",
            f"2. 指定 k 对相邻（0 ≤ k ≤ {n}）：",
            f"   • 选 k 对有 C({n}, k) 种；每对块内 WH / HW 共 2^k 种；",
            f"   • 捆绑后剩 {2*n}-k 个独立对象作直线全排列：({2*n}-k)!。",
            f"3. 容斥公式（逐项交替加减）：",
            f"   N_线 = Σ (-1)^k C({n},k) 2^k ({2*n}-k)!  (k=0..{n})",
            f"4. 与 C1D 编号圆桌差值 = 首尾恰为一对夫妻的其余合法排法。",
        ]
        parts.append(
            f'<rect x="{rx}" y="14" width="356" height="114" rx="6" fill="#fff8f9" stroke="#fecdd3" stroke-width="1"/>'
        )
        parts.append(
            f'<rect x="{rx}" y="14" width="356" height="20" rx="6" fill="#ffe4e6"/>'
        )
        parts.append(
            f'<text x="{rx+10}" y="27.5" font-size="9.2" font-weight="800" fill="#7f1030">'
            f'直线配偶捆绑容斥模型（n={n}）</text>'
        )
        for idx, ln in enumerate(lines):
            ly = 47 + idx * 12.2
            w = "700" if idx == 5 else "500"
            c = "#9f1239" if idx == 5 else "#1e293b"
            parts.append(
                f'<text x="{rx+10}" y="{ly:.1f}" font-size="8.2" font-weight="{w}" fill="{c}">{ln}</text>'
            )

    return (
        f'<svg viewBox="0 0 680 138" width="100%" xmlns="http://www.w3.org/2000/svg">'
        f"{''.join(parts)}</svg>"
    )


# ==================== Reusable Math Step Builders ====================

def _build_cycle_coeff_table(n: int) -> str:
    """生成 r_k(C_{2n}) = r_k(P_{2n-1}) + r_{k-1}(P_{2n-3}) 的横向紧凑表."""
    ks = list(range(n + 1))
    headers = "".join(f"<th>$k={k}$</th>" for k in ks)
    row_p1 = "".join(f"<td>${mfmt(r_path(2*n - 1, k))}$</td>" for k in ks)
    row_p2 = "".join(
        "<td>$0$</td>" if k == 0 else f"<td>${mfmt(r_path(2*n - 3, k - 1))}$</td>"
        for k in ks
    )
    row_rk = "".join(f"<td><strong>${mfmt(r_cycle_2n(n, k))}$</strong></td>" for k in ks)
    row_fact = "".join(f"<td>${mfmt(fact(n - k))}$</td>" for k in ks)
    row_term = "".join(
        f"<td>${'+' if k % 2 == 0 else '-'}{mfmt(r_cycle_2n(n, k) * fact(n - k))}$</td>"
        for k in ks
    )
    return (
        '<table class="term-table">'
        f"<thead><tr><th>参数 $k$</th>{headers}</tr></thead>"
        "<tbody>"
        f"<tr><td class=\"left\">$r_k(P_{{{2*n-1}}})=\\binom{{{2*n}-k}}{{k}}$</td>{row_p1}</tr>"
        f"<tr><td class=\"left\">$r_{{k-1}}(P_{{{2*n-3}}})=\\binom{{{2*n-1}-k}}{{k-1}}$</td>{row_p2}</tr>"
        f"<tr class=\"sum-row\"><td class=\"left\">$r_k(C_{{{2*n}}})$（两行相加）</td>{row_rk}</tr>"
        f"<tr><td class=\"left\">$(n-k)!$</td>{row_fact}</tr>"
        f"<tr><td class=\"left\">$(-1)^k r_k (n-k)!$</td>{row_term}</tr>"
        "</tbody></table>"
    )


def _build_un_expansion(n: int) -> tuple[str, str]:
    """返回 U_n 的符号逐项展开与数值逐项展开（n>=6 自动换行防止水平溢出）."""
    sym_items: list[tuple[int, str]] = []
    val_items: list[tuple[int, str]] = []
    for k in range(n + 1):
        sgn = 1 if k % 2 == 0 else -1
        rk = r_cycle_2n(n, k)
        fnk = fact(n - k)
        if k == 0:
            sym_items.append((sgn, f"{n}!"))
        else:
            sym_items.append((sgn, f"{mfmt(rk)}\\cdot {n-k}!"))
        val_items.append((sgn, mfmt(rk * fnk)))
    sym_pl = 5 if n >= 6 else 0
    val_pl = 5 if n >= 7 else (6 if n == 6 else 0)
    return signed_series(sym_items, per_line=sym_pl), signed_series(val_items, per_line=val_pl)


def _build_bundle_table(n: int, *, mode: str) -> tuple[str, str, str]:
    """生成 C1C / C1D / C1E 的逐项容斥表与展开式."""
    rows: list[str] = []
    sym_items: list[tuple[int, str]] = []
    val_items: list[tuple[int, str]] = []
    for k in range(n + 1):
        sgn = 1 if k % 2 == 0 else -1
        sign_ch = "+" if sgn > 0 else "-"
        ck = comb(n, k)
        p2 = 2 ** k
        if mode == "line":
            fac_arg = 2 * n - k
            fac_val = fact(fac_arg)
            term = ck * p2 * fac_val
            sym_items.append((sgn, f"\\binom{{{n}}}{{{k}}}\\cdot 2^{k}\\cdot {fac_arg}!"))
        else:
            fac_arg = 2 * n - k - 1
            fac_val = fact(fac_arg)
            term = ck * p2 * fac_val
            sym_items.append((sgn, f"\\binom{{{n}}}{{{k}}}\\cdot 2^{k}\\cdot {fac_arg}!"))
        val_items.append((sgn, mfmt(term)))
        if mode == "numbered_circle":
            t_num = (2 * n) * term
            rows.append(
                f"<tr><td>${k}$</td><td>${mfmt(ck)}$</td><td>${mfmt(p2)}$</td>"
                f"<td>${fac_arg}!={mfmt(fac_val)}$</td>"
                f"<td class=\"right\">${sign_ch}{mfmt(term)}$</td>"
                f"<td class=\"right\">${sign_ch}{mfmt(t_num)}$</td></tr>"
            )
        else:
            rows.append(
                f"<tr><td>${k}$</td><td>${mfmt(ck)}$</td><td>${mfmt(p2)}$</td>"
                f"<td>${fac_arg}!={mfmt(fac_val)}$</td>"
                f"<td class=\"right\">${sign_ch}{mfmt(term)}$</td></tr>"
            )

    if mode == "numbered_circle":
        thead = (
            f"<thead><tr><th>$k$</th><th>$\\binom{{{n}}}{{k}}$</th><th>$2^k$</th>"
            f"<th>$({2*n}-k-1)!$</th><th class=\"right\">无编号项 $(-1)^k S_k$</th>"
            f"<th class=\"right\">编号圆桌项 $(-1)^k \\cdot {2*n}S_k$</th></tr></thead>"
        )
        total_u = c1c_ans(n)
        total_d = c1d_ans(n)
        tfoot = (
            f"<tr class=\"sum-row\"><td colspan=\"4\">逐项代数和</td>"
            f"<td class=\"right\">${mfmt(total_u)}$</td>"
            f"<td class=\"right\">${mfmt(total_d)}$</td></tr>"
        )
    else:
        fac_hdr = f"$({2*n}-k)!$" if mode == "line" else f"$({2*n}-k-1)!$"
        ans = c1e_ans(n) if mode == "line" else c1c_ans(n)
        thead = (
            f"<thead><tr><th>$k$</th><th>$\\binom{{{n}}}{{k}}$</th><th>$2^k$</th>"
            f"<th>{fac_hdr}</th><th class=\"right\">容斥单项 $(-1)^k S_k$</th></tr></thead>"
        )
        tfoot = (
            f"<tr class=\"sum-row\"><td colspan=\"4\">容斥代数和（最终答案）</td>"
            f"<td class=\"right\">${mfmt(ans)}$</td></tr>"
        )
    table_html = f'<table class="term-table">{thead}<tbody>{"".join(rows)}{tfoot}</tbody></table>'
    sym_pl = 4 if n >= 5 else 0
    val_pl = 3 if n >= 7 else (4 if n >= 5 else 0)
    return table_html, signed_series(sym_items, per_line=sym_pl), signed_series(val_items, per_line=val_pl)


# ==================== Subfamily Generators ====================

def _gen_c1a() -> list[dict[str, Any]]:
    """C1A: 男女交替 · 无编号圆桌（仅去旋转）, n=3..8 (6 题)."""
    probs: list[dict[str, Any]] = []
    for idx, n in enumerate(range(3, 9), start=1):
        coeffs = [r_cycle_2n(n, k) for k in range(n + 1)]
        poly_str = fmt_poly(coeffs)
        un = menage_U(n)
        fn1 = fact(n - 1)
        ans = c1a_ans(n)
        sym_exp, val_exp = _build_un_expansion(n)
        coeff_tbl = _build_cycle_coeff_table(n)

        if n == 3:
            rec_check = (
                f"直接手举验算：固定 $W_1,W_2,W_3$ 顺时针排布，空位 $g_1,g_2,g_3$ 中 "
                f"$H_1$ 只能坐 $g_2$、$H_2$ 只能坐 $g_3$、$H_3$ 只能坐 $g_1$，恰 $U_3=1$ 种；"
                f"乘女士圆排列 $(3-1)!=2$ 得 $2\\times 1=2$。"
            )
        else:
            u_prev1 = menage_U(n - 1)
            u_prev2 = menage_U(n - 2)
            corr = 4 * ((-1) ** (n + 1))
            sign_corr = f"+{corr}" if corr > 0 else f"{corr}"
            rec_check = (
                f"Ménage 递推复核：$(n-2)U_n = n(n-2)U_{{n-1}} + nU_{{n-2}} + 4(-1)^{{n+1}}$，"
                f"代入得 ${n-2}\\times {mfmt(un)} = {n}\\times {n-2}\\times {mfmt(u_prev1)} "
                f"+ {n}\\times {mfmt(u_prev2)} {sign_corr} = {mfmt((n-2)*un)}$，完全一致！"
                f" 若改为编号座椅（C1B），答案扩大 $2n={2*n}$ 倍得 ${mfmt(c1b_ans(n))}$。"
            )

        src = (
            "PPT3 S65–66 经典原题（n=4 围坐标准型）"
            if n == 4
            else ("PPT3 S66 推广（n=5 必背系数）" if n == 5 else f"PPT3 S65–66 Ménage 围坐通式（n={n}）")
        )
        probs.append({
            "id": f"C1A-0{idx}",
            "module": MODULE,
            "module_title": MODULE_TITLE,
            "subfamily": "C1A · 男女交替·无编号圆桌",
            "layout": "single",
            "params_tag": f"n={n} 对 | 男女交替 | 无编号圆桌(去旋转)",
            "title": f"{n} 对夫妻男女交替围坐无编号圆桌（Ménage 标准型）",
            "source_ref": src,
            "answer_short": fmt(ans),
            "statement_html": (
                f"现有 ${n}$ 对夫妻共 ${2*n}$ 人围坐一张<strong>无编号圆桌</strong>，要求<strong>男女严格交替</strong>，"
                f"且<strong>任何一对夫妻都不能相邻</strong>。仅将圆桌旋转视为同一种排法（镜像翻转视为不同），"
                f"求满足条件的全部排法数。"
            ),
            "visual_svg": svg_menage_pair(n, numbered=False),
            "visual_caption": f"图 C1A-0{idx}：先固定 $W_1$ 消去旋转并排其余女士，再将男士禁坐关系化为 $n\\times n$ 环形禁格棋盘 $C_{{{2*n}}}$（红格 $s$ 为断环选格）。",
            "steps_html": (
                '<ol class="step-list">'
                f"<li><strong>判口径与先排女士：</strong>本题为「男女交替 + 无编号圆桌（仅去旋转）」。"
                f"先安排 ${n}$ 位女士入座圆桌：固定 $W_1$ 于顶部位置以消除旋转等价，其余 ${n-1}$ 位女士自由排列，"
                f"共有 $({n}-1)! = {n-1}! = {mfmt(fn1)}$ 种坐法。女士之间自然形成 ${n}$ 个空位 $g_1, g_2, \\dots, g_{n}$（设 $g_i$ 位于 $W_i$ 顺时针右侧）。</li>"
                f"<li><strong>建立环形禁格棋盘 $C_{{{2*n}}}$：</strong>丈夫 $H_i$ 不能与妻子 $W_i$ 相邻，即禁用空位 $g_{{i-1}}$ 与 $g_i$（其中 $g_0=g_{n}$）。"
                f"在 $H_1\\dots H_{n}$ 行与 $g_1\\dots g_{n}$ 列的 ${n}\\times {n}$ 棋盘上，每行每列各有 $2$ 个禁格，共 ${2*n}$ 个禁格首尾相连成偶环 $C_{{{2*n}}}$。</li>"
                f"<li><strong>式 (6.2)/(6.3) 选格断环求 $R(C_{{{2*n}}}, x)$：</strong>任选禁格 $s=(H_1, g_1)$ 拆解：不选 $s$ 剩 ${2*n-1}$ 格链 $P_{{{2*n-1}}}$；"
                f"选 $s$ 则同时删去同行的 $(H_1, g_{n})$ 与同列的 $(H_2, g_1)$，剩 ${2*n-3}$ 格链 $P_{{{2*n-3}}}$，故"
                f"<div class=\"formula-box\">$$R(C_{{{2*n}}},x) = R(P_{{{2*n-1}}},x) + x\\,R(P_{{{2*n-3}}},x),\\quad "
                f"r_k(C_{{{2*n}}}) = \\binom{{{2*n}-k}}{{k}} + \\binom{{{2*n-1}-k}}{{k-1}} = \\frac{{{2*n}}}{{{2*n}-k}}\\binom{{{2*n}-k}}{{k}}\\; (k\\ge 1)$$</div>"
                f"{coeff_tbl}"
                f"因此完整棋盘多项式为：$R(C_{{{2*n}}}, x) = {poly_str}$。</li>"
                f"<li><strong>式 (6.5) 逐项展开计算 Ménage 数 $U_{n}$：</strong>"
                f"<div class=\"formula-box\">$$U_{n} = \\sum_{{k=0}}^{{{n}}} (-1)^k r_k ({n}-k)! = {sym_exp}$$"
                f"$$= {val_exp} = {mfmt(un)}$$</div></li>"
                f"<li><strong>乘法原理汇总最终答案：</strong>将女士排法与男士排法相乘，总排法数为"
                f"$$N = ({n}-1)!\\cdot U_{n} = {mfmt(fn1)} \\times {mfmt(un)} = \\mathbf{{{mfmt(ans)}}}.$$</li>"
                "</ol>"
            ),
            "check_html": rec_check,
        })
    return probs


def _gen_c1b() -> list[dict[str, Any]]:
    """C1B: 男女交替 · 编号座椅, n=3..8 (6 题)."""
    probs: list[dict[str, Any]] = []
    for idx, n in enumerate(range(3, 9), start=1):
        coeffs = [r_cycle_2n(n, k) for k in range(n + 1)]
        poly_str = fmt_poly(coeffs)
        un = menage_U(n)
        fn = fact(n)
        ans = c1b_ans(n)
        c1a_v = c1a_ans(n)
        sym_exp, val_exp = _build_un_expansion(n)
        coeff_tbl = _build_cycle_coeff_table(n)

        src = (
            "PPT3 S66 / B12a 变式原题（n=5 编号座椅）"
            if n == 5
            else f"PPT3 S65–66 编号座椅变式（n={n}）"
        )
        probs.append({
            "id": f"C1B-0{idx}",
            "module": MODULE,
            "module_title": MODULE_TITLE,
            "subfamily": "C1B · 男女交替·编号座椅",
            "layout": "single",
            "params_tag": f"n={n} 对 | 男女交替 | 编号座椅(1..{2*n})",
            "title": f"{n} 对夫妻男女交替围坐 {2*n} 个编号座椅",
            "source_ref": src,
            "answer_short": fmt(ans),
            "statement_html": (
                f"现有 ${n}$ 对夫妻围坐一张周围设有 <strong>${2*n}$ 个不同编号座椅（$1,2,\\dots,{2*n}$）</strong>的圆桌，"
                f"要求<strong>男女严格交替</strong>且<strong>每对夫妻不能相邻</strong>（座椅有编号，旋转视为不同排法）。"
                f"求满足条件的排法数。"
            ),
            "visual_svg": svg_menage_pair(n, numbered=True),
            "visual_caption": f"图 C1B-0{idx}：编号座椅 1..{2*n} 下，女士可全坐奇数号或全坐偶数号（2 种格局），每种格局女士有 ${n}!$ 种排法，男士仍受环形禁格 $C_{{{2*n}}}$ 限制。",
            "steps_html": (
                '<ol class="step-list">'
                f"<li><strong>判口径（与无编号圆桌的 $2n$ 倍关系）：</strong>座椅已编号 $1,\\dots,{2*n}$，旋转产生不同排法。"
                f"男女严格交替意味着：女士要么全部坐奇数号位 $\\{{1,3,\\dots,{2*n-1}\\}}$，要么全部坐偶数号位 $\\{{2,4,\\dots,{2*n}\\}}$，共 <strong>$2$ 种奇偶席位格局</strong>。</li>"
                f"<li><strong>排女士：</strong>选定奇偶格局后，${n}$ 位女士在对应的 ${n}$ 个编号座椅上全排列，共 ${n}! = {mfmt(fn)}$ 种。"
                f"故女士入座总方案为 $2\\cdot {n}! = {mfmt(2 * fn)}$（等价于无编号圆桌的 $({n-1})!$ 再乘 $2n={2*n}$ 个旋转位）。</li>"
                f"<li><strong>男士环形禁格棋盘 $C_{{{2*n}}}$ 与 $R(C_{{{2*n}}},x)$：</strong>女士就座后，其余 ${n}$ 个空位与每位女士相邻关系构成完全相同的 ${n}\\times {n}$ 环形禁格棋盘 $C_{{{2*n}}}$。"
                f"由式 (6.2)/(6.3) 选格断环得 $R(C_{{{2*n}}},x) = R(P_{{{2*n-1}}},x) + x\\,R(P_{{{2*n-3}}},x)$："
                f"{coeff_tbl}"
                f"展开为 $R(C_{{{2*n}}}, x) = {poly_str}$。</li>"
                f"<li><strong>式 (6.5) 逐项展开计算 $U_{n}$：</strong>"
                f"<div class=\"formula-box\">$$U_{n} = \\sum_{{k=0}}^{{{n}}} (-1)^k r_k ({n}-k)! = {sym_exp}$$"
                f"$$= {val_exp} = {mfmt(un)}$$</div></li>"
                f"<li><strong>乘法原理汇总：</strong>"
                f"$$N = 2\\cdot {n}!\\cdot U_{n} = 2 \\times {mfmt(fn)} \\times {mfmt(un)} = \\mathbf{{{mfmt(ans)}}}.$$</li>"
                "</ol>"
            ),
            "check_html": (
                f"双口径交叉复核：无编号圆桌答案 C1A-0{idx} 为 $({n-1})!U_{n} = {mfmt(c1a_v)}$，"
                f"乘以旋转轨道大小 $2n = {2*n}$ 得 ${2*n}\\times {mfmt(c1a_v)} = {mfmt(ans)}$，与 $2\\cdot {n}!\\cdot U_{n}$ 精确一致！"
                f" 考场切忌漏掉奇偶席位因子「$2$」而错写成 ${n}!U_{n} = {mfmt(fn * un)}$。"
            ),
        })
    return probs


def _gen_c1c() -> list[dict[str, Any]]:
    """C1C: 不要求男女交替 · 无编号圆桌, n=3..8 (6 题)."""
    probs: list[dict[str, Any]] = []
    for idx, n in enumerate(range(3, 9), start=1):
        ans = c1c_ans(n)
        tbl, sym_exp, val_exp = _build_bundle_table(n, mode="unnumbered_circle")
        src = (
            "教材第 4 版 p.142 / B13 原题（n=4 非交替圆桌）"
            if n == 4
            else ("教材习题 3.61 / B13 变式（n=3）" if n == 3 else f"教材 p.142 & 习题 3.61 推广（n={n}）")
        )
        probs.append({
            "id": f"C1C-0{idx}",
            "module": MODULE,
            "module_title": MODULE_TITLE,
            "subfamily": "C1C · 不限交替·无编号圆桌",
            "layout": "single",
            "params_tag": f"n={n} 对 | 不限男女交替 | 无编号圆桌(去旋转)",
            "title": f"{n} 对夫妻不限男女交替围坐无编号圆桌（配偶捆绑容斥）",
            "source_ref": src,
            "answer_short": fmt(ans),
            "statement_html": (
                f"现有 ${n}$ 对夫妻共 ${2*n}$ 人围坐一张<strong>无编号圆桌</strong>，"
                f"<strong>不要求男女交替</strong>，仅要求<strong>任何一对夫妻都不能相邻</strong>。"
                f"旋转视为同一种排法、镜像视为不同，求满足条件的排法数。"
            ),
            "visual_svg": svg_bundle_model(n, "unnumbered_circle"),
            "visual_caption": f"图 C1C-0{idx}：无男女交替限制时不能拆成女士/男士两层，改将指定 $k$ 对夫妻各捆绑成 1 个 2 人块（块内 2 种顺序），共 ${2*n}-k$ 个对象围无编号圆桌。",
            "steps_html": (
                '<ol class="step-list">'
                f"<li><strong>判口径与选模型：</strong>题面<strong>未要求男女交替</strong>，因此不能用 Ménage 棋盘 $U_{n}$，"
                f"而应直接使用<strong>配偶捆绑 + 容斥原理</strong>。全集 $U$ 为 ${2*n}$ 人围无编号圆桌的全部圆排列，$|U| = ({2*n}-1)! = {2*n-1}! = {mfmt(fact(2*n-1))}$。</li>"
                f"<li><strong>定义坏事件与 $k$ 重交集：</strong>设坏事件 $A_i$ 表示「第 $i$ 对夫妻相邻」（$1\\le i\\le {n}$）。"
                f"对任意选定的 $k$ 对夫妻（$0\\le k\\le {n}$，共 $\\binom{{{n}}}{{k}}$ 种选法）："
                f"将每对夫妻捆绑为一个整体（每对内部 $W_i H_i$ 或 $H_i W_i$ 有 $2$ 种顺序，共 $2^k$ 种）；"
                f"连同其余 ${2*n}-2k$ 位未捆绑人员，共 ${2*n}-k$ 个独立对象围无编号圆桌，圆排列数为 $({2*n}-k-1)!$。"
                f"（注：当 $k={n}$ 时仍有 ${n}\\ge 3$ 个块，圆排列 $({n-1})!$ 与块内 $2^{n}$ 均严格无重不漏！）</li>"
                f"<li><strong>汇总第 $k$ 层容斥项 $S_k = \\binom{{{n}}}{{k}} 2^k ({2*n}-k-1)!$：</strong>"
                f"{tbl}</li>"
                f"<li><strong>逐项展开容斥原式求最终值：</strong>"
                f"<div class=\"formula-box\">$$N = \\left|\\bigcap_{{i=1}}^{{{n}}} \\bar{{A}}_i\\right| = \\sum_{{k=0}}^{{{n}}} (-1)^k \\binom{{{n}}}{{k}} 2^k ({2*n}-k-1)!$$"
                f"$$= {sym_exp}$$"
                f"$$= {val_exp} = \\mathbf{{{mfmt(ans)}}}$$</div></li>"
                "</ol>"
            ),
            "check_html": (
                f"量级与易错点复核：本题无男女交替限制，故答案 ${mfmt(ans)}$ 远大于男女交替圆桌 C1A-0{idx} 的 ${mfmt(c1a_ans(n))}$；"
                f"全集 $({2*n-1})! = {mfmt(fact(2*n-1))}$，合法占比约为 ${ans / fact(2*n-1):.4f}$（渐近趋近 $e^{{-1}} \\approx 0.3679$）。"
                f" 切记每捆 1 对必乘因子 $2$，且末项 $k={n}$ 的符号为 $(-1)^{n} = {'+' if n%2==0 else '-'}$！"
            ),
        })
    return probs


def _gen_c1d() -> list[dict[str, Any]]:
    """C1D: 不要求男女交替 · 编号座椅圆桌, n=3..8 (6 题)."""
    probs: list[dict[str, Any]] = []
    for idx, n in enumerate(range(3, 9), start=1):
        ans_u = c1c_ans(n)
        ans = c1d_ans(n)
        ans_line = c1e_ans(n)
        tbl, sym_exp, val_exp = _build_bundle_table(n, mode="numbered_circle")
        kn_direct = 2 * fact(n) * (2 ** n)
        kn_formula = (2 * n) * (2 ** n) * fact(n - 1)
        assert kn_direct == kn_formula

        probs.append({
            "id": f"C1D-0{idx}",
            "module": MODULE,
            "module_title": MODULE_TITLE,
            "subfamily": "C1D · 不限交替·编号圆桌",
            "layout": "single",
            "params_tag": f"n={n} 对 | 不限男女交替 | 编号圆桌(1..{2*n})",
            "title": f"{n} 对夫妻不限交替围坐 {2*n} 个编号圆桌座椅",
            "source_ref": f"教材 p.142 编号座椅圆桌高危变式（n={n}）",
            "answer_short": fmt(ans),
            "statement_html": (
                f"现有 ${n}$ 对夫妻共 ${2*n}$ 人围坐一张带有 <strong>${2*n}$ 个不同编号座椅（$1,2,\\dots,{2*n}$ 顺时针环排，座位 $1$ 与 ${2*n}$ 相邻）</strong>的圆桌，"
                f"<strong>不要求男女交替</strong>，仅要求<strong>任何一对夫妻都不能相邻</strong>（旋转视为不同排法）。求全部排法数。"
            ),
            "visual_svg": svg_bundle_model(n, "numbered_circle"),
            "visual_caption": f"图 C1D-0{idx}：因 ${2*n}$ 人互不相同，旋转群 $\\mathbb{{Z}}_{{{2*n}}}$ 自由作用，无编号圆桌的每 1 种排法对应恰好 ${2*n}$ 种编号圆桌排法。",
            "steps_html": (
                '<ol class="step-list">'
                f"<li><strong>判口径与 $\\mathbb{{Z}}_{{{2*n}}}$ 旋转轨道定理：</strong>本题座椅编号 $1\\dots {2*n}$ 且构成圆环（座位 $1$ 与 ${2*n}$ 相邻）。"
                f"由于 ${2*n}$ 位参与者两两不同，任何一种合法排法顺时针旋转 $0,1,\\dots,{2*n-1}$ 格得到的 ${2*n}$ 个编号排法必然两两不同（无非平凡旋转对称）。"
                f"同理，对任意 $k$ 重交集 $\\bigcap_{{j=1}}^k A_{{i_j}}$，其编号排法数严格等于无编号圆桌排法数的 ${2*n}$ 倍！</li>"
                f"<li><strong>关键边界 $k=n={n}$ 严格验算（防考场误判）：</strong>当全部 ${n}$ 对夫妻同时相邻时，编号圆桌上的 ${2*n}$ 个座位只有 <strong>$2$ 种</strong>相邻配对划分："
                f"$\\{{(1,2),(3,4),\\dots,({2*n-1},{2*n})\\}}$ 或 $\\{{(2,3),(4,5),\\dots,({2*n},1)\\}}$；将 ${n}$ 对夫妻分配到 ${n}$ 组席位有 ${n}!$ 种，每对内部 $2^{n}$ 种，"
                f"总计 $2\\cdot {n}!\\cdot 2^{n} = {mfmt(kn_direct)}$；而统一通项给出 ${2*n}\\cdot 2^{n}\\cdot ({n}-1)! = {mfmt(kn_formula)}$，二者 <strong>100% 吻合</strong>！</li>"
                f"<li><strong>列出无编号项与编号圆桌项（$k=0,\\dots,{n}$）：</strong>"
                f"{tbl}</li>"
                f"<li><strong>完整逐项展开并乘以 ${2*n}$ 得最终结果：</strong>"
                f"<div class=\"formula-box\">$$N_{{\\text{{无编}}}} = \\sum_{{k=0}}^{{{n}}} (-1)^k \\binom{{{n}}}{{k}} 2^k ({2*n}-k-1)! = {sym_exp}$$"
                f"$$= {val_exp} = {mfmt(ans_u)}$$"
                f"$$N_{{\\text{{编圆}}}} = {2*n}\\cdot N_{{\\text{{无编}}}} = {2*n}\\times {mfmt(ans_u)} = \\mathbf{{{mfmt(ans)}}}$$</div></li>"
                "</ol>"
            ),
            "check_html": (
                f"三口径对照复核：无编号圆桌（C1C）$= {mfmt(ans_u)}$；编号圆桌（本题）$= {2*n}\\times {mfmt(ans_u)} = {mfmt(ans)}$；"
                f"直线排成一排（C1E）$= {mfmt(ans_line)}$。可见 $N_{{\\text{{编圆}}}} < N_{{\\text{{线}}}}$（差值 ${mfmt(ans_line - ans)}$ "
                f"恰好等于直线中「第 1 位与第 ${2*n}$ 位是一对夫妻，且直线内无相邻夫妻」的排法数）。"
            ),
        })
    return probs


def _gen_c1e() -> list[dict[str, Any]]:
    """C1E: 不要求男女交替 · 直线排成一排, n=3..8 (6 题)."""
    probs: list[dict[str, Any]] = []
    for idx, n in enumerate(range(3, 9), start=1):
        ans = c1e_ans(n)
        ans_d = c1d_ans(n)
        tbl, sym_exp, val_exp = _build_bundle_table(n, mode="line")
        src = (
            "东吴大学习题 5(a) / B13a 原题（n=8 夫妻排成一列）"
            if n == 8
            else f"B13a 直线夫妻不相邻同源族（n={n}）"
        )
        probs.append({
            "id": f"C1E-0{idx}",
            "module": MODULE,
            "module_title": MODULE_TITLE,
            "subfamily": "C1E · 不限交替·直线排一排",
            "layout": "single",
            "params_tag": f"n={n} 对 | 不限男女交替 | 直线排成一排",
            "title": f"{n} 对夫妻排成一排（任意一对夫妻均不相邻）",
            "source_ref": src,
            "answer_short": fmt(ans),
            "statement_html": (
                f"将 ${n}$ 对夫妻共 ${2*n}$ 人<strong>排成一条直线（位置 $1,2,\\dots,{2*n}$，首尾不相邻）</strong>，"
                f"不要求男女交替，但要求<strong>任何一对夫妻都不能相邻</strong>。求满足条件的总排法数。"
            ),
            "visual_svg": svg_bundle_model(n, "line"),
            "visual_caption": f"图 C1E-0{idx}：直线排法中指定 $k$ 对夫妻捆绑后，连同其余 ${2*n}-2k$ 人共 ${2*n}-k$ 个对象作直线全排列 $({2*n}-k)!$，无首尾环边。",
            "steps_html": (
                '<ol class="step-list">'
                f"<li><strong>判口径（直线 vs 圆桌）：</strong>本题为直线排成一排，位置 $1$ 与位置 ${2*n}$ 不相邻，也不消除旋转。"
                f"全集为 ${2*n}$ 人的全部直线全排列，$|U| = ({2*n})! = {mfmt(fact(2*n))}$。</li>"
                f"<li><strong>定义坏事件与捆绑计数：</strong>设 $A_i$ 表示「第 $i$ 对夫妻在直线中相邻」（$1\\le i\\le {n}$）。"
                f"任意指定 $k$ 对夫妻同时相邻（选法 $\\binom{{{n}}}{{k}}$ 种）：每对夫妻捆绑成 1 个整体，块内 $W_i H_i$ 或 $H_i W_i$ 共 $2^k$ 种；"
                f"连同其余 ${2*n}-2k$ 人共 ${2*n}-k$ 个独立对象作直线全排列，共 $({2*n}-k)!$ 种。故 $S_k = \\binom{{{n}}}{{k}} 2^k ({2*n}-k)!$。</li>"
                f"<li><strong>逐项计算容斥单项 $S_0, S_1, \\dots, S_{n}$：</strong>"
                f"{tbl}</li>"
                f"<li><strong>容斥原式与完整逐项展开：</strong>"
                f"<div class=\"formula-box\">$$N_{{\\text{{线}}}} = \\left|\\bigcap_{{i=1}}^{{{n}}} \\bar{{A}}_i\\right| = \\sum_{{k=0}}^{{{n}}} (-1)^k \\binom{{{n}}}{{k}} 2^k ({2*n}-k)!$$"
                f"$$= {sym_exp}$$"
                f"$$= {val_exp} = \\mathbf{{{mfmt(ans)}}}$$</div></li>"
                "</ol>"
            ),
            "check_html": (
                f"口径对照复核：与同规模编号圆桌（C1D-0{idx}，$N_{{\\text{{编圆}}}} = {mfmt(ans_d)}$）对比，"
                f"直线排法多出 $N_{{\\text{{线}}}} - N_{{\\text{{编圆}}}} = {mfmt(ans - ans_d)}$ 种，"
                f"这恰好对应「首尾位置 $1$ 与 ${2*n}$ 坐了一对夫妻、而直线内无相邻夫妻」的情形。"
                f" 合法占比 $N_{{\\text{{线}}}} / ({2*n})! \\approx {ans / fact(2*n):.4f}$（渐近趋近 $e^{{-1}} \\approx 0.3679$）。"
            ),
        })
    return probs


def _gen_c1f() -> list[dict[str, Any]]:
    """C1F: 高危变式加码（8 题）：恰 t=1 (n=3..6)、恰 t=2 (n=4,5)、单侧禁邻退化错排 (n=4,5)."""
    probs: list[dict[str, Any]] = []
    seq = 1

    # 1) 恰好 t=1 对夫妻相邻 (n = 3, 4, 5, 6)
    for n in (3, 4, 5, 6):
        t = 1
        coeffs = [r_cycle_2n(n, k) for k in range(n + 1)]
        poly_str = fmt_poly(coeffs)
        ht = menage_hit(n, t)
        fn1 = fact(n - 1)
        ans = c1f_exact_t_ans(n, t)
        hits_all = [menage_hit(n, j) for j in range(n + 1)]

        sym_items: list[tuple[int, str]] = []
        val_items: list[tuple[int, str]] = []
        t_rows: list[str] = []
        for k in range(t, n + 1):
            sgn = 1 if (k - t) % 2 == 0 else -1
            sign_ch = "+" if sgn > 0 else "-"
            ck = comb(k, t)
            rk = coeffs[k]
            fnk = fact(n - k)
            term = ck * rk * fnk
            sym_items.append((sgn, f"\\binom{{{k}}}{{{t}}}\\cdot {mfmt(rk)}\\cdot {n-k}!"))
            val_items.append((sgn, mfmt(term)))
            t_rows.append(
                f"<tr><td>${k}$</td><td>${mfmt(ck)}$</td><td>${mfmt(rk)}$</td>"
                f"<td>${n-k}!={mfmt(fnk)}$</td><td class=\"right\">${sign_ch}{mfmt(term)}$</td></tr>"
            )
        t_rows.append(
            f"<tr class=\"sum-row\"><td colspan=\"4\">命中反演代数和 $h_1$</td>"
            f"<td class=\"right\">${mfmt(ht)}$</td></tr>"
        )
        hit_tbl = (
            '<table class="term-table">'
            '<thead><tr><th>$k$</th><th>$\\binom{k}{1}=k$</th><th>$r_k(C_{'
            f'{2*n}}})$</th><th>$(n-k)!$</th><th class="right">$(-1)^{{k-1}}\\binom{{k}}{{1}}r_k(n-k)!$</th></tr></thead>'
            f'<tbody>{"".join(t_rows)}</tbody></table>'
        )
        dist_str = "$" + ",\\; ".join(f"h_{j}={mfmt(hits_all[j])}" for j in range(n + 1)) + "$"

        probs.append({
            "id": f"C1F-0{seq}",
            "module": MODULE,
            "module_title": MODULE_TITLE,
            "subfamily": "C1F · 高危变式（恰 t 对相邻 / 单侧禁邻）",
            "layout": "single",
            "params_tag": f"n={n} 对 | 男女交替无编号圆桌 | 恰好 t=1 对相邻",
            "title": f"{n} 对夫妻男女交替围坐无编号圆桌（恰好 1 对夫妻相邻）",
            "source_ref": "PPT3 S66 / B12 变式原题（n=4 恰 1 对相邻）" if n == 4 else f"Ménage 命中反演高危变式（n={n}, t=1）",
            "answer_short": fmt(ans),
            "statement_html": (
                f"现有 ${n}$ 对夫妻围坐一张<strong>无编号圆桌</strong>（仅去旋转），要求<strong>男女严格交替</strong>，"
                f"且<strong>恰好只有 $t=1$ 对夫妻相邻</strong>（其余 ${n-1}$ 对夫妻均不相邻）。求满足条件的排法数。"
            ),
            "visual_svg": svg_menage_pair(n, numbered=False, highlight_hit=1),
            "visual_caption": f"图 C1F-0{seq}：女士固定后，每对夫妻相邻等价于男士落入环形禁格 $C_{{{2*n}}}$ 之一（绿星），故求恰好命中 $t=1$ 个禁格的排列数 $h_1$。",
            "steps_html": (
                '<ol class="step-list">'
                f"<li><strong>先排女士消去旋转：</strong>固定 $W_1$ 消去旋转，其余 ${n-1}$ 位女士自由排列，有 $({n}-1)! = {mfmt(fn1)}$ 种坐法。</li>"
                f"<li><strong>转化为环形禁格 $C_{{{2*n}}}$ 的「恰好 $t=1$ 命中」问题：</strong>"
                f"在男士-空位的 ${n}\\times {n}$ 棋盘中，环 $C_{{{2*n}}}$ 共有 ${2*n}$ 个禁格，任意排列落在禁格中的个数恰好等于相邻的夫妻对数（每对夫妻至多 1 格被同一丈夫占据）。"
                f"由断环公式得 $R(C_{{{2*n}}},x) = {poly_str}$。</li>"
                f"<li><strong>代入恰好命中反演公式计算 $h_1$（展开每一项）：</strong>"
                f"由广义容斥（命中多项式 $H(t)=\\sum_{{k=0}}^{n} r_k(n-k)!(t-1)^k$），恰好命中 $t=1$ 格的排法数为"
                f"{hit_tbl}"
                f"<div class=\"formula-box\">$$h_1 = \\sum_{{k=1}}^{{{n}}} (-1)^{{k-1}}\\binom{{k}}{{1}} r_k ({n}-k)! = {signed_series(sym_items)}$$"
                f"$$= {signed_series(val_items)} = {mfmt(ht)}$$</div></li>"
                f"<li><strong>乘法原理汇总：</strong>"
                f"$$N = ({n}-1)!\\cdot h_1 = {mfmt(fn1)} \\times {mfmt(ht)} = \\mathbf{{{mfmt(ans)}}}.$$</li>"
                "</ol>"
            ),
            "check_html": (
                f"全命中分布守恒验算：$n={n}$ 的 $C_{{{2*n}}}$ 完整命中分布为 {dist_str}，"
                f"总和 $\\sum_{{j=0}}^{n} h_j = {mfmt(sum(hits_all))} = {n}!$，严格守恒！"
                + ("（特别注意 $n=3$ 时 $h_1=0$：3 对夫妻男女交替不可能恰好只有 1 对相邻！）" if n == 3 else "")
            ),
        })
        seq += 1

    # 2) 恰好 t=2 对夫妻相邻 (n = 4, 5)
    for n in (4, 5):
        t = 2
        coeffs = [r_cycle_2n(n, k) for k in range(n + 1)]
        poly_str = fmt_poly(coeffs)
        ht = menage_hit(n, t)
        fn1 = fact(n - 1)
        ans = c1f_exact_t_ans(n, t)
        hits_all = [menage_hit(n, j) for j in range(n + 1)]

        sym_items = []
        val_items = []
        t_rows = []
        for k in range(t, n + 1):
            sgn = 1 if (k - t) % 2 == 0 else -1
            sign_ch = "+" if sgn > 0 else "-"
            ck = comb(k, t)
            rk = coeffs[k]
            fnk = fact(n - k)
            term = ck * rk * fnk
            sym_items.append((sgn, f"\\binom{{{k}}}{{{t}}}\\cdot {mfmt(rk)}\\cdot {n-k}!"))
            val_items.append((sgn, mfmt(term)))
            t_rows.append(
                f"<tr><td>${k}$</td><td>${mfmt(ck)}$</td><td>${mfmt(rk)}$</td>"
                f"<td>${n-k}!={mfmt(fnk)}$</td><td class=\"right\">${sign_ch}{mfmt(term)}$</td></tr>"
            )
        t_rows.append(
            f"<tr class=\"sum-row\"><td colspan=\"4\">命中反演代数和 $h_2$</td>"
            f"<td class=\"right\">${mfmt(ht)}$</td></tr>"
        )
        hit_tbl = (
            '<table class="term-table">'
            '<thead><tr><th>$k$</th><th>$\\binom{k}{2}$</th><th>$r_k(C_{'
            f'{2*n}}})$</th><th>$(n-k)!$</th><th class="right">$(-1)^{{k-2}}\\binom{{k}}{{2}}r_k(n-k)!$</th></tr></thead>'
            f'<tbody>{"".join(t_rows)}</tbody></table>'
        )
        dist_str = "$" + ",\\; ".join(f"h_{j}={mfmt(hits_all[j])}" for j in range(n + 1)) + "$"

        probs.append({
            "id": f"C1F-0{seq}",
            "module": MODULE,
            "module_title": MODULE_TITLE,
            "subfamily": "C1F · 高危变式（恰 t 对相邻 / 单侧禁邻）",
            "layout": "single",
            "params_tag": f"n={n} 对 | 男女交替无编号圆桌 | 恰好 t=2 对相邻",
            "title": f"{n} 对夫妻男女交替围坐无编号圆桌（恰好 2 对夫妻相邻）",
            "source_ref": f"Ménage 命中反演二阶变式（n={n}, t=2）",
            "answer_short": fmt(ans),
            "statement_html": (
                f"现有 ${n}$ 对夫妻围坐一张<strong>无编号圆桌</strong>（仅去旋转），要求<strong>男女严格交替</strong>，"
                f"且<strong>恰好有 $t=2$ 对夫妻相邻</strong>（其余 ${n-2}$ 对夫妻均不相邻）。求满足条件的排法数。"
            ),
            "visual_svg": svg_menage_pair(n, numbered=False, highlight_hit=2),
            "visual_caption": f"图 C1F-0{seq}：在环形禁格棋盘 $C_{{{2*n}}}$ 中求恰好命中 $t=2$ 个禁格（绿星示意）的排列数 $h_2$，再乘女士圆排列 $({n-1})!$。",
            "steps_html": (
                '<ol class="step-list">'
                f"<li><strong>先排女士：</strong>固定 $W_1$ 消去旋转，其余 ${n-1}$ 位女士自由排布，共 $({n}-1)! = {mfmt(fn1)}$ 种。</li>"
                f"<li><strong>写出环形棋盘 $C_{{{2*n}}}$ 完整系数：</strong>"
                f"由式 (6.2)/(6.3) 断环公式 $r_k(C_{{{2*n}}}) = \\frac{{{2*n}}}{{{2*n}-k}}\\binom{{{2*n}-k}}{{k}}$ 得"
                f" $R(C_{{{2*n}}},x) = {poly_str}$。</li>"
                f"<li><strong>代入命中反演公式逐项求 $h_2$：</strong>"
                f"{hit_tbl}"
                f"<div class=\"formula-box\">$$h_2 = \\sum_{{k=2}}^{{{n}}} (-1)^{{k-2}}\\binom{{k}}{{2}} r_k ({n}-k)! = {signed_series(sym_items)}$$"
                f"$$= {signed_series(val_items)} = {mfmt(ht)}$$</div></li>"
                f"<li><strong>乘法原理汇总：</strong>"
                f"$$N = ({n}-1)!\\cdot h_2 = {mfmt(fn1)} \\times {mfmt(ht)} = \\mathbf{{{mfmt(ans)}}}.$$</li>"
                "</ol>"
            ),
            "check_html": (
                f"全命中分布守恒验算：$n={n}$ 的完整命中分布 {dist_str}，和为 ${mfmt(sum(hits_all))} = {n}!$。"
                f" 考场提示：千万不可按「先选 2 对相邻再把剩下当 $U_{{n-2}}$」硬拼——因为选出的 2 对相邻夫妻会打破其余空位的环形对称性，必须用命中反演 $h_2$！"
            ),
        })
        seq += 1

    # 3) 单侧禁邻退化错排 (n = 4, 5)
    for n in (4, 5):
        dn = derangement_D(n)
        fn1 = fact(n - 1)
        ans = c1f_oneside_ans(n)
        un = menage_U(n)

        sym_items = []
        val_items = []
        d_rows = []
        for k in range(n + 1):
            sgn = 1 if k % 2 == 0 else -1
            sign_ch = "+" if sgn > 0 else "-"
            ck = comb(n, k)
            fnk = fact(n - k)
            term = ck * fnk
            sym_items.append((sgn, f"\\binom{{{n}}}{{{k}}}\\cdot {n-k}!"))
            val_items.append((sgn, mfmt(term)))
            d_rows.append(
                f"<tr><td>${k}$</td><td>${mfmt(ck)}$</td><td>${n-k}!={mfmt(fnk)}$</td>"
                f"<td class=\"right\">${sign_ch}{mfmt(term)}$</td></tr>"
            )
        d_rows.append(
            f"<tr class=\"sum-row\"><td colspan=\"3\">错排数 $D_{n}$</td>"
            f"<td class=\"right\">${mfmt(dn)}$</td></tr>"
        )
        d_tbl = (
            '<table class="term-table">'
            f'<thead><tr><th>$k$</th><th>$r_k=\\binom{{{n}}}{{k}}$</th><th>$({n}-k)!$</th>'
            f'<th class="right">$(-1)^k r_k({n}-k)!$</th></tr></thead>'
            f'<tbody>{"".join(d_rows)}</tbody></table>'
        )
        poly_diag = fmt_poly([comb(n, k) for k in range(n + 1)])

        probs.append({
            "id": f"C1F-0{seq}",
            "module": MODULE,
            "module_title": MODULE_TITLE,
            "subfamily": "C1F · 高危变式（恰 t 对相邻 / 单侧禁邻）",
            "layout": "single",
            "params_tag": f"n={n} 对 | 男女交替无编号圆桌 | 单侧禁邻(退化错排)",
            "title": f"{n} 对夫妻男女交替围坐（单侧禁邻退化错排陷阱）",
            "source_ref": f"Ménage 单侧禁邻退化经典陷阱（n={n}）",
            "answer_short": fmt(ans),
            "statement_html": (
                f"现有 ${n}$ 对夫妻围坐一张<strong>无编号圆桌</strong>（仅去旋转），要求<strong>男女严格交替</strong>，"
                f"且<strong>仅禁止每位丈夫坐在自己妻子的顺时针紧邻一侧</strong>（允许坐在妻子逆时针一侧！）。"
                f"求满足条件的全部排法数。"
            ),
            "visual_svg": svg_menage_pair(n, numbered=False, one_sided=True),
            "visual_caption": f"图 C1F-0{seq}：仅禁单侧后，每位丈夫 $H_i$ 只禁坐 $g_i$（1 个禁格），禁区从偶环 $C_{{{2*n}}}$ 退化为 ${n}$ 个互不同行同列的主对角禁格！",
            "steps_html": (
                '<ol class="step-list">'
                f"<li><strong>先排女士消去旋转：</strong>固定 $W_1$ 消去旋转，其余 ${n-1}$ 位女士有 $({n}-1)! = {mfmt(fn1)}$ 种坐法，"
                f"女士顺时针右侧对应的空位依次记为 $g_1, g_2, \\dots, g_{n}$。</li>"
                f"<li><strong>审题破局（单侧禁邻 $\\neq$ 偶环 $C_{{{2*n}}}$）：</strong>每位丈夫 $H_i$ 仅被禁止坐在妻子 $W_i$ 顺时针一侧（即仅禁 $g_i$，可坐 $g_{{i-1}}$）。"
                f"因此 ${n}\\times {n}$ 棋盘只有主对角线上的 ${n}$ 个禁格 $(H_1,g_1),\\dots,(H_{n},g_{n})$，彼此互不同行同列！</li>"
                f"<li><strong>式 (6.4) 独立分块求棋盘多项式：</strong>每个单格多项式为 $(1+x)$，共 ${n}$ 个互不冲突的独立块，故"
                f"<div class=\"formula-box\">$$R(C, x) = \\prod_{{i=1}}^{{{n}}} (1+x) = (1+x)^{n} = {poly_diag},\\quad r_k = \\binom{{{n}}}{{k}}.$$</div></li>"
                f"<li><strong>式 (6.5) 退化为经典错排 $D_{n}$ 并逐项展开：</strong>"
                f"{d_tbl}"
                f"<div class=\"formula-box\">$$D_{n} = \\sum_{{k=0}}^{{{n}}} (-1)^k \\binom{{{n}}}{{k}} ({n}-k)! = {signed_series(sym_items)} = {signed_series(val_items)} = {mfmt(dn)}$$</div></li>"
                f"<li><strong>乘法原理汇总：</strong>"
                f"$$N = ({n}-1)!\\cdot D_{n} = {mfmt(fn1)} \\times {mfmt(dn)} = \\mathbf{{{mfmt(ans)}}}.$$</li>"
                "</ol>"
            ),
            "check_html": (
                f"双侧 vs 单侧高危对照：双侧禁邻（标准 Ménage，C1A）为 $({n-1})!U_{n} = {mfmt(fn1)}\\times {mfmt(un)} = {mfmt(fn1 * un)}$；"
                f"本题单侧禁邻退化为错排 $({n-1})!D_{n} = {mfmt(fn1)}\\times {mfmt(dn)} = {mfmt(ans)}$（大了 ${ans / (fn1 * un):.2f}$ 倍）。"
                f" 考场务必看清题干是「不能相邻（双侧）」还是「不能坐右侧/左侧（单侧）」！"
            ),
        })
        seq += 1

    return probs


def generate_problems() -> list[dict[str, Any]]:
    """返回全部 38 道 C1 夫妻围坐问题."""
    verify_all_formulas()
    problems = (
        _gen_c1a()
        + _gen_c1b()
        + _gen_c1c()
        + _gen_c1d()
        + _gen_c1e()
        + _gen_c1f()
    )
    assert len(problems) == 38, f"Expected 38 C1 problems, got {len(problems)}"
    return problems


if __name__ == "__main__":
    probs = generate_problems()
    print(f"C1 verified: {len(probs)} problems")
    for p in probs:
        print(f"  {p['id']:7s} | {p['params_tag']:36s} | ans = {p['answer_short']}")
