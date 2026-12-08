#!/usr/bin/env python3
"""Generate Vol.1/Full Handbook problems for C8:
C8 · 基础计数、九人六入口、格路反射、Prüfer 与字典序（共 56 题）

Subfamilies:
- C8A: 九人六入口（有序队列隔板）与球盒全口径笛卡尔积（14 题，double，7 页）
- C8B: 格路反射法 & Catalan 买票/出栈全参数笛卡尔积（14 题，single，14 页，含精确矢量网格反射 SVG）
- C8C: 含 0/含 1 整数 & 余数分类（12 题，double，6 页）
- C8D: Prüfer 编解码与指定度数树计数（8 题，single，8 页，含高清标号树/槽位 SVG）
- C8E: 字典序下一排列 & 康托展开正反求（8 题，double，4 页）

Every single mathematical answer is computed and cross-verified by independent
Python DP / brute-force enumeration / bidirectional encoders-decoders via `assert`.
"""

from __future__ import annotations

import itertools
import math
import re
import xml.etree.ElementTree as ET
from collections import Counter, deque
from typing import Any


MODULE_ID = "C8"
MODULE_TITLE = "C8 · 基础计数、九人六入口、格路反射、Prüfer 与字典序"


# =============================================================================
# 1. Exact Mathematical Primitives & Cross-Verification Engines
# =============================================================================


def fmt_int(n: int) -> str:
    """Format integer cleanly (with thin-space/plain digits for readability)."""
    return f"{n:,}" if abs(n) >= 100000 else str(n)


def fmt_plain(n: int) -> str:
    return str(n)


def stirling2_dp(n: int, m: int) -> int:
    """Compute S(n, m) via recurrence S(n, m) = S(n-1, m-1) + m * S(n-1, m)."""
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    dp[0][0] = 1
    for i in range(1, n + 1):
        for j in range(1, min(i, m) + 1):
            dp[i][j] = dp[i - 1][j - 1] + j * dp[i - 1][j]
    return dp[n][m]


def surjection_pie(n: int, m: int) -> tuple[int, list[tuple[int, int, int, int]]]:
    """Compute onto functions sum_{k=0}^m (-1)^k C(m,k) (m-k)^n and return terms.

    Each term tuple: (k, sign, binom(m, k), (m-k)^n).
    Verified against m! * S(n, m) from independent DP.
    """
    terms: list[tuple[int, int, int, int]] = []
    total = 0
    for k in range(m + 1):
        sgn = 1 if k % 2 == 0 else -1
        c = math.comb(m, k)
        pw = (m - k) ** n
        total += sgn * c * pw
        terms.append((k, sgn, c, pw))
    expected = math.factorial(m) * stirling2_dp(n, m)
    assert total == expected, f"Surjection mismatch for ({n},{m}): {total} != {expected}"
    if m ** n <= 20000:
        bf = sum(1 for tup in itertools.product(range(m), repeat=n) if len(set(tup)) == m)
        assert total == bf, f"Brute-force surjection mismatch for ({n},{m})"
    return total, terms


def compositions_count_dp(n: int, m: int, allow_empty: bool) -> int:
    """Independent 2D DP for compositions of n into m parts (nonneg or positive)."""
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    dp[0][0] = 1
    lo = 0 if allow_empty else 1
    for i in range(1, m + 1):
        for s in range(n + 1):
            dp[i][s] = sum(dp[i - 1][s - x] for x in range(lo, s + 1))
    return dp[m][n]


def lattice_dp(a: int, b: int, mode: str, k: int = 1) -> int:
    """Exact 2D DP counting monotone paths (0,0)->(a,b) under boundary constraints.

    - mode == 'weak':    every point satisfies y <= x (forbidden y = x + 1)
    - mode == 'strict':  after (0,0), every point satisfies y < x (forbidden y = x)
    - mode == 'shifted': every point satisfies y <= x + k - 1 (forbidden y = x + k)
    """
    dp = [[0] * (b + 1) for _ in range(a + 1)]
    dp[0][0] = 1
    for x in range(a + 1):
        for y in range(b + 1):
            if x == 0 and y == 0:
                continue
            if mode == "weak":
                allowed = y <= x
            elif mode == "strict":
                allowed = y < x
            elif mode == "shifted":
                allowed = y <= x + k - 1
            else:
                raise ValueError(f"Unknown lattice mode: {mode}")
            if not allowed:
                dp[x][y] = 0
            else:
                val = 0
                if x > 0:
                    val += dp[x - 1][y]
                if y > 0:
                    val += dp[x][y - 1]
                dp[x][y] = val
    return dp[a][b]


def prufer_decode(code: list[int]) -> tuple[list[tuple[int, int]], list[dict[str, Any]]]:
    """Decode Prüfer sequence of length n-2 into labeled tree edges on {1..n}."""
    n = len(code) + 2
    pool = set(range(1, n + 1))
    rem = list(code)
    edges: list[tuple[int, int]] = []
    trace: list[dict[str, Any]] = []
    for step_idx in range(1, n - 1):
        rem_set = set(rem)
        avail_leaves = sorted(v for v in pool if v not in rem_set)
        leaf = avail_leaves[0]
        partner = rem[0]
        edge = (min(leaf, partner), max(leaf, partner))
        edges.append(edge)
        trace.append(
            {
                "step": step_idx,
                "pool": sorted(pool),
                "rem_before": list(rem),
                "avail_leaves": avail_leaves,
                "leaf": leaf,
                "partner": partner,
                "edge": (leaf, partner),
            }
        )
        pool.remove(leaf)
        rem.pop(0)
    u, v = sorted(pool)
    edges.append((u, v))
    trace.append(
        {
            "step": n - 1,
            "pool": [u, v],
            "rem_before": [],
            "avail_leaves": [u, v],
            "leaf": u,
            "partner": v,
            "edge": (u, v),
            "final": True,
        }
    )
    return edges, trace


def prufer_encode(n: int, edges: list[tuple[int, int]]) -> tuple[list[int], list[dict[str, Any]]]:
    """Encode labeled tree on {1..n} into Prüfer code by removing minimum leaf."""
    adj: dict[int, set[int]] = {v: set() for v in range(1, n + 1)}
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)
    active = set(range(1, n + 1))
    code: list[int] = []
    trace: list[dict[str, Any]] = []
    for step_idx in range(1, n - 1):
        leaves = sorted(v for v in active if len(adj[v]) == 1)
        leaf = leaves[0]
        nbr = next(iter(adj[leaf]))
        code.append(nbr)
        trace.append(
            {
                "step": step_idx,
                "leaves": leaves,
                "removed": leaf,
                "neighbor": nbr,
                "code_so_far": list(code),
            }
        )
        adj[nbr].remove(leaf)
        del adj[leaf]
        active.remove(leaf)
    return code, trace


def verify_tree_and_prufer(n: int, edges: list[tuple[int, int]], code: list[int]) -> dict[int, int]:
    """Strictly verify connectivity, acyclicity, degree == count+1, and encode(decode(P)) == P."""
    assert len(code) == n - 2
    assert len(edges) == n - 1
    adj: dict[int, set[int]] = {v: set() for v in range(1, n + 1)}
    for u, v in edges:
        assert 1 <= u <= n and 1 <= v <= n and u != v
        adj[u].add(v)
        adj[v].add(u)
    # BFS connectivity check (n vertices, n-1 edges, connected => acyclic tree)
    vis = {1}
    q = deque([1])
    while q:
        cur = q.popleft()
        for nb in adj[cur]:
            if nb not in vis:
                vis.add(nb)
                q.append(nb)
    assert len(vis) == n, f"Graph is not connected! Visited {vis}"
    # Degree check: deg(v) == count_in_code(v) + 1
    cnt = Counter(code)
    degs = {v: len(adj[v]) for v in range(1, n + 1)}
    for v in range(1, n + 1):
        assert degs[v] == cnt[v] + 1, f"Degree mismatch at v={v}: deg={degs[v]}, cnt+1={cnt[v]+1}"
    # Bidirectional encode/decode check
    dec_edges, _ = prufer_decode(code)
    assert set(tuple(sorted(e)) for e in dec_edges) == set(tuple(sorted(e)) for e in edges)
    enc_code, _ = prufer_encode(n, edges)
    assert enc_code == code, f"Re-encode mismatch: {enc_code} != {code}"
    return degs


def cantor_rank(perm: list[int]) -> tuple[int, list[int]]:
    """Compute 0-based Cantor rank and Lehmer code (c_1, ..., c_n) of perm of {1..n}."""
    n = len(perm)
    assert sorted(perm) == list(range(1, n + 1))
    coeffs: list[int] = []
    rank = 0
    for i in range(n):
        c_i = sum(1 for j in range(i + 1, n) if perm[j] < perm[i])
        coeffs.append(c_i)
        rank += c_i * math.factorial(n - 1 - i)
    return rank, coeffs


def cantor_unrank(n: int, rank0: int) -> tuple[list[int], list[int], list[dict[str, Any]]]:
    """Compute permutation of {1..n} from 0-based rank0; return (perm, coeffs, steps)."""
    assert 0 <= rank0 < math.factorial(n)
    pool = list(range(1, n + 1))
    rem = rank0
    perm: list[int] = []
    coeffs: list[int] = []
    steps: list[dict[str, Any]] = []
    for i in range(n):
        f = math.factorial(n - 1 - i)
        q, r = divmod(rem, f)
        picked = pool[q]
        steps.append(
            {
                "pos": i + 1,
                "rem_in": rem,
                "fact_k": n - 1 - i,
                "fact_val": f,
                "q": q,
                "r": r,
                "pool_before": list(pool),
                "picked": picked,
            }
        )
        coeffs.append(q)
        perm.append(picked)
        pool.pop(q)
        rem = r
    # Bidirectional check
    r_chk, c_chk = cantor_rank(perm)
    assert r_chk == rank0 and c_chk == coeffs
    return perm, coeffs, steps


def next_lex_perm(perm: list[int]) -> tuple[list[int] | None, dict[str, Any]]:
    """Standard 4-step next lexicographic permutation algorithm + full trace."""
    a = list(perm)
    n = len(a)
    # Step 1: rightmost i with a[i] < a[i+1]
    pivot = -1
    for i in range(n - 2, -1, -1):
        if a[i] < a[i + 1]:
            pivot = i
            break
    if pivot == -1:
        return None, {"is_last": True}
    # Step 2: rightmost j > pivot with a[j] > a[pivot]
    swap_idx = -1
    for j in range(n - 1, pivot, -1):
        if a[j] > a[pivot]:
            swap_idx = j
            break
    b = list(a)
    b[pivot], b[swap_idx] = b[swap_idx], b[pivot]
    after_swap = list(b)
    b[pivot + 1 :] = reversed(b[pivot + 1 :])
    # Verify rank(next) == rank(curr) + 1
    r_cur, _ = cantor_rank(a)
    r_nxt, _ = cantor_rank(b)
    assert r_nxt == r_cur + 1, f"Next perm rank mismatch: {r_nxt} != {r_cur}+1"
    u_nxt, _, _ = cantor_unrank(n, r_cur + 1)
    assert u_nxt == b
    return b, {
        "is_last": False,
        "pivot_idx": pivot,  # 0-based
        "pivot_val": a[pivot],
        "suffix_before": a[pivot + 1 :],
        "swap_val": a[swap_idx],
        "after_swap": after_swap,
        "suffix_after_swap": after_swap[pivot + 1 :],
        "suffix_reversed": b[pivot + 1 :],
        "result": b,
    }


def fmt_perm(p: list[int]) -> str:
    return "".join(str(x) for x in p) if len(p) >= 8 else "(" + ",".join(str(x) for x in p) + ")"


# =============================================================================
# 2. SVG Generators (C8B Lattice Reflection & C8D Labeled Trees / Slots)
# =============================================================================


def render_lattice_svg(a: int, b: int, mode: str, k: int = 1) -> str:
    """Render high-precision coordinate grid SVG for lattice reflection method.

    Visual specification:
    - Allowed boundary line: green dashed (#059669)
    - Forbidden line: red dashed (#dc2626)
    - Sample bad path prefix (start -> first-hit P): solid red (#dc2626)
    - Mirrored prefix (mirror -> P): solid blue (#2563eb)
    - Common suffix (P -> end): solid slate (#475569)
    - First-hit point P: gold circle (#f59e0b)
    - End point (a,b): black circle (#0f172a)
    """
    if mode == "weak":
        x_min, x_max = -1, a
        y_min, y_max = 0, b
        start = (0, 0)
        mirror = (-1, 1)
        # First hit on y = x + 1: (0,0)->(1,0)->(1,1)->(1,2)
        bad_prefix = [(0, 0), (1, 0), (1, 1), (1, 2)]
        refl_fn = lambda pt: (pt[1] - 1, pt[0] + 1)
        allowed_fn = lambda x, y: y <= x
        forb_fn = lambda x, y: y == x + 1
        allow_label = "y = x"
        forb_label = "y = x + 1"
        forced_step = None
        allow_offset = 0
        forb_offset = 1
    elif mode == "strict":
        x_min, x_max = 0, a
        y_min, y_max = 0, b
        start = (1, 0)
        mirror = (0, 1)
        forced_step = [(0, 0), (1, 0)]
        # Bad prefix from (1,0) hitting y = x for first time at (2,2)
        bad_prefix = [(1, 0), (2, 0), (2, 1), (2, 2)]
        refl_fn = lambda pt: (pt[1], pt[0])
        allowed_fn = lambda x, y: y < x
        forb_fn = lambda x, y: y == x
        allow_label = "y = x - 1"
        forb_label = "y = x"
        allow_offset = -1
        forb_offset = 0
    elif mode == "shifted":
        x_min, x_max = -k, a
        y_min, y_max = 0, max(b, k)
        start = (0, 0)
        mirror = (-k, k)
        forced_step = None
        # First hit on y = x + k at (1, k + 1)
        bad_prefix = [(0, 0), (1, 0)] + [(1, y) for y in range(1, k + 2)]
        refl_fn = lambda pt: (pt[1] - k, pt[0] + k)
        allowed_fn = lambda x, y: y <= x + k - 1
        forb_fn = lambda x, y: y == x + k
        allow_label = f"y = x + {k - 1}"
        forb_label = f"y = x + {k}"
        allow_offset = k - 1
        forb_offset = k
    else:
        raise ValueError(mode)

    mirror_prefix = [refl_fn(pt) for pt in bad_prefix]
    hit_p = bad_prefix[-1]

    # Build clean suffix from hit_p to (a, b): step right until a-1, then up to b, then right to a
    suffix = [hit_p]
    cx, cy = hit_p
    # Alternate slightly or move right to max(cx, a-1), up to b, right to a
    mid_x = max(cx, a - 1) if cy < b else a
    while cx < mid_x:
        cx += 1
        suffix.append((cx, cy))
    while cy < b:
        cy += 1
        suffix.append((cx, cy))
    while cx < a:
        cx += 1
        suffix.append((cx, cy))

    # Strict geometric verification of our concrete bad path & reflection!
    for p0, p1 in zip(bad_prefix, bad_prefix[1:]):
        assert (p1[0] - p0[0], p1[1] - p0[1]) in ((1, 0), (0, 1))
    for pt in bad_prefix[:-1]:
        assert allowed_fn(pt[0], pt[1]), f"Prefix point {pt} violated allowed region"
    assert forb_fn(hit_p[0], hit_p[1]), f"Hit point {hit_p} not on forbidden line"
    assert mirror_prefix[0] == mirror and mirror_prefix[-1] == hit_p
    for p0, p1 in zip(mirror_prefix, mirror_prefix[1:]):
        assert (p1[0] - p0[0], p1[1] - p0[1]) in ((1, 0), (0, 1))
    assert suffix[0] == hit_p and suffix[-1] == (a, b)
    for p0, p1 in zip(suffix, suffix[1:]):
        assert (p1[0] - p0[0], p1[1] - p0[1]) in ((1, 0), (0, 1))

    # Canvas geometry: viewBox 560 x 186, plot area x:[30..366], y:[16..158]
    W, H = 560, 186
    plot_x0, plot_x1 = 32.0, 362.0
    plot_y0, plot_y1 = 16.0, 156.0
    dx_span = max(1, x_max - x_min)
    dy_span = max(1, y_max - y_min)
    cell = min((plot_x1 - plot_x0) / dx_span, (plot_y1 - plot_y0) / dy_span)
    grid_w = cell * dx_span
    grid_h = cell * dy_span
    ox = plot_x0 + (plot_x1 - plot_x0 - grid_w) / 2.0
    oy = plot_y0 + (plot_y1 - plot_y0 - grid_h) / 2.0 + grid_h  # y=y_min sits at oy

    def to_px(gx: float, gy: float) -> tuple[float, float]:
        return (ox + (gx - x_min) * cell, oy - (gy - y_min) * cell)

    def clip_diag(offset: int) -> tuple[tuple[float, float], tuple[float, float]] | None:
        """Clip line y = x + offset to grid box [x_min, x_max] x [y_min, y_max]."""
        x_lo = max(float(x_min), float(y_min - offset))
        x_hi = min(float(x_max), float(y_max - offset))
        if x_lo > x_hi:
            return None
        return (x_lo, x_lo + offset), (x_hi, x_hi + offset)

    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
        '<rect x="0" y="0" width="560" height="186" rx="6" fill="#ffffff"/>',
        '<rect x="6" y="6" width="372" height="174" rx="5" fill="#f8fafc" stroke="#e2e8f0" stroke-width="0.9"/>',
    ]

    # Grid lines
    for gx in range(x_min, x_max + 1):
        px1, py1 = to_px(gx, y_min)
        px2, py2 = to_px(gx, y_max)
        sw = "1.2" if gx == 0 else "0.7"
        col = "#64748b" if gx == 0 else "#dbe4ee"
        parts.append(f'<line x1="{px1:.1f}" y1="{py1:.1f}" x2="{px2:.1f}" y2="{py2:.1f}" stroke="{col}" stroke-width="{sw}"/>')
        parts.append(
            f'<text x="{px1:.1f}" y="{oy + 12:.1f}" text-anchor="middle" font-size="8.2" '
            f'fill="#475569" font-family="sans-serif">{gx}</text>'
        )
    for gy in range(y_min, y_max + 1):
        px1, py1 = to_px(x_min, gy)
        px2, py2 = to_px(x_max, gy)
        sw = "1.2" if gy == 0 else "0.7"
        col = "#64748b" if gy == 0 else "#dbe4ee"
        parts.append(f'<line x1="{px1:.1f}" y1="{py1:.1f}" x2="{px2:.1f}" y2="{py2:.1f}" stroke="{col}" stroke-width="{sw}"/>')
        parts.append(
            f'<text x="{ox - 7:.1f}" y="{py1 + 3:.1f}" text-anchor="end" font-size="8.2" '
            f'fill="#475569" font-family="sans-serif">{gy}</text>'
        )

    # Allowed boundary line (green dashed)
    seg_allow = clip_diag(allow_offset)
    if seg_allow is not None:
        (ax1, ay1), (ax2, ay2) = seg_allow
        p1x, p1y = to_px(ax1, ay1)
        p2x, p2y = to_px(ax2, ay2)
        parts.append(
            f'<line x1="{p1x:.1f}" y1="{p1y:.1f}" x2="{p2x:.1f}" y2="{p2y:.1f}" '
            'stroke="#059669" stroke-width="1.8" stroke-dasharray="5,3"/>'
        )
        # Label near top-right end of allowed line
        parts.append(
            f'<text x="{min(365.0, p2x + 4):.1f}" y="{max(14.0, p2y + 9):.1f}" font-size="8" '
            f'font-weight="700" fill="#047857" font-family="sans-serif">{allow_label}</text>'
        )

    # Forbidden line (red dashed)
    seg_forb = clip_diag(forb_offset)
    if seg_forb is not None:
        (fx1, fy1), (fx2, fy2) = seg_forb
        p1x, p1y = to_px(fx1, fy1)
        p2x, p2y = to_px(fx2, fy2)
        parts.append(
            f'<line x1="{p1x:.1f}" y1="{p1y:.1f}" x2="{p2x:.1f}" y2="{p2y:.1f}" '
            'stroke="#dc2626" stroke-width="1.9" stroke-dasharray="5,3"/>'
        )
        parts.append(
            f'<text x="{max(14.0, p2x - 2):.1f}" y="{max(13.0, p2y - 4):.1f}" text-anchor="end" '
            f'font-size="8" font-weight="700" fill="#b91c1c" font-family="sans-serif">禁线 {forb_label}</text>'
        )

    def poly_str(pts: list[tuple[int, int]]) -> str:
        return " ".join(f"{to_px(x, y)[0]:.1f},{to_px(x, y)[1]:.1f}" for x, y in pts)

    # Forced first step for strict boundary
    if forced_step is not None:
        parts.append(
            f'<polyline points="{poly_str(forced_step)}" fill="none" stroke="#0f766e" '
            'stroke-width="3.0" stroke-linecap="round"/>'
        )

    # Common suffix (P -> end)
    parts.append(
        f'<polyline points="{poly_str(suffix)}" fill="none" stroke="#475569" '
        'stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>'
    )
    # Mirrored prefix (mirror -> P) in solid blue
    parts.append(
        f'<polyline points="{poly_str(mirror_prefix)}" fill="none" stroke="#2563eb" '
        'stroke-width="2.7" stroke-linecap="round" stroke-linejoin="round"/>'
    )
    # Original bad prefix (start -> P) in solid red
    parts.append(
        f'<polyline points="{poly_str(bad_prefix)}" fill="none" stroke="#dc2626" '
        'stroke-width="2.7" stroke-linecap="round" stroke-linejoin="round"/>'
    )

    # Highlight key points
    def dot(pt: tuple[int, int], fill: str, stroke: str, r: float = 4.2) -> None:
        px, py = to_px(pt[0], pt[1])
        parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="1.3"/>')

    # Origin (0,0)
    dot((0, 0), "#ffffff", "#0f172a", 3.8)
    o_px, o_py = to_px(0, 0)
    parts.append(
        f'<text x="{o_px - 3:.1f}" y="{o_py + 12:.1f}" text-anchor="end" font-size="7.6" '
        'font-weight="700" fill="#0f172a" font-family="sans-serif">O(0,0)</text>'
    )
    if forced_step is not None:
        dot((1, 0), "#0f766e", "#064e3b", 4.0)
        s_px, s_py = to_px(1, 0)
        parts.append(
            f'<text x="{s_px + 4:.1f}" y="{s_py + 12:.1f}" font-size="7.6" '
            'font-weight="700" fill="#0f766e" font-family="sans-serif">S(1,0)</text>'
        )

    # Mirror point
    dot(mirror, "#2563eb", "#1e3a8a", 4.3)
    m_px, m_py = to_px(mirror[0], mirror[1])
    parts.append(
        f'<text x="{m_px + 5:.1f}" y="{m_py - 5:.1f}" font-size="7.8" '
        f'font-weight="700" fill="#1d4ed8" font-family="sans-serif">M({mirror[0]},{mirror[1]})</text>'
    )

    # First-hit point P (gold)
    dot(hit_p, "#f59e0b", "#92400e", 4.7)
    p_px, p_py = to_px(hit_p[0], hit_p[1])
    parts.append(
        f'<text x="{p_px + 6:.1f}" y="{p_py - 5:.1f}" font-size="8.0" '
        f'font-weight="800" fill="#b45309" font-family="sans-serif">P({hit_p[0]},{hit_p[1]})</text>'
    )

    # End point (a,b) (black)
    dot((a, b), "#0f172a", "#ffffff", 4.7)
    e_px, e_py = to_px(a, b)
    parts.append(
        f'<text x="{e_px - 4:.1f}" y="{e_py - 6:.1f}" text-anchor="end" font-size="8.2" '
        f'font-weight="800" fill="#0f172a" font-family="sans-serif">E({a},{b})</text>'
    )

    # Right legend panel (x: 386..554)
    parts.append('<rect x="386" y="6" width="168" height="174" rx="5" fill="#f8fafc" stroke="#cbd5e1" stroke-width="0.9"/>')
    parts.append('<text x="396" y="23" font-size="9.2" font-weight="800" fill="#0f172a" font-family="sans-serif">首次碰线镜像图例</text>')
    parts.append('<line x1="396" y1="28" x2="544" y2="28" stroke="#cbd5e1" stroke-width="0.8"/>')

    legend_rows = [
        ("dash", "#059669", f"允许边界：{allow_label}"),
        ("dash", "#dc2626", f"首碰禁线：{forb_label}"),
        ("solid", "#dc2626", "原坏路前缀（起点→P）"),
        ("solid", "#2563eb", f"镜像前缀 M({mirror[0]},{mirror[1]})→P"),
        ("solid", "#475569", f"共用后缀 P→E({a},{b})"),
    ]
    ly = 43
    for kind, col, txt in legend_rows:
        if kind == "dash":
            parts.append(f'<line x1="396" y1="{ly - 3}" x2="418" y2="{ly - 3}" stroke="{col}" stroke-width="2.0" stroke-dasharray="4,2"/>')
        else:
            parts.append(f'<line x1="396" y1="{ly - 3}" x2="418" y2="{ly - 3}" stroke="{col}" stroke-width="2.6"/>')
        parts.append(f'<text x="424" y="{ly}" font-size="7.8" fill="#1e293b" font-family="sans-serif">{txt}</text>')
        ly += 17

    # Key points legend
    parts.append(f'<circle cx="407" cy="{ly - 3}" r="4.0" fill="#f59e0b" stroke="#92400e" stroke-width="1.1"/>')
    parts.append(f'<text x="424" y="{ly}" font-size="7.8" fill="#1e293b" font-family="sans-serif">首次碰线点 P({hit_p[0]},{hit_p[1]})</text>')
    ly += 16
    parts.append(f'<circle cx="407" cy="{ly - 3}" r="4.0" fill="#0f172a"/>')
    parts.append(f'<text x="424" y="{ly}" font-size="7.8" fill="#1e293b" font-family="sans-serif">目标终点 E({a},{b})</text>')

    # Reflection displacement summary box
    dx_m = a - mirror[0]
    dy_m = b - mirror[1]
    parts.append('<rect x="394" y="148" width="152" height="26" rx="4" fill="#eff6ff" stroke="#bfdbfe" stroke-width="0.8"/>')
    parts.append(
        f'<text x="470" y="159" text-anchor="middle" font-size="7.5" font-weight="700" '
        f'fill="#1e3a8a" font-family="sans-serif">镜像路 M→E：右{dx_m} 上{dy_m}</text>'
    )
    parts.append(
        f'<text x="470" y="170" text-anchor="middle" font-size="7.5" font-weight="700" '
        f'fill="#1d4ed8" font-family="sans-serif">坏路数 = C({dx_m + dy_m}, {dy_m}) = {math.comb(dx_m + dy_m, dy_m)}</text>'
    )

    parts.append("</svg>")
    return "".join(parts)


def render_tree_svg(
    n: int,
    edges: list[tuple[int, int]],
    code: list[int],
    coords: dict[int, tuple[float, float]],
    mode: str,
    step_labels: dict[tuple[int, int], str] | None = None,
    removed_order: dict[int, int] | None = None,
) -> str:
    """Render crisp labeled tree SVG (560x168) with degree & Prüfer verification panel."""
    degs = verify_tree_and_prufer(n, edges, code)
    cnt = Counter(code)
    W, H = 560, 168

    # Check coordinates stay safely inside left canvas [20..365] x [20..148]
    for v in range(1, n + 1):
        vx, vy = coords[v]
        assert 22 <= vx <= 362 and 22 <= vy <= 146, f"Vertex {v} out of bounds: {(vx, vy)}"
    for u in range(1, n + 1):
        for v in range(u + 1, n + 1):
            dist = math.hypot(coords[u][0] - coords[v][0], coords[u][1] - coords[v][1])
            assert dist >= 42.0, f"Vertices {u},{v} too close: {dist:.1f}px"

    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
        '<rect x="0" y="0" width="560" height="168" rx="6" fill="#ffffff"/>',
        '<rect x="6" y="6" width="368" height="156" rx="5" fill="#f8fafc" stroke="#e2e8f0" stroke-width="0.9"/>',
    ]

    # Draw edges first
    for u, v in edges:
        x1, y1 = coords[u]
        x2, y2 = coords[v]
        ekey = (min(u, v), max(u, v))
        is_final = step_labels is not None and step_labels.get(ekey, "") == "末"
        ecol = "#0f766e" if is_final else "#64748b"
        ew = "2.4" if is_final else "1.9"
        parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{ecol}" stroke-width="{ew}"/>')
        if step_labels and ekey in step_labels:
            mx, my = (x1 + x2) / 2.0, (y1 + y2) / 2.0
            lbl = step_labels[ekey]
            parts.append(
                f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="8.2" fill="#ffffff" stroke="{ecol}" stroke-width="1.0"/>'
            )
            parts.append(
                f'<text x="{mx:.1f}" y="{my + 3:.1f}" text-anchor="middle" font-size="7.6" '
                f'font-weight="800" fill="{ecol}" font-family="sans-serif">{lbl}</text>'
            )

    # Draw vertices
    for v in range(1, n + 1):
        vx, vy = coords[v]
        is_leaf = degs[v] == 1
        fill = "#f0fdf4" if is_leaf else "#eff6ff"
        stroke = "#059669" if is_leaf else "#1d4ed8"
        tcol = "#065f46" if is_leaf else "#1e3a8a"
        parts.append(f'<circle cx="{vx:.1f}" cy="{vy:.1f}" r="14.5" fill="{fill}" stroke="{stroke}" stroke-width="2.0"/>')
        parts.append(
            f'<text x="{vx:.1f}" y="{vy + 4.2:.1f}" text-anchor="middle" font-size="11.5" '
            f'font-weight="800" fill="{tcol}" font-family="sans-serif">{v}</text>'
        )
        # Degree badge at bottom-right of vertex
        parts.append(
            f'<text x="{vx + 16:.1f}" y="{vy + 14:.1f}" font-size="7.2" font-weight="700" '
            f'fill="#475569" font-family="sans-serif">d={degs[v]}</text>'
        )
        # Leaf removal step badge at top-right if encoding mode
        if removed_order and v in removed_order:
            ord_idx = removed_order[v]
            parts.append(
                f'<circle cx="{vx + 13:.1f}" cy="{vy - 12:.1f}" r="6.8" fill="#fef3c7" stroke="#b45309" stroke-width="1.0"/>'
            )
            parts.append(
                f'<text x="{vx + 13:.1f}" y="{vy - 9.2:.1f}" text-anchor="middle" font-size="7.2" '
                f'font-weight="800" fill="#92400e" font-family="sans-serif">{ord_idx}</text>'
            )

    # Right summary box (x: 382..554)
    parts.append('<rect x="382" y="6" width="172" height="156" rx="5" fill="#f8fafc" stroke="#cbd5e1" stroke-width="0.9"/>')
    title_txt = "解码还原与度数校验" if mode == "decode" else "逐轮摘叶与度数校验"
    parts.append(f'<text x="392" y="23" font-size="9.0" font-weight="800" fill="#0f172a" font-family="sans-serif">{title_txt}</text>')
    parts.append('<line x1="392" y1="28" x2="544" y2="28" stroke="#cbd5e1" stroke-width="0.8"/>')

    code_str = "(" + ", ".join(str(x) for x in code) + ")"
    parts.append(f'<text x="392" y="43" font-size="8.0" font-weight="700" fill="#1d4ed8" font-family="sans-serif">P = {code_str}</text>')
    parts.append(f'<text x="392" y="56" font-size="7.5" fill="#475569" font-family="sans-serif">阶数 n={n}，边数 {n - 1}，码长 {n - 2}</text>')

    # Legend for vertex colors
    parts.append('<circle cx="398" cy="70" r="5" fill="#eff6ff" stroke="#1d4ed8" stroke-width="1.4"/>')
    parts.append('<text x="408" y="73" font-size="7.4" fill="#1e293b" font-family="sans-serif">内点（码中出现，deg≥2）</text>')
    parts.append('<circle cx="398" cy="84" r="5" fill="#f0fdf4" stroke="#059669" stroke-width="1.4"/>')
    parts.append('<text x="408" y="87" font-size="7.4" fill="#1e293b" font-family="sans-serif">叶子（未现于码，deg=1）</text>')

    # Degree table summary (2 columns)
    parts.append('<rect x="390" y="94" width="156" height="62" rx="4" fill="#ffffff" stroke="#e2e8f0" stroke-width="0.8"/>')
    parts.append('<text x="396" y="106" font-size="7.3" font-weight="800" fill="#0f172a" font-family="sans-serif">度数校验 deg(v)=cnt(v)+1：</text>')
    half = (n + 1) // 2
    for idx, v in enumerate(range(1, n + 1)):
        col_i = 0 if idx < half else 1
        row_i = idx if idx < half else idx - half
        tx = 396 + col_i * 77
        ty = 118 + row_i * 11.5
        parts.append(
            f'<text x="{tx}" y="{ty:.1f}" font-size="7.2" fill="#334155" font-family="sans-serif">'
            f'v{v}: {cnt[v]}+1={degs[v]}</text>'
        )

    parts.append("</svg>")
    return "".join(parts)


def render_degree_slot_svg(
    title_left: str,
    slots: list[tuple[str, str, str]],  # (text, fill, stroke)
    note_lines: list[str],
    sample_n: int,
    sample_edges: list[tuple[int, int]],
    sample_code: list[int],
    sample_coords: dict[int, tuple[float, float]],
) -> str:
    """Render Prüfer sequence slot diagram (left) + concrete sample tree (right)."""
    degs = verify_tree_and_prufer(sample_n, sample_edges, sample_code)
    W, H = 560, 166
    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
        '<rect x="0" y="0" width="560" height="166" rx="6" fill="#ffffff"/>',
        '<rect x="6" y="6" width="276" height="154" rx="5" fill="#f8fafc" stroke="#cbd5e1" stroke-width="0.9"/>',
        f'<text x="16" y="24" font-size="9.0" font-weight="800" fill="#0f172a" font-family="sans-serif">{title_left}</text>',
        '<line x1="16" y1="30" x2="272" y2="30" stroke="#cbd5e1" stroke-width="0.8"/>',
    ]

    # Draw slots
    m = len(slots)
    sw = 42
    gap = 8
    total_w = m * sw + (m - 1) * gap
    sx0 = 16 + (256 - total_w) / 2.0
    for i, (txt, fill, stroke) in enumerate(slots):
        sx = sx0 + i * (sw + gap)
        parts.append(f'<rect x="{sx:.1f}" y="42" width="{sw}" height="34" rx="5" fill="{fill}" stroke="{stroke}" stroke-width="1.6"/>')
        parts.append(
            f'<text x="{sx + sw/2:.1f}" y="63" text-anchor="middle" font-size="11" font-weight="800" '
            f'fill="#0f172a" font-family="sans-serif">{txt}</text>'
        )
        parts.append(
            f'<text x="{sx + sw/2:.1f}" y="88" text-anchor="middle" font-size="7.3" fill="#64748b" font-family="sans-serif">位 {i+1}</text>'
        )

    ny = 107
    for line in note_lines:
        parts.append(f'<text x="16" y="{ny}" font-size="7.8" fill="#1e293b" font-family="sans-serif">{line}</text>')
        ny += 14

    # Right panel: concrete example tree (x: 290..554)
    parts.append('<rect x="290" y="6" width="264" height="154" rx="5" fill="#f8fafc" stroke="#cbd5e1" stroke-width="0.9"/>')
    code_str = "(" + ",".join(str(x) for x in sample_code) + ")"
    parts.append(
        f'<text x="300" y="23" font-size="8.6" font-weight="800" fill="#0f172a" font-family="sans-serif">'
        f'代表树例：P={code_str}</text>'
    )
    for u, v in sample_edges:
        x1, y1 = sample_coords[u]
        x2, y2 = sample_coords[v]
        parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#64748b" stroke-width="1.8"/>')
    for v in range(1, sample_n + 1):
        vx, vy = sample_coords[v]
        is_leaf = degs[v] == 1
        fill = "#f0fdf4" if is_leaf else "#eff6ff"
        stroke = "#059669" if is_leaf else "#1d4ed8"
        parts.append(f'<circle cx="{vx:.1f}" cy="{vy:.1f}" r="12.5" fill="{fill}" stroke="{stroke}" stroke-width="1.8"/>')
        parts.append(
            f'<text x="{vx:.1f}" y="{vy + 3.8:.1f}" text-anchor="middle" font-size="10.2" font-weight="800" '
            f'fill="#0f172a" font-family="sans-serif">{v}</text>'
        )
        parts.append(
            f'<text x="{vx + 14:.1f}" y="{vy + 12:.1f}" font-size="6.9" font-weight="700" '
            f'fill="#475569" font-family="sans-serif">d={degs[v]}</text>'
        )
    parts.append("</svg>")
    return "".join(parts)


# =============================================================================
# 3. Subfamily Builders (C8A, C8B, C8C, C8D, C8E)
# =============================================================================


def build_c8a_problems() -> list[dict[str, Any]]:
    """C8A · 九人六入口（有序队列隔板）与球盒全口径笛卡尔积（14 题，double，7 页）."""
    probs: list[dict[str, Any]] = []
    subfamily = "C8A · 九人六入口与球盒全口径"

    pairs = [
        (9, 6, "PPT1 S26–29 原题 / A1a", "（PPT1 S26–29 原题）"),
        (8, 5, "PPT1 S26–29 邻域变式", ""),
        (10, 4, "PPT1 S26–29 邻域变式", ""),
        (6, 4, "PPT1 S26–29 邻域变式", ""),
        (7, 5, "PPT1 S26–29 邻域变式", ""),
        (5, 3, "PPT1 S26–29 小规模验算版", ""),
    ]

    pid_num = 1
    for n, m, src, title_sfx in pairs:
        # ---- Problem (i): Ordered queue inside each entrance (allow empty vs non-empty) ----
        c_allow = math.comb(n + m - 1, m - 1)
        c_nonempty = math.comb(n - 1, m - 1)
        n_fact = math.factorial(n)
        ans_allow = c_allow * n_fact
        ans_nonempty = c_nonempty * n_fact

        # Independent cross-verifications
        rising_prod = 1
        for j in range(n):
            rising_prod *= m + j
        assert ans_allow == rising_prod == math.factorial(n + m - 1) // math.factorial(m - 1)
        assert c_allow == compositions_count_dp(n, m, allow_empty=True)
        assert c_nonempty == compositions_count_dp(n, m, allow_empty=False)

        prod_factors = r"\cdot ".join(str(m + j) for j in range(n))
        statement_i = (
            f"将 ${n}$ 名<strong>互不相同</strong>的人分配到 ${m}$ 个<strong>有编号</strong>的入口进站，"
            f"且<strong>每个入口内按先后顺序排队进入</strong>（区分队内顺序）。"
            f"分别求：① <strong>允许空入口</strong>；② <strong>每个入口至少 $1$ 人（非空）</strong> 时的总方案数。"
        )
        steps_i = (
            '<ol class="step-list">'
            f"<li><strong>口径四问定型：</strong>人有标号、入口有编号、<strong>计队内顺序</strong>！"
            f"把 ${m}$ 条队列首尾拼接为一条总队列，中间用 ${m-1}$ 块<strong>相同隔板</strong>分隔，转化为「${n}$ 个不同人 + ${m-1}$ 块相同隔板」的线性排位。</li>"
            f"<li><strong>① 允许空入口（隔板可相邻/置端）：</strong>共 ${n}+{m-1}={n+m-1}$ 个槽位，先选 ${m-1}$ 位放相同隔板（$\\binom{{{n+m-1}}}{{{m-1}}}={fmt_int(c_allow)}$），再把 ${n}$ 人全排列填入余下 ${n}$ 位（${n}!={fmt_int(n_fact)}$）："
            f"$N_{{\\text{{可空}}}} = \\binom{{{n+m-1}}}{{{m-1}}}\\cdot {n}! = {fmt_int(c_allow)}\\times {fmt_int(n_fact)} = \\frac{{{n+m-1}!}}{{{m-1}!}} = \\mathbf{{{fmt_int(ans_allow)}}}$。</li>"
            f"<li><strong>逐人插入法交叉验算：</strong>已有 $j$ 人排好时，${m}$ 条队列共有 $j+{m}$ 个可插空档，逐人插入得连乘："
            f"$\\prod_{{j=0}}^{{{n-1}}}({m}+j) = {prod_factors} = \\mathbf{{{fmt_int(ans_allow)}}}$，完全一致。</li>"
            f"<li><strong>② 非空入口（隔板不可相邻/置端）：</strong>先将 ${n}$ 人排成一列（${n}!={fmt_int(n_fact)}$），在内部 ${n-1}$ 个空隙中任选 ${m-1}$ 个插板："
            f"$N_{{\\text{{非空}}}} = \\binom{{{n-1}}}{{{m-1}}}\\cdot {n}! = {fmt_int(c_nonempty)}\\times {fmt_int(n_fact)} = \\mathbf{{{fmt_int(ans_nonempty)}}}$。</li>"
            "</ol>"
        )
        check_i = (
            f"Python 组合数、DP 组合数与逐人连乘 $\\prod_{{j=0}}^{{{n-1}}}({m}+j)$ 三路校验一致。"
            f"避坑：隔板<strong>完全相同</strong>，绝不能乘 $({m-1})!$；一旦题面出现「排队/先后顺序」绝不能套 ${m}^{n}$！"
        )

        probs.append(
            {
                "id": f"C8-{pid_num:02d}",
                "module": MODULE_ID,
                "module_title": MODULE_TITLE,
                "subfamily": subfamily,
                "layout": "double",
                "params_tag": f"n={n},m={m} | 人异口异·计队内序 | 可空/非空",
                "title": f"{n} 人 {m} 入口计队内进门顺序（允许空 vs 非空）{title_sfx}",
                "source_ref": src,
                "answer_short": f"可空 {fmt_int(ans_allow)} / 非空 {fmt_int(ans_nonempty)}",
                "statement_html": statement_i,
                "visual_svg": "",
                "visual_caption": "",
                "steps_html": steps_i,
                "check_html": check_i,
            }
        )
        pid_num += 1

        # ---- Problem (ii): Unordered inside each entrance (m^n vs surjection PIE) ----
        total_func = m ** n
        onto_val, pie_terms = surjection_pie(n, m)
        s_nm = stirling2_dp(n, m)
        assert onto_val == math.factorial(m) * s_nm

        # Format full term-by-term expansion of surjection PIE
        sym_parts: list[str] = []
        num_parts: list[str] = []
        for idx, (k, sgn, c_mk, pw) in enumerate(pie_terms):
            if pw == 0 and k == m:
                # Explicitly show +(-1)^m C(m,m)*0^n = 0
                op = " + " if sgn > 0 else " - "
                sym_parts.append(f"{op}\\binom{{{m}}}{{{k}}}\\cdot 0^{{{n}}}")
                num_parts.append(f"{op}0")
                continue
            val = c_mk * pw
            if idx == 0:
                sym_parts.append(f"\\binom{{{m}}}{{0}}{m}^{{{n}}}")
                num_parts.append(fmt_int(val))
            else:
                op = " + " if sgn > 0 else " - "
                sym_parts.append(f"{op}\\binom{{{m}}}{{{k}}}{m-k}^{{{n}}}")
                num_parts.append(f"{op}{fmt_int(val)}")
        sym_str = "".join(sym_parts)
        num_str = "".join(num_parts)

        statement_ii = (
            f"将 ${n}$ 名<strong>互不相同</strong>的人分配到 ${m}$ 个<strong>有编号</strong>的入口进站，"
            f"但<strong>不区分</strong>同一入口内的先后顺序（仅记录每人所选入口）。"
            f"分别求：① <strong>允许空入口</strong>；② <strong>每个入口至少 $1$ 人（满射）</strong> 时的总方案数。"
        )
        steps_ii = (
            '<ol class="step-list">'
            f"<li><strong>口径判定（球异盒异·不计队序）：</strong>每人只需选择 1 个入口，本质为从 ${n}$ 元集到 ${m}$ 元集的映射计数，与上一题「计队内序」形成严格对比。</li>"
            f"<li><strong>① 允许空入口（任意映射）：</strong>每人独立有 ${m}$ 种选择，由乘法原理："
            f"$N_{{\\text{{可空}}}} = {m}^{{{n}}} = \\mathbf{{{fmt_int(total_func)}}}$。</li>"
            f"<li><strong>② 非空入口（满射容斥展开）：</strong>设 $A_i$ 为第 $i$ 入口为空的方案集，由容斥原理逐项展开："
            f"$N_{{\\text{{满射}}}} = \\sum_{{k=0}}^{{{m}}}(-1)^k\\binom{{{m}}}{{k}}({m}-k)^{{{n}}} = {sym_str}$<br/>"
            f"$= {num_str} = \\mathbf{{{fmt_int(onto_val)}}}$。</li>"
            f"<li><strong>第二类 Stirling 数复核：</strong>先将 ${n}$ 人分 ${m}$ 个无标号非空组有 $S({n},{m})={fmt_int(s_nm)}$，再分配到 ${m}$ 个编号入口乘 ${m}!={math.factorial(m)}$，得 ${math.factorial(m)}\\times {fmt_int(s_nm)}=\\mathbf{{{fmt_int(onto_val)}}}$。</li>"
            "</ol>"
        )
        check_ii = (
            f"Python 容斥逐项和与 DP 计算的 ${m}!S({n},{m})$ 完全相等。"
            f"口径对照：同样是 $({n},{m})$ 非空，<strong>计队序</strong>为 $\\binom{{{n-1}}}{{{m-1}}}{n}!={fmt_int(ans_nonempty)}$，<strong>不计队序</strong>为 ${fmt_int(onto_val)}$，切勿混淆！"
        )

        probs.append(
            {
                "id": f"C8-{pid_num:02d}",
                "module": MODULE_ID,
                "module_title": MODULE_TITLE,
                "subfamily": subfamily,
                "layout": "double",
                "params_tag": f"n={n},m={m} | 人异口异·不计队序 | 可空/满射",
                "title": f"{n} 人 {m} 入口不计队内顺序（允许空 vs 非空满射）",
                "source_ref": src + "（口径对照）",
                "answer_short": f"可空 {fmt_int(total_func)} / 满射 {fmt_int(onto_val)}",
                "statement_html": statement_ii,
                "visual_svg": "",
                "visual_caption": "",
                "steps_html": steps_ii,
                "check_html": check_ii,
            }
        )
        pid_num += 1

    # ---- Extra 2 problems: Identical people (ball-same, box-diff) for (9,6) and (6,4) ----
    for n, m, cmp_n, src in [
        (9, 6, 4, "PPT1 S26–29 球同盒异对照"),
        (6, 4, 3, "PPT1 S26–29 球同盒异对照"),
    ]:
        c_allow = math.comb(n + m - 1, m - 1)
        c_nonempty = math.comb(n - 1, m - 1)
        c_atmost1 = math.comb(m, n)  # 0 since n > m
        c_cmp = math.comb(m, cmp_n)
        assert c_allow == compositions_count_dp(n, m, True)
        assert c_nonempty == compositions_count_dp(n, m, False)
        assert c_atmost1 == 0 and n > m

        statement_id = (
            f"将 ${n}$ 名<strong>完全无区别（只统计各入口人数）</strong>的乘客分配到 ${m}$ 个<strong>有编号</strong>的入口。"
            f"分别求：① <strong>允许空入口</strong>；② <strong>每口至少 $1$ 人</strong>；③ <strong>每口至多 $1$ 人</strong> 时的方案数（并给出当人数降为 $n'={cmp_n}\\le {m}$ 时③的对照答案）。"
        )
        steps_id = (
            '<ol class="step-list">'
            f"<li><strong>口径判定（球同盒异）：</strong>因人无区别，问题等价于不定方程 $x_1+x_2+\\cdots+x_{{{m}}}={n}$ 的整数解个数，<strong>绝不再乘 ${n}!$</strong>。</li>"
            f"<li><strong>① 允许空入口（$x_i\\ge 0$）：</strong>等价于 ${n}$ 个相同球与 ${m-1}$ 块相同隔板排成一列，选 ${m-1}$ 位放隔板："
            f"$N_1 = \\binom{{{n}+{m}-1}}{{{m}-1}} = \\binom{{{n+m-1}}}{{{m-1}}} = \\mathbf{{{fmt_int(c_allow)}}}$。</li>"
            f"<li><strong>② 每口至少 $1$ 人（$x_i\\ge 1$）：</strong>先每口预放 $1$ 人（或从 ${n}$ 球内部的 ${n-1}$ 个空隙选 ${m-1}$ 个插板）："
            f"$N_2 = \\binom{{{n}-1}}{{{m}-1}} = \\binom{{{n-1}}}{{{m-1}}} = \\mathbf{{{fmt_int(c_nonempty)}}}$。</li>"
            f"<li><strong>③ 每口至多 $1$ 人（$x_i\\in\\{{0,1\\}}$）：</strong>由鸽巢原理，${n}&gt;{m}$ 时必有某入口至少 $2$ 人，故 $N_3 = \\binom{{{m}}}{{{n}}} = \\mathbf{{0}}$；"
            f"若人数改为 $n'={cmp_n}\\le {m}$，只需从 ${m}$ 个有编号入口选 ${cmp_n}$ 个各放 $1$ 人，得 $\\binom{{{m}}}{{{cmp_n}}}=\\mathbf{{{c_cmp}}}$。</li>"
            "</ol>"
        )
        check_id = (
            f"Python 独立 DP 枚举整数分拆校验 $N_1={c_allow},\\;N_2={c_nonempty}$ 无误。"
            f"三口径一图记住：球同盒异 = 隔板（不乘 ${n}!$）；计队内序 = 隔板 $\\times {n}!$；不计队内序但人异 = ${m}^{n}$ / 满射容斥！"
        )

        probs.append(
            {
                "id": f"C8-{pid_num:02d}",
                "module": MODULE_ID,
                "module_title": MODULE_TITLE,
                "subfamily": subfamily,
                "layout": "double",
                "params_tag": f"n={n},m={m} | 人同口异(球同盒异) | 可空/非空/≤1",
                "title": f"{n} 人 {m} 入口人无区别（球同盒异三口径对照）",
                "source_ref": src,
                "answer_short": f"可空 {c_allow} / 非空 {c_nonempty} / ≤1为0",
                "statement_html": statement_id,
                "visual_svg": "",
                "visual_caption": "",
                "steps_html": steps_id,
                "check_html": check_id,
            }
        )
        pid_num += 1

    assert len(probs) == 14
    return probs


def build_c8b_problems() -> list[dict[str, Any]]:
    """C8B · 格路反射法 & Catalan 买票/出栈全参数笛卡尔积（14 题，single，含 SVG）."""
    probs: list[dict[str, Any]] = []
    subfamily = "C8B · 格路反射法与 Catalan 数"

    specs: list[tuple[int, int, str, int, str, str]] = [
        # (a, b, mode, k, src, context_tag)
        # 6 weak boundary
        (4, 4, "weak", 1, "A2 变式 1 / Catalan C_4", "Catalan 数 C₄ / 4 对括号匹配"),
        (5, 5, "weak", 1, "PPT1 S44–47 买票原型 / Catalan C_5", "Catalan 数 C₅ / 10 人买票（5元5人、10元5人）"),
        (6, 6, "weak", 1, "PPT1 S44–47 扩展 / Catalan C_6", "Catalan 数 C₆ / 6 元素出栈序列"),
        (5, 3, "weak", 1, "A2 原题（弱边界）", "非对称弱边界（8 人买票：5元5人、10元3人）"),
        (5, 4, "weak", 1, "A2 邻域变式（数值与 C_5 巧合对比）", "非对称弱边界（终点 (5,4)）"),
        (6, 4, "weak", 1, "A2 邻域变式（弱边界）", "非对称弱边界（终点 (6,4)）"),
        # 5 strict boundary
        (5, 3, "strict", 0, "A2 原题（严边界）", "起点后严禁触线 y=x（终点 (5,3)）"),
        (5, 4, "strict", 0, "A2 严边界变式（化归 C_4）", "起点后严禁触线 y=x（终点 (5,4)）"),
        (6, 3, "strict", 0, "A2 严边界邻域变式", "起点后严禁触线 y=x（终点 (6,3)）"),
        (6, 4, "strict", 0, "A2 严边界邻域变式", "起点后严禁触线 y=x（终点 (6,4)）"),
        (7, 4, "strict", 0, "A2 严边界邻域变式", "起点后严禁触线 y=x（终点 (7,4)）"),
        # 3 shifted forbidden line y = x + k
        (4, 3, "shifted", 2, "PPT1 S46 初始有零钱变式", "初始已有 1 张 5 元零钱（禁线 y=x+2）"),
        (5, 5, "shifted", 2, "PPT1 S46 初始有零钱变式", "初始已有 1 张 5 元零钱（禁线 y=x+2）"),
        (6, 5, "shifted", 3, "PPT1 S46 初始有零钱变式", "初始已有 2 张 5 元零钱（禁线 y=x+3）"),
    ]

    pid_num = 15
    for a, b, mode, k, src, ctx in specs:
        dp_val = lattice_dp(a, b, mode, k)

        if mode == "weak":
            tot_n = a + b
            tot_paths = math.comb(tot_n, b)
            bad_paths = math.comb(tot_n, b - 1)
            ans = tot_paths - bad_paths
            assert ans == dp_val, f"Weak ({a},{b}) mismatch: {ans} != {dp_val}"
            if a == b:
                assert ans == math.comb(2 * a, a) // (a + 1)
            extra_cat = (
                f"；由于 $a=b={a}$，这正是第 ${a}$ 个 Catalan 数 "
                f"$C_{{{a}}}=\\frac{{1}}{{{a}+1}}\\binom{{{2*a}}}{{{a}}}=\\frac{{{tot_paths}}}{{{a+1}}}={ans}$"
                if a == b
                else ""
            )
            statement_html = (
                f"在平面直角网格上，从原点 $(0,0)$ 走到终点 $({a},{b})$，每步只能向右走 $1$ 格（$R$）或向上走 $1$ 格（$U$）。"
                f"要求路线<strong>始终不越过直线 $y=x$</strong>（允许接触 $y=x$，即全程每点满足 $y\\le x$；等价于 ${a}$ 位持 5 元与 ${b}$ 位持 10 元乘客排队买票、售票员初始无零钱且随时能找零）。"
                f"用<strong>首次碰线反射双射</strong>求合法路线数。"
            )
            steps_html = (
                '<ol class="step-list">'
                f"<li><strong>无限制总路线数：</strong>从 $(0,0)$ 到 $({a},{b})$ 需右移 ${a}$ 次、上移 ${b}$ 次，总步数 ${tot_n}$，故总路线数为"
                f"$N_{{\\text{{总}}}} = \\binom{{{tot_n}}}{{{b}}} = \\frac{{{tot_n}!}}{{{b}!\\,{a}!}} = {tot_paths}$。</li>"
                f"<li><strong>锁定首碰禁线：</strong>一条路线违规（出现 $y &gt; x$）当且仅当它至少碰到一次<strong>禁线 $y = x + 1$</strong>（图中红虚线）。"
                f"任取坏路 $\\gamma$，记其<strong>首次</strong>到达 $y = x + 1$ 的格点为 $P$（金点）。</li>"
                f"<li><strong>构造首次碰线镜像双射：</strong>将 $\\gamma$ 在 $P$ 之前的整段前缀关于直线 $y = x + 1$ 做镜面反射"
                f"（即前缀中每一步的 $R$ 与 $U$ 互换，坐标变换 $(x,y)\\mapsto (y-1,\\,x+1)$），$P$ 之后的后缀保持不变。"
                f"于是起点 $(0,0)$ 映到<strong>镜像起点 $M(-1,1)$</strong>，得到一条从 $(-1,1)$ 到 $({a},{b})$ 的格路 $\\gamma'$。</li>"
                f"<li><strong>验证满射与逆映射：</strong>因为 $M(-1,1)$ 在禁线 $y=x+1$ 左上方而终点 $({a},{b})$ 在右下方，由离散介值性，<strong>任意</strong>从 $(-1,1)$ 到 $({a},{b})$ 的格路必与 $y=x+1$ 相交；"
                f"在其首次碰线点 $P$ 处翻回前缀即唯一还原原坏路，双射严格成立！</li>"
                f"<li><strong>坏路数与最终作差：</strong>从 $(-1,1)$ 到 $({a},{b})$ 需右移 ${a}-(-1)={a+1}$ 步、上移 ${b}-1={b-1}$ 步，总步数仍为 ${tot_n}$，故坏路数为"
                f"$N_{{\\text{{坏}}}} = \\binom{{{tot_n}}}{{{b-1}}} = {bad_paths}$。合法路线数为："
                f'<div class="formula-box">$$N = \\binom{{{tot_n}}}{{{b}}} - \\binom{{{tot_n}}}{{{b-1}}} = {tot_paths} - {bad_paths} = \\mathbf{{{ans}}}$$</div>'
                f"（{ctx}{extra_cat}）。</li>"
                "</ol>"
            )
            check_html = (
                f"Python 二维网格 DP 逐格累加验证 $dp[{a}][{b}] = \\mathbf{{{dp_val}}}$，与反射公式完全一致。"
                f"易错警报：弱边界 $y\\le x$ 的禁线是 <strong>$y=x+1$</strong>（不是 $y=x$！），因此镜像起点是 $(-1,1)$ 而非 $(0,0)$。"
            )
            param_tag = f"终点({a},{b}) | 弱边界 y≤x | 禁线 y=x+1 | M(-1,1)"
            title_txt = f"格路反射法：(0,0)→({a},{b}) 弱边界 y≤x" + (f"（C_{a}）" if a == b else "")
            ans_short = f"C_{a} = {ans}" if a == b else f"{ans}"

        elif mode == "strict":
            tot_n = a + b - 1
            tot_paths = math.comb(tot_n, b)
            bad_paths = math.comb(tot_n, b - 1)
            ans = tot_paths - bad_paths
            assert ans == dp_val, f"Strict ({a},{b}) mismatch: {ans} != {dp_val}"
            statement_html = (
                f"在平面网格上从 $(0,0)$ 走到 $({a},{b})$，每步只能向右 $1$ 格或向上 $1$ 格。"
                f"要求离开起点 $(0,0)$ 之后<strong>严禁接触直线 $y=x$</strong>（即除起点外全程严格满足 $y &lt; x$，等价于 $y\\le x-1$）。"
                f"请通过首步锁定与首次碰线反射双射求合法路线数。"
            )
            steps_html = (
                '<ol class="step-list">'
                f"<li><strong>强制剥离第一步：</strong>从 $(0,0)$ 出发若先向上走到 $(0,1)$ 立即违背 $y &lt; x$，故第一步<strong>必须向右</strong>走到 $S(1,0)$（图中青色粗线段）。</li>"
                f"<li><strong>平移化归与总路线数：</strong>从 $S(1,0)$ 到 $({a},{b})$ 还需右移 ${a-1}$ 步、上移 ${b}$ 步，共 ${tot_n}$ 步，无限制总路数为"
                f"$N_{{\\text{{总}}}} = \\binom{{{tot_n}}}{{{b}}} = {tot_paths}$。</li>"
                f"<li><strong>锁定禁线与镜像双射：</strong>从 $S(1,0)$ 出发后，允许区域为 $y\\le x-1$（绿虚线），违规即至少碰到一次<strong>禁线 $y=x$</strong>（红虚线）。"
                f"将坏路在首次碰线点 $P$ 之前的前缀关于 $y=x$ 反射（$(x,y)\\mapsto(y,x)$），$S(1,0)$ 映到<strong>镜像点 $M(0,1)$</strong>，"
                f"坏路与「$M(0,1)$ 到 $({a},{b})$ 的任意格路」一一对应。</li>"
                f"<li><strong>坏路数与最终作差：</strong>从 $M(0,1)$ 到 $({a},{b})$ 需右移 ${a}$ 步、上移 ${b-1}$ 步（总步数仍为 ${tot_n}$），坏路数"
                f"$N_{{\\text{{坏}}}} = \\binom{{{tot_n}}}{{{b-1}}} = {bad_paths}$。合法路线数为："
                f'<div class="formula-box">$$N = \\binom{{{tot_n}}}{{{b}}} - \\binom{{{tot_n}}}{{{b-1}}} = {tot_paths} - {bad_paths} = \\mathbf{{{ans}}}$$</div>'
                f"（也可视作平移新原点至 $(1,0)$ 后，对 $({a-1},{b})$ 套弱边界公式；当 ${a-1}={b}$ 时恰为 $C_{{{b}}}={ans}$）。</li>"
                "</ol>"
            )
            check_html = (
                f"Python 二维网格 DP（严格约束 $y&lt;x$）逐格验算 $dp[{a}][{b}]=\\mathbf{{{dp_val}}}$，完全吻合。"
                f"秒杀对照：同终点 $({a},{b})$ 的弱边界与严边界只差「先锁定首步 $(0,0)\\to(1,0)$ 使横坐标减 $1$」，套公式时组合数上标从 ${a+b}$ 降为 ${tot_n}$！"
            )
            param_tag = f"终点({a},{b}) | 严边界 y<x | 首步(1,0) | M(0,1)"
            title_txt = f"格路反射法：(0,0)→({a},{b}) 严边界 y<x（严禁触线）"
            ans_short = f"{ans}"

        else:  # shifted y = x + k
            tot_n = a + b
            tot_paths = math.comb(tot_n, b)
            bad_paths = math.comb(tot_n, b - k)
            ans = tot_paths - bad_paths
            assert ans == dp_val, f"Shifted ({a},{b},k={k}) mismatch: {ans} != {dp_val}"
            init_cash = k - 1
            statement_html = (
                f"售票处前有 ${a}$ 位持 5 元币（记右移 $R$）与 ${b}$ 位持 10 元币（记上移 $U$）的观众排队买 5 元门票，"
                f"且售票员初始手中<strong>已有 ${init_cash}$ 张 5 元零钱</strong>。"
                f"等价于网格从 $(0,0)$ 走到 $({a},{b})$，全程满足 $y\\le x+{init_cash}$（即<strong>不碰平移禁线 $y=x+{k}$</strong>）。"
                f"用平移反射法求合法排队/格路方案数。"
            )
            steps_html = (
                '<ol class="step-list">'
                f"<li><strong>翻译约束与无限制总数：</strong>任意时刻已收 10 元人数 $y$ 不得超过「已收 5 元人数 $x$ + 初始零钱 ${init_cash}$」，"
                f"即全程满足 $y\\le x+{init_cash}$（绿虚线）；一旦找不开钱，必首次碰到<strong>平移禁线 $y=x+{k}$</strong>（红虚线）。"
                f"无限制总路径数为 $N_{{\\text{{总}}}}=\\binom{{{tot_n}}}{{{b}}}={tot_paths}$。</li>"
                f"<li><strong>关于平移直线 $y=x+{k}$ 求镜像坐标：</strong>任意点 $(x,y)$ 关于直线 $y=x+{k}$ 的轴对称点为 $(y-{k},\\,x+{k})$"
                f"（口算校验：中点 $(\\frac{{x+y-{k}}}{{2}},\\frac{{x+y+{k}}}{{2}})$ 纵减横恰为 ${k}$，且斜率为 $-1$）。"
                f"故原点 $(0,0)$ 映到<strong>镜像起点 $M(-{k},{k})$</strong>。</li>"
                f"<li><strong>首次碰线双射计数坏路：</strong>对每条坏路，在其首次到达 $y=x+{k}$ 的点 $P$（金点）处将前缀关于 $y=x+{k}$ 翻转，"
                f"与「从 $M(-{k},{k})$ 到 $({a},{b})$ 的任意格路」构成严格双射。</li>"
                f"<li><strong>坏路位移与最终作差：</strong>从 $M(-{k},{k})$ 到 $({a},{b})$ 需右移 ${a}-(-{k})={a+k}$ 步、上移 ${b}-{k}={b-k}$ 步（总步数仍为 ${tot_n}$），"
                f"故坏路数 $N_{{\\text{{坏}}}}=\\binom{{{tot_n}}}{{{b-k}}}={bad_paths}$，合法方案数为："
                f'<div class="formula-box">$$N = \\binom{{{tot_n}}}{{{b}}} - \\binom{{{tot_n}}}{{{b-k}}} = {tot_paths} - {bad_paths} = \\mathbf{{{ans}}}$$</div></li>'
                "</ol>"
            )
            check_html = (
                f"Python 二维网格 DP（约束 $y\\le x+{init_cash}$）实测 $dp[{a}][{b}]=\\mathbf{{{dp_val}}}$，精准吻合。"
                f"考场口诀：初始有 $c={init_cash}$ 张零钱 $\\Rightarrow$ 禁线 $y=x+(c+1)=x+{k}$ $\\Rightarrow$ 镜像起点 $(-{k},{k})$ $\\Rightarrow$ 扣除 $\\binom{{a+b}}{{b-{k}}}$！"
            )
            param_tag = f"终点({a},{b}) | 平移禁线 y=x+{k} | 初始{init_cash}张5元 | M(-{k},{k})"
            title_txt = f"平移格路反射：(0,0)→({a},{b})，禁线 y=x+{k}（初始 {init_cash} 张零钱）"
            ans_short = f"{ans}"

        svg_str = render_lattice_svg(a, b, mode, k if mode == "shifted" else 1)
        cap_str = (
            f"格路 $({0},{0})\\to({a},{b})$ 首次碰线反射几何示意：绿虚线为允许边界，红虚线为禁线，"
            f"红/蓝实线分别为原坏路与镜像前缀在首碰点 $P$ 处的一一对应。"
        )

        probs.append(
            {
                "id": f"C8-{pid_num:02d}",
                "module": MODULE_ID,
                "module_title": MODULE_TITLE,
                "subfamily": subfamily,
                "layout": "single",
                "params_tag": param_tag,
                "title": title_txt,
                "source_ref": src,
                "answer_short": ans_short,
                "statement_html": statement_html,
                "visual_svg": svg_str,
                "visual_caption": cap_str,
                "steps_html": steps_html,
                "check_html": check_html,
            }
        )
        pid_num += 1

    assert len(probs) == 14
    return probs


def build_c8c_problems() -> list[dict[str, Any]]:
    """C8C · 含 0/含 1 整数 & 余数分类（12 题，double，6 页）."""
    probs: list[dict[str, Any]] = []
    subfamily = "C8C · 含 0/含 1 整数与余数分类"
    pid_num = 29

    # ---- Part 1: Contains 1 & Contains 0 positive integers < 10^d (3 problems) ----
    for d, src, sfx in [
        (4, "PPT1 S17 原题", "（PPT1 S17 原题）"),
        (3, "PPT1 S17 缩规模变式", ""),
        (5, "PPT1 S17 扩规模变式", ""),
    ]:
        N = 10 ** d
        tot = N - 1
        no1 = 9 ** d - 1
        has1 = tot - no1
        no0_terms = [9 ** k for k in range(1, d + 1)]
        no0 = sum(no0_terms)
        assert no0 == (9 ** (d + 1) - 9) // 8
        has0 = tot - no0

        # Direct brute-force verification over 1 .. N-1
        bf_has1 = sum(1 for x in range(1, N) if "1" in str(x))
        bf_has0 = sum(1 for x in range(1, N) if "0" in str(x))
        assert has1 == bf_has1 and has0 == bf_has0

        no0_sym = " + ".join(f"9^{{{k}}}" if k > 1 else "9" for k in range(1, d + 1))
        no0_num = " + ".join(fmt_int(v) for v in no0_terms)

        statement_html = (
            f"在所有小于 ${fmt_int(N)}$ 的正整数（即 $1$ 至 ${fmt_int(tot)}$）中，分别求："
            f"① <strong>至少含有一个数字 $1$</strong> 的正整数个数；"
            f"② <strong>至少含有一个数字 $0$</strong> 的正整数个数。"
        )
        steps_html = (
            '<ol class="step-list">'
            f"<li><strong>① 含数字 $1$（补集 + 统一补零）：</strong>把 $1\\text{{–}}{fmt_int(tot)}$ 全部左侧补零视作 ${d}$ 位数字串（仅剔除全零串 ${'0'*d}$）。"
            f"每位禁用 $1$ 各有 $9$ 种选法（$0,2\\text{{–}}9$），故不含 $1$ 的正整数有 $9^{{{d}}}-1 = {fmt_int(9**d)}-1 = {fmt_int(no1)}$ 个；"
            f"作差得含 $1$ 个数：$N_1 = {fmt_int(tot)} - {fmt_int(no1)} = \\mathbf{{{fmt_int(has1)}}}$。</li>"
            f"<li><strong>② 含数字 $0$（为什么不能直接写 $9^{{{d}}}-1$？）：</strong>前导补零会与真实数字 $0$ 混淆（如 $0023$ 实际是两位数 $23$，并不含 $0$！），"
            f"因此求「不含 $0$」必须<strong>按实际位数 $k=1,2,\\dots,{d}$ 分类</strong>：每位只能取 $1\\text{{–}}9$（共 $9^k$ 个）。</li>"
            f"<li><strong>等比逐项求和并作差：</strong>不含 $0$ 的正整数共有 "
            f"$\\sum_{{k=1}}^{{{d}}} 9^k = {no0_sym} = {no0_num} = \\frac{{9(9^{{{d}}}-1)}}{{8}} = {fmt_int(no0)}$ 个；"
            f"故含 $0$ 个数：$N_0 = {fmt_int(tot)} - {fmt_int(no0)} = \\mathbf{{{fmt_int(has0)}}}$。</li>"
            "</ol>"
        )
        check_html = (
            f"Python 直接遍历 $1\\text{{–}}{fmt_int(tot)}$ 实测：含 $1$ 恰 ${fmt_int(bf_has1)}$ 个、含 $0$ 恰 ${fmt_int(bf_has0)}$ 个。"
            f"超级高危坑：含非零数字 $1\\text{{–}}9$ 可直接 $10^{d}-1-(9^{d}-1)$；<strong>含 $0$ 必须按位数分箱求和</strong>，绝不可套 $9^{d}-1$！"
        )

        probs.append(
            {
                "id": f"C8-{pid_num:02d}",
                "module": MODULE_ID,
                "module_title": MODULE_TITLE,
                "subfamily": subfamily,
                "layout": "double",
                "params_tag": f"< {fmt_int(N)} 正整数 | 含1 vs 含0 补集对比",
                "title": f"小于 {fmt_int(N)} 含 1 与含 0 的正整数个数{sfx}",
                "source_ref": src,
                "answer_short": f"含1: {fmt_int(has1)} / 含0: {fmt_int(has0)}",
                "statement_html": statement_html,
                "visual_svg": "",
                "visual_caption": "",
                "steps_html": steps_html,
                "check_html": check_html,
            }
        )
        pid_num += 1

    # ---- Part 2: 3 constrained 4-digit distinct-digit problems (A1 & variants) ----
    # C8-32: A1 原题 (0-5 distinct 4-digit odd, must contain 2)
    digits_05 = [0, 1, 2, 3, 4, 5]
    all_odd_05 = [p for p in itertools.permutations(digits_05, 4) if p[0] != 0 and p[3] % 2 == 1]
    no2_odd_05 = [p for p in all_odd_05 if 2 not in p]
    has2_odd_05 = [p for p in all_odd_05 if 2 in p]
    assert len(all_odd_05) == 3 * 4 * 4 * 3 == 144
    assert len(no2_odd_05) == 3 * 3 * 3 * 2 == 54
    assert len(has2_odd_05) == 144 - 54 == 90

    probs.append(
        {
            "id": f"C8-{pid_num:02d}",
            "module": MODULE_ID,
            "module_title": MODULE_TITLE,
            "subfamily": subfamily,
            "layout": "double",
            "params_tag": "0–5 无重复四位奇数 | 必含2 | 补集法",
            "title": "0–5 组无重复四位奇数且必含数字 2（A1 原题）",
            "source_ref": "A1 原题 / PPT1 S11–22",
            "answer_short": "90",
            "statement_html": (
                "从数字 $0,1,2,3,4,5$ 中任选 $4$ 个<strong>互不重复</strong>的数字组成四位<strong>奇数</strong>（首位不为 $0$），"
                "且要求该四位数中<strong>必须包含数字 $2$</strong>。求共有多少个这样的四位数？"
            ),
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>特殊位置优先 + 补集策略：</strong>先定个位（保证奇数），再定首位（避开 $0$ 与个位）；「必含 $2$」改用「全部合法四位奇数 $-$ 不含 $2$ 的四位奇数」避免按 $2$ 的位置分三种讨论。</li>"
                "<li><strong>全部合法四位奇数：</strong>个位选 $\\{1,3,5\\}$（$3$ 种）；首位避开 $0$ 与已选个位（$4$ 种）；百位从余下 $4$ 数选（$4$ 种）；十位从余下 $3$ 数选（$3$ 种）："
                "$N_{\\text{全奇}} = 3\\times 4\\times 4\\times 3 = 144$。</li>"
                "<li><strong>不含 $2$ 的四位奇数：</strong>删去 $2$ 后可用池为 $\\{0,1,3,4,5\\}$（$5$ 数，奇数池仍为 $3$ 个！）。"
                "个位 $3$ 种，首位避 $0$ 与个位剩 $3$ 种，百位 $3$ 种，十位 $2$ 种："
                "$N_{\\text{无2奇}} = 3\\times 3\\times 3\\times 2 = 54$。</li>"
                "<li><strong>补集作差：</strong>$N = 144 - 54 = \\mathbf{90}$ 个（正面验算：$2$ 在千位 $3\\times 4\\times 3=36$；$2$ 在百/十位 $2\\times 3\\times 3\\times 3=54$；$36+54=90$）。</li>"
                "</ol>"
            ),
            "check_html": (
                "Python 遍历全部 $P(6,4)=360$ 组排列校验：$N_{\\text{全奇}}=144,\\;N_{\\text{无2奇}}=54,\\;N=\\mathbf{90}$。"
                "避坑：先定首位再定个位会因首位奇偶不同而耦合分类，<strong>务必先个位后首位</strong>！"
            ),
        }
    )
    pid_num += 1

    # C8-33: Variant 0-5 distinct 4-digit EVEN numbers (split units=0 vs units in {2,4})
    even_u0 = [p for p in itertools.permutations(digits_05, 4) if p[0] != 0 and p[3] == 0]
    even_u24 = [p for p in itertools.permutations(digits_05, 4) if p[0] != 0 and p[3] in (2, 4)]
    all_even_05 = even_u0 + even_u24
    assert len(even_u0) == 5 * 4 * 3 == 60
    assert len(even_u24) == 2 * 4 * 4 * 3 == 96
    assert len(all_even_05) == 156
    assert len(all_even_05) + len(all_odd_05) == 5 * 5 * 4 * 3 == 300

    probs.append(
        {
            "id": f"C8-{pid_num:02d}",
            "module": MODULE_ID,
            "module_title": MODULE_TITLE,
            "subfamily": subfamily,
            "layout": "double",
            "params_tag": "0–5 无重复四位偶数 | 个位=0 vs 个位∈{2,4}",
            "title": "0–5 组无重复四位偶数（个位=0 与个位=2,4 互斥分箱）",
            "source_ref": "A1 偶位耦合变式 / PPT1 S11–22",
            "answer_short": "156",
            "statement_html": (
                "从数字 $0,1,2,3,4,5$ 中任选 $4$ 个<strong>互不重复</strong>的数字组成四位<strong>偶数</strong>（首位不能为 $0$）。"
                "共有多少个这样的四位偶数？"
            ),
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>识别耦合陷阱：</strong>个位需选偶数 $\\{0,2,4\\}$，但 $0$ 同时受「首位不能为 $0$」限制——若个位用了 $0$，首位有 $5$ 种选法；若个位用 $2$ 或 $4$，首位避开 $0$ 和个位只有 $4$ 种选法！故<strong>必须按个位是否为 $0$ 互斥分类</strong>。</li>"
                "<li><strong>第 1 类（个位 $=0$）：</strong>个位固定为 $0$（$1$ 种），此时 $0$ 已用完，千/百/十位从 $\\{1,2,3,4,5\\}$ 无限制任排 $3$ 个："
                "$N_1 = 1\\times 5\\times 4\\times 3 = 60$。</li>"
                "<li><strong>第 2 类（个位 $\\in\\{2,4\\}$）：</strong>个位 $2$ 种；千位避开 $0$ 和已选个位有 $4$ 种；百位从余下 $4$ 数（含 $0$）选有 $4$ 种；十位剩 $3$ 种："
                "$N_2 = 2\\times 4\\times 4\\times 3 = 96$。</li>"
                "<li><strong>互斥相加与总和校验：</strong>$N = N_1 + N_2 = 60 + 96 = \\mathbf{156}$ 个"
                "（校验：全部无重复四位数 $5\\times 5\\times 4\\times 3 = 300$，减全部四位奇数 $144$ 恰得 $300 - 144 = 156$！）。</li>"
                "</ol>"
            ),
            "check_html": (
                "Python 枚举校验：$N_1=60,\\;N_2=96,\\;N=\\mathbf{156}$，且 $156+144=300$ 全覆盖。"
                "常见错解：直接写 $3\\times 4\\times 4\\times 3=144$（漏算个位为 $0$ 时首位多出的 $1$ 种选择，少算 $12$ 个！）。"
            ),
        }
    )
    pid_num += 1

    # C8-34: Variant 0-6 distinct 4-digit odd, must contain 3 (removing 3 shrinks odd pool!)
    digits_06 = [0, 1, 2, 3, 4, 5, 6]
    all_odd_06 = [p for p in itertools.permutations(digits_06, 4) if p[0] != 0 and p[3] % 2 == 1]
    no3_odd_06 = [p for p in all_odd_06 if 3 not in p]
    has3_odd_06 = [p for p in all_odd_06 if 3 in p]
    assert len(all_odd_06) == 3 * 5 * 5 * 4 == 300
    assert len(no3_odd_06) == 2 * 4 * 4 * 3 == 96
    assert len(has3_odd_06) == 300 - 96 == 204

    probs.append(
        {
            "id": f"C8-{pid_num:02d}",
            "module": MODULE_ID,
            "module_title": MODULE_TITLE,
            "subfamily": subfamily,
            "layout": "double",
            "params_tag": "0–6 无重复四位奇数 | 必含3(奇数!) | 补集变池",
            "title": "0–6 组无重复四位奇数且必含数字 3（必含奇数陷阱）",
            "source_ref": "A1 深度变式（0–6 扩展）",
            "answer_short": "204",
            "statement_html": (
                "从数字 $0,1,2,3,4,5,6$ 中任选 $4$ 个<strong>互不重复</strong>的数字组成四位<strong>奇数</strong>（首位不能为 $0$），"
                "且要求必须包含数字 $3$。求共有多少个这样的四位数？"
            ),
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>补集建模：</strong>仍用「全部合法四位奇数 $-$ 不含 $3$ 的合法四位奇数」，但高度警惕：<strong>$3$ 本身是奇数</strong>，剔除 $3$ 时个位候选奇数个数会从 $3$ 个减为 $2$ 个！</li>"
                "<li><strong>全部合法四位奇数：</strong>个位从 $\\{1,3,5\\}$ 选（$3$ 种）；首位避开 $0$ 与个位从余下 $5$ 数选（$5$ 种）；百位剩 $5$ 种；十位剩 $4$ 种："
                "$N_{\\text{全奇}} = 3\\times 5\\times 5\\times 4 = 300$。</li>"
                "<li><strong>不含 $3$ 的四位奇数：</strong>删去 $3$ 后剩余池为 $\\{0,1,2,4,5,6\\}$（$6$ 个数字），其中奇数仅剩 $\\{1,5\\}$（<strong>$2$ 种</strong>！）。"
                "首位避 $0$ 与个位有 $4$ 种，百位 $4$ 种，十位 $3$ 种："
                "$N_{\\text{无3奇}} = 2\\times 4\\times 4\\times 3 = 96$。</li>"
                "<li><strong>补集作差：</strong>$N = 300 - 96 = \\mathbf{204}$ 个"
                "（正面交叉验算：$3$ 在个位 $5\\times 5\\times 4=100$；$3$ 不在个位则个位 $\\{1,5\\}$ 有 $2$ 种，$3$ 在千位 $2\\times 5\\times 4=40$，$3$ 在百/十位 $2\\times 2\\times 4\\times 4=64$，$100+40+64=204$）。</li>"
                "</ol>"
            ),
            "check_html": (
                "Python 全枚举 $P(7,4)=840$ 组排列校验：$N_{\\text{全奇}}=300,\\;N_{\\text{无3奇}}=96,\\;N=\\mathbf{204}$。"
                "对比 A1：必含偶数 $2$ 时删 $2$ 不改变个位奇数个数；<strong>必含奇数 $3$ 时删 $3$ 会让个位从 $3$ 缩为 $2$</strong>！"
            ),
        }
    )
    pid_num += 1

    # ---- Part 3: Residue classification (6 problems) ----
    residue_specs = [
        # (N, pick_k, mod_m, src, title_sfx)
        (300, 3, 3, "PPT1 S25 原题", "（PPT1 S25 原题）"),
        (50, 2, 3, "A1b 原题", "（A1b 原题）"),
        (100, 2, 3, "A1b 邻域变式", ""),
        (100, 3, 3, "PPT1 S25 非整除周期变式", ""),
        (40, 2, 4, "余数分箱偶模扩展（模 4）", "（偶模防漏 (2,2)）"),
        (50, 2, 5, "余数分箱奇模扩展（模 5）", ""),
    ]

    for N, pick_k, mod_m, src, sfx in residue_specs:
        # Compute exact residue class sizes c_r = |{x in [1..N] : x % mod_m == r}|
        bins = [sum(1 for x in range(1, N + 1) if x % mod_m == r) for r in range(mod_m)]
        assert sum(bins) == N

        if pick_k == 2:
            # Brute force for pick_k == 2 (N <= 100, fast!)
            bf = sum(1 for a in range(1, N + 1) for b in range(a + 1, N + 1) if (a + b) % mod_m == 0)
            term_descs: list[str] = []
            term_vals: list[int] = []
            # r = 0 self-pair
            t0 = math.comb(bins[0], 2)
            term_descs.append(f"两数均余 $0$：$\\binom{{{bins[0]}}}{{2}}={t0}$")
            term_vals.append(t0)
            # complementary pairs (r, mod_m - r)
            for r in range(1, (mod_m + 1) // 2):
                s = mod_m - r
                tr = bins[r] * bins[s]
                term_descs.append(f"一余 ${r}$ 一余 ${s}$：${bins[r]}\\times {bins[s]}={tr}$")
                term_vals.append(tr)
            # If mod_m is even, middle residue r = mod_m // 2 self-pair!
            if mod_m % 2 == 0:
                mid = mod_m // 2
                tm = math.comb(bins[mid], 2)
                term_descs.append(f"两数均余 ${mid}$：$\\binom{{{bins[mid]}}}{{2}}={tm}$")
                term_vals.append(tm)
            ans = sum(term_vals)
            assert ans == bf, f"Residue ({N},{pick_k},{mod_m}) mismatch: {ans} != {bf}"

            q, rem = divmod(N, mod_m)
            bin_str = "，".join(f"$R_{{{r}}}={bins[r]}$" for r in range(mod_m))
            sum_expr = " + ".join(str(v) for v in term_vals)

            statement_html = (
                f"从整数集合 $[1,{N}]$ 中<strong>不计顺序</strong>任取 $2$ 个不同的数，"
                f"要求这两个数之和能被 ${mod_m}$ 整除。共有多少种取法？"
            )
            steps_html = (
                '<ol class="step-list">'
                f"<li><strong>按模 ${mod_m}$ 余数分箱：</strong>因 ${N}={mod_m}\\times {q}" + (f"+{rem}" if rem else "") + "$，"
                f"各余数类 $R_r=\\{{x\\in[1,{N}]\\mid x\\equiv r\\pmod{{{mod_m}}}\\}}$ 的元素个数依次为：{bin_str}（总和校验 ${'+'.join(map(str,bins))}={N}$）。</li>"
                f"<li><strong>列出全部互斥配对（和 $\\equiv 0\\pmod{{{mod_m}}}$）：</strong>{'；'.join(term_descs)}。</li>"
                f"<li><strong>分类相加得总取法：</strong>$N = {sum_expr} = \\mathbf{{{fmt_int(ans)}}}$ 种。</li>"
                "</ol>"
            )
            pitfall = (
                f"偶模 ${mod_m}$ 必防漏算<strong>自配对 $({mod_m//2},{mod_m//2})$</strong>！且异箱配对直接相乘（不除以 $2$），同箱取 $2$ 个用 $\\binom{{|R_r|}}{{2}}$。"
                if mod_m % 2 == 0
                else f"同箱取 $2$ 个无序用组合数 $\\binom{{|R_r|}}{{2}}$，异箱各取 $1$ 个天然有区分、直接相乘（绝不可再乘 $2$ 或除以 $2$）。"
            )
            check_html = f"Python 暴力枚举全部 $\\binom{{{N}}}{{2}}={math.comb(N,2)}$ 对数字验证 $N=\\mathbf{{{fmt_int(ans)}}}$。{pitfall}"

        else:  # pick_k == 3, mod_m == 3
            assert mod_m == 3
            c0, c1, c2 = bins[0], bins[1], bins[2]
            t0 = math.comb(c0, 3)
            t1 = math.comb(c1, 3)
            t2 = math.comb(c2, 3)
            tmix = c0 * c1 * c2
            ans = t0 + t1 + t2 + tmix

            # Independent verification
            if N <= 120:
                bf = sum(1 for a, b, c in itertools.combinations(range(1, N + 1), 3) if (a + b + c) % 3 == 0)
                assert ans == bf, f"Brute force mismatch for ({N},3,3)"
            else:
                # Independent DP over [1..N] tracking (count_picked, sum mod 3)
                dp = [[0] * 3 for _ in range(4)]
                dp[0][0] = 1
                for x in range(1, N + 1):
                    r = x % 3
                    for k_i in range(3, 0, -1):
                        for s in range(3):
                            dp[k_i][(s + r) % 3] += dp[k_i - 1][s]
                assert ans == dp[3][0], f"DP mismatch for ({N},3,3): {ans} != {dp[3][0]}"

            q, rem = divmod(N, 3)
            statement_html = (
                f"从整数集合 $[1,{N}]$ 中<strong>不计顺序</strong>任取 $3$ 个不同的数，"
                f"要求这三个数之和能被 $3$ 整除。共有多少种取法？"
            )
            if c0 == c1 == c2:
                same_expr = f"3\\binom{{{c0}}}{{3}} = 3\\times {fmt_int(t0)} = {fmt_int(3*t0)}"
                mix_expr = f"{c0}^3 = {fmt_int(tmix)}"
                sum_line = f"N = 3\\binom{{{c0}}}{{3}} + {c0}^3 = {fmt_int(3*t0)} + {fmt_int(tmix)} = \\mathbf{{{fmt_int(ans)}}}"
            else:
                same_expr = (
                    f"\\binom{{{c0}}}{{3}}+\\binom{{{c1}}}{{3}}+\\binom{{{c2}}}{{3}} "
                    f"= {fmt_int(t0)}+{fmt_int(t1)}+{fmt_int(t2)} = {fmt_int(t0+t1+t2)}"
                )
                mix_expr = f"{c0}\\times {c1}\\times {c2} = {fmt_int(tmix)}"
                sum_line = (
                    f"N = ({fmt_int(t0)}+{fmt_int(t1)}+{fmt_int(t2)}) + {fmt_int(tmix)} "
                    f"= {fmt_int(t0+t1+t2)} + {fmt_int(tmix)} = \\mathbf{{{fmt_int(ans)}}}"
                )
            steps_html = (
                '<ol class="step-list">'
                f"<li><strong>按模 $3$ 余数分三箱：</strong>因 ${N}=3\\times {q}" + (f"+{rem}" if rem else "") + "$，"
                f"得余 $0$ 类 $|R_0|={c0}$、余 $1$ 类 $|R_1|={c1}$、余 $2$ 类 $|R_2|={c2}$（核对 ${c0}+{c1}+{c2}={N}$）。</li>"
                f"<li><strong>列出全部 $4$ 种互斥余数组合（三余数和 $\\equiv 0\\pmod 3$）：</strong>"
                f"① 同箱三类 $(0,0,0),(1,1,1),(2,2,2)$，合计 ${same_expr}$；"
                f"② 各箱取 $1$ 个 $(0,1,2)$，有 ${mix_expr}$。</li>"
                f"<li><strong>合并求和：</strong>${sum_line}$ 种。</li>"
                "</ol>"
            )
            pitfall_3 = (
                "当 $N$ 非 $3$ 的倍数时三箱不等大（如 $33,34,33$），切忌误套 $3\\binom{q}{3}+q^3$！"
                if rem
                else "余数 $0,1,2$ 各取 1 个因来源不同直接相乘，绝不再乘 $3!$！"
            )
            check_html = (
                f"Python 独立{'全组合暴力枚举' if N <= 120 else '逐数余数状态 DP'}校验 $N=\\mathbf{{{fmt_int(ans)}}}$。"
                f"避坑：三数之和被 $3$ 整除共有 <strong>$4$ 类</strong>（全余 0 / 全余 1 / 全余 2 / 余 0,1,2 各一），"
                f"{pitfall_3}"
            )

        probs.append(
            {
                "id": f"C8-{pid_num:02d}",
                "module": MODULE_ID,
                "module_title": MODULE_TITLE,
                "subfamily": subfamily,
                "layout": "double",
                "params_tag": f"[1,{N}] 取{pick_k}数 | 和被{mod_m}整除 | 余数分箱",
                "title": f"[1,{N}] 取 {pick_k} 个不同数和被 {mod_m} 整除{sfx}",
                "source_ref": src,
                "answer_short": fmt_int(ans),
                "statement_html": statement_html,
                "visual_svg": "",
                "visual_caption": "",
                "steps_html": steps_html,
                "check_html": check_html,
            }
        )
        pid_num += 1

    assert len(probs) == 12
    return probs


def build_c8d_problems() -> list[dict[str, Any]]:
    """C8D · Prüfer 编解码与指定度数树计数（8 题，single，每题高清 SVG）."""
    probs: list[dict[str, Any]] = []
    subfamily = "C8D · Prüfer 编解码与指定度数树"
    pid_num = 41

    # ---- Helper for decoding problems ----
    def make_decode_prob(
        code: list[int],
        coords: dict[int, tuple[float, float]],
        title: str,
        src: str,
        extra_question: str = "",
        extra_ppt_note: str = "",
        include_reencode: bool = False,
    ) -> dict[str, Any]:
        nonlocal pid_num
        n = len(code) + 2
        edges, trace = prufer_decode(code)
        degs = verify_tree_and_prufer(n, edges, code)
        step_labels = {}
        for tr in trace:
            u, v = tr["edge"]
            ekey = (min(u, v), max(u, v))
            step_labels[ekey] = "末" if tr.get("final") else str(tr["step"])

        svg = render_tree_svg(n, edges, code, coords, mode="decode", step_labels=step_labels)
        code_str = "(" + ", ".join(str(x) for x in code) + ")"
        edge_list_str = ",\\;".join(f"({min(u,v)},{max(u,v)})" for u, v in edges)

        # Build step table
        rows = []
        for tr in trace:
            if tr.get("final"):
                u, v = tr["edge"]
                rows.append(
                    f'<tr><td>收尾</td><td>$\\{{{",".join(map(str,tr["pool"]))}\\}}$</td>'
                    f"<td>空 $()$</td><td>余下 2 点直连</td><td><strong>$({u},{v})$</strong></td></tr>"
                )
            else:
                u, v = tr["edge"]
                rows.append(
                    f'<tr><td>第 {tr["step"]} 步</td><td>$\\{{{",".join(map(str,tr["pool"]))}\\}}$</td>'
                    f'<td>$({",".join(map(str,tr["rem_before"]))})$</td>'
                    f'<td>最小不在码中点 <strong>${tr["leaf"]}$</strong>（候选 $\\{{{",".join(map(str,tr["avail_leaves"]))}\\}}$）</td>'
                    f"<td><strong>$({u},{v})$</strong></td></tr>"
                )
        table_html = (
            '<table class="term-table">'
            "<thead><tr><th>步序</th><th>当前顶点池 $V$</th><th>剩余序列 $P$</th><th>选最小不在 $P$ 中的点</th><th>连边</th></tr></thead>"
            f'<tbody>{"".join(rows)}</tbody></table>'
        )

        reenc_li = ""
        if include_reencode:
            enc_code, enc_trace = prufer_encode(n, edges)
            assert enc_code == code
            enc_steps = "；".join(
                f"第 {t['step']} 轮叶集 $\\{{{','.join(map(str,t['leaves']))}\\}}$，摘最小叶 ${t['removed']}$ 记邻点 ${t['neighbor']}$"
                for t in enc_trace
            )
            reenc_li = f"<li><strong>逆向编码复核：</strong>对还原树逐轮摘最小标号叶：{enc_steps}，恰好回得 Prüfer 码 $P={code_str}$。</li>"

        deg_str = "，".join(f"$\\deg({v})={degs[v]}$" for v in range(1, n + 1))
        ppt_li = f"<li><strong>PPT1 双行表对照：</strong>{extra_ppt_note}</li>" if extra_ppt_note else ""
        stmt_extra = f" {extra_question}" if extra_question else ""

        statement_html = (
            f"已知一棵 $n={n}$ 阶标号树（顶点编号 $1\\text{{–}}{n}$）的 Prüfer 编码为 $P={code_str}$。"
            f"请逐步还原出该树的全部 ${n-1}$ 条边，画出标号树结构，并验证各顶点的度数。{stmt_extra}"
        )
        steps_html = (
            '<ol class="step-list">'
            f"<li><strong>定阶与度数预告：</strong>码长为 ${n-2}$，故顶点数 $n=({n-2})+2={n}$，边数为 ${n-1}$。"
            f"由度数定理 $\\deg(v)=\\text{{出现次数}}(v)+1$，立即可预判各点度数：{deg_str}。</li>"
            f"<li><strong>逐步解码（最小未现顶点连序列首项）：</strong>{table_html}</li>"
            f"{ppt_li}"
            f"{reenc_li}"
            f"<li><strong>还原边集：</strong>全部 ${n-1}$ 条边为 $\\{{{edge_list_str}\\}}$（共 ${n-1}$ 边、连通无环，与度数预告逐点一致）。</li>"
            "</ol>"
        )
        check_html = (
            f"Python 双向校验 <code>encode(decode(P)) == P</code> 通过，BFS 验证连通无环且 $\\sum\\deg(v)={sum(degs.values())}=2({n}-1)$。"
            f"避坑：每步划掉的顶点和序列首项<strong>同步删除</strong>；当某点在剩余序列中的最后一次出现被划掉后，它在下一步就立即成为可选最小叶！"
        )

        p = {
            "id": f"C8-{pid_num:02d}",
            "module": MODULE_ID,
            "module_title": MODULE_TITLE,
            "subfamily": subfamily,
            "layout": "single",
            "params_tag": f"n={n} | Prüfer 解码 | P={code_str}",
            "title": title,
            "source_ref": src,
            "answer_short": " ".join(f"{min(u,v)}-{max(u,v)}" for u, v in edges),
            "statement_html": statement_html,
            "visual_svg": svg,
            "visual_caption": f"$n={n}$ 阶标号树（Prüfer 码 $P={code_str}$）解码还原图；边上圆标为连边步序，「末」为最后剩余两点的收尾边。",
            "steps_html": steps_html,
            "check_html": check_html,
        }
        pid_num += 1
        return p

    # ---- Helper for encoding problems ----
    def make_encode_prob(
        n: int,
        edges: list[tuple[int, int]],
        coords: dict[int, tuple[float, float]],
        title: str,
        src: str,
    ) -> dict[str, Any]:
        nonlocal pid_num
        code, enc_trace = prufer_encode(n, edges)
        degs = verify_tree_and_prufer(n, edges, code)
        removed_order = {t["removed"]: t["step"] for t in enc_trace}
        svg = render_tree_svg(n, edges, code, coords, mode="encode", removed_order=removed_order)
        code_str = "(" + ", ".join(str(x) for x in code) + ")"
        edge_list_str = ",\\;".join(f"({min(u,v)},{max(u,v)})" for u, v in sorted((min(u, v), max(u, v)) for u, v in edges))

        rows = []
        for t in enc_trace:
            rows.append(
                f'<tr><td>第 {t["step"]} 轮</td>'
                f'<td>$\\{{{",".join(map(str,t["leaves"]))}\\}}$</td>'
                f'<td><strong>${t["removed"]}$</strong></td>'
                f'<td><strong>${t["neighbor"]}$</strong></td>'
                f'<td>$({",".join(map(str,t["code_so_far"]))})$</td></tr>'
            )
        table_html = (
            '<table class="term-table">'
            "<thead><tr><th>轮次</th><th>当前所有叶子（度=1）</th><th>摘除最小标号叶</th><th>记录其唯一邻点</th><th>已得序列</th></tr></thead>"
            f'<tbody>{"".join(rows)}</tbody></table>'
        )
        rem_nodes = sorted(set(range(1, n + 1)) - set(removed_order.keys()))
        deg_str = "，".join(f"$\\deg({v})={degs[v]}$" for v in range(1, n + 1))

        statement_html = (
            f"给定一棵 $n={n}$ 阶标号树 $T$（结构如上图），其边集为 $E=\\{{{edge_list_str}\\}}$。"
            f"请按 Prüfer 编码规则逐轮摘除当前标号最小的叶子，写出该树对应的长度为 ${n-2}$ 的 Prüfer 序列，并用度数定理复核。"
        )
        steps_html = (
            '<ol class="step-list">'
            f"<li><strong>统计初始度数与叶子集：</strong>各点度数为 {deg_str}；初始叶子（度为 $1$）共 ${sum(1 for d in degs.values() if d==1)}$ 个，"
            f"每次摘除标号最小叶并记录其唯一邻点，重复 $n-2={n-2}$ 轮直至仅剩 $2$ 个顶点。</li>"
            f"<li><strong>逐轮摘叶编码表：</strong>{table_html}</li>"
            f"<li><strong>收尾与结果：</strong>第 ${n-2}$ 轮结束后恰好剩余 $2$ 个顶点 $\\{{{rem_nodes[0]},{rem_nodes[1]}\\}}$（必含最大标号 ${n}$），停止编码。"
            f"故该树的 Prüfer 编码为 $\\mathbf{{P = {code_str}}}$。</li>"
            f"<li><strong>度数校验：</strong>各顶点在 $P={code_str}$ 中的出现次数加 $1$ 恰好完全还原上述度数表，无遗漏。</li>"
            "</ol>"
        )
        check_html = (
            f"Python 双向检验 <code>decode({code_str})</code> 精确还原全部 ${n-1}$ 条原边。"
            f"高危避坑：每次记录的是<strong>被摘叶子的邻点</strong>（内点），绝不是被摘叶子本身！且最大标号顶点 ${n}$ 永不会被摘除。"
        )

        p = {
            "id": f"C8-{pid_num:02d}",
            "module": MODULE_ID,
            "module_title": MODULE_TITLE,
            "subfamily": subfamily,
            "layout": "single",
            "params_tag": f"n={n} | Prüfer 编码 | P={code_str}",
            "title": title,
            "source_ref": src,
            "answer_short": f"P = {code_str}",
            "statement_html": statement_html,
            "visual_svg": svg,
            "visual_caption": f"$n={n}$ 阶标号树逐轮摘叶编码示意；顶点右上角琥珀圆标为该叶被摘除的轮次，最终仅剩 $\\{{{rem_nodes[0]},{rem_nodes[1]}\\}}$。",
            "steps_html": steps_html,
            "check_html": check_html,
        }
        pid_num += 1
        return p

    # C8-41: PPT1 S53-54 原题 P=(3,1,5,5,1) decode
    coords_41 = {
        2: (46, 84),
        3: (116, 84),
        1: (196, 84),
        7: (196, 30),
        5: (278, 84),
        4: (336, 44),
        6: (336, 124),
    }
    probs.append(
        make_decode_prob(
            [3, 1, 5, 5, 1],
            coords_41,
            "Prüfer 码 P=(3,1,5,5,1) 解码还原 7 阶树（PPT1 S53–54 原题）",
            "PPT1 S53–54 原题",
            extra_ppt_note=(
                "课件亦将 $P$ 排序后插入 $1234567$ 得 $a'=111233455567$（共 $2n-2=12$ 元），每步从 $a'$ 删去最小<strong>无重元</strong>并同步删 $P$ 首项与 $a'$ 中对应的一个同值元，与上表每步结果完全等价。"
            ),
        )
    )

    # C8-42: PPT1 S52 原题 7-vertex tree encode -> (3,1,5,5,1)
    edges_42 = [(2, 3), (3, 1), (1, 7), (1, 5), (5, 4), (5, 6)]
    probs.append(
        make_encode_prob(
            7,
            edges_42,
            coords_41,
            "7 阶标号树逐轮摘叶求 Prüfer 码（PPT1 S52 原题）",
            "PPT1 S52 原题",
        )
    )

    # C8-43: A4 原题 P=(4,4,2,4) decode (n=6)
    # Edges: (1,4),(3,4),(5,2),(2,4),(4,6)
    coords_43 = {
        1: (78, 42),
        3: (78, 126),
        4: (184, 84),
        6: (184, 28),
        2: (274, 84),
        5: (342, 84),
    }
    probs.append(
        make_decode_prob(
            [4, 4, 2, 4],
            coords_43,
            "Prüfer 码 P=(4,4,2,4) 解码与顶点度数（A4 原题）",
            "A4 原题 / PPT1 S49–57",
            extra_question="并专门核对顶点 $4$ 的度数。",
        )
    )

    # C8-44: n=5 decode P=(2,2,4) + re-encode verify
    # Edges: (1,2),(3,2),(2,4),(4,5)
    coords_44 = {
        1: (66, 44),
        3: (66, 124),
        2: (166, 84),
        4: (258, 84),
        5: (336, 84),
    }
    probs.append(
        make_decode_prob(
            [2, 2, 4],
            coords_44,
            "5 阶标号树 Prüfer 解码 P=(2,2,4) 与双向编码复核",
            "PPT1 S52–54 小阶双向训练",
            include_reencode=True,
        )
    )

    # C8-45: n=6 non-star branching tree encode
    # Edges: (1,3),(3,5),(2,5),(5,6),(4,6) -> internal nodes {3,5,6}, Prüfer=(3,5,5,6)
    edges_45 = [(1, 3), (3, 5), (2, 5), (5, 6), (4, 6)]
    coords_45 = {
        1: (48, 84),
        3: (122, 84),
        5: (206, 84),
        2: (206, 28),
        6: (290, 84),
        4: (346, 44),
    }
    probs.append(
        make_encode_prob(
            6,
            edges_45,
            coords_45,
            "6 阶含分支非星形标号树求 Prüfer 码（三内点动态产叶）",
            "PPT1 S52 变式（非星形多分支）",
        )
    )

    # C8-46: n=8 decode P=(3,3,6,2,6,1)
    # Edges: (4,3),(5,3),(3,6),(7,2),(2,6),(6,1),(1,8)
    coords_46 = {
        4: (44, 42),
        5: (44, 126),
        3: (116, 84),
        6: (196, 84),
        2: (196, 138),
        7: (278, 138),
        1: (278, 54),
        8: (346, 54),
    }
    probs.append(
        make_decode_prob(
            [3, 3, 6, 2, 6, 1],
            coords_46,
            "8 阶标号树 Prüfer 解码 P=(3,3,6,2,6,1)（完整 7 步表）",
            "PPT1 S53–54 高阶扩展（n=8）",
        )
    )

    # C8-47: Specified degree counting on n=6 labeled trees
    # Q1: deg(4) = 4 -> cnt(4) = 3 in length 4 -> C(4,3) * 5 = 20
    # Q2: deg(1) = 3, deg(2) = 2 -> cnt(1)=2, cnt(2)=1, 1 remaining slot from {3,4,5,6} -> 4!/(2!1!1!) * 4 = 48
    bf_q1 = sum(1 for p in itertools.product(range(1, 7), repeat=4) if p.count(4) == 3)
    bf_q2 = sum(1 for p in itertools.product(range(1, 7), repeat=4) if p.count(1) == 2 and p.count(2) == 1)
    ans_q1 = math.comb(4, 3) * 5
    ans_q2 = (math.factorial(4) // (math.factorial(2) * 1 * 1)) * 4
    assert ans_q1 == bf_q1 == 20
    assert ans_q2 == bf_q2 == 48

    # Representative tree for Q2: P=(1,1,2,5) -> edges (3,1),(4,1),(1,2),(2,5),(5,6)
    samp_edges_47, _ = prufer_decode([1, 1, 2, 5])
    samp_coords_47 = {
        3: (322, 54),
        4: (322, 132),
        1: (382, 92),
        2: (442, 92),
        5: (496, 92),
        6: (536, 52),
    }
    svg_47 = render_degree_slot_svg(
        "6 阶树 Prüfer 槽位模型（码长 n-2=4）",
        [("1", "#dbeafe", "#1d4ed8"), ("1", "#dbeafe", "#1d4ed8"), ("2", "#dcfce7", "#059669"), ("x∉{1,2}", "#fef3c7", "#b45309")],
        [
            "① deg(4)=4 ⇔ 4 出现 3 次，余 1 位从其余 5 点选：",
            "   C(4,3)·5 = 4×5 = 20 棵（全空间 6⁴ = 1296）",
            "② deg(1)=3, deg(2)=2 ⇔ 1 现 2 次、2 现 1 次：",
            "   多重排 4!/(2!1!1!) × 4 = 12×4 = 48 棵",
        ],
        6,
        samp_edges_47,
        [1, 1, 2, 5],
        samp_coords_47,
    )

    probs.append(
        {
            "id": f"C8-{pid_num:02d}",
            "module": MODULE_ID,
            "module_title": MODULE_TITLE,
            "subfamily": subfamily,
            "layout": "single",
            "params_tag": "n=6 标号树 | 指定点度数 | deg(4)=4 & (deg1=3,deg2=2)",
            "title": "6 阶标号树指定顶点度数计数（Cayley + Prüfer 槽位法）",
            "source_ref": "A4 变式 2 + 双点约束扩展 / PPT1 S55",
            "answer_short": "① 20 棵 / ② 48 棵",
            "statement_html": (
                "在全部 $6^4=1296$ 棵顶点编号为 $1\\text{–}6$ 的标号树中，分别求："
                "① 仅要求顶点 $4$ 的度数恰好为 $\\deg(4)=4$ 的树有多少棵？"
                "② 同时要求 $\\deg(1)=3$ 且 $\\deg(2)=2$（其余顶点度数不限）的树有多少棵？"
            ),
            "visual_svg": svg_47,
            "visual_caption": "Prüfer 码长 $n-2=4$ 的槽位填充示意（左）及满足 $\\deg(1)=3,\\,\\deg(2)=2$ 的代表树 $P=(1,1,2,5)$（右）。",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>核心转化定理：</strong>$6$ 阶标号树与元素取自 $\\{1,2,3,4,5,6\\}$、长度为 $6-2=4$ 的 Prüfer 序列一一对应，"
                "且任意顶点 $v$ 满足 $\\deg(v)=d \\iff v$ 在序列中<strong>恰好出现 $d-1$ 次</strong>。</li>"
                "<li><strong>① 仅限 $\\deg(4)=4$：</strong>等价于长度为 $4$ 的序列中数字 $4$ 恰好出现 $4-1=3$ 次，其余 $1$ 个槽位不得填 $4$。"
                "先选 $3$ 个位置填 $4$（$\\binom{4}{3}=4$ 种），余下 $1$ 位从 $\\{1,2,3,5,6\\}$ 任选（$5$ 种）："
                '<div class="formula-box">$$N_1 = \\binom{4}{3}\\cdot 5^1 = 4\\times 5 = \\mathbf{20}$$</div></li>'
                "<li><strong>② 同时限 $\\deg(1)=3,\\,\\deg(2)=2$：</strong>等价于长度为 $4$ 的序列中数字 $1$ 恰好出现 $3-1=2$ 次、数字 $2$ 恰好出现 $2-1=1$ 次，"
                "剩余 $4-2-1=1$ 个槽位只能从 $\\{3,4,5,6\\}$ 中选（<strong>绝不可再填 $1$ 或 $2$</strong>，否则破坏精确度数！）。"
                "先选该非 $\\{1,2\\}$ 符号（$4$ 种），再把多重集 $\\{1,1,2,x\\}$ 全排列（$\\frac{4!}{2!1!1!}=12$ 种）："
                '<div class="formula-box">$$N_2 = \\frac{4!}{2!\\,1!\\,1!}\\cdot 4 = 12\\times 4 = \\mathbf{48}$$</div></li>'
                "</ol>"
            ),
            "check_html": (
                "Python 暴力遍历全部 $6^4=1296$ 条 Prüfer 序列实测：$N_1=\\mathbf{20},\\;N_2=\\mathbf{48}$。"
                "高频致命坑：第 ② 问的剩余 $1$ 个自由槽位<strong>必须排除已定度数的点 $\\{1,2\\}$</strong>（是乘 $4$ 而非乘 $6$！）。"
            ),
        }
    )
    pid_num += 1

    # C8-48: Specified degree sequence on n=7 labeled trees
    # Handshake theorem: sum(d_i) = 2*(7-1) = 12 => degree sequence (3,2,2,2,1,1,1), Prüfer counts (2,1,1,1,0,0,0)
    # Fixed labeled vertices (deg(1)=3, deg(2)=deg(3)=deg(4)=2, deg(5)=deg(6)=deg(7)=1): 5! / (2!1!1!1!) = 60
    # Unspecified vertex labels (multiset of degrees is {3,2,2,2,1,1,1}): C(7,1)*C(6,3)*60 = 140*60 = 8400
    fixed_deg_ans = math.factorial(5) // (math.factorial(2) * 1 * 1 * 1)
    label_assign = math.comb(7, 1) * math.comb(6, 3)
    unspec_deg_ans = label_assign * fixed_deg_ans

    # Brute-force over all 7^5 = 16807 Prüfer sequences!
    bf_fixed = 0
    bf_unspec = 0
    target_multiset = (1, 1, 1, 2, 2, 2, 3)
    for seq in itertools.product(range(1, 8), repeat=5):
        c = Counter(seq)
        degs_tup = tuple(c[v] + 1 for v in range(1, 8))
        if degs_tup == (3, 2, 2, 2, 1, 1, 1):
            bf_fixed += 1
        if tuple(sorted(degs_tup)) == target_multiset:
            bf_unspec += 1
    assert fixed_deg_ans == bf_fixed == 60
    assert unspec_deg_ans == bf_unspec == 8400

    # Representative tree: P = (1,1,2,3,4) -> deg(1)=3, deg(2)=deg(3)=deg(4)=2, leaves {5,6,7}
    samp_edges_48, _ = prufer_decode([1, 1, 2, 3, 4])
    # Edges of (1,1,2,3,4): (5,1),(6,1),(1,2),(2,3),(3,4),(4,7)
    samp_coords_48 = {
        5: (314, 52),
        6: (314, 132),
        1: (368, 92),
        2: (420, 92),
        3: (472, 92),
        4: (524, 92),
        7: (524, 38),
    }
    svg_48 = render_degree_slot_svg(
        "7 阶树度序列 (3,2,2,2,1,1,1) 多重排模型",
        [
            ("1", "#dbeafe", "#1d4ed8"),
            ("1", "#dbeafe", "#1d4ed8"),
            ("2", "#dcfce7", "#059669"),
            ("3", "#dcfce7", "#059669"),
            ("4", "#dcfce7", "#059669"),
        ],
        [
            "握手校验：3+2+2+2+1+1+1 = 12 = 2(7-1) ✓",
            "出现次数：(d_i-1) = (2,1,1,1,0,0,0)，和 = 5",
            "① 固定各点度数：5! / (2!1!1!1!) = 60 棵",
            "② 仅给度多重集：C(7,1)C(6,3)×60 = 8400 棵",
        ],
        7,
        samp_edges_48,
        [1, 1, 2, 3, 4],
        samp_coords_48,
    )

    probs.append(
        {
            "id": f"C8-{pid_num:02d}",
            "module": MODULE_ID,
            "module_title": MODULE_TITLE,
            "subfamily": subfamily,
            "layout": "single",
            "params_tag": "n=7 标号树 | 度序列(3,2,2,2,1,1,1) | 固定点 vs 未指定点",
            "title": "7 阶标号树指定度序列 (3,2,2,2,1,1,1) 的双口径多重排计数",
            "source_ref": "PPT1 S55 多项式系数定理 + 双口径辨析",
            "answer_short": "指定点 60 / 未指定点 8,400",
            "statement_html": (
                "考虑 $n=7$ 阶标号树（顶点集 $\\{1,2,3,4,5,6,7\\}$），其度序列为 $(3,2,2,2,1,1,1)$。"
                "请严格区分以下两种常见考题口径并分别求解："
                "① <strong>指定各标号点度数</strong>：固定 $\\deg(1)=3,\\;\\deg(2)=\\deg(3)=\\deg(4)=2,\\;\\deg(5)=\\deg(6)=\\deg(7)=1$；"
                "② <strong>仅指定度序列多重集</strong>：只要求某 $1$ 个顶点度为 $3$、某 $3$ 个顶点度为 $2$、余下 $3$ 个顶点为叶子。"
            ),
            "visual_svg": svg_48,
            "visual_caption": "长度 $n-2=5$ 的 Prüfer 码多重集 $\\{1,1,2,3,4\\}$ 排列模型（左）与代表树 $P=(1,1,2,3,4)$（右）。",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>先验握手定理（防无效度序列）：</strong>任何 $n=7$ 阶树必满足 $\\sum_{i=1}^{7} d_i = 2(n-1) = 12$。"
                "核对 $3+2+2+2+1+1+1=12$ 成立（且各 $d_i\\ge 1$），对应 Prüfer 序列中各点出现次数 $d_i-1$ 为 $(2,1,1,1,0,0,0)$，和为 $2+1+1+1=5=n-2$。</li>"
                "<li><strong>① 指定具体标号点度数（多重集全排列）：</strong>此时 Prüfer 序列恰好由 $2$ 个「$1$」、$1$ 个「$2$」、$1$ 个「$3$」、$1$ 个「$4$」组成（$5,6,7$ 均不出现）。"
                "按多项式系数直接计算："
                '<div class="formula-box">$$N_{\\text{指定点}} = \\frac{(n-2)!}{\\prod_{i=1}^{n}(d_i-1)!} = \\frac{5!}{2!\\,1!\\,1!\\,1!\\,0!\\,0!\\,0!} = \\frac{120}{2} = \\mathbf{60}$$</div></li>'
                "<li><strong>② 仅指定度序列多重集（先给度数分标签，再乘多重排）：</strong>先从 $7$ 个标号点中选 $1$ 个作 $3$ 度点（$\\binom{7}{1}=7$），"
                "再从余下 $6$ 点中选 $3$ 个作 $2$ 度点（$\\binom{6}{3}=20$），最后 $3$ 点自动为叶子（$\\binom{3}{3}=1$），"
                "标签分配共 $\\frac{7!}{1!\\,3!\\,3!}=7\\times 20 = 140$ 种；每种分配各有 $60$ 棵树："
                '<div class="formula-box">$$N_{\\text{未指定点}} = \\binom{7}{1}\\binom{6}{3}\\cdot \\frac{5!}{2!\\,1!\\,1!\\,1!} = 140\\times 60 = \\mathbf{8,400}$$</div></li>'
                "</ol>"
            ),
            "check_html": (
                "Python 遍历全部 $7^5=16,807$ 条 Prüfer 码实测：指定点恰 $\\mathbf{60}$ 棵、未指定点恰 $\\mathbf{8,400}$ 棵。"
                "双重避坑：① 先查 $\\sum d_i=2(n-1)$（如 $(3,2,2,1,1,1,1)$ 和仅为 $11\\ne 12$，根本不存在 $7$ 阶树！）；"
                "② 读清题面是「$d_1=3,d_2=2,\\dots$（指定标号，不乘分配数）」还是「度序列为 $\\{3,2,2,2,1,1,1\\}$（需乘 $\\frac{7!}{1!3!3!}$）」！"
            ),
        }
    )
    pid_num += 1

    assert len(probs) == 8
    return probs


def build_c8e_problems() -> list[dict[str, Any]]:
    """C8E · 字典序下一排列 & 康托展开正反求（8 题，double，4 页）."""
    probs: list[dict[str, Any]] = []
    subfamily = "C8E · 字典序下一排列与康托正反求"
    pid_num = 49

    def make_forward_prob(perm: list[int], title: str, src: str) -> dict[str, Any]:
        nonlocal pid_num
        n = len(perm)
        rank0, coeffs = cantor_rank(perm)
        rank1 = rank0 + 1
        nxt, tr = next_lex_perm(perm)
        assert nxt is not None
        # Also verify unrank(rank0) == perm
        u_cur, _, _ = cantor_unrank(n, rank0)
        assert u_cur == perm

        # Term-by-term expansion
        sym_terms = []
        num_terms = []
        for i, c_i in enumerate(coeffs):
            k = n - 1 - i
            fv = math.factorial(k)
            sym_terms.append(f"{c_i}\\cdot {k}!")
            num_terms.append(fmt_int(c_i * fv))
        sym_str = " + ".join(sym_terms)
        num_str = " + ".join(num_terms)
        med_str = "".join(str(x) for x in coeffs[:-1])

        p_str = fmt_perm(perm)
        nxt_str = fmt_perm(nxt)
        pv = tr["pivot_val"]
        sw = tr["swap_val"]
        suf_b = fmt_perm(tr["suffix_before"]) if n >= 8 else "(" + ",".join(map(str, tr["suffix_before"])) + ")"
        suf_as = fmt_perm(tr["suffix_after_swap"]) if n >= 8 else "(" + ",".join(map(str, tr["suffix_after_swap"])) + ")"
        suf_r = fmt_perm(tr["suffix_reversed"]) if n >= 8 else "(" + ",".join(map(str, tr["suffix_reversed"])) + ")"

        statement_html = (
            f"将 $1\\text{{–}}{n}$ 的全排列按字典序从小到大排列，给定排列 $\\pi = {p_str}$。"
            f"请：① 用四步法求紧跟在 $\\pi$ 后的<strong>下一个排列</strong>；"
            f"② 用康托展开（中介数）逐项求 $\\pi$ 的 <strong>0 基序号</strong>（最小排列为 $0$）与 <strong>1 基排名</strong>。"
        )
        steps_html = (
            '<ol class="step-list">'
            f"<li><strong>① 四步法求下一排列：</strong>从右向左找首个上升位：得转折数 <strong>${pv}$</strong>（右侧后缀 ${suf_b}$ 严格递减）；"
            f"在后缀中找刚好大于 ${pv}$ 的最小数 <strong>${sw}$</strong>；交换 ${pv}$ 与 ${sw}$ 得后缀 ${suf_as}$；"
            f"将该后缀翻转成升序 ${suf_r}$，即得下一排列 $\\mathbf{{{nxt_str}}}$。</li>"
            f"<li><strong>② 逐位统计右侧更小数（中介数/康托系数）：</strong>对 ${p_str}$ 逐位计右侧比它小的数字个数，得系数向量 "
            f"$c=({','.join(map(str,coeffs))})$（去掉末位 $0$ 即 PPT1 中介数 <code>{med_str}</code>）。</li>"
            f"<li><strong>逐项乘阶乘权重求和：</strong>"
            f"$r_0 = {sym_str} = {num_str} = \\mathbf{{{fmt_int(rank0)}}}$；"
            f"故 0 基序号为 $\\mathbf{{{fmt_int(rank0)}}}$，1 基排名为 $r_1 = r_0 + 1 = \\mathbf{{{fmt_int(rank1)}}}$。</li>"
            "</ol>"
        )
        check_html = (
            f"Python 校验 <code>unrank({fmt_plain(rank0)})=={p_str}</code> 且 <code>rank({nxt_str})=={fmt_plain(rank0+1)}</code>。"
            f"避坑：交换转折数与刚好更大的数后，<strong>千万别忘将交换点右侧整段降序后缀翻转为升序</strong>！"
        )

        p = {
            "id": f"C8-{pid_num:02d}",
            "module": MODULE_ID,
            "module_title": MODULE_TITLE,
            "subfamily": subfamily,
            "layout": "double",
            "params_tag": f"n={n} 顺算 | {p_str} → 下一项 & 康托排名",
            "title": title,
            "source_ref": src,
            "answer_short": f"下一:{nxt_str} | r₀={fmt_int(rank0)}",
            "statement_html": statement_html,
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": steps_html,
            "check_html": check_html,
        }
        pid_num += 1
        return p

    # C8-49: PPT1 S63-69 原题 839647521 forward
    probs.append(
        make_forward_prob(
            [8, 3, 9, 6, 4, 7, 5, 2, 1],
            "9 元排列 839647521 求下一排列与康托排名（PPT1 S63–69 原题）",
            "PPT1 S63–69 原题",
        )
    )

    # C8-50: PPT1 S70-71 原题 reverse from intermediary 72642321 (and rank0=297191) -> 839647521
    r0_50, c_50 = cantor_rank([8, 3, 9, 6, 4, 7, 5, 2, 1])
    perm_50, c_chk_50, st_50 = cantor_unrank(9, r0_50)
    assert perm_50 == [8, 3, 9, 6, 4, 7, 5, 2, 1] and c_chk_50 == c_50 == [7, 2, 6, 4, 2, 3, 2, 1, 0]
    pick_trace_50 = "；".join(
        f"第{s['pos']}位取下标 ${s['q']}\\to\\mathbf{{{s['picked']}}}$" for s in st_50
    )
    div_trace_50 = "，".join(
        f"${fmt_int(s['rem_in'])}={s['q']}\\cdot {s['fact_k']}!+{fmt_int(s['r'])}$" for s in st_50[:-1]
    )

    probs.append(
        {
            "id": f"C8-{pid_num:02d}",
            "module": MODULE_ID,
            "module_title": MODULE_TITLE,
            "subfamily": subfamily,
            "layout": "double",
            "params_tag": f"n=9 反算 | 中介数72642321 / r₀={fmt_int(r0_50)}",
            "title": f"由中介数 72642321（r₀={fmt_int(r0_50)}）反求 9 元排列（PPT1 S70–71 原题）",
            "source_ref": "PPT1 S70–71 原题",
            "answer_short": "839647521",
            "statement_html": (
                f"在 $1\\text{{–}}9$ 的字典序全排列中，已知某排列的中介数为 <code>72642321</code>"
                f"（等价于 0 基序号 $r_0={fmt_int(r0_50)}$）。请反求出该 9 元排列。"
            ),
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                f"<li><strong>由序号化中介数（逐级除以 $8!,7!,\\dots,1!$）：</strong>{div_trace_50}，补末位 $0$ 得 0 基下标向量 $c=(7,2,6,4,2,3,2,1,0)$。</li>"
                f"<li><strong>升序候选池逐位抽取（下标从 $0$ 起）：</strong>初始池 $[1,2,3,4,5,6,7,8,9]$，按 $c_i$ 依次弹出："
                f"{pick_trace_50}（每次取走后将剩余数字保持升序重排）。</li>"
                f"<li><strong>拼出排列并顺算复核：</strong>得 9 元排列 $\\mathbf{{839647521}}$"
                f"（核对：首位 $8$ 左侧 $7$ 个数 $[1..7]$ 全在其右 $\\Rightarrow c_1=7$，与中介数 <code>72642321</code> 完全吻合）。</li>"
                "</ol>"
            ),
            "check_html": (
                f"Python 逆康托函数校验 <code>unrank(9, {r0_50}) == [8,3,9,6,4,7,5,2,1]</code> 且与 PPT1 逐位减 $1$ 填数法结果完全一致。"
                "避坑：维护候选池抽取时<strong>下标从 $0$ 开始</strong>（$c_i=0$ 取当前池中最小元），切勿按 1 基错位！"
            ),
        }
    )
    pid_num += 1

    # C8-51: A3 原题 (3,1,4,5,2) forward
    probs.append(
        make_forward_prob(
            [3, 1, 4, 5, 2],
            "5 元排列 (3,1,4,5,2) 顺算排名与下一排列（A3 原题）",
            "A3 原题 / PPT1 S58–71",
        )
    )

    # C8-52: A3 变式 1 reverse from rank0 = 52 (plus contrast 1-based rank = 52!)
    perm_52_r0, c_52_r0, st_52_r0 = cantor_unrank(5, 52)
    perm_52_r1, _, _ = cantor_unrank(5, 51)
    assert perm_52_r0 == [3, 1, 5, 2, 4] and perm_52_r1 == [3, 1, 4, 5, 2]
    div_52 = "；".join(f"${s['rem_in']}={s['q']}\\cdot {s['fact_k']}!+{s['r']}$" for s in st_52_r0[:-1])
    pick_52 = "；".join(
        f"下标 ${s['q']}$ 取 $\\mathbf{{{s['picked']}}}$（池 ${s['pool_before']}$）" for s in st_52_r0
    )

    probs.append(
        {
            "id": f"C8-{pid_num:02d}",
            "module": MODULE_ID,
            "module_title": MODULE_TITLE,
            "subfamily": subfamily,
            "layout": "double",
            "params_tag": "n=5 反算 | r₀=52 → (3,1,5,2,4) | 0基/1基对照",
            "title": "5 元排列由 0 基编号 52 反求排列（A3 变式 1 原题）",
            "source_ref": "A3 变式 1 原题 / PPT1 S70",
            "answer_short": "(3,1,5,2,4) [1基第52:(3,1,4,5,2)]",
            "statement_html": (
                "将 $1\\text{–}5$ 的全排列按字典序编号，最小排列 $(1,2,3,4,5)$ 编号为 $0$。"
                "求 <strong>0 基编号为 $52$</strong> 的排列（并顺带对照：若题面改为「第 $52$ 个（1 基）」，答案有何不同？）。"
            ),
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                f"<li><strong>阶乘进位带余除法：</strong>将 $52$ 依次除以 $4!=24,\\;3!=6,\\;2!=2,\\;1!=1$：{div_52}，补末位 $0$ 得 $c=(2,0,2,0,0)$"
                f"（校验 $2\\cdot 24+0\\cdot 6+2\\cdot 2+0\\cdot 1=52$）。</li>"
                f"<li><strong>升序池逐位抽取：</strong>{pick_52}。</li>"
                f"<li><strong>结论与 1 基对照：</strong>0 基编号 $52$ 对应 $\\mathbf{{(3,1,5,2,4)}}$（恰为上题 $(3,1,4,5,2)$ 的下一排列！）；"
                f"若题面说「第 $52$ 个（1 基）」，需先减 $1$ 转为 $r_0=51$，对应 $(3,1,4,5,2)$。</li>"
                "</ol>"
            ),
            "check_html": (
                "Python 校验 <code>rank([3,1,5,2,4])==52</code>，与 A3 主解四步法求得的下一排列完全闭合。"
                "口诀：见「编号从 $0$ 起」直接除；见「第 $k$ 个（从 $1$ 起）」<strong>先算 $r_0=k-1$ 再除</strong>！"
            ),
        }
    )
    pid_num += 1

    # C8-53: n=6 forward (4,2,6,5,3,1) — long descending suffix!
    probs.append(
        make_forward_prob(
            [4, 2, 6, 5, 3, 1],
            "6 元排列 (4,2,6,5,3,1) 顺算（长降序后缀 6531）",
            "PPT1 S63–69 邻域变式（n=6）",
        )
    )

    # C8-54: n=6 reverse 0-based 400 vs 1-based 400 (i.e. r0=399)
    p6_r0, c6_r0, st6_r0 = cantor_unrank(6, 400)
    p6_r1, c6_r1, st6_r1 = cantor_unrank(6, 399)
    nxt_check, _ = next_lex_perm(p6_r1)
    assert nxt_check == p6_r0
    div_400 = "；".join(f"${s['rem_in']}={s['q']}\\cdot {s['fact_k']}!+{s['r']}$" for s in st6_r0[:-1])
    pick_400 = "→".join(f"c_{s['pos']}={s['q']}:\\mathbf{{{s['picked']}}}" for s in st6_r0)
    div_399 = "；".join(f"${s['rem_in']}={s['q']}\\cdot {s['fact_k']}!+{s['r']}$" for s in st6_r1[:-1])
    pick_399 = "→".join(f"c_{s['pos']}={s['q']}:\\mathbf{{{s['picked']}}}" for s in st6_r1)

    probs.append(
        {
            "id": f"C8-{pid_num:02d}",
            "module": MODULE_ID,
            "module_title": MODULE_TITLE,
            "subfamily": subfamily,
            "layout": "double",
            "params_tag": f"n=6 反算 | 0基400 vs 1基400 双口径对照",
            "title": "6 元排列反算：0 基编号 400 与 1 基第 400 个双口径对照",
            "source_ref": "PPT1 S70 双口径防坑专题（n=6）",
            "answer_short": f"0基:{fmt_perm(p6_r0)} / 1基:{fmt_perm(p6_r1)}",
            "statement_html": (
                "对 $1\\text{–}6$ 的全部 $6!=720$ 个字典序排列，分别求："
                "① <strong>0 基编号为 $400$</strong>（即先于它的排列恰有 $400$ 个）的排列；"
                "② <strong>1 基排名第 $400$ 个</strong>（等价于 $r_0=399$）的排列，并验证两者互为相邻项。"
            ),
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                f"<li><strong>① 0 基编号 $r_0=400$：</strong>逐级除以 $5!=120,4!=24,3!=6,2!=2,1!=1$：{div_400}，得 $c=({','.join(map(str,c6_r0))})$。"
                f"从 $[1,2,3,4,5,6]$ 逐位抽取：${pick_400}$，得 $\\mathbf{{{fmt_perm(p6_r0)}}}$。</li>"
                f"<li><strong>② 1 基第 $400$ 个（先减 $1$ 化为 $r_0=399$）：</strong>逐级带余除法：{div_399}，得 $c'=({','.join(map(str,c6_r1))})$。"
                f"逐位抽取：${pick_399}$，得 $\\mathbf{{{fmt_perm(p6_r1)}}}$。</li>"
                f"<li><strong>相邻性闭环验算：</strong>对 ${fmt_perm(p6_r1)}$ 用四步法求下一排列（转折点与后缀翻转），恰好得到 ${fmt_perm(p6_r0)}$，相差恰为 $1$ 位。</li>"
                "</ol>"
            ),
            "check_html": (
                f"Python 校验 <code>rank({p6_r1})==399</code>、<code>rank({p6_r0})==400</code> 且 <code>next({p6_r1})=={p6_r0}</code>。"
                "审题第一秒先画圈：看到「序号/先于它的个数/0起」用 $r_0=k$；看到「第 $k$ 个」必用 $r_0=k-1$！"
            ),
        }
    )
    pid_num += 1

    # C8-55: n=7 forward (5,3,7,6,4,2,1)
    probs.append(
        make_forward_prob(
            [5, 3, 7, 6, 4, 2, 1],
            "7 元排列 (5,3,7,6,4,2,1) 顺算下一排列与康托排名",
            "PPT1 S63–69 高阶扩展（n=7）",
        )
    )

    # C8-56: n=7 reverse from rank0 = 2026
    p7_2026, c7_2026, st7_2026 = cantor_unrank(7, 2026)
    r7_chk, _ = cantor_rank(p7_2026)
    assert r7_chk == 2026
    div_2026 = "；".join(f"${s['rem_in']}={s['q']}\\cdot {s['fact_k']}!+{s['r']}$" for s in st7_2026[:-1])
    pick_2026 = "；".join(f"位{s['pos']}(下标{s['q']})→<strong>{s['picked']}</strong>" for s in st7_2026)
    check_sum_2026 = " + ".join(
        f"{s['q']}\\cdot {s['fact_k']}!" for s in st7_2026
    ) + " = " + " + ".join(str(s["q"] * s["fact_val"]) for s in st7_2026) + " = 2026"

    probs.append(
        {
            "id": f"C8-{pid_num:02d}",
            "module": MODULE_ID,
            "module_title": MODULE_TITLE,
            "subfamily": subfamily,
            "layout": "double",
            "params_tag": f"n=7 反算 | r₀=2026 → {fmt_perm(p7_2026)}",
            "title": "7 元排列由 0 基编号 2026 反求排列（年份热题）",
            "source_ref": "PPT1 S70 年份压轴变式（n=7, r₀=2026）",
            "answer_short": fmt_perm(p7_2026),
            "statement_html": (
                "在 $1\\text{–}7$ 的全部 $7!=5040$ 个字典序排列中（规定最小排列 $(1,2,3,4,5,6,7)$ 的编号为 $0$），"
                "求 <strong>0 基编号为 $2026$</strong> 的 7 元排列，并顺算回验。"
            ),
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                f"<li><strong>阶乘权表与逐级带余除法：</strong>先列 $6!=720,\\;5!=120,\\;4!=24,\\;3!=6,\\;2!=2,\\;1!=1$。"
                f"将 $2026$ 逐级分解：{div_2026}，补末位 $0$ 得 $c=({','.join(map(str,c7_2026))})$。</li>"
                f"<li><strong>升序池 $[1,2,3,4,5,6,7]$ 逐位抽取：</strong>{pick_2026}，拼出排列 $\\mathbf{{{fmt_perm(p7_2026)}}}$。</li>"
                f"<li><strong>顺算康托回验：</strong>逐项核算 ${check_sum_2026}$，零误差闭合！</li>"
                "</ol>"
            ),
            "check_html": (
                f"Python 双向校验 <code>unrank(7, 2026)=={p7_2026}</code> 且 <code>rank({p7_2026})==2026</code>。"
                "年份题常见变体：若问「1 基第 2026 个」，先把 2026 减 1 得 $r_0=2025$ 再除！"
            ),
        }
    )
    pid_num += 1

    assert len(probs) == 8
    return probs


# =============================================================================
# 4. Public Entrypoint & Automated Math / KaTeX / SVG Self-Test Suite
# =============================================================================


REQUIRED_KEYS = {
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

_LATEX_LEAK_RE = re.compile(
    r"\\(?:binom|sum|prod|lfloor|rfloor|frac|dfrac|Rightarrow|to\b|times|cdot|operatorname|varphi|bar|cup|cap|bigcap|bigcup|mathbf|deg|pmod|equiv|le\b|ge\b|ne\b|iff)"
)


def _check_katex_delimiters(pid: str, field: str, text: str) -> None:
    """Ensure every $ / $$ delimiter is balanced and no LaTeX leaks outside math."""
    parts_dd = text.split("$$")
    assert len(parts_dd) % 2 == 1, f"{pid}.{field}: unmatched $$ delimiter"
    outside_parts: list[str] = []
    for idx, seg in enumerate(parts_dd):
        if idx % 2 == 1:
            assert "$" not in seg, f"{pid}.{field}: stray $ inside $$...$$"
            continue
        parts_d = seg.split("$")
        assert len(parts_d) % 2 == 1, f"{pid}.{field}: unmatched $ delimiter in {seg!r}"
        for j, sub in enumerate(parts_d):
            if j % 2 == 0:
                outside_parts.append(sub)
    outside = " ".join(outside_parts)
    m = _LATEX_LEAK_RE.search(outside)
    assert m is None, f"{pid}.{field}: LaTeX command {m.group(0)!r} outside math mode in {outside!r}"


def _check_no_raw_html_lt_in_math(pid: str, field: str, text: str) -> None:
    """Ensure no raw '<' inside math mode (must use &lt; so HTML parser never eats tags)."""
    parts_dd = text.split("$$")
    for idx, seg in enumerate(parts_dd):
        if idx % 2 == 1:
            assert "<" not in seg, f"{pid}.{field}: raw '<' inside $$...$$: {seg!r}"
            continue
        parts_d = seg.split("$")
        for j, sub in enumerate(parts_d):
            if j % 2 == 1:
                assert "<" not in sub, f"{pid}.{field}: raw '<' inside $...$: {sub!r}"


def generate_problems() -> list[dict[str, Any]]:
    c8a = build_c8a_problems()  # 14 double
    c8b = build_c8b_problems()  # 14 single
    c8c = build_c8c_problems()  # 12 double
    c8d = build_c8d_problems()  # 8 single
    c8e = build_c8e_problems()  # 8 double

    all_probs = c8a + c8b + c8c + c8d + c8e
    assert len(c8a) == 14
    assert len(c8b) == 14
    assert len(c8c) == 12
    assert len(c8d) == 8
    assert len(c8e) == 8
    assert len(all_probs) == 56

    double_cnt = sum(1 for p in all_probs if p["layout"] == "double")
    single_cnt = sum(1 for p in all_probs if p["layout"] == "single")
    assert double_cnt == 34 and double_cnt % 2 == 0
    assert single_cnt == 22

    seen_ids: set[str] = set()
    for p in all_probs:
        assert set(p.keys()) == REQUIRED_KEYS, f"Key mismatch in {p.get('id')}: {set(p.keys()) ^ REQUIRED_KEYS}"
        assert p["id"] not in seen_ids, f"Duplicate id: {p['id']}"
        seen_ids.add(p["id"])
        assert p["module"] == MODULE_ID
        assert p["module_title"] == MODULE_TITLE
        assert p["layout"] in ("single", "double")
        if p["layout"] == "single":
            assert p["visual_svg"].startswith("<svg ") and p["visual_svg"].endswith("</svg>")
            ET.fromstring(p["visual_svg"])  # strict XML well-formedness check
            assert p["visual_caption"]
        else:
            assert p["visual_svg"] == ""
            assert p["visual_caption"] == ""
        assert p["steps_html"].startswith('<ol class="step-list">')
        assert p["answer_short"]
        for field in ("statement_html", "visual_caption", "steps_html", "check_html"):
            txt = p[field]
            _check_katex_delimiters(p["id"], field, txt)
            _check_no_raw_html_lt_in_math(p["id"], field, txt)

    return all_probs


if __name__ == "__main__":
    probs = generate_problems()
    s_cnt = sum(1 for p in probs if p["layout"] == "single")
    d_cnt = sum(1 for p in probs if p["layout"] == "double")
    print(f"C8 verified: {len(probs)} problems (single={s_cnt}, double={d_cnt})")
    for p in probs:
        print(f"  {p['id']} [{p['layout']:6s}] {p['params_tag']} -> {p['answer_short']}")
