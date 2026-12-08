#!/usr/bin/env python3
"""Generate Vol.1 Redzone problems for C4 (Relative Forbidden Positions, 40 problems)
and C5 (Basic PIE, Surjections/Stirling, Euler Totient & Prime Sieve, 34 problems).

Total: 74 problems (C4: 18 single + 22 double; C5: 34 double).
Every mathematical result is computed exactly and cross-verified via brute-force
enumeration / direct loops / independent recurrences using `assert`.
"""

from __future__ import annotations

import itertools
import math
import re
import xml.etree.ElementTree as ET
from functools import reduce
from typing import Any


# =============================================================================
# 1. Exact Mathematical Primitives & Cross-Verification Helpers
# =============================================================================


def lcm_many(nums: list[int] | tuple[int, ...]) -> int:
    return reduce(math.lcm, nums, 1)


def derangement(n: int) -> int:
    if n == 0:
        return 1
    if n == 1:
        return 0
    d0, d1 = 1, 0
    for k in range(2, n + 1):
        d0, d1 = d1, (k - 1) * (d1 + d0)
    return d1


def stirling2_dp(n: int, m: int) -> int:
    """Compute S(n, m) by recurrence S(n, m) = S(n-1, m-1) + m * S(n-1, m)."""
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    dp[0][0] = 1
    for i in range(1, n + 1):
        for j in range(1, min(i, m) + 1):
            dp[i][j] = dp[i - 1][j - 1] + j * dp[i - 1][j]
    return dp[n][m]


def prime_factorization(n: int) -> list[tuple[int, int]]:
    factors: list[tuple[int, int]] = []
    x = n
    d = 2
    while d * d <= x:
        if x % d == 0:
            exp = 0
            while x % d == 0:
                x //= d
                exp += 1
            factors.append((d, exp))
        d += 1
    if x > 1:
        factors.append((x, 1))
    return factors


def is_prime(x: int) -> bool:
    if x < 2:
        return False
    if x % 2 == 0:
        return x == 2
    d = 3
    while d * d <= x:
        if x % d == 0:
            return False
        d += 2
    return True


def signed_sum_terms(terms: list[tuple[int, int]]) -> str:
    """Format list of (sign, magnitude) as 'a - b + c - d'."""
    parts: list[str] = []
    for idx, (sgn, val) in enumerate(terms):
        if idx == 0:
            parts.append(f"{val}" if sgn > 0 else f"-{val}")
        else:
            parts.append(f" + {val}" if sgn > 0 else f" - {val}")
    return "".join(parts)


# =============================================================================
# 2. C4A: Forbidden Consecutive Patterns (Graph Analysis, PIE, Brute Force, SVG)
# =============================================================================


def analyze_pattern_subset(patterns: list[str], n: int) -> dict[str, Any]:
    """Analyze intersection of a subset of forbidden consecutive string patterns."""
    edge_set: set[tuple[str, str]] = set()
    edge_order: list[tuple[str, str]] = []
    for p in patterns:
        for i in range(len(p) - 1):
            e = (p[i], p[i + 1])
            if e not in edge_set:
                edge_set.add(e)
                edge_order.append(e)

    succ: dict[str, list[str]] = {}
    pred: dict[str, list[str]] = {}
    nodes: set[str] = set()
    for u, v in edge_order:
        nodes.add(u)
        nodes.add(v)
        succ.setdefault(u, []).append(v)
        pred.setdefault(v, []).append(u)

    for u in sorted(succ):
        if len(succ[u]) > 1:
            return {
                "status": "fork_out",
                "edges": edge_order,
                "chains": [],
                "conflict_info": {"node": u, "targets": sorted(succ[u])},
                "count": 0,
                "blocks": 0,
                "num_edges": len(edge_order),
            }

    for v in sorted(pred):
        if len(pred[v]) > 1:
            return {
                "status": "fork_in",
                "edges": edge_order,
                "chains": [],
                "conflict_info": {"node": v, "sources": sorted(pred[v])},
                "count": 0,
                "blocks": 0,
                "num_edges": len(edge_order),
            }

    visited: set[str] = set()
    for start in sorted(nodes):
        if start in visited:
            continue
        path: list[str] = []
        pos: dict[str, int] = {}
        cur: str | None = start
        while cur is not None and cur not in visited:
            if cur in pos:
                cyc = path[pos[cur] :]
                return {
                    "status": "cycle",
                    "edges": edge_order,
                    "chains": [],
                    "conflict_info": {"cycle": cyc},
                    "count": 0,
                    "blocks": 0,
                    "num_edges": len(edge_order),
                }
            pos[cur] = len(path)
            path.append(cur)
            cur = succ[cur][0] if cur in succ else None
        visited.update(path)

    starts = [u for u in sorted(nodes) if u not in pred]
    chains: list[str] = []
    for s in starts:
        ch = [s]
        cur = s
        while cur in succ:
            cur = succ[cur][0]
            ch.append(cur)
        chains.append("".join(ch))

    if len(patterns) == 1:
        status = "single"
    else:
        all_chars = sum(len(p) for p in patterns)
        uniq_chars = len(set("".join(patterns)))
        status = "disjoint" if all_chars == uniq_chars else "merge"

    num_edges = len(edge_order)
    blocks = n - num_edges
    count = math.factorial(blocks)
    return {
        "status": status,
        "edges": edge_order,
        "chains": chains,
        "conflict_info": {},
        "count": count,
        "blocks": blocks,
        "num_edges": num_edges,
    }


def brute_force_forbidden_patterns(n: int, patterns: list[str]) -> int:
    alphabet = "".join(chr(ord("a") + i) for i in range(n))
    good = 0
    for perm in itertools.permutations(alphabet):
        s = "".join(perm)
        if not any(p in s for p in patterns):
            good += 1
    return good


def solve_forbidden_patterns(n: int, patterns: list[str]) -> dict[str, Any]:
    m = len(patterns)
    subsets_by_k: dict[int, list[dict[str, Any]]] = {k: [] for k in range(1, m + 1)}
    for k in range(1, m + 1):
        for idxs in itertools.combinations(range(m), k):
            sub_pats = [patterns[i] for i in idxs]
            info = analyze_pattern_subset(sub_pats, n)
            info["idxs"] = idxs
            info["patterns"] = sub_pats
            subsets_by_k[k].append(info)

    total = math.factorial(n)
    s_vals = {k: sum(item["count"] for item in subsets_by_k[k]) for k in range(1, m + 1)}
    ans = total
    for k in range(1, m + 1):
        ans += ((-1) ** k) * s_vals[k]

    if n <= 8:
        bf = brute_force_forbidden_patterns(n, patterns)
        assert ans == bf, f"C4A mismatch for n={n}, patterns={patterns}: PIE={ans} != BF={bf}"

    return {
        "n": n,
        "patterns": patterns,
        "total": total,
        "subsets_by_k": subsets_by_k,
        "s_vals": s_vals,
        "answer": ans,
    }


def _svg_chain(
    x0: float,
    y: float,
    chain: str,
    stroke: str,
    fill: str,
    text_color: str,
    marker_id: str,
    r: float = 9.0,
    step: float = 34.0,
    highlight_chars: set[str] | None = None,
    highlight_edges: set[tuple[str, str]] | None = None,
) -> tuple[str, float]:
    hl_c = highlight_chars or set()
    hl_e = highlight_edges or set()
    parts: list[str] = []
    for i, ch in enumerate(chain):
        cx = x0 + i * step
        is_hl = ch in hl_c
        c_fill = "#dbeafe" if is_hl else fill
        c_sw = "1.8" if is_hl else "1.3"
        parts.append(
            f'<circle cx="{cx:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{c_fill}" '
            f'stroke="{stroke}" stroke-width="{c_sw}"/>'
        )
        parts.append(
            f'<text x="{cx:.1f}" y="{y + 3.4:.1f}" text-anchor="middle" '
            f'font-size="9.5" font-weight="700" fill="{text_color}">{ch}</text>'
        )
        if i + 1 < len(chain):
            nx = x0 + (i + 1) * step
            e_hl = (ch, chain[i + 1]) in hl_e
            sw = "2.2" if e_hl else "1.4"
            parts.append(
                f'<line x1="{cx + r:.1f}" y1="{y:.1f}" x2="{nx - r - 2:.1f}" y2="{y:.1f}" '
                f'stroke="{stroke}" stroke-width="{sw}" marker-end="url(#{marker_id})"/>'
            )
    end_x = x0 + (len(chain) - 1) * step + r
    return "".join(parts), end_x


def _svg_mini_intersection(
    x: float,
    y: float,
    w: float,
    h: float,
    label: str,
    info: dict[str, Any],
    n: int,
    marker_prefix: str,
    compact: bool = False,
) -> str:
    status = info["status"]
    if status == "disjoint":
        bg, bd, title_c, node_st, node_tx, mk = (
            "#f0fdf4",
            "#86efac",
            "#166534",
            "#15803d",
            "#14532d",
            f"{marker_prefix}-g",
        )
        badge = "独立无共用"
    elif status == "merge":
        bg, bd, title_c, node_st, node_tx, mk = (
            "#eff6ff",
            "#93c5fd",
            "#1e3a8a",
            "#1d4ed8",
            "#1e3a8a",
            f"{marker_prefix}-b",
        )
        badge = "首尾拼链"
    elif status in ("fork_out", "fork_in"):
        bg, bd, title_c, node_st, node_tx, mk = (
            "#fef2f2",
            "#fca5a5",
            "#991b1b",
            "#dc2626",
            "#991b1b",
            f"{marker_prefix}-r",
        )
        badge = "出度分叉冲突" if status == "fork_out" else "入度分叉冲突"
    else:
        bg, bd, title_c, node_st, node_tx, mk = (
            "#fef2f2",
            "#fca5a5",
            "#991b1b",
            "#dc2626",
            "#991b1b",
            f"{marker_prefix}-r",
        )
        badge = f"{len(info['conflict_info']['cycle'])}-环冲突"

    out: list[str] = [
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="5" fill="{bg}" stroke="{bd}" stroke-width="1.1"/>'
    ]
    t_fs = 8.4 if compact else 9.3
    out.append(
        f'<text x="{x + 8:.1f}" y="{y + 14:.1f}" font-size="{t_fs}" font-weight="800" fill="{title_c}">'
        f"{label} · {badge}</text>"
    )

    if info["count"] > 0:
        e_cnt = info["num_edges"]
        res_txt = f"边={e_cnt} ⇒ ({n}-{e_cnt})!={info['count']}"
    else:
        res_txt = "✗ 互斥 ⇒ 0"
    out.append(
        f'<text x="{x + w - 8:.1f}" y="{y + 14:.1f}" text-anchor="end" font-size="{8.2 if compact else 9.0}" '
        f'font-weight="800" fill="{title_c}">{res_txt}</text>'
    )

    cy = y + h * 0.62
    r = 7.5 if compact else 9.5
    step = 24.0 if compact else 35.0

    if status in ("disjoint", "merge"):
        hl_chars: set[str] = set()
        hl_edges: set[tuple[str, str]] = set()
        if status == "merge":
            pats = info["patterns"]
            char_counts: dict[str, int] = {}
            edge_counts: dict[tuple[str, str], int] = {}
            for p in pats:
                for ch in set(p):
                    char_counts[ch] = char_counts.get(ch, 0) + 1
                for i in range(len(p) - 1):
                    ee = (p[i], p[i + 1])
                    edge_counts[ee] = edge_counts.get(ee, 0) + 1
            hl_chars = {c for c, cnt in char_counts.items() if cnt >= 2}
            hl_edges = {e for e, cnt in edge_counts.items() if cnt >= 2}

        chains = info["chains"]
        total_nodes = sum(len(c) for c in chains)
        gap = 18.0 if compact else 28.0
        avail = w - 24.0
        est_w = sum((len(c) - 1) * step + 2 * r for c in chains) + max(0, len(chains) - 1) * gap
        if est_w > avail and total_nodes > 1:
            scale = avail / est_w
            step = max(18.0, step * scale)
            gap = max(12.0, gap * scale)
            r = max(6.5, r * min(1.0, scale + 0.1))

        cur_x = x + 14.0 + r
        for ch_str in chains:
            frag, end_x = _svg_chain(
                cur_x,
                cy,
                ch_str,
                node_st,
                "#ffffff",
                node_tx,
                mk,
                r=r,
                step=step,
                highlight_chars=hl_chars,
                highlight_edges=hl_edges,
            )
            out.append(frag)
            cur_x = end_x + gap + r
        if not compact:
            chain_desc = "  +  ".join(f"「{c}」" for c in chains)
            out.append(
                f'<text x="{x + 10:.1f}" y="{y + h - 8:.1f}" font-size="8.2" fill="#334155">'
                f"合成块：{chain_desc}（共 {info['num_edges']} 条互异有向边，压成 {info['blocks']} 个独立对象）</text>"
            )

    elif status == "fork_out":
        u = info["conflict_info"]["node"]
        t1, t2 = info["conflict_info"]["targets"][:2]
        in_nodes = [a for a, b in info["edges"] if b == u]
        ux = x + (68.0 if (in_nodes and not compact) else 44.0)
        if in_nodes and not compact:
            px = ux - 38.0
            out.append(f'<circle cx="{px:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#fff" stroke="{node_st}" stroke-width="1.3"/>')
            out.append(f'<text x="{px:.1f}" y="{cy + 3.2:.1f}" text-anchor="middle" font-size="9" font-weight="700" fill="{node_tx}">{in_nodes[0]}</text>')
            out.append(f'<line x1="{px + r:.1f}" y1="{cy:.1f}" x2="{ux - r - 2:.1f}" y2="{cy:.1f}" stroke="{node_st}" stroke-width="1.4" marker-end="url(#{mk})"/>')
        out.append(f'<circle cx="{ux:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#fee2e2" stroke="{node_st}" stroke-width="1.8"/>')
        out.append(f'<text x="{ux:.1f}" y="{cy + 3.2:.1f}" text-anchor="middle" font-size="9" font-weight="800" fill="{node_tx}">{u}</text>')
        tx = ux + (38.0 if not compact else 30.0)
        dy = 13.0 if compact else 18.0
        for ty, tgt in ((cy - dy, t1), (cy + dy, t2)):
            out.append(f'<line x1="{ux + r:.1f}" y1="{cy + (-3 if ty < cy else 3):.1f}" x2="{tx - r - 2:.1f}" y2="{ty:.1f}" stroke="{node_st}" stroke-width="1.5" marker-end="url(#{mk})"/>')
            out.append(f'<circle cx="{tx:.1f}" cy="{ty:.1f}" r="{r:.1f}" fill="#fff" stroke="{node_st}" stroke-width="1.3"/>')
            out.append(f'<text x="{tx:.1f}" y="{ty + 3.2:.1f}" text-anchor="middle" font-size="9" font-weight="700" fill="{node_tx}">{tgt}</text>')
        note_x = tx + r + 10.0
        out.append(
            f'<text x="{note_x:.1f}" y="{cy + 3:.1f}" font-size="{8.0 if compact else 8.8}" font-weight="700" fill="{title_c}">'
            f"{u} 需同时紧接 {t1} 与 {t2}</text>"
        )

    elif status == "fork_in":
        v = info["conflict_info"]["node"]
        s1, s2 = info["conflict_info"]["sources"][:2]
        sx = x + (34.0 if compact else 44.0)
        vx = sx + (32.0 if compact else 40.0)
        dy = 13.0 if compact else 18.0
        for sy, src in ((cy - dy, s1), (cy + dy, s2)):
            out.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{r:.1f}" fill="#fff" stroke="{node_st}" stroke-width="1.3"/>')
            out.append(f'<text x="{sx:.1f}" y="{sy + 3.2:.1f}" text-anchor="middle" font-size="9" font-weight="700" fill="{node_tx}">{src}</text>')
            out.append(f'<line x1="{sx + r:.1f}" y1="{sy:.1f}" x2="{vx - r - 2:.1f}" y2="{cy + (-3 if sy < cy else 3):.1f}" stroke="{node_st}" stroke-width="1.5" marker-end="url(#{mk})"/>')
        out.append(f'<circle cx="{vx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#fee2e2" stroke="{node_st}" stroke-width="1.8"/>')
        out.append(f'<text x="{vx:.1f}" y="{cy + 3.2:.1f}" text-anchor="middle" font-size="9" font-weight="800" fill="{node_tx}">{v}</text>')
        note_x = vx + r + 10.0
        out.append(
            f'<text x="{note_x:.1f}" y="{cy + 3:.1f}" font-size="{8.0 if compact else 8.8}" font-weight="700" fill="{title_c}">'
            f"{v} 有两前驱 {s1},{s2}</text>"
        )

    else:
        cyc = info["conflict_info"]["cycle"]
        k = len(cyc)
        if k == 2:
            c1x, c2x = x + (42.0 if compact else 64.0), x + (92.0 if compact else 132.0)
            for cx_n, ch in ((c1x, cyc[0]), (c2x, cyc[1])):
                out.append(f'<circle cx="{cx_n:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#fee2e2" stroke="{node_st}" stroke-width="1.6"/>')
                out.append(f'<text x="{cx_n:.1f}" y="{cy + 3.2:.1f}" text-anchor="middle" font-size="9" font-weight="800" fill="{node_tx}">{ch}</text>')
            mid_x = (c1x + c2x) / 2
            out.append(
                f'<path d="M {c1x + r*0.7:.1f} {cy - r*0.7:.1f} Q {mid_x:.1f} {cy - r - 14:.1f} {c2x - r*0.8:.1f} {cy - r*0.7:.1f}" '
                f'fill="none" stroke="{node_st}" stroke-width="1.5" marker-end="url(#{mk})"/>'
            )
            out.append(
                f'<path d="M {c2x - r*0.7:.1f} {cy + r*0.7:.1f} Q {mid_x:.1f} {cy + r + 14:.1f} {c1x + r*0.8:.1f} {cy + r*0.7:.1f}" '
                f'fill="none" stroke="{node_st}" stroke-width="1.5" marker-end="url(#{mk})"/>'
            )
            note_x = c2x + r + 14.0
        else:
            rad = 15.0 if compact else 24.0
            cx0 = x + (48.0 if compact else 78.0)
            cy0 = cy + (2.0 if compact else 0.0)
            pts: list[tuple[float, float]] = []
            for idx in range(k):
                ang = -math.pi / 2 + 2 * math.pi * idx / k
                pts.append((cx0 + rad * math.cos(ang), cy0 + rad * math.sin(ang)))
            for idx in range(k):
                x1, y1 = pts[idx]
                x2, y2 = pts[(idx + 1) % k]
                dx, dy_v = x2 - x1, y2 - y1
                dist = math.hypot(dx, dy_v)
                ux_d, uy_d = dx / dist, dy_v / dist
                out.append(
                    f'<line x1="{x1 + ux_d * r:.1f}" y1="{y1 + uy_d * r:.1f}" '
                    f'x2="{x2 - ux_d * (r + 2.5):.1f}" y2="{y2 - uy_d * (r + 2.5):.1f}" '
                    f'stroke="{node_st}" stroke-width="1.5" marker-end="url(#{mk})"/>'
                )
            for (px, py), ch in zip(pts, cyc):
                out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r * 0.9:.1f}" fill="#fee2e2" stroke="{node_st}" stroke-width="1.5"/>')
                out.append(f'<text x="{px:.1f}" y="{py + 3.0:.1f}" text-anchor="middle" font-size="8.5" font-weight="800" fill="{node_tx}">{ch}</text>')
            note_x = cx0 + rad + r + 10.0

        cyc_str = "→".join(cyc + [cyc[0]])
        out.append(
            f'<text x="{note_x:.1f}" y="{cy + 3:.1f}" font-size="{8.0 if compact else 8.8}" font-weight="700" fill="{title_c}">'
            f"闭环 {cyc_str}</text>"
        )

    return "".join(out)


def render_c4a_svg(pid: str, solved: dict[str, Any]) -> str:
    n = solved["n"]
    patterns = solved["patterns"]
    m = len(patterns)
    mp = pid.lower().replace("-", "")
    defs = (
        f"<defs>"
        f'<marker id="{mp}-a1" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto">'
        f'<path d="M0 1.5 L8.5 5 L0 8.5 z" fill="#b45309"/></marker>'
        f'<marker id="{mp}-a2" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto">'
        f'<path d="M0 1.5 L8.5 5 L0 8.5 z" fill="#1d4ed8"/></marker>'
        f'<marker id="{mp}-a3" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto">'
        f'<path d="M0 1.5 L8.5 5 L0 8.5 z" fill="#0f766e"/></marker>'
        f'<marker id="{mp}-g" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto">'
        f'<path d="M0 1.5 L8.5 5 L0 8.5 z" fill="#15803d"/></marker>'
        f'<marker id="{mp}-b" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto">'
        f'<path d="M0 1.5 L8.5 5 L0 8.5 z" fill="#1d4ed8"/></marker>'
        f'<marker id="{mp}-r" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto">'
        f'<path d="M0 1.5 L8.5 5 L0 8.5 z" fill="#dc2626"/></marker>'
        f"</defs>"
    )
    palette = [
        ("#b45309", "#fffbeb", "#92400e", f"{mp}-a1"),
        ("#1d4ed8", "#eff6ff", "#1e3a8a", f"{mp}-a2"),
        ("#0f766e", "#f0fdfa", "#115e59", f"{mp}-a3"),
    ]

    if m == 2:
        H = 132
        parts = [
            f'<svg viewBox="0 0 680 {H}" width="100%" xmlns="http://www.w3.org/2000/svg" '
            f'style="font-family:\'PingFang SC\',\'Hiragino Sans GB\',\'Noto Sans CJK SC\',sans-serif;">',
            defs,
            f'<rect x="2" y="2" width="286" height="{H - 4}" rx="6" fill="#fafafa" stroke="#e2e8f0" stroke-width="1"/>',
            f'<text x="12" y="18" font-size="9.5" font-weight="800" fill="#334155">① 单个坏事件有向边（共 {n} 字母，全排 {n}!={solved["total"]}）</text>',
        ]
        for idx, p in enumerate(patterns):
            st, fl, tx, mk = palette[idx]
            ry = 48 + idx * 48
            parts.append(
                f'<rect x="10" y="{ry - 18}" width="270" height="36" rx="5" fill="{fl}" stroke="{st}" stroke-opacity="0.45"/>'
            )
            parts.append(
                f'<text x="18" y="{ry + 3.5}" font-size="9.5" font-weight="800" fill="{tx}">A{idx + 1}({p})</text>'
            )
            chain_frag, _ = _svg_chain(82, ry, p, st, "#ffffff", tx, mk, r=8.5, step=32.0)
            parts.append(chain_frag)
            e_cnt = len(p) - 1
            val = math.factorial(n - e_cnt)
            parts.append(
                f'<text x="272" y="{ry + 3.5}" text-anchor="end" font-size="8.6" font-weight="700" fill="{tx}">'
                f"{e_cnt}边 ⇒ {n - e_cnt}!={val}</text>"
            )

        inter = solved["subsets_by_k"][2][0]
        parts.append(
            _svg_mini_intersection(298, 2, 380, H - 4, "② 交集 A₁ ∩ A₂", inter, n, mp, compact=False)
        )
        parts.append("</svg>")
        return "".join(parts)

    H = 166
    parts = [
        f'<svg viewBox="0 0 680 {H}" width="100%" xmlns="http://www.w3.org/2000/svg" '
        f'style="font-family:\'PingFang SC\',\'Hiragino Sans GB\',\'Noto Sans CJK SC\',sans-serif;">',
        defs,
        f'<rect x="2" y="2" width="234" height="{H - 4}" rx="6" fill="#fafafa" stroke="#e2e8f0" stroke-width="1"/>',
        f'<text x="10" y="17" font-size="9.0" font-weight="800" fill="#334155">① 三个坏事件（n={n}，全排 {solved["total"]}）</text>',
    ]
    for idx, p in enumerate(patterns):
        st, fl, tx, mk = palette[idx]
        ry = 44 + idx * 46
        parts.append(
            f'<rect x="8" y="{ry - 17}" width="222" height="36" rx="5" fill="{fl}" stroke="{st}" stroke-opacity="0.45"/>'
        )
        parts.append(
            f'<text x="14" y="{ry + 3}" font-size="8.8" font-weight="800" fill="{tx}">A{idx + 1}({p})</text>'
        )
        step_x = 24.0 if len(p) >= 4 else 27.0
        chain_frag, _ = _svg_chain(70, ry, p, st, "#ffffff", tx, mk, r=7.5, step=step_x)
        parts.append(chain_frag)
        e_cnt = len(p) - 1
        val = math.factorial(n - e_cnt)
        parts.append(
            f'<text x="224" y="{ry + 3}" text-anchor="end" font-size="8.0" font-weight="700" fill="{tx}">'
            f"{n - e_cnt}!={val}</text>"
        )

    parts.append(
        f'<rect x="242" y="2" width="436" height="{H - 4}" rx="6" fill="#fafafa" stroke="#e2e8f0" stroke-width="1"/>'
    )
    parts.append(
        '<text x="252" y="17" font-size="9.0" font-weight="800" fill="#334155">② 两重交与三重交判定（绿=独立 · 蓝=拼链 · 红=冲突归零）</text>'
    )
    p12, p13, p23 = solved["subsets_by_k"][2]
    p123 = solved["subsets_by_k"][3][0]
    boxes = [
        (248, 24, 210, 66, "A₁∩A₂", p12),
        (464, 24, 208, 66, "A₁∩A₃", p13),
        (248, 94, 210, 66, "A₂∩A₃", p23),
        (464, 94, 208, 66, "A₁∩A₂∩A₃", p123),
    ]
    for bx, by, bw, bh, lbl, inf in boxes:
        parts.append(_svg_mini_intersection(bx, by, bw, bh, lbl, inf, n, mp, compact=True))

    parts.append("</svg>")
    return "".join(parts)


def describe_intersection_zh(info: dict[str, Any], n: int) -> str:
    st = info["status"]
    pats = " 与 ".join(f"<code>{p}</code>" for p in info["patterns"])
    if st == "disjoint":
        chains = "、".join(f"「<code>{c}</code>」" for c in info["chains"])
        e = info["num_edges"]
        b = info["blocks"]
        return (
            f"{pats} 无公共字母（<strong>独立</strong>），合并得块 {chains}，共 ${e}$ 条有向边，"
            f"压成 ${n}-{e}={b}$ 个独立对象，方案数为 ${b}!={info['count']}$"
        )
    if st == "merge":
        chains = "、".join(f"「<code>{c}</code>」" for c in info["chains"])
        e = info["num_edges"]
        b = info["blocks"]
        return (
            f"{pats} 首尾相容<strong>拼链</strong>为 {chains}，去重后共 ${e}$ 条互异有向边，"
            f"压成 ${n}-{e}={b}$ 个独立对象，方案数为 ${b}!={info['count']}$"
        )
    if st == "fork_out":
        u = info["conflict_info"]["node"]
        tgts = "、".join(f"<code>{t}</code>" for t in info["conflict_info"]["targets"])
        return (
            f"{pats} 要求字母 <code>{u}</code> 后同时紧跟 {tgts}（<strong>出度分叉冲突</strong>），"
            f"不可能同时成立，交集 $=0$"
        )
    if st == "fork_in":
        v = info["conflict_info"]["node"]
        srcs = "、".join(f"<code>{s}</code>" for s in info["conflict_info"]["sources"])
        return (
            f"{pats} 要求字母 <code>{v}</code> 前同时紧邻 {srcs}（<strong>入度分叉冲突</strong>），"
            f"不可能同时成立，交集 $=0$"
        )
    cyc = info["conflict_info"]["cycle"]
    cyc_txt = "\\to ".join(cyc + [cyc[0]])
    return (
        f"{pats} 的有向边闭合成 {len(cyc)}-环 ${cyc_txt}$（<strong>有向环冲突</strong>），"
        f"直线排列中不可能出现闭环，交集 $=0$"
    )


def _c4a_status_short(info: dict[str, Any]) -> str:
    st = info["status"]
    if st == "single":
        return f"单串 {info['num_edges']} 边"
    if st == "disjoint":
        return f"独立（{' + '.join(info['chains'])}，{info['num_edges']} 边）"
    if st == "merge":
        return f"拼链（{' + '.join(info['chains'])}，{info['num_edges']} 边）"
    if st == "fork_out":
        return f"出度分叉（{info['conflict_info']['node']}→{'/'.join(info['conflict_info']['targets'])}）"
    if st == "fork_in":
        return f"入度分叉（{'/'.join(info['conflict_info']['sources'])}→{info['conflict_info']['node']}）"
    cyc = info["conflict_info"]["cycle"]
    return f"{len(cyc)}-环冲突（{'→'.join(cyc + [cyc[0]])}）"


def build_c4a_problems() -> list[dict[str, Any]]:
    specs: list[tuple[str, int, list[str], str, str, str]] = [
        # Group 1: 2-pattern disjoint (4)
        ("C4A-01", 7, ["ace", "df"], "n=7 | 禁 ace, df | 2串独立", "7 字母禁连续出现 ace 与 df（PPT3 例 6.2 原题）", "PPT3 例 6.2 · B1 原题"),
        ("C4A-02", 6, ["ac", "de"], "n=6 | 禁 ac, de | 2串独立", "6 字母禁连续出现 ac 与 de（双二字独立块）", "PPT3 例 6.2 变式"),
        ("C4A-03", 7, ["ab", "cde"], "n=7 | 禁 ab, cde | 2串独立", "7 字母禁连续出现 ab 与 cde（不等长独立双块）", "PPT3 例 6.2 变式"),
        ("C4A-04", 8, ["ace", "dfh"], "n=8 | 禁 ace, dfh | 2串独立", "8 字母禁连续出现 ace 与 dfh（双三字独立块）", "PPT3 例 6.2 变式"),
        # Group 2: 2-pattern overlap chain merge (4)
        ("C4A-05", 6, ["ab", "bc"], "n=6 | 禁 ab, bc | 2串拼链", "6 字母禁连续出现 ab 与 bc（单字母衔接拼链）", "PPT3 例 6.2 邻域"),
        ("C4A-06", 7, ["ace", "ceg"], "n=7 | 禁 ace, ceg | 2串拼链", "7 字母禁连续出现 ace 与 ceg（重叠边去重拼链）", "B1 变式 1"),
        ("C4A-07", 7, ["abc", "cd"], "n=7 | 禁 abc, cd | 2串拼链", "7 字母禁连续出现 abc 与 cd（3+2 首尾拼链）", "PPT3 例 6.2 变式"),
        ("C4A-08", 8, ["abcd", "cde"], "n=8 | 禁 abcd, cde | 2串拼链", "8 字母禁连续出现 abcd 与 cde（双字母重叠拼链）", "PPT3 例 6.2 变式"),
        # Group 3: 2-pattern fork / cycle conflict (4)
        ("C4A-09", 6, ["ab", "ac"], "n=6 | 禁 ab, ac | 出度分叉", "6 字母禁连续出现 ab 与 ac（出度分叉交集归零）", "PPT3 例 6.2 冲突变式"),
        ("C4A-10", 7, ["ace", "acf"], "n=7 | 禁 ace, acf | 出度分叉", "7 字母禁连续出现 ace 与 acf（共用前段后分叉）", "B1 变式 2"),
        ("C4A-11", 7, ["ab", "ba"], "n=7 | 禁 ab, ba | 2-环冲突", "7 字母禁连续出现 ab 与 ba（双向互逆 2-环归零）", "PPT3 例 6.2 环冲突变式"),
        ("C4A-12", 8, ["abc", "ca"], "n=8 | 禁 abc, ca | 3-环冲突", "8 字母禁连续出现 abc 与 ca（首尾咬合 3-环归零）", "PPT3 例 6.2 环冲突变式"),
        # Group 4: 3-pattern combo problems (6)
        ("C4A-13", 7, ["ab", "cd", "efg"], "n=7 | 禁 ab, cd, efg | 独立3串", "7 字母禁连续出现 ab、cd、efg（全独立三串容斥）", "B2a 邻域 · 三串独立"),
        ("C4A-14", 8, ["abc", "cde", "fgh"], "n=8 | 禁 abc, cde, fgh | 拼链+独立", "8 字母禁连续出现 abc、cde、fgh（1 对拼链 + 2 对独立）", "B2a 邻域 · 拼链+独立"),
        ("C4A-15", 7, ["ab", "bc", "dc"], "n=7 | 禁 ab, bc, dc | 入度分叉+拼链", "7 字母禁连续出现 ab、bc、dc（1 对入度分叉 + 1 对拼链）", "B2 变式 1 扩编"),
        ("C4A-16", 8, ["ab", "bc", "dae"], "n=8 | 禁 ab, bc, dae | 出度分叉+拼链", "8 字母禁连续出现 ab、bc、dae（1 对出度分叉 + 1 对拼链）", "B2a 乙 邻域变式"),
        ("C4A-17", 7, ["ab", "bc", "ca"], "n=7 | 禁 ab, bc, ca | 两两拼链·3交成环", "7 字母禁连续出现 ab、bc、ca（两两皆相容、三重 3-环归零）", "高危陷阱 · 3交成环"),
        ("C4A-18", 8, ["ab", "bcd", "da"], "n=8 | 禁 ab, bcd, da | 两两拼链·3交成4环", "8 字母禁连续出现 ab、bcd、da（两两皆拼链、三重 4-环归零）", "高危陷阱 · 3交成4环"),
    ]

    problems: list[dict[str, Any]] = []
    for pid, n, patterns, tag, title, src in specs:
        solved = solve_forbidden_patterns(n, patterns)
        m = len(patterns)
        letters = "、".join(chr(ord("a") + i) for i in range(n))
        pat_list_html = "、".join(f"<code>{p}</code>" for p in patterns)
        svg = render_c4a_svg(pid, solved)

        statement_html = (
            f"将互不相同的 ${n}$ 个字母 {letters} 排成一列，禁止连续按指定顺序出现 {pat_list_html}。"
            f"求满足条件的排列数。"
        )

        a_names = [f"A_{i+1}" for i in range(m)]
        a_defs = "；".join(
            f"${a_names[i]}$ 表示连续出现 <code>{patterns[i]}</code>（有向边 $"
            + "\\to ".join(list(patterns[i]))
            + f"$，共 ${len(patterns[i]) - 1}$ 条边）"
            for i in range(m)
        )
        bar_cap = "\\cap ".join(f"\\bar{{A}}_{i+1}" for i in range(m))
        cup_all = "\\cup ".join(a_names)

        # Build intersection summary table
        tbl_rows = [
            f"<tr><td>全集 $U$</td><td class=\"left\">${n}$ 个字母无限制全排</td><td>${n}!$</td><td class=\"right\">$+{solved['total']}$</td></tr>"
        ]
        for k in range(1, m + 1):
            sgn_ch = "-" if k % 2 == 1 else "+"
            for it in solved["subsets_by_k"][k]:
                ev_lbl = "\\cap ".join(f"A_{i+1}" for i in it["idxs"])
                f_str = f"$({n}-{it['num_edges']})!={it['blocks']}!$" if it["count"] > 0 else "$0$"
                tbl_rows.append(
                    f"<tr><td>${ev_lbl}$</td><td class=\"left\">{_c4a_status_short(it)}</td>"
                    f"<td>{f_str}</td><td class=\"right\">${sgn_ch}{it['count']}$</td></tr>"
                )
        tbl_rows.append(
            f"<tr class=\"sum-row\"><td colspan=\"3\">合法排列数 $|{bar_cap}|$</td>"
            f"<td class=\"right\">${solved['answer']}$</td></tr>"
        )
        tbl_html = (
            '<table class="term-table">'
            '<thead><tr><th>容斥项</th><th class="left">有向边结构判定</th><th>压缩阶乘</th><th class="right">容斥贡献</th></tr></thead>'
            f'<tbody>{"".join(tbl_rows)}</tbody></table>'
        )

        s1_items = solved["subsets_by_k"][1]
        s1_parts = [
            f"$|A_{idx+1}|=({n}-{it['num_edges']})!={it['blocks']}!={it['count']}$"
            for idx, it in enumerate(s1_items)
        ]
        s1_sum_expr = "+".join(str(it["count"]) for it in s1_items)
        s1_val = solved["s_vals"][1]

        s2_items = solved["subsets_by_k"][2]
        s2_bullets = [
            f"$|A_{it['idxs'][0]+1}\\cap A_{it['idxs'][1]+1}|$：{describe_intersection_zh(it, n)}。"
            for it in s2_items
        ]
        s2_val = solved["s_vals"][2]
        s2_sum_expr = "+".join(str(it["count"]) for it in s2_items)
        ans = solved["answer"]

        if m == 2:
            steps_html = (
                '<ol class="step-list">'
                f"<li><strong>判口径与设坏事件：</strong>全排列总数 $|U|={n}!={solved['total']}$。{a_defs}。"
                f"所求为余集 $\\Bigl|\\bigcap_{{i=1}}^{{2}}\\bar{{A}}_i\\Bigr|=|{bar_cap}|=|U|-|{cup_all}|=|U|-S_1+S_2$。</li>"
                f"<li><strong>单重坏事件 $S_1$：</strong>串内顺序钉死，将长 $L$ 的串焊成 $1$ 块即减 $L-1$ 个对象："
                f"{'；'.join(s1_parts)}。故 $S_1=\\sum_{{i=1}}^{{2}}|A_i|=|A_1|+|A_2|={s1_sum_expr}={s1_val}$。</li>"
                f"<li><strong>两重交集 $S_2=|A_1\\cap A_2|$ 判定：</strong>{s2_bullets[0]}</li>"
                f"<li><strong>容斥逐项汇总：</strong>{tbl_html}"
                f"<div class=\"formula-box\">$$|{bar_cap}| = |U| - (|A_1|+|A_2|) + |A_1\\cap A_2| = {solved['total']} - ({s1_sum_expr}) + {s2_val} = {solved['total']} - {s1_val} + {s2_val} = \\mathbf{{{ans}}}.$$</div></li>"
                "</ol>"
            )
        else:
            s3_it = solved["subsets_by_k"][3][0]
            s3_desc = describe_intersection_zh(s3_it, n)
            s3_val = solved["s_vals"][3]
            steps_html = (
                '<ol class="step-list">'
                f"<li><strong>判口径与设坏事件：</strong>全排列总数 $|U|={n}!={solved['total']}$。{a_defs}。"
                f"由三集合容斥：$\\Bigl|\\bigcap_{{i=1}}^{{3}}\\bar{{A}}_i\\Bigr|=|{bar_cap}|=|U|-S_1+S_2-S_3$。</li>"
                f"<li><strong>单重坏事件 $S_1$：</strong>{'；'.join(s1_parts)}，故 $S_1=\\sum_{{i=1}}^{{3}}|A_i|={s1_sum_expr}={s1_val}$。</li>"
                f"<li><strong>两重与三重交集逐一判定：</strong>"
                f"<br/>• {s2_bullets[0]}<br/>• {s2_bullets[1]}<br/>• {s2_bullets[2]}"
                f"<br/>汇总 $S_2=\\sum_{{1\\le i&lt;j\\le 3}}|A_i\\cap A_j|={s2_sum_expr}={s2_val}$；"
                f"三重交 $S_3=|A_1\\cap A_2\\cap A_3|$：{s3_desc}。</li>"
                f"<li><strong>容斥逐项汇总：</strong>{tbl_html}"
                f"<div class=\"formula-box\">$$|{bar_cap}| = |U| - S_1 + S_2 - S_3 = {solved['total']} - {s1_val} + {s2_val} - {s3_val} = \\mathbf{{{ans}}}.$$</div></li>"
                "</ol>"
            )

        if m == 2:
            st_pair = s2_items[0]["status"]
            if st_pair == "merge":
                tip = "拼链时共用字母与重叠边只算一次，切忌把两串当独立块多扣边数！"
            elif st_pair in ("fork_out", "fork_in"):
                tip = "同一字母不能同时有两个不同后继（或两个不同前驱），分叉即归零，切忌错加非零交集！"
            elif st_pair == "cycle":
                tip = "直线排列不可能形成有向闭环，成环即归零！"
            else:
                tip = "两串无共用字母时，同时扣减的边数等于两串边数之和；漏加 $|A_1\\cap A_2|$ 会少算。"
        else:
            st_tri = solved["subsets_by_k"][3][0]["status"]
            if st_tri == "cycle":
                tip = "最大易错点：三个两重交全都不为 0，但三重交首尾咬合成有向闭环，所以 $S_3=0$（绝不能机械套 $(n-e)!$）！"
            elif st_tri in ("fork_out", "fork_in"):
                tip = "只要任意两重交冲突归零，包含该对的三重交必然也归零；其余相容对仍须逐对区分独立与拼链。"
            else:
                tip = "每新增一条不冲突的有向边，独立对象数减 $1$；所有相容交集均满足 $(n-e)!$。"

        check_html = (
            f"Python 枚举全部 ${n}!={solved['total']}$ 个排列实测合法数精确等于 "
            f"$\\mathbf{{{solved['answer']}}}$。考场排雷：{tip}"
        )

        problems.append(
            {
                "id": pid,
                "module": "C4",
                "module_title": "C4 · 相对禁位排列（连续禁模式例 6.2 & 相邻禁位例 6.3）",
                "subfamily": "C4A · 连续禁模式（例 6.2）",
                "layout": "single",
                "params_tag": tag,
                "title": title,
                "source_ref": src,
                "answer_short": str(solved["answer"]),
                "statement_html": statement_html,
                "visual_svg": svg,
                "visual_caption": f"图 {pid}：各禁串有向边结构与交集判定（独立 / 首尾拼链 / 分叉或成环冲突）",
                "steps_html": steps_html,
                "check_html": check_html,
            }
        )

    assert len(problems) == 18
    return problems


# =============================================================================
# 3. C4B: Adjacent Forbidden Positions (22 problems, layout="double")
# =============================================================================


def solve_linear_directed(n: int) -> dict[str, Any]:
    terms: list[dict[str, int]] = []
    ans = 0
    for k in range(n):
        c = math.comb(n - 1, k)
        f = math.factorial(n - k)
        mag = c * f
        sgn = 1 if k % 2 == 0 else -1
        ans += sgn * mag
        terms.append({"k": k, "comb": c, "fact": f, "mag": mag, "sgn": sgn})

    dn, dn1 = derangement(n), derangement(n - 1)
    assert ans == dn + dn1, f"Q_{n} != D_{n}+D_{n-1}: {ans} vs {dn+dn1}"

    if n <= 8:
        bf = 0
        for p in itertools.permutations(range(1, n + 1)):
            if all(p[i + 1] != p[i] + 1 for i in range(n - 1)):
                bf += 1
        assert ans == bf, f"Linear directed BF mismatch for n={n}: {ans} != {bf}"

    return {"n": n, "terms": terms, "answer": ans, "dn": dn, "dn1": dn1}


def solve_linear_undirected(n: int) -> dict[str, Any]:
    """Graph-theoretic PIE for undirected linear adjacency forbidding {i, i+1}."""
    m = n - 1
    layers: list[dict[str, Any]] = []
    ans = 0
    for k in range(n):
        if k == 0:
            w_k = 1
            groups = {0: 1}
        else:
            groups_cnt: dict[int, int] = {}
            w_k = 0
            for comb_edges in itertools.combinations(range(m), k):
                c = 1
                for j in range(1, len(comb_edges)):
                    if comb_edges[j] != comb_edges[j - 1] + 1:
                        c += 1
                groups_cnt[c] = groups_cnt.get(c, 0) + 1
                w_k += 2**c
            w_formula = 0
            for c in range(1, min(k, n - k) + 1):
                cnt_c = math.comb(k - 1, c - 1) * math.comb(n - k, c)
                assert groups_cnt.get(c, 0) == cnt_c
                w_formula += cnt_c * (2**c)
            assert w_k == w_formula
            groups = dict(sorted(groups_cnt.items()))

        fact_rem = math.factorial(n - k)
        s_k = w_k * fact_rem
        sgn = 1 if k % 2 == 0 else -1
        ans += sgn * s_k
        layers.append(
            {
                "k": k,
                "groups": groups,
                "w_k": w_k,
                "fact": fact_rem,
                "s_k": s_k,
                "sgn": sgn,
            }
        )

    if n <= 7:
        bf = 0
        for p in itertools.permutations(range(1, n + 1)):
            if all(abs(p[i + 1] - p[i]) != 1 for i in range(n - 1)):
                bf += 1
        assert ans == bf, f"Linear undirected BF mismatch for n={n}: {ans} != {bf}"

    return {"n": n, "layers": layers, "answer": ans}


def solve_circular_directed(n: int) -> dict[str, Any]:
    """Unlabeled circular table (mod rotation), forbidding clockwise i -> (i mod n)+1."""
    terms: list[dict[str, int]] = []
    ans = 0
    for k in range(n + 1):
        c = math.comb(n, k)
        if k < n:
            circ = math.factorial(n - k - 1)
            mag = c * circ
        else:
            circ = 1
            mag = 1
        sgn = 1 if k % 2 == 0 else -1
        ans += sgn * mag
        terms.append({"k": k, "comb": c, "circ": circ, "mag": mag, "sgn": sgn})

    if n <= 7:
        bf = 0
        for tail in itertools.permutations(range(2, n + 1)):
            cyc = (1,) + tail
            ok = True
            for i in range(n):
                u = cyc[i]
                v = cyc[(i + 1) % n]
                if v == (u % n) + 1:
                    ok = False
                    break
            if ok:
                bf += 1
        assert ans == bf, f"Circular directed BF mismatch for n={n}: {ans} != {bf}"

    return {"n": n, "terms": terms, "answer": ans}


def solve_abs_forbidden_next(n: int) -> dict[str, Any]:
    """p(i) != i+1 for 1 <= i < n (教材习题 3.34)."""
    res = solve_linear_directed(n)
    if n <= 7:
        bf = 0
        for p in itertools.permutations(range(1, n + 1)):
            if all(p[i] != i + 2 for i in range(n - 1)):
                bf += 1
        assert res["answer"] == bf, f"Abs forbidden p(i)!=i+1 BF mismatch for n={n}"
    return res


def build_c4b_problems() -> list[dict[str, Any]]:
    problems: list[dict[str, Any]] = []
    idx_counter = 1

    def next_id() -> str:
        nonlocal idx_counter
        s = f"C4B-{idx_counter:02d}"
        idx_counter += 1
        return s

    # --- 1. Linear directed Q_n: n = 3..8 (6 problems) ---
    for n in [3, 4, 5, 6, 7, 8]:
        pid = next_id()
        res = solve_linear_directed(n)
        terms = res["terms"]
        sym_terms = " ".join(
            (
                f"{n}!"
                if t["k"] == 0
                else f"{'+' if t['sgn'] > 0 else '-'} \\binom{{{n-1}}}{{{t['k']}}}{n - t['k']}!"
            )
            for t in terms
        )
        num_terms = signed_sum_terms([(t["sgn"], t["mag"]) for t in terms])
        layer_str = "，".join(
            f"$k={t['k']}: {t['comb']}\\times {t['fact']}={t['mag']}$" for t in terms
        )
        src = "PPT3 例 6.3 原题 · B3" if n == 5 else f"PPT3 例 6.3 变式（n={n}）"
        title = (
            f"n={n} 直线有向相邻禁位 Q_{n}（PPT3 例 6.3 原题）"
            if n == 5
            else f"n={n} 直线有向相邻禁位 Q_{n}（禁紧跟昨日前驱）"
        )
        forb_ex = (
            "12, 23"
            if n == 3
            else ("12, 23, 34" if n == 4 else f"12, 23, \\dots, {n-1}{n}")
        )
        statement_html = (
            f"昨天 ${n}$ 人按 $1,2,\\dots,{n}$ 排成一列。今天仍排成直线，要求<strong>任何人都不能紧跟昨天紧邻在自己前面的人</strong>"
            f"（即禁出现定向相邻串 ${forb_ex}$）。求合法排法数 $Q_{{{n}}}$。"
        )
        steps_html = (
            '<ol class="step-list">'
            f"<li><strong>建坏事件：</strong>共 ${n-1}$ 个有向坏串 $E_i$（$i$ 后紧跟 $i+1$，$1\\le i\\le {n-1}$）。"
            f"有向边 $1\\to 2\\to\\cdots\\to {n}$ 成一条路，无分叉无环，任选 $k$ 条同时发生均压成 ${n}-k$ 个独立对象，计 $({n}-k)!$ 种。</li>"
            f"<li><strong>逐层算 $S_k=\\binom{{{n-1}}}{{k}}({n}-k)!$：</strong>{layer_str}。</li>"
            f"<li><strong>容斥展开：</strong>"
            f"$Q_{{{n}}}=\\sum_{{k=0}}^{{{n-1}}}(-1)^k\\binom{{{n-1}}}{{k}}({n}-k)!={sym_terms}={num_terms}=\\mathbf{{{res['answer']}}}$。</li>"
            "</ol>"
        )
        check_html = (
            f"双公式核对 $Q_{{{n}}}=D_{{{n}}}+D_{{{n-1}}}={res['dn']}+{res['dn1']}=\\mathbf{{{res['answer']}}}$，"
            f"Python 枚举全部 ${n}!$ 排列完全吻合。注意 1 号昨天在队首无前驱限制，故仅有 ${n-1}$ 个坏事件。"
        )
        problems.append(
            {
                "id": pid,
                "module": "C4",
                "module_title": "C4 · 相对禁位排列（连续禁模式例 6.2 & 相邻禁位例 6.3）",
                "subfamily": "C4B · 相邻禁位（例 6.3）",
                "layout": "double",
                "params_tag": f"n={n} | 直线有向禁邻 Q_{n}",
                "title": title,
                "source_ref": src,
                "answer_short": str(res["answer"]),
                "statement_html": statement_html,
                "visual_svg": "",
                "visual_caption": "",
                "steps_html": steps_html,
                "check_html": check_html,
            }
        )

    # --- 2. Linear undirected adjacency: n = 3..7 (5 problems) ---
    for n in [3, 4, 5, 6, 7]:
        pid = next_id()
        res = solve_linear_undirected(n)
        layers = res["layers"]
        grp_descs = []
        for lay in layers[1:]:
            k = lay["k"]
            g_parts = [f"{cnt}\\cdot 2^{{{c}}}" for c, cnt in lay["groups"].items()]
            g_sum = "+".join(g_parts)
            grp_descs.append(
                f"$k={k}: W_{k}={g_sum}={lay['w_k']}\\Rightarrow S_{k}={lay['w_k']}\\times {lay['fact']}={lay['s_k']}$"
            )
        w_fact_expr = " ".join(
            f"{layers[0]['s_k']}"
            if lay["k"] == 0
            else f"{'+' if lay['sgn'] > 0 else '-'} {lay['w_k']}\\cdot {n - lay['k']}!"
            for lay in layers
        )
        num_terms = signed_sum_terms([(lay["sgn"], lay["s_k"]) for lay in layers])
        src = "B3 变式 1 原题" if n == 5 else f"PPT3 例 6.3 无向变式（n={n}）"
        statement_html = (
            f"昨天 ${n}$ 人排成一列 $1,2,\\dots,{n}$。今天仍排成直线，要求<strong>昨天任意一对相邻者今天左右两个方向均不得相邻</strong>"
            f"（即同时禁止 $i(i+1)$ 与 $(i+1)i$，$1\\le i\\le {n-1}$）。求合法排法数。"
        )
        steps_html = (
            '<ol class="step-list">'
            f"<li><strong>选无向边 + 按连通段数 $c$ 乘 $2^c$：</strong>共有 ${n-1}$ 条无向边 $e_i=\\{{i,i+1\\}}$ 排成路。"
            f"选 $k$ 条边若分成 $c$ 个连续段（链），每段须统一定向有 $2$ 种，共 $2^c$ 种合法定向，压成 ${n}-k$ 个对象计 $2^c({n}-k)!$；"
            f"权和 $W_k=\\sum_{{c=1}}^{{\\min(k,{n}-k)}}\\binom{{k-1}}{{c-1}}\\binom{{{n}-k}}{{c}}2^c$（每一项为“$c$ 段选法数 $\\times 2^c$”）。</li>"
            f"<li><strong>逐层算 $W_k$ 与 $S_k=W_k({n}-k)!$：</strong>$k=0: S_0={n}!={layers[0]['s_k']}$；"
            + "；".join(grp_descs)
            + "。</li>"
            f"<li><strong>容斥展开：</strong>"
            f"$\\sum_{{k=0}}^{{{n-1}}}(-1)^k W_k({n}-k)! = {w_fact_expr} = {num_terms} = \\mathbf{{{res['answer']}}}$。</li>"
            "</ol>"
        )
        extra_note = (
            "（$n=3$ 时 2 号左右必撞 1 或 3，故为 0！）"
            if n == 3
            else ("（恰为 2413 与 3142 两种！）" if n == 4 else "")
        )
        check_html = (
            f"Python 枚举全部 ${n}!={math.factorial(n)}$ 个排列实测无向禁邻精确得 $\\mathbf{{{res['answer']}}}$"
            f"{extra_note}。切忌错写成 $\\binom{{{n-1}}}{{k}}2^k({n}-k)!$（连续段共用端点只能统一定向，乘 $2^c$ 而非 $2^k$！）。"
        )
        problems.append(
            {
                "id": pid,
                "module": "C4",
                "module_title": "C4 · 相对禁位排列（连续禁模式例 6.2 & 相邻禁位例 6.3）",
                "subfamily": "C4B · 相邻禁位（例 6.3）",
                "layout": "double",
                "params_tag": f"n={n} | 直线无向禁邻（2^c）",
                "title": f"n={n} 直线无向相邻禁位（左右均不可邻）",
                "source_ref": src,
                "answer_short": str(res["answer"]),
                "statement_html": statement_html,
                "visual_svg": "",
                "visual_caption": "",
                "steps_html": steps_html,
                "check_html": check_html,
            }
        )

    # --- 3. Unlabeled circular table directed adjacency: n = 3..7 (5 problems) ---
    for n in [3, 4, 5, 6, 7]:
        pid = next_id()
        res = solve_circular_directed(n)
        terms = res["terms"]
        layer_str = "，".join(
            (
                f"$k={t['k']}: \\binom{{{n}}}{{{t['k']}}}\\cdot {n - t['k'] - 1}!={t['mag']}$"
                if t["k"] < n
                else f"$k={n}$(整圈闭环): $\\mathbf{{1}}$"
            )
            for t in terms
        )
        sym_terms = " ".join(
            (
                f"{n - 1}!"
                if t["k"] == 0
                else (
                    f"{'+' if t['sgn'] > 0 else '-'} \\binom{{{n}}}{{{t['k']}}}{n - t['k'] - 1}!"
                    if t["k"] < n
                    else f"{'+' if t['sgn'] > 0 else '-'} 1"
                )
            )
            for t in terms
        )
        num_terms = signed_sum_terms([(t["sgn"], t["mag"]) for t in terms])
        src = "B3 变式 2 原题" if n == 5 else f"PPT3 例 6.3 圆桌变式（n={n}）"
        statement_html = (
            f"昨天 ${n}$ 人按顺时针 $1,2,\\dots,{n}$ 围坐<strong>无编号圆桌</strong>（仅去旋转）。"
            f"今天重坐该圆桌，禁止出现昨天任意一对顺时针紧邻 $1\\to 2,2\\to 3,\\dots,{n}\\to 1$。求合法坐法数。"
        )
        steps_html = (
            '<ol class="step-list">'
            f"<li><strong>圆排列口径与分段规则：</strong>仅去旋转时 $m$ 个对象的圆排列为 $(m-1)!$，总数 $|U|=({n}-1)!={math.factorial(n-1)}$。"
            f"共 ${n}$ 条有向环边：选 $k&lt;{n}$ 条不闭成环，压成 ${n}-k$ 个对象，圆排列 $({n}-k-1)!$；"
            f"<strong>选满 $k={n}$ 条时闭合成昨日整圈，仅 $1$ 种（切忌误套 $(-1)!$）</strong>。</li>"
            f"<li><strong>逐层计算：</strong>{layer_str}。</li>"
            f"<li><strong>容斥展开：</strong>"
            f"$\\sum_{{k=0}}^{{{n-1}}}(-1)^k\\binom{{{n}}}{{k}}({n}-k-1)! + (-1)^{{{n}}}\\cdot 1 = {sym_terms} = {num_terms} = \\mathbf{{{res['answer']}}}$。</li>"
            "</ol>"
        )
        check_html = (
            f"固定 1 号位暴力枚举全部 $({n}-1)!={math.factorial(n-1)}$ 种圆排列，实测精确为 $\\mathbf{{{res['answer']}}}$。"
            f"必检末项 $(-1)^{{{n}}}\\cdot 1 = {'+' if n % 2 == 0 else '-'}1$，丢掉末项会差 $1$！"
        )
        problems.append(
            {
                "id": pid,
                "module": "C4",
                "module_title": "C4 · 相对禁位排列（连续禁模式例 6.2 & 相邻禁位例 6.3）",
                "subfamily": "C4B · 相邻禁位（例 6.3）",
                "layout": "double",
                "params_tag": f"n={n} | 无编号圆桌有向禁邻",
                "title": f"n={n} 无编号圆桌有向相邻禁位（含 k={n} 整圈末项）",
                "source_ref": src,
                "answer_short": str(res["answer"]),
                "statement_html": statement_html,
                "visual_svg": "",
                "visual_caption": "",
                "steps_html": steps_html,
                "check_html": check_html,
            }
        )

    # --- 4. Absolute forbidden equivalence p(i) != i+1 (教材 3.34 / B3a): n = 4..7 (4 problems) ---
    for n in [4, 5, 6, 7]:
        pid = next_id()
        res = solve_abs_forbidden_next(n)
        terms = res["terms"]
        sym_terms = " ".join(
            (
                f"{n}!"
                if t["k"] == 0
                else f"{'+' if t['sgn'] > 0 else '-'} \\binom{{{n-1}}}{{{t['k']}}}{n - t['k']}!"
            )
            for t in terms
        )
        num_terms = signed_sum_terms([(t["sgn"], t["mag"]) for t in terms])
        statement_html = (
            f"排列 $1,2,\\dots,{n}$，要求第 $i$ 个位置不能放数字 $i+1$（$1\\le i&lt;{n}$，第 ${n}$ 位无限制）。"
            f"用棋盘多项式求排列数，并证明结果等于 $D_{{{n}}}+D_{{{n-1}}}$。"
        )
        steps_html = (
            '<ol class="step-list">'
            f"<li><strong>建禁格棋盘与 $R(C,x)$：</strong>行=位置、列=数字，禁格 $(1,2),(2,3),\\dots,({n-1},{n})$ 共 ${n-1}$ 格，"
            f"行列互不相同（全独立单格），故 $R(C,x)=(1+x)^{{{n-1}}}=\\sum_{{k=0}}^{{{n-1}}}\\binom{{{n-1}}}{{k}}x^k$，$r_k=\\binom{{{n-1}}}{{k}}$。</li>"
            f"<li><strong>代入式 (6.5) 逐项算值：</strong>"
            f"$N_0=\\sum_{{k=0}}^{{{n-1}}}(-1)^k\\binom{{{n-1}}}{{k}}({n}-k)! = {sym_terms} = {num_terms} = \\mathbf{{{res['answer']}}}$。</li>"
            f"<li><strong>缺 1 格对角线证明 $=D_{{{n}}}+D_{{{n-1}}}$：</strong>将全部列循环左移 $1$ 位（列 $j\\mapsto j-1$，列 $1\\mapsto {n}$），"
            f"禁格变为 $(1,1),\\dots,({n-1},{n-1})$，仅末格 $({n},{n})$ 允许。按 $({n},{n})$ 是否被占分类："
            f"不被占即全主对角皆禁 $\\Rightarrow D_{{{n}}}={res['dn']}$；被占则删第 ${n}$ 行列余 $({n-1})$ 阶全错排 $\\Rightarrow D_{{{n-1}}}={res['dn1']}$。"
            f"总计 $D_{{{n}}}+D_{{{n-1}}}={res['dn']}+{res['dn1']}=\\mathbf{{{res['answer']}}}$。</li>"
            "</ol>"
        )
        check_html = (
            f"此绝对禁位与 $n={n}$ 直线有向相邻禁位 $Q_{{{n}}}$ 容斥式逐项完全相同（均得 $\\mathbf{{{res['answer']}}}$），"
            f"Python 暴力检验 $p(i)\\ne i+1$ 全部 ${n}!$ 排列完全吻合。"
        )
        problems.append(
            {
                "id": pid,
                "module": "C4",
                "module_title": "C4 · 相对禁位排列（连续禁模式例 6.2 & 相邻禁位例 6.3）",
                "subfamily": "C4B · 相邻禁位（例 6.3）",
                "layout": "double",
                "params_tag": f"n={n} | 绝对禁位 p(i)≠i+1 = D_n+D_(n-1)",
                "title": f"n={n} 绝对禁位 p(i)≠i+1 与错排等价模型（教材 3.34）",
                "source_ref": f"教材习题 3.34 · B3a（n={n}）",
                "answer_short": str(res["answer"]),
                "statement_html": statement_html,
                "visual_svg": "",
                "visual_caption": "",
                "steps_html": steps_html,
                "check_html": check_html,
            }
        )

    # --- 5. Comprehensive 3-regime comparisons: n = 5, 6 (2 problems) ---
    for n in [5, 6]:
        pid = next_id()
        ld = solve_linear_directed(n)
        lu = solve_linear_undirected(n)
        cd = solve_circular_directed(n)
        ld_num = signed_sum_terms([(t["sgn"], t["mag"]) for t in ld["terms"]])
        lu_num = signed_sum_terms([(l["sgn"], l["s_k"]) for l in lu["layers"]])
        cd_num = signed_sum_terms([(t["sgn"], t["mag"]) for t in cd["terms"]])
        statement_html = (
            f"针对 $n={n}$ 人昨天的原始排列 $1,2,\\dots,{n}$，同题对比三种高频考场口径并全部算出精确值："
            f"（1）直线有向禁邻 $Q_{{{n}}}$；（2）直线无向禁邻；（3）无编号圆桌有向禁邻（含 ${n}\\to 1$，仅去旋转）。"
        )
        steps_html = (
            '<ol class="step-list">'
            f"<li><strong>（1）直线有向禁邻（${n-1}$ 条有向边）：</strong>"
            f"$Q_{{{n}}}=\\sum_{{k=0}}^{{{n-1}}}(-1)^k\\binom{{{n-1}}}{{k}}({n}-k)!={ld_num}=\\mathbf{{{ld['answer']}}}$（核对 $D_{{{n}}}+D_{{{n-1}}}={ld['dn']}+{ld['dn1']}$）。</li>"
            f"<li><strong>（2）直线无向禁邻（${n-1}$ 条无向边按 $c$ 段乘 $2^c$）：</strong>"
            f"$W_0,\\dots,W_{{{n-1}}}={','.join(str(l['w_k']) for l in lu['layers'])}$，"
            f"$\\sum_{{k=0}}^{{{n-1}}}(-1)^k W_k({n}-k)!={lu_num}=\\mathbf{{{lu['answer']}}}$。</li>"
            f"<li><strong>（3）无编号圆桌有向禁邻（${n}$ 条环边 + 末项 $(-1)^{{{n}}}\\cdot 1$）：</strong>"
            f"$\\sum_{{k=0}}^{{{n-1}}}(-1)^k\\binom{{{n}}}{{k}}({n}-k-1)!+(-1)^{{{n}}}\\cdot 1={cd_num}=\\mathbf{{{cd['answer']}}}$。</li>"
            "</ol>"
        )
        check_html = (
            f"三口径速辨（$n={n}$）：直线有向 $\\mathbf{{{ld['answer']}}}$ &gt; 直线无向 $\\mathbf{{{lu['answer']}}}$ &gt; 无编号圆桌有向 $\\mathbf{{{cd['answer']}}}$。"
            f"若第（3）问改成<strong>有编号圆桌</strong>，直接乘座位数 ${n}$ 得 ${n}\\times {cd['answer']}={n * cd['answer']}$！"
        )
        problems.append(
            {
                "id": pid,
                "module": "C4",
                "module_title": "C4 · 相对禁位排列（连续禁模式例 6.2 & 相邻禁位例 6.3）",
                "subfamily": "C4B · 相邻禁位（例 6.3）",
                "layout": "double",
                "params_tag": f"n={n} | 三口径横评（有向/无向/圆桌）",
                "title": f"n={n} 相邻禁位三口径综合对比（直线有向 vs 无向 vs 圆桌）",
                "source_ref": f"B3 全口径综合（n={n}）",
                "answer_short": f"有向 {ld['answer']} / 无向 {lu['answer']} / 圆桌 {cd['answer']}",
                "statement_html": statement_html,
                "visual_svg": "",
                "visual_caption": "",
                "steps_html": steps_html,
                "check_html": check_html,
            }
        )

    assert len(problems) == 22
    return problems


# =============================================================================
# 4. C5A: Divisibility PIE (12 problems, layout="double")
# =============================================================================


def solve_divisibility_pie(N: int, divs: list[int]) -> dict[str, Any]:
    m = len(divs)
    layers: dict[int, list[dict[str, Any]]] = {}
    s_vals: dict[int, int] = {}
    for k in range(1, m + 1):
        items = []
        for idxs in itertools.combinations(range(m), k):
            sub = [divs[i] for i in idxs]
            L = lcm_many(sub)
            cnt = N // L
            items.append({"idxs": idxs, "divs": sub, "lcm": L, "cnt": cnt})
        layers[k] = items
        s_vals[k] = sum(it["cnt"] for it in items)

    union_cnt = sum(((-1) ** (k - 1)) * s_vals[k] for k in range(1, m + 1))
    none_cnt = N - union_cnt
    exact1_cnt = sum(((-1) ** (k - 1)) * k * s_vals[k] for k in range(1, m + 1))
    exact2_cnt = sum(((-1) ** (k - 2)) * math.comb(k, 2) * s_vals[k] for k in range(2, m + 1))

    hit_hist = [0] * (m + 1)
    for x in range(1, N + 1):
        hits = sum(1 for d in divs if x % d == 0)
        hit_hist[hits] += 1

    assert none_cnt == hit_hist[0], f"Div PIE none mismatch for N={N}, {divs}"
    assert union_cnt == N - hit_hist[0], f"Div PIE union mismatch for N={N}, {divs}"
    assert exact1_cnt == hit_hist[1], f"Div PIE exact1 mismatch for N={N}, {divs}"
    if m >= 2:
        assert exact2_cnt == hit_hist[2], f"Div PIE exact2 mismatch for N={N}, {divs}"
    for k in range(1, m + 1):
        direct_sk = sum(
            sum(1 for x in range(1, N + 1) if all(x % d == 0 for d in it["divs"]))
            for it in layers[k]
        )
        assert s_vals[k] == direct_sk

    return {
        "N": N,
        "divs": divs,
        "layers": layers,
        "s_vals": s_vals,
        "union": union_cnt,
        "none": none_cnt,
        "exact1": exact1_cnt,
        "exact2": exact2_cnt,
        "hit_hist": hit_hist,
    }


def _fmt_div_layer(N: int, items: list[dict[str, Any]], show_lcm: bool = True) -> str:
    exprs = []
    vals = []
    for it in items:
        L = it["lcm"]
        c = it["cnt"]
        if show_lcm and len(it["divs"]) >= 2:
            d_txt = ",".join(str(d) for d in it["divs"])
            prod = reduce(lambda a, b: a * b, it["divs"], 1)
            if L != prod:
                exprs.append(f"\\lfloor\\frac{{{N}}}{{\\operatorname{{lcm}}({d_txt})}}\\rfloor=\\lfloor\\frac{{{N}}}{{{L}}}\\rfloor")
            else:
                exprs.append(f"\\lfloor\\frac{{{N}}}{{{L}}}\\rfloor")
        else:
            exprs.append(f"\\lfloor\\frac{{{N}}}{{{L}}}\\rfloor")
        vals.append(str(c))
    total = sum(it["cnt"] for it in items)
    if len(items) == 1:
        return f"{exprs[0]} = {total}"
    return f"{'+'.join(exprs)} = {'+'.join(vals)} = {total}"


def build_c5a_problems() -> list[dict[str, Any]]:
    specs: list[tuple[str, int, list[int], list[str], str, str, str]] = [
        ("C5A-01", 500, [5, 7], ["union", "none"], "1–500 | 5, 7 | 并集+余集", "1–500 中能被 5 或 7 整除的整数个数（PPT3 原题）", "PPT3 原题"),
        ("C5A-02", 10000, [4, 5, 6], ["none", "union"], "1–10000 | 4, 5, 6 | 非互素 lcm", "1–10000 中不能被 4、5、6 任一整除的个数（PPT3 原题）", "PPT3 原题"),
        ("C5A-03", 120, [2, 3, 5], ["none", "exact1"], "1–120 | 2, 3, 5 | 全不被 & 恰1种", "1–120 中不被 2,3,5 任一整除 & 恰被其中 1 种整除", "A9 变式 · 速查 p.23"),
        ("C5A-04", 100, [2, 3, 5], ["none", "union"], "1–100 | 2, 3, 5 | 全不被 & 至少1种", "1–100 中不被 2,3,5 任一整除 & 至少被 1 种整除", "高频基础题"),
        ("C5A-05", 300, [2, 3, 5], ["none", "exact2"], "1–300 | 2, 3, 5 | 全不被 & 恰2种", "1–300 中不被 2,3,5 任一整除 & 恰被其中 2 种整除", "二项反演变式"),
        ("C5A-06", 1000, [2, 3, 5], ["none", "union"], "1–1000 | 2, 3, 5 | 全不被", "1–1000 中不能被 2、3、5 任一整除的整数个数", "经典教材题"),
        ("C5A-07", 1000, [2, 3, 5, 7], ["none", "union"], "1–1000 | 2, 3, 5, 7 | 4集合全展开", "1–1000 中不被 2,3,5,7 任一整除（4 集合全展开）", "4 集合容斥大题"),
        ("C5A-08", 1000, [4, 6, 10], ["none", "union"], "1–1000 | 4, 6, 10 | 全非互素 lcm", "1–1000 中不被 4,6,10 任一整除（全两两非互素陷阱）", "非互素高频坑"),
        ("C5A-09", 500, [3, 4, 6], ["none", "union"], "1–500 | 3, 4, 6 | 整除包含 A3⊆A1", "1–500 中不被 3,4,6 任一整除（含整除包含关系陷阱）", "整除包含专项"),
        ("C5A-10", 600, [4, 6, 9], ["none", "exact1"], "1–600 | 4, 6, 9 | 非互素 + 恰1种", "1–600 中不被 4,6,9 任一整除 & 恰被其中 1 种整除", "非互素 + 反演综合"),
        ("C5A-11", 200, [2, 3, 7], ["exact1", "exact2"], "1–200 | 2, 3, 7 | 恰1种 & 恰2种", "1–200 中恰被 2,3,7 中 1 种整除 & 恰被 2 种整除", "二项反演双问"),
        ("C5A-12", 1000, [3, 5, 7], ["none", "exact1"], "1–1000 | 3, 5, 7 | 全不被 & 恰1种", "1–1000 中不被 3,5,7 任一整除 & 恰被其中 1 种整除", "奇素数容斥变式"),
    ]

    problems: list[dict[str, Any]] = []
    for pid, N, divs, asks, tag, title, src in specs:
        res = solve_divisibility_pie(N, divs)
        m = len(divs)
        d_str = "、".join(str(d) for d in divs)
        cup_sym = "\\cup ".join(f"A_{i+1}" for i in range(m))
        cap_bar = "\\cap ".join(f"\\bar{{A}}_{i+1}" for i in range(m))

        ask_zh_map = {
            "union": "至少能被其中 1 个整除",
            "none": "不能被其中任何一个整除",
            "exact1": "恰好只能被其中 1 个整除",
            "exact2": "恰好只能被其中 2 个整除",
        }
        ask_phrase = "；以及".join(ask_zh_map[a] for a in asks)
        statement_html = f"在 $1$ 到 ${N}$ 的整数中，求{ask_phrase}（对应除数 ${d_str}$）的整数个数。"

        a_def = "，".join(f"$A_{i+1}$ 为 ${divs[i]}$ 的倍数" for i in range(m))
        s_lines = [
            f"$S_{k}=" + _fmt_div_layer(N, res["layers"][k], show_lcm=True) + "$"
            for k in range(1, m + 1)
        ]

        u_sym_terms = " ".join(
            ("S_1" if k == 1 else f"{'+' if (k - 1) % 2 == 0 else '-'} S_{k}")
            for k in range(1, m + 1)
        )
        u_num_terms = signed_sum_terms(
            [(1 if (k - 1) % 2 == 0 else -1, res["s_vals"][k]) for k in range(1, m + 1)]
        )
        n_sym_terms = "|U| " + " ".join(
            f"{'+' if k % 2 == 0 else '-'} S_{k}" for k in range(1, m + 1)
        )
        n_num_terms = signed_sum_terms(
            [(1, N)] + [(1 if k % 2 == 0 else -1, res["s_vals"][k]) for k in range(1, m + 1)]
        )

        if m == 4:
            step_layers = (
                f"<li><strong>逐层算 $S_1,S_2$：</strong>{s_lines[0]}；<br/>{s_lines[1]}。</li>"
                f"<li><strong>逐层算 $S_3,S_4$：</strong>{s_lines[2]}；{s_lines[3]}。</li>"
            )
        else:
            step_layers = (
                "<li><strong>逐层算交集和（用 $\\operatorname{lcm}$）：</strong>"
                + "<br/>".join(f"• {ln}" for ln in s_lines)
                + "</li>"
            )

        res_parts = [
            f"<strong>至少被 1 种整除</strong>：$\\Bigl|\\bigcup_{{i=1}}^{{{m}}}A_i\\Bigr|=|{cup_sym}|={u_sym_terms}={u_num_terms}=\\mathbf{{{res['union']}}}$；",
            f"<strong>全不被整除</strong>：$\\Bigl|\\bigcap_{{i=1}}^{{{m}}}\\bar{{A}}_i\\Bigr|=|{cap_bar}|={n_sym_terms}={n_num_terms}=\\mathbf{{{res['none']}}}$",
        ]
        if "exact1" in asks:
            e1_sym = "S_1 - 2S_2 + 3S_3" if m == 3 else "S_1 - 2S_2"
            e1_num = (
                f"{res['s_vals'][1]} - 2\\cdot {res['s_vals'][2]} + 3\\cdot {res['s_vals'][3]} = "
                f"{res['s_vals'][1]} - {2 * res['s_vals'][2]} + {3 * res['s_vals'][3]}"
                if m == 3
                else f"{res['s_vals'][1]} - 2\\cdot {res['s_vals'][2]}"
            )
            res_parts.append(f"；<br/><strong>恰被 1 种整除</strong>：$h_1={e1_sym}={e1_num}=\\mathbf{{{res['exact1']}}}$")
        if "exact2" in asks:
            e2_num = f"{res['s_vals'][2]} - 3\\cdot {res['s_vals'][3]} = {res['s_vals'][2]} - {3 * res['s_vals'][3]}"
            res_parts.append(f"；<br/><strong>恰被 2 种整除</strong>：$h_2=S_2-3S_3={e2_num}=\\mathbf{{{res['exact2']}}}$")

        steps_html = (
            '<ol class="step-list">'
            f"<li><strong>设坏集合：</strong>全集 $U=\\{{1,\\dots,{N}\\}}$（$|U|={N}$），{a_def}；任意交集取对应除数的 $\\operatorname{{lcm}}$。</li>"
            f"{step_layers}"
            f"<li><strong>容斥展开求值：</strong>{''.join(res_parts)}。</li>"
            "</ol>"
        )

        # Dynamically computed, verified exam check note
        hh = res["hit_hist"]
        assert sum(hh) == N
        if pid == "C5A-01":
            note = "互素时 $\\operatorname{lcm}(5,7)=35$；问“或”直接取并集，问“均不被”再用 $|U|$ 减并集。"
        elif pid == "C5A-02":
            note = "高危陷阱：$\\operatorname{lcm}(4,6)=12\\ne 24$，$\\operatorname{lcm}(4,5,6)=60\\ne 120$！切忌直接相乘。"
        elif pid == "C5A-03":
            note = f"全分布闭环核对：$h_0+h_1+h_2+h_3={hh[0]}+{hh[1]}+{hh[2]}+{hh[3]}={N}$；恰 1 种须对两重交扣 $2$ 倍！"
        elif pid == "C5A-04":
            note = "$100$ 不能被 $3$ 整除，务必严格向下取整 $\\lfloor\\cdot\\rfloor$，切忌四舍五入。"
        elif pid == "C5A-05":
            note = f"“恰被 2 种”用 $S_2-\\binom{{3}}{{2}}S_3=S_2-3S_3$；四层全分布核对 ${'+'.join(map(str, hh))}={N}$。"
        elif pid == "C5A-06":
            rem = [x for x in range(991, 1001) if x % 2 and x % 3 and x % 5]
            assert 33 * 8 + len(rem) == res["none"]
            note = f"周期速核：$1\\text{{–}}990$ 含 $33$ 个 $30$-周期，每周期 $\\varphi(30)=8$ 个得 $264$，外加 ${','.join(map(str, rem))}$ 共 ${res['none']}$ 个！"
        elif pid == "C5A-07":
            note = "4 集合共有 $\\binom{4}{1}+\\binom{4}{2}+\\binom{4}{3}+\\binom{4}{4}=4+6+4+1=15$ 个交集，逐层核对个数防漏项。"
        elif pid == "C5A-08":
            note = "三对皆含公因子 $2$：两重 $\\operatorname{lcm}$ 依次为 $12,20,30$，三重 $\\operatorname{lcm}(4,6,10)=60$（绝非 $240$）。"
        elif pid == "C5A-09":
            short_2 = 500 - 500 // 3 - 500 // 4 + 500 // 12
            assert short_2 == res["none"]
            note = f"整除包含快招：凡 $6$ 的倍数必为 $3$ 的倍数（$A_3\\subseteq A_1$），故 $A_1\\cup A_2\\cup A_3=A_1\\cup A_2$，直接两集合 $500-166-125+41={short_2}$！"
        elif pid == "C5A-10":
            note = f"因 $\\operatorname{{lcm}}(4,9)=\\operatorname{{lcm}}(4,6,9)=36$，有 $A_1\\cap A_3=A_1\\cap A_2\\cap A_3$；全分布 ${'+'.join(map(str, hh))}={N}$。"
        elif pid == "C5A-11":
            note = f"全口径闭环核对：$h_0+h_1+h_2+h_3 = {hh[0]}+{hh[1]}+{hh[2]}+{hh[3]} = {N}$（其中 $h_3=S_3={hh[3]}$），四项之和必等于 $N$！"
        else:
            note = f"奇素数两两互素：两重 $\\operatorname{{lcm}}=15,21,35$，三重 $105$；全分布 ${'+'.join(map(str, hh))}={N}$。"

        label_short = {"union": "至少1种", "none": "全不被", "exact1": "恰1种", "exact2": "恰2种"}
        ans_short = " / ".join(f"{label_short[a]} {res[a]}" for a in asks)
        check_html = f"Python 遍历 $1\\text{{–}}{N}$ 实测各项 100% 吻合。{note}"

        problems.append(
            {
                "id": pid,
                "module": "C5",
                "module_title": "C5 · 整除容斥、满射 Stirling、欧拉函数与素数筛",
                "subfamily": "C5A · 整除容斥",
                "layout": "double",
                "params_tag": tag,
                "title": title,
                "source_ref": src,
                "answer_short": ans_short,
                "statement_html": statement_html,
                "visual_svg": "",
                "visual_caption": "",
                "steps_html": steps_html,
                "check_html": check_html,
            }
        )

    assert len(problems) == 12
    return problems


# =============================================================================
# 5. C5B: Surjections & Stirling Numbers of Second Kind (8 problems, double)
# =============================================================================


def build_c5b_problems() -> list[dict[str, Any]]:
    pairs = [(4, 3), (5, 3), (5, 4), (6, 3), (6, 4), (6, 5), (7, 4), (7, 5)]
    contexts = [
        ("4 本不同教材分给 3 名同学（每人至少 1 本）", "4 本不同教材分成 3 个无编号非空包裹"),
        ("5 项不同任务分配给 3 个小组（每组至少 1 项）", "5 项不同任务划分为 3 个无编号非空集合"),
        ("5 个不同球放入 4 个编号盒子（每盒非空）", "5 个不同球放入 4 个相同非空盒子"),
        ("6 名实习生分配到 3 个不同部门（每部门至少 1 人）", "6 名实习生分成 3 个无编号非空工作组"),
        ("6 份不同试卷分给 4 位阅卷教师（每人至少 1 份）", "6 份不同试卷划分为 4 个无编号非空批次"),
        ("6 颗不同芯片装入 5 个编号插槽（每槽非空）", "6 颗不同芯片分成 5 个无编号非空子集"),
        ("7 项实验分派给 4 个编号实验室（每室至少 1 项）", "7 项实验划分为 4 个无编号非空组"),
        ("7 封不同邮件投递给 5 个编号信箱（每箱非空）", "7 封不同邮件分成 5 个无编号非空堆"),
    ]

    problems: list[dict[str, Any]] = []
    for idx, ((n, m), (ctx_labeled, ctx_unlabeled)) in enumerate(zip(pairs, contexts), start=1):
        pid = f"C5B-{idx:02d}"
        terms = []
        surj = 0
        for k in range(m + 1):
            c = math.comb(m, k)
            pw = (m - k) ** n
            mag = c * pw
            sgn = 1 if k % 2 == 0 else -1
            surj += sgn * mag
            terms.append({"k": k, "c": c, "base": m - k, "pw": pw, "mag": mag, "sgn": sgn})

        fm = math.factorial(m)
        assert surj % fm == 0
        s_nm = surj // fm
        s_dp = stirling2_dp(n, m)
        assert s_nm == s_dp, f"Stirling mismatch for ({n},{m}): PIE={s_nm} != DP={s_dp}"
        s_prev1 = stirling2_dp(n - 1, m - 1)
        s_prev2 = stirling2_dp(n - 1, m)
        assert s_nm == s_prev1 + m * s_prev2

        sym_parts = []
        for t in terms:
            if t["k"] == 0:
                sym_parts.append(f"{m}^{{{n}}}")
            elif t["k"] == m:
                sym_parts.append(f"{'+' if t['sgn'] > 0 else '-'} \\binom{{{m}}}{{{m}}}\\cdot 0^{{{n}}}")
            else:
                sym_parts.append(
                    f"{'+' if t['sgn'] > 0 else '-'} \\binom{{{m}}}{{{t['k']}}}{t['base']}^{{{n}}}"
                )
        sym_expand = " ".join(sym_parts)

        prod_parts = []
        for t in terms[:-1]:
            if t["k"] == 0:
                prod_parts.append(f"{t['pw']}")
            else:
                prod_parts.append(f"{'+' if t['sgn'] > 0 else '-'} {t['c']}\\times {t['pw']}")
        prod_expand = " ".join(prod_parts)
        num_expand = signed_sum_terms([(t["sgn"], t["mag"]) for t in terms[:-1]])

        statement_html = (
            f"（1）将 {ctx_labeled}，求 $n={n}$ 元集到 $m={m}$ 元集的<strong>满射数</strong> $\\operatorname{{Surj}}({n},{m})$；"
            f"（2）若改为 {ctx_unlabeled}，求<strong>第二类 Stirling 数</strong> $S({n},{m})$。"
        )
        steps_html = (
            '<ol class="step-list">'
            f"<li><strong>容斥建式：</strong>设 $A_i=$“第 $i$ 盒为空”（$1\\le i\\le {m}$），强制 $k$ 盒为空则余下 $({m}-k)$ 盒任放有 $({m}-k)^{{{n}}}$ 种："
            f"$\\operatorname{{Surj}}({n},{m}) = \\sum_{{k=0}}^{{{m}}}(-1)^k\\binom{{{m}}}{{k}}({m}-k)^{{{n}}} = {sym_expand}$。</li>"
            f"<li><strong>逐项算满射数：</strong>$\\operatorname{{Surj}}({n},{m}) = {prod_expand} = {num_expand} = \\mathbf{{{surj}}}$。</li>"
            f"<li><strong>消去盒编号得 Stirling 数：</strong>"
            f"$S({n},{m}) = \\dfrac{{\\operatorname{{Surj}}({n},{m})}}{{{m}!}} = \\dfrac{{{surj}}}{{{fm}}} = \\mathbf{{{s_nm}}}$。</li>"
            "</ol>"
        )
        check_html = (
            f"递推复核 $S({n},{m}) = S({n-1},{m-1}) + {m}\\,S({n-1},{m}) = {s_prev1} + {m}\\times {s_prev2} = \\mathbf{{{s_nm}}}$，"
            f"乘 ${m}!={fm}$ 得 $\\operatorname{{Surj}}({n},{m})={surj}$，与容斥完全一致！（球异盒异非空用 $\\operatorname{{Surj}}$，球异盒同非空用 $S(n,m)$。）"
        )

        problems.append(
            {
                "id": pid,
                "module": "C5",
                "module_title": "C5 · 整除容斥、满射 Stirling、欧拉函数与素数筛",
                "subfamily": "C5B · 满射与第二类 Stirling 数",
                "layout": "double",
                "params_tag": f"(n,m)=({n},{m}) | Surj={surj}, S={s_nm}",
                "title": f"n={n}, m={m} 满射数 Surj({n},{m}) 与第二类 Stirling 数 S({n},{m})",
                "source_ref": "PPT3 S13–14 · 速查 p.23" if (n, m) == (4, 3) else f"满射/Stirling 核心（n={n},m={m}）",
                "answer_short": f"Surj={surj}; S={s_nm}",
                "statement_html": statement_html,
                "visual_svg": "",
                "visual_caption": "",
                "steps_html": steps_html,
                "check_html": check_html,
            }
        )

    assert len(problems) == 8
    return problems


# =============================================================================
# 6. C5C: Euler Totient phi(n) (10) & PIE Prime Sieve (4) = 14 problems, double
# =============================================================================


def solve_euler_phi(n: int) -> dict[str, Any]:
    facs = prime_factorization(n)
    primes = [p for p, _ in facs]
    phi_prod = n
    for p in primes:
        phi_prod = phi_prod // p * (p - 1)

    pie_layers = []
    phi_pie = n
    for k in range(1, len(primes) + 1):
        items = []
        for sub in itertools.combinations(primes, k):
            prod_p = reduce(lambda a, b: a * b, sub, 1)
            items.append({"primes": sub, "prod": prod_p, "cnt": n // prod_p})
        s_k = sum(it["cnt"] for it in items)
        sgn = -1 if k % 2 == 1 else 1
        phi_pie += sgn * s_k
        pie_layers.append({"k": k, "items": items, "s_k": s_k, "sgn": sgn})

    direct_1n = sum(1 for x in range(1, n + 1) if math.gcd(x, n) == 1)
    direct_2n = sum(1 for x in range(1, 2 * n + 1) if math.gcd(x, n) == 1)
    assert phi_prod == phi_pie == direct_1n, f"phi({n}) mismatch"
    assert direct_2n == 2 * phi_prod, f"1..2n coprime mismatch for {n}"

    return {
        "n": n,
        "facs": facs,
        "primes": primes,
        "phi": phi_prod,
        "double_phi": direct_2n,
        "pie_layers": pie_layers,
    }


def solve_prime_sieve_pie(N: int) -> dict[str, Any]:
    limit = math.isqrt(N)
    sieve_primes = [p for p in range(2, limit + 1) if is_prime(p)]
    r = len(sieve_primes)

    layers = []
    m_not_div = N
    for k in range(1, r + 1):
        items = []
        for sub in itertools.combinations(sieve_primes, k):
            prod_p = reduce(lambda a, b: a * b, sub, 1)
            cnt = N // prod_p
            items.append({"primes": sub, "prod": prod_p, "cnt": cnt})
        s_k = sum(it["cnt"] for it in items)
        sgn = -1 if k % 2 == 1 else 1
        m_not_div += sgn * s_k
        layers.append({"k": k, "items": items, "s_k": s_k, "sgn": sgn})

    pi_n = m_not_div - 1 + r
    direct_primes = [x for x in range(2, N + 1) if is_prime(x)]
    assert pi_n == len(direct_primes), f"Prime sieve mismatch for N={N}: {pi_n} != {len(direct_primes)}"

    return {
        "N": N,
        "limit": limit,
        "sieve_primes": sieve_primes,
        "r": r,
        "layers": layers,
        "m_not_div": m_not_div,
        "pi_n": pi_n,
    }


def build_c5c_problems() -> list[dict[str, Any]]:
    problems: list[dict[str, Any]] = []
    idx = 1

    totient_ns = [30, 48, 60, 72, 84, 100, 120, 180, 360, 1000]
    for n in totient_ns:
        pid = f"C5C-{idx:02d}"
        idx += 1
        res = solve_euler_phi(n)
        facs = res["facs"]
        primes = res["primes"]

        fac_str = "\\cdot ".join(f"{p}^{{{e}}}" if e > 1 else f"{p}" for p, e in facs)
        p_list = "、".join(str(p) for p in primes)
        prod_1 = "".join(f"\\left(1-\\frac{{1}}{{{p}}}\\right)" for p in primes)
        prod_frac = "\\cdot ".join(f"\\frac{{{p - 1}}}{{{p}}}" for p in primes)

        pie_s_desc = "；".join(
            f"$S_{{{lay['k']}}}={'+'.join(str(it['cnt']) for it in lay['items'])}={lay['s_k']}$"
            for lay in res["pie_layers"]
        )
        pie_num = signed_sum_terms([(1, n)] + [(lay["sgn"], lay["s_k"]) for lay in res["pie_layers"]])

        src = (
            "PPT3 原题（φ(60)）"
            if n == 60
            else ("A10 原题（φ(84)）" if n == 84 else f"欧拉函数高频值（n={n}）")
        )
        statement_html = (
            f"（1）求欧拉函数 $\\varphi({n})$（即 $1\\text{{–}}{n}$ 中与 ${n}$ 互素的整数个数），并用容斥原式核对；"
            f"（2）若区间扩大到 $1\\text{{–}}{2 * n}$，与 ${n}$ 互素的整数有多少个？"
        )
        steps_html = (
            '<ol class="step-list">'
            f"<li><strong>素因子分解：</strong>${n} = {fac_str}$，<strong>互异</strong>素因子仅 $p\\in\\{{{','.join(map(str, primes))}\\}}$（高次幂只按底数计 1 次）。</li>"
            f"<li><strong>连乘公式展开：</strong>"
            f"$\\varphi({n}) = {n}\\prod_{{p\\mid {n}}}\\left(1-\\frac{{1}}{{p}}\\right) = {n}{prod_1} = {n}\\cdot {prod_frac} = \\mathbf{{{res['phi']}}}$。</li>"
            f"<li><strong>容斥原式核对：</strong>按素因子 {p_list} 设坏集合，得 {pie_s_desc}；"
            f"淘汰计算 ${pie_num} = \\mathbf{{{res['phi']}}}$（与连乘完全吻合）。</li>"
            f"<li><strong>区间扩大 $1\\text{{–}}{2 * n}$：</strong>因 $\\gcd(k+{n},{n})=\\gcd(k,{n})$，$1\\text{{–}}{2 * n}$ 恰含 $2$ 个完整剩余系，"
            f"互素个数为 $2\\,\\varphi({n}) = 2\\times {res['phi']} = \\mathbf{{{res['double_phi']}}}$。</li>"
            "</ol>"
        )
        check_html = (
            f"Python 用 `math.gcd` 遍历 $1\\text{{–}}{n}$ 与 $1\\text{{–}}{2*n}$ 实测得 $\\mathbf{{{res['phi']}}}$ 与 $\\mathbf{{{res['double_phi']}}}$。"
            f"牢记：① 重素因子 $p^e$ 只乘 <strong>1 次</strong> $(1-\\frac{{1}}{{p}})$；② $1$ 与 ${n}$ 互素已计入结果。"
        )

        problems.append(
            {
                "id": pid,
                "module": "C5",
                "module_title": "C5 · 整除容斥、满射 Stirling、欧拉函数与素数筛",
                "subfamily": "C5C · 欧拉函数与容斥筛素数",
                "layout": "double",
                "params_tag": f"φ({n})={res['phi']} | 1–{2*n} 得 {res['double_phi']}",
                "title": f"欧拉函数 φ({n}) 与 1–{2*n} 互素计数" + ("（PPT3 原题）" if n == 60 else ("（A10 原题）" if n == 84 else "")),
                "source_ref": src,
                "answer_short": f"φ({n})={res['phi']}; 1–{2*n}: {res['double_phi']}",
                "statement_html": statement_html,
                "visual_svg": "",
                "visual_caption": "",
                "steps_html": steps_html,
                "check_html": check_html,
            }
        )

    sieve_ns = [48, 100, 120, 150]
    for N in sieve_ns:
        pid = f"C5C-{idx:02d}"
        idx += 1
        res = solve_prime_sieve_pie(N)
        sp = res["sieve_primes"]
        r = res["r"]
        sp_str = "、".join(str(p) for p in sp)

        layer_descs = []
        for lay in res["layers"]:
            k = lay["k"]
            nz = [it for it in lay["items"] if it["cnt"] > 0]
            z_cnt = len(lay["items"]) - len(nz)
            if not nz:
                layer_descs.append(f"$S_{k}=0$（全部乘积 $&gt;{N}$）")
            else:
                frac_s = "+".join(f"\\lfloor\\frac{{{N}}}{{{it['prod']}}}\\rfloor" for it in nz)
                val_s = "+".join(str(it["cnt"]) for it in nz)
                z_note = f"（余 {z_cnt} 项乘积 $&gt;{N}$ 皆为 $0$）" if z_cnt > 0 else ""
                if len(nz) == 1:
                    layer_descs.append(f"$S_{k}={frac_s}={lay['s_k']}${z_note}")
                else:
                    layer_descs.append(f"$S_{k}={frac_s}={val_s}={lay['s_k']}${z_note}")

        nonzero_layers = [lay for lay in res["layers"] if lay["s_k"] > 0]
        m_sym = f"{N} " + " ".join(f"{'+' if l['sgn'] > 0 else '-'} S_{l['k']}" for l in nonzero_layers)
        m_num = signed_sum_terms([(1, N)] + [(l["sgn"], l["s_k"]) for l in nonzero_layers])

        src = "PPT3 S31 原题（1–48 素数）" if N == 48 else f"PPT3 S31 容斥筛变式（1–{N}）"
        statement_html = f"用<strong>容斥原理（埃氏筛法）</strong>计算 $1$ 到 ${N}$ 之间素数的个数 $\\pi({N})$。"
        steps_html = (
            '<ol class="step-list">'
            f"<li><strong>确定筛选素数：</strong>任何 $\\le {N}$ 的合数必有 $\\le\\lfloor\\sqrt{{{N}}}\\rfloor={res['limit']}$ 的素因子，"
            f"故只需筛除素数 $p\\in\\{{{','.join(map(str, sp))}\\}}$（共 $r={r}$ 个）的倍数，设对应集合 $A_p$。</li>"
            f"<li><strong>逐层算容斥和：</strong>{'；'.join(layer_descs)}。</li>"
            f"<li><strong>求不被筛选素数整除的个数 $M$：</strong>"
            f"$M = \\Bigl|\\bigcap_{{p\\le {res['limit']}}}\\bar{{A}}_p\\Bigr| = {m_sym} = {m_num} = {res['m_not_div']}$"
            f"（恰含数字 $1$ 及所有满足 ${res['limit']}&lt;q\\le {N}$ 的素数）。</li>"
            f"<li><strong>去 1 并加回筛选素数本身：</strong>"
            f"$\\pi({N}) = M - 1 + r = {res['m_not_div']} - 1 + {r} = \\mathbf{{{res['pi_n']}}}$。</li>"
            "</ol>"
        )
        check_html = (
            f"Python 逐一判素实测 $1\\text{{–}}{N}$ 恰有 $\\mathbf{{{res['pi_n']}}}$ 个素数。"
            f"双坑警报：① <strong>减 $1$</strong>（$1$ 非素数但留在了 $M$ 中）；② <strong>加回 $r={r}$</strong>（筛选素数 {sp_str} 本身被 $A_p$ 误删了）！"
        )

        problems.append(
            {
                "id": pid,
                "module": "C5",
                "module_title": "C5 · 整除容斥、满射 Stirling、欧拉函数与素数筛",
                "subfamily": "C5C · 欧拉函数与容斥筛素数",
                "layout": "double",
                "params_tag": f"1–{N} 素数筛 | p≤{res['limit']} ({r}个) | π({N})={res['pi_n']}",
                "title": f"容斥筛法求 1–{N} 素数个数 π({N})" + ("（PPT3 S31 原题）" if N == 48 else ""),
                "source_ref": src,
                "answer_short": f"π({N})={res['pi_n']}",
                "statement_html": statement_html,
                "visual_svg": "",
                "visual_caption": "",
                "steps_html": steps_html,
                "check_html": check_html,
            }
        )

    assert len(problems) == 14
    return problems


# =============================================================================
# 7. Public Entrypoint & Automated Math / KaTeX / SVG Self-Test Suite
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
    r"\\(?:binom|sum|prod|lfloor|rfloor|frac|dfrac|Rightarrow|to\b|times|cdot|operatorname|varphi|bar|cup|cap|bigcap|bigcup|mathbf)"
)


def _check_katex_delimiters(pid: str, field: str, text: str) -> None:
    """Ensure every $ / $$ delimiter is balanced and no LaTeX command leaks outside math."""
    # First strip $$...$$ display blocks, then $...$ inline blocks
    parts_dd = text.split("$$")
    assert len(parts_dd) % 2 == 1, f"{pid}.{field}: unmatched $$ delimiter"
    outside_parts: list[str] = []
    for idx, seg in enumerate(parts_dd):
        if idx % 2 == 1:
            # Inside $$...$$: should not contain stray single $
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


def generate_problems() -> list[dict[str, Any]]:
    c4a = build_c4a_problems()  # 18 single
    c4b = build_c4b_problems()  # 22 double
    c5a = build_c5a_problems()  # 12 double
    c5b = build_c5b_problems()  # 8 double
    c5c = build_c5c_problems()  # 14 double

    all_probs = c4a + c4b + c5a + c5b + c5c
    assert len(c4a) == 18
    assert len(c4b) == 22
    assert len(c5a) == 12
    assert len(c5b) == 8
    assert len(c5c) == 14
    assert len(all_probs) == 74

    seen_ids: set[str] = set()
    for p in all_probs:
        assert set(p.keys()) == REQUIRED_KEYS, f"Key mismatch in {p.get('id')}: {set(p.keys()) ^ REQUIRED_KEYS}"
        assert p["id"] not in seen_ids, f"Duplicate id: {p['id']}"
        seen_ids.add(p["id"])
        assert p["module"] in ("C4", "C5")
        assert p["layout"] in ("single", "double")
        if p["layout"] == "single":
            assert p["visual_svg"].startswith("<svg ") and p["visual_svg"].endswith("</svg>")
            ET.fromstring(p["visual_svg"])  # strict XML well-formedness check!
            assert p["visual_caption"]
        else:
            assert p["visual_svg"] == ""
        assert p["steps_html"].startswith('<ol class="step-list">')
        assert p["answer_short"]
        for field in ("statement_html", "visual_caption", "steps_html", "check_html"):
            txt = p[field]
            _check_katex_delimiters(p["id"], field, txt)
            assert "<n" not in txt and "<m" not in txt and "<j" not in txt and "<k" not in txt

    return all_probs


if __name__ == "__main__":
    probs = generate_problems()
    c4_cnt = sum(1 for p in probs if p["module"] == "C4")
    c5_cnt = sum(1 for p in probs if p["module"] == "C5")
    s_cnt = sum(1 for p in probs if p["layout"] == "single")
    d_cnt = sum(1 for p in probs if p["layout"] == "double")
    print(f"C4+C5 verified: {len(probs)} problems (C4={c4_cnt}, C5={c5_cnt}; single={s_cnt}, double={d_cnt})")
    for p in probs:
        print(f"  {p['id']} [{p['layout']:6s}] {p['params_tag']} -> {p['answer_short']}")
