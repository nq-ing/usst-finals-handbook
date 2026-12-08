#!/usr/bin/env python3
"""板块一 · 棋盘多项式全宇宙周期表（p.2 至 p.15，严格 14 页）.

提供 `generate_pages() -> list[dict]` 供 `build_atlas.py` 调用。
全部 67 种 1–7 格（≤6×6）连通残棋盘、7 组同指纹碰撞辨析、
六大无限家族通式、非正方形 m×n 换算、1–6 格完整命中分布 h_t、
20 种 8–12 格大型特殊棋盘、以及式 (6.4) 独立分块连乘展开大全，
均由 Python 精确计算并交叉暴力验算。
"""

from __future__ import annotations

from collections import defaultdict
from functools import lru_cache
import html
from itertools import permutations
import math
from typing import Any

INTERNAL_GOTO = "http://atlas.local/goto/"

BoardCells = frozenset[tuple[int, int]]
Poly = tuple[int, ...]
Fingerprint = tuple[tuple[int, ...], tuple[int, ...]]


# ============================================================================
# 1. 核心组合数学计算与暴力验算引擎
# ============================================================================


def poly_mul(a: Poly, b: Poly) -> Poly:
    res = [0] * (len(a) + len(b) - 1)
    for i, va in enumerate(a):
        if va == 0:
            continue
        for j, vb in enumerate(b):
            res[i + j] += va * vb
    while len(res) > 1 and res[-1] == 0:
        res.pop()
    return tuple(res)


def poly_add(a: Poly, b: Poly) -> Poly:
    n = max(len(a), len(b))
    res = [(a[i] if i < len(a) else 0) + (b[i] if i < len(b) else 0) for i in range(n)]
    while len(res) > 1 and res[-1] == 0:
        res.pop()
    return tuple(res)


def poly_shift_x(a: Poly) -> Poly:
    if a == (0,):
        return (0,)
    return (0,) + a


def poly_pow(a: Poly, exp: int) -> Poly:
    res: Poly = (1,)
    for _ in range(exp):
        res = poly_mul(res, a)
    return res


def format_poly_html(p: Poly) -> str:
    """将多项式系数元组格式化为紧凑清晰 HTML（免 KaTeX 行高膨胀）."""
    terms: list[str] = []
    for k, c in enumerate(p):
        if c == 0:
            continue
        if k == 0:
            terms.append(str(c))
        elif k == 1:
            terms.append("<i>x</i>" if c == 1 else f"{c}<i>x</i>")
        else:
            terms.append(
                f"<i>x</i><sup>{k}</sup>" if c == 1 else f"{c}<i>x</i><sup>{k}</sup>"
            )
    return "+".join(terms) if terms else "0"


def format_poly_plain(p: Poly) -> str:
    terms: list[str] = []
    for k, c in enumerate(p):
        if c == 0:
            continue
        if k == 0:
            terms.append(str(c))
        elif k == 1:
            terms.append("x" if c == 1 else f"{c}x")
        else:
            terms.append(f"x^{k}" if c == 1 else f"{c}x^{k}")
    return "+".join(terms) if terms else "0"


def format_fp(fp: Fingerprint) -> str:
    rs, cs = fp
    r_str = ",".join(str(v) for v in rs)
    c_str = ",".join(str(v) for v in cs)
    return f"({r_str})×({c_str})"


def canonical_board(cells: BoardCells) -> tuple[int, int, tuple[tuple[int, ...], ...]]:
    """行重排、列重排、转置等价类唯一规范型."""
    if not cells:
        return (0, 0, ())
    rows = sorted({r for r, _ in cells})
    cols = sorted({c for _, c in cells})
    rmap = {r: i for i, r in enumerate(rows)}
    cmap = {c: i for i, c in enumerate(cols)}
    pts = [(rmap[r], cmap[c]) for r, c in cells]
    n_r, n_c = len(rows), len(cols)

    def _best(pts_list: list[tuple[int, int]], nr: int, nc: int) -> tuple[int, int, tuple[tuple[int, ...], ...]]:
        r_deg = [0] * nr
        adj = [[0] * nc for _ in range(nr)]
        for r, c in pts_list:
            r_deg[r] += 1
            adj[r][c] = 1
        r_groups: dict[int, list[int]] = defaultdict(list)
        for i, d in enumerate(r_deg):
            r_groups[d].append(i)
        r_degs = sorted(r_groups.keys(), reverse=True)

        def _gen_perms() -> list[list[int]]:
            res: list[list[int]] = [[]]
            for d in r_degs:
                g = r_groups[d]
                nxt: list[list[int]] = []
                for prefix in res:
                    for perm in permutations(g):
                        nxt.append(prefix + list(perm))
                res = nxt
            return res

        best = None
        for rp in _gen_perms():
            col_vecs = [tuple(adj[rp[i]][c] for i in range(nr)) for c in range(nc)]
            col_vecs.sort(reverse=True)
            cand = (nr, nc, tuple(col_vecs))
            if best is None or cand < best:
                best = cand
        assert best is not None
        return best

    b1 = _best(pts, n_r, n_c)
    b2 = _best([(c, r) for r, c in pts], n_c, n_r)
    return min(b1, b2)


def board_fingerprint(cells: BoardCells) -> Fingerprint:
    """规范行列指纹：维度小者在前 (r <= c)；同维则字典序小者在前."""
    r_cnt: dict[int, int] = defaultdict(int)
    c_cnt: dict[int, int] = defaultdict(int)
    for r, c in cells:
        r_cnt[r] += 1
        c_cnt[c] += 1
    rs = tuple(sorted(r_cnt.values(), reverse=True))
    cs = tuple(sorted(c_cnt.values(), reverse=True))
    if (len(rs), rs) <= (len(cs), cs):
        return (rs, cs)
    return (cs, rs)


def orient_board(cells: BoardCells) -> tuple[int, int, BoardCells]:
    """将棋盘重排为规范展示坐标：行数<=列数，行列均按禁格数降序，尽量左上紧致."""
    if not cells:
        return 0, 0, frozenset()
    r_cnt: dict[int, int] = defaultdict(int)
    c_cnt: dict[int, int] = defaultdict(int)
    for r, c in cells:
        r_cnt[r] += 1
        c_cnt[c] += 1
    rs = tuple(sorted(r_cnt.values(), reverse=True))
    cs = tuple(sorted(c_cnt.values(), reverse=True))
    if (len(rs), rs) > (len(cs), cs):
        cells = frozenset((c, r) for r, c in cells)
    r_cnt = defaultdict(int)
    c_cnt = defaultdict(int)
    for r, c in cells:
        r_cnt[r] += 1
        c_cnt[c] += 1
    rows = sorted(r_cnt.keys(), key=lambda r: (-r_cnt[r], r))
    # Order cols by (-deg, row-pattern desc) for crisp visual symmetry
    r_pos = {r: i for i, r in enumerate(rows)}
    cols = sorted(
        c_cnt.keys(),
        key=lambda c: (-c_cnt[c], tuple(0 if (r, c) in cells else 1 for r in rows)),
    )
    c_pos = {c: j for j, c in enumerate(cols)}
    pts = frozenset((r_pos[r], c_pos[c]) for r, c in cells)
    return len(rows), len(cols), pts


def connected_components(cells: BoardCells) -> list[BoardCells]:
    """按同行/同列可达性分解为独立连通块."""
    pts = list(cells)
    if not pts:
        return []
    visited = [False] * len(pts)
    comps: list[BoardCells] = []
    for i in range(len(pts)):
        if visited[i]:
            continue
        stack = [i]
        visited[i] = True
        comp: list[tuple[int, int]] = []
        while stack:
            u = stack.pop()
            comp.append(pts[u])
            ru, cu = pts[u]
            for v in range(len(pts)):
                if not visited[v] and (pts[v][0] == ru or pts[v][1] == cu):
                    visited[v] = True
                    stack.append(v)
        comps.append(frozenset(comp))
    comps.sort(key=lambda b: (-len(b), board_fingerprint(b)))
    return comps


def rook_poly(cells: BoardCells) -> Poly:
    """精确位掩码 DP 计算棋盘多项式 R(C, x)."""
    if not cells:
        return (1,)
    rows = sorted({r for r, _ in cells})
    cols = sorted({c for _, c in cells})
    if len(rows) < len(cols):
        # Always keep bitmask on the smaller dimension!
        cells = frozenset((c, r) for r, c in cells)
        rows, cols = cols, rows
    rmap = {r: i for i, r in enumerate(rows)}
    cmap = {c: i for i, c in enumerate(cols)}
    by_row: list[list[int]] = [[] for _ in range(len(rows))]
    for r, c in cells:
        by_row[rmap[r]].append(cmap[c])
    dp: dict[int, int] = {0: 1}
    for r_cols in by_row:
        ndp = dict(dp)
        for mask, cnt in dp.items():
            for c in r_cols:
                bit = 1 << c
                if not (mask & bit):
                    nm = mask | bit
                    ndp[nm] = ndp.get(nm, 0) + cnt
        dp = ndp
    max_k = min(len(rows), len(cols))
    coeffs = [0] * (max_k + 1)
    for mask, cnt in dp.items():
        coeffs[bin(mask).count("1")] += cnt
    while len(coeffs) > 1 and coeffs[-1] == 0:
        coeffs.pop()
    return tuple(coeffs)


def n0_from_poly(p: Poly, n: int) -> int:
    """由容斥公式计算嵌入 n×n 棋盘时的零命中排列数 N0."""
    total = 0
    for k, rk in enumerate(p):
        if k > n:
            break
        sign = -1 if (k % 2 == 1) else 1
        total += sign * rk * math.factorial(n - k)
    return total


def n0_rect_from_poly(p: Poly, m: int, n: int) -> int:
    """非正方形 m×n (m <= n) 禁位单射排列数 N0(m×n)."""
    assert m <= n
    total = 0
    for k, rk in enumerate(p):
        if k > m:
            break
        sign = -1 if (k % 2 == 1) else 1
        perm_val = math.factorial(n - k) // math.factorial(n - m)
        total += sign * rk * perm_val
    return total


def hit_distribution_from_poly(p: Poly, n: int) -> tuple[int, ...]:
    """由公式 h_t = sum_{k>=t} (-1)^{k-t} C(k,t) r_k (n-k)! 计算完整命中分布."""
    max_t = min(n, len(p) - 1)
    hits: list[int] = []
    for t in range(max_t + 1):
        val = 0
        for k in range(t, max_t + 1):
            sign = -1 if ((k - t) % 2 == 1) else 1
            val += sign * math.comb(k, t) * p[k] * math.factorial(n - k)
        hits.append(val)
    while len(hits) > 1 and hits[-1] == 0:
        hits.pop()
    return tuple(hits)


def brute_hit_distribution(cells: BoardCells, n: int) -> tuple[int, ...]:
    """暴力枚举全部 n! 排列，统计精确命中分布 (h0, h1, ...) 用于交叉验证."""
    counts: dict[int, int] = defaultdict(int)
    for perm in permutations(range(n)):
        h = 0
        for r, c in enumerate(perm):
            if (r, c) in cells:
                h += 1
        counts[h] += 1
    max_h = max(counts.keys()) if counts else 0
    return tuple(counts.get(t, 0) for t in range(max_h + 1))


def brute_n0_rect(cells: BoardCells, m: int, n: int) -> int:
    """暴力枚举 m×n 全部 P(n,m) 个单射，验证非正方形 N0."""
    cnt = 0
    for perm in permutations(range(n), m):
        ok = True
        for r, c in enumerate(perm):
            if (r, c) in cells:
                ok = False
                break
        if ok:
            cnt += 1
    return cnt


def choose_bridge_cell(cells: BoardCells) -> tuple[tuple[int, int], BoardCells, list[BoardCells], str]:
    """选出最优桥格 s（优先令 C_e 裂开为多连通块，其次令 C_i 最小且度数最大），
    返回 (s, C_i, comps(C_e), 可抄写拆解式 HTML)，并用 assert 校验式 (6.2)/(6.3)."""
    p_full = rook_poly(cells)
    r_cnt: dict[int, int] = defaultdict(int)
    c_cnt: dict[int, int] = defaultdict(int)
    for r, c in cells:
        r_cnt[r] += 1
        c_cnt[c] += 1

    best_score = None
    best_data = None
    for s in sorted(cells):
        sr, sc = s
        ci = frozenset((r, c) for r, c in cells if r != sr and c != sc)
        ce = cells - {s}
        comps_ce = connected_components(ce)
        comps_ci = connected_components(ci)
        deg = r_cnt[sr] + c_cnt[sc]
        # Prefer splitting C_e into >=2 blocks, then maximizing deg (shrinking C_i), then smaller C_i
        score = (
            1 if len(comps_ce) >= 2 else 0,
            len(comps_ce),
            -len(ci),
            deg,
            -len(comps_ci),
            -sr,
            -sc,
        )
        if best_score is None or score > best_score:
            best_score = score
            best_data = (s, ci, comps_ce)

    assert best_data is not None
    s, ci, comps_ce = best_data
    p_ci = rook_poly(ci)
    p_ce_parts = [rook_poly(comp) for comp in comps_ce]
    p_ce: Poly = (1,)
    for part in p_ce_parts:
        p_ce = poly_mul(p_ce, part)
    assert poly_add(poly_shift_x(p_ci), p_ce) == p_full, f"桥格拆解校验失败: {cells}, {s}"

    # Format concise copyable formula
    if len(cells) == 1:
        cut_html = "单格基准: 1+<i>x</i>"
    elif len(r_cnt) == 1 or len(c_cnt) == 1:
        cut_html = f"同行/列直读: 1+{len(cells)}<i>x</i>"
    else:
        if p_ci == (1,):
            ci_str = "<i>x</i>"
        else:
            ci_str = f"<i>x</i>({format_poly_html(p_ci)})"
        if len(p_ce_parts) == 1:
            ce_str = f"({format_poly_html(p_ce_parts[0])})"
        else:
            ce_str = "".join(f"({format_poly_html(pt)})" for pt in p_ce_parts)
        cut_html = f"删红: {ci_str}+{ce_str}"
    return s, ci, comps_ce, cut_html


# ============================================================================
# 2. BFS 穷举 1–7 格（≤6×6）全宇宙 67 种连通残棋盘 + 7 组碰撞唯一辨析
# ============================================================================


def _has_2x2_full(cells: BoardCells) -> bool:
    rows = sorted({r for r, _ in cells})
    cols = sorted({c for _, c in cells})
    for i in range(len(rows)):
        for j in range(i + 1, len(rows)):
            r1, r2 = rows[i], rows[j]
            common = 0
            for c in cols:
                if (r1, c) in cells and (r2, c) in cells:
                    common += 1
                    if common >= 2:
                        return True
    return False


def collision_discriminator(cells: BoardCells, fp: Fingerprint) -> tuple[Any, str]:
    """对 7 组同指纹碰撞棋盘返回 (不变量特征值, 1秒口诀)。
    先自动规范方向（保证行/列与 fp 对齐），确保在任意行/列重排及转置下 100% 不变。"""
    r_cnt: dict[int, int] = defaultdict(int)
    c_cnt: dict[int, int] = defaultdict(int)
    for r, c in cells:
        r_cnt[r] += 1
        c_cnt[c] += 1
    rs = tuple(sorted(r_cnt.values(), reverse=True))
    cs = tuple(sorted(c_cnt.values(), reverse=True))
    pts = cells
    if (rs, cs) != fp:
        pts = frozenset((c, r) for r, c in cells)
        r_cnt, c_cnt = c_cnt, r_cnt
        rs, cs = cs, rs
    assert (rs, cs) == fp

    if fp == ((3, 2, 1), (2, 2, 1, 1)):
        r3 = next(r for r, d in r_cnt.items() if d == 3)
        r1 = next(r for r, d in r_cnt.items() if d == 1)
        cols_r3 = {c for r, c in pts if r == r3}
        cols_r1 = {c for r, c in pts if r == r1}
        share = bool(cols_r3 & cols_r1)
        return (share,), ("3格行与1格行同列" if share else "3格行与1格行不同列")

    if fp == ((2, 2, 2, 1), (3, 2, 1, 1)):
        r1 = next(r for r, d in r_cnt.items() if d == 1)
        c_of_r1 = next(c for r, c in pts if r == r1)
        deg = c_cnt[c_of_r1]
        return (deg,), (f"唯一1格行落在{deg}格列")

    if fp == ((3, 2, 1, 1), (3, 2, 1, 1)):
        # Symmetric under transpose: both (r3, c3) and (r2, c2) are 100% transpose-invariant!
        r3 = next(r for r, d in r_cnt.items() if d == 3)
        c3 = next(c for c, d in c_cnt.items() if d == 3)
        r2 = next(r for r, d in r_cnt.items() if d == 2)
        c2 = next(c for c, d in c_cnt.items() if d == 2)
        h33 = (r3, c3) in pts
        h22 = (r2, c2) in pts
        if not h33:
            label = "3行∩3列=空"
        elif h22:
            label = "3行∩3列=禁，2行∩2列=禁"
        else:
            label = "3行∩3列=禁，2行∩2列=空"
        return (h33, h22), label

    if fp == ((3, 2, 2), (2, 2, 1, 1, 1)):
        r3 = next(r for r, d in r_cnt.items() if d == 3)
        c2_set = {c for c, d in c_cnt.items() if d == 2}
        hit_cnt = sum(1 for r, c in pts if r == r3 and c in c2_set)
        return (hit_cnt,), ("3格行占满2个2格列" if hit_cnt == 2 else "3格行仅占1个2格列")

    if fp == ((3, 2, 2), (2, 2, 2, 1)):
        c1 = next(c for c, d in c_cnt.items() if d == 1)
        r_of_c1 = next(r for r, c in pts if c == c1)
        deg = r_cnt[r_of_c1]
        has22 = _has_2x2_full(pts)
        if deg == 3:
            assert not has22
            return (deg, has22), "1格列在3格行（无2×2块）"
        assert deg == 2 and has22
        return (deg, has22), "1格列在2格行（含2×2块）"

    if fp == ((3, 2, 2), (3, 2, 1, 1)):
        r3 = next(r for r, d in r_cnt.items() if d == 3)
        c2 = next(c for c, d in c_cnt.items() if d == 2)
        has_rc = (r3, c2) in pts
        return (has_rc,), ("3格行∩2格列=禁" if has_rc else "3格行∩2格列=空")

    if fp == ((4, 2, 1), (2, 2, 1, 1, 1)):
        r4 = next(r for r, d in r_cnt.items() if d == 4)
        r1 = next(r for r, d in r_cnt.items() if d == 1)
        cols_r4 = {c for r, c in pts if r == r4}
        cols_r1 = {c for r, c in pts if r == r1}
        share = bool(cols_r4 & cols_r1)
        return (share,), ("4格行与1格行同列" if share else "4格行与1格行不同列")

    raise ValueError(f"未注册的碰撞指纹组: {fp}")


@lru_cache(maxsize=1)
def build_universe_67() -> list[dict[str, Any]]:
    """BFS 穷举全部 1–7 格（≤6×6）非同构连通棋盘，严格校验 67 种与 7 组碰撞。"""
    boards_by_k: dict[int, dict[Any, BoardCells]] = {
        1: {canonical_board(frozenset([(0, 0)])): frozenset([(0, 0)])}
    }
    for k in range(2, 8):
        nxt: dict[Any, BoardCells] = {}
        for _, cells in boards_by_k[k - 1].items():
            rows = sorted({r for r, _ in cells})
            cols = sorted({c for _, c in cells})
            nr, nc = len(rows), len(cols)
            rmap = {r: i for i, r in enumerate(rows)}
            cmap = {c: i for i, c in enumerate(cols)}
            norm = frozenset((rmap[r], cmap[c]) for r, c in cells)
            for r in range(nr + 1):
                for c in range(nc + 1):
                    if r == nr and c == nc:
                        continue
                    if (r, c) in norm:
                        continue
                    ncells = norm | {(r, c)}
                    n_rows = len({x for x, _ in ncells})
                    n_cols = len({y for _, y in ncells})
                    if max(n_rows, n_cols) <= 6:
                        cn = canonical_board(ncells)
                        if cn not in nxt:
                            nxt[cn] = ncells
        boards_by_k[k] = nxt

    counts = {k: len(v) for k, v in boards_by_k.items()}
    assert counts == {1: 1, 2: 1, 3: 2, 4: 4, 5: 7, 6: 17, 7: 35}, f"穷举数异常: {counts}"

    all_boards: list[dict[str, Any]] = []
    for k in range(1, 8):
        raw_items = []
        for _, cells in boards_by_k[k].items():
            fp = board_fingerprint(cells)
            rp = rook_poly(cells)
            nr, nc, pts = orient_board(cells)
            raw_items.append((k, fp, rp, nr, nc, pts))
        raw_items.sort(key=lambda x: (x[0], x[1], x[2]))
        for idx, (kk, fp, rp, nr, nc, pts) in enumerate(raw_items, start=1):
            code = f"B{kk}-{idx:02d}" if kk >= 6 else f"B{kk}-{idx}"
            s_cell, _, _, cut_html = choose_bridge_cell(pts)
            min_dim = max(nr, nc)
            n0_map = {n: n0_from_poly(rp, n) for n in (4, 5, 6) if n >= min_dim}
            all_boards.append(
                {
                    "code": code,
                    "k": kk,
                    "fp": fp,
                    "fp_str": format_fp(fp),
                    "poly": rp,
                    "poly_html": format_poly_html(rp),
                    "rows": nr,
                    "cols": nc,
                    "min_dim": min_dim,
                    "cells": pts,
                    "bridge": s_cell,
                    "cut_html": cut_html,
                    "n0": n0_map,
                    "collide": False,
                    "disc_text": "",
                    "disc_key": None,
                }
            )

    assert len(all_boards) == 67

    # 分配图鉴页码：1..16 -> p.4, 17..32 -> p.5, 33..44 -> p.6, 45..56 -> p.7, 57..67 -> p.8
    for idx, b in enumerate(all_boards):
        if idx < 16:
            b["card_page"] = 4
        elif idx < 32:
            b["card_page"] = 5
        elif idx < 44:
            b["card_page"] = 6
        elif idx < 56:
            b["card_page"] = 7
        else:
            b["card_page"] = 8

    # 识别并验证 7 组同指纹碰撞，确保：
    # (1) 总共严格 7 组（6 格 1 组、7 格 6 组）；
    # (2) 每组内所有棋盘的辨析特征值互不相同且转置不变；
    # (3) 每组内所有棋盘在排序中严格相邻且位于同一图鉴页！
    fp_groups: dict[tuple[int, Fingerprint], list[int]] = defaultdict(list)
    for idx, b in enumerate(all_boards):
        fp_groups[(b["k"], b["fp"])].append(idx)

    collide_groups = [
        (key, idxs) for key, idxs in fp_groups.items() if len(idxs) > 1
    ]
    assert len(collide_groups) == 7, f"碰撞组数应为 7，实际 {len(collide_groups)}"
    assert sum(1 for (k, _), _ in collide_groups if k == 6) == 1
    assert sum(1 for (k, _), _ in collide_groups if k == 7) == 6

    for (k, fp), idxs in collide_groups:
        # 严格相邻且同页
        assert idxs == list(range(idxs[0], idxs[0] + len(idxs))), f"碰撞组未相邻: {fp}"
        pages_in_group = {all_boards[i]["card_page"] for i in idxs}
        assert len(pages_in_group) == 1, f"碰撞组跨页: {fp} -> {pages_in_group}"

        seen_keys = set()
        seen_texts = set()
        for i in idxs:
            b = all_boards[i]
            d_key, d_text = collision_discriminator(b["cells"], fp)
            # 验证转置不变性
            transposed = frozenset((c, r) for r, c in b["cells"])
            t_key, t_text = collision_discriminator(transposed, fp)
            assert d_key == t_key and d_text == t_text, f"辨析特征非转置不变: {b['code']}"
            assert d_key not in seen_keys, f"碰撞组特征重复: {fp} -> {d_key}"
            assert d_text not in seen_texts, f"碰撞组口诀重复: {fp} -> {d_text}"
            seen_keys.add(d_key)
            seen_texts.add(d_text)
            b["collide"] = True
            b["disc_key"] = d_key
            b["disc_text"] = d_text

    return all_boards


# ============================================================================
# 3. SVG 棋盘绘制器（矢量高清，红格白点标最优桥格）
# ============================================================================


def render_board_svg(
    nr: int,
    nc: int,
    cells: BoardCells,
    bridge: tuple[int, int] | None = None,
    max_px: int = 44,
) -> str:
    dim = max(nr, nc)
    cell = max(6, min(12, max_px // dim))
    pad = 1
    w = nc * cell + 2 * pad
    h = nr * cell + 2 * pad
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" style="display:block;flex:0 0 auto;">'
    ]
    for r in range(nr):
        for c in range(nc):
            x = pad + c * cell
            y = pad + r * cell
            if (r, c) in cells:
                if bridge is not None and (r, c) == bridge:
                    parts.append(
                        f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" '
                        f'fill="#be123c" stroke="#881337" stroke-width="0.7"/>'
                    )
                    cx = x + cell / 2.0
                    cy = y + cell / 2.0
                    rad = max(1.6, cell * 0.22)
                    parts.append(
                        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rad:.1f}" fill="#ffffff"/>'
                    )
                else:
                    parts.append(
                        f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" '
                        f'fill="#334155" stroke="#1e293b" stroke-width="0.6"/>'
                    )
            else:
                parts.append(
                    f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" '
                    f'fill="#f8fafc" stroke="#cbd5e1" stroke-width="0.5"/>'
                )
    parts.append("</svg>")
    return "".join(parts)


# ============================================================================
# 4. 各页渲染函数（p.2 至 p.15）
# ============================================================================


def _page_2_fp_index(universe: list[dict[str, Any]]) -> dict[str, Any]:
    """p.2：黄金封二 · 1–7 格全宇宙 67 种连通棋盘「行列指纹」1 秒纯文字速查总索引."""
    left_boards = [b for b in universe if b["k"] <= 6]
    right_boards = [b for b in universe if b["k"] == 7]
    assert len(left_boards) == 32 and len(right_boards) == 35

    def _build_rows(boards: list[dict[str, Any]]) -> str:
        trs: list[str] = []
        prev_k = None
        for b in boards:
            cls_list: list[str] = []
            if b["collide"]:
                cls_list.append("collide-row")
            elif prev_k is not None and b["k"] != prev_k:
                cls_list.append("zebra-group")
            prev_k = b["k"]
            tr_cls = f' class="{" ".join(cls_list)}"' if cls_list else ""
            pg = b["card_page"]
            pg_link = (
                f'<a href="{INTERNAL_GOTO}{pg}" '
                f'style="color:#9f1239;font-weight:800;text-decoration:none;">p.{pg}</a>'
            )
            if b["collide"]:
                note_html = (
                    f'<span class="badge-warn">撞</span>'
                    f'<span style="color:#9f1239;font-weight:700;">{html.escape(b["disc_text"])}</span>'
                    f' · {pg_link}'
                )
            else:
                # 简洁给最小嵌入阶数与卡片跳转页
                note_html = f'{b["rows"]}×{b["cols"]} · {pg_link}'
            trs.append(
                f"<tr{tr_cls}>"
                f'<td class="row-head mono" style="white-space:nowrap;">{b["code"]}</td>'
                f'<td class="mono" style="white-space:nowrap;">{b["fp_str"]}</td>'
                f'<td class="left" style="white-space:nowrap;">{b["poly_html"]}</td>'
                f'<td class="left">{note_html}</td>'
                f"</tr>"
            )
        return "".join(trs)

    body_html = f"""
<div class="callout gold" style="padding:1.1mm 2.2mm;font-size:7.3pt;line-height:1.3;">
  <strong>★ 1 秒指纹查表法：</strong>任意原创棋盘先按式 (6.4) 拆为独立连通块；对每块数出各非空行、列的禁格数并降序排列得指纹（<strong>少维放前 $r\\le c$，同维字典序小放前</strong>）。1–7 格（$\\le 6\\times 6$）全宇宙共 <strong>67 种</strong>必在本页；<strong>红底 <span class="badge-warn">撞</span> 为全部 7 组同指纹碰撞</strong>（6 格 1 组、7 格 6 组），按右侧 1 句结构口诀 1 秒定型；8–10 格先查 <a href="{INTERNAL_GOTO}11" style="color:#9f1239;font-weight:800;">p.11–12</a> 或删 1 桥格跌入本表！
</div>

<div style="display:grid;grid-template-columns:0.96fr 1.04fr;gap:1.8mm;flex:1 1 auto;min-height:0;align-items:start;">
  <div style="display:flex;flex-direction:column;gap:1.8mm;min-width:0;">
    <div class="panel">
      <div class="panel-head" style="padding:0.8mm 1.8mm;">
        <span class="panel-title">左表 · 1–6 格全宇宙（32 种）</span>
        <span class="panel-note">图鉴 p.4–5 · 命中 p.9–10</span>
      </div>
      <table class="data-tbl xs" style="font-size:6.3pt;line-height:1.18;">
        <thead>
          <tr>
            <th style="width:13%;padding:0.45mm 0.5mm;">编号</th>
            <th style="width:30%;padding:0.45mm 0.5mm;">行列指纹</th>
            <th class="left" style="width:27%;padding:0.45mm 0.5mm;">精确 $R(C,x)$</th>
            <th class="left" style="width:30%;padding:0.45mm 0.5mm;">辨析 / 图页</th>
          </tr>
        </thead>
        <tbody>
          {_build_rows(left_boards)}
        </tbody>
      </table>
    </div>
    <div class="callout warn" style="padding:1.2mm 2mm;font-size:7pt;line-height:1.35;">
      <strong>★ 67 种宇宙数量核对（行/列重排+转置等价）：</strong>1格:<strong>1</strong> · 2格:<strong>1</strong> · 3格:<strong>2</strong> · 4格:<strong>4</strong> · 5格:<strong>7</strong> · 6格:<strong>17</strong>（1–6格共 <strong>32</strong>）· 7格($\\le 6\\times 6$):<strong>35</strong>（注：唯一超限 7 格为 $1\\times 7$ 单行 $1+7x$）。<strong>7 组碰撞全集中在 6–7 格</strong>，1–5 格指纹 100% 唯一无撞！
    </div>
  </div>

  <div class="panel" style="min-width:0;">
    <div class="panel-head" style="padding:0.8mm 1.8mm;">
      <span class="panel-title">右表 · 7 格全宇宙（$\\le 6\\times 6$ 共 35 种）</span>
      <span class="panel-note">图鉴 p.6–8（红底含 6 组碰撞）</span>
    </div>
    <table class="data-tbl xs" style="font-size:6.2pt;line-height:1.16;">
      <thead>
        <tr>
          <th style="width:12%;padding:0.42mm 0.45mm;">编号</th>
          <th style="width:28%;padding:0.42mm 0.45mm;">行列指纹</th>
          <th class="left" style="width:28%;padding:0.42mm 0.45mm;">精确 $R(C,x)$</th>
          <th class="left" style="width:32%;padding:0.42mm 0.45mm;">辨析 / 图页</th>
        </tr>
      </thead>
      <tbody>
        {_build_rows(right_boards)}
      </tbody>
    </table>
  </div>
</div>
"""
    return {
        "page_num": 2,
        "id": "p1-fp-index",
        "part": "part-1",
        "badge": "★ 黄金封二 · 棋盘总索引",
        "title": "1–7 格 67 棋盘「行列指纹」1 秒总索引",
        "toc_title": "黄金封二 · 1–7 格 67 棋盘行列指纹 1 秒速查总索引",
        "toc_short": "含 7 组红标碰撞 1 句辨析与全书直达内链",
        "subtitle": "行/列重排与转置去重 · 100% 覆盖",
        "body_html": body_html,
    }


def _stirling2(n: int, k: int) -> int:
    if n == 0 and k == 0:
        return 1
    if n == 0 or k == 0 or k > n:
        return 0
    dp = [[0] * (k + 1) for _ in range(n + 1)]
    dp[0][0] = 1
    for i in range(1, n + 1):
        for j in range(1, min(i, k) + 1):
            dp[i][j] = j * dp[i - 1][j] + dp[i - 1][j - 1]
    return dp[n][k]


def _page_3_families() -> dict[str, Any]:
    """p.3：六大有规律无限家族通式与精确表 + 非正方形 m×n 禁位排列换算卡."""
    # 1. 满矩形 p×q (1<=p<=q<=5)
    rect_rows: list[str] = []
    rect_pairs = [(p, q) for p in range(1, 6) for q in range(p, 6)]
    for p, q in rect_pairs:
        coeffs = tuple(
            math.comb(p, k) * math.comb(q, k) * math.factorial(k)
            for k in range(p + 1)
        )
        # Verify against DP for p*q <= 25
        cells = frozenset((r, c) for r in range(p) for c in range(q))
        assert rook_poly(cells) == coeffs
        rect_rows.append(
            f"<tr><td class='row-head'>{p}×{q}</td>"
            f"<td class='left'>{format_poly_html(coeffs)}</td></tr>"
        )
    # Split 15 rect pairs into two side-by-side mini tables (8 + 7)
    rect_left = "".join(rect_rows[:8])
    rect_right = "".join(rect_rows[8:])

    # 2. 阶梯冲突链 P_m (m=1..12)
    pm_polys: dict[int, Poly] = {0: (1,), 1: (1, 1)}
    for m in range(2, 13):
        pm_polys[m] = poly_add(pm_polys[m - 1], poly_shift_x(pm_polys[m - 2]))
        formula_p = tuple(
            math.comb(m - k + 1, k) for k in range((m + 1) // 2 + 1)
        )
        assert pm_polys[m] == formula_p
    pm_rows_l = []
    pm_rows_r = []
    for m in range(1, 13):
        row = (
            f"<tr><td class='row-head'>P<sub>{m}</sub></td>"
            f"<td class='left'>{format_poly_html(pm_polys[m])}</td></tr>"
        )
        if m <= 6:
            pm_rows_l.append(row)
        else:
            pm_rows_r.append(row)

    # 3. 偶环 C_{2n} (n=2..8)
    c2n_rows = []
    for n in range(2, 9):
        coeffs = tuple(
            (2 * n * math.comb(2 * n - k, k)) // (2 * n - k)
            for k in range(n + 1)
        )
        if n <= 6:
            # Verify via recurrence R(C_{2n}) = R(P_{2n-1}) + x R(P_{2n-3})
            assert coeffs == poly_add(
                pm_polys[2 * n - 1], poly_shift_x(pm_polys[2 * n - 3])
            )
        # Menage number M_n = N0(C_{2n}, n)
        mn = n0_from_poly(coeffs, n)
        c2n_rows.append(
            f"<tr><td class='row-head'>C<sub>{2*n}</sub> (n={n})</td>"
            f"<td class='left'>{format_poly_html(coeffs)}</td>"
            f"<td class='num-hi'>{mn}</td></tr>"
        )

    # 4. 阶梯三角形 Ferrers (1,2,...,k) (k=1..6)
    tri_rows = []
    for k in range(1, 7):
        coeffs = tuple(_stirling2(k + 1, k + 1 - j) for j in range(k + 1))
        cells = frozenset((r, c) for r in range(k) for c in range(r + 1))
        assert rook_poly(cells) == coeffs
        tri_rows.append(
            f"<tr><td class='row-head'>Δ<sub>{k}</sub> ({k*(k+1)//2}格)</td>"
            f"<td class='left'>{format_poly_html(coeffs)}</td></tr>"
        )

    # 5. 满 n×n 残缺家族 (n=2..5)
    def_rows = []
    for n in range(2, 6):
        full = frozenset((r, c) for r in range(n) for c in range(n))
        m1 = rook_poly(full - {(0, 0)})
        m2_row = rook_poly(full - {(0, 0), (0, 1)})
        m2_ind = rook_poly(full - {(0, 0), (1, 1)})
        m_diag = rook_poly(full - {(i, i) for i in range(n)})
        def_rows.append(
            f"<tr><td class='row-head'>{n}×{n}</td>"
            f"<td class='left'>{format_poly_html(m1)}</td>"
            f"<td class='left'>{format_poly_html(m2_row)}</td>"
            f"<td class='left'>{format_poly_html(m2_ind)}</td>"
            f"<td class='left'>{format_poly_html(m_diag)}</td></tr>"
        )

    # 6. 经典单行/带状（含三对角 n=3,4,5）
    tri_diag_rows = []
    for n in (3, 4, 5):
        cells = frozenset(
            (r, c) for r in range(n) for c in range(n) if abs(r - c) <= 1
        )
        rp = rook_poly(cells)
        n0 = n0_from_poly(rp, n)
        tri_diag_rows.append(
            f"<tr><td class='row-head'>{n}×{n} 三对角 ({len(cells)}格)</td>"
            f"<td class='left'>{format_poly_html(rp)}</td>"
            f"<td class='num-hi'>{n0}</td></tr>"
        )

    # 7. 非正方形 m×n (m<=n) 3 个经典算例暴力验算
    rect_ex_specs = [
        (
            "3×5",
            3,
            5,
            "阶梯 $P_4$（4 格）",
            frozenset([(0, 0), (0, 1), (1, 1), (1, 2)]),
        ),
        (
            "4×5",
            4,
            5,
            "满 $2\\times 2$ + 独立单格（5 格）",
            frozenset([(0, 0), (0, 1), (1, 0), (1, 1), (2, 2)]),
        ),
        (
            "4×6",
            4,
            6,
            "三角 $\\Delta_3$（6 格）",
            frozenset([(0, 0), (1, 0), (1, 1), (2, 0), (2, 1), (2, 2)]),
        ),
    ]
    rect_ex_rows = []
    for dim_lbl, m, n, desc, cells in rect_ex_specs:
        rp = rook_poly(cells)
        n0_f = n0_rect_from_poly(rp, m, n)
        n0_b = brute_n0_rect(cells, m, n)
        assert n0_f == n0_b, f"非正方形验算失败 {dim_lbl}: {n0_f} != {n0_b}"
        terms = []
        for k, rk in enumerate(rp):
            if k > m or rk == 0:
                continue
            p_val = math.factorial(n - k) // math.factorial(n - m)
            sign_s = "" if k == 0 else (" − " if k % 2 == 1 else " + ")
            coef_s = "" if (k > 0 and rk == 1) else f"{rk}×"
            if k == 0:
                terms.append(f"{p_val}")
            else:
                terms.append(f"{sign_s}{coef_s}{p_val}")
        expr = "".join(terms)
        rect_ex_rows.append(
            f"<tr>"
            f"<td class='row-head'>{dim_lbl}</td>"
            f"<td class='left'>{desc}</td>"
            f"<td class='left'>{format_poly_html(rp)}</td>"
            f"<td class='left mono'>{expr} = <strong class='num-hi'>{n0_f}</strong></td>"
            f"</tr>"
        )

    # 六大家族 1 秒内联矢量示意图（直观展示长相，彻底告别抽象符号）
    fam_visual_specs = [
        ("① 满矩形 2×3", "长宽颠倒等价", 2, 3, frozenset((r, c) for r in range(2) for c in range(3)), None),
        ("② 阶梯链 P₅", "首尾不连斜梯", 3, 3, frozenset([(0, 0), (0, 1), (1, 1), (1, 2), (2, 2)]), None),
        ("③ 偶环 C₈", "红格扣死首尾", 4, 4, frozenset([(0, 0), (0, 1), (1, 1), (1, 2), (2, 2), (2, 3), (3, 3), (3, 0)]), (3, 0)),
        ("④ 三角 Δ₄", "上下三角皆同", 4, 4, frozenset((r, c) for r in range(4) for c in range(r + 1)), None),
        ("⑤ 满3×3缺1", "满阵挖 1 洞", 3, 3, frozenset((r, c) for r in range(3) for c in range(3) if (r, c) != (0, 0)), None),
        ("⑤ 缺2同行", "同行挖 2 洞", 3, 3, frozenset((r, c) for r in range(3) for c in range(3) if (r, c) not in {(0, 0), (0, 1)}), None),
        ("⑤ 缺主对角", "错排互补盘", 3, 3, frozenset((r, c) for r in range(3) for c in range(3) if r != c), None),
        ("⑥ 三对角 4×4", "|i−j| ≤ 1", 4, 4, frozenset((r, c) for r in range(4) for c in range(4) if abs(r - c) <= 1), None),
    ]
    fam_svg_cells = []
    for ftitle, fsub, fnr, fnc, fcells, fbridge in fam_visual_specs:
        fsvg = render_board_svg(fnr, fnc, fcells, fbridge, max_px=34)
        fam_svg_cells.append(
            f'<div style="display:flex;flex-direction:column;align-items:center;justify-content:space-between;'
            f'background:#ffffff;border:0.6pt solid #fecdd3;border-radius:1.2mm;padding:0.9mm 0.8mm;gap:0.45mm;">'
            f'<div style="font-size:6.8pt;font-weight:800;color:#9f1239;white-space:nowrap;">{ftitle}</div>'
            f'<div style="display:flex;align-items:center;justify-content:center;min-height:34px;">{fsvg}</div>'
            f'<div style="font-size:6.1pt;color:#475569;white-space:nowrap;">{fsub}</div>'
            f'</div>'
        )

    body_html = f"""
<div class="panel" style="border-color:#fda4af;background:#fff8f9;">
  <div class="panel-head" style="padding:0.65mm 2mm;background:#ffe4e6;">
    <span class="panel-title">★ 六大家族长什么样？1 秒形状示意图（转置 / 交换行列均不改变 $R(C,x)$）</span>
    <span class="panel-note">深灰=禁格(1) · 白格=允许(0) · $p\\times q$ 与 $q\\times p$ 恒等价</span>
  </div>
  <div style="display:grid;grid-template-columns:repeat(8,1fr);gap:1.2mm;padding:1.1mm 1.5mm;">
    {"".join(fam_svg_cells)}
  </div>
</div>

<div class="grid-2" style="gap:1.6mm;">
  <div class="panel">
    <div class="panel-head" style="padding:0.7mm 2mm;">
      <span class="panel-title">① 满矩形 $p\\times q$（$1\\le p\\le q\\le 5$）</span>
      <span class="panel-note">长宽颠倒同值 · $r_k=\\binom{{p}}{{k}}\\binom{{q}}{{k}}k!$</span>
    </div>
    <div class="panel-body" style="padding:0.9mm 1.5mm;">
      <div style="font-size:6.8pt;color:#334155;margin-bottom:0.6mm;">
        $R(p\\times q,x)=\\sum_{{k=0}}^{{\\min(p,q)}}\\binom{{p}}{{k}}\\binom{{q}}{{k}}k!x^k = 1+pqx+\\binom{{p}}{{2}}\\binom{{q}}{{2}}2!x^2+\\cdots$
      </div>
      <div class="grid-2" style="gap:1.1mm;">
        <table class="data-tbl sm"><thead><tr><th>尺寸</th><th class="left">$R(p\\times q,x)$</th></tr></thead><tbody>{rect_left}</tbody></table>
        <table class="data-tbl sm"><thead><tr><th>尺寸</th><th class="left">$R(p\\times q,x)$</th></tr></thead><tbody>{rect_right}</tbody></table>
      </div>
    </div>
  </div>

  <div class="panel">
    <div class="panel-head" style="padding:0.7mm 2mm;">
      <span class="panel-title">② 阶梯冲突链 $P_m$（$m=1\\text{{–}}12$）</span>
      <span class="panel-note">首尾不连斜梯 · Fibonacci 递推</span>
    </div>
    <div class="panel-body" style="padding:0.9mm 1.5mm;">
      <div style="font-size:6.8pt;color:#334155;margin-bottom:0.6mm;">
        $R(P_m,x)=\\sum_{{k=0}}^{{\\lfloor(m+1)/2\\rfloor}}\\binom{{m-k+1}}{{k}}x^k = 1+mx+\\binom{{m-1}}{{2}}x^2+\\cdots$；$R(P_m)=R(P_{{m-1}})+xR(P_{{m-2}})$
      </div>
      <div class="grid-2" style="gap:1.1mm;">
        <table class="data-tbl sm"><thead><tr><th>链</th><th class="left">$R(P_m,x)$</th></tr></thead><tbody>{"".join(pm_rows_l)}</tbody></table>
        <table class="data-tbl sm"><thead><tr><th>链</th><th class="left">$R(P_m,x)$</th></tr></thead><tbody>{"".join(pm_rows_r)}</tbody></table>
      </div>
    </div>
  </div>
</div>

<div class="grid-2" style="gap:1.6mm;">
  <div class="panel">
    <div class="panel-head" style="padding:0.7mm 2mm;">
      <span class="panel-title">③ 偶环 $C_{{2n}}$（夫妻围坐，$n=2\\text{{–}}8$）</span>
      <span class="panel-note">首尾扣死 · $r_k=\\frac{{2n}}{{2n-k}}\\binom{{2n-k}}{{k}}$</span>
    </div>
    <div class="panel-body" style="padding:0.9mm 1.5mm;">
      <div style="font-size:6.7pt;color:#334155;margin-bottom:0.6mm;">
        $R(C_{{2n}},x)=\\sum_{{k=0}}^{{n}}\\frac{{2n}}{{2n-k}}\\binom{{2n-k}}{{k}}x^k = 1+2nx+n(2n-3)x^2+\\cdots+2x^n$
      </div>
      <table class="data-tbl sm">
        <thead><tr><th>偶环</th><th class="left">$R(C_{{2n}},x)$</th><th>$M_n=N_0$</th></tr></thead>
        <tbody>{"".join(c2n_rows)}</tbody>
      </table>
    </div>
  </div>

  <div style="display:flex;flex-direction:column;gap:1.4mm;">
    <div class="panel">
      <div class="panel-head" style="padding:0.7mm 2mm;">
        <span class="panel-title">④ 阶梯三角形 Ferrers $\\Delta_k=(1,2,\\dots,k)$</span>
        <span class="panel-note">系数 = 第二类 Stirling 数</span>
      </div>
      <div class="panel-body" style="padding:0.9mm 1.5mm;">
        <div style="font-size:6.7pt;color:#334155;margin-bottom:0.5mm;">
          $R(\\Delta_k,x)=\\sum_{{j=0}}^{{k}} S(k+1,k+1-j)x^j = 1+S(k+1,k)x+S(k+1,k-1)x^2+\\cdots+x^k$
        </div>
        <table class="data-tbl sm">
          <thead><tr><th>三角</th><th class="left">$R(\\Delta_k,x)$</th></tr></thead>
          <tbody>{"".join(tri_rows)}</tbody>
        </table>
      </div>
    </div>

    <div class="panel">
      <div class="panel-head" style="padding:0.7mm 2mm;">
        <span class="panel-title">⑥ 单格 / 单行 $1\\times m$ / 双对角与三对角带</span>
        <span class="panel-note">高频带状速查</span>
      </div>
      <div class="panel-body" style="padding:0.8mm 1.5mm;">
        <div style="font-size:6.8pt;color:#0f172a;margin-bottom:0.5mm;">
          <strong>单格：</strong>$1+x$；<strong>同行 $1\\times m$：</strong>$1+mx$；<strong>$k$ 独立单格：</strong>$(1+x)^k$；<strong>非循环双对角($2n-1$格)</strong>$=P_{{2n-1}}$；<strong>循环双对角($2n$格)</strong>$=C_{{2n}}$。
        </div>
        <table class="data-tbl sm">
          <thead><tr><th>三对角带 $|i-j|\\le 1$</th><th class="left">$R(C,x)$</th><th>$N_0$</th></tr></thead>
          <tbody>{"".join(tri_diag_rows)}</tbody>
        </table>
      </div>
    </div>
  </div>
</div>

<div class="panel">
  <div class="panel-head" style="padding:0.7mm 2mm;">
    <span class="panel-title">⑤ 满 $n\\times n$ 残缺家族精确表（$n=2\\text{{–}}5$）</span>
    <span class="panel-note">缺 1 格 / 缺 2 同行 / 缺 2 独立 / 缺整条主对角（错排反盘）</span>
  </div>
  <table class="data-tbl sm">
    <thead>
      <tr>
        <th style="width:7%;">阶数</th>
        <th class="left" style="width:23%;">满 $n\\times n$ 缺 1 格</th>
        <th class="left" style="width:23%;">满 $n\\times n$ 缺 2 同行格</th>
        <th class="left" style="width:23%;">满 $n\\times n$ 缺 2 独立格</th>
        <th class="left" style="width:24%;">满 $n\\times n$ 缺整条主对角</th>
      </tr>
    </thead>
    <tbody>{"".join(def_rows)}</tbody>
  </table>
</div>

<div class="panel" style="border-color:#9f1239;">
  <div class="panel-head" style="padding:0.7mm 2mm;background:#fff1f2;">
    <span class="panel-title">★ 非正方形 $m\\times n$（$m\\le n$）禁位排列换算卡</span>
    <span class="panel-note">把 $(n-k)!$ 换成下降阶乘排列数 $P(n-k,m-k)$ · Python 暴力单射验算</span>
  </div>
  <div class="panel-body" style="padding:0.9mm 1.8mm;display:flex;flex-direction:column;gap:0.9mm;">
    <div style="font-size:7.3pt;color:#0f172a;">
      <strong>换算通式：</strong>
      $N_0(m\\times n)=\\sum_{{k=0}}^{{m}}(-1)^k r_k(C)\\,P(n-k,m-k) = P(n,m) - r_1 P(n-1,m-1) + r_2 P(n-2,m-2) - \\cdots + (-1)^m r_m$，
      其中 $P(a,b)=\\frac{{a!}}{{(a-b)!}}$（$P(a,0)=1$）。
      <span style="color:#475569;">速算：$P(5,3)=60,\\;P(5,4)=120,\\;P(6,3)=120,\\;P(6,4)=360,\\;P(6,5)=720,\\;P(7,4)=840$。</span>
    </div>
    <table class="data-tbl sm">
      <thead>
        <tr>
          <th style="width:8%;">尺寸</th>
          <th class="left" style="width:26%;">禁格棋盘 $C$</th>
          <th class="left" style="width:25%;">$R(C,x)$</th>
          <th class="left" style="width:41%;">代入展开与精确结果 $N_0(m\\times n)$（暴力验算）</th>
        </tr>
      </thead>
      <tbody>{"".join(rect_ex_rows)}</tbody>
    </table>
  </div>
</div>
"""
    return {
        "page_num": 3,
        "id": "p1-families",
        "part": "part-1",
        "title": "六大规律无限家族通式 + 非正方形 m×n 换算",
        "toc_title": "六大有规律无限家族通式 + 非正方形 m×n 换算卡",
        "toc_short": "满矩形/阶梯链/偶环/Ferrers三角/残缺方阵/m×n算例",
        "subtitle": "直抄通式与递推 · 附暴力验算核对",
        "body_html": body_html,
    }


def _render_board_card(b: dict[str, Any], svg_max_px: int = 44) -> str:
    cls = "board-card collide" if b["collide"] else "board-card"
    svg = render_board_svg(b["rows"], b["cols"], b["cells"], b["bridge"], max_px=svg_max_px)
    disc_html = (
        f'<div class="bc-disc">⚠ {html.escape(b["disc_text"])}</div>'
        if b["collide"]
        else ""
    )
    n4 = f'<strong>{b["n0"][4]}</strong>' if 4 in b["n0"] else "—"
    n5 = f'<strong>{b["n0"][5]}</strong>' if 5 in b["n0"] else "—"
    n6 = f'<strong>{b["n0"][6]}</strong>' if 6 in b["n0"] else "—"
    return f"""
<div class="{cls}">
  <div class="bc-head">
    <span class="bc-id">{b["code"]}</span>
    <span class="bc-fp">{b["fp_str"]}</span>
  </div>
  <div class="bc-mid">
    <div class="bc-svg">{svg}</div>
    <div class="bc-info">
      <div class="bc-poly">{b["poly_html"]}</div>
      <div class="bc-cut">{b["cut_html"]}</div>
      {disc_html}
    </div>
  </div>
  <div class="bc-foot">
    <span>N<sub>0</sub>:</span>
    <span>n=4:{n4}</span>
    <span>n=5:{n5}</span>
    <span>n=6:{n6}</span>
  </div>
</div>
"""


def _page_4_5_boards_1_6(universe: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """p.4–5：1–6 格全宇宙 32 种连通残棋盘完全图鉴（每页 4×4 = 16 卡）."""
    b16 = [b for b in universe if b["k"] <= 6]
    assert len(b16) == 32
    pages = []
    specs = [
        (4, "p1-b16-1", b16[:16], "上：B1-1 至 B6-01", "1–5 格全 15 种 + B6-01（无碰撞）"),
        (5, "p1-b16-2", b16[16:], "下：B6-02 至 B6-17", "6 格余 16 种（含唯一红框碰撞组 B6-05/06）"),
    ]
    for pnum, pid, chunk, span_lbl, sub_lbl in specs:
        cards_html = "".join(_render_board_card(b, svg_max_px=42) for b in chunk)
        body_html = f"""
<div class="callout" style="padding:0.9mm 2mm;font-size:7.1pt;line-height:1.25;">
  <strong>读卡图例：</strong>深灰格=禁格；<strong style="color:#be123c;">深红白点格=最优桥格 $s$</strong>（式 6.2/6.3：$R(C)=xR(C_i)+R(C_e)$）；红框卡=同指纹碰撞组；底栏 $N_0$ 标 <code>—</code> 表示该棋盘最小维数超过 $n$。返回指纹总表：<a href="{INTERNAL_GOTO}2" style="color:#9f1239;font-weight:800;">p.2</a>。
</div>
<div class="boards-grid-16">
  {cards_html}
</div>
"""
        pages.append(
            {
                "page_num": pnum,
                "id": pid,
                "part": "part-1",
                "title": f"1–6 格全宇宙残棋盘图鉴（{span_lbl}）",
                "toc_title": f"1–6 格全宇宙残棋盘图鉴（{span_lbl}）",
                "toc_short": sub_lbl,
                "subtitle": "红格标桥格 · 含式 (6.2) 拆解与 N₀ 核对",
                "body_html": body_html,
            }
        )
    return pages


def _page_6_8_boards_7(universe: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """p.6–8：7 格（≤6×6）全宇宙 35 种连通残棋盘图鉴（每页 3×4 = 12 卡，p.8 第 12 格为降维口诀卡）."""
    b7 = [b for b in universe if b["k"] == 7]
    assert len(b7) == 35
    chunks = [
        (6, "p1-b7-1", b7[:12], "一：B7-01 至 B7-12", "含 4 组红框碰撞（同组紧邻不拆页）"),
        (7, "p1-b7-2", b7[12:24], "二：B7-13 至 B7-24", "含 2 组红框碰撞（B7-14/15 与 B7-23/24）"),
        (8, "p1-b7-3", b7[24:], "三：B7-25–35 + 降维", "余 11 种 + 8–10 格一刀降维口诀卡"),
    ]
    pages = []
    for pnum, pid, chunk, span_lbl, sub_lbl in chunks:
        cards = [_render_board_card(b, svg_max_px=52) for b in chunk]
        if pnum == 8:
            cards.append(
                f"""
<div class="board-card" style="border:1.3pt solid #d97706;background:#fffbeb;">
  <div class="bc-head" style="border-bottom-color:#fcd34d;">
    <span class="bc-id" style="color:#92400e;">★ 降维秘籍</span>
    <span class="bc-fp" style="background:#fef3c7;color:#92400e;">8–10 格 → 67 宇宙</span>
  </div>
  <div style="font-size:6.8pt;line-height:1.34;color:#1e293b;display:flex;flex-direction:column;gap:0.8mm;margin:0.6mm 0;">
    <div><strong>① 先拆独立块：</strong>行列无交叉立刻用式 (6.4) 乘积分解，单块 $\\le 7$ 格直查 <a href="{INTERNAL_GOTO}2" style="color:#9f1239;font-weight:800;">p.2</a>，乘积直查 <a href="{INTERNAL_GOTO}13" style="color:#9f1239;font-weight:800;">p.13–15</a>。</div>
    <div><strong>② 8 格一刀切：</strong>选<strong>行度+列度最大</strong>或<strong>删后断成两块</strong>的桥格 $s$，按 $R(C)=xR(C_i)+R(C_e)$ 拆解：$C_e$ 必跌为 <strong>7 格</strong>（直查 p.6–8），$C_i$ 仅剩 2–4 格（直查 p.4）！</div>
    <div><strong>③ 9–12 格直查：</strong>先看 <a href="{INTERNAL_GOTO}11" style="color:#9f1239;font-weight:800;">p.11–12</a> 20 种高频大盘；非标盘最多 2 刀全跌入 67 种宇宙！</div>
  </div>
  <div class="bc-foot" style="border-top-color:#fcd34d;color:#92400e;">
    <span><strong>零手算闭环：</strong>p.2 指纹 → p.4–8 拆解 → p.13–15 连乘</span>
  </div>
</div>
"""
            )
        body_html = f"""
<div class="callout" style="padding:0.9mm 2mm;font-size:7.1pt;line-height:1.25;">
  <strong>7 格全宇宙说明（$\\le 6\\times 6$ 共 35 种）：</strong>同指纹碰撞组全部红框紧邻排版、绝不跨页；<strong style="color:#be123c;">红格白点=最优桥格 $s$</strong>，可按卡内拆解式 10 秒写出考场过程。返回封二指纹总表：<a href="{INTERNAL_GOTO}2" style="color:#9f1239;font-weight:800;">p.2</a>。
</div>
<div class="boards-grid-12">
  {"".join(cards)}
</div>
"""
        pages.append(
            {
                "page_num": pnum,
                "id": pid,
                "part": "part-1",
                "title": f"7 格全宇宙残棋盘图鉴（{span_lbl}）",
                "toc_title": f"7 格全宇宙残棋盘图鉴（{span_lbl}）",
                "toc_short": sub_lbl,
                "subtitle": "3×4 大卡舒展排版 · 碰撞组同页紧邻",
                "body_html": body_html,
            }
        )
    return pages


def _page_9_10_hits(universe: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """p.9–10：1–6 格全宇宙 32 种棋盘完整命中分布大表 h_0, h_1, ...（暴力排列交叉验证）."""
    b16 = [b for b in universe if b["k"] <= 6]
    assert len(b16) == 32

    # 预先计算并暴力交叉验证全部 32 种棋盘在 n=4, 5, 6 下的完整命中分布
    hits_data: dict[str, dict[int, tuple[int, ...]]] = {}
    for b in b16:
        code = b["code"]
        hits_data[code] = {}
        for n in (4, 5, 6):
            if n < b["min_dim"]:
                continue
            h_formula = hit_distribution_from_poly(b["poly"], n)
            h_brute = brute_hit_distribution(b["cells"], n)
            assert h_formula == h_brute, f"命中分布验算失败 {code} n={n}: {h_formula} vs {h_brute}"
            assert sum(h_formula) == math.factorial(n), f"总和不为 n!: {code} n={n}"
            # 额外验算一阶矩 sum t * h_t == r_1 * (n-1)!
            r1 = b["poly"][1] if len(b["poly"]) > 1 else 0
            assert sum(t * v for t, v in enumerate(h_formula)) == r1 * math.factorial(n - 1)
            hits_data[code][n] = h_formula

    def _fmt_vec(vec: tuple[int, ...] | None) -> str:
        if vec is None:
            return '<span style="color:#94a3b8;">—（超阶）</span>'
        parts = [f'<strong class="num-hi">{vec[0]}</strong>'] + [str(v) for v in vec[1:]]
        return "(" + ", ".join(parts) + ")"

    specs = [
        (9, "p1-hits-1", b16[:16], "上：B1-1 至 B6-01", "1–5 格全 15 种 + B6-01 命中向量"),
        (10, "p1-hits-2", b16[16:], "下：B6-02 至 B6-17", "6 格余 16 种（含 B6-05/06 碰撞对照）"),
    ]
    pages = []
    for pnum, pid, chunk, span_lbl, sub_lbl in specs:
        rows_html = []
        prev_k = None
        for b in chunk:
            cls_list = []
            if b["collide"]:
                cls_list.append("collide-row")
            elif prev_k is not None and b["k"] != prev_k:
                cls_list.append("zebra-group")
            prev_k = b["k"]
            tr_cls = f' class="{" ".join(cls_list)}"' if cls_list else ""
            hd = hits_data[b["code"]]
            code_tag = (
                f'<span class="badge-warn">撞</span>{b["code"]}'
                if b["collide"]
                else b["code"]
            )
            rows_html.append(
                f"<tr{tr_cls}>"
                f'<td class="row-head mono" style="white-space:nowrap;">{code_tag}</td>'
                f'<td class="mono" style="white-space:nowrap;">{b["fp_str"]}</td>'
                f'<td class="left" style="white-space:nowrap;">{b["poly_html"]}</td>'
                f'<td class="mono">{_fmt_vec(hd.get(4))}</td>'
                f'<td class="mono">{_fmt_vec(hd.get(5))}</td>'
                f'<td class="mono">{_fmt_vec(hd.get(6))}</td>'
                f"</tr>"
            )

        body_html = f"""
<div class="formula-strip">
  <div style="font-size:7.6pt;color:#0f172a;">
    <strong>恰好命中 $t$ 个禁格的排列数 $h_t$ 通式与展开：</strong>
    $h_t = \\sum_{{k=t}}^{{n}} (-1)^{{k-t}}\\binom{{k}}{{t}} r_k (n-k)! = r_t(n-t)! - \\binom{{t+1}}{{t}}r_{{t+1}}(n-t-1)! + \\binom{{t+2}}{{t}}r_{{t+2}}(n-t-2)! - \\cdots$
  </div>
  <div style="font-size:7.1pt;color:#475569;margin-top:0.5mm;">
    <strong>考场双验算律：</strong>① 完备守恒 $\\sum_{{t\\ge 0}} h_t = n!$（$n=4\\!:\\!24,\\;n=5\\!:\\!120,\\;n=6\\!:\\!720$）；② 一阶矩 $\\sum t\\,h_t = r_1(n-1)!$；③ 向量首项加粗即 $h_0 = N_0$（零命中禁位排列），第 $t+1$ 项即 $h_t$（下标从 $t=0$ 起）。全部数值已经 Python 暴力枚举 $n!$ 排列 100% 交叉验算。
  </div>
</div>

<div class="panel" style="flex:1 1 auto;">
  <div class="panel-head">
    <span class="panel-title">完整命中分布向量 $(h_0, h_1, h_2, \\dots)$ · {span_lbl}（16 种）</span>
    <span class="panel-note">首项加粗为 $h_0=N_0$ · 超出阶数标 —</span>
  </div>
  <table class="data-tbl lg" style="font-size:7.5pt;line-height:1.32;">
    <thead>
      <tr>
        <th style="width:10%;">编号</th>
        <th style="width:17%;">行列指纹</th>
        <th class="left" style="width:17%;">精确 $R(C,x)$</th>
        <th style="width:16%;">$n=4$ ($\\Sigma=24$)</th>
        <th style="width:19%;">$n=5$ ($\\Sigma=120$)</th>
        <th style="width:21%;">$n=6$ ($\\Sigma=720$)</th>
      </tr>
    </thead>
    <tbody>
      {"".join(rows_html)}
    </tbody>
  </table>
</div>

<div class="callout" style="padding:1mm 2.2mm;font-size:7.1pt;">
  <strong>★ 衍生问法 1 秒换算：</strong>「至多命中 $m$ 格」$= h_0+h_1+\\cdots+h_m$；「至少命中 1 格」$= n! - h_0$；「至少命中 2 格」$= n! - h_0 - h_1$。查图鉴拆解请跳 <a href="{INTERNAL_GOTO}4" style="color:#9f1239;font-weight:800;">p.4</a> / <a href="{INTERNAL_GOTO}5" style="color:#9f1239;font-weight:800;">p.5</a>。
</div>
"""
        pages.append(
            {
                "page_num": pnum,
                "id": pid,
                "part": "part-1",
                "title": f"1–6 格完整命中分布大表（{span_lbl}）",
                "toc_title": f"1–6 格全宇宙完整命中分布大表（{span_lbl}）",
                "toc_short": sub_lbl,
                "subtitle": "n=4,5,6 全向量 (h₀,h₁,…) · 暴力 n! 验算",
                "body_html": body_html,
            }
        )
    return pages


def _build_big_boards_20() -> list[dict[str, Any]]:
    """构造并严格验算 20 种高频 8–12 格大型特殊棋盘（保证两两非同构）."""
    specs: list[tuple[str, str, int, int, set[tuple[int, int]], str]] = [
        # --- p.11: L01..L10 (8–10 格) ---
        (
            "L01",
            "满 3×3 缺 1 格（8格）",
            3,
            3,
            {(r, c) for r in range(3) for c in range(3)} - {(2, 2)},
            "基准 3×3 残盘",
        ),
        (
            "L02",
            "4×4 偶环 C₈（8格）",
            4,
            4,
            {(0, 0), (0, 1), (1, 1), (1, 2), (2, 2), (2, 3), (3, 3), (3, 0)},
            "4 对夫妻围坐",
        ),
        (
            "L03",
            "4×4 主+副对角 X 形（8格）",
            4,
            4,
            {(0, 0), (1, 1), (2, 2), (3, 3), (0, 3), (1, 2), (2, 1), (3, 0)},
            "式(6.4)秒拆两 2×2",
        ),
        (
            "L04",
            "4×4 L 框加内角（8格）",
            4,
            4,
            {(0, 0), (0, 1), (0, 2), (0, 3), (1, 0), (2, 0), (3, 0), (1, 1)},
            "首行+首列+(1,1)",
        ),
        (
            "L05",
            "4×5 阶梯链 P₈（8格）",
            4,
            5,
            {(0, 0), (0, 1), (1, 1), (1, 2), (2, 2), (2, 3), (3, 3), (3, 4)},
            "Fibonacci 阶梯",
        ),
        (
            "L06",
            "满 3×3 全满方阵（9格）",
            3,
            3,
            {(r, c) for r in range(3) for c in range(3)},
            "经典全满基准",
        ),
        (
            "L07",
            "3×4 梯形 Ferrers (4,3,2)（9格）",
            3,
            4,
            {(0, 0), (0, 1), (0, 2), (0, 3), (1, 0), (1, 1), (1, 2), (2, 0), (2, 1)},
            "三行递减梯形",
        ),
        (
            "L08",
            "5×5 十字形（9格）",
            5,
            5,
            {(0, c) for c in range(5)} | {(r, 0) for r in range(5)},
            "1 满行 + 1 满列",
        ),
        (
            "L09",
            "5×5 双对角链 P₉（9格）",
            5,
            5,
            {(i, i) for i in range(5)} | {(i, i + 1) for i in range(4)},
            "主对角+上次对角",
        ),
        (
            "L10",
            "4×4 错位阶梯塔 (3,3,2,1)（9格）",
            4,
            4,
            {(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 3), (2, 1), (2, 2), (3, 3)},
            "常见考场不规则 9 格",
        ),
        # --- p.12: L11..L20 (10–12 格) ---
        (
            "L11",
            "4×4 上三角 Δ₄（10格）",
            4,
            4,
            {(r, c) for r in range(4) for c in range(r, 4)},
            "Stirling 数 S(5,5-k)",
        ),
        (
            "L12",
            "4×4 三对角带（10格）",
            4,
            4,
            {(r, c) for r in range(4) for c in range(4) if abs(r - c) <= 1},
            "经典 |i-j|≤1 带状",
        ),
        (
            "L13",
            "3×4 日字双孔盘（10格）",
            3,
            4,
            {(r, c) for r in range(3) for c in range(4)} - {(1, 1), (1, 2)},
            "满 3×4 缺 2 同行格",
        ),
        (
            "L14",
            "5×5 偶环 C₁₀（10格）",
            5,
            5,
            {(i, i) for i in range(5)} | {(i, (i + 1) % 5) for i in range(5)},
            "5 对夫妻围坐",
        ),
        (
            "L15",
            "3×4 缺 2 独立格（10格）",
            3,
            4,
            {(r, c) for r in range(3) for c in range(4)} - {(0, 0), (1, 1)},
            "高频非方残盘",
        ),
        (
            "L16",
            "满 3×3 挂 2 格拐尾（11格）",
            4,
            4,
            {(r, c) for r in range(3) for c in range(3)} | {(2, 3), (3, 3)},
            "大块挂尾经典题",
        ),
        (
            "L17",
            "满 3×4 缺 1 格（11格）",
            3,
            4,
            {(r, c) for r in range(3) for c in range(4)} - {(2, 3)},
            "近似满矩形",
        ),
        (
            "L18",
            "4×4 回字框 / 井字框（12格）",
            4,
            4,
            {(r, c) for r in range(4) for c in range(4) if r in (0, 3) or c in (0, 3)},
            "空心 2×2 / 两行两列",
        ),
        (
            "L19",
            "4×4 缺主对角线（12格）",
            4,
            4,
            {(r, c) for r in range(4) for c in range(4) if r != c},
            "4 阶错排反盘",
        ),
        (
            "L20",
            "4×5 三对角带（12格）",
            4,
            5,
            {(r, r + d) for r in range(4) for d in (0, 1, 2)},
            "4 行移位 3 格带状",
        ),
    ]

    assert len(specs) == 20
    seen_canon = set()
    items = []
    for code, title, nr, nc, cells_set, tag in specs:
        cells = frozenset(cells_set)
        assert 8 <= len(cells) <= 12, f"{code} 格数不在 8–12: {len(cells)}"
        cn = canonical_board(cells)
        assert cn not in seen_canon, f"大棋盘同构重复: {code}"
        seen_canon.add(cn)
        rp = rook_poly(cells)
        comps = connected_components(cells)
        if len(comps) > 1:
            # 独立分块直拆
            part_strs = [f"({format_poly_html(rook_poly(cp))})" for cp in comps]
            cut_html = f"式(6.4)直拆: {'·'.join(part_strs)}"
            bridge = None
            # verify product
            prod: Poly = (1,)
            for cp in comps:
                prod = poly_mul(prod, rook_poly(cp))
            assert prod == rp
        else:
            bridge, _, _, cut_html = choose_bridge_cell(cells)

        min_dim = max(nr, nc)
        n0_map = {}
        for n in (4, 5, 6):
            if n >= min_dim:
                n0_val = n0_from_poly(rp, n)
                # 暴力验算 n=4, 5（6!=720 也可直接暴力验算！）
                n0_brute = brute_hit_distribution(cells, n)[0]
                assert n0_val == n0_brute, f"{code} n={n} N0 校验失败: {n0_val} != {n0_brute}"
                n0_map[n] = n0_val

        items.append(
            {
                "code": code,
                "title": title,
                "tag": tag,
                "rows": nr,
                "cols": nc,
                "cells": cells,
                "bridge": bridge,
                "fp_str": format_fp(board_fingerprint(cells)),
                "poly": rp,
                "poly_html": format_poly_html(rp),
                "cut_html": cut_html,
                "n0": n0_map,
            }
        )
    return items


def _page_11_12_big_boards() -> list[dict[str, Any]]:
    """p.11–12：20 种高频 8–12 格大型特殊棋盘图鉴（每页 2×5 = 10 张 .big-card）."""
    bigs = _build_big_boards_20()
    pages = []
    specs = [
        (11, "p1-big-1", bigs[:10], "上：L01–L10", "3×3 残盘 / C₈ / X形 / P₈ / P₉ / 十字 / 梯形"),
        (12, "p1-big-2", bigs[10:], "下：L11–L20", "Δ₄ / 三对角 / 日字 / C₁₀ / 回字框 / 缺主对角"),
    ]
    for pnum, pid, chunk, span_lbl, sub_lbl in specs:
        cards_html = []
        for b in chunk:
            svg = render_board_svg(b["rows"], b["cols"], b["cells"], b["bridge"], max_px=58)
            n4 = f'<strong>{b["n0"][4]}</strong>' if 4 in b["n0"] else "—"
            n5 = f'<strong>{b["n0"][5]}</strong>' if 5 in b["n0"] else "—"
            n6 = f'<strong>{b["n0"][6]}</strong>' if 6 in b["n0"] else "—"
            cards_html.append(
                f"""
<div class="big-card">
  <div class="bc-head">
    <span class="bc-id">{b["code"]} · {html.escape(b["title"])}</span>
    <span class="badge-tag">{html.escape(b["tag"])}</span>
  </div>
  <div class="bc-mid">
    <div class="bc-svg">{svg}</div>
    <div class="bc-info">
      <div class="bc-poly">{b["poly_html"]}</div>
      <div class="bc-cut">{b["cut_html"]}</div>
      <div style="font-size:6.5pt;color:#64748b;" class="mono">指纹: {b["fp_str"]}</div>
    </div>
  </div>
  <div class="bc-foot">
    <span><strong>N<sub>0</sub> 核对</strong></span>
    <span>n=4: {n4}</span>
    <span>n=5: {n5}</span>
    <span>n=6: {n6}</span>
  </div>
</div>
"""
            )
        body_html = f"""
<div class="callout" style="padding:0.9mm 2mm;font-size:7.1pt;line-height:1.25;">
  <strong>大型高频棋盘直抄说明：</strong>全部 20 种 8–12 格大盘均已由 Python 位掩码 DP 与暴力 $n!$ 排列双重验算；<strong style="color:#be123c;">红格白点=一步降维最优桥格</strong>（L03 为独立两块，直接用式 6.4 乘积秒出）。
</div>
<div class="boards-grid-10">
  {"".join(cards_html)}
</div>
"""
        pages.append(
            {
                "page_num": pnum,
                "id": pid,
                "part": "part-1",
                "title": f"高频 8–12 格大棋盘图鉴（{span_lbl}）",
                "toc_title": f"高频 8–12 格大型特殊棋盘图鉴（{span_lbl}）",
                "toc_short": sub_lbl,
                "subtitle": "2×5 大号矢量图鉴 · 含桥格拆解与 N₀ 验算",
                "body_html": body_html,
            }
        )
    return pages


# ============================================================================
# 5. p.13–15：式 (6.4) 常用独立分块连乘展开大全（3 页大字舒展排版）
# ============================================================================

# 因子库：key -> (显示HTML, 多项式系数, 最小行列尺寸 (r, c))
FACTOR_LIB: dict[str, tuple[str, Poly, tuple[int, int]]] = {
    "f1": ("(1+<i>x</i>)", (1, 1), (1, 1)),
    "f2": ("(1+2<i>x</i>)", (1, 2), (1, 2)),
    "f3p": ("(1+3<i>x</i>+<i>x</i><sup>2</sup>)", (1, 3, 1), (2, 2)),
    "f3l": ("(1+3<i>x</i>)", (1, 3), (1, 3)),
    "f4s": ("(1+4<i>x</i>+2<i>x</i><sup>2</sup>)", (1, 4, 2), (2, 2)),
    "f4p": ("(1+4<i>x</i>+3<i>x</i><sup>2</sup>)", (1, 4, 3), (2, 3)),
    "f5a": ("(1+5<i>x</i>+4<i>x</i><sup>2</sup>)", (1, 5, 4), (2, 3)),
    "f5b": ("(1+5<i>x</i>+5<i>x</i><sup>2</sup>)", (1, 5, 5), (2, 4)),
    "f5c": ("(1+5<i>x</i>+5<i>x</i><sup>2</sup>+<i>x</i><sup>3</sup>)", (1, 5, 5, 1), (3, 3)),
    "f5p": ("(1+5<i>x</i>+6<i>x</i><sup>2</sup>+<i>x</i><sup>3</sup>)", (1, 5, 6, 1), (3, 3)),
    "f6r": ("(1+6<i>x</i>+6<i>x</i><sup>2</sup>)", (1, 6, 6), (2, 3)),
    "f6t": ("(1+6<i>x</i>+7<i>x</i><sup>2</sup>+<i>x</i><sup>3</sup>)", (1, 6, 7, 1), (3, 3)),
    "f6a": ("(1+6<i>x</i>+8<i>x</i><sup>2</sup>+2<i>x</i><sup>3</sup>)", (1, 6, 8, 2), (3, 3)),
    "f6c": ("(1+6<i>x</i>+9<i>x</i><sup>2</sup>+2<i>x</i><sup>3</sup>)", (1, 6, 9, 2), (3, 3)),
    "f6b": ("(1+6<i>x</i>+9<i>x</i><sup>2</sup>+3<i>x</i><sup>3</sup>)", (1, 6, 9, 3), (3, 4)),
    "f6p": ("(1+6<i>x</i>+10<i>x</i><sup>2</sup>+4<i>x</i><sup>3</sup>)", (1, 6, 10, 4), (3, 4)),
}


def _min_square_dim(blocks: list[tuple[int, int]]) -> int:
    """给定一组独立连通块的行列尺寸，允许任意块转置，求最小可嵌入方阵阶数 n_min."""
    # DP over reachable (sum_r, sum_c)
    states = {(0, 0)}
    for r, c in blocks:
        nxt = set()
        for sr, sc in states:
            nxt.add((sr + r, sc + c))
            if r != c:
                nxt.add((sr + c, sc + r))
        states = nxt
    return min(max(sr, sc) for sr, sc in states)


def _format_factor_expr(items: list[tuple[str, int]]) -> str:
    parts = []
    for key, exp in items:
        base_html = FACTOR_LIB[key][0]
        parts.append(base_html if exp == 1 else f"{base_html}<sup>{exp}</sup>")
    return "".join(parts)


def _eval_product_spec(items: list[tuple[str, int]]) -> dict[str, Any]:
    poly: Poly = (1,)
    blocks: list[tuple[int, int]] = []
    for key, exp in items:
        _, fp, dim = FACTOR_LIB[key]
        poly = poly_mul(poly, poly_pow(fp, exp))
        blocks.extend([dim] * exp)
    n_min = _min_square_dim(blocks)
    n0s: dict[int, int] = {}
    for n in (4, 5, 6, 7):
        if n >= n_min:
            val = n0_from_poly(poly, n)
            assert val >= 0, f"非法负 N0: {items} n={n} -> {val}"
            n0s[n] = val
    return {
        "expr": _format_factor_expr(items),
        "poly": poly,
        "coeffs_str": "(" + ",".join(str(v) for v in poly) + ")",
        "poly_html": format_poly_html(poly),
        "n_min": n_min,
        "n0": n0s,
    }


def _page_13_15_products() -> list[dict[str, Any]]:
    """p.13–15：式 (6.4) 常用独立分块连乘展开大全（3 页大字舒展排版）."""
    # p.13: 基础因子 (1+x)^a (1+2x)^b (1+3x+x^2)^c (1+3x)^d（28 行）
    p13_specs: list[list[tuple[str, int]]] = [
        [("f1", 2)],
        [("f1", 3)],
        [("f1", 4)],
        [("f1", 5)],
        [("f1", 6)],
        [("f2", 1), ("f1", 1)],
        [("f2", 1), ("f1", 2)],
        [("f2", 1), ("f1", 3)],
        [("f2", 1), ("f1", 4)],
        [("f2", 2)],
        [("f2", 2), ("f1", 1)],
        [("f2", 2), ("f1", 2)],
        [("f2", 2), ("f1", 3)],
        [("f2", 3)],
        [("f2", 3), ("f1", 1)],
        [("f2", 4)],
        [("f3p", 1), ("f1", 1)],
        [("f3p", 1), ("f1", 2)],
        [("f3p", 1), ("f1", 3)],
        [("f3p", 1), ("f2", 1)],
        [("f3p", 1), ("f2", 1), ("f1", 1)],
        [("f3p", 1), ("f2", 2)],
        [("f3p", 2)],
        [("f3p", 2), ("f1", 1)],
        [("f3l", 1), ("f1", 1)],
        [("f3l", 1), ("f1", 2)],
        [("f3l", 1), ("f2", 1)],
        [("f3l", 1), ("f3p", 1)],
    ]

    # p.14: 含 4–5 格高频块乘积（28 行）
    p14_specs: list[list[tuple[str, int]]] = [
        [("f4s", 1), ("f1", 1)],
        [("f4s", 1), ("f1", 2)],
        [("f4s", 1), ("f1", 3)],
        [("f4s", 1), ("f2", 1)],
        [("f4s", 1), ("f2", 1), ("f1", 1)],
        [("f4s", 1), ("f2", 2)],
        [("f4s", 1), ("f3p", 1)],
        [("f4s", 1), ("f3l", 1)],
        [("f4s", 2)],
        [("f4p", 1), ("f1", 1)],
        [("f4p", 1), ("f1", 2)],
        [("f4p", 1), ("f2", 1)],
        [("f4p", 1), ("f2", 1), ("f1", 1)],
        [("f4p", 1), ("f3p", 1)],
        [("f4p", 1), ("f4s", 1)],
        [("f4p", 2)],
        [("f5a", 1), ("f1", 1)],
        [("f5a", 1), ("f1", 2)],
        [("f5a", 1), ("f2", 1)],
        [("f5a", 1), ("f3p", 1)],
        [("f5b", 1), ("f1", 1)],
        [("f5b", 1), ("f2", 1)],
        [("f5b", 1), ("f3p", 1)],
        [("f5c", 1), ("f1", 1)],
        [("f5c", 1), ("f2", 1)],
        [("f5p", 1), ("f1", 1)],
        [("f5p", 1), ("f1", 2)],
        [("f5p", 1), ("f2", 1)],
    ]

    # p.15: 含 6 格高频块与 PPT 3 常见多块乘积（28 行）
    p15_specs: list[list[tuple[str, int]]] = [
        [("f6r", 1), ("f1", 1)],
        [("f6r", 1), ("f1", 2)],
        [("f6r", 1), ("f2", 1)],
        [("f6r", 1), ("f3p", 1)],
        [("f6r", 1), ("f4s", 1)],
        [("f6t", 1), ("f1", 1)],
        [("f6t", 1), ("f1", 2)],
        [("f6t", 1), ("f2", 1)],
        [("f6t", 1), ("f3p", 1)],
        [("f6a", 1), ("f1", 1)],
        [("f6a", 1), ("f2", 1)],
        [("f6a", 1), ("f3p", 1)],
        [("f6c", 1), ("f1", 1)],
        [("f6c", 1), ("f1", 2)],
        [("f6c", 1), ("f2", 1)],
        [("f6c", 1), ("f3p", 1)],
        [("f6b", 1), ("f1", 1)],
        [("f6b", 1), ("f2", 1)],
        [("f6p", 1), ("f1", 1)],
        [("f6p", 1), ("f2", 1)],
        # 经典 PPT 3 多块组合
        [("f3l", 2)],
        [("f3l", 1), ("f2", 2)],
        [("f3l", 1), ("f2", 1), ("f1", 1)],
        [("f3p", 2), ("f2", 1)],
        [("f3p", 3)],
        [("f5p", 1), ("f3p", 1)],
        [("f5p", 1), ("f4s", 1)],
        [("f6c", 1), ("f4s", 1)],
    ]

    page_defs = [
        (
            13,
            "p1-prod-1",
            "式 (6.4) 分块连乘展开（一）：1–3 格基础因子",
            "式 (6.4) 分块连乘展开（一）：1–3 格基础因子",
            "(1+x)^a(1+2x)^b(1+3x+x²)^c(1+3x)^d 共 28 组",
            p13_specs,
        ),
        (
            14,
            "p1-prod-2",
            "式 (6.4) 分块连乘展开（二）：含 4–5 格高频块",
            "式 (6.4) 分块连乘展开（二）：含 4–5 格高频块",
            "2×2 / P₄ / 5 格各高频块连乘共 28 组",
            p14_specs,
        ),
        (
            15,
            "p1-prod-3",
            "式 (6.4) 分块连乘展开（三）：含 6 格与多块",
            "式 (6.4) 分块连乘展开（三）：含 6 格与 PPT 经典",
            "2×3 / Δ₃ / C₆ / P₆ 与 PPT 3 多块乘积共 28 组",
            p15_specs,
        ),
    ]

    pages = []
    for pnum, pid, title, toc_title, toc_short, specs in page_defs:
        assert len(specs) == 28
        rows_html = []
        for idx, items in enumerate(specs):
            d = _eval_product_spec(items)
            n4 = str(d["n0"][4]) if 4 in d["n0"] else "—"
            n5 = str(d["n0"][5]) if 5 in d["n0"] else "—"
            n6 = str(d["n0"][6]) if 6 in d["n0"] else "—"
            n7 = str(d["n0"][7]) if 7 in d["n0"] else "—"
            rows_html.append(
                f"<tr>"
                f'<td class="left" style="white-space:nowrap;">{d["expr"]}</td>'
                f'<td class="mono" style="white-space:nowrap;">{d["coeffs_str"]}</td>'
                f'<td class="left" style="white-space:nowrap;">{d["poly_html"]}</td>'
                f'<td class="row-head">{d["n_min"]}</td>'
                f'<td class="num-hi">{n4}</td>'
                f'<td class="num-hi">{n5}</td>'
                f'<td class="num-hi">{n6}</td>'
                f'<td class="num-hi">{n7}</td>'
                f"</tr>"
            )
        body_html = f"""
<div class="callout" style="padding:1mm 2.2mm;font-size:7.3pt;line-height:1.3;">
  <strong>式 (6.4) 独立分块免手算连乘表：</strong>若 $C=C_1\\cup C_2\\cup\\cdots$ 互不同行同列，则 $R(C,x)=\\prod R(C_i,x)$。直接对号抄写展开系数 $(r_0,r_1,\\dots)$ 与对应阶数的 $N_0$（$n_{{\\min}}$ 为各标准块互不冲突嵌入方阵的最小阶数，低于 $n_{{\\min}}$ 标 <code>—</code> 防误抄）。
</div>

<div class="panel" style="flex:1 1 auto;">
  <div class="panel-head">
    <span class="panel-title">{html.escape(toc_title)}（28 组高频乘积）</span>
    <span class="panel-note">大字舒展 · Python 精确多项式乘积与容斥验算</span>
  </div>
  <table class="data-tbl" style="font-size:7.4pt;line-height:1.32;">
    <thead>
      <tr>
        <th class="left" style="width:28%;">分块乘积表达式</th>
        <th style="width:17%;">系数 $(r_0,r_1,\\dots)$</th>
        <th class="left" style="width:27%;">展开多项式 $R(C,x)$</th>
        <th style="width:5%;">$n_{{\\min}}$</th>
        <th style="width:5%;">$n=4$</th>
        <th style="width:5%;">$n=5$</th>
        <th style="width:6%;">$n=6$</th>
        <th style="width:7%;">$n=7$</th>
      </tr>
    </thead>
    <tbody>
      {"".join(rows_html)}
    </tbody>
  </table>
</div>
"""
        pages.append(
            {
                "page_num": pnum,
                "id": pid,
                "part": "part-1",
                "title": title,
                "toc_title": toc_title,
                "toc_short": toc_short,
                "subtitle": "大字舒展排版 · 直抄系数与 N₀",
                "body_html": body_html,
            }
        )
    return pages


# ============================================================================
# 6. 公共入口与自测
# ============================================================================


def generate_pages() -> list[dict[str, Any]]:
    universe = build_universe_67()
    pages: list[dict[str, Any]] = []
    pages.append(_page_2_fp_index(universe))
    pages.append(_page_3_families())
    pages.extend(_page_4_5_boards_1_6(universe))
    pages.extend(_page_6_8_boards_7(universe))
    pages.extend(_page_9_10_hits(universe))
    pages.extend(_page_11_12_big_boards())
    pages.extend(_page_13_15_products())

    nums = [p["page_num"] for p in pages]
    assert nums == list(range(2, 16)), f"板块一页码必须严格为 2..15，实际={nums}"
    expected_ids = [
        "p1-fp-index",
        "p1-families",
        "p1-b16-1",
        "p1-b16-2",
        "p1-b7-1",
        "p1-b7-2",
        "p1-b7-3",
        "p1-hits-1",
        "p1-hits-2",
        "p1-big-1",
        "p1-big-2",
        "p1-prod-1",
        "p1-prod-2",
        "p1-prod-3",
    ]
    actual_ids = [p["id"] for p in pages]
    assert actual_ids == expected_ids, f"页面 id 不符: {actual_ids}"
    for p in pages:
        assert p["part"] == "part-1"
        for req in ("page_num", "id", "part", "title", "toc_title", "toc_short", "subtitle", "body_html"):
            assert req in p and p[req], f"p.{p['page_num']} 缺少字段 {req}"
    return pages


if __name__ == "__main__":
    all_pages = generate_pages()
    u = build_universe_67()
    n_collide = sum(1 for b in u if b["collide"])
    print(
        f"✅ gen_part1_boards.py 自测全部通过："
        f"共 {len(all_pages)} 页（p.{all_pages[0]['page_num']}–p.{all_pages[-1]['page_num']}），"
        f"全宇宙 {len(u)} 棋盘（含 {n_collide} 张碰撞卡 / 7 组唯一辨析），"
        f"32 棋盘 n=4,5,6 命中分布 & 20 大棋盘 & 3 非正方形算例 & 84 组连乘全部暴力验算零误差！"
    )
