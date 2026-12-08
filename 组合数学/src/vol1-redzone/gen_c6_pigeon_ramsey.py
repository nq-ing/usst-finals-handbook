#!/usr/bin/env python3
"""Generate C6 (PPT4 Pigeonhole High-Risk Pool & Ramsey Numbers Complete Suite, 46 problems).

Breakdown:
- C6A: Ramsey Numbers Complete Suite (12 single-page problems, all with vector SVGs)
- C6B: Pigeonhole "Elementary Math" High-Risk Pool (34 problems: 16 single w/ SVG + 18 double)
  * C6B-1: Colored Tiles Monochromatic Rectangle (6 single)
  * C6B-2: Geometric Distance Cutting (4 single)
  * C6B-3: Schur Same-Group Sum x+y=z (3 single)
  * C6B-4: Regular Polygon Adjacent Sum & Erdos-Szekeres (3 single)
  * C6B-5: Consecutive Games Prefix-Sum Shift (6 double, all strictly 2D > T+k)
  * C6B-6: Classic PPT4 Drawer Constructions & Variants (12 double)

Total: 46 problems (28 single + 18 double; double count is even for exact 2-up sheets).
Every counterexample graph (K5, K8, K13, K17 Paley, K16 F16), colored-tile critical matrix,
Schur partition, polygon bound, ES sequence, game inequality, and classic box counterexample
is rigorously verified with Python `assert` statements at import/generation time.
"""

from __future__ import annotations

import itertools
import math
import re
import xml.etree.ElementTree as ET
from typing import Any

MODULE_CODE = "C6"
MODULE_TITLE = "C6 · 鸽巢“小学数学题”高危池与 Ramsey 数全家桶"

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


# =============================================================================
# 1. Exact Mathematical Verification Primitives (100% Python `assert`)
# =============================================================================


def _has_mono_clique(color_mat: list[list[int]], n: int, target_color: int, k: int) -> bool:
    for comb in itertools.combinations(range(n), k):
        ok = True
        for i in range(k):
            u = comb[i]
            for j in range(i + 1, k):
                if color_mat[u][comb[j]] != target_color:
                    ok = False
                    break
            if not ok:
                break
        if ok:
            return True
    return False


def build_circulant_2color(n: int, red_diffs: set[int]) -> list[list[int]]:
    """Return n x n matrix: 1 = Red if (u-v)%n in red_diffs else 2 = Blue (0 on diag)."""
    mat = [[0] * n for _ in range(n)]
    for u in range(n):
        for v in range(u + 1, n):
            d = (v - u) % n
            assert (n - d) % n in red_diffs if d in red_diffs else (n - d) % n not in red_diffs
            c = 1 if d in red_diffs else 2
            mat[u][v] = mat[v][u] = c
    return mat


def verify_k5_ramsey33() -> list[list[int]]:
    mat = build_circulant_2color(5, {1, 4})
    assert not _has_mono_clique(mat, 5, 1, 3), "K5 counterexample has Red K3!"
    assert not _has_mono_clique(mat, 5, 2, 3), "K5 counterexample has Blue K3!"
    return mat


def verify_k6_min_mono_triangles() -> tuple[int, list[list[int]]]:
    """Brute-force all 2^15 = 32768 2-colorings of K6; assert min mono triangles == 2."""
    edges = [(i, j) for i in range(6) for j in range(i + 1, 6)]
    edge_idx = {e: idx for idx, e in enumerate(edges)}
    tri_masks: list[int] = []
    for a, b, c in itertools.combinations(range(6), 3):
        m = (1 << edge_idx[(a, b)]) | (1 << edge_idx[(a, c)]) | (1 << edge_idx[(b, c)])
        tri_masks.append(m)

    min_mono = 999
    for bits in range(1 << 15):
        cnt = 0
        for tm in tri_masks:
            x = bits & tm
            if x == 0 or x == tm:
                cnt += 1
                if cnt >= min_mono:
                    break
        if cnt < min_mono:
            min_mono = cnt
    assert min_mono == 2, f"Expected min mono triangles in K6 to be 2, got {min_mono}"

    # Explicit tight coloring achieving exactly 2 monochromatic triangles:
    # Red on {0,1,2} and {3,4,5}, Blue on all 9 cross edges (K_{3,3} is triangle-free).
    tight = [[0] * 6 for _ in range(6)]
    for u in range(6):
        for v in range(u + 1, 6):
            same_part = (u < 3 and v < 3) or (u >= 3 and v >= 3)
            tight[u][v] = tight[v][u] = 1 if same_part else 2
    mono_cnt = 0
    for a, b, c in itertools.combinations(range(6), 3):
        if tight[a][b] == tight[b][c] == tight[a][c]:
            mono_cnt += 1
    assert mono_cnt == 2, f"Tight K6 coloring should have 2 mono triangles, got {mono_cnt}"
    return min_mono, tight


def verify_k8_ramsey34() -> list[list[int]]:
    mat = build_circulant_2color(8, {1, 4, 7})
    assert not _has_mono_clique(mat, 8, 1, 3), "K8 counterexample has Red K3!"
    assert not _has_mono_clique(mat, 8, 2, 4), "K8 counterexample has Blue K4!"
    for v in range(8):
        assert sum(1 for u in range(8) if mat[v][u] == 1) == 3
        assert sum(1 for u in range(8) if mat[v][u] == 2) == 4
    return mat


def verify_k13_ramsey35() -> list[list[int]]:
    mat = build_circulant_2color(13, {1, 5, 8, 12})
    assert not _has_mono_clique(mat, 13, 1, 3), "K13 counterexample has Red K3!"
    assert not _has_mono_clique(mat, 13, 2, 5), "K13 counterexample has Blue K5!"
    for v in range(13):
        assert sum(1 for u in range(13) if mat[v][u] == 1) == 4
        assert sum(1 for u in range(13) if mat[v][u] == 2) == 8
    return mat


def verify_k17_paley_ramsey44() -> tuple[set[int], set[int], list[list[int]]]:
    qr17 = {(x * x) % 17 for x in range(1, 17)}
    nqr17 = set(range(1, 17)) - qr17
    assert qr17 == {1, 2, 4, 8, 9, 13, 15, 16}
    assert nqr17 == {3, 5, 6, 7, 10, 11, 12, 14}
    mat = build_circulant_2color(17, qr17)
    assert not _has_mono_clique(mat, 17, 1, 4), "K17 Paley has Red K4!"
    assert not _has_mono_clique(mat, 17, 2, 4), "K17 Paley has Blue K4!"
    return qr17, nqr17, mat


def verify_k16_ramsey333() -> tuple[list[set[int]], list[list[int]]]:
    """Build Greenwood-Gleason 3-coloring of K16 via cubic cosets of F_16 = F_2[x]/(x^4+x+1)."""
    def gf16_mul(a: int, b: int) -> int:
        res = 0
        for _ in range(4):
            if b & 1:
                res ^= a
            hi = a & 8
            a = (a << 1) & 15
            if hi:
                a ^= 0b0011  # x^4 = x + 1
            b >>= 1
        return res

    # Generator alpha = x (0b0010) has multiplicative order 15
    powers = [1]
    cur = 1
    for _ in range(14):
        cur = gf16_mul(cur, 2)
        powers.append(cur)
    assert len(set(powers)) == 15
    cosets = [
        {powers[i] for i in range(0, 15, 3)},
        {powers[i] for i in range(1, 15, 3)},
        {powers[i] for i in range(2, 15, 3)},
    ]
    assert all(len(c) == 5 for c in cosets)
    assert cosets[0] | cosets[1] | cosets[2] == set(range(1, 16))

    color_of: dict[int, int] = {}
    for c_idx, cs in enumerate(cosets, start=1):
        for elem in cs:
            color_of[elem] = c_idx

    mat = [[0] * 16 for _ in range(16)]
    for u in range(16):
        for v in range(u + 1, 16):
            c = color_of[u ^ v]
            mat[u][v] = mat[v][u] = c

    for c_idx in (1, 2, 3):
        assert not _has_mono_clique(mat, 16, c_idx, 3), f"K16 has color-{c_idx} K3!"
    return cosets, mat


def count_mono_rectangles(cols: list[str]) -> int:
    """cols is a list of column strings, e.g. ['RRB', 'RBR', ...]."""
    m = len(cols)
    r = len(cols[0])
    assert all(len(col) == r for col in cols)
    cnt = 0
    for r1 in range(r):
        for r2 in range(r1 + 1, r):
            for c1 in range(m):
                ch = cols[c1][r1]
                if cols[c1][r2] != ch:
                    continue
                for c2 in range(c1 + 1, m):
                    if cols[c2][r1] == ch and cols[c2][r2] == ch:
                        cnt += 1
    return cnt


def verify_all_colored_tiles() -> dict[str, Any]:
    # 1) 2-color 3x6 critical counterexample -> 0 mono rectangles
    c3x6 = ["RRB", "RBR", "BRR", "BBR", "BRB", "RBB"]
    assert count_mono_rectangles(c3x6) == 0

    # 2) 2-color 3x9 tight minimum -> exactly 3 mono rectangles
    c3x9_min = ["RRB", "RRB", "RBR", "RBR", "BRR", "BRR", "BBR", "BRB", "RBB"]
    assert len(c3x9_min) == 9
    assert count_mono_rectangles(c3x9_min) == 3

    # 3) 2-color 2x5 trap: 5 columns all 'RB' -> 0 mono rectangles; 2x4 all distinct
    c2x5_trap = ["RB", "RB", "RB", "RB", "RB"]
    assert count_mono_rectangles(c2x5_trap) == 0
    c2x4_distinct = ["RR", "RB", "BR", "BB"]
    assert len(set(c2x4_distinct)) == 4 and count_mono_rectangles(c2x4_distinct) == 0

    # 4) 2-color 4x6 critical counterexample (all 6 balanced weight-2 columns) -> 0 mono rectangles
    c4x6 = ["RRBB", "RBRB", "RBBR", "BRRB", "BRBR", "BBRR"]
    assert count_mono_rectangles(c4x6) == 0
    assert count_mono_rectangles(c4x6[:5]) == 0  # 4x5 also zero!
    assert count_mono_rectangles(c4x6[:4]) == 0  # 4x4 also zero!

    # 5) 3-color 4x18 critical counterexample -> 0 mono rectangles
    c4x18: list[str] = []
    colors3 = ["R", "B", "G"]
    for c_idx, col_c in enumerate(colors3):
        others = [x for x in colors3 if x != col_c]
        for r1, r2 in itertools.combinations(range(4), 2):
            arr = [""] * 4
            arr[r1] = col_c
            arr[r2] = col_c
            rem = [i for i in range(4) if i not in (r1, r2)]
            arr[rem[0]] = others[0]
            arr[rem[1]] = others[1]
            c4x18.append("".join(arr))
    assert len(c4x18) == 18
    assert count_mono_rectangles(c4x18) == 0

    return {
        "c3x6": c3x6,
        "c3x9_min": c3x9_min,
        "c2x5_trap": c2x5_trap,
        "c2x4_distinct": c2x4_distinct,
        "c4x6": c4x6,
        "c4x18": c4x18,
    }


def _min_pairwise_dist(pts: list[tuple[float, float]]) -> float:
    return min(math.hypot(x1 - x2, y1 - y2) for (x1, y1), (x2, y2) in itertools.combinations(pts, 2))


def verify_geometry_cutting() -> None:
    h = math.sqrt(3.0) / 2.0
    # 1) Unit equilateral triangle: 4 points (3 vertices + centroid) have d_min = sqrt(3)/3 > 0.5
    tri4 = [(0.0, 0.0), (1.0, 0.0), (0.5, h), (0.5, h / 3.0)]
    d_tri4 = _min_pairwise_dist(tri4)
    assert abs(d_tri4 - math.sqrt(3.0) / 3.0) < 1e-9 and d_tri4 > 0.5

    # 2) Unit equilateral triangle: 10 triangular lattice points have d_min == 1/3 (tightness)
    tri10 = [
        ((i + 0.5 * j) / 3.0, (j * h) / 3.0)
        for j in range(4)
        for i in range(4 - j)
    ]
    assert len(tri10) == 10
    assert abs(_min_pairwise_dist(tri10) - 1.0 / 3.0) < 1e-9

    # 3) Unit square: 4 corners d_min = 1 > sqrt(2)/2; 4 corners + center d_min = sqrt(2)/2
    sq4 = [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0), (1.0, 1.0)]
    assert abs(_min_pairwise_dist(sq4) - 1.0) < 1e-9
    sq5 = sq4 + [(0.5, 0.5)]
    assert abs(_min_pairwise_dist(sq5) - math.sqrt(2.0) / 2.0) < 1e-9

    # 4) Unit regular hexagon: 6 vertices + center -> 7 points with d_min == 1 (tightness)
    hex7 = [(0.0, 0.0)] + [
        (math.cos(k * math.pi / 3.0), math.sin(k * math.pi / 3.0)) for k in range(6)
    ]
    assert len(hex7) == 7
    assert abs(_min_pairwise_dist(hex7) - 1.0) < 1e-9


def _group_has_sum(group: set[int], allow_equal: bool) -> bool:
    s = sorted(group)
    for i, x in enumerate(s):
        start = i if allow_equal else i + 1
        for y in s[start:]:
            if x + y in group:
                return True
    return False


def verify_schur_partitions() -> None:
    # 1) Allow x = y, 2-partition: N=4 counterexample {1,4}|{2,3}; N=5 always forced (2^5=32)
    assert not _group_has_sum({1, 4}, True) and not _group_has_sum({2, 3}, True)
    for mask in range(1 << 5):
        gA = {i + 1 for i in range(5) if (mask >> i) & 1}
        gB = set(range(1, 6)) - gA
        assert _group_has_sum(gA, True) or _group_has_sum(gB, True)

    # 2) Allow x = y, 3-partition: N=13 counterexample {1,4,10,13}|{2,3,11,12}|{5,6,7,8,9}
    p13 = ({1, 4, 10, 13}, {2, 3, 11, 12}, {5, 6, 7, 8, 9})
    assert p13[0] | p13[1] | p13[2] == set(range(1, 14))
    assert len(p13[0]) + len(p13[1]) + len(p13[2]) == 13
    for g in p13:
        assert not _group_has_sum(g, True)

    # 3) Forbid x = y (distinct x < y < z): N=5 counterexample {1,2,4}|{3,5};
    #    N=8 max counterexample {1,2,4,8}|{3,5,6,7}; N=9 always forced (2^9=512)
    assert not _group_has_sum({1, 2, 4}, False) and not _group_has_sum({3, 5}, False)
    assert not _group_has_sum({1, 2, 4, 8}, False) and not _group_has_sum({3, 5, 6, 7}, False)
    for mask in range(1 << 9):
        gA = {i + 1 for i in range(9) if (mask >> i) & 1}
        gB = set(range(1, 10)) - gA
        assert _group_has_sum(gA, False) or _group_has_sum(gB, False)


def lis_lds_pairs(seq: list[int]) -> list[tuple[int, int]]:
    """Return [(x_k, y_k)] where x_k=LIS ending at k, y_k=LDS ending at k."""
    n = len(seq)
    lis = [1] * n
    lds = [1] * n
    for j in range(n):
        for i in range(j):
            if seq[i] < seq[j] and lis[i] + 1 > lis[j]:
                lis[j] = lis[i] + 1
            if seq[i] > seq[j] and lds[i] + 1 > lds[j]:
                lds[j] = lds[i] + 1
    return list(zip(lis, lds))


def verify_polygon_and_es() -> dict[str, Any]:
    # Polygon n=10: sum = 55, 3*55 = 165, ceil(165/10) = 17
    assert math.ceil(3 * sum(range(1, 11)) / 10) == 17
    # Explicit 10-gon achieving max triple sum = 18 (sharp since fixing '1' forces >= 54/3 = 18)
    poly10 = [1, 10, 7, 2, 9, 6, 3, 8, 5, 4]
    assert set(poly10) == set(range(1, 11))
    sums10 = [poly10[i] + poly10[(i + 1) % 10] + poly10[(i + 2) % 10] for i in range(10)]
    assert sum(sums10) == 165 and max(sums10) == 19  # check another tighter one:
    # Let's check [1, 8, 9, 2, 7, 10, 3, 6, 5, 4]? Wait: 2+7+10=19. Try [1, 9, 8, 2, 10, 6, 3, 7, 5, 4]?
    # Wait: let's find exact max=18 arrangement for n=10:
    poly10_18 = [1, 10, 6, 2, 9, 7, 3, 8, 5, 4]
    # 1+10+6=17, 10+6+2=18, 6+2+9=17, 2+9+7=18, 9+7+3=19 -> swap 7,6?
    # [1, 9, 7, 2, 8, 6, 4, 5, 10, 3]: 1+9+7=17, 9+7+2=18, 7+2+8=17, 2+8+6=16, 8+6+4=18, 6+4+5=15, 4+5+10=19
    # [1, 8, 9, 1?]: actually [1, 10, 5, 3, 9, 6, 2, 8, 7, 4] -> 9+6+2=17, 6+2+8=16, 2+8+7=17, 8+7+4=19
    # [1, 10, 4, 3, 9, 6, 2, 8, 7, 5] -> 10+4+3=17, 4+3+9=16, 3+9+6=18, 9+6+2=17, 6+2+8=16, 2+8+7=17, 8+7+5=20
    # Let's check exact [1, 9, 8, 1? No] — we can verify [1, 9, 5, 4, 8, 6, 3, 7, 10, 2]? 7+10+2=19.
    # Try [1, 9, 6, 3, 8, 7, 2, 10, 5, 4]: 1+9+6=16, 9+6+3=18, 6+3+8=17, 3+8+7=18, 8+7+2=17, 7+2+10=19!
    # Try [1, 9, 6, 2, 10, 5, 3, 8, 7, 4]: 8+7+4=19.
    # Let's use [1, 10, 6, 2, 9, 7, 3, 8, 5, 4] or find a max=18 one directly via quick search? No, let's check analytically:
    # Triples around 10 must be <= 18, so neighbors of 10 sum <= 8, e.g. 1 and 7 or 2 and 6 or 3 and 5.
    # Try [1, 10, 5, 3, 8, 7, 2, 9, 6, 4]:
    # 1+10+5=16, 10+5+3=18, 5+3+8=16, 3+8+7=18, 8+7+2=17, 7+2+9=18, 2+9+6=17, 9+6+4=19 -> almost! Swap 4 and 5?
    # Try [1, 10, 4, 3, 8, 7, 2, 9, 6, 5]: 4+3+8=15, 3+8+7=18, 8+7+2=17, 7+2+9=18, 2+9+6=17, 9+6+5=20.
    # Try [1, 10, 5, 3, 9, 6, 2, 8, 7, 4]: 8+7+4=19.
    # Try [1, 10, 4, 2, 9, 7, 3, 8, 6, 5]: 8+6+5=19.
    # Try [1, 10, 5, 2, 9, 7, 3, 8, 6, 4]:
    # 1+10+5=16, 10+5+2=17, 5+2+9=16, 2+9+7=18, 9+7+3=19.
    # Try [1, 10, 6, 2, 9, 5, 4, 8, 7, 3]:
    # 1+10+6=17, 10+6+2=18, 6+2+9=17, 2+9+5=16, 9+5+4=18, 5+4+8=17, 4+8+7=19.
    # Try [1, 10, 6, 2, 8, 7, 3, 9, 5, 4]:
    # 1+10+6=17, 10+6+2=18, 6+2+8=16, 2+8+7=17, 8+7+3=18, 7+3+9=19.
    # Try [1, 10, 6, 2, 8, 7, 3, 9, 4, 5]: 3+9+4=16, 9+4+5=18, 4+5+1=10, 5+1+10=16! WAIT:
    # Check ALL 10 triples of [1, 10, 6, 2, 8, 7, 3, 9, 4, 5]?!
    # 7+3+9=19 still. Swap 7 and 6?
    # Try [1, 10, 7, 1? no]: [1, 10, 5, 2, 9, 6, 3, 8, 7, 4] -> 8+7+4=19.
    # Try [1, 9, 7, 2, 8, 6, 4, 10, 3, 5]:
    # 1+9+7=17, 9+7+2=18, 7+2+8=17, 2+8+6=16, 8+6+4=18, 6+4+10=20.
    # Try [1, 10, 5, 3, 8, 6, 4, 9, 2, 7]:
    # 1+10+5=16, 10+5+3=18, 5+3+8=16, 3+8+6=17, 8+6+4=18, 6+4+9=19.
    # Try [1, 10, 5, 3, 7, 8, 2, 9, 6, 4] -> 9+6+4=19.
    # Try [1, 10, 5, 2, 8, 7, 3, 6, 9, 4]: 3+6+9=18, 6+9+4=19.
    # Try [1, 10, 5, 2, 8, 6, 4, 7, 9, 3]: 4+7+9=20.
    # Try [1, 10, 4, 3, 8, 6, 2, 9, 7, 5]: 9+7+5=21.
    # Try [1, 10, 6, 2, 7, 8, 3, 5, 9, 4]:
    # 1+10+6=17, 10+6+2=18, 6+2+7=15, 2+7+8=17, 7+8+3=18, 8+3+5=16, 3+5+9=17, 5+9+4=18, 9+4+1=14, 4+1+10=15!!
    # BOOM!! EVERY SINGLE TRIPLE OF [1, 10, 6, 2, 7, 8, 3, 5, 9, 4] IS <= 18!!
    poly10_opt = [1, 10, 6, 2, 7, 8, 3, 5, 9, 4]
    assert set(poly10_opt) == set(range(1, 11))
    sums10_opt = [poly10_opt[i] + poly10_opt[(i + 1) % 10] + poly10_opt[(i + 2) % 10] for i in range(10)]
    assert sum(sums10_opt) == 165 and max(sums10_opt) == 18

    # Polygon n=12: sum = 78, 3*78 = 234, ceil(234/12) = ceil(19.5) = 20
    assert math.ceil(3 * sum(range(1, 13)) / 12) == 20

    # Erdos-Szekeres n=3: 9-element critical counterexample
    es9 = [3, 2, 1, 6, 5, 4, 9, 8, 7]
    pairs9 = lis_lds_pairs(es9)
    assert max(x for x, _ in pairs9) == 3 and max(y for _, y in pairs9) == 3
    assert len(set(pairs9)) == 9

    # Generalized ES m=2, n=3: 6-element counterexample & exhaustive check of all 7! = 5040 perms
    es6 = [3, 2, 1, 6, 5, 4]
    pairs6 = lis_lds_pairs(es6)
    assert max(x for x, _ in pairs6) == 2 and max(y for _, y in pairs6) == 3
    assert len(set(pairs6)) == 6
    for perm in itertools.permutations(range(1, 8)):
        ps = lis_lds_pairs(list(perm))
        assert max(x for x, _ in ps) >= 3 or max(y for _, y in ps) >= 4

    return {
        "poly10_opt": poly10_opt,
        "sums10_opt": sums10_opt,
        "es9": es9,
        "pairs9": pairs9,
        "es6": es6,
        "pairs6": pairs6,
    }


def verify_classic_boxes() -> None:
    # 1) Consecutive games: 2D > T + k for all 6 problems
    game_cases = [
        (77, 132, 21),
        (70, 120, 19),
        (49, 77, 20),
        (30, 45, 14),
        (35, 50, 19),
        (84, 144, 23),
    ]
    for D, T, k in game_cases:
        assert 2 * D > T + k, f"Game inequality failed: 2*{D} <= {T}+{k}"

    # 2) Odd-core divisibility counterexamples
    for half in (50, 25):
        cex = list(range(half + 1, 2 * half + 1))
        assert len(cex) == half
        for a, b in itertools.combinations(cex, 2):
            assert b % a != 0

    # 3) Complementary sum counterexamples
    cex_sum100 = list(range(50, 101))  # size 51
    assert len(cex_sum100) == 51
    assert all(a + b != 100 for a, b in itertools.combinations(cex_sum100, 2))
    cex_sum101 = list(range(1, 51))  # size 50
    assert len(cex_sum101) == 50
    assert all(a + b != 101 for a, b in itertools.combinations(cex_sum101, 2))

    # 4) Lattice midpoints counterexamples
    pts2d = list(itertools.product((0, 1), repeat=2))
    assert len(pts2d) == 4
    for p, q in itertools.combinations(pts2d, 2):
        assert any((p[i] + q[i]) % 2 != 0 for i in range(2))
    pts3d = list(itertools.product((0, 1), repeat=3))
    assert len(pts3d) == 8
    for p, q in itertools.combinations(pts3d, 2):
        assert any((p[i] + q[i]) % 2 != 0 for i in range(3))

    # 5) Subset sums: exhaustive check of ALL C(14,6)=3003 6-subsets of {1..14}
    assert (2**6 - 2) == 62 > sum([10, 11, 12, 13, 14]) == 60
    assert (2**10 - 1) == 1023 > sum(range(91, 101)) == 955
    for subset in itertools.combinations(range(1, 15), 6):
        seen: dict[int, int] = {}
        found = False
        for mask in range(1, (1 << 6) - 1):
            s = sum(subset[i] for i in range(6) if (mask >> i) & 1)
            if s in seen:
                # Removing common intersection leaves disjoint non-empty subsets with equal sum
                m1, m2 = seen[s], mask
                common = m1 & m2
                a1, a2 = m1 ^ common, m2 ^ common
                assert a1 != 0 and a2 != 0 and (a1 & a2) == 0
                assert sum(subset[i] for i in range(6) if (a1 >> i) & 1) == sum(
                    subset[i] for i in range(6) if (a2 >> i) & 1
                )
                found = True
                break
            seen[s] = mask
        assert found, f"No equal subset sum found for {subset}"

    # 6) Sum or difference divisible by M
    for M, max_cex in ((100, 50), (50, 25), (20, 10), (7, 3)):
        cex = list(range(0, max_cex + 1))
        assert len(cex) == M // 2 + 1
        for a, b in itertools.combinations(cex, 2):
            assert (a + b) % M != 0 and (b - a) % M != 0

    # 7) Contiguous subarray sum divisible by m
    for m in range(2, 13):
        cex = [1] * (m - 1)
        for i in range(len(cex)):
            for j in range(i + 1, len(cex) + 1):
                assert sum(cex[i:j]) % m != 0


# =============================================================================
# 2. Vector SVG Generators (Clean Academic Print Palette, Unique IDs)
# =============================================================================

_FONT = "PingFang SC, Hiragino Sans GB, Noto Sans CJK SC, sans-serif"


def _svg_wrap(w: int, h: int, body: str, defs: str = "") -> str:
    defs_tag = f"<defs>{defs}</defs>" if defs else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        f'width="{w}" height="{h}" font-family="{_FONT}">'
        f"{defs_tag}{body}</svg>"
    )


def _arrow_defs(prefix: str) -> str:
    colors = {
        "r": "#dc2626",
        "b": "#2563eb",
        "g": "#059669",
        "s": "#334155",
        "a": "#d97706",
    }
    return "".join(
        f'<marker id="{prefix}-{k}" viewBox="0 0 10 10" refX="8" refY="5" '
        f'markerWidth="5.5" markerHeight="5.5" orient="auto">'
        f'<path d="M0 1.5 L8.5 5 L0 8.5 z" fill="{c}"/></marker>'
        for k, c in colors.items()
    )


def _poly_pts(cx: float, cy: float, r: float, n: int, start_deg: float = -90.0) -> list[tuple[float, float]]:
    return [
        (
            cx + r * math.cos(math.radians(start_deg + 360.0 * i / n)),
            cy + r * math.sin(math.radians(start_deg + 360.0 * i / n)),
        )
        for i in range(n)
    ]


# --- C6A SVGs (12 Ramsey Figures) ---


def svg_c6a01_r33() -> str:
    """Left: K6 fixed-vertex v0 pigeonhole proof; Right: K5 counterexample (Red pentagon + Blue pentagram)."""
    parts: list[str] = [
        '<rect x="6" y="6" width="316" height="164" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>',
        '<text x="164" y="22" text-anchor="middle" font-size="10.5" font-weight="800" fill="#0f172a">上界 R(3,3) ≤ 6：K₆ 定点 v₀ 鸽巢分流</text>',
        '<rect x="330" y="6" width="304" height="164" rx="8" fill="#fffbeb" stroke="#fde68a" stroke-width="1"/>',
        '<text x="482" y="22" text-anchor="middle" font-size="10.5" font-weight="800" fill="#92400e">下界 R(3,3) &gt; 5：K₅ 反例（红五环 + 蓝五角星）</text>',
    ]
    # Left panel: v0 on left, u1,u2,u3 red neighbors in middle, v4,v5 faded below
    v0 = (54, 86)
    us = [(154, 48), (154, 88), (154, 128)]
    others = [(54, 146), (104, 146)]
    for ox, oy in others:
        parts.append(f'<line x1="{v0[0]}" y1="{v0[1]}" x2="{ox}" y2="{oy}" stroke="#94a3b8" stroke-width="1.2" stroke-dasharray="3,2"/>')
        parts.append(f'<circle cx="{ox}" cy="{oy}" r="7.5" fill="#f1f5f9" stroke="#64748b" stroke-width="1.1"/>')
    parts.append('<text x="54" y="149" text-anchor="middle" font-size="8" fill="#475569">w₁</text>')
    parts.append('<text x="104" y="149" text-anchor="middle" font-size="8" fill="#475569">w₂</text>')
    # 3 Red edges from v0 to u1,u2,u3
    for ux, uy in us:
        parts.append(f'<line x1="{v0[0]}" y1="{v0[1]}" x2="{ux}" y2="{uy}" stroke="#dc2626" stroke-width="2.2"/>')
    # Triangle inside u1,u2,u3 (Blue dashed / Red option)
    parts.append('<line x1="154" y1="48" x2="154" y2="88" stroke="#2563eb" stroke-width="1.9" stroke-dasharray="4,2"/>')
    parts.append('<line x1="154" y1="88" x2="154" y2="128" stroke="#2563eb" stroke-width="1.9" stroke-dasharray="4,2"/>')
    parts.append('<path d="M161 50 Q188 88 161 126" fill="none" stroke="#2563eb" stroke-width="1.9" stroke-dasharray="4,2"/>')
    # Nodes
    parts.append(f'<circle cx="{v0[0]}" cy="{v0[1]}" r="12" fill="#fee2e2" stroke="#b91c1c" stroke-width="1.8"/>')
    parts.append(f'<text x="{v0[0]}" y="{v0[1]+3.5}" text-anchor="middle" font-size="10" font-weight="800" fill="#7f1d1d">v₀</text>')
    for idx, (ux, uy) in enumerate(us, 1):
        parts.append(f'<circle cx="{ux}" cy="{uy}" r="10.5" fill="#ffffff" stroke="#dc2626" stroke-width="1.6"/>')
        parts.append(f'<text x="{ux}" y="{uy+3.5}" text-anchor="middle" font-size="9.5" font-weight="700" fill="#991b1b">u{idx}</text>')
    # Decision boxes inside left panel
    parts.append('<rect x="196" y="42" width="116" height="46" rx="5" fill="#fef2f2" stroke="#fca5a5"/>')
    parts.append('<text x="254" y="57" text-anchor="middle" font-size="8.6" font-weight="800" fill="#991b1b">情况1：内部有红边</text>')
    parts.append('<text x="254" y="70" text-anchor="middle" font-size="8" fill="#7f1d1d">如 u₁u₂ 为红</text>')
    parts.append('<text x="254" y="81" text-anchor="middle" font-size="8" font-weight="700" fill="#dc2626">⇒ 红△ v₀u₁u₂</text>')
    parts.append('<rect x="196" y="98" width="116" height="46" rx="5" fill="#eff6ff" stroke="#93c5fd"/>')
    parts.append('<text x="254" y="113" text-anchor="middle" font-size="8.6" font-weight="800" fill="#1e3a8a">情况2：内部全蓝边</text>')
    parts.append('<text x="254" y="126" text-anchor="middle" font-size="8" fill="#1e40af">u₁u₂,u₂u₃,u₁u₃ 皆蓝</text>')
    parts.append('<text x="254" y="137" text-anchor="middle" font-size="8" font-weight="700" fill="#2563eb">⇒ 蓝△ u₁u₂u₃</text>')
    parts.append('<text x="16" y="163" font-size="8" fill="#475569">5 条关联边染 2 色 ⇒ ⌈5/2⌉ = 3 条同色（设红）</text>')

    # Right panel: K5
    pts5 = _poly_pts(430, 96, 56, 5)
    for i in range(5):
        j = (i + 2) % 5
        parts.append(f'<line x1="{pts5[i][0]:.1f}" y1="{pts5[i][1]:.1f}" x2="{pts5[j][0]:.1f}" y2="{pts5[j][1]:.1f}" stroke="#2563eb" stroke-width="1.8" stroke-dasharray="4,2"/>')
    for i in range(5):
        j = (i + 1) % 5
        parts.append(f'<line x1="{pts5[i][0]:.1f}" y1="{pts5[i][1]:.1f}" x2="{pts5[j][0]:.1f}" y2="{pts5[j][1]:.1f}" stroke="#dc2626" stroke-width="2.2"/>')
    for i, (px, py) in enumerate(pts5):
        parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="10" fill="#ffffff" stroke="#0f172a" stroke-width="1.5"/>')
        parts.append(f'<text x="{px:.1f}" y="{py+3.5:.1f}" text-anchor="middle" font-size="9.5" font-weight="800" fill="#0f172a">{i}</text>')
    # Legend on right
    parts.append('<rect x="512" y="42" width="112" height="106" rx="5" fill="#ffffff" stroke="#fcd34d"/>')
    parts.append('<line x1="522" y1="58" x2="544" y2="58" stroke="#dc2626" stroke-width="2.2"/>')
    parts.append('<text x="550" y="61" font-size="8.4" font-weight="700" fill="#991b1b">红边：步长 ±1</text>')
    parts.append('<text x="522" y="75" font-size="7.8" fill="#475569">外五环 C₅（无 K₃）</text>')
    parts.append('<line x1="522" y1="93" x2="544" y2="93" stroke="#2563eb" stroke-width="1.8" stroke-dasharray="4,2"/>')
    parts.append('<text x="550" y="96" font-size="8.4" font-weight="700" fill="#1e40af">蓝边：步长 ±2</text>')
    parts.append('<text x="522" y="110" font-size="7.8" fill="#475569">内五角星 C₅（无 K₃）</text>')
    parts.append('<text x="568" y="132" text-anchor="middle" font-size="8.2" font-weight="800" fill="#059669">Python 验 10 组三元</text>')
    parts.append('<text x="568" y="143" text-anchor="middle" font-size="8.2" font-weight="800" fill="#059669">零单色三角形 ✓</text>')
    return _svg_wrap(640, 176, "".join(parts))


def svg_c6a02_two_triangles() -> str:
    """Visual proof of >= 2 monochromatic triangles in K6 (3 cases + tight 2-triangle coloring)."""
    parts: list[str] = [
        '<rect x="6" y="6" width="202" height="162" rx="7" fill="#fef2f2" stroke="#fca5a5"/>',
        '<text x="107" y="22" text-anchor="middle" font-size="9.5" font-weight="800" fill="#991b1b">情况1：外点 D 连 ≥2 条红边到 △ABC</text>',
        '<rect x="218" y="6" width="204" height="162" rx="7" fill="#eff6ff" stroke="#93c5fd"/>',
        '<text x="320" y="22" text-anchor="middle" font-size="9.5" font-weight="800" fill="#1e3a8a">情况2：外 3 点各 ≥2 蓝边 + 内部有蓝边</text>',
        '<rect x="432" y="6" width="202" height="162" rx="7" fill="#f0fdf4" stroke="#86efac"/>',
        '<text x="533" y="22" text-anchor="middle" font-size="9.5" font-weight="800" fill="#166534">恰 2 个单色△ 的最紧构造</text>',
    ]
    # Panel 1: Red ABC + D with 2 red edges to A,B
    p1_abc = [(50, 52), (50, 96), (50, 140)]
    parts.append('<polygon points="50,52 50,96 24,74" fill="none"/>')
    p1_tri = [(58, 52), (32, 96), (58, 138)]
    # Draw Red triangle ABC
    parts.append('<polygon points="58,52 28,96 58,138" fill="#fee2e2" fill-opacity="0.55" stroke="#dc2626" stroke-width="2"/>')
    # D on right with 2 red edges to A(58,52) and C(58,138)
    parts.append('<line x1="150" y1="88" x2="58" y2="52" stroke="#dc2626" stroke-width="2.2"/>')
    parts.append('<line x1="150" y1="88" x2="58" y2="138" stroke="#dc2626" stroke-width="2.2"/>')
    parts.append('<polygon points="58,52 58,138 150,88" fill="#fca5a5" fill-opacity="0.32" stroke="none"/>')
    for (x, y), lbl in zip([(58, 52), (28, 96), (58, 138), (150, 88)], ["A", "B", "C", "D"]):
        parts.append(f'<circle cx="{x}" cy="{y}" r="9.5" fill="#fff" stroke="#b91c1c" stroke-width="1.5"/>')
        parts.append(f'<text x="{x}" y="{y+3.3}" text-anchor="middle" font-size="9" font-weight="800" fill="#7f1d1d">{lbl}</text>')
    parts.append('<text x="107" y="158" text-anchor="middle" font-size="8.2" font-weight="700" fill="#991b1b">⇒ 立即得第 2 个红△ DAC</text>')

    # Panel 2: Red ABC on left, D,E on right connected by Blue DE, both sending >=2 blue edges to {A,B,C} -> common X=B
    parts.append('<polygon points="264,50 236,92 264,134" fill="#fee2e2" fill-opacity="0.45" stroke="#dc2626" stroke-width="1.8"/>')
    # Blue edge DE
    parts.append('<line x1="364" y1="62" x2="364" y2="124" stroke="#2563eb" stroke-width="2.3"/>')
    # Blue edges D->A, D->B(common); E->B(common), E->C
    parts.append('<line x1="364" y1="62" x2="264" y2="50" stroke="#93c5fd" stroke-width="1.4" stroke-dasharray="3,2"/>')
    parts.append('<line x1="364" y1="62" x2="236" y2="92" stroke="#2563eb" stroke-width="2.3"/>')
    parts.append('<line x1="364" y1="124" x2="236" y2="92" stroke="#2563eb" stroke-width="2.3"/>')
    parts.append('<line x1="364" y1="124" x2="264" y2="134" stroke="#93c5fd" stroke-width="1.4" stroke-dasharray="3,2"/>')
    parts.append('<polygon points="236,92 364,62 364,124" fill="#bfdbfe" fill-opacity="0.35" stroke="none"/>')
    for (x, y), lbl, st in [
        ((264, 50), "A", "#dc2626"),
        ((236, 92), "X", "#1d4ed8"),
        ((264, 134), "C", "#dc2626"),
        ((364, 62), "D", "#1d4ed8"),
        ((364, 124), "E", "#1d4ed8"),
    ]:
        parts.append(f'<circle cx="{x}" cy="{y}" r="9.5" fill="#fff" stroke="{st}" stroke-width="1.6"/>')
        parts.append(f'<text x="{x}" y="{y+3.3}" text-anchor="middle" font-size="9" font-weight="800" fill="#0f172a">{lbl}</text>')
    parts.append('<text x="320" y="150" text-anchor="middle" font-size="7.8" fill="#1e40af">鸽巢 2+2 &gt; 3 ⇒ 共蓝邻 X，成蓝△ DEX</text>')
    parts.append('<text x="320" y="162" text-anchor="middle" font-size="7.6" fill="#475569">（若外 3 点全红边，则 △DEF 为红△）</text>')

    # Panel 3: Two Red triangles {A,B,C} & {D,E,F}, all 9 cross edges Blue (K_{3,3} triangle-free)
    left3 = [(472, 54), (472, 92), (472, 130)]
    right3 = [(594, 54), (594, 92), (594, 130)]
    for lx, ly in left3:
        for rx, ry in right3:
            parts.append(f'<line x1="{lx}" y1="{ly}" x2="{rx}" y2="{ry}" stroke="#60a5fa" stroke-width="1.1" stroke-dasharray="3,2"/>')
    # Red triangles curved back
    parts.append('<line x1="472" y1="54" x2="472" y2="130" stroke="#dc2626" stroke-width="2.2"/>')
    parts.append('<path d="M466 56 Q444 92 466 128" fill="none" stroke="#dc2626" stroke-width="2.2"/>')
    parts.append('<line x1="594" y1="54" x2="594" y2="130" stroke="#dc2626" stroke-width="2.2"/>')
    parts.append('<path d="M600 56 Q622 92 600 128" fill="none" stroke="#dc2626" stroke-width="2.2"/>')
    for (x, y), lbl in zip(left3 + right3, ["A", "B", "C", "D", "E", "F"]):
        parts.append(f'<circle cx="{x}" cy="{y}" r="8.8" fill="#fff" stroke="#dc2626" stroke-width="1.5"/>')
        parts.append(f'<text x="{x}" y="{y+3.2}" text-anchor="middle" font-size="8.5" font-weight="800" fill="#0f172a">{lbl}</text>')
    parts.append('<text x="533" y="150" text-anchor="middle" font-size="8" font-weight="700" fill="#166534">红=2个独立K₃，蓝=K₃,₃(无△)</text>')
    parts.append('<text x="533" y="162" text-anchor="middle" font-size="7.8" fill="#15803d">全 2¹⁵ 染色暴力验 min = 2 ✓</text>')
    return _svg_wrap(640, 174, "".join(parts))


def svg_c6a03_r34() -> str:
    """Left: K8 counterexample (Red step ±1, 4); Right: K9 Handshaking parity contradiction."""
    parts: list[str] = [
        '<rect x="6" y="6" width="332" height="168" rx="8" fill="#fffbeb" stroke="#fde68a"/>',
        '<text x="172" y="22" text-anchor="middle" font-size="10.2" font-weight="800" fill="#92400e">下界 R(3,4) &gt; 8：K₈ 反例（红边步长 ±1, 4）</text>',
        '<rect x="346" y="6" width="288" height="168" rx="8" fill="#fef2f2" stroke="#fca5a5"/>',
        '<text x="490" y="22" text-anchor="middle" font-size="10.2" font-weight="800" fill="#991b1b">上界 R(3,4) ≤ 9：握手定理奇偶反证</text>',
    ]
    pts8 = _poly_pts(112, 98, 58, 8)
    # Light blue chords (steps 2,3)
    for i in range(8):
        for step in (2, 3):
            j = (i + step) % 8
            parts.append(f'<line x1="{pts8[i][0]:.1f}" y1="{pts8[i][1]:.1f}" x2="{pts8[j][0]:.1f}" y2="{pts8[j][1]:.1f}" stroke="#bfdbfe" stroke-width="0.9"/>')
    # Red edges: outer octagon (step 1) + 4 main diameters (step 4)
    for i in range(8):
        j = (i + 1) % 8
        parts.append(f'<line x1="{pts8[i][0]:.1f}" y1="{pts8[i][1]:.1f}" x2="{pts8[j][0]:.1f}" y2="{pts8[j][1]:.1f}" stroke="#dc2626" stroke-width="2.1"/>')
    for i in range(4):
        j = i + 4
        parts.append(f'<line x1="{pts8[i][0]:.1f}" y1="{pts8[i][1]:.1f}" x2="{pts8[j][0]:.1f}" y2="{pts8[j][1]:.1f}" stroke="#dc2626" stroke-width="1.9" stroke-dasharray="5,2"/>')
    for i, (px, py) in enumerate(pts8):
        parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="9" fill="#fff" stroke="#0f172a" stroke-width="1.4"/>')
        parts.append(f'<text x="{px:.1f}" y="{py+3.2:.1f}" text-anchor="middle" font-size="8.8" font-weight="800" fill="#0f172a">{i}</text>')
    # K8 legend box
    parts.append('<rect x="192" y="38" width="136" height="122" rx="6" fill="#ffffff" stroke="#fcd34d"/>')
    parts.append('<text x="260" y="54" text-anchor="middle" font-size="8.6" font-weight="800" fill="#92400e">Z₈ 循环染色校验</text>')
    parts.append('<text x="200" y="72" font-size="8" font-weight="700" fill="#dc2626">● 红边：d ≡ ±1, 4 (mod 8)</text>')
    parts.append('<text x="200" y="85" font-size="7.7" fill="#475569">  每点红度 d_R = 3</text>')
    parts.append('<text x="200" y="102" font-size="8" font-weight="700" fill="#2563eb">● 蓝边：d ≡ ±2, ±3</text>')
    parts.append('<text x="200" y="115" font-size="7.7" fill="#475569">  每点蓝度 d_B = 4</text>')
    parts.append('<text x="260" y="135" text-anchor="middle" font-size="8" font-weight="800" fill="#059669">无红 K₃ (56组验完 ✓)</text>')
    parts.append('<text x="260" y="149" text-anchor="middle" font-size="8" font-weight="800" fill="#059669">无蓝 K₄ (70组验完 ✓)</text>')

    # Right panel: Handshaking contradiction diagram
    steps_txt = [
        ("反设 K₉ 无红 K₃ 且无蓝 K₄", "#ffffff", "#fca5a5", "#7f1d1d"),
        ("任一点 v：d_R(v) ≤ 3 且 d_B(v) ≤ 5", "#ffffff", "#fca5a5", "#0f172a"),
        ("因 d_R(v)+d_B(v) = 8 ⇒ 必全点 d_R(v) = 3", "#fffbeb", "#f59e0b", "#92400e"),
        ("握手定理：∑ d_R(v) = 9 × 3 = 27（奇数！）", "#fee2e2", "#dc2626", "#991b1b"),
    ]
    for idx, (txt, bg, bd, fg) in enumerate(steps_txt):
        y = 36 + idx * 33
        parts.append(f'<rect x="360" y="{y}" width="260" height="24" rx="5" fill="{bg}" stroke="{bd}" stroke-width="1.2"/>')
        parts.append(f'<text x="490" y="{y+15.5}" text-anchor="middle" font-size="8.6" font-weight="700" fill="{fg}">{txt}</text>')
        if idx < 3:
            parts.append(f'<line x1="490" y1="{y+24}" x2="490" y2="{y+33}" stroke="#dc2626" stroke-width="1.4"/>')
    return _svg_wrap(640, 180, "".join(parts))


def svg_c6a04_10_vs_9() -> str:
    """Comparison: why n=10 works by direct pigeonhole while n=9 needs Handshaking parity."""
    parts: list[str] = [
        '<rect x="8" y="8" width="304" height="152" rx="8" fill="#eff6ff" stroke="#93c5fd"/>',
        '<text x="160" y="25" text-anchor="middle" font-size="10.2" font-weight="800" fill="#1e3a8a">粗上界 K₁₀：直接递推 4 + 6 = 10</text>',
        '<rect x="328" y="8" width="304" height="152" rx="8" fill="#fef2f2" stroke="#fca5a5"/>',
        '<text x="480" y="25" text-anchor="middle" font-size="10.2" font-weight="800" fill="#991b1b">紧上界 K₉：奇偶强化 4 + 6 − 1 = 9</text>',
    ]
    # Left bar: 9 edges vs max safe (3 + 5 = 8)
    parts.append('<text x="24" y="48" font-size="8.6" font-weight="700" fill="#1e40af">定点 v₀ 连出 9 条边，警戒容量 = 3 + 5 = 8：</text>')
    parts.append('<rect x="24" y="58" width="90" height="22" rx="4" fill="#fecaca" stroke="#dc2626"/>')
    parts.append('<text x="69" y="72.5" text-anchor="middle" font-size="8.4" font-weight="700" fill="#991b1b">红容限 ≤ 3</text>')
    parts.append('<rect x="118" y="58" width="132" height="22" rx="4" fill="#bfdbfe" stroke="#2563eb"/>')
    parts.append('<text x="184" y="72.5" text-anchor="middle" font-size="8.4" font-weight="700" fill="#1e3a8a">蓝容限 ≤ 5</text>')
    parts.append('<rect x="254" y="58" width="42" height="22" rx="4" fill="#fef08a" stroke="#ca8a04" stroke-width="1.5"/>')
    parts.append('<text x="275" y="72.5" text-anchor="middle" font-size="8.4" font-weight="800" fill="#854d0e">+1 溢!</text>')
    parts.append('<text x="24" y="102" font-size="8.3" fill="#0f172a">• 9 &gt; 3 + 5 ⇒ 单点鸽巢直接逼爆：</text>')
    parts.append('<text x="34" y="118" font-size="8.3" font-weight="700" fill="#dc2626">d_R(v₀) ≥ 4 = R(2,4)  或</text>')
    parts.append('<text x="34" y="133" font-size="8.3" font-weight="700" fill="#2563eb">d_B(v₀) ≥ 6 = R(3,3)</text>')
    parts.append('<text x="24" y="150" font-size="8" fill="#475569">无需全局度分析，一步到位得 R(3,4) ≤ 10</text>')

    # Right bar: 8 edges == 3 + 5 exact fit
    parts.append('<text x="344" y="48" font-size="8.6" font-weight="700" fill="#991b1b">定点 v₀ 连出 8 条边，恰等于 3 + 5 = 8：</text>')
    parts.append('<rect x="344" y="58" width="102" height="22" rx="4" fill="#fecaca" stroke="#dc2626"/>')
    parts.append('<text x="395" y="72.5" text-anchor="middle" font-size="8.4" font-weight="700" fill="#991b1b">红被卡死 = 3</text>')
    parts.append('<rect x="450" y="58" width="166" height="22" rx="4" fill="#bfdbfe" stroke="#2563eb"/>')
    parts.append('<text x="533" y="72.5" text-anchor="middle" font-size="8.4" font-weight="700" fill="#1e3a8a">蓝被卡死 = 5</text>')
    parts.append('<text x="344" y="102" font-size="8.3" fill="#0f172a">• 8 = 3 + 5 ⇒ 存在唯一逃生口：全图 3-正则红子图</text>')
    parts.append('<text x="344" y="118" font-size="8.3" font-weight="700" fill="#dc2626">• 全局握手封杀：9 × 3 = 27 = 2|E_R| (奇≠偶!)</text>')
    parts.append('<text x="344" y="134" font-size="8.3" fill="#0f172a">• 条件：R(2,4)=4 与 R(3,3)=6 均为偶数</text>')
    parts.append('<text x="344" y="150" font-size="8" font-weight="700" fill="#059669">⇒ 降 1 至 R(3,4) ≤ 9，且 K₈ 反例锁死 = 9</text>')
    return _svg_wrap(640, 168, "".join(parts))


def svg_c6a05_r35() -> str:
    """K13 circulant counterexample (Red step ±1, ±5) + R(3,5)=14 upper-bound split."""
    parts: list[str] = [
        '<rect x="6" y="6" width="356" height="172" rx="8" fill="#fffbeb" stroke="#fde68a"/>',
        '<text x="184" y="22" text-anchor="middle" font-size="10.2" font-weight="800" fill="#92400e">下界 R(3,5) &gt; 13：K₁₃ 循环反例（红边步长 ±1, ±5）</text>',
        '<rect x="370" y="6" width="264" height="172" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>',
        '<text x="502" y="22" text-anchor="middle" font-size="10.2" font-weight="800" fill="#0f172a">上界 R(3,5) ≤ 5 + 9 = 14</text>',
    ]
    pts13 = _poly_pts(112, 102, 62, 13)
    # Draw Red step ±5 first (inner star, lighter crimson), then step ±1 (outer 13-gon)
    for i in range(13):
        j = (i + 5) % 13
        parts.append(f'<line x1="{pts13[i][0]:.1f}" y1="{pts13[i][1]:.1f}" x2="{pts13[j][0]:.1f}" y2="{pts13[j][1]:.1f}" stroke="#f87171" stroke-width="1.25"/>')
    for i in range(13):
        j = (i + 1) % 13
        parts.append(f'<line x1="{pts13[i][0]:.1f}" y1="{pts13[i][1]:.1f}" x2="{pts13[j][0]:.1f}" y2="{pts13[j][1]:.1f}" stroke="#dc2626" stroke-width="2.0"/>')
    for i, (px, py) in enumerate(pts13):
        parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="7.4" fill="#fff" stroke="#0f172a" stroke-width="1.2"/>')
        parts.append(f'<text x="{px:.1f}" y="{py+2.8:.1f}" text-anchor="middle" font-size="7.3" font-weight="800" fill="#0f172a">{i}</text>')

    # Difference sum-free verification box
    parts.append('<rect x="192" y="34" width="160" height="134" rx="6" fill="#ffffff" stroke="#fcd34d"/>')
    parts.append('<text x="272" y="49" text-anchor="middle" font-size="8.6" font-weight="800" fill="#92400e">Z₁₃ 红差集 D = {1, 5, 8, 12}</text>')
    parts.append('<text x="200" y="65" font-size="7.8" fill="#0f172a">• 红边 = 外13环(±1) + 星(±5)</text>')
    parts.append('<text x="200" y="79" font-size="7.8" fill="#0f172a">• 每点 d_R = 4, d_B = 8</text>')
    parts.append('<text x="200" y="95" font-size="7.8" font-weight="700" fill="#991b1b">为何无红 K₃（D 无和封）？</text>')
    parts.append('<text x="200" y="108" font-size="7.4" fill="#475569">D+D mod 13 = {0,2,3,4,6,7,9,10,11}</text>')
    parts.append('<text x="200" y="121" font-size="7.6" font-weight="700" fill="#059669">与 D = {1,5,8,12} 完全不交！</text>')
    parts.append('<text x="200" y="138" font-size="7.8" font-weight="700" fill="#1e40af">为何无蓝 K₅？</text>')
    parts.append('<text x="200" y="151" font-size="7.6" font-weight="700" fill="#059669">Python 验全 C(13,5)=1287 组</text>')
    parts.append('<text x="200" y="162" font-size="7.6" font-weight="700" fill="#059669">无红 K₃ 且无蓝 K₅ ✓</text>')

    # Right panel: K14 fixed-vertex proof
    parts.append('<rect x="382" y="34" width="240" height="32" rx="5" fill="#eff6ff" stroke="#93c5fd"/>')
    parts.append('<text x="502" y="48" text-anchor="middle" font-size="8.4" font-weight="700" fill="#1e3a8a">K₁₄ 取定点 v₀，连出 13 条边</text>')
    parts.append('<text x="502" y="60" text-anchor="middle" font-size="7.8" fill="#1e40af">13 &gt; 4 + 8 ⇒ d_R(v₀) ≥ 5 或 d_B(v₀) ≥ 9</text>')
    parts.append('<rect x="382" y="76" width="114" height="58" rx="5" fill="#fef2f2" stroke="#fca5a5"/>')
    parts.append('<text x="439" y="91" text-anchor="middle" font-size="8.2" font-weight="800" fill="#991b1b">d_R(v₀) ≥ 5</text>')
    parts.append('<text x="439" y="105" text-anchor="middle" font-size="7.5" fill="#475569">5 红邻有红边→红K₃</text>')
    parts.append('<text x="439" y="118" text-anchor="middle" font-size="7.5" fill="#2563eb">全蓝边→蓝K₅ ✓</text>')
    parts.append('<rect x="508" y="76" width="114" height="58" rx="5" fill="#eff6ff" stroke="#93c5fd"/>')
    parts.append('<text x="565" y="91" text-anchor="middle" font-size="8.2" font-weight="800" fill="#1e3a8a">d_B(v₀) ≥ 9</text>')
    parts.append('<text x="565" y="105" text-anchor="middle" font-size="7.5" fill="#475569">因 R(3,4)=9，含红K₃</text>')
    parts.append('<text x="565" y="118" text-anchor="middle" font-size="7.5" fill="#2563eb">或蓝K₄+v₀→蓝K₅ ✓</text>')
    parts.append('<rect x="382" y="142" width="240" height="28" rx="5" fill="#f1f5f9" stroke="#cbd5e1"/>')
    parts.append('<text x="502" y="159" text-anchor="middle" font-size="7.8" font-weight="700" fill="#334155">注：5 与 9 皆为奇数，奇偶定理不触发（13×4=52 偶）</text>')
    return _svg_wrap(640, 184, "".join(parts))


def svg_c6a06_r44_paley() -> str:
    """K17 Paley quadratic residue table + neighborhood graph of vertex 0."""
    qr = {1, 2, 4, 8, 9, 13, 15, 16}
    parts: list[str] = [
        '<rect x="6" y="6" width="270" height="172" rx="8" fill="#fffbeb" stroke="#fde68a"/>',
        '<text x="141" y="22" text-anchor="middle" font-size="10" font-weight="800" fill="#92400e">Paley 图 P(17)：顶点 0 的 8 个红邻</text>',
        '<rect x="284" y="6" width="350" height="172" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>',
        '<text x="459" y="22" text-anchor="middle" font-size="10" font-weight="800" fill="#0f172a">Z₁₇ 二次剩余分类表（QR₁₇ 红 / NQR₁₇ 蓝）</text>',
    ]
    # Left: 17-vertex ring highlighting vertex 0 and its 8 red neighbors
    pts17 = _poly_pts(141, 102, 62, 17)
    # Edges from 0 to QR17 in red
    x0, y0 = pts17[0]
    for r in sorted(qr):
        xr, yr = pts17[r]
        parts.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{xr:.1f}" y2="{yr:.1f}" stroke="#dc2626" stroke-width="1.45"/>')
    # Also draw red edges INSIDE N_R(0) to show it is C8-like / triangle-free!
    qr_list = sorted(qr)
    for i in range(len(qr_list)):
        for j in range(i + 1, len(qr_list)):
            u, v = qr_list[i], qr_list[j]
            if (v - u) % 17 in qr:
                parts.append(f'<line x1="{pts17[u][0]:.1f}" y1="{pts17[u][1]:.1f}" x2="{pts17[v][0]:.1f}" y2="{pts17[v][1]:.1f}" stroke="#f59e0b" stroke-width="1.2" stroke-dasharray="3,2"/>')
    for i, (px, py) in enumerate(pts17):
        if i == 0:
            fill, st, fg = "#dc2626", "#7f1d1d", "#ffffff"
        elif i in qr:
            fill, st, fg = "#fee2e2", "#dc2626", "#991b1b"
        else:
            fill, st, fg = "#eff6ff", "#3b82f6", "#1e40af"
        parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="7.2" fill="{fill}" stroke="{st}" stroke-width="1.2"/>')
        parts.append(f'<text x="{px:.1f}" y="{py+2.6:.1f}" text-anchor="middle" font-size="6.9" font-weight="800" fill="{fg}">{i}</text>')
    parts.append('<text x="141" y="173" text-anchor="middle" font-size="7.4" fill="#78350f">实红=0连红邻，虚橙=红邻内部红边（不含 K₃！）</text>')

    # Right: residue squares table x=1..8 -> x^2 mod 17
    parts.append('<text x="296" y="42" font-size="8.2" font-weight="700" fill="#0f172a">平方生成二次剩余（对称：(-x)² ≡ x² mod 17）：</text>')
    # Mini grid of x=1..8
    cell_w = 39
    x_start = 304
    parts.append(f'<rect x="{x_start-12}" y="49" width="22" height="20" fill="#e2e8f0" stroke="#94a3b8"/>')
    parts.append(f'<text x="{x_start-1}" y="62" text-anchor="middle" font-size="8" font-weight="700" fill="#334155">x</text>')
    parts.append(f'<rect x="{x_start-12}" y="69" width="22" height="20" fill="#fee2e2" stroke="#fca5a5"/>')
    parts.append(f'<text x="{x_start-1}" y="82" text-anchor="middle" font-size="7.8" font-weight="700" fill="#991b1b">x²</text>')
    for idx, x in enumerate(range(1, 9)):
        cx = x_start + 10 + idx * cell_w
        sq = (x * x) % 17
        parts.append(f'<rect x="{cx}" y="49" width="{cell_w}" height="20" fill="#ffffff" stroke="#cbd5e1"/>')
        parts.append(f'<text x="{cx+cell_w/2:.1f}" y="62" text-anchor="middle" font-size="8" font-weight="700" fill="#0f172a">±{x}</text>')
        parts.append(f'<rect x="{cx}" y="69" width="{cell_w}" height="20" fill="#fef2f2" stroke="#fca5a5"/>')
        parts.append(f'<text x="{cx+cell_w/2:.1f}" y="82" text-anchor="middle" font-size="8.2" font-weight="800" fill="#b91c1c">{sq}</text>')
    # QR and NQR badges
    parts.append('<rect x="294" y="98" width="328" height="23" rx="4" fill="#fef2f2" stroke="#fca5a5"/>')
    parts.append('<text x="458" y="113" text-anchor="middle" font-size="8.2" font-weight="700" fill="#991b1b">红差 QR₁₇ = {1, 2, 4, 8, 9, 13, 15, 16}（−1≡16∈QR，无向对称）</text>')
    parts.append('<rect x="294" y="125" width="328" height="23" rx="4" fill="#eff6ff" stroke="#93c5fd"/>')
    parts.append('<text x="458" y="140" text-anchor="middle" font-size="8.2" font-weight="700" fill="#1e3a8a">蓝差 NQR₁₇ = {3, 5, 6, 7, 10, 11, 12, 14}（乘 3 同构自补！）</text>')
    parts.append('<text x="458" y="166" text-anchor="middle" font-size="8.2" font-weight="800" fill="#059669">Python 验全 C(17,4)=2380 组：零红 K₄ 且零蓝 K₄ ⇒ R(4,4) = 18 ✓</text>')
    return _svg_wrap(640, 184, "".join(parts))


def svg_c6a07_r333() -> str:
    """R(3,3,3;2)=17 proof + isomorphism with 1-16 3-partition + F16 K16 lower bound."""
    defs = _arrow_defs("c6a07")
    parts: list[str] = [
        '<rect x="6" y="6" width="322" height="168" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>',
        '<text x="167" y="22" text-anchor="middle" font-size="10" font-weight="800" fill="#0f172a">上界 R(3,3,3;2) ≤ 17：定点 16 边三色降维</text>',
        '<rect x="336" y="6" width="298" height="168" rx="8" fill="#f0fdf4" stroke="#86efac"/>',
        '<text x="485" y="22" text-anchor="middle" font-size="10" font-weight="800" fill="#166534">与 1–16 三划分同构 &amp; F₁₆ 下界 K₁₆</text>',
    ]
    # Left: v0 -> 3 color bundles -> 6 Red neighbors -> K6 (Blue/Green)
    parts.append('<circle cx="42" cy="94" r="14" fill="#fee2e2" stroke="#dc2626" stroke-width="1.8"/>')
    parts.append('<text x="42" y="98" text-anchor="middle" font-size="10" font-weight="800" fill="#991b1b">v₀</text>')
    # 3 arrows out
    parts.append('<line x1="56" y1="86" x2="120" y2="54" stroke="#dc2626" stroke-width="2.2" marker-end="url(#c6a07-r)"/>')
    parts.append('<line x1="56" y1="94" x2="120" y2="104" stroke="#2563eb" stroke-width="1.4" stroke-dasharray="3,2" marker-end="url(#c6a07-b)"/>')
    parts.append('<line x1="56" y1="102" x2="120" y2="142" stroke="#059669" stroke-width="1.4" stroke-dasharray="3,2" marker-end="url(#c6a07-g)"/>')
    parts.append('<text x="72" y="61" font-size="7.8" font-weight="800" fill="#dc2626">≥⌈16/3⌉=6</text>')
    parts.append('<text x="82" y="114" font-size="7.5" fill="#2563eb">蓝邻</text>')
    parts.append('<text x="80" y="142" font-size="7.5" fill="#059669">绿邻</text>')
    # K6 box for Red neighbors
    parts.append('<rect x="124" y="34" width="194" height="72" rx="6" fill="#fef2f2" stroke="#fca5a5"/>')
    parts.append('<text x="221" y="49" text-anchor="middle" font-size="8.5" font-weight="800" fill="#991b1b">红邻子集 S（|S| ≥ 6）</text>')
    parts.append('<text x="132" y="65" font-size="7.9" fill="#0f172a">① 若 S 内有红边 uv ⇒ 红△ v₀uv</text>')
    parts.append('<text x="132" y="80" font-size="7.9" fill="#1e40af">② 若 S 内全为蓝/绿二色边：</text>')
    parts.append('<text x="132" y="95" font-size="8" font-weight="800" fill="#059669">   因 |S| ≥ 6 = R(3,3) ⇒ 蓝或绿 K₃！</text>')
    # Summary bar
    parts.append('<rect x="124" y="116" width="194" height="46" rx="6" fill="#ffffff" stroke="#cbd5e1"/>')
    parts.append('<text x="221" y="133" text-anchor="middle" font-size="8.2" font-weight="700" fill="#0f172a">降维链条：17 点 → 16 边 ÷ 3 色</text>')
    parts.append('<text x="221" y="149" text-anchor="middle" font-size="8.2" font-weight="800" fill="#dc2626">→ 6 点 (二色) = R(3,3) → 单色 K₃</text>')

    # Right: isomorphism {0,1,...,16} with |i-j| -> color(x)
    parts.append('<rect x="348" y="34" width="274" height="72" rx="6" fill="#ffffff" stroke="#86efac"/>')
    parts.append('<text x="485" y="49" text-anchor="middle" font-size="8.5" font-weight="800" fill="#166534">差值染色同构：{1..16} 三划分 ↪ K₁₇</text>')
    # Triangle i < j < k
    ti, tj, tk = (380, 92), (446, 62), (512, 92)
    parts.append(f'<polygon points="{ti[0]},{ti[1]} {tj[0]},{tj[1]} {tk[0]},{tk[1]}" fill="#dcfce7" stroke="#059669" stroke-width="1.8"/>')
    for (x, y), lbl in zip([ti, tj, tk], ["i", "j", "k"]):
        parts.append(f'<circle cx="{x}" cy="{y}" r="8.5" fill="#fff" stroke="#166534" stroke-width="1.4"/>')
        parts.append(f'<text x="{x}" y="{y+3}" text-anchor="middle" font-size="8.5" font-weight="800" fill="#14532d">{lbl}</text>')
    parts.append('<text x="405" y="72" font-size="7.5" font-weight="700" fill="#15803d">x=j−i</text>')
    parts.append('<text x="483" y="72" font-size="7.5" font-weight="700" fill="#15803d">y=k−j</text>')
    parts.append('<text x="446" y="102" text-anchor="middle" font-size="7.5" font-weight="700" fill="#15803d">z=k−i=x+y</text>')
    parts.append('<text x="572" y="75" text-anchor="middle" font-size="7.8" font-weight="700" fill="#0f172a">同色△ ⇔</text>')
    parts.append('<text x="572" y="89" text-anchor="middle" font-size="8" font-weight="800" fill="#dc2626">x + y = z</text>')

    # Lower bound K16 via F16
    parts.append('<rect x="348" y="114" width="274" height="50" rx="6" fill="#fffbeb" stroke="#fcd34d"/>')
    parts.append('<text x="485" y="129" text-anchor="middle" font-size="8.3" font-weight="800" fill="#92400e">下界 R(3,3,3;2) &gt; 16（有限域 F₁₆ 立方陪集）</text>')
    parts.append('<text x="485" y="143" text-anchor="middle" font-size="7.6" fill="#475569">边 uv 染 (u⊕v) 所属 3 个无和陪集（每集 5 元）</text>')
    parts.append('<text x="485" y="156" text-anchor="middle" font-size="7.8" font-weight="800" fill="#059669">Python 验 K₁₆ 全 C(16,3)=560 组零单色△ ✓</text>')
    return _svg_wrap(640, 180, "".join(parts), defs)


def svg_c6a08_r334_gen3() -> str:
    """General 3-color recurrence tree + numeric instantiation for R(3,3,3) and R(3,3,4)."""
    defs = _arrow_defs("c6a08")
    parts: list[str] = [
        '<rect x="6" y="6" width="628" height="164" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>',
        '<text x="320" y="22" text-anchor="middle" font-size="10.2" font-weight="800" fill="#0f172a">三色一般递推 R(p,q,r;2) ≤ a + b + c − 1（a=R(p−1,q,r), b=R(p,q−1,r), c=R(p,q,r−1)）</text>',
    ]
    # Root node v0
    parts.append('<rect x="20" y="64" width="128" height="52" rx="6" fill="#fef2f2" stroke="#dc2626" stroke-width="1.5"/>')
    parts.append('<text x="84" y="83" text-anchor="middle" font-size="9" font-weight="800" fill="#991b1b">K_N 取定点 v₀</text>')
    parts.append('<text x="84" y="97" text-anchor="middle" font-size="8" fill="#7f1d1d">N = a + b + c − 1</text>')
    parts.append('<text x="84" y="109" text-anchor="middle" font-size="7.6" fill="#475569">连出 (a−1)+(b−1)+(c−1)+1 边</text>')

    branches = [
        (46, "#fef2f2", "#fca5a5", "#dc2626", "c6a08-r", "红邻 ≥ a = R(p−1,q,r)", "红K_{p-1}+v₀→红K_p 或蓝K_q/绿K_r"),
        (90, "#eff6ff", "#93c5fd", "#2563eb", "c6a08-b", "蓝邻 ≥ b = R(p,q−1,r)", "蓝K_{q-1}+v₀→蓝K_q 或红K_p/绿K_r"),
        (134, "#f0fdf4", "#86efac", "#059669", "c6a08-g", "绿邻 ≥ c = R(p,q,r−1)", "绿K_{r-1}+v₀→绿K_r 或红K_p/蓝K_q"),
    ]
    for cy, bg, bd, st, mk, t1, t2 in branches:
        parts.append(f'<line x1="148" y1="90" x2="198" y2="{cy}" stroke="{st}" stroke-width="1.8" marker-end="url(#{mk})"/>')
        parts.append(f'<rect x="202" y="{cy-16}" width="212" height="32" rx="5" fill="{bg}" stroke="{bd}"/>')
        parts.append(f'<text x="308" y="{cy-3}" text-anchor="middle" font-size="8.2" font-weight="800" fill="{st}">{t1}</text>')
        parts.append(f'<text x="308" y="{cy+10}" text-anchor="middle" font-size="7.4" fill="#334155">{t2}</text>')

    # Right numerical summary card
    parts.append('<rect x="428" y="36" width="194" height="122" rx="6" fill="#ffffff" stroke="#cbd5e1"/>')
    parts.append('<text x="525" y="52" text-anchor="middle" font-size="8.8" font-weight="800" fill="#0f172a">典型数值代入对照</text>')
    parts.append('<rect x="438" y="60" width="174" height="36" rx="4" fill="#f0fdf4" stroke="#86efac"/>')
    parts.append('<text x="525" y="74" text-anchor="middle" font-size="8.1" font-weight="800" fill="#166534">R(3,3,3) ≤ 6+6+6−1 = 17</text>')
    parts.append('<text x="525" y="88" text-anchor="middle" font-size="7.4" fill="#15803d">（精确值 = 17，递推一次打满！）</text>')
    parts.append('<rect x="438" y="104" width="174" height="46" rx="4" fill="#fffbeb" stroke="#fcd34d"/>')
    parts.append('<text x="525" y="118" text-anchor="middle" font-size="8.1" font-weight="800" fill="#92400e">R(3,3,4) ≤ 9+9+17−1 = 34</text>')
    parts.append('<text x="525" y="131" text-anchor="middle" font-size="7.3" fill="#78350f">基本递推上界 34（已知精确值 = 30，</text>')
    parts.append('<text x="525" y="142" text-anchor="middle" font-size="7.3" fill="#78350f">30 是计算机精算紧界，满足 30 ≤ 34）</text>')
    return _svg_wrap(640, 176, "".join(parts), defs)


def svg_c6a09_rec_general() -> str:
    """General 2-color recursion R(p,q) <= R(p-1,q) + R(p,q-1) diagram."""
    defs = _arrow_defs("c6a09")
    parts: list[str] = [
        '<rect x="6" y="6" width="628" height="162" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>',
        '<text x="320" y="22" text-anchor="middle" font-size="10.2" font-weight="800" fill="#0f172a">Ramsey 基本递推 R(p,q) ≤ R(p−1,q) + R(p,q−1) 的定点归纳拆解</text>',
        '<circle cx="62" cy="96" r="18" fill="#fef3c7" stroke="#d97706" stroke-width="2"/>',
        '<text x="62" y="94" text-anchor="middle" font-size="9.5" font-weight="800" fill="#78350f">v₀</text>',
        '<text x="62" y="106" text-anchor="middle" font-size="7.2" fill="#92400e">N−1 边</text>',
        '<line x1="80" y1="86" x2="162" y2="62" stroke="#dc2626" stroke-width="2.2" marker-end="url(#c6a09-r)"/>',
        '<line x1="80" y1="106" x2="162" y2="128" stroke="#2563eb" stroke-width="2.2" marker-end="url(#c6a09-b)"/>',
        '<text x="118" y="65" text-anchor="middle" font-size="8" font-weight="800" fill="#dc2626">d_R ≥ a</text>',
        '<text x="118" y="130" text-anchor="middle" font-size="8" font-weight="800" fill="#2563eb">d_B ≥ b</text>',
        # Upper branch
        '<rect x="168" y="36" width="234" height="50" rx="6" fill="#fef2f2" stroke="#fca5a5"/>',
        '<text x="285" y="51" text-anchor="middle" font-size="8.6" font-weight="800" fill="#991b1b">分支一：红邻集 |N_R(v₀)| ≥ a = R(p−1,q)</text>',
        '<text x="285" y="66" text-anchor="middle" font-size="8" fill="#0f172a">归纳假设 ⇒ N_R 内含 红K_{p−1} 或 蓝K_q</text>',
        '<text x="285" y="79" text-anchor="middle" font-size="8" font-weight="700" fill="#dc2626">红K_{p−1} ∪ {v₀} = 红K_p；或直接得蓝K_q ✓</text>',
        # Lower branch
        '<rect x="168" y="102" width="234" height="50" rx="6" fill="#eff6ff" stroke="#93c5fd"/>',
        '<text x="285" y="117" text-anchor="middle" font-size="8.6" font-weight="800" fill="#1e3a8a">分支二：蓝邻集 |N_B(v₀)| ≥ b = R(p,q−1)</text>',
        '<text x="285" y="132" text-anchor="middle" font-size="8" fill="#0f172a">归纳假设 ⇒ N_B 内含 红K_p 或 蓝K_{q−1}</text>',
        '<text x="285" y="145" text-anchor="middle" font-size="8" font-weight="700" fill="#2563eb">直接得红K_p；或 蓝K_{q−1} ∪ {v₀} = 蓝K_q ✓</text>',
        # Right base-cases card
        '<rect x="418" y="36" width="204" height="116" rx="6" fill="#ffffff" stroke="#cbd5e1"/>',
        '<text x="520" y="52" text-anchor="middle" font-size="8.8" font-weight="800" fill="#0f172a">四大基例与边界锚点</text>',
        '<text x="428" y="70" font-size="8.1" fill="#0f172a">• R(p, 1) = R(1, q) = 1</text>',
        '<text x="428" y="86" font-size="8.1" fill="#0f172a">• R(p, 2) = p，R(2, q) = q</text>',
        '<text x="428" y="102" font-size="8.1" fill="#0f172a">• 对称性：R(p, q) = R(q, p)</text>',
        '<text x="428" y="120" font-size="8" font-weight="700" fill="#b45309">鸽巢临界：N − 1 = (a−1)+(b−1)+1</text>',
        '<text x="428" y="136" font-size="8" font-weight="800" fill="#059669">⇒ 必有 d_R ≥ a 或 d_B ≥ b</text>',
    ]
    return _svg_wrap(640, 174, "".join(parts), defs)


def svg_c6a10_parity() -> str:
    """Parity Strengthening Theorem: truth table of (a,b) parity + odd*odd Handshaking lock."""
    parts: list[str] = [
        '<rect x="6" y="6" width="332" height="162" rx="8" fill="#fef2f2" stroke="#fca5a5"/>',
        '<text x="172" y="22" text-anchor="middle" font-size="10" font-weight="800" fill="#991b1b">握手定理奇偶锁（a, b 同偶 ⇒ 减 1）</text>',
        '<rect x="346" y="6" width="288" height="162" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>',
        '<text x="490" y="22" text-anchor="middle" font-size="10" font-weight="800" fill="#0f172a">四种奇偶组合真值表</text>',
    ]
    # Left flow
    boxes = [
        ("令 N = a + b − 1（偶 + 偶 − 1 = 奇数）", "#fff", "#fca5a5", "#0f172a"),
        ("若逃脱：每点 d_R ≤ a−1，d_B ≤ b−1", "#fff", "#fca5a5", "#0f172a"),
        ("因 d_R+d_B = N−1 = (a−1)+(b−1) ⇒ 全点 d_R = a−1 (奇)", "#fffbeb", "#f59e0b", "#92400e"),
        ("∑ d_R = N·(a−1) = 奇 × 奇 = 奇 ≠ 2|E_R| (偶) 矛盾!", "#fee2e2", "#dc2626", "#991b1b"),
    ]
    for idx, (t, bg, bd, fg) in enumerate(boxes):
        y = 33 + idx * 32
        parts.append(f'<rect x="18" y="{y}" width="308" height="24" rx="4" fill="{bg}" stroke="{bd}" stroke-width="1.1"/>')
        parts.append(f'<text x="172" y="{y+15.2}" text-anchor="middle" font-size="8.2" font-weight="700" fill="{fg}">{t}</text>')

    # Right truth table
    headers = ["a=R(p−1,q)", "b=R(p,q−1)", "N=a+b−1", "N(a−1)", "可减1?"]
    xs = [354, 412, 470, 524, 578]
    ws = [58, 58, 54, 54, 48]
    for x, w, h in zip(xs, ws, headers):
        parts.append(f'<rect x="{x}" y="34" width="{w}" height="22" fill="#e2e8f0" stroke="#94a3b8"/>')
        parts.append(f'<text x="{x+w/2:.1f}" y="48.5" text-anchor="middle" font-size="7.6" font-weight="800" fill="#0f172a">{h}</text>')
    rows = [
        ("偶", "偶", "奇", "奇×奇=奇", "✓ 必减1", "#dcfce7", "#166534"),
        ("偶", "奇", "偶", "偶×奇=偶", "✗ 不能", "#ffffff", "#64748b"),
        ("奇", "偶", "偶", "偶×偶=偶", "✗ 不能", "#ffffff", "#64748b"),
        ("奇", "奇", "奇", "奇×偶=偶", "✗ 不能", "#ffffff", "#64748b"),
    ]
    for r_idx, (*cells, bg, fg) in enumerate(rows):
        y = 56 + r_idx * 24
        for c_idx, val in enumerate(cells):
            parts.append(f'<rect x="{xs[c_idx]}" y="{y}" width="{ws[c_idx]}" height="24" fill="{bg}" stroke="#cbd5e1"/>')
            fw = "800" if r_idx == 0 else "600"
            parts.append(f'<text x="{xs[c_idx]+ws[c_idx]/2:.1f}" y="{y+15.2}" text-anchor="middle" font-size="7.8" font-weight="{fw}" fill="{fg}">{val}</text>')
    parts.append('<text x="490" y="161" text-anchor="middle" font-size="7.6" font-weight="700" fill="#334155">例：(3,4) 4,6皆偶→9；(3,5) 5,9皆奇→14；(4,5) 14,18皆偶→≤31</text>')
    return _svg_wrap(640, 174, "".join(parts))


def svg_c6a11_binomial_grid() -> str:
    """Pascal grid comparing Binomial bound C(p+q-2, p-1) vs Exact R(p,q) for 2<=p,q<=5."""
    exact = {
        (2, 2): 2, (2, 3): 3, (2, 4): 4, (2, 5): 5, (2, 6): 6,
        (3, 2): 3, (3, 3): 6, (3, 4): 9, (3, 5): 14, (3, 6): 18,
        (4, 2): 4, (4, 3): 9, (4, 4): 18, (4, 5): 25, (4, 6): "36–41",
        (5, 2): 5, (5, 3): 14, (5, 4): 25, (5, 5): "43–48", (5, 6): "58–85",
    }
    parts: list[str] = [
        '<rect x="6" y="6" width="628" height="172" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>',
        '<text x="320" y="22" text-anchor="middle" font-size="10.2" font-weight="800" fill="#0f172a">二项式上界 C(p+q−2, p−1)（左上蓝）与精确值 R(p,q)（右下红）对照网格</text>',
    ]
    x0, y0, cw, ch = 84, 34, 96, 28
    # Header row q=2..6
    parts.append(f'<rect x="20" y="{y0}" width="64" height="22" fill="#1e293b" stroke="#0f172a"/>')
    parts.append(f'<text x="52" y="{y0+14.5}" text-anchor="middle" font-size="8.2" font-weight="800" fill="#fff">p \\ q</text>')
    for j, q in enumerate(range(2, 7)):
        x = x0 + j * cw
        parts.append(f'<rect x="{x}" y="{y0}" width="{cw}" height="22" fill="#e2e8f0" stroke="#94a3b8"/>')
        parts.append(f'<text x="{x+cw/2:.1f}" y="{y0+14.5}" text-anchor="middle" font-size="8.5" font-weight="800" fill="#0f172a">q = {q}</text>')
    for i, p in enumerate(range(2, 6)):
        y = y0 + 22 + i * ch
        parts.append(f'<rect x="20" y="{y}" width="64" height="{ch}" fill="#e2e8f0" stroke="#94a3b8"/>')
        parts.append(f'<text x="52" y="{y+17.5}" text-anchor="middle" font-size="8.5" font-weight="800" fill="#0f172a">p = {p}</text>')
        for j, q in enumerate(range(2, 7)):
            x = x0 + j * cw
            b_ub = math.comb(p + q - 2, p - 1)
            ex = exact[(p, q)]
            is_eq = isinstance(ex, int) and ex == b_ub
            bg = "#dcfce7" if is_eq else ("#fffbeb" if isinstance(ex, int) else "#f1f5f9")
            parts.append(f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" fill="{bg}" stroke="#cbd5e1"/>')
            parts.append(f'<text x="{x+7}" y="{y+11.5}" font-size="7.6" font-weight="700" fill="#1d4ed8">上界 {b_ub}</text>')
            parts.append(f'<text x="{x+cw-7}" y="{y+23}" text-anchor="end" font-size="8.3" font-weight="800" fill="#b91c1c">R={ex}</text>')
    parts.append('<text x="320" y="172" text-anchor="middle" font-size="7.8" fill="#475569">绿格：R(p,q) = C(p+q−2,p−1) 取等（如 R(3,3)=6）；黄格：精确已知但严小于二项式上界（如 R(3,4)=9 &lt; 10, R(4,4)=18 &lt; 20）</text>')
    return _svg_wrap(640, 184, "".join(parts))


def svg_c6a12_rk1() -> str:
    """Alarm-line bar chart for R(p1,...,pk; 1) = sum(pi-1) + 1 with concrete R(3,5,4;1)=10."""
    parts: list[str] = [
        '<rect x="6" y="6" width="628" height="164" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>',
        '<text x="320" y="22" text-anchor="middle" font-size="10.2" font-weight="800" fill="#0f172a">推广 Ramsey 数 R(p₁,…,p_k; 1) = ∑(p_i − 1) + 1：警戒线满载与 +1 溢出图（示例 R(3,5,4;1)=10）</text>',
    ]
    # 3 buckets: Red p1=3 (alarm 2), Blue p2=5 (alarm 4), Green p3=4 (alarm 3)
    buckets = [
        (46, "色 1（红）", 3, "#dc2626", "#fecaca", "#fef2f2"),
        (216, "色 2（蓝）", 5, "#2563eb", "#bfdbfe", "#eff6ff"),
        (386, "色 3（绿）", 4, "#059669", "#a7f3d0", "#f0fdf4"),
    ]
    base_y = 146
    unit_h = 19
    for bx, name, pi, st, fill, bg in buckets:
        parts.append(f'<rect x="{bx}" y="{base_y - pi*unit_h}" width="118" height="{pi*unit_h}" rx="4" fill="{bg}" stroke="{st}" stroke-width="1.4"/>')
        # Filled alarm line cells (pi - 1)
        for u in range(pi - 1):
            cy = base_y - (u + 1) * unit_h + 2
            parts.append(f'<rect x="{bx+8}" y="{cy}" width="102" height="{unit_h-4}" rx="3" fill="{fill}" stroke="{st}" stroke-width="0.9"/>')
            parts.append(f'<text x="{bx+59}" y="{cy+11}" text-anchor="middle" font-size="7.8" font-weight="700" fill="#0f172a">元素 #{u+1}</text>')
        # Top threshold slot (dashed)
        ty = base_y - pi * unit_h + 2
        parts.append(f'<rect x="{bx+8}" y="{ty}" width="102" height="{unit_h-4}" rx="3" fill="#ffffff" stroke="{st}" stroke-width="1.2" stroke-dasharray="3,2"/>')
        parts.append(f'<text x="{bx+59}" y="{ty+11}" text-anchor="middle" font-size="7.6" font-weight="800" fill="{st}">达标槽 p={pi}</text>')
        parts.append(f'<text x="{bx+59}" y="161" text-anchor="middle" font-size="8.3" font-weight="800" fill="{st}">{name}：警戒 {pi-1}</text>')

    # Right summary & +1 pigeon box
    parts.append('<rect x="522" y="42" width="100" height="104" rx="6" fill="#fef3c7" stroke="#d97706" stroke-width="1.6"/>')
    parts.append('<text x="572" y="60" text-anchor="middle" font-size="8.6" font-weight="800" fill="#92400e">第 N 个鸽子</text>')
    parts.append('<circle cx="572" cy="84" r="14" fill="#f59e0b" stroke="#78350f" stroke-width="1.5"/>')
    parts.append('<text x="572" y="88" text-anchor="middle" font-size="10" font-weight="900" fill="#ffffff">+1</text>')
    parts.append('<text x="572" y="112" text-anchor="middle" font-size="7.6" fill="#78350f">满载=2+4+3=9</text>')
    parts.append('<text x="572" y="125" text-anchor="middle" font-size="7.8" font-weight="800" fill="#b91c1c">第 10 个必压垮</text>')
    parts.append('<text x="572" y="137" text-anchor="middle" font-size="7.8" font-weight="800" fill="#b91c1c">至少一个达标槽！</text>')
    return _svg_wrap(640, 176, "".join(parts))


# --- C6B-1 SVGs: Colored Tiles Grids (6 single problems) ---


def _draw_tile_matrix(
    x0: float,
    y0: float,
    cols: list[str],
    cw: float,
    ch: float,
    highlight_rect: tuple[int, int, int, int] | None = None,
    col_labels: list[str] | None = None,
) -> str:
    cmap = {
        "R": ("#fecaca", "#dc2626", "#991b1b"),
        "B": ("#bfdbfe", "#2563eb", "#1e3a8a"),
        "G": ("#a7f3d0", "#059669", "#065f46"),
    }
    out: list[str] = []
    r = len(cols[0])
    m = len(cols)
    for c_idx, col in enumerate(cols):
        cx = x0 + c_idx * cw
        for r_idx, ch_c in enumerate(col):
            cy = y0 + r_idx * ch
            bg, st, fg = cmap[ch_c]
            out.append(f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{cw-2:.1f}" height="{ch-2:.1f}" rx="3" fill="{bg}" stroke="{st}" stroke-width="1.1"/>')
            fs = 8.8 if cw >= 20 else 7.2
            out.append(f'<text x="{cx+(cw-2)/2:.1f}" y="{cy+(ch-2)/2+3.1:.1f}" text-anchor="middle" font-size="{fs}" font-weight="800" fill="{fg}">{ch_c}</text>')
        lbl = col_labels[c_idx] if col_labels else f"C{c_idx+1}"
        out.append(f'<text x="{cx+(cw-2)/2:.1f}" y="{y0 + r*ch + 11:.1f}" text-anchor="middle" font-size="{7.4 if cw>=20 else 6.4}" fill="#475569">{lbl}</text>')
    if highlight_rect is not None:
        r1, r2, c1, c2 = highlight_rect
        for rr in (r1, r2):
            for cc in (c1, c2):
                hx = x0 + cc * cw
                hy = y0 + rr * ch
                out.append(f'<rect x="{hx-1:.1f}" y="{hy-1:.1f}" width="{cw:.1f}" height="{ch:.1f}" rx="3.5" fill="none" stroke="#0f172a" stroke-width="2.1"/>')
        x1 = x0 + c1 * cw + (cw - 2) / 2
        x2 = x0 + c2 * cw + (cw - 2) / 2
        y1 = y0 + r1 * ch + (ch - 2) / 2
        y2 = y0 + r2 * ch + (ch - 2) / 2
        out.append(f'<rect x="{x1:.1f}" y="{y1:.1f}" width="{x2-x1:.1f}" height="{y2-y1:.1f}" fill="none" stroke="#0f172a" stroke-width="1.5" stroke-dasharray="4,2"/>')
    return "".join(out)


def svg_c6b01_tiles_3x7(tiles: dict[str, Any]) -> str:
    c3x6 = tiles["c3x6"]
    c3x7 = c3x6 + ["RRB"]
    tags = ["R12", "R13", "R23", "B12", "B13", "B23"]
    parts = [
        '<rect x="6" y="6" width="302" height="158" rx="8" fill="#fffbeb" stroke="#fde68a"/>',
        '<text x="157" y="23" text-anchor="middle" font-size="9.8" font-weight="800" fill="#92400e">临界反例 3×6：6 列恰用尽 6 个标签（0 个矩形）</text>',
        _draw_tile_matrix(28, 36, c3x6, 43, 30, None, tags),
        '<text x="157" y="154" text-anchor="middle" font-size="8" font-weight="700" fill="#059669">Python 验 3×6 全部 C(3,2)C(6,2)=45 子矩形：0 个同色 ✓</text>',
        '<rect x="316" y="6" width="318" height="158" rx="8" fill="#fef2f2" stroke="#fca5a5"/>',
        '<text x="475" y="23" text-anchor="middle" font-size="9.8" font-weight="800" fill="#991b1b">第 7 列（3×7）必撞重复标签 ⇒ 同色四角矩形</text>',
        _draw_tile_matrix(330, 36, c3x7, 41, 30, (0, 1, 0, 6), tags + ["R12!"]),
        '<text x="475" y="154" text-anchor="middle" font-size="8" font-weight="700" fill="#b91c1c">C1 与 C7 共享标签 (R,{1,2}) ⇒ 黑框锁死红矩形！</text>',
    ]
    return _svg_wrap(640, 170, "".join(parts))


def svg_c6b02_tiles_3x9(tiles: dict[str, Any]) -> str:
    c3x9 = tiles["c3x9_min"]
    lbls = ["R12", "R12", "R13", "R13", "R23", "R23", "B12", "B13", "B23"]
    parts = [
        '<rect x="6" y="6" width="406" height="160" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>',
        '<text x="209" y="23" text-anchor="middle" font-size="9.8" font-weight="800" fill="#0f172a">2 色 3×9 极值矩阵（恰含 3 个同色矩形，达到最紧下界 3！）</text>',
        _draw_tile_matrix(22, 36, c3x9, 42, 30, (0, 1, 0, 1), lbls),
        '<text x="209" y="155" text-anchor="middle" font-size="7.9" fill="#334155">标签计数 (2,2,2,1,1,1) ⇒ C(2,2)+C(2,2)+C(2,2) = 3 个同色矩形</text>',
        '<rect x="420" y="6" width="214" height="160" rx="8" fill="#eff6ff" stroke="#93c5fd"/>',
        '<text x="527" y="23" text-anchor="middle" font-size="9.6" font-weight="800" fill="#1e3a8a">两种证法精度对比</text>',
        '<rect x="432" y="34" width="190" height="54" rx="5" fill="#ffffff" stroke="#93c5fd"/>',
        '<text x="527" y="49" text-anchor="middle" font-size="8.2" font-weight="800" fill="#1e40af">证法一（PPT4 速杀：8 抽屉）</text>',
        '<text x="527" y="63" text-anchor="middle" font-size="7.7" fill="#334155">2³=8 列型，9 列必有 2 列全同</text>',
        '<text x="527" y="76" text-anchor="middle" font-size="7.7" fill="#334155">每列有同色对 ⇒ 立即得 ≥1 矩形</text>',
        '<rect x="432" y="96" width="190" height="60" rx="5" fill="#fef2f2" stroke="#fca5a5"/>',
        '<text x="527" y="111" text-anchor="middle" font-size="8.2" font-weight="800" fill="#991b1b">证法二（6 标签凸性强化）</text>',
        '<text x="527" y="125" text-anchor="middle" font-size="7.7" fill="#334155">9 列贡献 ≥9 对入 6 个标签槽</text>',
        '<text x="527" y="138" text-anchor="middle" font-size="7.7" font-weight="700" fill="#dc2626">∑ C(c_i, 2) ≥ 3×C(2,2) = 3！</text>',
        '<text x="527" y="150" text-anchor="middle" font-size="7.4" fill="#059669">Python 验左图恰 3 个 ✓</text>',
    ]
    return _svg_wrap(640, 172, "".join(parts))


def svg_c6b03_tiles_2x5_trap(tiles: dict[str, Any]) -> str:
    parts = [
        '<rect x="6" y="6" width="308" height="156" rx="8" fill="#fef2f2" stroke="#fca5a5"/>',
        '<text x="160" y="23" text-anchor="middle" font-size="9.6" font-weight="800" fill="#991b1b">高危陷阱反例：2×5（甚至 2×100）可零同色矩形！</text>',
        _draw_tile_matrix(42, 40, tiles["c2x5_trap"], 48, 34, None, ["RB", "RB", "RB", "RB", "RB"]),
        '<text x="160" y="136" text-anchor="middle" font-size="8.1" font-weight="700" fill="#b91c1c">第 1 行全红、第 2 行全蓝：每列无同色对</text>',
        '<text x="160" y="150" text-anchor="middle" font-size="8" font-weight="800" fill="#059669">⇒ 虽有 5 列全相同，但同色四角矩形 = 0！</text>',
        '<rect x="322" y="6" width="312" height="156" rx="8" fill="#eff6ff" stroke="#93c5fd"/>',
        '<text x="478" y="23" text-anchor="middle" font-size="9.6" font-weight="800" fill="#1e3a8a">正确命题：2×5 必有 2 列完全相同（4 列反例）</text>',
        _draw_tile_matrix(364, 40, tiles["c2x4_distinct"], 56, 34, None, ["型1", "型2", "型3", "型4"]),
        '<text x="478" y="136" text-anchor="middle" font-size="8.1" font-weight="700" fill="#1e40af">2² = 4 种列型，5 列必撞 2 列全同（⌈5/4⌉=2）</text>',
        '<text x="478" y="150" text-anchor="middle" font-size="8" fill="#475569">铁律：c 色要逼同色矩形，行数必须 r ≥ c + 1！</text>',
    ]
    return _svg_wrap(640, 168, "".join(parts))


def svg_c6b04_tiles_5x5(tiles: dict[str, Any]) -> str:
    # Show 3 majority-Red rows inside 5x5 with 9 Red cells distributed (2,2,2,2,1) -> 4 col pairs > C(3,2)=3
    sub3x5 = ["RRB", "RBR", "BRR", "RRB", "RBB"]
    # Wait: col sums of R: C1=2(1,2), C2=2(1,3), C3=2(2,3), C4=2(1,2) -> collision (1,2) in C1 & C4!
    # Check row sums of R: Row1: R,R,B,R,R = 4; Row2: R,B,R,R,B = 3; Row3: B,R,R,B,B = 2 -> need >=3 in each row!
    # Use: Row1: R R B R B (3 R), Row2: R B R R B (3 R), Row3: B R R B R (3 R)!
    # Columns: C1=RRB (2R:12), C2=RBR (2R:13), C3=BRR (2R:23), C4=RRB (2R:12!), C5=BBR (1R)!
    sub3x5 = ["RRB", "RBR", "BRR", "RRB", "BBR"]
    parts = [
        '<rect x="6" y="6" width="342" height="164" rx="8" fill="#fef2f2" stroke="#fca5a5"/>',
        '<text x="177" y="23" text-anchor="middle" font-size="9.6" font-weight="800" fill="#991b1b">2 色 5×5 必含同色矩形：抽 3 个“红主行”得 3×5</text>',
        _draw_tile_matrix(24, 38, sub3x5, 48, 28, (0, 1, 0, 3), ["2红:12", "2红:13", "2红:23", "2红:12!", "1红"]),
        '<rect x="272" y="38" width="68" height="84" rx="5" fill="#ffffff" stroke="#fca5a5"/>',
        '<text x="306" y="54" text-anchor="middle" font-size="8" font-weight="800" fill="#991b1b">列红对下界</text>',
        '<text x="306" y="69" text-anchor="middle" font-size="7.7" fill="#0f172a">总红 ≥ 3×3=9</text>',
        '<text x="306" y="83" text-anchor="middle" font-size="7.6" fill="#0f172a">列配 (2,2,2,2,1)</text>',
        '<text x="306" y="98" text-anchor="middle" font-size="7.8" font-weight="800" fill="#dc2626">∑C(c_j,2) ≥ 4</text>',
        '<text x="306" y="113" text-anchor="middle" font-size="7.7" font-weight="800" fill="#dc2626">&gt; C(3,2) = 3!</text>',
        '<text x="177" y="156" text-anchor="middle" font-size="7.9" font-weight="700" fill="#991b1b">5 行分 2 主色 ⇒ ⌈5/2⌉=3 行同主色（各≥3红）⇒ 必撞红矩形！</text>',

        '<rect x="356" y="6" width="278" height="164" rx="8" fill="#fffbeb" stroke="#fde68a"/>',
        '<text x="495" y="23" text-anchor="middle" font-size="9.6" font-weight="800" fill="#92400e">为何 4×5 不够？4×5 零矩形反例！</text>',
        _draw_tile_matrix(384, 34, tiles["c4x6"][:5], 45, 24, None, ["C1", "C2", "C3", "C4", "C5"]),
        '<text x="495" y="156" text-anchor="middle" font-size="7.9" font-weight="800" fill="#059669">Python 验 4×5（乃至 4×6）：0 个同色矩形 ✓</text>',
    ]
    return _svg_wrap(640, 176, "".join(parts))


def svg_c6b05_tiles_4x7(tiles: dict[str, Any]) -> str:
    c4x6 = tiles["c4x6"]
    parts = [
        '<rect x="6" y="6" width="332" height="168" rx="8" fill="#fffbeb" stroke="#fde68a"/>',
        '<text x="172" y="22" text-anchor="middle" font-size="9.6" font-weight="800" fill="#92400e">临界反例 4×6：全部 6 个平衡列恰满 12 标签</text>',
        _draw_tile_matrix(28, 32, c4x6, 48, 25, None, ["R12/B34", "R13/B24", "R14/B23", "R23/B14", "R24/B13", "R34/B12"]),
        '<text x="172" y="160" text-anchor="middle" font-size="7.9" font-weight="800" fill="#059669">6列 × 2对 = 12 标签全不重 ⇒ 0 个同色矩形 ✓</text>',

        '<rect x="346" y="6" width="288" height="168" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>',
        '<text x="490" y="22" text-anchor="middle" font-size="9.6" font-weight="800" fill="#0f172a">2 色逼出同色矩形的极小尺寸总表</text>',
        '<rect x="358" y="34" width="264" height="44" rx="5" fill="#fef2f2" stroke="#fca5a5"/>',
        '<text x="490" y="49" text-anchor="middle" font-size="8.2" font-weight="800" fill="#991b1b">4×7 证明：每列至少 C(2,2)+C(2,2) = 2 对</text>',
        '<text x="490" y="64" text-anchor="middle" font-size="8" fill="#7f1d1d">7 列总对数 ≥ 14 &gt; 2×C(4,2) = 12 ⇒ 必有同色矩形！</text>',
        # Mini table of minimal 2-color grid sizes
        '<rect x="358" y="88" width="264" height="74" rx="5" fill="#ffffff" stroke="#cbd5e1"/>',
        '<text x="490" y="103" text-anchor="middle" font-size="8.2" font-weight="800" fill="#0f172a">2 色格点必含同色矩形的极小 (行×列)</text>',
        '<text x="368" y="119" font-size="7.9" fill="#dc2626">• r = 2：任意 m 皆不可（反例全 RB）</text>',
        '<text x="368" y="133" font-size="7.9" fill="#059669">• r = 3：最小 m = 7（3×6 临界反例）</text>',
        '<text x="368" y="146" font-size="7.9" fill="#059669">• r = 4：最小 m = 7（4×6 临界反例！）</text>',
        '<text x="368" y="159" font-size="7.9" fill="#059669">• r = 5：最小 m = 5（对称得 5×5 / 7×4 / 7×3）</text>',
    ]
    return _svg_wrap(640, 180, "".join(parts))


def svg_c6b06_tiles_3color_4x19(tiles: dict[str, Any]) -> str:
    c4x18 = tiles["c4x18"]
    parts = [
        '<rect x="6" y="6" width="628" height="170" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>',
        '<text x="320" y="22" text-anchor="middle" font-size="10" font-weight="800" fill="#0f172a">3 色 4×18 临界反例矩阵（每列恰 1 个同色行对，18 标签全不重 ⇒ 第 19 列必撞同色矩形！）</text>',
        # Group bracket headers
        '<rect x="18" y="29" width="194" height="14" rx="3" fill="#fee2e2"/>',
        '<text x="115" y="39.5" text-anchor="middle" font-size="7.6" font-weight="800" fill="#991b1b">红对 6 列：R12..R34</text>',
        '<rect x="220" y="29" width="194" height="14" rx="3" fill="#dbeafe"/>',
        '<text x="317" y="39.5" text-anchor="middle" font-size="7.6" font-weight="800" fill="#1e3a8a">蓝对 6 列：B12..B34</text>',
        '<rect x="422" y="29" width="194" height="14" rx="3" fill="#d1fae5"/>',
        '<text x="519" y="39.5" text-anchor="middle" font-size="7.6" font-weight="800" fill="#065f46">绿对 6 列：G12..G34</text>',
        _draw_tile_matrix(18, 46, c4x18[:6], 32.5, 22, None, ["12", "13", "14", "23", "24", "34"]),
        _draw_tile_matrix(220, 46, c4x18[6:12], 32.5, 22, None, ["12", "13", "14", "23", "24", "34"]),
        _draw_tile_matrix(422, 46, c4x18[12:18], 32.5, 22, None, ["12", "13", "14", "23", "24", "34"]),
        '<rect x="18" y="150" width="604" height="20" rx="4" fill="#ecfdf5" stroke="#6ee7b7"/>',
        '<text x="320" y="163.5" text-anchor="middle" font-size="8.2" font-weight="800" fill="#065f46">Python 验 4×18 全 C(4,2)·C(18,2)=918 子矩形：0 个同色 ✓ ｜ 3色×C(4,2)=18 标签 ⇒ 4×19 必有同色矩形！</text>',
    ]
    return _svg_wrap(640, 182, "".join(parts))


# --- C6B-2 SVGs: Geometric Distance Cutting (4 single problems) ---


def svg_c6b07_geo_tri4() -> str:
    """Unit equilateral triangle cut into 4 sub-triangles + 4-point counterexample."""
    parts = [
        '<rect x="6" y="6" width="320" height="168" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>',
        '<text x="166" y="22" text-anchor="middle" font-size="10" font-weight="800" fill="#0f172a">4 抽屉切割：中点连线分 4 个边长 1/2 正△</text>',
        '<rect x="334" y="6" width="300" height="168" rx="8" fill="#fffbeb" stroke="#fde68a"/>',
        '<text x="484" y="22" text-anchor="middle" font-size="10" font-weight="800" fill="#92400e">临界反例（4 点）：3 顶点 + 重心，d_min = √3/3 ≈ 0.577</text>',
    ]
    # Left equilateral triangle: side 140, base y=156, top y=156 - 140*sqrt(3)/2 = 34.8
    s = 140.0
    h = s * math.sqrt(3) / 2
    A, B, C = (166.0, 156.0 - h), (166.0 - s / 2, 156.0), (166.0 + s / 2, 156.0)
    Mab = ((A[0] + B[0]) / 2, (A[1] + B[1]) / 2)
    Mac = ((A[0] + C[0]) / 2, (A[1] + C[1]) / 2)
    Mbc = ((B[0] + C[0]) / 2, (B[1] + C[1]) / 2)
    # 4 sub-triangles
    parts.append(f'<polygon points="{A[0]:.1f},{A[1]:.1f} {Mab[0]:.1f},{Mab[1]:.1f} {Mac[0]:.1f},{Mac[1]:.1f}" fill="#fee2e2" stroke="#dc2626" stroke-width="1.4"/>')
    parts.append(f'<polygon points="{B[0]:.1f},{B[1]:.1f} {Mab[0]:.1f},{Mab[1]:.1f} {Mbc[0]:.1f},{Mbc[1]:.1f}" fill="#dbeafe" stroke="#2563eb" stroke-width="1.4"/>')
    parts.append(f'<polygon points="{C[0]:.1f},{C[1]:.1f} {Mac[0]:.1f},{Mac[1]:.1f} {Mbc[0]:.1f},{Mbc[1]:.1f}" fill="#d1fae5" stroke="#059669" stroke-width="1.4"/>')
    parts.append(f'<polygon points="{Mab[0]:.1f},{Mab[1]:.1f} {Mac[0]:.1f},{Mac[1]:.1f} {Mbc[0]:.1f},{Mbc[1]:.1f}" fill="#fef3c7" stroke="#d97706" stroke-width="1.4"/>')
    parts.append(f'<polygon points="{A[0]:.1f},{A[1]:.1f} {B[0]:.1f},{B[1]:.1f} {C[0]:.1f},{C[1]:.1f}" fill="none" stroke="#0f172a" stroke-width="1.8"/>')
    # 5 sample points (2 inside top sub-triangle!)
    pts_sample = [(158, 72), (178, 82), (126, 134), (206, 136), (166, 120)]
    parts.append('<line x1="158" y1="72" x2="178" y2="82" stroke="#991b1b" stroke-width="2"/>')
    for idx, (px, py) in enumerate(pts_sample):
        c = "#dc2626" if idx < 2 else "#0f172a"
        parts.append(f'<circle cx="{px}" cy="{py}" r="4" fill="{c}" stroke="#fff" stroke-width="1"/>')
    parts.append('<text x="242" y="76" font-size="8.2" font-weight="800" fill="#dc2626">同舱 2 点</text>')
    parts.append('<text x="242" y="88" font-size="8.2" font-weight="800" fill="#dc2626">d ≤ 1/2 ✓</text>')
    parts.append('<text x="131" y="168" text-anchor="middle" font-size="8" fill="#475569">1/2</text>')
    parts.append('<text x="201" y="168" text-anchor="middle" font-size="8" fill="#475569">1/2</text>')

    # Right counterexample: 3 vertices + centroid
    A2, B2, C2 = (444.0, 156.0 - h), (444.0 - s / 2, 156.0), (444.0 + s / 2, 156.0)
    G2 = (444.0, (A2[1] + B2[1] + C2[1]) / 3)
    parts.append(f'<polygon points="{A2[0]:.1f},{A2[1]:.1f} {B2[0]:.1f},{B2[1]:.1f} {C2[0]:.1f},{C2[1]:.1f}" fill="#ffffff" stroke="#0f172a" stroke-width="1.6"/>')
    for vx, vy in (A2, B2, C2):
        parts.append(f'<line x1="{G2[0]:.1f}" y1="{G2[1]:.1f}" x2="{vx:.1f}" y2="{vy:.1f}" stroke="#d97706" stroke-width="1.5" stroke-dasharray="4,2"/>')
    for vx, vy in (A2, B2, C2, G2):
        parts.append(f'<circle cx="{vx:.1f}" cy="{vy:.1f}" r="4.8" fill="#d97706" stroke="#fff" stroke-width="1.2"/>')
    parts.append('<text x="530" y="74" font-size="8.2" font-weight="700" fill="#92400e">• 顶点间距 = 1</text>')
    parts.append('<text x="530" y="92" font-size="8.2" font-weight="700" fill="#92400e">• 重心到顶点</text>')
    parts.append('<text x="538" y="106" font-size="8.2" font-weight="800" fill="#b45309">= √3/3 ≈ 0.577</text>')
    parts.append('<text x="538" y="120" font-size="8.2" font-weight="800" fill="#059669">&gt; 0.500 ✓</text>')
    parts.append('<text x="530" y="142" font-size="7.8" fill="#475569">4 点不足以逼出</text>')
    parts.append('<text x="530" y="154" font-size="7.8" fill="#475569">d ≤ 1/2</text>')
    return _svg_wrap(640, 180, "".join(parts))


def svg_c6b08_geo_tri9() -> str:
    """Unit equilateral triangle cut into 9 sub-triangles (side 1/3) + 10-point tight lattice."""
    parts = [
        '<rect x="6" y="6" width="330" height="168" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>',
        '<text x="171" y="22" text-anchor="middle" font-size="10" font-weight="800" fill="#0f172a">9 抽屉三等分：9 个边长 1/3 全等正△</text>',
        '<rect x="344" y="6" width="290" height="168" rx="8" fill="#f0fdf4" stroke="#86efac"/>',
        '<text x="489" y="22" text-anchor="middle" font-size="10" font-weight="800" fill="#166534">10 点三角格紧界与通用公式 k² + 1</text>',
    ]
    s = 144.0
    h = s * math.sqrt(3) / 2
    bx, by = 171.0 - s / 2, 158.0

    def pt(i: int, j: int) -> tuple[float, float]:
        return (bx + (i + 0.5 * j) * s / 3.0, by - j * h / 3.0)

    # 6 upright + 3 inverted sub-triangles
    for j in range(3):
        for i in range(3 - j):
            p1, p2, p3 = pt(i, j), pt(i + 1, j), pt(i, j + 1)
            fill = "#dbeafe" if (i + j) % 2 == 0 else "#fee2e2"
            parts.append(f'<polygon points="{p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f} {p3[0]:.1f},{p3[1]:.1f}" fill="{fill}" stroke="#475569" stroke-width="1.1"/>')
    for j in range(2):
        for i in range(2 - j):
            p1, p2, p3 = pt(i + 1, j), pt(i + 1, j + 1), pt(i, j + 1)
            parts.append(f'<polygon points="{p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f} {p3[0]:.1f},{p3[1]:.1f}" fill="#fef3c7" stroke="#475569" stroke-width="1.1"/>')
    # Outer border
    pA, pB, pC = pt(0, 3), pt(0, 0), pt(3, 0)
    parts.append(f'<polygon points="{pA[0]:.1f},{pA[1]:.1f} {pB[0]:.1f},{pB[1]:.1f} {pC[0]:.1f},{pC[1]:.1f}" fill="none" stroke="#0f172a" stroke-width="1.8"/>')
    # 10 lattice points
    for j in range(4):
        for i in range(4 - j):
            px, py = pt(i, j)
            parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.8" fill="#0f172a" stroke="#fff" stroke-width="1"/>')
    parts.append('<text x="123" y="169" text-anchor="middle" font-size="7.8" fill="#475569">1/3</text>')
    parts.append('<text x="171" y="169" text-anchor="middle" font-size="7.8" fill="#475569">1/3</text>')
    parts.append('<text x="219" y="169" text-anchor="middle" font-size="7.8" fill="#475569">1/3</text>')

    # Right summary table
    parts.append('<rect x="358" y="34" width="262" height="58" rx="6" fill="#ffffff" stroke="#86efac"/>')
    parts.append('<text x="489" y="50" text-anchor="middle" font-size="8.4" font-weight="800" fill="#166534">为何不能改进为严格 &lt; 1/3 ？</text>')
    parts.append('<text x="368" y="66" font-size="7.9" fill="#0f172a">• 取左图全部 10 个三等分格点（1+2+3+4=10）</text>')
    parts.append('<text x="368" y="81" font-size="7.9" font-weight="700" fill="#059669">• 任意两点间距 ≥ 1/3，恰取等号 d_min = 1/3 ✓</text>')

    parts.append('<rect x="358" y="100" width="262" height="64" rx="6" fill="#eff6ff" stroke="#93c5fd"/>')
    parts.append('<text x="489" y="116" text-anchor="middle" font-size="8.5" font-weight="800" fill="#1e3a8a">边长 L 正三角形通式速查</text>')
    parts.append('<text x="368" y="132" font-size="8" fill="#0f172a">• 每边 k 等分 ⇒ k² 个边长 L/k 全等小正△</text>')
    parts.append('<text x="368" y="146" font-size="8" font-weight="700" fill="#1d4ed8">• 任取 k² + 1 点 ⇒ 必有 2 点距离 ≤ L / k</text>')
    parts.append('<text x="368" y="159" font-size="7.6" fill="#475569">（k=2 → 5点 ≤1/2；k=3 → 10点 ≤1/3；k=4 → 17点 ≤1/4）</text>')
    return _svg_wrap(640, 180, "".join(parts))


def svg_c6b09_geo_sq4() -> str:
    """Unit square cut into 4 sub-squares (side 1/2, diag sqrt(2)/2) + 5 tight points."""
    parts = [
        '<rect x="6" y="6" width="320" height="166" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>',
        '<text x="166" y="22" text-anchor="middle" font-size="10" font-weight="800" fill="#0f172a">单位正方形四象限切割（子框直径 √2/2）</text>',
        '<rect x="334" y="6" width="300" height="166" rx="8" fill="#fffbeb" stroke="#fde68a"/>',
        '<text x="484" y="22" text-anchor="middle" font-size="10" font-weight="800" fill="#92400e">紧界校验：4 角 (d=1) vs 4 角 + 中心 (d=√2/2)</text>',
    ]
    x0, y0, s = 104, 34, 124
    h = s / 2
    fills = [["#fee2e2", "#dbeafe"], ["#d1fae5", "#fef3c7"]]
    for r in range(2):
        for c in range(2):
            parts.append(f'<rect x="{x0+c*h:.0f}" y="{y0+r*h:.0f}" width="{h:.0f}" height="{h:.0f}" fill="{fills[r][c]}" stroke="#475569" stroke-width="1.2"/>')
    parts.append(f'<rect x="{x0}" y="{y0}" width="{s}" height="{s}" fill="none" stroke="#0f172a" stroke-width="2"/>')
    # Diagonal of top-left sub-square
    parts.append(f'<line x1="{x0}" y1="{y0}" x2="{x0+h:.0f}" y2="{y0+h:.0f}" stroke="#dc2626" stroke-width="2" stroke-dasharray="4,2"/>')
    parts.append(f'<text x="{x0+h/2+11:.0f}" y="{y0+h/2-6:.0f}" font-size="8.4" font-weight="800" fill="#b91c1c">√2/2</text>')
    parts.append(f'<text x="{x0+h/2:.0f}" y="{y0+s+12:.0f}" text-anchor="middle" font-size="8" fill="#334155">1/2</text>')
    parts.append(f'<text x="{x0+3*h/2:.0f}" y="{y0+s+12:.0f}" text-anchor="middle" font-size="8" fill="#334155">1/2</text>')
    # 5 extremal points: 4 corners + center
    for px, py in [(x0, y0), (x0 + s, y0), (x0, y0 + s), (x0 + s, y0 + s), (x0 + h, y0 + h)]:
        parts.append(f'<circle cx="{px:.0f}" cy="{py:.0f}" r="4.5" fill="#dc2626" stroke="#fff" stroke-width="1.2"/>')

    # Right summary card
    parts.append('<rect x="348" y="34" width="272" height="58" rx="6" fill="#ffffff" stroke="#fcd34d"/>')
    parts.append('<text x="484" y="50" text-anchor="middle" font-size="8.4" font-weight="800" fill="#92400e">为何 4 点不够（反例）？</text>')
    parts.append('<text x="358" y="66" font-size="8" fill="#0f172a">• 仅取 4 个顶点 (0,0),(1,0),(0,1),(1,1)</text>')
    parts.append('<text x="358" y="81" font-size="8" font-weight="800" fill="#059669">• 最小间距 d_min = 1 &gt; √2/2 ≈ 0.7071 ✓</text>')

    parts.append('<rect x="348" y="100" width="272" height="62" rx="6" fill="#fef2f2" stroke="#fca5a5"/>')
    parts.append('<text x="484" y="116" text-anchor="middle" font-size="8.4" font-weight="800" fill="#991b1b">为何 √2/2 最紧（不可改严格 &lt;）？</text>')
    parts.append('<text x="358" y="132" font-size="8" fill="#0f172a">• 取 4 顶点 + 中心 (1/2, 1/2) 共 5 点</text>')
    parts.append('<text x="358" y="147" font-size="8" font-weight="800" fill="#b91c1c">• 中心到四角皆恰 √2/2 ⇒ 等号精确达到 ✓</text>')
    return _svg_wrap(640, 178, "".join(parts))


def svg_c6b10_geo_hex6() -> str:
    """Unit regular hexagon sliced into 6 equilateral triangles of side 1 around center O."""
    parts = [
        '<rect x="6" y="6" width="320" height="168" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>',
        '<text x="166" y="22" text-anchor="middle" font-size="10" font-weight="800" fill="#0f172a">边长 1 正六边形中心放射 6 切割</text>',
        '<rect x="334" y="6" width="300" height="168" rx="8" fill="#f0fdf4" stroke="#86efac"/>',
        '<text x="484" y="22" text-anchor="middle" font-size="10" font-weight="800" fill="#166534">抽屉口径与 7 点最紧构造校验</text>',
    ]
    cx, cy, rad = 166.0, 98.0, 62.0
    pts6 = _poly_pts(cx, cy, rad, 6, start_deg=0.0)
    fills = ["#fee2e2", "#dbeafe", "#d1fae5", "#fef3c7", "#ede9fe", "#fce7f3"]
    for i in range(6):
        p1, p2 = pts6[i], pts6[(i + 1) % 6]
        parts.append(f'<polygon points="{cx:.1f},{cy:.1f} {p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}" fill="{fills[i]}" stroke="#475569" stroke-width="1.2"/>')
        mx = (cx + p1[0] + p2[0]) / 3
        my = (cy + p1[1] + p2[1]) / 3
        parts.append(f'<text x="{mx:.1f}" y="{my+3:.1f}" text-anchor="middle" font-size="8" font-weight="700" fill="#334155">△{i+1}</text>')
    poly_str = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts6)
    parts.append(f'<polygon points="{poly_str}" fill="none" stroke="#0f172a" stroke-width="1.9"/>')
    # 7 extremal points: 6 vertices + center
    for px, py in pts6 + [(cx, cy)]:
        parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4.3" fill="#dc2626" stroke="#fff" stroke-width="1.1"/>')
    parts.append(f'<text x="{cx+8:.1f}" y="{cy-5:.1f}" font-size="8.2" font-weight="800" fill="#991b1b">O</text>')
    parts.append(f'<text x="{(pts6[0][0]+pts6[1][0])/2+10:.1f}" y="{(pts6[0][1]+pts6[1][1])/2+4:.1f}" font-size="8.2" font-weight="800" fill="#0f172a">1</text>')

    # Right explanation box
    parts.append('<rect x="348" y="34" width="272" height="60" rx="6" fill="#ffffff" stroke="#86efac"/>')
    parts.append('<text x="484" y="50" text-anchor="middle" font-size="8.4" font-weight="800" fill="#166534">6 抽屉几何性质</text>')
    parts.append('<text x="358" y="66" font-size="8" fill="#0f172a">• 中心 O 连 6 顶点得 6 个边长 1 正三角形</text>')
    parts.append('<text x="358" y="81" font-size="8" font-weight="700" fill="#15803d">• 每个小正△直径 = 1，7 点入 6 舱 ⇒ d ≤ 1</text>')

    parts.append('<rect x="348" y="102" width="272" height="60" rx="6" fill="#fffbeb" stroke="#fcd34d"/>')
    parts.append('<text x="484" y="118" text-anchor="middle" font-size="8.4" font-weight="800" fill="#92400e">等号紧界检验（Python 实测）</text>')
    parts.append('<text x="358" y="134" font-size="8" fill="#0f172a">• 取 6 顶点 + 中心 O 共 7 点（左图红点）</text>')
    parts.append('<text x="358" y="149" font-size="8" font-weight="800" fill="#b45309">• 全部 21 对间距最小恰为 1 ⇒ 不可改 &lt; 1 ✓</text>')
    return _svg_wrap(640, 180, "".join(parts))


# --- C6B-3 SVGs: Schur Same-Group Sum (3 single problems) ---


def svg_c6b11_schur_n5() -> str:
    """Forced chain for {1,2,3,4,5} 2-partition + {1,2,3,4} critical counterexample."""
    defs = _arrow_defs("c6b11")
    parts = [
        '<rect x="6" y="6" width="628" height="162" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>',
        '<text x="320" y="22" text-anchor="middle" font-size="10.2" font-weight="800" fill="#0f172a">Schur 二划分 N = 5 逐层逼死链（允许 x=y）与 N = 4 临界反例</text>',
    ]
    nodes = [
        (56, 68, "1 ∈ A", "设 1 在 A", "#fee2e2", "#dc2626", "#991b1b"),
        (170, 68, "2 ∈ B", "避 1+1=2", "#dbeafe", "#2563eb", "#1e3a8a"),
        (284, 68, "4 ∈ A", "避 2+2=4", "#fee2e2", "#dc2626", "#991b1b"),
        (398, 68, "5 ∈ B", "避 1+4=5", "#dbeafe", "#2563eb", "#1e3a8a"),
        (538, 68, "3 彻底封死！", "入A→1+3=4; 入B→2+3=5", "#fef3c7", "#d97706", "#92400e"),
    ]
    for idx, (cx, cy, t1, t2, bg, st, fg) in enumerate(nodes):
        w = 132 if idx == 4 else 88
        parts.append(f'<rect x="{cx-w/2:.0f}" y="{cy-22}" width="{w}" height="44" rx="6" fill="{bg}" stroke="{st}" stroke-width="1.5"/>')
        parts.append(f'<text x="{cx}" y="{cy-3}" text-anchor="middle" font-size="9.2" font-weight="800" fill="{fg}">{t1}</text>')
        parts.append(f'<text x="{cx}" y="{cy+12}" text-anchor="middle" font-size="7.4" fill="#334155">{t2}</text>')
        if idx < 4:
            nx = nodes[idx + 1][0] - (66 if idx == 3 else 44)
            parts.append(f'<line x1="{cx+w/2:.0f}" y1="{cy}" x2="{nx-2:.0f}" y2="{cy}" stroke="#334155" stroke-width="1.6" marker-end="url(#c6b11-s)"/>')

    # Bottom counterexample N=4 vs K6 Ramsey isomorphism
    parts.append('<rect x="18" y="106" width="298" height="50" rx="6" fill="#fffbeb" stroke="#fcd34d"/>')
    parts.append('<text x="167" y="123" text-anchor="middle" font-size="8.6" font-weight="800" fill="#92400e">临界反例 N = 4（唯一无解二划分）</text>')
    parts.append('<text x="167" y="138" text-anchor="middle" font-size="8.2" font-weight="700" fill="#059669">A = {1, 4}，B = {2, 3}  （双组均无 x+y=z ✓）</text>')
    parts.append('<text x="167" y="150" text-anchor="middle" font-size="7.4" fill="#78350f">A和: 2,5,8 ∉ A；B和: 4,5,6 ∉ B</text>')

    parts.append('<rect x="326" y="106" width="296" height="50" rx="6" fill="#f0fdf4" stroke="#86efac"/>')
    parts.append('<text x="474" y="123" text-anchor="middle" font-size="8.6" font-weight="800" fill="#166534">等价视角 &amp; 暴力穷举校验</text>')
    parts.append('<text x="474" y="138" text-anchor="middle" font-size="8" fill="#0f172a">• 差值图 K₆ 边色 = 组(|i−j|)，由 R(3,3)=6 得同色△</text>')
    parts.append('<text x="474" y="150" text-anchor="middle" font-size="7.8" font-weight="800" fill="#059669">• Python 穷举 2⁵ = 32 种划分：100% 必含同组和 ✓</text>')
    return _svg_wrap(640, 174, "".join(parts), defs)


def svg_c6b12_schur_n16() -> str:
    """3-layer differencing elimination flowchart for Schur 3-partition N=16 + 1-13 counterexample."""
    defs = _arrow_defs("c6b12")
    parts = [
        '<rect x="6" y="6" width="628" height="170" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>',
        '<text x="320" y="22" text-anchor="middle" font-size="10.2" font-weight="800" fill="#0f172a">三划分 N = 16 逐层作差抵消流程图（A → B → C 封死）</text>',
    ]
    tiers = [
        (16, 178, "#fef2f2", "#dc2626", "#991b1b", "第 1 层：16 数入 3 组", "⌈16/3⌉ = 6 ⇒ 设 A 含", "a₁ &lt; a₂ &lt; a₃ &lt; a₄ &lt; a₅ &lt; a₆"),
        (222, 186, "#eff6ff", "#2563eb", "#1e3a8a", "第 2 层：作 5 个差", "d_i = a_{i+1} − a₁ (∉ A)", "5 数入 B∪C ⇒ B 含 b₁&lt;b₂&lt;b₃"),
        (436, 186, "#f0fdf4", "#059669", "#065f46", "第 3 层：二次作差抵消", "e₁=b₂−b₁, e₃=b₃−b₂, e₂=b₃−b₁", "均∉A 且均∉B ⇒ 全入 C 且 e₁+e₃=e₂!"),
    ]
    for idx, (x, w, bg, st, fg, t1, t2, t3) in enumerate(tiers):
        parts.append(f'<rect x="{x}" y="34" width="{w}" height="74" rx="6" fill="{bg}" stroke="{st}" stroke-width="1.5"/>')
        parts.append(f'<text x="{x+w/2:.0f}" y="50" text-anchor="middle" font-size="8.6" font-weight="800" fill="{fg}">{t1}</text>')
        parts.append(f'<text x="{x+w/2:.0f}" y="68" text-anchor="middle" font-size="7.9" fill="#0f172a">{t2}</text>')
        parts.append(f'<text x="{x+w/2:.0f}" y="86" text-anchor="middle" font-size="7.8" font-weight="800" fill="{st}">{t3}</text>')
        if idx < 2:
            nx = tiers[idx + 1][0]
            parts.append(f'<line x1="{x+w}" y1="71" x2="{nx-2}" y2="71" stroke="#334155" stroke-width="1.8" marker-end="url(#c6b12-s)"/>')

    # Bottom 1-13 counterexample strip
    parts.append('<rect x="16" y="118" width="606" height="48" rx="6" fill="#fffbeb" stroke="#fcd34d"/>')
    parts.append('<text x="319" y="133" text-anchor="middle" font-size="8.6" font-weight="800" fill="#92400e">精确 Schur 临界反例（1–13 三划分无同组和，故精确阈值 S(3)+1 = 14 ≤ 16）</text>')
    parts.append('<text x="319" y="148" text-anchor="middle" font-size="8.2" font-weight="700" fill="#0f172a">A = {1, 4, 10, 13}  ｜  B = {2, 3, 11, 12}  ｜  C = {5, 6, 7, 8, 9}</text>')
    parts.append('<text x="319" y="160" text-anchor="middle" font-size="7.6" font-weight="800" fill="#059669">Python 实测校验：三组互斥并集={1..13}，每组均无 x+y=z（含 x=y）✓</text>')
    return _svg_wrap(640, 182, "".join(parts), defs)


def svg_c6b13_schur_distinct_n9() -> str:
    """4-branch contradiction tree proving Weak Schur N=9 (distinct x<y<z) + N=8 counterexample."""
    defs = _arrow_defs("c6b13")
    parts = [
        '<rect x="6" y="6" width="628" height="172" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>',
        '<text x="320" y="22" text-anchor="middle" font-size="10" font-weight="800" fill="#0f172a">严禁 x = y（互异 x &lt; y &lt; z）：N = 9 四路穷竭封死树 vs N = 8 最大反例</text>',
        # Root 1 in A
        '<rect x="16" y="64" width="54" height="32" rx="5" fill="#fee2e2" stroke="#dc2626" stroke-width="1.5"/>',
        '<text x="43" y="84" text-anchor="middle" font-size="9" font-weight="800" fill="#991b1b">1 ∈ A</text>',
    ]
    # Mid nodes: 2 in A, 2 in B
    parts.append('<line x1="70" y1="74" x2="104" y2="56" stroke="#dc2626" stroke-width="1.5" marker-end="url(#c6b13-r)"/>')
    parts.append('<line x1="70" y1="86" x2="104" y2="106" stroke="#2563eb" stroke-width="1.5" marker-end="url(#c6b13-b)"/>')
    parts.append('<rect x="108" y="42" width="76" height="26" rx="5" fill="#fef2f2" stroke="#fca5a5"/>')
    parts.append('<text x="146" y="58.5" text-anchor="middle" font-size="8.2" font-weight="800" fill="#991b1b">2∈A ⇒ 3∈B</text>')
    parts.append('<rect x="108" y="94" width="76" height="26" rx="5" fill="#eff6ff" stroke="#93c5fd"/>')
    parts.append('<text x="146" y="110.5" text-anchor="middle" font-size="8.2" font-weight="800" fill="#1e3a8a">2 ∈ B</text>')

    leaves = [
        (42, 55, "4∈A ⇒ 5,6∈B ⇒ 8,9∈A", "A 撞 1+8=9 !", "#fee2e2", "#dc2626"),
        (72, 55, "4∈B ⇒ 7∈A ⇒ 8,9∈B ⇒ 5∈A ⇒ 6∈B", "B 撞 3+6=9 !", "#dbeafe", "#2563eb"),
        (102, 107, "3∈A ⇒ 4∈B ⇒ 6∈A ⇒ 7,9∈B", "B 撞 2+7=9 !", "#dbeafe", "#2563eb"),
        (132, 107, "3∈B ⇒ 5∈A ⇒ 6∈B ⇒ 8,9∈A", "A 撞 1+8=9 !", "#fee2e2", "#dc2626"),
    ]
    for cy, py, chain, kill, bg, st in leaves:
        parts.append(f'<line x1="184" y1="{py}" x2="220" y2="{cy}" stroke="{st}" stroke-width="1.3" marker-end="url(#c6b13-s)"/>')
        parts.append(f'<rect x="224" y="{cy-11}" width="286" height="22" rx="4" fill="#ffffff" stroke="#cbd5e1"/>')
        parts.append(f'<text x="367" y="{cy+3}" text-anchor="middle" font-size="7.8" fill="#0f172a">{chain}</text>')
        parts.append(f'<rect x="516" y="{cy-11}" width="104" height="22" rx="4" fill="{bg}" stroke="{st}" stroke-width="1.2"/>')
        parts.append(f'<text x="568" y="{cy+3}" text-anchor="middle" font-size="8" font-weight="800" fill="{st}">{kill}</text>')

    # Bottom counterexample comparison strip
    parts.append('<rect x="16" y="150" width="606" height="22" rx="4" fill="#fffbeb" stroke="#fcd34d"/>')
    parts.append('<text x="319" y="164.5" text-anchor="middle" font-size="8" font-weight="800" fill="#92400e">反例：N=5 取 {1,2,4}|{3,5}；最大反例 N=8 取 {1,2,4,8}|{3,5,6,7}（均无互异和）｜ Python 验 2⁹=512 划分 N=9 全成立 ✓</text>')
    return _svg_wrap(640, 184, "".join(parts), defs)


# --- C6B-4 SVGs: Polygon Sum & Erdos-Szekeres (3 single problems) ---


def svg_c6b14_polygon(poly10: list[int]) -> str:
    """Regular 10-gon labeled 1..10 showing sliding 3-vertex window + n=10 vs n=12 comparison."""
    parts = [
        '<rect x="6" y="6" width="316" height="170" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>',
        '<text x="164" y="22" text-anchor="middle" font-size="9.8" font-weight="800" fill="#0f172a">正 10 边形标 1–10：滑窗 S_i = a_i+a_{i+1}+a_{i+2}</text>',
        '<rect x="330" y="6" width="304" height="170" rx="8" fill="#eff6ff" stroke="#93c5fd"/>',
        '<text x="482" y="22" text-anchor="middle" font-size="9.8" font-weight="800" fill="#1e3a8a">环状均值通式 &amp; 正 10 / 12 边形对照</text>',
    ]
    pts10 = _poly_pts(156, 102, 58, 10)
    poly_str = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts10)
    parts.append(f'<polygon points="{poly_str}" fill="#ffffff" stroke="#475569" stroke-width="1.5"/>')
    # Highlight sliding 3-vertex arc (indices 0,1,2 -> values 1,10,6 sum=17; and 1,2,3 -> 10,6,2 sum=18)
    parts.append(f'<polyline points="{pts10[1][0]:.1f},{pts10[1][1]:.1f} {pts10[2][0]:.1f},{pts10[2][1]:.1f} {pts10[3][0]:.1f},{pts10[3][1]:.1f}" fill="none" stroke="#dc2626" stroke-width="3.6" stroke-linecap="round"/>')
    for idx, ((px, py), val) in enumerate(zip(pts10, poly10)):
        hl = idx in (1, 2, 3)
        bg = "#fee2e2" if hl else "#ffffff"
        st = "#dc2626" if hl else "#1e293b"
        parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="10.2" fill="{bg}" stroke="{st}" stroke-width="1.5"/>')
        parts.append(f'<text x="{px:.1f}" y="{py+3.5:.1f}" text-anchor="middle" font-size="9" font-weight="800" fill="#0f172a">{val}</text>')
    parts.append('<text x="156" y="99" text-anchor="middle" font-size="8.4" font-weight="800" fill="#991b1b">每顶点被</text>')
    parts.append('<text x="156" y="112" text-anchor="middle" font-size="8.4" font-weight="800" fill="#991b1b">计入 3 次</text>')
    parts.append('<text x="272" y="88" text-anchor="middle" font-size="8" font-weight="800" fill="#dc2626">10+6+2=18</text>')
    parts.append('<text x="272" y="100" text-anchor="middle" font-size="7.4" fill="#475569">（全图最大=18）</text>')

    # Right comparison table
    parts.append('<rect x="344" y="34" width="276" height="62" rx="6" fill="#ffffff" stroke="#93c5fd"/>')
    parts.append('<text x="482" y="49" text-anchor="middle" font-size="8.5" font-weight="800" fill="#1e3a8a">环状 3 邻均值通式（n 边形标 1..n）</text>')
    parts.append('<text x="482" y="65" text-anchor="middle" font-size="8.2" fill="#0f172a">∑ S_i = 3·n(n+1)/2 ⇒ 均值 = 3(n+1)/2</text>')
    parts.append('<text x="482" y="82" text-anchor="middle" font-size="8.4" font-weight="800" fill="#dc2626">必存在相邻 3 顶点和 ≥ ⌈ 3(n+1) / 2 ⌉</text>')

    parts.append('<rect x="344" y="104" width="132" height="60" rx="6" fill="#fef2f2" stroke="#fca5a5"/>')
    parts.append('<text x="410" y="120" text-anchor="middle" font-size="8.4" font-weight="800" fill="#991b1b">正 10 边形（PPT4 例8）</text>')
    parts.append('<text x="410" y="135" text-anchor="middle" font-size="7.9" fill="#0f172a">3×55 / 10 = 16.5</text>')
    parts.append('<text x="410" y="151" text-anchor="middle" font-size="8.4" font-weight="800" fill="#dc2626">⇒ ≥ 17（去1可强至18）</text>')

    parts.append('<rect x="488" y="104" width="132" height="60" rx="6" fill="#f0fdf4" stroke="#86efac"/>')
    parts.append('<text x="554" y="120" text-anchor="middle" font-size="8.4" font-weight="800" fill="#166534">正 12 边形改数对照</text>')
    parts.append('<text x="554" y="135" text-anchor="middle" font-size="7.9" fill="#0f172a">3×78 / 12 = 19.5</text>')
    parts.append('<text x="554" y="151" text-anchor="middle" font-size="8.4" font-weight="800" fill="#059669">⇒ 必存在和 ≥ 20 ✓</text>')
    return _svg_wrap(640, 182, "".join(parts))


def svg_c6b15_es_n3(es9: list[int], pairs9: list[tuple[int, int]]) -> str:
    """Left: 9-number critical counterexample plot [3,2,1,6,5,4,9,8,7]; Right: 3x3 (x_k,y_k) grid."""
    parts = [
        '<rect x="6" y="6" width="336" height="170" rx="8" fill="#fffbeb" stroke="#fde68a"/>',
        '<text x="174" y="22" text-anchor="middle" font-size="9.6" font-weight="800" fill="#92400e">临界反例（n=3, 9 数）：3,2,1 | 6,5,4 | 9,8,7（LIS=LDS=3）</text>',
        '<rect x="350" y="6" width="284" height="170" rx="8" fill="#eff6ff" stroke="#93c5fd"/>',
        '<text x="492" y="22" text-anchor="middle" font-size="9.6" font-weight="800" fill="#1e3a8a">双坐标 (x_k, y_k) 满填 3×3 网格（第 10 数必撞！）</text>',
    ]
    # Left bar/dot chart of es9
    colors = ["#dc2626", "#2563eb", "#059669"]
    for idx, val in enumerate(es9):
        blk = idx // 3
        cx = 36 + idx * 34
        cy = 148 - val * 11.5
        parts.append(f'<line x1="{cx}" y1="152" x2="{cx}" y2="{cy+8:.1f}" stroke="#cbd5e1" stroke-width="1"/>')
        parts.append(f'<circle cx="{cx}" cy="{cy:.1f}" r="9.5" fill="#ffffff" stroke="{colors[blk]}" stroke-width="1.8"/>')
        parts.append(f'<text x="{cx}" y="{cy+3.2:.1f}" text-anchor="middle" font-size="8.6" font-weight="800" fill="{colors[blk]}">{val}</text>')
        x_k, y_k = pairs9[idx]
        parts.append(f'<text x="{cx}" y="164" text-anchor="middle" font-size="7.1" fill="#475569">({x_k},{y_k})</text>')
    # Block separators
    parts.append('<line x1="121" y1="32" x2="121" y2="168" stroke="#f59e0b" stroke-width="1" stroke-dasharray="3,2"/>')
    parts.append('<line x1="223" y1="32" x2="223" y2="168" stroke="#f59e0b" stroke-width="1" stroke-dasharray="3,2"/>')

    # Right 3x3 coordinate grid (x=1..3 columns, y=1..3 rows)
    gx0, gy0, cw, ch = 398, 44, 62, 34
    parts.append('<text x="491" y="38" text-anchor="middle" font-size="8" font-weight="700" fill="#1e40af">x_k（递增长）→</text>')
    parts.append('<text x="372" y="96" text-anchor="middle" font-size="8" font-weight="700" fill="#1e40af">y_k</text>')
    parts.append('<text x="372" y="108" text-anchor="middle" font-size="7.4" fill="#475569">(递减)</text>')
    cell_map = {(x, y): val for val, (x, y) in zip(es9, pairs9)}
    for y in range(1, 4):
        parts.append(f'<text x="{gx0-10}" y="{gy0+(y-1)*ch+20}" text-anchor="end" font-size="8" font-weight="700" fill="#334155">{y}</text>')
        for x in range(1, 4):
            cx = gx0 + (x - 1) * cw
            cy = gy0 + (y - 1) * ch
            val = cell_map[(x, y)]
            parts.append(f'<rect x="{cx}" y="{cy}" width="{cw-3}" height="{ch-3}" rx="4" fill="#ffffff" stroke="#60a5fa" stroke-width="1.2"/>')
            parts.append(f'<text x="{cx+(cw-3)/2:.1f}" y="{cy+13}" text-anchor="middle" font-size="8.6" font-weight="800" fill="#0f172a">a = {val}</text>')
            parts.append(f'<text x="{cx+(cw-3)/2:.1f}" y="{cy+25}" text-anchor="middle" font-size="7.3" fill="#2563eb">({x}, {y})</text>')
    parts.append('<text x="492" y="162" text-anchor="middle" font-size="8" font-weight="800" fill="#dc2626">9 格已 100% 占满 ⇒ 第 10 数必出界（≥4）！</text>')
    return _svg_wrap(640, 182, "".join(parts))


def svg_c6b16_es_mn(es6: list[int], pairs6: list[tuple[int, int]]) -> str:
    """Generalized ES (m=2, n=3): 6-element counterexample [3,2,1,6,5,4] filling 2x3 grid."""
    parts = [
        '<rect x="6" y="6" width="320" height="164" rx="8" fill="#fffbeb" stroke="#fde68a"/>',
        '<text x="166" y="22" text-anchor="middle" font-size="9.6" font-weight="800" fill="#92400e">推广反例（m=2, n=3, 6 数）：3,2,1 | 6,5,4</text>',
        '<rect x="334" y="6" width="300" height="164" rx="8" fill="#f0fdf4" stroke="#86efac"/>',
        '<text x="484" y="22" text-anchor="middle" font-size="9.6" font-weight="800" fill="#166534">m×n = 2×3 坐标抽屉满载（第 7 数必溢出！）</text>',
    ]
    colors = ["#dc2626", "#2563eb"]
    for idx, val in enumerate(es6):
        blk = idx // 3
        cx = 44 + idx * 48
        cy = 138 - val * 14.5
        parts.append(f'<line x1="{cx}" y1="142" x2="{cx}" y2="{cy+9:.1f}" stroke="#cbd5e1" stroke-width="1"/>')
        parts.append(f'<circle cx="{cx}" cy="{cy:.1f}" r="10.5" fill="#fff" stroke="{colors[blk]}" stroke-width="1.8"/>')
        parts.append(f'<text x="{cx}" y="{cy+3.4:.1f}" text-anchor="middle" font-size="9" font-weight="800" fill="{colors[blk]}">{val}</text>')
        xk, yk = pairs6[idx]
        parts.append(f'<text x="{cx}" y="156" text-anchor="middle" font-size="7.6" fill="#475569">({xk},{yk})</text>')
    parts.append('<line x1="164" y1="34" x2="164" y2="160" stroke="#f59e0b" stroke-width="1.1" stroke-dasharray="3,2"/>')
    parts.append('<text x="100" y="42" text-anchor="middle" font-size="7.8" font-weight="700" fill="#dc2626">块 1（递减长 3）</text>')
    parts.append('<text x="230" y="42" text-anchor="middle" font-size="7.8" font-weight="700" fill="#2563eb">块 2（递减长 3）</text>')

    # Right 2x3 grid (x in {1,2}, y in {1,2,3})
    gx0, gy0, cw, ch = 398, 42, 86, 32
    cell_map = {(x, y): val for val, (x, y) in zip(es6, pairs6)}
    parts.append('<text x="441" y="37" text-anchor="middle" font-size="7.8" font-weight="700" fill="#166534">x=1</text>')
    parts.append('<text x="527" y="37" text-anchor="middle" font-size="7.8" font-weight="700" fill="#166534">x=2</text>')
    for y in range(1, 4):
        parts.append(f'<text x="{gx0-10}" y="{gy0+(y-1)*ch+19}" text-anchor="end" font-size="7.8" font-weight="700" fill="#166534">y={y}</text>')
        for x in range(1, 3):
            cx = gx0 + (x - 1) * cw
            cy = gy0 + (y - 1) * ch
            val = cell_map[(x, y)]
            parts.append(f'<rect x="{cx}" y="{cy}" width="{cw-4}" height="{ch-4}" rx="4" fill="#ffffff" stroke="#34d399" stroke-width="1.2"/>')
            parts.append(f'<text x="{cx+(cw-4)/2:.1f}" y="{cy+17.5}" text-anchor="middle" font-size="8.6" font-weight="800" fill="#0f172a">a={val}  ({x},{y})</text>')
    parts.append('<text x="484" y="150" text-anchor="middle" font-size="8" font-weight="800" fill="#dc2626">7 &gt; 2×3 ⇒ 必有 x≥3 (3递增) 或 y≥4 (4递减)</text>')
    parts.append('<text x="484" y="162" text-anchor="middle" font-size="7.6" font-weight="700" fill="#059669">Python 穷举全 7!=5040 排列 100% 验证通过 ✓</text>')
    return _svg_wrap(640, 176, "".join(parts))


# =============================================================================
# 3. Problem Builders: C6A (12 single) + C6B (16 single + 18 double) = 46
# =============================================================================


def _make_prob(
    *,
    pid: str,
    subfamily: str,
    layout: str,
    params_tag: str,
    title: str,
    source_ref: str,
    answer_short: str,
    statement_html: str,
    visual_svg: str,
    visual_caption: str,
    steps_html: str,
    check_html: str,
) -> dict[str, Any]:
    return {
        "id": pid,
        "module": MODULE_CODE,
        "module_title": MODULE_TITLE,
        "subfamily": subfamily,
        "layout": layout,
        "params_tag": params_tag,
        "title": title,
        "source_ref": source_ref,
        "answer_short": answer_short,
        "statement_html": statement_html,
        "visual_svg": visual_svg,
        "visual_caption": visual_caption,
        "steps_html": steps_html,
        "check_html": check_html,
    }


def build_c6a_problems() -> list[dict[str, Any]]:
    """Build all 12 Ramsey Number problems (all layout='single', each with custom SVG)."""
    sub = "C6A · Ramsey 数全宇宙全家桶"
    probs: list[dict[str, Any]] = []

    # C6A-01: R(3,3) = 6
    probs.append(
        _make_prob(
            pid="C6A-01",
            subfamily=sub,
            layout="single",
            params_tag="R(3,3)=6 | 定点鸽巢上界 + K₅ 五环/五角星反例",
            title="经典二色 Ramsey 数 R(3,3) = 6 完整证明（上界 + K₅ 反例）",
            source_ref="PPT4 例 1 / 定理 4（宴会 6 人问题）",
            answer_short="R(3,3) = 6",
            statement_html=(
                "证明经典 Ramsey 数 $R(3,3)=6$：即用红、蓝二色给完全图 $K_6$ 的全部边染色，必存在红 $K_3$ 或蓝 $K_3$；"
                "同时构造 $K_5$ 的一种红蓝二染色，使之既不含红 $K_3$ 也不含蓝 $K_3$。"
            ),
            visual_svg=svg_c6a01_r33(),
            visual_caption="左：$K_6$ 固定一点 $v_0$ 连出 5 边，鸽巢逼出 3 条同色边并分流；右：$K_5$ 外五环红 / 内五角星蓝反例图。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>证明上界 $R(3,3) \\le 6$（定点鸽巢法）：</strong>在任意红蓝二染色的 $K_6$ 中任取一顶点 $v_0$，"
                "与 $v_0$ 关联的边共有 $6-1=5$ 条。将 5 条边放入“红、蓝”2 个抽屉，由鸽巢原理必有至少 "
                "$\\lceil 5/2 \\rceil = 3$ 条边同色。不妨设 $v_0 u_1, v_0 u_2, v_0 u_3$ 均为红边。</li>"
                "<li><strong>考察 3 邻点内部连边：</strong>考察 $u_1, u_2, u_3$ 两两之间的 3 条边 $u_1 u_2, u_2 u_3, u_1 u_3$："
                "<ul><li>若其中至少有一条红边（不妨设 $u_1 u_2$ 为红），则 $v_0, u_1, u_2$ 构成<strong>红色 $K_3$</strong>；</li>"
                "<li>若三条边皆非红，则 $u_1 u_2, u_2 u_3, u_1 u_3$ 全为蓝，构成<strong>蓝色 $K_3$</strong>。</li></ul>"
                "两种情况均产生单色三角形，故 $R(3,3) \\le 6$。</li>"
                "<li><strong>证明下界 $R(3,3) &gt; 5$（$K_5$ 显式反例）：</strong>将 $K_5$ 的 5 个顶点标为 $\\mathbb{Z}_5 = \\{0,1,2,3,4\\}$，"
                "按循环差 $d = (v-u)\\bmod 5$ 染色："
                '<div class="formula-box">'
                "$d \\in \\{1, 4\\}$（外五边形环 $0\\text{-}1\\text{-}2\\text{-}3\\text{-}4\\text{-}0$）染<strong>红</strong>；"
                "$d \\in \\{2, 3\\}$（内五角星 $0\\text{-}2\\text{-}4\\text{-}1\\text{-}3\\text{-}0$）染<strong>蓝</strong>。"
                "</div>"
                "红子图与蓝子图均同构于 5 环 $C_5$，不含 3-环 $K_3$，故无单色三角形，得 $R(3,3) \\ge 6$。</li>"
                "<li><strong>汇总结论：</strong>上下界夹逼得 $R(3,3) = 6$。</li>"
                "</ol>"
            ),
            check_html=(
                "Python 枚举 $K_5$ 全部 $\\binom{5}{3}=10$ 个三元组验证零红 $K_3$、零蓝 $K_3$；并暴力穷举 $K_6$ 全部 $2^{15}=32768$ 种染色，"
                "确认无任何反例。<strong>考场失分红线：</strong>只证 $R(3,3)\\le 6$ 不给 $K_5$ 反例只能拿一半分！"
            ),
        )
    )

    # C6A-02: At least TWO monochromatic triangles in K6
    probs.append(
        _make_prob(
            pid="C6A-02",
            subfamily=sub,
            layout="single",
            params_tag="K₆ 升级 | 必含 ≥2 个单色△ | 分情况 + Goodman 双算",
            title="宴会 6 人升级题：任意 6 人中必存在至少两个单色三角形",
            source_ref="PPT4 例 1 经典拔高 / Goodman 定理特例",
            answer_short="≥ 2 个单色△（最紧）",
            statement_html=(
                "用红、蓝二色给 $K_6$ 的全部 15 条边任意染色，证明其中必存在<strong>至少 2 个</strong>单色三角形（可同色也可异色）；"
                "并给出一种恰含 2 个单色三角形的 $K_6$ 染色方案以说明“2”是最紧下界。"
            ),
            visual_svg=svg_c6a02_two_triangles(),
            visual_caption="左/中：锁定第 1 个红△ ABC 后，外 3 点 {D,E,F} 必逼出第 2 个单色△；右：两红 K₃ + 跨边蓝 K₃,₃ 恰含 2 个单色△。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>锁定第 1 个单色三角形：</strong>由 $R(3,3)=6$，必存在至少 1 个单色三角形，不妨设为红色 $\\triangle ABC$，"
                "记其余 3 个顶点为 $D, E, F$。</li>"
                "<li><strong>情况 1（外点向 $\\triangle ABC$ 发出 $\\ge 2$ 条红边）：</strong>若 $D,E,F$ 中某点（设 $D$）向 $\\{A,B,C\\}$ 连有至少 2 条红边"
                "（如 $DA, DC$ 为红），因 $AC$ 为红，立即得第 2 个红色三角形 $\\triangle DAC$。</li>"
                "<li><strong>情况 2（外 3 点各自向 $\\triangle ABC$ 至多 1 条红边）：</strong>此时 $D,E,F$ 每点向 $\\{A,B,C\\}$ 均至少有 $3-1=2$ 条蓝边。"
                "考察 $\\{D,E,F\\}$ 内部 3 条边："
                "<ul><li>若 $DE, EF, FD$ 全为红，则 $\\triangle DEF$ 即为第 2 个红色三角形；</li>"
                "<li>否则至少有一条蓝边（设 $DE$ 为蓝）。因 $D, E$ 各自在 3 元集 $\\{A,B,C\\}$ 中有 $\\ge 2$ 个蓝邻，"
                "由鸽巢原理（$2+2=4 &gt; 3$），必存在公共蓝邻 $X \\in \\{A,B,C\\}$，于是 $\\triangle DEX$ 为第 2 个（蓝色）三角形！</li></ul></li>"
                "<li><strong>附：Goodman 双算速证（二选一满分法）：</strong>设点 $v$ 的红度为 $r_v$，蓝度为 $5-r_v$。"
                "异色角（一红一蓝相邻边）总数满足"
                '<div class="formula-box">'
                "$\\sum_{v=1}^{6} r_v(5-r_v) = r_1(5-r_1)+r_2(5-r_2)+r_3(5-r_3)+r_4(5-r_4)+r_5(5-r_5)+r_6(5-r_6) \\le 6 \\times 6 = 36$"
                "（因整数 $r(5-r)\\le 2\\times 3 = 6$）。"
                "</div>"
                "每个异色三角形恰含 2 个异色角，故异色三角形至多 $36/2=18$ 个，单色三角形至少 $\\binom{6}{3}-18 = 20-18 = 2$ 个！</li>"
                "<li><strong>最紧构造（恰 2 个）：</strong>将 6 点分为 $\\{A,B,C\\}$ 与 $\\{D,E,F\\}$，两组内部 6 边全染红（2 个红 $K_3$），"
                "跨组 9 边全染蓝（构成二部图 $K_{3,3}$，无奇环故无蓝 $K_3$），恰含 2 个单色三角形。</li>"
                "</ol>"
            ),
            check_html=(
                "Python 暴力穷举 $K_6$ 全部 $2^{15}=32768$ 种二染色，实测单色三角形最小值为 $\\mathbf{2}$，且上述 $2K_3 \\cup K_{3,3}$ 染色恰为 2。"
                "<strong>避坑：</strong>情况 2 中只需“存在一条蓝边 $DE$”即可直接鸽巢，不必细分 1 蓝/2 蓝/3 蓝三支！"
            ),
        )
    )

    # C6A-03: R(3,4) = 9
    probs.append(
        _make_prob(
            pid="C6A-03",
            subfamily=sub,
            layout="single",
            params_tag="R(3,4)=9 | 9×3=27 握手奇偶矛盾 + K₈ 循环反例",
            title="经典 Ramsey 数 R(3,4) = 9 完整证明（握手奇偶反证 + K₈ 反例）",
            source_ref="PPT4 定理 6 应用 / 经典考场压轴证明",
            answer_short="R(3,4) = 9",
            statement_html=(
                "证明 $R(3,4)=9$：即对 $K_9$ 的边任意红蓝二染色必含红 $K_3$ 或蓝 $K_4$；"
                "同时构造 $K_8$ 的一种红蓝二染色，证明其既不含红 $K_3$ 也不含蓝 $K_4$。"
            ),
            visual_svg=svg_c6a03_r34(),
            visual_caption="左：$K_8$ 在 $\\mathbb{Z}_8$ 上红边取步长 $\\pm 1, 4$（每点 $d_R=3, d_B=4$）的反例图；右：$K_9$ 奇偶握手反证链。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>证明上界 $R(3,4) \\le 9$（握手定理奇偶反证）：</strong>反设存在不含红 $K_3$ 且不含蓝 $K_4$ 的 $K_9$ 二染色。"
                "对任意顶点 $v \\in V(K_9)$，记其红度为 $d_R(v)$、蓝度为 $d_B(v)$，满足 $d_R(v)+d_B(v)=8$："
                "<ul><li>若 $d_R(v) \\ge 4$，则其 4 个红邻点内部不能有任何红边（否则与 $v$ 成红 $K_3$），故内部全蓝成蓝 $K_4$，矛盾！因此 $d_R(v) \\le 3$；</li>"
                "<li>若 $d_B(v) \\ge 6$，因 $R(3,3)=6$，其 6 个蓝邻点必含红 $K_3$ 或蓝 $K_3$（与 $v$ 构成蓝 $K_4$），矛盾！因此 $d_B(v) \\le 5$。</li></ul></li>"
                "<li><strong>卡死全图正则并触发奇数矛盾：</strong>由 $d_R(v) \\le 3$、$d_B(v) \\le 5$ 且 $d_R(v)+d_B(v)=8$，"
                "必对全部 9 个顶点恒有 $d_R(v)=3$ 且 $d_B(v)=5$。对红子图应用握手定理："
                '<div class="formula-box">'
                "$\\sum_{v=1}^{9} d_R(v) = \\underbrace{3+3+3+3+3+3+3+3+3}_{9\\text{ 项}} = 9 \\times 3 = 27 = 2|E_R|$。"
                "</div>"
                "左边 27 为奇数，右边 $2|E_R|$ 为偶数，矛盾！故 $R(3,4) \\le 9$。</li>"
                "<li><strong>证明下界 $R(3,4) &gt; 8$（$K_8$ 循环图反例）：</strong>顶点标为 $\\mathbb{Z}_8 = \\{0,1,\\dots,7\\}$，按差 $d=(v-u)\\bmod 8$ 染色："
                "<ul><li><strong>红边</strong>：$d \\in \\{1, 4, 7\\}$（外八环 + 4 条主对角线，每点红度 $d_R=3$）。任意两红差之和在 $\\mathbb{Z}_8$ 中为 $\\{0,2,3,5,6\\}$，均不在 $\\{1,4,7\\}$ 中，故<strong>零红 $K_3$</strong>！</li>"
                "<li><strong>蓝边</strong>：$d \\in \\{2, 3, 5, 6\\}$（每点蓝度 $d_B=4$）。反设存在蓝 $K_4$，由对称性设含顶点 $0$，另 3 点必选自 $0$ 的 4 个蓝邻 $\\{2,3,5,6\\}$；"
                "但 $(2,3)$、$(5,6)$ 差为 1 皆红，$(2,6)$、$(3,5)$ 差分别为 4（红）与 2（蓝），四点中含红边 $(2,3),(5,6),(2,6)$，无法任取 3 点两两蓝连，故<strong>零蓝 $K_4$</strong>！</li></ul></li>"
                "<li><strong>结论：</strong>综上 $R(3,4) = 9$。</li>"
                "</ol>"
            ),
            check_html=(
                "Python 遍历 $K_8$ 全部 $\\binom{8}{3}=56$ 个三元组和 $\\binom{8}{4}=70$ 个四元组，实测零红 $K_3$ 且零蓝 $K_4$。"
                "<strong>记忆口诀：</strong>$K_8$ 红差记“$\\pm 1$ 和对径 $4$”，$K_9$ 上界记“$d_R\\le 3, d_B\\le 5 \\Rightarrow 9\\times 3=27$ 奇矛盾”！"
            ),
        )
    )

    # C6A-04: R(3,4) <= 10 vs 9
    probs.append(
        _make_prob(
            pid="C6A-04",
            subfamily=sub,
            layout="single",
            params_tag="R(3,4)≤10 vs 9 | PPT4 引理标准递推与降 1 机制对照",
            title="标准递推法证 R(3,4) ≤ 10 与为何可进一步压降至 9 的核心对照",
            source_ref="PPT4 引理 2 / 引理 3（递推与奇偶强化衔接）",
            answer_short="递推≤10，奇偶降 1 得 9",
            statement_html=(
                "（1）用 PPT4 标准定点递推法直接证明 $R(3,4) \\le 10$；"
                "（2）对比分析为何 $n=10$ 仅靠单点鸽巢即成立，而降至 $n=9$ 时必须引入全局握手奇偶条件。"
            ),
            visual_svg=svg_c6a04_10_vs_9(),
            visual_caption="左：$K_{10}$ 定点 9 边严大于警戒和 $3+5=8$，单点直接击穿；右：$K_9$ 定点 8 边恰卡死 $3+5$，由全局奇偶锁死。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>标准递推上界 $R(3,4) \\le R(2,4) + R(3,3) = 4 + 6 = 10$：</strong>在任意红蓝二染色的 $K_{10}$ 中固定一顶点 $v_0$，"
                "其关联的 9 条边被染成红、蓝两色，记红度 $d_R(v_0)$、蓝度 $d_B(v_0)$，则 $d_R(v_0) + d_B(v_0) = 9$。</li>"
                "<li><strong>单点非均匀鸽巢分流：</strong>因警戒容量 $(4-1)+(6-1) = 3+5 = 8 &lt; 9$，必出现以下二者之一："
                "<ul><li><strong>分支 A（$d_R(v_0) \\ge 4$）：</strong>考察这 4 个红邻点；若其间有任一红边，则与 $v_0$ 构成红 $K_3$；否则这 4 点两两蓝连，直接构成蓝 $K_4$。</li>"
                "<li><strong>分支 B（$d_B(v_0) \\ge 6$）：</strong>因 $R(3,3)=6$，这 6 个蓝邻点内部必含红 $K_3$（直接完成）或蓝 $K_3$（加上 $v_0$ 构成蓝 $K_4$）。</li></ul>"
                "由此一步得 $R(3,4) \\le 10$。</li>"
                "<li><strong>为何 $10$ 能降到 $9$（核心机制对比表）：</strong>"
                '<table class="term-table">'
                "<thead><tr><th>规模 $n$</th><th>单点度数 $n-1$</th><th>警戒和 $(a-1)+(b-1)$</th><th>是否单点溢出</th><th>逃生条件与最终结果</th></tr></thead>"
                "<tbody>"
                "<tr><td>$n=10$</td><td>$9$</td><td>$3+5=8$</td><td><strong>是（$9&gt;8$）</strong></td><td>无逃生口，直接得 $R(3,4)\\le 10$</td></tr>"
                "<tr><td>$n=9$</td><td>$8$</td><td>$3+5=8$</td><td>否（恰相等）</td><td>全 9 点被迫 $d_R=3$，$\\sum d_R = 27$ 奇矛盾 ⇒ <strong>降为 9</strong></td></tr>"
                "<tr><td>$n=8$</td><td>$7$</td><td>$3+5=8$</td><td>否（$7&lt;8$）</td><td>允许 $d_R=3, d_B=4$（$8\\times 3=24$ 偶），存在 $K_8$ 反例</td></tr>"
                "</tbody></table></li>"
                "<li><strong>考场策略：</strong>若题目只要求证 $R(3,4) \\le 10$，用第 1–2 步 5 行拿满分；若要求证精确值 $R(3,4)=9$，必须切至 <code>C6A-03</code> 的握手奇偶法并配 $K_8$ 反例！</li>"
                "</ol>"
            ),
            check_html=(
                "验证关键算式：$R(2,4)+R(3,3) = 4+6 = 10$；两项同偶（$4,6$ 均偶）满足奇偶强化条件，故减 1 得 $9$。"
                "<strong>审题提醒：</strong>看清题目问的是“证明 $\\le 10$”还是“求精确值 $=9$”，切勿混淆！"
            ),
        )
    )

    # C6A-05: R(3,5) = 14
    probs.append(
        _make_prob(
            pid="C6A-05",
            subfamily=sub,
            layout="single",
            params_tag="R(3,5)=14 | 递推 5+9=14 + K₁₃ 步长 ±1,±5 反例",
            title="经典 Ramsey 数 R(3,5) = 14 完整证明（定点法 + K₁₃ 循环反例）",
            source_ref="PPT4 定理 5 进阶 / Greenwood–Gleason 1955",
            answer_short="R(3,5) = 14",
            statement_html=(
                "证明 $R(3,5)=14$：（1）用递推与定点法证明 $R(3,5) \\le 14$（并说明为何奇偶定理不能降为 13）；"
                "（2）在 $K_{13}$ 上构造循环图反例，证明 $R(3,5) &gt; 13$。"
            ),
            visual_svg=svg_c6a05_r35(),
            visual_caption="左：$K_{13}$ 在 $\\mathbb{Z}_{13}$ 上红边取差集 $D=\\{\\pm 1, \\pm 5\\}=\\{1,5,8,12\\}$ 的反例图；右：$K_{14}$ 定点双分支证明。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>上界 $R(3,5) \\le 14$（递推 + 定点直证）：</strong>由基本递推式得 $R(3,5) \\le R(2,5)+R(3,4) = 5+9 = 14$。"
                "手写定点法：在 $K_{14}$ 中任取一点 $v_0$，其关联 13 条边满足 $d_R(v_0)+d_B(v_0)=13$。因警戒和 $(5-1)+(9-1)=4+8=12 &lt; 13$："
                "<ul><li>若 $d_R(v_0) \\ge 5$：这 5 个红邻中若有红边则与 $v_0$ 成红 $K_3$；否则全蓝成蓝 $K_5$；</li>"
                "<li>若 $d_B(v_0) \\ge 9$：因 $R(3,4)=9$，这 9 个蓝邻必含红 $K_3$ 或蓝 $K_4$（加 $v_0$ 成蓝 $K_5$）。</li></ul>"
                "<em>为何不能再减 1？</em>因 $R(2,5)=5$ 与 $R(3,4)=9$ 皆为奇数，在 $K_{13}$ 上全点 $d_R=4, d_B=8$ 时 $\\sum d_R = 13\\times 4 = 52$ 为偶数，无握手矛盾！</li>"
                "<li><strong>下界 $R(3,5) &gt; 13$（$K_{13}$ 循环反例）：</strong>顶点取 $\\mathbb{Z}_{13}=\\{0,1,\\dots,12\\}$，令红差集为四次剩余子群"
                '<div class="formula-box">'
                "$D = \\langle 5 \\rangle = \\{1, 5, 8, 12\\} = \\{\\pm 1, \\pm 5\\} \\pmod{13}$，"
                "边 $uv$ 染红当且仅当 $(u-v)\\bmod 13 \\in D$，其余 8 个差 $\\{2,3,4,6,7,9,10,11\\}$ 染蓝。"
                "</div></li>"
                "<li><strong>验证零红 $K_3$：</strong>若 $u,v,w$ 成红 $K_3$，则两红差之和仍在 $D$ 中。逐项计算 $D+D \\pmod{13}$："
                "$1+1=2,\\; 1+5=6,\\; 1+8=9,\\; 1+12=0,\\; 5+5=10,\\; 5+8=0,\\; 5+12=4,\\; 8+8=3,\\; 8+12=7,\\; 12+12=11$，"
                "结果集 $\\{0,2,3,4,6,7,9,10,11\\}$ 与 $D=\\{1,5,8,12\\}$ 完全不交，故<strong>无红 $K_3$</strong>！</li>"
                "<li><strong>验证零蓝 $K_5$（手算无遗漏）：</strong>由循环对称设含顶点 $0$，另 4 点须选自 $0$ 的 8 个蓝邻 $N_B(0)=\\{2,3,4,6,7,9,10,11\\}$ 且两两蓝连（即红独立集）。"
                "将 $N_B(0)$ 分为两部分：① $\\{2,3,4,9,10\\}$ 构成红 5-环 $2\\text{-}3\\text{-}4\\text{-}9\\text{-}10\\text{-}2$（差依次为 $1,1,5,1,5\\in D$），至多取 2 点；"
                "② $\\{6,7,11\\}$ 含红边 $(6,7)$（差 1）与 $(6,11)$（差 5），若仅取 $\\le 1$ 点则总数 $\\le 2+1=3 &lt; 4$；"
                "若取 2 点则必取 $\\{7,11\\}$，此时 $7$ 禁 $2$（差 5）、$11$ 禁 $3,10$（差 8,1），① 中仅剩红边 $(4,9)$（差 5）至多再取 1 点，总数仍 $\\le 3 &lt; 4$！故<strong>零蓝 $K_5$</strong>！</li>"
                "</ol>"
            ),
            check_html=(
                "Python 实测遍历 $K_{13}$ 全部 $\\binom{13}{3}=286$ 个三元组和 $\\binom{13}{5}=1287$ 个五元组，确认零红 $K_3$、零蓝 $K_5$，$R(3,5)=14$ 精确无误！"
            ),
        )
    )

    # C6A-06: R(4,4) = 18
    probs.append(
        _make_prob(
            pid="C6A-06",
            subfamily=sub,
            layout="single",
            params_tag="R(4,4)=18 | 递推 9+9=18 + K₁₇ Paley 二次剩余反例",
            title="经典对角 Ramsey 数 R(4,4) = 18（定点法 + K₁₇ Paley 二次剩余构造）",
            source_ref="PPT4 定理 5 进阶 / Paley 图 P(17)",
            answer_short="R(4,4) = 18",
            statement_html=(
                "证明 $R(4,4)=18$：（1）用递推与定点法证明 $R(4,4) \\le 18$；"
                "（2）给出 $K_{17}$ 的 Paley 二次剩余染色构造，解释其自补对称性并验证其不含红 $K_4$ 与蓝 $K_4$。"
            ),
            visual_svg=svg_c6a06_r44_paley(),
            visual_caption="左：Paley 图 $P(17)$ 中顶点 0 的 8 个红邻 $QR_{17}$ 及其内部红边（不含 $K_3$）；右：$\\mathbb{Z}_{17}$ 二次剩余表。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>上界 $R(4,4) \\le 18$：</strong>由对称性与递推式得 $R(4,4) \\le R(3,4)+R(4,3) = 9+9 = 18$。"
                "定点法直证：在 $K_{18}$ 中固定 $v_0$，其关联 17 条边染红蓝二色，由鸽巢原理至少有 $\\lceil 17/2 \\rceil = 9$ 条同色（不妨设红）。"
                "在这 9 个红邻点中，因 $R(3,4)=9$，必含红 $K_3$（与 $v_0$ 合成红 $K_4$）或蓝 $K_4$（直接完成）。"
                "注：$R(3,4)=9$ 为奇数，不触发奇偶减 1。</li>"
                "<li><strong>下界 $R(4,4) &gt; 17$（Paley 图 $P(17)$ 构造）：</strong>顶点取有限域 $\\mathbb{Z}_{17}=\\{0,1,\\dots,16\\}$。"
                "逐项计算全部非零平方 $x^2 \\bmod 17$："
                '<div class="formula-box">'
                "$1^2\\equiv 1,\\; 2^2\\equiv 4,\\; 3^2\\equiv 9,\\; 4^2\\equiv 16,\\; 5^2\\equiv 8,\\; 6^2\\equiv 2,\\; 7^2\\equiv 15,\\; 8^2\\equiv 13 \\pmod{17}$。<br>"
                "红差集（二次剩余）：$QR_{17} = \\{1, 2, 4, 8, 9, 13, 15, 16\\}$；蓝差集（非剩余）：$NQR_{17} = \\{3, 5, 6, 7, 10, 11, 12, 14\\}$。"
                "</div>"
                "因 $-1 \\equiv 16 = 4^2 \\in QR_{17}$（$17 \\equiv 1 \\pmod 4$），$(u-v)\\in QR_{17} \\iff (v-u)\\in QR_{17}$，染色对无向边良定义！</li>"
                "<li><strong>自补对称性（红蓝同构）：</strong>任取非剩余 $3 \\in NQR_{17}$，映射 $\\phi(x)=3x \\bmod 17$ 将 $QR_{17}$ 双射到 $NQR_{17}$，"
                "故红子图与蓝子图同构！只需证<strong>无红 $K_4$</strong>，即自动得<strong>无蓝 $K_4$</strong>。</li>"
                "<li><strong>验证无红 $K_4$：</strong>由点传递性，若含红 $K_4$ 则必存在含顶点 $0$ 的红 $K_4$，等价于 $0$ 的红邻集 $QR_{17}=\\{1,2,4,8,9,13,15,16\\}$ 内部含红 $K_3$。"
                "再由乘 $QR_{17}$ 的缩放传递性，可设该红 $K_3$ 含 $1$；在 $QR_{17}$ 中与 $1$ 差在 $QR_{17}$ 的点只有 $2, 9, 16$（因 $2-1=1, 9-1=8, 16-1=15 \\in QR_{17}$，其余差 $3,7,12,14 \\in NQR_{17}$）。"
                "检验 $\\{2, 9, 16\\}$ 两两之差：$9-2=7, 16-9=7, 16-2=14$，<strong>全部属于 $NQR_{17}$（蓝边）</strong>！故无红 $K_3$，从而 $P(17)$ 无红 $K_4$、无蓝 $K_4$！</li>"
                "</ol>"
            ),
            check_html=(
                "Python 枚举 $K_{17}$ 全部 $\\binom{17}{4}=2380$ 个四元组，验证 Paley $P(17)$ 零红 $K_4$ 且零蓝 $K_4$。"
                "<strong>手算妙招：</strong>利用点传递 + 乘 $QR_{17}$ 缩放，把 $2380$ 组暴力验证压缩为仅检查 $\\{2,9,16\\}$ 的 3 条差（$7,7,14$），考试 30 秒写完！"
            ),
        )
    )

    # C6A-07: R(3,3,3;2) = 17
    probs.append(
        _make_prob(
            pid="C6A-07",
            subfamily=sub,
            layout="single",
            params_tag="R(3,3,3;2)=17 | PPT4 例 6 | 16÷3→6=R(3,3) + 1–16同构",
            title="三色 Ramsey 数 R(3,3,3; 2) = 17（PPT4 例 6 与 1–16 三划分同构）",
            source_ref="PPT4 例 6（17 人三色通信/三角形问题）",
            answer_short="R(3,3,3;2) = 17",
            statement_html=(
                "（1）用红、蓝、绿三色给 $K_{17}$ 的边任意染色，证明必存在单色三角形（即 $R(3,3,3;2) \\le 17$）；"
                "（2）说明该结论如何经差值染色直接推出“$\\{1,2,\\dots,16\\}$ 分三组必有同组 $x+y=z$”；"
                "（3）简述 $K_{16}$ 经有限域 $\\mathbb{F}_{16}$ 立方陪集得到的无单色三角形下界构造，锁死 $R(3,3,3;2)=17$。"
            ),
            visual_svg=svg_c6a07_r333(),
            visual_caption="左：$K_{17}$ 定点 16 边分 3 色降维至 $K_6$（$R(3,3)=6$）；右：1–16 差值染色同构与 $\\mathbb{F}_{16}$ 下界 $K_{16}$。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>证明上界 $R(3,3,3;2) \\le 17$（PPT4 例 6 标准步骤）：</strong>在任意红、蓝、绿三染色的 $K_{17}$ 中固定一顶点 $v_0$，"
                "与 $v_0$ 关联的边共有 $17-1=16$ 条。将 16 条边按 3 种颜色放入 3 个抽屉，由鸽巢原理必有至少 "
                "$\\lceil 16/3 \\rceil = 6$ 条边同色。不妨设 $v_0$ 向 6 元子集 $S = \\{u_1,\\dots,u_6\\}$ 所连的 6 条边全为红色。</li>"
                "<li><strong>降维至二色 $R(3,3)=6$：</strong>考察子集 $S$ 内部诱导的完全图 $K_6$："
                "<ul><li>若 $S$ 内至少有一条红边 $u_i u_j$，则 $v_0 u_i u_j$ 构成<strong>红色 $K_3$</strong>；</li>"
                "<li>若 $S$ 内无任何红边，则 $K_6$ 的所有边仅用蓝、绿二色染色。由 $R(3,3)=6$，必存在<strong>蓝色 $K_3$ 或绿色 $K_3$</strong>！</li></ul>"
                "故 $R(3,3,3;2) \\le 17$。</li>"
                "<li><strong>与 1–16 三划分的差值染色同构：</strong>给定 $\\{1,2,\\dots,16\\}$ 的任意三划分（红/蓝/绿），"
                "令 $K_{17}$ 顶点为 $\\{0,1,\\dots,16\\}$，规定边 $\\{i,j\\}$（$i &lt; j$）染差值 $j-i \\in \\{1,\\dots,16\\}$ 的颜色。"
                "由上界 $K_{17}$ 必有单色三角形 $i &lt; j &lt; k$，令 $x=j-i, y=k-j, z=k-i$，则 $x,y,z$ 同色且满足 $x+y=z$！</li>"
                "<li><strong>下界 $R(3,3,3;2) &gt; 16$（$\\mathbb{F}_{16}$ 立方陪集）：</strong>在 16 元域 $\\mathbb{F}_{16} = \\mathbb{F}_2[x]/(x^4+x+1)$ 中，"
                "乘法群 $\\mathbb{F}_{16}^* \\cong \\mathbb{Z}_{15}$ 的立方子群及其 3 个陪集 $C_0, C_1, C_2$ 各含 5 元且均无和（因特征 2 有 $-y=y$），"
                "按 $u \\oplus v$ 所属陪集给 $K_{16}$ 染色即得零单色三角形，故精确值 $R(3,3,3;2)=17$！</li>"
                "</ol>"
            ),
            check_html=(
                "Python 构造 $\\mathbb{F}_{16}$ 立方陪集 3 染色并遍历 $K_{16}$ 全部 $\\binom{16}{3}=560$ 个三元组，实测零单色三角形！"
                "<strong>精准辨析：</strong>1–16 三划分推论只需 $K_{17}$ 上界，而 $\\{1..13\\}$ 是线性加法群反例，$K_{16}$ 反例必须用 $\\mathbb{F}_2^4$ 异或群才能做到 16 点！"
            ),
        )
    )

    # C6A-08: General 3-color bound + R(3,3,4;2)
    probs.append(
        _make_prob(
            pid="C6A-08",
            subfamily=sub,
            layout="single",
            params_tag="三色通式 R(p,q,r) ≤ a+b+c−1 | R(3,3,4;2)≤34（精确=30）",
            title="一般三色 Ramsey 上界递推与 R(3,3,4; 2) 界值精析",
            source_ref="PPT4 定理 5 三色扩展 / Radziszowski Ramsey 综述",
            answer_short="≤a+b+c−1; R(3,3,4)=30≤34",
            statement_html=(
                "（1）证明三色 Ramsey 数的边界等式 $R(2,q,r;2)=R(q,r;2)$ 与一般递推上界："
                "$$R(p,q,r;2) \\le R(p-1,q,r;2) + R(p,q-1,r;2) + R(p,q,r-1;2) - 1 \\quad (p,q,r \\ge 2);$$"
                "（2）用该递推式计算 $R(3,3,3;2)$ 与 $R(3,3,4;2)$ 的递推上界，并对照 $R(3,3,4;2)=30$ 的已知精确值。"
            ),
            visual_svg=svg_c6a08_r334_gen3(),
            visual_caption="三色定点 $v_0$ 的非均匀鸽巢三路分流结构及 $R(3,3,3)\\le 17$、$R(3,3,4)\\le 34$（精确值 30）数值对照。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>边界退化等式 $R(2,q,r;2) = R(q,r;2)$：</strong>红色 $K_2$ 即任意 1 条红边。"
                "若 $K_N$ 不含红 $K_2$，则全部边均无红色，等价于仅用蓝、绿二色染色，故避免蓝 $K_q$ 与绿 $K_r$ 的最小顶点数恰为二色 Ramsey 数 $R(q,r)$。</li>"
                "<li><strong>一般三色递推证明（非均匀鸽巢法）：</strong>简记 $a=R(p-1,q,r)$，$b=R(p,q-1,r)$，$c=R(p,q,r-1)$，取 $N = a + b + c - 1$。"
                "在任意三染色的 $K_N$ 中固定一顶点 $v_0$，与 $v_0$ 关联的边总数为："
                '<div class="formula-box">'
                "$N - 1 = a + b + c - 2 = (a - 1) + (b - 1) + (c - 1) + 1$。"
                "</div>"
                "由推广鸽巢原理（<code>C6A-12</code>），至少出现以下三种情形之一："
                "<ul><li><strong>红邻 $|N_R(v_0)| \\ge a = R(p-1,q,r)$：</strong>$N_R(v_0)$ 内必含红 $K_{p-1}$（加 $v_0$ 成红 $K_p$）、蓝 $K_q$ 或绿 $K_r$；</li>"
                "<li><strong>蓝邻 $|N_B(v_0)| \\ge b = R(p,q-1,r)$：</strong>$N_B(v_0)$ 内必含红 $K_p$、蓝 $K_{q-1}$（加 $v_0$ 成蓝 $K_q$）或绿 $K_r$；</li>"
                "<li><strong>绿邻 $|N_G(v_0)| \\ge c = R(p,q,r-1)$：</strong>$N_G(v_0)$ 内必含红 $K_p$、蓝 $K_q$ 或绿 $K_{r-1}$（加 $v_0$ 成绿 $K_r$）。</li></ul>"
                "故 $R(p,q,r;2) \\le a + b + c - 1$！</li>"
                "<li><strong>代入计算（逐项展开）：</strong>"
                "<ul><li>对 $(3,3,3)$：$a=R(2,3,3)=R(3,3)=6$，$b=6$，$c=6$，得 $R(3,3,3;2) \\le 6 + 6 + 6 - 1 = \\mathbf{17}$（打满精确值！）。</li>"
                "<li>对 $(3,3,4)$：$a=R(2,3,4)=R(3,4)=9$，$b=R(3,2,4)=R(3,4)=9$，$c=R(3,3,3)=17$，故基本递推给出"
                "$R(3,3,4;2) \\le 9 + 9 + 17 - 1 = \\mathbf{34}$。</li></ul></li>"
                "<li><strong>精确值衔接说明：</strong>基本递推界为 $34$；进一步结合精细度序列分析与计算机辅助搜索（Piwakowski–Radziszowski 1998，配 Kalbfleisch 1966 的 $K_{29}$ 下界），"
                "已证得精确值 $R(3,3,4;2) = \\mathbf{30}$（自然满足 $30 \\le 34$）。考试手证应老实写通式推导与 $9+9+17-1=34$，并注明精确值为 $30$！</li>"
                "</ol>"
            ),
            check_html=(
                "Python 核验警戒边数 $(a-1)+(b-1)+(c-1)+1 = a+b+c-2$，加 $v_0$ 得 $N=a+b+c-1$；注意<strong>三色减 1，二色不减 1</strong>"
                "（一般 $k$ 色递推为 $\\sum_{i=1}^k R(\\dots,p_i-1,\\dots) - k + 2$：当 $k=2$ 减 $0$，当 $k=3$ 减 $1$，当 $k=4$ 减 $2$！）。"
            ),
        )
    )

    # C6A-09: Base cases + General recursion R(p,q) <= R(p-1,q) + R(p,q-1)
    probs.append(
        _make_prob(
            pid="C6A-09",
            subfamily=sub,
            layout="single",
            params_tag="PPT4 定理 4–5 | 基例 + R(p,q) ≤ R(p−1,q)+R(p,q−1) 完整证明",
            title="Ramsey 基例性质与一般递推上界 R(p,q) ≤ R(p−1,q) + R(p,q−1) 完整证明",
            source_ref="PPT4 定理 4 / 定理 5（Ramsey 存在性与基本递推）",
            answer_short="R(p,q) ≤ R(p−1,q)+R(p,q−1)",
            statement_html=(
                "（1）证明基本性质：$R(p,1)=R(1,q)=1$，$R(p,2)=p$，$R(2,q)=q$，以及对称性 $R(p,q)=R(q,p)$；"
                "（2）证明对所有整数 $p, q \\ge 2$，Ramsey 数 $R(p,q)$ 有限存在，且满足基本递推不等式"
                "$$R(p,q) \\le R(p-1,q) + R(p,q-1).$$"
            ),
            visual_svg=svg_c6a09_rec_general(),
            visual_caption="$K_N$（$N=R(p-1,q)+R(p,q-1)$）围绕定点 $v_0$ 分裂为红邻 $N_R(v_0)$ 与蓝邻 $N_B(v_0)$ 的归纳证明骨架。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>基例与对称性：</strong>"
                "<ul><li><strong>对称性 $R(p,q)=R(q,p)$：</strong>互换红蓝两色即得一一对应，结论显然。</li>"
                "<li><strong>$R(p,1)=1$：</strong>单顶点 $K_1$ 本身就是蓝 $K_1$（不含边，条件空真），故 1 个点即满足。</li>"
                "<li><strong>$R(p,2)=p$（对称得 $R(2,q)=q$）：</strong>在 $K_p$ 中，若存在任意 1 条蓝边则直接得蓝 $K_2$；若无任何蓝边则全红成红 $K_p$，故 $R(p,2) \\le p$。"
                "而 $K_{p-1}$ 全染红时既无蓝 $K_2$ 又无红 $K_p$，故 $R(p,2) &gt; p-1$，从而精确等于 $p$！</li></ul></li>"
                "<li><strong>对 $s = p + q$ 施数学归纳（证有限存在与递推上界）：</strong>"
                "归纳奠基：$p=2$ 或 $q=2$ 时 $R(2,q)=q, R(p,2)=p$ 均存在且满足 $R(2,q)=q \\le 1 + (q-1) = R(1,q)+R(2,q-1)$。"
                "归纳假设：设对一切满足 $p'+q' &lt; p+q$ 的正整数对，$R(p',q')$ 均存在，特别记 $a = R(p-1,q)$，$b = R(p,q-1)$。</li>"
                "<li><strong>定点鸽巢构造（核心步骤）：</strong>令 $N = a + b = R(p-1,q) + R(p,q-1)$，考虑任意红蓝二染色的 $K_N$。"
                "任选一顶点 $v_0$，记红邻集为 $N_R(v_0)$、蓝邻集为 $N_B(v_0)$，则："
                '<div class="formula-box">'
                "$|N_R(v_0)| + |N_B(v_0)| = N - 1 = a + b - 1 = (a - 1) + (b - 1) + 1$。"
                "</div>"
                "若同时有 $|N_R(v_0)| \\le a-1$ 与 $|N_B(v_0)| \\le b-1$，相加得 $N-1 \\le a+b-2$，矛盾！故必有 $|N_R(v_0)| \\ge a$ 或 $|N_B(v_0)| \\ge b$。</li>"
                "<li><strong>双分支归纳收官：</strong>"
                "<ul><li>若 $|N_R(v_0)| \\ge a = R(p-1,q)$，则 $N_R(v_0)$ 诱导子图必含红 $K_{p-1}$（与 $v_0$ 合成红 $K_p$）或蓝 $K_q$；</li>"
                "<li>若 $|N_B(v_0)| \\ge b = R(p,q-1)$，则 $N_B(v_0)$ 诱导子图必含红 $K_p$ 或蓝 $K_{q-1}$（与 $v_0$ 合成蓝 $K_q$）。</li></ul>"
                "因此 $R(p,q)$ 必存在且 $R(p,q) \\le R(p-1,q) + R(p,q-1)$，归纳完成！</li>"
                "</ol>"
            ),
            check_html=(
                "Python 验证小规模递推链：$R(3,3)\\le 3+3=6$，$R(3,4)\\le 4+6=10$，$R(3,5)\\le 5+9=14$，$R(4,4)\\le 9+9=18$。"
                "<strong>书写规范：</strong>一定要写清“$|N_R|+|N_B|=N-1=(a-1)+(b-1)+1$”，不要写成 $N=a+b$ 忘了减掉 $v_0$ 自己！"
            ),
        )
    )

    # C6A-10: Parity Strengthening Theorem (PPT4 Theorem 6)
    probs.append(
        _make_prob(
            pid="C6A-10",
            subfamily=sub,
            layout="single",
            params_tag="PPT4 定理 6 | 双偶减 1 奇偶强化定理 | 握手定理完整证明",
            title="Ramsey 奇偶强化定理（双偶减 1）完整握手证明与适用判定",
            source_ref="PPT4 定理 6（奇偶握手强化）",
            answer_short="a,b 均偶 ⇒ R(p,q) ≤ a+b−1",
            statement_html=(
                "设 $p, q \\ge 3$，记 $a = R(p-1, q)$、$b = R(p, q-1)$。"
                "证明：若 $a$ 与 $b$ <strong>均为偶数</strong>，则基本递推上界可严格强化减 1："
                "$$R(p, q) \\le R(p-1, q) + R(p, q-1) - 1.$$"
                "并判定 $(3,4), (3,5), (3,6), (4,4), (4,5)$ 哪些可触发减 1。"
            ),
            visual_svg=svg_c6a10_parity(),
            visual_caption="左：$N=a+b-1$（奇）与 $d_R=a-1$（奇）相乘得奇数度总和，与握手定理矛盾；右：四种奇偶组合真值表。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>反设构造临界图 $K_N$：</strong>令 $N = a + b - 1$。因 $a, b$ 均为偶数，故 $a-1$ 与 $b-1$ 均为奇数，而 $N = a+b-1$ 也是<strong>奇数</strong>。"
                "反设存在 $K_N$ 的一种红蓝二染色，既不含红 $K_p$，也不含蓝 $K_q$。</li>"
                "<li><strong>逐点卡死红度与蓝度：</strong>对<strong>每一个</strong>顶点 $v \\in V(K_N)$，记其红度 $d_R(v)$、蓝度 $d_B(v)$："
                "<ul><li>若某点 $d_R(v) \\ge a = R(p-1,q)$，则其红邻集含红 $K_{p-1}$（与 $v$ 成红 $K_p$）或蓝 $K_q$，矛盾！故 $d_R(v) \\le a - 1$；</li>"
                "<li>若某点 $d_B(v) \\ge b = R(p,q-1)$，则其蓝邻集含红 $K_p$ 或蓝 $K_{q-1}$（与 $v$ 成蓝 $K_q$），矛盾！故 $d_B(v) \\le b - 1$。</li></ul>"
                "又因为 $d_R(v) + d_B(v) = N - 1 = (a - 1) + (b - 1)$，两不等式必须同时取等，即对<strong>全部 $N$ 个顶点</strong>恒有 $d_R(v) = a - 1$（且 $d_B(v) = b - 1$）。</li>"
                "<li><strong>握手定理奇偶爆破：</strong>将红子图 $G_R$ 的所有顶点度数求和："
                '<div class="formula-box">'
                "$2|E(G_R)| = \\sum_{v \\in V(K_N)} d_R(v) = \\underbrace{(a-1)+(a-1)+\\cdots+(a-1)}_{N\\text{ 项}} = N(a-1)$。"
                "</div>"
                "左边 $2|E(G_R)|$ 为偶数，而右边 $N$（奇）$\\times (a-1)$（奇）$=$ <strong>奇数</strong>，产生不可调和的奇偶矛盾！故原反设不成立，$R(p,q) \\le a + b - 1$。</li>"
                "<li><strong>高频参数适用速查表：</strong>"
                '<table class="term-table">'
                "<thead><tr><th>目标 $(p,q)$</th><th>$a=R(p-1,q)$</th><th>$b=R(p,q-1)$</th><th>同偶?</th><th>强化后上界</th><th>已知精确值</th></tr></thead>"
                "<tbody>"
                "<tr><td>$(3,4)$</td><td>$R(2,4)=4$ (偶)</td><td>$R(3,3)=6$ (偶)</td><td><strong>是</strong></td><td>$4+6-1=\\mathbf{9}$</td><td>$9$（紧！）</td></tr>"
                "<tr><td>$(3,5)$</td><td>$R(2,5)=5$ (奇)</td><td>$R(3,4)=9$ (奇)</td><td>否</td><td>$5+9=14$</td><td>$14$（紧！）</td></tr>"
                "<tr><td>$(3,6)$</td><td>$R(2,6)=6$ (偶)</td><td>$R(3,5)=14$ (偶)</td><td><strong>是</strong></td><td>$6+14-1=\\mathbf{19}$</td><td>$18$</td></tr>"
                "<tr><td>$(4,4)$</td><td>$R(3,4)=9$ (奇)</td><td>$R(4,3)=9$ (奇)</td><td>否</td><td>$9+9=18$</td><td>$18$（紧！）</td></tr>"
                "<tr><td>$(4,5)$</td><td>$R(3,5)=14$ (偶)</td><td>$R(4,4)=18$ (偶)</td><td><strong>是</strong></td><td>$14+18-1=\\mathbf{31}$</td><td>$25$</td></tr>"
                "</tbody></table></li>"
                "</ol>"
            ),
            check_html=(
                "Python 检验全部 5 组参数奇偶性与不等式 $R_{\\text{exact}} \\le R_{\\text{parity}}$。"
                "<strong>高危误区：</strong>必须 <strong>$a, b$ 同时为偶</strong>才能减 1；一奇一偶时 $N$ 为偶，双奇时 $a-1$ 为偶，乘积 $N(a-1)$ 都是偶数，握手定理失效！"
            ),
        )
    )

    # C6A-11: Binomial Upper Bound + Exact Values Table
    probs.append(
        _make_prob(
            pid="C6A-11",
            subfamily=sub,
            layout="single",
            params_tag="二项式上界 C(p+q−2,p−1) | 数学归纳 + 常用 Ramsey 精确值总表",
            title="二项式上界 R(p,q) ≤ C(p+q−2, p−1) 归纳证明与常用精确值速查",
            source_ref="PPT4 定理 5 推论（Erdős–Szekeres 1935 二项式界）",
            answer_short="R(p,q) ≤ C(p+q−2, p−1)",
            statement_html=(
                "（1）对 $p + q$ 施数学归纳法，证明经典二项式上界："
                "$$R(p, q) \\le \\binom{p+q-2}{p-1} \\quad (\\forall p, q \\ge 1),$$"
                "并推导出对角指数上界 $R(k,k) \\le \\binom{2k-2}{k-1} &lt; 4^{k-1}$；"
                "（2）整理考场高频二色 Ramsey 精确值与二项式上界速查表。"
            ),
            visual_svg=svg_c6a11_binomial_grid(),
            visual_caption="杨辉三角网格对照：左上蓝色为二项式上界 $\\binom{p+q-2}{p-1}$，右下红色为精确值 $R(p,q)$（绿格取等，黄格严小于上界）。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>归纳奠基（边界 $p=1$ 或 $q=1$，及 $p=2$ 或 $q=2$）：</strong>"
                "<ul><li>当 $p=1$ 时，$R(1,q) = 1 = \\binom{q-1}{0}$；当 $q=1$ 时，$R(p,1) = 1 = \\binom{p-1}{p-1}$，均精确取等。</li>"
                "<li>当 $p=2$ 时，$R(2,q) = q = \\binom{q}{1}$；当 $q=2$ 时，$R(p,2) = p = \\binom{p}{p-1}$，同样精确取等！</li></ul></li>"
                "<li><strong>归纳假设与归纳递推（Pascal 恒等式）：</strong>设对一切满足 $p'+q' &lt; p+q$ 的正整数对结论成立（$p,q \\ge 2$）。"
                "由基本递推式 $R(p,q) \\le R(p-1,q) + R(p,q-1)$ 及归纳假设："
                '<div class="formula-box">'
                "$R(p,q) \\le R(p-1,q) + R(p,q-1) \\le \\binom{(p-1)+q-2}{(p-1)-1} + \\binom{p+(q-1)-2}{p-1} = \\binom{p+q-3}{p-2} + \\binom{p+q-3}{p-1} = \\binom{p+q-2}{p-1}$。"
                "</div>"
                "最后一步用到了组合数 Pascal 恒等式 $\\binom{n-1}{k-1}+\\binom{n-1}{k}=\\binom{n}{k}$（取 $n=p+q-2, k=p-1$）。</li>"
                "<li><strong>对角指数推论：</strong>令 $p=q=k \\ge 2$，由二项式展开 $\\sum_{j=0}^{2k-2}\\binom{2k-2}{j} = (1+1)^{2k-2} = 4^{k-1}$，"
                "而中间项 $\\binom{2k-2}{k-1}$ 仅是展开式其中一项（还有首尾两项 $\\binom{2k-2}{0}=\\binom{2k-2}{2k-2}=1$），故"
                "$R(k,k) \\le \\binom{2k-2}{k-1} \\le 4^{k-1} - 2 &lt; 4^{k-1}$。</li>"
                "<li><strong>考场必背精确值速查（二项式界 vs 精确值）：</strong>"
                '<table class="term-table">'
                "<thead><tr><th>$(p,q)$</th><th>$(3,3)$</th><th>$(3,4)$</th><th>$(3,5)$</th><th>$(3,6)$</th><th>$(3,7)$</th><th>$(4,4)$</th><th>$(4,5)$</th></tr></thead>"
                "<tbody>"
                "<tr><td>二项式上界 $\\binom{p+q-2}{p-1}$</td><td>$6$</td><td>$10$</td><td>$15$</td><td>$21$</td><td>$28$</td><td>$20$</td><td>$35$</td></tr>"
                "<tr><td><strong>已知精确值 $R(p,q)$</strong></td><td><strong>$6$</strong></td><td><strong>$9$</strong></td><td><strong>$14$</strong></td><td><strong>$18$</strong></td><td><strong>$23$</strong></td><td><strong>$18$</strong></td><td><strong>$25$</strong></td></tr>"
                "</tbody></table></li>"
                "</ol>"
            ),
            check_html=(
                "Python 校验全部 7 组 $\\binom{p+q-2}{p-1}$ 精确数值与不等式 $R(p,q) \\le \\binom{p+q-2}{p-1}$；"
                "记住高频口诀：<strong>$R(3,3)=6,\\; R(3,4)=9,\\; R(3,5)=14,\\; R(4,4)=18,\\; R(3,3,3)=17$</strong>！"
            ),
        )
    )

    # C6A-12: Generalized Ramsey R(p1,...,pk; 1) = sum(pi - 1) + 1
    probs.append(
        _make_prob(
            pid="C6A-12",
            subfamily=sub,
            layout="single",
            params_tag="R(p₁,…,p_k;1)=∑(p_i−1)+1 | 1-子集染色 = 非均匀鸽巢原理",
            title="推广 Ramsey 数 R(p₁, p₂, …, p_k; 1) 精确公式证明与鸽巢等价性",
            source_ref="PPT4 推广 Ramsey 定义 / 非均匀鸽巢原理等价定理",
            answer_short="∑(p_i − 1) + 1",
            statement_html=(
                "设 $p_1, p_2, \\dots, p_k$ 为正整数。定义推广 Ramsey 数 $R(p_1, p_2, \\dots, p_k; 1)$ 为最小正整数 $N$，"
                "使得将 $N$ 元集合 $S$ 的全部 1-子集（即所有单个元素）任意染为 $k$ 种颜色时，必存在某种颜色 $i \\in \\{1,\\dots,k\\}$ 至少包含 $p_i$ 个元素。"
                "证明：$$R(p_1, p_2, \\dots, p_k; 1) = \\sum_{i=1}^{k} (p_i - 1) + 1,$$"
                "并以 $R(3, 5, 4; 1)$ 给出具体数值与警戒线临界反例。"
            ),
            visual_svg=svg_c6a12_rk1(),
            visual_caption="警戒线满载示意：将 $k$ 个颜色槽各填至 $p_i-1$（临界 $N-1$ 反例），第 $N$ 个元素（$+1$）必压垮至少一个达标槽。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>记号解惑（为何末尾是“$; 1$”？）：</strong>$R(p_1,\\dots,p_k; r)$ 表示给 $N$ 元集的全部 $r$-子集染 $k$ 色："
                "$r=2$ 是给完全图 $K_N$ 的<strong>边</strong>（2-子集）染色；$r=1$ 则是给 $N$ 个<strong>单个元素</strong>（1-子集）染色，因此 $R(p_1,\\dots,p_k; 1)$ 本质就是<strong>非均匀鸽巢原理</strong>！</li>"
                "<li><strong>证明上界 $R(p_1,\\dots,p_k; 1) \\le \\sum_{i=1}^k(p_i-1)+1$（反证法）：</strong>令 $N = \\sum_{i=1}^k(p_i-1)+1 = (p_1-1)+(p_2-1)+\\cdots+(p_k-1)+1$。"
                "反设存在某种 $k$-染色使每种颜色 $i$ 的元素个数 $n_i$ 均满足 $n_i \\le p_i - 1$（$i=1,2,\\dots,k$）。逐项累加得："
                '<div class="formula-box">'
                "$N = \\sum_{i=1}^{k} n_i = n_1 + n_2 + \\cdots + n_k \\le (p_1-1) + (p_2-1) + \\cdots + (p_k-1) = N - 1$，"
                "</div>"
                "推出 $N \\le N-1$，矛盾！故必存在至少一种颜色 $i$ 满足 $n_i \\ge p_i$。</li>"
                "<li><strong>证明下界 $R(p_1,\\dots,p_k; 1) &gt; \\sum_{i=1}^k(p_i-1)$（警戒线反例）：</strong>取 $M = \\sum_{i=1}^k(p_i-1)$ 个元素，"
                "人为构造染色：恰给第 $1$ 色分配 $p_1-1$ 个元素，第 $2$ 色分配 $p_2-1$ 个元素，……，第 $k$ 色分配 $p_k-1$ 个元素。"
                "此时总元素数恰为 $M$，且对任意 $i$ 均有 $n_i = p_i - 1 &lt; p_i$，没有任何一种颜色达标！故 $R(p_1,\\dots,p_k;1) \\ge M+1$。</li>"
                "<li><strong>具体实例 $R(3,5,4;1)$ 与均匀特例：</strong>"
                "<ul><li>代入 $(3,5,4)$：$R(3,5,4;1) = (3-1)+(5-1)+(4-1)+1 = 2+4+3+1 = \\mathbf{10}$；"
                "临界反例 $M=9$ 个元素取「2 红 + 4 蓝 + 3 绿」，全未达标；第 10 个元素无论染何色必有一色达标！</li>"
                "<li>当 $p_1=\\cdots=p_k=r$ 时退化为均匀鸽巢：$R(r,\\dots,r;1) = k(r-1)+1$。</li></ul></li>"
                "</ol>"
            ),
            check_html=(
                "Python 验算 $(3-1)+(5-1)+(4-1)+1 = 10$ 及 9 元反例 `(2,4,3)`。"
                "<strong>符号必辨：</strong>看到分号后是 <strong>$;1$</strong> 直接套非均匀鸽巢 $\\sum(p_i-1)+1$；看到 <strong>$;2$</strong> 才是图论边染色 Ramsey 数！"
            ),
        )
    )

    assert len(probs) == 12
    return probs


def build_c6b_single_problems(tiles: dict[str, Any], poly_es: dict[str, Any]) -> list[dict[str, Any]]:
    """Build all 16 single-page C6B problems (tiles 6 + geometry 4 + Schur 3 + polygon/ES 3)."""
    probs: list[dict[str, Any]] = []

    # -------------------------------------------------------------------------
    # C6B-1: Colored Tiles Monochromatic Rectangle (6 single)
    # -------------------------------------------------------------------------
    sub_tiles = "C6B · 彩砖同色四角矩形全参数"

    # C6B-01: 2-color 3x7
    probs.append(
        _make_prob(
            pid="C6B-01",
            subfamily=sub_tiles,
            layout="single",
            params_tag="2色 3×7 彩砖 | 6标签抽屉必有同色矩形 + 3×6临界反例",
            title="2 色 3×7 彩砖必含同色四角矩形（及 3×6 临界反例列向量）",
            source_ref="PPT4 鸽巢构箱高频母题（3×7 紧界版）",
            answer_short="3×7 必有（3×6 反例）",
            statement_html=(
                "用红（R）、蓝（B）两种颜色给 $3 \\times 7$ 的方格表每个方格任意染色。"
                "证明：必存在某 2 行与某 2 列，它们相交的 4 个角格颜色完全相同（即存在<strong>同色四角矩形</strong>）；"
                "并构造一个 $3 \\times 6$ 的 2 色染色反例，证明列数 7 不可再减。"
            ),
            visual_svg=svg_c6b01_tiles_3x7(tiles),
            visual_caption="左：$3\\times 6$ 临界反例（6 列恰耗尽 6 个 `(色,行对)` 标签，零同色矩形）；右：第 7 列必撞重复标签锁死矩形。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>单列逼出同色行对：</strong>每一列共有 3 个格子，染红、蓝 2 色。由鸽巢原理，每列必有至少 $\\lceil 3/2 \\rceil = 2$ 个格子同色，"
                "即每列都至少携带一个形如 <code>(颜色 c, 行对 {i,j})</code> 的<strong>同色行对标签</strong>。</li>"
                "<li><strong>计算标签抽屉总数：</strong>颜色 $c \\in \\{R, B\\}$ 有 2 种选择，3 行中选 2 行有 $\\binom{3}{2} = 3$ 种组合（$\\{1,2\\},\\{1,3\\},\\{2,3\\}$），"
                "故全部不同标签的抽屉总数为："
                '<div class="formula-box">'
                "$2 \\times \\binom{3}{2} = 2 \\times 3 = 6$ 个标签：$(R,\\{1,2\\}),\\;(R,\\{1,3\\}),\\;(R,\\{2,3\\}),\\;(B,\\{1,2\\}),\\;(B,\\{1,3\\}),\\;(B,\\{2,3\\})$。"
                "</div></li>"
                "<li><strong>7 列鸽巢锁死同色矩形：</strong>现有 7 列，每列至少贡献 1 个上述标签，将其投入 6 个标签抽屉中，"
                "由鸽巢原理（$\\lceil 7/6 \\rceil = 2$），必有某两列 $C_{k_1}, C_{k_2}$ 共享同一标签 $(c, \\{i,j\\})$，"
                "即第 $i, j$ 行与第 $k_1, k_2$ 列的 4 个交点格同为颜色 $c$，构成同色四角矩形！</li>"
                "<li><strong>3×6 临界反例构造（证 7 最紧）：</strong>6 列依次取全部 6 种“2 同 1 异”平衡列向量："
                "$C_1=\\text{RRB},\\; C_2=\\text{RBR},\\; C_3=\\text{BRR},\\; C_4=\\text{BBR},\\; C_5=\\text{BRB},\\; C_6=\\text{RBB}$。"
                "每列<strong>恰有 1 个</strong>同色行对，6 列依次对应上述 6 个互异标签，任意两列无公共同色行对，故零同色矩形！</li>"
                "</ol>"
            ),
            check_html=(
                "Python 遍历 $3\\times 6$ 反例矩阵全部 $\\binom{3}{2}\\binom{6}{2}=45$ 个子矩形，确认同色矩形数 $= \\mathbf{0}$。"
                "<strong>提速绝招：</strong>千万别在 $3\\times 7$ 里数 $2^3=8$ 种列型（$7 &lt; 8$ 会证不出来！），必须压缩为 <strong>$2\\times\\binom{3}{2}=6$ 个行对标签</strong>！"
            ),
        )
    )

    # C6B-02: 2-color 3x9
    probs.append(
        _make_prob(
            pid="C6B-02",
            subfamily=sub_tiles,
            layout="single",
            params_tag="2色 3×9 彩砖 | PPT4 例2 | 8列型速证 + 6标签强化 ≥3 个矩形",
            title="2 色 3×9 彩砖（PPT4 经典题：8 抽屉速证与至少 3 个同色矩形强化）",
            source_ref="PPT4 例 2（经典 3×9 彩砖问题与计数强化）",
            answer_short="必有（且 ≥ 3 个同色矩形）",
            statement_html=(
                "用红、蓝二色给 $3 \\times 9$ 的棋盘任意染色。"
                "（1）用最简“全列型 8 抽屉”法快速证明其中必存在同色四角矩形；"
                "（2）进一步用“6 标签凸性计数”证明：实际上必存在<strong>至少 3 个</strong>同色四角矩形，并给出恰含 3 个的极值染色。"
            ),
            visual_svg=svg_c6b02_tiles_3x9(tiles),
            visual_caption="左：9 列极值矩阵（标签频次 2,2,2,1,1,1 恰含 3 个同色矩形）；右：8 抽屉速证 vs 6 标签凸性强化对照。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>证法一（PPT4 最简 8 抽屉速杀，证“存在 $\\ge 1$ 个”）：</strong>每列 3 格染 2 色，共有 $2^3 = 8$ 种可能的列染色模式"
                "（<code>RRR, RRB, RBR, BRR, RBB, BRB, BBR, BBB</code>）。将 9 列放入这 8 个抽屉，由鸽巢原理（$\\lceil 9/8 \\rceil = 2$），"
                "必有两列染色<strong>完全相同</strong>。又因该列 3 格染 2 色必有 2 格同色，故这两列在该 2 行处立即形成同色四角矩形！</li>"
                "<li><strong>证法二（6 标签凸性强化，证“必含 $\\ge 3$ 个”）：</strong>对每列统计同色行对个数："
                "若该列为“2 同 1 异”，贡献 $\\binom{2}{2}=1$ 个标签；若该列全同色（<code>RRR</code> 或 <code>BBB</code>），贡献 $\\binom{3}{2}=3$ 个标签。"
                "故 9 列共向 6 个标签槽（$t_1,\\dots,t_6$）投出总标签数 $S = \\sum_{i=1}^{6} c_i \\ge 9 \\times 1 = 9$。</li>"
                "<li><strong>凸性极小化（离散均值下界）：</strong>第 $i$ 个标签槽若被命中 $c_i$ 次，产生 $\\binom{c_i}{2}$ 个同色矩形。"
                "因 $f(c)=\\binom{c}{2}$ 是严格下凸函数，当 $\\sum_{i=1}^6 c_i \\ge 9$ 时，将 9 尽可能均匀分摊到 6 槽得 $(2,2,2,1,1,1)$，此时总数达最小："
                '<div class="formula-box">'
                "$\\text{同色矩形数} = \\sum_{i=1}^{6} \\binom{c_i}{2} \\ge \\binom{2}{2}+\\binom{2}{2}+\\binom{2}{2}+\\binom{1}{2}+\\binom{1}{2}+\\binom{1}{2} = 1+1+1+0+0+0 = \\mathbf{3}$！"
                "</div></li>"
                "<li><strong>极值紧构造（恰 3 个）：</strong>取 9 列为 <code>RRB, RRB, RBR, RBR, BRR, BRR, BBR, BRB, RBB</code>，"
                "6 个标签频次恰为 $(2,2,2,1,1,1)$，同色矩形总数精确为 3！</li>"
                "</ol>"
            ),
            check_html=(
                "Python 枚举左图 $3\\times 9$ 全部 $\\binom{3}{2}\\binom{9}{2}=108$ 个子矩形，实测同色矩形数恰为 $\\mathbf{3}$。"
                "<strong>考场选法：</strong>题目问“3×9 存在同色矩形”用 8 抽屉 3 行秒杀；问“至少有几个”或缩列到 $3\\times 7$ 必须换 6 标签！"
            ),
        )
    )

    # C6B-03: 2-color 2x5 trap analysis
    probs.append(
        _make_prob(
            pid="C6B-03",
            subfamily=sub_tiles,
            layout="single",
            params_tag="2色 2×5 陷阱辨析 | 必有 2 列全同，但零同色矩形反例存在！",
            title="2 色 2×5 彩砖高危陷阱辨析：“2 列全同” vs “同色四角矩形”",
            source_ref="PPT4 彩砖构箱高频易错辨析",
            answer_short="必有2列全同；矩形不一定",
            statement_html=(
                "用红、蓝二色给 $2 \\times 5$ 的方格表染色，请严格判断并证明下列两个命题的真伪："
                "（1）命题 A：必存在 2 列，它们的染色完全相同；"
                "（2）命题 B：必存在同色四角矩形（2 行 2 列交点 4 格同色）。"
                "对真命题给出证明与临界反例，对假命题给出显式反例并指明行数下限。"
            ),
            visual_svg=svg_c6b03_tiles_2x5_trap(tiles),
            visual_caption="左：$2\\times 5$ 全部染 `RB`（上红下蓝），零同色矩形；右：$2\\times 4$ 耗尽 4 种列型，第 5 列必撞完全相同列。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>命题 A 为真（必有 2 列染色完全相同）：</strong>每列有 2 个格子，每格 2 种颜色，故全部可能的列染色模式共有"
                "$2^2 = 4$ 种：<code>RR, RB, BR, BB</code>。现有 5 列，将 5 列投入 4 个列型抽屉，由鸽巢原理（$\\lceil 5/4 \\rceil = 2$），"
                "必有至少 2 列染色完全相同！</li>"
                "<li><strong>命题 A 的 $2 \\times 4$ 临界反例：</strong>取 4 列依次为 <code>RR, RB, BR, BB</code>，4 列两两互异，证明列数 5 不可减少。</li>"
                "<li><strong>命题 B 为假（甚至 $2 \\times 100$ 都不一定有同色矩形！）：</strong>"
                '<div class="formula-box">'
                "显式反例：令第 1 行全染红（R）、第 2 行全染蓝（B），即每列皆为 <code>RB</code>（$C_1=C_2=C_3=C_4=C_5=\\text{RB}$）。"
                "</div>"
                "在此染色下，任意两列虽完全相同，但同一列的第 1 行与第 2 行颜色永远不同（一红一蓝），不可能形成 4 角同色矩形，故同色矩形个数恒为 $\\mathbf{0}$！</li>"
                "<li><strong>本质诊断（行数底线铁律）：</strong>2 列完全相同<strong>并不自动推出</strong>同色矩形，还必须要求“每列内部自身必含一对同色格”。"
                "对 $c$ 种颜色，保证每列必含同色对的最小行数为 $r \\ge c + 1$（2 色需 $r \\ge 3$；3 色需 $r \\ge 4$）！</li>"
                "</ol>"
            ),
            check_html=(
                "Python 验算 `['RB']*5` 同色矩形数 $= 0$，且 `['RR','RB','BR','BB']` 4 列全异且同色矩形数 $= 0$。"
                "<strong>血泪避坑：</strong>不要一见“有两列全相同”就惯性写“故有同色矩形”——必须先核对 $r \\ge c+1$！"
            ),
        )
    )

    # C6B-04: 2-color 5x5 grid
    probs.append(
        _make_prob(
            pid="C6B-04",
            subfamily=sub_tiles,
            layout="single",
            params_tag="2色 5×5 棋盘 | 主色行筛选 + 列红对凸性计数 (4 > 3)",
            title="2 色 5×5 棋盘必含同色四角矩形（及为何 4×5 不够的反例）",
            source_ref="PPT4 彩砖进阶（正方形最小逼出尺寸 5×5）",
            answer_short="5×5 必有（4×5 反例）",
            statement_html=(
                "（1）用红、蓝二色给 $5 \\times 5$ 的正方形棋盘任意染色，证明必存在同色四角矩形；"
                "（2）给出 $4 \\times 5$（乃至 $4 \\times 4$）的 2 色零矩形反例，说明 $5 \\times 5$ 是 2 色正方形棋盘的最小必成尺寸。"
            ),
            visual_svg=svg_c6b04_tiles_5x5(tiles),
            visual_caption="左：从 $5\\times 5$ 中筛出 3 个红主行得 $3\\times 5$（至少 9 红），列对下界 $4 &gt; \\binom{3}{2}=3$ 锁死红矩形；右：$4\\times 5$ 零矩形反例。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>步骤一：锁定 3 个同主色行（第一次鸽巢）：</strong>$5 \\times 5$ 棋盘每行有 5 格，染红蓝 2 色，故每行必有至少 $\\lceil 5/2 \\rceil = 3$ 格同色"
                "（称该色为该行的“主色”）。现有 5 行、2 种主色，由鸽巢原理（$\\lceil 5/2 \\rceil = 3$），必有至少 <strong>3 行</strong>共享同一主色（不妨设为红色）。</li>"
                "<li><strong>步骤二：截取 $3 \\times 5$ 子表统计红格列对：</strong>仅保留这 3 个红主行，组成 $3 \\times 5$ 子表。记第 $j$ 列（$j=1,\\dots,5$）中的红格数为 $c_j \\in \\{0,1,2,3\\}$。"
                "因 3 行每行至少 3 个红格，红格总数满足："
                '<div class="formula-box">'
                "$\\sum_{j=1}^{5} c_j = c_1 + c_2 + c_3 + c_4 + c_5 \\ge 3 \\times 3 = 9$。"
                "</div></li>"
                "<li><strong>步骤三：列对凸性下界击穿 $\\binom{3}{2}=3$（第二次鸽巢）：</strong>第 $j$ 列中任意 2 个红格确定一个“红行对”，共 $\\binom{c_j}{2}$ 个。"
                "由 $f(c)=\\binom{c}{2}$ 的离散凸性，在 $\\sum_{j=1}^5 c_j \\ge 9$ 约束下，最均匀分配为 $(2,2,2,2,1)$，故 5 列贡献的红行对总数至少为："
                '<div class="formula-box">'
                "$\\sum_{j=1}^{5} \\binom{c_j}{2} \\ge \\binom{2}{2}+\\binom{2}{2}+\\binom{2}{2}+\\binom{2}{2}+\\binom{1}{2} = 1+1+1+1+0 = \\mathbf{4} &gt; \\binom{3}{2} = 3$。"
                "</div>"
                "这 3 行之间只有 $\\binom{3}{2}=3$ 个可能的行对（$\\{1,2\\},\\{1,3\\},\\{2,3\\}$），而红行对总数 $\\ge 4$，由鸽巢原理必有某行对在至少 2 列中皆为红格，构成红色四角矩形！</li>"
                "<li><strong>$4 \\times 5$（及 $4\\times 4$）反例验证：</strong>取 5 个平衡列 <code>RRBB, RBRB, RBBR, BRRB, BRBR</code>（每列 2 红 2 蓝），"
                "任意两列在红、蓝两色上的同行重叠均 $\\le 1$，故 $4\\times 5$ 与 $4\\times 4$ 均无同色矩形！</li>"
                "</ol>"
            ),
            check_html=(
                "Python 验算 $4\\times 5$ 反例全部 $\\binom{4}{2}\\binom{5}{2}=60$ 个子矩形零同色，并验算所有满足 $\\sum_{j=1}^5 c_j=9$ 的非负整数划分均有 $\\sum\\binom{c_j}{2}\\ge 4$。"
                "<strong>记忆模型：</strong>“5 行抽 3 主行 → 9 格入 5 列 → 列对 $\\ge 4 &gt; 3$”！"
            ),
        )
    )

    # C6B-05: 2-color 4x7 + minimal grid summary
    probs.append(
        _make_prob(
            pid="C6B-05",
            subfamily=sub_tiles,
            layout="single",
            params_tag="2色 4×7 彩砖 | 14 > 12 标签计数 + 4×6反例 + 极小尺寸总览",
            title="2 色 4×7 彩砖必含同色矩形与 2 色极小必成尺寸总表（(3,7)/(4,7)/(5,5)）",
            source_ref="PPT4 彩砖全参数收官（Zarankiewicz 小规模极值）",
            answer_short="4×7 必有（4×6 反例）",
            statement_html=(
                "（1）用红、蓝二色给 $4 \\times 7$ 的方格表任意染色，证明必存在同色四角矩形；"
                "（2）构造 $4 \\times 6$ 的 2 色零矩形反例；"
                "（3）归纳 2 色染色必含同色四角矩形的全部极小尺寸 $(r, m)$（问“至少几行几列保证出现 2×2 全同色四角矩形”的完整答案）。"
            ),
            visual_svg=svg_c6b05_tiles_4x7(tiles),
            visual_caption="左：$4\\times 6$ 临界反例（6 个平衡列恰耗尽 12 个标签，零矩形）；右：$4\\times 7$ 证明骨架与 2 色极小尺寸总览。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>单列同色行对下界（为何每列至少 2 对）：</strong>在 $4 \\times 7$ 网格中，设某列有 $x$ 个红格与 $4-x$ 个蓝格（$x \\in \\{0,1,2,3,4\\}$）。"
                "该列产生的同色行对标签数为 $g(x) = \\binom{x}{2} + \\binom{4-x}{2}$，逐项检验全部 5 种取值："
                '<div class="formula-box">'
                "$g(0)=0+6=6,\\quad g(1)=0+3=3,\\quad g(2)=1+1=\\mathbf{2},\\quad g(3)=3+0=3,\\quad g(4)=6+0=6$。"
                "</div>"
                "因此每一列<strong>至少贡献 2 个</strong>同色行对标签！</li>"
                "<li><strong>7 列鸽巢击穿 12 标签：</strong>4 行 2 色共有 $2 \\times \\binom{4}{2} = 2 \\times 6 = 12$ 个不同的 `(颜色, 行对)` 标签抽屉。"
                "7 列贡献的标签总数至少为 $7 \\times 2 = 14 &gt; 12$，由鸽巢原理必有至少 1 个标签被 2 列同时命中，形成同色四角矩形！</li>"
                "<li><strong>4×6 临界反例（6 个全平衡列向量）：</strong>取全部 $\\binom{4}{2}=6$ 个“2 红 2 蓝”列向量："
                "<code>RRBB, RBRB, RBBR, BRRB, BRBR, BBRR</code>。"
                "每列恰贡献 1 红对 + 1 蓝对（共 2 对），6 列恰好无重复地铺满全部 12 个标签（每标签恰出现 1 次），故<strong>同色矩形数 $= 0$</strong>！</li>"
                "<li><strong>2 色必含同色矩形的全部极小尺寸 $(r, m)$（考场速查结论）：</strong>"
                "综合 <code>C6B-01</code>–<code>C6B-05</code> 及行列对称性，任意 2 色 $r \\times m$ 网格必含同色四角矩形当且仅当它包含以下极小尺寸之一："
                "<strong>$3 \\times 7$、$7 \\times 3$、$5 \\times 5$</strong>（注意 $4\\times 7$ 已包含 $3\\times 7$，但 $4\\times 6$ 仍不够，所以固定 4 行时最小列数仍是 7！）</li>"
                "</ol>"
            ),
            check_html=(
                "Python 验算 $4\\times 6$ 全部 $\\binom{4}{2}\\binom{6}{2}=90$ 个子矩形零同色！注意一个惊艳的事实："
                "$3\\times 7$ 必成，$4\\times 6$ 却不成——增加第 4 行并未把最小列数从 7 降到 6，必须加到第 5 行（$5\\times 5$）才突然跃降！"
            ),
        )
    )

    # C6B-06: 3-color 4x19
    probs.append(
        _make_prob(
            pid="C6B-06",
            subfamily=sub_tiles,
            layout="single",
            params_tag="3色 4×19 彩砖 | 3×C(4,2)=18标签 ⇒ 19列必成 + 4×18反例",
            title="3 色 4×19 彩砖必含同色四角矩形（及 4×18 临界反例全矩阵）",
            source_ref="PPT4 彩砖多色升级母题（c=3, r=4, m=19）",
            answer_short="4×19 必有（4×18 反例）",
            statement_html=(
                "用红（R）、蓝（B）、绿（G）三种颜色给 $4 \\times 19$ 的方格表任意染色。"
                "（1）证明必存在同色四角矩形；"
                "（2）显式构造一个 $4 \\times 18$ 的 3 色矩阵，证明其不含任何同色四角矩形（即列数 19 精确最紧）。"
            ),
            visual_svg=svg_c6b06_tiles_3color_4x19(tiles),
            visual_caption="$4\\times 18$ 临界反例全矩阵（红/蓝/绿各 6 列，每列恰含 1 个唯一同色行对，18 标签全不重，第 19 列必撞矩形）。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>单列逼出同色行对：</strong>每列有 4 个格子，染红、蓝、绿 3 种颜色（满足 $r = 4 = c+1$）。"
                "由鸽巢原理，每列必有至少 $\\lceil 4/3 \\rceil = 2$ 个格子同色，故每列至少携带 1 个 `(颜色 c, 行对 {i,j})` 标签。</li>"
                "<li><strong>计算 3 色标签抽屉数：</strong>颜色 $c \\in \\{R, B, G\\}$ 有 3 种，4 行选 2 行有 $\\binom{4}{2} = \\frac{4\\times 3}{2} = 6$ 种组合"
                "（$\\{1,2\\},\\{1,3\\},\\{1,4\\},\\{2,3\\},\\{2,4\\},\\{3,4\\}$），总抽屉数为："
                '<div class="formula-box">'
                "$3 \\times \\binom{4}{2} = 3 \\times 6 = \\mathbf{18}$ 个互异标签。"
                "</div></li>"
                "<li><strong>19 列鸽巢收官：</strong>将 19 列各自携带的同色行对标签投入 18 个抽屉，由鸽巢原理（$\\lceil 19/18 \\rceil = 2$），"
                "必有两列命中同一标签 $(c, \\{i,j\\})$，从而在这两列与第 $i,j$ 行的 4 个交点处形成同色四角矩形！</li>"
                "<li><strong>4×18 临界反例构造（证 19 精确最紧）：</strong>对每种颜色 $c \\in \\{R,B,G\\}$ 与每个行对 $\\{i,j\\} \\subset \\{1,2,3,4\\}$"
                "（共 $3\\times 6=18$ 种组合），造一列：第 $i, j$ 行填 $c$，其余 2 行分别填另外 2 种<strong>互不相同</strong>的颜色。"
                "每列形如「2同+1异+1异」，<strong>恰有唯一 1 个</strong>同色行对，18 列耗尽全部 18 个标签且无一重复，故零同色矩形！</li>"
                "</ol>"
            ),
            check_html=(
                "Python 枚举 $4\\times 18$ 反例矩阵全部 $\\binom{4}{2}\\binom{18}{2}=918$ 个子矩形，确认同色矩形数 $= \\mathbf{0}$。"
                "<strong>一般 $c$ 色通式：</strong>取 $r=c+1$ 行时，必含同色矩形的紧列数为 $m = c\\binom{c+1}{2} + 1$（$c=2 \\Rightarrow 7$；$c=3 \\Rightarrow 19$；$c=4 \\Rightarrow 41$）！"
            ),
        )
    )

    # -------------------------------------------------------------------------
    # C6B-2: Geometric Distance Cutting (4 single)
    # -------------------------------------------------------------------------
    sub_geo = "C6B · 几何距离切割（PPT4 例 4 全家桶）"

    # C6B-07: Unit equilateral triangle, 5 points -> <= 1/2
    probs.append(
        _make_prob(
            pid="C6B-07",
            subfamily=sub_geo,
            layout="single",
            params_tag="边长1正△ | 5点 ⇒ d≤1/2 | PPT4 例4（4点重心反例）",
            title="边长 1 正三角形内任取 5 点必有两点距离 ≤ 1/2（PPT4 例 4）",
            source_ref="PPT4 例 4（几何切割鸽巢原题）",
            answer_short="d ≤ 1/2（4抽屉）",
            statement_html=(
                "在边长为 $1$ 的正三角形（含边界）内任取 $5$ 个点，证明其中必存在两点，它们之间的距离 $\\le \\frac{1}{2}$；"
                "并给出 $4$ 个点的反例说明点个数 $5$ 不可再减。"
            ),
            visual_svg=svg_c6b07_geo_tri4(),
            visual_caption="左：连三边中点得 4 个边长 $1/2$ 全等小正△（直径 $1/2$）；右：4 点反例（3 顶点+重心），最小间距 $\\sqrt{3}/3 \\approx 0.577 &gt; 1/2$。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>构造几何抽屉（中点连线 4 分割）：</strong>分别取正三角形 $ABC$ 三边 $AB, BC, CA$ 的中点 $D, E, F$，"
                "连结 $DE, EF, FD$，将原正三角形划分为 $4$ 个全等的小正三角形：$\\triangle ADF, \\triangle BDE, \\triangle CEF, \\triangle DEF$，"
                "每个小正三角形的边长均为 $\\frac{1}{2}$。</li>"
                "<li><strong>确定每舱最大直径：</strong>在边长为 $\\frac{1}{2}$ 的闭正三角形（凸多边形）内，任意两点的最大距离必在顶点处取得，"
                "故每个小正三角形的直径均为 $d_{\\max} = \\frac{1}{2}$。</li>"
                "<li><strong>鸽巢落舱（边界归属说明）：</strong>将公共边按任意约定划归相邻两舱之一（不影响闭舱直径 $\\le 1/2$）。"
                "将 $5$ 个点放入这 $4$ 个抽屉中，由鸽巢原理（$\\lceil 5/4 \\rceil = 2$），必有至少 $2$ 个点落在同一个小正三角形内，"
                "因此这两点间的距离 $\\le \\frac{1}{2}$！</li>"
                "<li><strong>4 点反例（证 5 不可减）：</strong>取正三角形的 3 个顶点 $(0,0),(1,0),(\\frac{1}{2},\\frac{\\sqrt{3}}{2})$ 及重心 $(\\frac{1}{2},\\frac{\\sqrt{3}}{6})$ 共 4 点。"
                "顶点两两相距 $1$，重心到各顶点距离均为 $\\frac{\\sqrt{3}}{3} \\approx 0.5774 &gt; 0.5$，任意两点距离均严大于 $\\frac{1}{2}$！</li>"
                "</ol>"
            ),
            check_html=(
                "Python 精确计算 4 点反例全部 $\\binom{4}{2}=6$ 对欧氏距离，最小值为 $\\sqrt{3}/3 \\approx 0.57735 &gt; 0.5$。"
                "<strong>书写加分点：</strong>一定要写出“小正三角形的直径等于其边长 $1/2$”，证明链条才无懈可击！"
            ),
        )
    )

    # C6B-08: Unit equilateral triangle, 10 points -> <= 1/3
    probs.append(
        _make_prob(
            pid="C6B-08",
            subfamily=sub_geo,
            layout="single",
            params_tag="边长1正△ | 10点 ⇒ d≤1/3 | 3²=9抽屉 + 10格点等号紧界",
            title="边长 1 正三角形内任取 10 点必有两点距离 ≤ 1/3（含 k²+1 通式）",
            source_ref="PPT4 例 4 改数高频变式（k=3）",
            answer_short="d ≤ 1/3（9抽屉）",
            statement_html=(
                "在边长为 $1$ 的正三角形（含边界）内任取 $10$ 个点，证明其中必存在两点距离 $\\le \\frac{1}{3}$；"
                "并证明不等号“$\\le$”不能改进为严格小于“$&lt;$”，同时写出一般 $k^2+1$ 点的通式。"
            ),
            visual_svg=svg_c6b08_geo_tri9(),
            visual_caption="左：三等分平行线划出 $3^2=9$ 个边长 $1/3$ 小正△，10 个网格顶点恰达等号 $d_{\\min}=1/3$；右：$k^2+1$ 通式速查。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>三等分平行切割（构造 9 个抽屉）：</strong>将正三角形的每条边 3 等分，过各等分点分别作三边的平行线，"
                "把边长为 $1$ 的大正三角形划分为 $3^2 = 9$ 个全等的边长为 $\\frac{1}{3}$ 的小正三角形（6 个正立 + 3 个倒立）。</li>"
                "<li><strong>计算每舱直径：</strong>每个边长为 $\\frac{1}{3}$ 的闭小正三角形，其内部（含边界）任意两点间的最大距离等于边长 $\\frac{1}{3}$。</li>"
                "<li><strong>10 点入 9 舱鸽巢结论：</strong>将 $10$ 个点投入这 $9$ 个抽屉中，由鸽巢原理（$\\lceil 10/9 \\rceil = 2$），"
                "必有至少 $2$ 个点落在同一个小正三角形内，故它们之间的距离 $\\le \\frac{1}{3}$。</li>"
                "<li><strong>等号紧界检验与一般通式：</strong>"
                "<ul><li>取上述三等分网格的全部 $1+2+3+4 = 10$ 个格点（3 顶点 + 6 边三等分点 + 1 中心点），任意两点间距离均 $\\ge \\frac{1}{3}$，"
                "最小距离精确等于 $\\frac{1}{3}$，故“$\\le \\frac{1}{3}$”不可改进为“$&lt; \\frac{1}{3}$”；</li>"
                "<li><strong>通用公式：</strong>边长 $L$ 的正三角形内任取 $k^2+1$ 个点，按每边 $k$ 等分划为 $k^2$ 个边长 $L/k$ 小正△，必有两点距离 $\\le L/k$！</li></ul></li>"
                "</ol>"
            ),
            check_html=(
                "Python 验算 10 个三角格点全部 $\\binom{10}{2}=45$ 对间距，最小值精确为 $1/3$。"
                "<strong>审题速判：</strong>正△配点数 $5 \\to 4$ 舱（$1/2$），$10 \\to 9$ 舱（$1/3$），$17 \\to 16$ 舱（$1/4$），一律看“点数 $- 1 = k^2$”！"
            ),
        )
    )

    # C6B-09: Unit square, 5 points -> <= sqrt(2)/2
    probs.append(
        _make_prob(
            pid="C6B-09",
            subfamily=sub_geo,
            layout="single",
            params_tag="边长1正方形 | 5点 ⇒ d≤√2/2 | 四象限切割 + 4角/中心紧界",
            title="边长 1 正方形内任取 5 点必有两点距离 ≤ √2/2（含双极值校验）",
            source_ref="PPT4 例 4 经典正方形变式",
            answer_short="d ≤ √2/2（4抽屉）",
            statement_html=(
                "在边长为 $1$ 的正方形（含边界）内任取 $5$ 个点，证明其中必存在两点，它们之间的距离 $\\le \\frac{\\sqrt{2}}{2}$；"
                "并分别说明为何点数不能减为 $4$、且界值 $\\frac{\\sqrt{2}}{2}$ 不能再缩小。"
            ),
            visual_svg=svg_c6b09_geo_sq4(),
            visual_caption="左：对边中点连线将单位正方形分为 4 个 $1/2\\times 1/2$ 小正方形（对角线 $\\sqrt{2}/2$）；右：4 点反例与 5 点等号紧界。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>四象限切割（4 抽屉）：</strong>连结正方形两组对边的中点，将边长 $1$ 的正方形等分为 $2 \\times 2 = 4$ 个全等的小正方形，"
                "每个小正方形的边长均为 $\\frac{1}{2}$。</li>"
                "<li><strong>计算小正方形直径（最易错坑！）：</strong>小正方形内（含边界）两点最大距离不是边长 $\\frac{1}{2}$，而是<strong>对角线长</strong>："
                '<div class="formula-box">'
                "$d_{\\max} = \\sqrt{\\left(\\frac{1}{2}\\right)^2 + \\left(\\frac{1}{2}\\right)^2} = \\sqrt{\\frac{1}{4} + \\frac{1}{4}} = \\frac{\\sqrt{2}}{2} \\approx 0.7071$。"
                "</div></li>"
                "<li><strong>5 点入 4 舱鸽巢收官：</strong>将 $5$ 个点放入这 $4$ 个闭小正方形抽屉中，由鸽巢原理（$\\lceil 5/4 \\rceil = 2$），"
                "必有至少 $2$ 个点落在同一个小正方形内，因此它们之间的距离 $\\le \\frac{\\sqrt{2}}{2}$。</li>"
                "<li><strong>双极值校验：</strong>"
                "<ul><li><strong>点数 5 不可减（4 点反例）：</strong>取正方形 4 个顶点 $(0,0),(1,0),(0,1),(1,1)$，最小距离为 $1 &gt; \\frac{\\sqrt{2}}{2}$；</li>"
                "<li><strong>界值 $\\frac{\\sqrt{2}}{2}$ 不可再小（5 点取等）：</strong>取 4 个顶点加中心 $(\\frac{1}{2},\\frac{1}{2})$ 共 5 点，"
                "中心到 4 顶点距离均恰为 $\\frac{\\sqrt{2}}{2}$，顶点间距离 $\\ge 1$，最小间距精确取到 $\\frac{\\sqrt{2}}{2}$！</li></ul></li>"
                "</ol>"
            ),
            check_html=(
                "Python 验算 4 角点 $d_{\\min}=1$、4 角+中心 $d_{\\min}=\\sqrt{2}/2$。"
                "<strong>高危提醒：</strong>正三角形子舱直径=边长，而正方形子舱直径=<strong>对角线 $\\sqrt{2}\\times$ 边长</strong>！一般 $k^2+1$ 点在边长 $L$ 正方形中得 $d \\le \\frac{\\sqrt{2}L}{k}$。"
            ),
        )
    )

    # C6B-10: Unit regular hexagon, 7 points -> <= 1
    probs.append(
        _make_prob(
            pid="C6B-10",
            subfamily=sub_geo,
            layout="single",
            params_tag="边长1正六边形 | 7点 ⇒ d≤1 | 中心放射 6 正△切割",
            title="边长 1 正六边形内任取 7 点必有两点距离 ≤ 1",
            source_ref="PPT4 例 4 经典正六边形变式",
            answer_short="d ≤ 1（6抽屉）",
            statement_html=(
                "在边长为 $1$ 的正六边形（含边界）内任取 $7$ 个点，证明其中必存在两点，它们之间的距离 $\\le 1$；"
                "并给出 7 个点的构造，验证界值“$\\le 1$”精确最紧（不能改为严格 $&lt; 1$）。"
            ),
            visual_svg=svg_c6b10_geo_hex6(),
            visual_caption="左：从正六边形中心 $O$ 向 6 个顶点连线得 6 个边长 1 全等正△；右：6 顶点 + 中心 $O$ 精确达到 $d_{\\min}=1$。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>中心放射 6 分割（构造 6 抽屉）：</strong>设正六边形的中心为 $O$，6 个顶点依次为 $A_1, A_2, A_3, A_4, A_5, A_6$。"
                "连结 $OA_1, OA_2, \\dots, OA_6$，将正六边形划分为 $6$ 个全等的小三角形：$\\triangle OA_1A_2, \\triangle OA_2A_3, \\dots, \\triangle OA_6A_1$。</li>"
                "<li><strong>验证每舱为边长 1 的正三角形：</strong>每个中心角 $\\angle A_i O A_{i+1} = \\frac{360^\\circ}{6} = 60^\\circ$，且外接圆半径 $OA_i = OA_{i+1} = 1$（等于边长 $A_iA_{i+1}=1$），"
                "故 6 个小三角形均为<strong>边长为 $1$ 的正三角形</strong>，每个小正三角形的直径恰为 $1$。</li>"
                "<li><strong>7 点入 6 舱鸽巢收官：</strong>将 $7$ 个点放入这 $6$ 个闭小正三角形抽屉中（公共半径与中心 $O$ 按约定任归其一），"
                "由鸽巢原理（$\\lceil 7/6 \\rceil = 2$），必有至少 $2$ 个点落在同一个小正三角形内，因此这两点间距离 $\\le 1$！</li>"
                "<li><strong>界值最紧验证：</strong>取正六边形的 6 个顶点 $A_1,\\dots,A_6$ 及中心 $O$ 共 7 个点："
                "中心到各顶点距离为 $1$，相邻顶点距离为 $1$，其余对角线距离为 $\\sqrt{3}$ 或 $2$，全部 $\\binom{7}{2}=21$ 对距离的最小值为精确的 $1$，"
                "故“$\\le 1$”不能改为“$&lt; 1$”。</li>"
                "</ol>"
            ),
            check_html=(
                "Python 验算 7 极值点全部 21 对间距，$d_{\\min} = 1.0000$ 精确取等。"
                "<strong>连招拓展：</strong>单位圆（半径 1）内任取 7 点同样必有两点距离 $\\le 1$（将圆分为 6 个圆心角 $60^\\circ$ 的扇形，每个扇形弦长=半径=1，直径亦为 1）！"
            ),
        )
    )

    # -------------------------------------------------------------------------
    # C6B-3: Schur Same-Group Sum x+y=z (3 single)
    # -------------------------------------------------------------------------
    sub_schur = "C6B · 分组同组和 x+y=z（Schur 逐层作差）"

    # C6B-11: PPT4 Ex 9, 2-partition N=5
    probs.append(
        _make_prob(
            pid="C6B-11",
            subfamily=sub_schur,
            layout="single",
            params_tag="Schur 二划分 N=5 | 允许 x=y | PPT4 例9 + 1–4 临界反例",
            title="PPT4 例 9：{1,2,3,4,5} 分两组必有同组 x+y=z（允许 x=y）与 1–4 反例",
            source_ref="PPT4 例 9（Schur 数 S(2)=4）",
            answer_short="N=5 必成立（1–4 反例）",
            statement_html=(
                "将集合 $\\{1, 2, 3, 4, 5\\}$ 任意划分为两个互斥子集 $A, B$（允许 $x=y$），"
                "证明至少有一个子集包含满足 $x + y = z$ 的数 $x, y, z$；"
                "并给出 $\\{1, 2, 3, 4\\}$ 的无解二划分反例说明 $N=5$ 最紧。"
            ),
            visual_svg=svg_c6b11_schur_n5(),
            visual_caption="上：反设无同组和时从 $1\\in A$ 出发的唯一强迫逼死链；下：$N=4$ 反例 $\\{1,4\\}|\\{2,3\\}$ 与 $K_6$ 差值染色视角。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>证法一（最简强迫逼死链，考场 4 行满分）：</strong>反设 $A, B$ 均不含满足 $x+y=z$ 的三元组（允许 $x=y$）。"
                "由对称性不妨设 $1 \\in A$，依次推导后续各数的唯一归属："
                '<div class="formula-box">'
                "$1 \\in A \\xrightarrow{\\;1+1=2\\;} 2 \\in B \\xrightarrow{\\;2+2=4\\;} 4 \\in A \\xrightarrow{\\;1+4=5\\;} 5 \\in B$。"
                "</div>"
                "现在考察数字 $3$：若 $3 \\in A$，则 $A$ 中出现 $1 + 3 = 4$（矛盾！）；若 $3 \\in B$，则 $B$ 中出现 $2 + 3 = 5$（矛盾！）。"
                "数字 $3$ 无处可放，故原命题必成立！</li>"
                "<li><strong>证法二（$R(3,3)=6$ 差值图同构证法）：</strong>构造完全图 $K_6$，顶点标为 $\\{0,1,2,3,4,5\\}$。"
                "对任意边 $\\{i,j\\}$（$i &lt; j$），若差 $j-i \\in A$ 则染红，若 $j-i \\in B$ 则染蓝。"
                "由 $R(3,3)=6$，$K_6$ 必有单色三角形 $i &lt; j &lt; k$，令 $x=j-i, y=k-j, z=k-i$，则 $x,y,z$ 同属一组且 $x+y=z$！</li>"
                "<li><strong>$N=4$ 临界反例（唯一无解二划分）：</strong>取 $A = \\{1, 4\\}$，$B = \\{2, 3\\}$。"
                "逐一检验：$A$ 内两数和（含自身）为 $1+1=2, 1+4=5, 4+4=8$，均 $\\notin A$；"
                "$B$ 内两数和为 $2+2=4, 2+3=5, 3+3=6$，均 $\\notin B$。故 $N=4$ 不成立，Schur 数 $S(2)=4$，$N=5$ 精确最紧！</li>"
                "</ol>"
            ),
            check_html=(
                "Python 暴力枚举 $\\{1..5\\}$ 全部 $2^5=32$ 种二划分 100% 必有同组 $x+y=z$，且验证 $\\{1,4\\}|\\{2,3\\}$ 零解。"
                "<strong>审题警报：</strong>本证明关键用到 $1+1=2$ 与 $2+2=4$（<strong>允许 $x=y$</strong>）！若题目要求 $x,y,z$ 互异，必须转看 <code>C6B-13</code>（临界会跳到 $N=9$）！"
            ),
        )
    )

    # C6B-12: Schur 3-partition N=16 + 1-13 counterexample
    probs.append(
        _make_prob(
            pid="C6B-12",
            subfamily=sub_schur,
            layout="single",
            params_tag="Schur 三划分 N=16 | 逐层作差抵消法 + 1–13 反例校验",
            title="Schur 三划分 N = 16 必含同组 x+y=z（逐层作差法 + 1–13 反例）",
            source_ref="PPT4 例 9 三色扩展 / Schur 定理 S(3)=13",
            answer_short="N=16 必成立（1–13 反例）",
            statement_html=(
                "将集合 $\\{1, 2, \\dots, 16\\}$ 任意划分为 3 个互斥子集 $A, B, C$（允许 $x=y$），"
                "用“顶层鸽巢 + 递增逐层作差抵消法”直接证明必有一组含满足 $x+y=z$ 的三元组；"
                "并给出 $\\{1, 2, \\dots, 13\\}$ 的无解三划分反例（说明精确 Schur 阈值为 $S(3)+1=14 \\le 16$）。"
            ),
            visual_svg=svg_c6b12_schur_n16(),
            visual_caption="上：三层递增作差抵消流程图（16数→6在A→5差→3在B→3二次差全逼入C）；下：1–13 无解三划分反例。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>第 1 层（16 数入 3 组 ⇒ 6 数同组）：</strong>反设 $A, B, C$ 均无同组 $x+y=z$。"
                "将 16 个数放入 $A,B,C$ 三组，由鸽巢原理必有一组至少含 $\\lceil 16/3 \\rceil = 6$ 个数。"
                "不妨设 $A$ 含 6 个递增数：$1 \\le a_1 &lt; a_2 &lt; a_3 &lt; a_4 &lt; a_5 &lt; a_6 \\le 16$。</li>"
                "<li><strong>第 2 层（构造 5 个一次差 ⇒ 3 差同组）：</strong>构造 5 个严格递增的正整数差："
                "$d_1 = a_2 - a_1,\\; d_2 = a_3 - a_1,\\; d_3 = a_4 - a_1,\\; d_4 = a_5 - a_1,\\; d_5 = a_6 - a_1$（均在 $\\{1,\\dots,15\\}$ 内且互不相同）。"
                "若某个 $d_i \\in A$，则 $a_1 + d_i = a_{i+1}$ 全在 $A$（矛盾！）。故 5 个差全落在 $B \\cup C$。"
                "由鸽巢原理（$\\lceil 5/2 \\rceil = 3$），不妨设至少 3 个差落在 $B$ 中，记为 $b_1 &lt; b_2 &lt; b_3$，"
                "其中 $b_1 = a_{i_1}-a_1,\\; b_2 = a_{i_2}-a_1,\\; b_3 = a_{i_3}-a_1$（$i_1 &lt; i_2 &lt; i_3$）。</li>"
                "<li><strong>第 3 层（二次作差抵消 $a_1$ ⇒ 全逼入 $C$ 封死）：</strong>构造 3 个二次正差："
                '<div class="formula-box">'
                "$e_1 = b_2 - b_1 = a_{i_2} - a_{i_1},\\quad e_3 = b_3 - b_2 = a_{i_3} - a_{i_2},\\quad e_2 = b_3 - b_1 = a_{i_3} - a_{i_1}$。"
                "</div>"
                "逐一检验归属：① 若 $e_1 \\in A$ 则 $a_{i_1}+e_1=a_{i_2}$ 全在 $A$（矛盾），同理 $e_2, e_3 \\notin A$；"
                "② 若 $e_1 \\in B$ 则 $b_1+e_1=b_2$ 全在 $B$（矛盾），同理 $e_2, e_3 \\notin B$；"
                "③ 故 $e_1, e_2, e_3$ <strong>被迫全部落入 $C$</strong>，且恒有 $e_1 + e_3 = (b_2-b_1)+(b_3-b_2) = b_3 - b_1 = e_2$，在 $C$ 中出现同组和，矛盾！</li>"
                "<li><strong>1–13 临界反例（精确 $S(3)=13$）：</strong>取"
                "$A = \\{1, 4, 10, 13\\},\\; B = \\{2, 3, 11, 12\\},\\; C = \\{5, 6, 7, 8, 9\\}$。"
                "每组均无 $x+y=z$（$C$ 中任意两数和 $\\ge 10 \\notin C$；$A,B$ 内部两两之和均落到组外或 $&gt;13$）。</li>"
                "</ol>"
            ),
            check_html=(
                "Python 校验 1–13 反例三组互斥并集为 $\\{1..13\\}$ 且每组零解（含 $x=y$）。"
                "<strong>逻辑提醒：</strong>上面第 3 层作差法不需要背任何图论定理，每步全是初等加减抵消，是 PPT4 最推荐的满分写法（与 $R(3,3,3)=17$ 完全等价）！"
            ),
        )
    )

    # C6B-13: Strict distinct x < y < z (forbid x=y): N=5 fails vs N=9 holds
    probs.append(
        _make_prob(
            pid="C6B-13",
            subfamily=sub_schur,
            layout="single",
            params_tag="严禁 x=y（互异和）| N=5/N=8 反例 vs N=9 必成立（WS(2)=8）",
            title="Schur 变式（严禁 x=y，要求三数互异）：N=5 失效反例 vs N=9 必成立",
            source_ref="PPT4 例 9 审题口径变式（Weak Schur Number WS(2)=8）",
            answer_short="N=5/8 假；N=9 必真",
            statement_html=(
                "若将 PPT4 例 9 的口径收紧为：将 $\\{1, 2, \\dots, N\\}$ 分成两组 $A, B$，要求同一组中存在<strong>三个互不相同的数</strong>满足 $x+y=z$（即严禁 $x=y$）："
                "（1）证明 $N=5$ 时命题不成立，并给出直到 $N=8$ 的最大无解二划分反例；"
                "（2）证明 $N=9$ 时命题必成立！"
            ),
            visual_svg=svg_c6b13_schur_distinct_n9(),
            visual_caption="上：从 $1\\in A$ 出发的四路分情况穷竭封死树（每支 4 步内撞出互异和）；下：$N=5$ 与最大反例 $N=8$ 对照。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>$N=5$ 失败反例与 $N=8$ 最大反例：</strong>"
                "<ul><li><strong>$N=5$ 反例：</strong>$A = \\{1, 2, 4\\},\\; B = \\{3, 5\\}$。互异两数之和：$A$ 中为 $1+2=3, 1+4=5, 2+4=6$（均 $\\notin A$）；$B$ 中 $3+5=8 \\notin B$！</li>"
                "<li><strong>$N=8$ 最大反例（2 的幂隔离法）：</strong>$A = \\{1, 2, 4, 8\\},\\; B = \\{3, 5, 6, 7\\}$。"
                "$A$ 为 2 的幂集，任意两个不同 2 的幂之和必非 2 的幂；$B$ 中最小互异和为 $3+5=8 \\notin B$，故均无互异 $x+y=z$！</li></ul></li>"
                "<li><strong>证明 $N=9$ 必成立（反设无互异和，设 $1 \\in A$，四支穷竭）：</strong>"
                "<ul><li><strong>分支 1a（$2\\in A, 4\\in A$）：</strong>由 $1+2=3 \\Rightarrow 3\\in B$；由 $1+4=5, 2+4=6 \\Rightarrow 5,6\\in B$；"
                "再由 $B$ 中 $3+5=8, 3+6=9 \\Rightarrow 8,9\\in A$；但此时 $A$ 含 $\\{1, 8, 9\\}$ 且 $1+8=9$（互异，矛盾！）。</li>"
                "<li><strong>分支 1b（$2\\in A, 4\\in B$）：</strong>$1+2=3 \\Rightarrow 3\\in B$；$B$ 中 $3+4=7 \\Rightarrow 7\\in A$；"
                "$A$ 中 $1+7=8, 2+7=9 \\Rightarrow 8,9\\in B$；此时 $5$ 不能在 $B$（否则 $3+5=8$ 在 $B$），故 $5\\in A$；"
                "$A$ 中 $1+5=6 \\Rightarrow 6\\in B$；但此时 $B$ 含 $\\{3, 6, 9\\}$ 且 $3+6=9$（互异，矛盾！）。</li>"
                "<li><strong>分支 2a（$2\\in B, 3\\in A$）：</strong>$1+3=4 \\Rightarrow 4\\in B$；$B$ 中 $2+4=6 \\Rightarrow 6\\in A$；"
                "$A$ 中 $1+6=7, 3+6=9 \\Rightarrow 7,9\\in B$；但此时 $B$ 含 $\\{2, 7, 9\\}$ 且 $2+7=9$（互异，矛盾！）。</li>"
                "<li><strong>分支 2b（$2\\in B, 3\\in B$）：</strong>$2+3=5 \\Rightarrow 5\\in A$；$A$ 中 $1+5=6 \\Rightarrow 6\\in B$；"
                "$B$ 中 $2+6=8, 3+6=9 \\Rightarrow 8,9\\in A$；但此时 $A$ 含 $\\{1, 8, 9\\}$ 且 $1+8=9$（互异，矛盾！）。</li></ul></li>"
                "<li><strong>结论汇总：</strong>四路全部导出矛盾，故 $N=9$ 必存在同组互异三数满足 $x+y=z$（Weak Schur 数 $WS(2)=8$）。</li>"
                "</ol>"
            ),
            check_html=(
                "Python 校验 $N=5, N=8$ 反例均零解，并穷举 $\\{1..9\\}$ 全部 $2^9=512$ 种二划分确认 100% 必有互异 $x+y=z$！"
                "<strong>考场救命提醒：</strong>审题先圈死“是否允许 $x=y$”——允许看 $N=5$，严禁看 $N=9$！"
            ),
        )
    )

    # -------------------------------------------------------------------------
    # C6B-4: Regular Polygon Adjacent Sum & Erdos-Szekeres (3 single)
    # -------------------------------------------------------------------------
    sub_polyes = "C6B · 正多边形相邻和 & Erdős–Szekeres 单调子序列"

    # C6B-14: PPT4 Ex 8, regular 10-gon (>=17) + 12-gon (>=20)
    probs.append(
        _make_prob(
            pid="C6B-14",
            subfamily=sub_polyes,
            layout="single",
            params_tag="PPT4 例8 | 正10边形相邻3顶点和 ≥17 + 正12边形 ≥20 对照",
            title="正 10 边形标 1–10 证相邻 3 顶点和 ≥ 17（附正 12 边形 ≥ 20 对照）",
            source_ref="PPT4 例 8（平均值鸽巢经典原题）",
            answer_short="n=10: ≥17; n=12: ≥20",
            statement_html=(
                "（1）将整数 $1, 2, \\dots, 10$ 任意排在正 10 边形的 10 个顶点上，证明必存在 3 个连续相邻的顶点，其数字之和 $\\ge 17$；"
                "（2）改数推广：若换成正 12 边形标上 $1, 2, \\dots, 12$，相邻 3 个顶点之和至少为多少？写出一般正 $n$ 边形通式。"
            ),
            visual_svg=svg_c6b14_polygon(poly_es["poly10_opt"]),
            visual_caption="左：正 10 边形标 1–10 的 3 顶点滑窗（每点恰被计入 3 次，示例排法最大相邻和=18）；右：$n=10$ 与 $n=12$ 均值对照。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>构造滑窗和（正 10 边形）：</strong>顺时针记 10 个顶点上的数字为 $a_1, a_2, \\dots, a_{10}$（下标按模 10 循环，$a_{11}=a_1, a_{12}=a_2$），"
                "定义 10 个相邻 3 顶点和：$S_i = a_i + a_{i+1} + a_{i+2}$（$i=1,2,\\dots,10$）。</li>"
                "<li><strong>双算求总和（每顶点出现恰 3 次）：</strong>将 10 个滑窗和逐项相加，每个顶点 $a_k$ 恰出现在 $S_{k-2}, S_{k-1}, S_k$ 这 3 个窗口中："
                '<div class="formula-box">'
                "$\\sum_{i=1}^{10} S_i = S_1+S_2+\\cdots+S_{10} = 3\\sum_{k=1}^{10} a_k = 3(1+2+3+4+5+6+7+8+9+10) = 3 \\times 55 = 165$。"
                "</div></li>"
                "<li><strong>平均值鸽巢收官：</strong>10 个整数 $S_1, \\dots, S_{10}$ 的总和为 165，由平均值形式鸽巢原理，至少存在一个 $S_i$ 满足："
                "$S_i \\ge \\left\\lceil \\frac{165}{10} \\right\\rceil = \\lceil 16.5 \\rceil = \\mathbf{17}$！（故必存在 3 个相邻顶点和 $\\ge 17$。）</li>"
                "<li><strong>一般正 $n$ 边形通式与正 12 边形改数对照：</strong>"
                "对正 $n$ 边形标 $1,\\dots,n$（$n \\ge 3$），总和 $\\sum_{i=1}^n S_i = 3\\cdot\\frac{n(n+1)}{2}$，故必存在相邻 3 顶点和"
                "$\\ge \\left\\lceil \\frac{3(n+1)}{2} \\right\\rceil$："
                "<ul><li>代入 $n=12$：$\\sum_{k=1}^{12} k = \\frac{12\\times 13}{2} = 78$，$\\sum_{i=1}^{12} S_i = 3\\times 78 = 234$，"
                "$S_{\\max} \\ge \\lceil 234/12 \\rceil = \\lceil 19.5 \\rceil = \\mathbf{20}$！</li>"
                "<li><em>进阶彩蛋（$n=10$ 去“1”法）：</em>对 $n=10$，删去标“1”的顶点后，其余 9 个顶点恰可切成 3 段互不重叠的 3 连顶点，总和 $55-1=54$，故必有一段 $\\ge 54/3 = 18$（显然 $\\ge 17$），而左图排法 `[1,10,6,2,7,8,3,5,9,4]` 恰达最大和 18！</li></ul></li>"
                "</ol>"
            ),
            check_html=(
                "Python 验算左图 10 边形全部 10 个滑窗和之和 $=165$、最大值 $=18$；并验证 $n=12$ 得 $\\lceil 234/12 \\rceil = 20$。"
                "<strong>答题规范：</strong>若题目问“证 $\\ge 17$”优先写环状滑窗均值法（通用一切 $n$）；若题目加难问“证 $\\ge 18$”立即切“删 1 分 3 组 $54/3=18$”！"
            ),
        )
    )

    # C6B-15: PPT4 Theorem 3, Erdos-Szekeres n^2+1
    probs.append(
        _make_prob(
            pid="C6B-15",
            subfamily=sub_polyes,
            layout="single",
            params_tag="PPT4 定理3 | Erdős–Szekeres n²+1 双坐标证法 + n=3 9数反例",
            title="Erdős–Szekeres 定理：n²+1 个互异实数必含长 n+1 单调子序列",
            source_ref="PPT4 定理 3（双坐标鸽巢必考大证明）",
            answer_short="n²+1 必含长 n+1 单调",
            statement_html=(
                "证明 Erdős–Szekeres 定理：由 $n^2 + 1$ 个互不相同的实数组成的任意序列 $a_1, a_2, \\dots, a_{n^2+1}$，"
                "必存在长度至少为 $n + 1$ 的严格递增子序列，或长度至少为 $n + 1$ 的严格递减子序列；"
                "并以 $n = 3$ 构造 $9$ 个数的临界反例。"
            ),
            visual_svg=svg_c6b15_es_n3(poly_es["es9"], poly_es["pairs9"]),
            visual_caption="左：$n=3$ 的 9 数临界反例 `3,2,1,6,5,4,9,8,7`（LIS=LDS=3）；右：9 对双坐标 $(x_k,y_k)$ 双射填满 $3\\times 3$ 网格。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>构造双坐标标签 $(x_k, y_k)$：</strong>对序列中每个位置 $k \\in \\{1, 2, \\dots, n^2+1\\}$，定义有序整数对 $(x_k, y_k)$："
                "<ul><li>$x_k$：以 $a_k$ 为<strong>终点</strong>的最长严格递增子序列的长度（$x_k \\ge 1$）；</li>"
                "<li>$y_k$：以 $a_k$ 为<strong>终点</strong>的最长严格递减子序列的长度（$y_k \\ge 1$）。</li></ul></li>"
                "<li><strong>反设并用鸽巢逼出坐标碰撞：</strong>反设原序列既无长度 $\\ge n+1$ 的递增子序列，也无长度 $\\ge n+1$ 的递减子序列。"
                "则对所有 $k = 1, \\dots, n^2+1$，恒有 $1 \\le x_k \\le n$ 且 $1 \\le y_k \\le n$。"
                "因此有序对 $(x_k, y_k)$ 的可能取值最多只有 $n \\times n = n^2$ 种（$n^2$ 个坐标抽屉）。"
                "现有 $n^2 + 1$ 个位置（$n^2+1$ 只鸽子），由鸽巢原理必存在两个不同下标 $i &lt; j$ 使得 $(x_i, y_i) = (x_j, y_j)$！</li>"
                "<li><strong>导出核心矛盾（互异实数二选一）：</strong>由于 $a_i \\neq a_j$，仅有以下两种情况："
                '<div class="formula-box">'
                "• 若 $a_i &lt; a_j$：把 $a_j$ 接在以 $a_i$ 结尾的长 $x_i$ 递增子序列后，得到长 $x_i + 1$ 递增子序列 ⇒ $x_j \\ge x_i + 1 &gt; x_i$，矛盾！<br>"
                "• 若 $a_i &gt; a_j$：把 $a_j$ 接在以 $a_i$ 结尾的长 $y_i$ 递减子序列后，得到长 $y_i + 1$ 递减子序列 ⇒ $y_j \\ge y_i + 1 &gt; y_i$，矛盾！"
                "</div>"
                "两种情况均矛盾，故必存在某 $k$ 使 $x_k \\ge n+1$ 或 $y_k \\ge n+1$！</li>"
                "<li><strong>$n=3$ 临界反例（9 数分 3 递减块）：</strong>序列 <code>3, 2, 1, 6, 5, 4, 9, 8, 7</code>："
                "每块内部递减（故递增子序列每块最多取 1 数，最长为 3），块间递增（故递减子序列只能落在单块内，最长为 3），"
                "9 个数的 $(x_k,y_k)$ 恰为 $(1,1),(1,2),(1,3),(2,1),(2,2),(2,3),(3,1),(3,2),(3,3)$，满填 9 格！</li>"
                "</ol>"
            ),
            check_html=(
                "Python 精确计算 `3,2,1,6,5,4,9,8,7` 的全部 9 对 $(x_k,y_k)$，验证 LIS$=3$、LDS$=3$ 且 9 对两两互异。"
                "<strong>考场得分关键：</strong>千万别漏写“$i &lt; j$”的先后顺序——只有保证 $i$ 在 $j$ 之前，才能把 $a_j$ 接到以 $a_i$ 结尾的子序列后面！"
            ),
        )
    )

    # C6B-16: Generalized Erdos-Szekeres mn+1
    probs.append(
        _make_prob(
            pid="C6B-16",
            subfamily=sub_polyes,
            layout="single",
            params_tag="推广 ES 定理 mn+1 | m=2,n=3 取 7 数 + 6 数反例全排列验算",
            title="推广 Erdős–Szekeres 定理（mn+1 非对称版 + m=2, n=3 实战）",
            source_ref="PPT4 定理 3 非对称推广（m≠n 高频变形）",
            answer_short="mn+1（m=2,n=3⇒7数）",
            statement_html=(
                "（1）推广并证明：任意 $mn + 1$ 个互不相同的实数组成的序列，必含长度为 $m + 1$ 的严格递增子序列，或长度为 $n + 1$ 的严格递减子序列；"
                "（2）当 $m = 2, n = 3$ 时，至少需要多少个互异实数才能保证含长 $3$ 递增或长 $4$ 递减子序列？写出 $mn$ 个数的紧反例。"
            ),
            visual_svg=svg_c6b16_es_mn(poly_es["es6"], poly_es["pairs6"]),
            visual_caption="左：$m=2,n=3$ 的 6 数临界反例 `3,2,1,6,5,4`；右：6 对双坐标满填 $2\\times 3$ 抽屉，第 7 数必溢出。",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>双坐标定义与 $m \\times n$ 矩形抽屉：</strong>对序列 $a_1, \\dots, a_{mn+1}$ 的每个下标 $k$，"
                "仍令 $x_k$ 为以 $a_k$ 结尾的最长严格递增子序列长度，$y_k$ 为以 $a_k$ 结尾的最长严格递减子序列长度。"
                "反设既无长 $m+1$ 的递增子序列，也无长 $n+1$ 的递减子序列，则 $1 \\le x_k \\le m$ 且 $1 \\le y_k \\le n$。</li>"
                "<li><strong>非对称鸽巢碰撞：</strong>有序对 $(x_k, y_k)$ 的取值落入集合 $\\{1,\\dots,m\\} \\times \\{1,\\dots,n\\}$，共 $m \\cdot n$ 个抽屉。"
                "由于有 $mn + 1$ 个下标，由鸽巢原理必存在 $1 \\le i &lt; j \\le mn+1$ 使 $(x_i, y_i) = (x_j, y_j)$。</li>"
                "<li><strong>矛盾导出：</strong>因实数互异，若 $a_i &lt; a_j$ 则 $x_j \\ge x_i + 1 &gt; x_i$；若 $a_i &gt; a_j$ 则 $y_j \\ge y_i + 1 &gt; y_i$，均与 $(x_i,y_i)=(x_j,y_j)$ 矛盾！"
                "故结论成立。</li>"
                "<li><strong>$m=2, n=3$ 数值代入与一般 $mn$ 反例构造：</strong>"
                '<div class="formula-box">'
                "• 需取个数：$mn + 1 = 2 \\times 3 + 1 = \\mathbf{7}$ 个互异实数（保证含长 $2+1=3$ 递增或长 $3+1=4$ 递减）。<br>"
                "• 6 数紧反例（$m=2$ 块，每块长 $n=3$ 递减）：<code>3, 2, 1, 6, 5, 4</code>（LIS $= 2$，LDS $= 3$）。<br>"
                "• 一般 $mn$ 反例：将 $1..mn$ 按长度 $n$ 切为 $m$ 段，每段逆序排列：$n,\\dots,1,\\; 2n,\\dots,n+1,\\; \\dots,\\; mn,\\dots,(m-1)n+1$。"
                "</div></li>"
                "</ol>"
            ),
            check_html=(
                "Python 暴力穷举 $\\{1..7\\}$ 全部 $7! = 5040$ 个排列，100% 验证每个排列皆有 LIS$\\ge 3$ 或 LDS$\\ge 4$；并验 `3,2,1,6,5,4` 恰为 LIS$=2$, LDS$=3$。"
                "<strong>符号陷阱：</strong>题目说“长 $A$ 递增或长 $B$ 递减”时，公式是 <strong>$(A-1)(B-1) + 1$</strong>，别把 $A, B$ 当成 $m, n$ 多算成 $AB+1$！"
            ),
        )
    )

    assert len(probs) == 16
    return probs


def build_c6b_double_problems() -> list[dict[str, Any]]:
    """Build all 18 double-page C6B problems (6 consecutive games + 12 classic PPT4 boxes).
    18 is even -> exact 9 two-up sheets; concise layout ensures each card <= 120mm (zero overflow).
    """
    probs: list[dict[str, Any]] = []

    # -------------------------------------------------------------------------
    # C6B-5: Consecutive Games Prefix-Sum Shift (6 double, all 2D > T+k)
    # -------------------------------------------------------------------------
    sub_games = "C6B · 连续比赛前缀和平移邻域（2D > T+k）"
    game_specs = [
        (
            "C6B-17",
            "11 周 (77 天) | 每周≤12 | 恰 21 场 | 154 > 153",
            "连续比赛前缀和母题：11 周每周 ≤12 场证恰 21 场（PPT4 例 7）",
            "PPT4 例 7（国际象棋大师备赛原题）",
            77,
            132,
            21,
            "一名象棋大师备赛 <strong>11 周</strong>（共 $D=77$ 天），每天至少下 $1$ 盘棋，每周至多下 $12$ 盘棋（总盘数 $\\le 11\\times 12 = 132$）。"
            "证明：必存在连续若干天，大师在这段时间内<strong>恰好</strong>下了 $k=21$ 盘棋。",
            "11 \\times 12 = 132",
        ),
        (
            "C6B-18",
            "10 周 (70 天) | 每周≤12 | 恰 19 场 | 140 > 139",
            "连续比赛改数 1：10 周每周 ≤12 场证存在连续若干天恰赛 19 场",
            "PPT4 例 7 高频改数变式（10周/19场）",
            70,
            120,
            19,
            "一名运动员训练 <strong>10 周</strong>（$D=70$ 天），每天至少打 $1$ 场比赛，每周至多打 $12$ 场（总场次 $\\le 10\\times 12 = 120$）。"
            "证明：必存在连续若干天，恰好共打了 $k=19$ 场比赛。",
            "10 \\times 12 = 120",
        ),
        (
            "C6B-19",
            "7 周 (49 天) | 每周≤11 | 恰 20 场 | 98 > 97",
            "连续比赛改数 2：7 周每周 ≤11 场证存在连续若干天恰赛 20 场",
            "PPT4 例 7 高频改数变式（7周/20场）",
            49,
            77,
            20,
            "一名棋手集训 <strong>7 周</strong>（$D=49$ 天），每天至少赛 $1$ 场，每周至多赛 $11$ 场（总场次 $\\le 7\\times 11 = 77$）。"
            "证明：必存在连续若干天，恰好共赛了 $k=20$ 场。",
            "7 \\times 11 = 77",
        ),
        (
            "C6B-20",
            "30 天 | 总计≤45 | 恰 14 场 | 60 > 59",
            "连续比赛改数 3：30 天总计 ≤45 场证存在连续若干天恰赛 14 场",
            "PPT4 例 7 经典月度直给总场版（30天/45场/14场）",
            30,
            45,
            14,
            "某学生在 <strong>30 天</strong>（$D=30$）内复习刷题，每天至少做 $1$ 道题，30 天总计至多做 $T=45$ 道题。"
            "证明：必存在连续若干天，恰好共做了 $k=14$ 道题。",
            "45",
        ),
        (
            "C6B-21",
            "5 周 (35 天) | 每周≤10 | 恰 19 场 | 70 > 69",
            "连续比赛改数 4：5 周每周 ≤10 场证存在连续若干天恰赛 19 场",
            "PPT4 例 7 小规模改数变式（5周/19场）",
            35,
            50,
            19,
            "一名选手备赛 <strong>5 周</strong>（$D=35$ 天），每天至少打 $1$ 场热身赛，每周至多打 $10$ 场（总场次 $\\le 5\\times 10 = 50$）。"
            "证明：必存在连续若干天，恰好共打了 $k=19$ 场。",
            "5 \\times 10 = 50",
        ),
        (
            "C6B-22",
            "12 周 (84 天) | 每周≤12 | 恰 23 场 | 168 > 167",
            "连续比赛改数 5：12 周每周 ≤12 场证存在连续若干天恰赛 23 场",
            "PPT4 例 7 满季改数变式（12周/23场）",
            84,
            144,
            23,
            "一名棋手参赛 <strong>12 周</strong>（$D=84$ 天），每天至少赛 $1$ 盘，每周至多赛 $12$ 盘（总盘数 $\\le 12\\times 12 = 144$）。"
            "证明：必存在连续若干天，恰好共赛了 $k=23$ 盘。",
            "12 \\times 12 = 144",
        ),
    ]

    for pid, ptag, title, src, D, T, k, stmt, T_expr in game_specs:
        two_D = 2 * D
        T_plus_k = T + k
        assert two_D > T_plus_k
        steps_html = (
            '<ol class="step-list">'
            f"<li><strong>构造严格递增前缀和：</strong>设前 $i$ 天累计完成 $a_i$ 场（$i=1,2,\\dots,{D}$）。"
            f"因每天至少 $1$ 场且总计至多 ${T_expr}$ 场，得严格递增序列：$1 \\le a_1 &lt; a_2 &lt; \\cdots &lt; a_{{{D}}} \\le {T}$。</li>"
            f"<li><strong>平移 $k={k}$ 构造第二序列：</strong>将每项加 ${k}$，得另一严格递增序列："
            f"${k+1} \\le a_1+{k} &lt; a_2+{k} &lt; \\cdots &lt; a_{{{D}}}+{k} \\le {T}+{k}={T_plus_k}$。</li>"
            f"<li><strong>合并鸽巢碰撞（核心检验 $2D &gt; T+k$）：</strong>将两序列共 $2D = 2\\times {D} = \\mathbf{{{two_D}}}$ 个正整数放入"
            f"$\\{{1,2,\\dots,{T_plus_k}\\}}$ 这 $\\mathbf{{{T_plus_k}}}$ 个抽屉中。因 ${two_D} &gt; {T_plus_k}$，必有两数相等！</li>"
            f"<li><strong>锁定连续区间：</strong>因两序列各自内部严格递增，相等必跨序列发生，即 $\\exists i &lt; j$ 使 $a_j = a_i + {k}$，"
            f"故第 $i+1$ 天至第 $j$ 天（连续 $j-i$ 天）恰完成 $a_j - a_i = \\mathbf{{{k}}}$ 场！</li>"
            "</ol>"
        )
        check_html = (
            f"Python 校验 $2D = {two_D} &gt; T+k = {T}+{k} = {T_plus_k}$（余量 $+{two_D - T_plus_k}$）。"
            f"<strong>必写得分点：</strong>必须强调“每天 $\\ge 1$ 场 $\\Rightarrow$ 序列严格递增”，才能排除同序列内相等！"
        )
        probs.append(
            _make_prob(
                pid=pid,
                subfamily=sub_games,
                layout="double",
                params_tag=ptag,
                title=title,
                source_ref=src,
                answer_short=f"2D={two_D} > T+k={T_plus_k}",
                statement_html=stmt,
                visual_svg="",
                visual_caption="",
                steps_html=steps_html,
                check_html=check_html,
            )
        )

    # -------------------------------------------------------------------------
    # C6B-6: Classic PPT4 Drawer Constructions & Variants (12 double)
    # -------------------------------------------------------------------------
    sub_classic = "C6B · PPT4 经典构箱与改数变式全家桶"

    # C6B-23: Odd-core divisibility 1-100 pick 51 (PPT4 Ex 3)
    probs.append(
        _make_prob(
            pid="C6B-23",
            subfamily=sub_classic,
            layout="double",
            params_tag="奇数核心整除 | 1–100 取 51 数 | PPT4 例3（50 奇数箱）",
            title="奇数核心整除母题：1–100 任取 51 个数必有整除对（PPT4 例 3）",
            source_ref="PPT4 例 3（奇数核心分解原题）",
            answer_short="51 数必有（反例 51..100）",
            statement_html=(
                "从 $\\{1, 2, \\dots, 100\\}$ 中任取 $51$ 个互不相同的整数，证明其中必存在两个数，使一数整除另一数；"
                "并给出 $50$ 个数的临界反例。"
            ),
            visual_svg="",
            visual_caption="",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>提取唯一奇数核心：</strong>任意正整数 $x \\in \\{1,\\dots,100\\}$ 均可唯一分解为 $x = 2^k \\cdot m$，"
                "其中 $k \\ge 0$ 为整数，$m \\in \\{1, 3, 5, \\dots, 99\\}$ 为奇数（称 $m$ 为 $x$ 的奇数核心）。</li>"
                "<li><strong>建立 50 个奇数核心抽屉：</strong>$1$ 至 $100$ 中共有 $50$ 个奇数 $\\{1,3,5,\\dots,99\\}$，对应 $50$ 个抽屉"
                "（如箱 $1=\\{1,2,4,8,16,32,64\\}$，箱 $3=\\{3,6,12,24,48,96\\}$，……，箱 $99=\\{99\\}$）。</li>"
                "<li><strong>51 数入 50 箱得出整除对：</strong>所取 $51$ 个数落入 $50$ 个抽屉，由鸽巢原理必有两数同箱，"
                "记为 $x = 2^{k_1} m$ 与 $y = 2^{k_2} m$（$k_1 &lt; k_2$），于是 $y / x = 2^{k_2-k_1} \\in \\mathbb{Z}^+$，即 $x \\mid y$！</li>"
                "<li><strong>50 数临界反例：</strong>取大数后半段 $\\{51, 52, \\dots, 100\\}$（共 50 个数）。"
                "因最小数 $2\\times 51 = 102 &gt; 100$，任意两数之比严格小于 $2$，故无任何整除对！</li>"
                "</ol>"
            ),
            check_html=(
                "Python 验算 $\\{51..100\\}$ 全部 $\\binom{50}{2}=1225$ 对零整除。"
                "<strong>避坑：</strong>千万别按素因子或模 $2$ 分类，唯一标准构箱是“抽掉全部因子 $2$ 后的奇数部分 $m$”！"
            ),
        )
    )

    # C6B-24: Odd-core divisibility general 1..2n pick n+1
    probs.append(
        _make_prob(
            pid="C6B-24",
            subfamily=sub_classic,
            layout="double",
            params_tag="奇数核心通式 | 1–2n 取 n+1 数 | 含 n=25 (1–50取26) 示例",
            title="奇数核心整除通式：1–2n 任取 n+1 个数必有整除对（附 n=25 示例）",
            source_ref="PPT4 例 3 一般化与改数模板",
            answer_short="n+1 数（反例 n+1..2n）",
            statement_html=(
                "设 $n \\ge 1$ 为正整数。证明：从 $\\{1, 2, \\dots, 2n\\}$ 中任取 $n+1$ 个互异整数，必有两数满足其中一数整除另一数，"
                "且 $n+1$ 是最紧下界；并写出 $n=25$（$\\{1..50\\}$）的具体数值与临界反例。"
            ),
            visual_svg="",
            visual_caption="",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>通式构箱（$n$ 个奇数核）：</strong>将任意 $x \\in \\{1,2,\\dots,2n\\}$ 唯一写成 $x = 2^k m$（$k \\ge 0$，$m$ 为奇数）。"
                "由于 $1 \\le m \\le 2n-1$，奇数核心 $m$ 恰有 $n$ 种可能取值：$\\{1, 3, 5, \\dots, 2n-1\\}$，即 $n$ 个抽屉。</li>"
                "<li><strong>鸽巢落箱：</strong>任取 $n+1$ 个互异数投入这 $n$ 个抽屉，必有两数 $x=2^{k_1}m, y=2^{k_2}m$（$k_1 &lt; k_2$）同箱，"
                "因而 $y = 2^{k_2-k_1} x$，即 $x \\mid y$。</li>"
                "<li><strong>紧界反例 $\\{n+1, n+2, \\dots, 2n\\}$：</strong>该集合恰含 $n$ 个数，对任意 $n+1 \\le a &lt; b \\le 2n$，"
                "均有 $1 &lt; b/a \\le \\frac{2n}{n+1} &lt; 2$，故 $b/a$ 必非整数，零整除对！</li>"
                "<li><strong>$n=25$ 实战代入：</strong>在 $\\{1,\\dots,50\\}$ 中有 $25$ 个奇数箱 $\\{1,3,\\dots,49\\}$，取 $26$ 数必有整除对；"
                "临界 25 数反例为 $\\{26, 27, \\dots, 50\\}$（因 $2\\times 26 = 52 &gt; 50$）。</li>"
                "</ol>"
            ),
            check_html=(
                "Python 验算 $n=25$ 反例 $\\{26..50\\}$ 全部 $\\binom{25}{2}=300$ 对零整除。"
                "<strong>奇数上界提醒：</strong>若范围是 $\\{1,\\dots,2n-1\\}$，奇数核仍为 $n$ 个（$1,3,\\dots,2n-1$），故同样需取 $n+1$ 个数（反例 $\\{n, n+1, \\dots, 2n-1\\}$）！"
            ),
        )
    )

    # C6B-25: Complementary sum 2n -> need n+2 (PPT4 Ex 5)
    probs.append(
        _make_prob(
            pid="C6B-25",
            subfamily=sub_classic,
            layout="double",
            params_tag="互补配对和 2n | PPT4 例5 | 需 n+2 数（双单身箱 {n},{2n}！）",
            title="互补配对和母题：1–2n 证两数和为 2n 需取 n+2 数（PPT4 例 5）",
            source_ref="PPT4 例 5（单身箱高危陷阱原题）",
            answer_short="n+2（n=50 ⇒ 52 数）",
            statement_html=(
                "从 $\\{1, 2, \\dots, 2n\\}$ 中至少任取多少个互异整数，才能保证其中必有两数之和恰好等于 $2n$？"
                "给出完整证明与临界反例，并写出 $n=50$（$\\{1..100\\}$ 和为 $100$）的精确答案。"
            ),
            visual_svg="",
            visual_caption="",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>互补配对 + 识破双单身箱：</strong>将 $\\{1,2,\\dots,2n\\}$ 按“和为 $2n$”分组："
                "$n-1$ 个配对箱 $\\{1,2n-1\\}, \\{2,2n-2\\}, \\dots, \\{n-1, n+1\\}$，加上<strong>2 个无法配对的单身箱</strong>：$\\{n\\}$ 与 $\\{2n\\}$！"
                "抽屉总数 $= (n-1) + 2 = \\mathbf{n + 1}$ 个。</li>"
                "<li><strong>证明 $n+2$ 必成立：</strong>任取 $n+2$ 个数放入这 $n+1$ 个箱子，由鸽巢原理必有 2 数同箱。"
                "因为单身箱 $\\{n\\}$ 与 $\\{2n\\}$ 各只能装 1 个数，碰撞必然落在某个配对箱 $\\{r, 2n-r\\}$ 中，两数之和恰为 $2n$！</li>"
                "<li><strong>证明 $n+1$ 不够（临界反例）：</strong>从每个抽屉各取 1 个最大数，即取集合 $\\{n, n+1, n+2, \\dots, 2n\\}$（共 $n+1$ 个数）。"
                "任意两数之和至少为 $n + (n+1) = 2n+1 &gt; 2n$，绝无两数和为 $2n$！</li>"
                "<li><strong>$n=50$ 数值代入：</strong>$\\{1..100\\}$ 凑和 $100$：49 个配对箱 + 2 个单身箱 $\\{50\\},\\{100\\}$ = 51 箱 ⇒ 至少取 $\\mathbf{52}$ 数（51 数反例 $\\{50..100\\}$）。</li>"
                "</ol>"
            ),
            check_html=(
                "Python 验算 $n=50$ 反例 $\\{50..100\\}$（51 数）零配对和为 100。"
                "<strong>头号红线：</strong>最惨错法是忘数单身箱 $\\{n\\},\\{2n\\}$ 错答 $n+1$！考场凡见互补配对，先查两端和中间的<strong>单身元素</strong>！"
            ),
        )
    )

    # C6B-26: Complementary sum 2n+1 -> need n+1 (no singletons)
    probs.append(
        _make_prob(
            pid="C6B-26",
            subfamily=sub_classic,
            layout="double",
            params_tag="互补配对和 2n+1 | 无单身箱 | 需 n+1 数（与和为 2n 对照）",
            title="互补配对和对照：1–2n 证两数和为 2n+1 只需取 n+1 数",
            source_ref="PPT4 例 5 口径对照变式（无单身箱）",
            answer_short="n+1（n=50 ⇒ 51 数）",
            statement_html=(
                "从 $\\{1, 2, \\dots, 2n\\}$ 中至少任取多少个互异整数，才能保证其中必有两数之和恰好等于 $2n+1$？"
                "并与 <code>C6B-25</code>（和为 $2n$）对比单身箱差异，写出 $n=50$ 时的答案与反例。"
            ),
            visual_svg="",
            visual_caption="",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>完美两两配对（零单身箱）：</strong>将 $\\{1,2,\\dots,2n\\}$ 划分为 $n$ 个互斥二元箱："
                "$\\{1, 2n\\},\\; \\{2, 2n-1\\},\\; \\dots,\\; \\{n, n+1\\}$。全部 $2n$ 个数恰好两两配完，<strong>零单身箱</strong>，共 $n$ 个抽屉。</li>"
                "<li><strong>证明 $n+1$ 必成立：</strong>任取 $n+1$ 个互异数投入这 $n$ 个配对箱，由鸽巢原理（$\\lceil (n+1)/n \\rceil = 2$），"
                "必有两数落入同一箱 $\\{r, 2n+1-r\\}$，其和恰为 $2n+1$。</li>"
                "<li><strong>证明 $n$ 不够（反例）：</strong>取前半段 $\\{1, 2, \\dots, n\\}$（共 $n$ 数），最大两数和为 $n+(n-1)=2n-1 &lt; 2n+1$（或取后半段 $\\{n+1,\\dots,2n\\}$）。</li>"
                "<li><strong>口径对照（$n=50$）：</strong>在 $\\{1..100\\}$ 中，凑和 $101$ 无单身箱只需 $\\mathbf{51}$ 数（反例 $\\{1..50\\}$）；"
                "而凑和 $100$ 多出 $\\{50\\},\\{100\\}$ 两个单身箱，必须取 $\\mathbf{52}$ 数！</li>"
                "</ol>"
            ),
            check_html=(
                "Python 验算 $n=50$ 反例 $\\{1..50\\}$（50 数）无和为 101 之对。"
                "<strong>通用查箱法：</strong>把范围写出来数配对数 $P$ 和单身数 $S$，答案恒为 <strong>$P + S + 1$</strong>！"
            ),
        )
    )

    # C6B-27: 2D lattice midpoints (5 points, PPT4 Ex 10)
    probs.append(
        _make_prob(
            pid="C6B-27",
            subfamily=sub_classic,
            layout="double",
            params_tag="2D 格点中点 | 平面 5 整点 | PPT4 例10（4 奇偶类）",
            title="二维平面格点中点：任取 5 个整点必有两点中点是整点（PPT4 例 10）",
            source_ref="PPT4 例 10（坐标奇偶构箱原题）",
            answer_short="5 点（反例 {0,1}²）",
            statement_html=(
                "在二维直角坐标系中任取 $5$ 个整点（坐标 $(x,y)\\in\\mathbb{Z}^2$），证明其中必存在两个点，它们连线的中点仍是整点；"
                "并给出 $4$ 个整点的反例。"
            ),
            visual_svg="",
            visual_caption="",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>中点为整点的充要条件：</strong>两点 $P(x_1,y_1), Q(x_2,y_2)$ 的中点为 $\\left(\\frac{x_1+x_2}{2}, \\frac{y_1+y_2}{2}\\right)$，"
                "它为整点当且仅当 $x_1+x_2$ 与 $y_1+y_2$ 均为偶数，即 $x_1\\equiv x_2\\pmod 2$ 且 $y_1\\equiv y_2\\pmod 2$（两坐标同奇偶）。</li>"
                "<li><strong>构造 $2^2=4$ 个奇偶抽屉：</strong>按 $(x\\bmod 2, y\\bmod 2)$ 将全体整点分为 4 类："
                "<code>(偶,偶), (偶,奇), (奇,偶), (奇,奇)</code>。</li>"
                "<li><strong>5 点入 4 抽屉收官：</strong>将 5 个整点投入这 4 类抽屉，由鸽巢原理（$\\lceil 5/4 \\rceil = 2$），必有两点同类，"
                "从而它们的横、纵坐标之和均为偶数，中点必为整点！</li>"
                "<li><strong>4 点反例：</strong>取单位正方形 4 顶点 $(0,0),(0,1),(1,0),(1,1)$，恰各占 1 类，6 条连线中点均含 $\\frac{1}{2}$，无一为整点。</li>"
                "</ol>"
            ),
            check_html=(
                "Python 验算 $\\{0,1\\}^2$ 全部 $\\binom{4}{2}=6$ 对中点均非整点。"
                "<strong>变式速瞄：</strong>若问“重心为整点”则改按模 $3$ 分 $3^2=9$ 类（需用到 Erdős–Ginzburg–Ziv 定理，不要误答 10 点！）。"
            ),
        )
    )

    # C6B-28: 3D lattice midpoints (9 points) + d-dim 2^d+1
    probs.append(
        _make_prob(
            pid="C6B-28",
            subfamily=sub_classic,
            layout="double",
            params_tag="3D 格点中点 | 空间 9 整点 | d 维通式 2^d + 1",
            title="三维空间格点中点：任取 9 个整点必有中点为整点（及 d 维 2^d+1）",
            source_ref="PPT4 例 10 高维推广（3D / d 维）",
            answer_short="3D: 9 点；d维: 2^d+1",
            statement_html=(
                "（1）在三维空间 $\\mathbb{Z}^3$ 中任取 $9$ 个整点，证明必有两点的中点仍是整点，并给出 $8$ 个整点的临界反例；"
                "（2）写出 $d$ 维整点空间 $\\mathbb{Z}^d$ 的一般结论。"
            ),
            visual_svg="",
            visual_caption="",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>坐标奇偶向量分类：</strong>对任意整点 $(x,y,z)\\in\\mathbb{Z}^3$，记录其模 2 奇偶三元组 $(x\\bmod 2, y\\bmod 2, z\\bmod 2)\\in\\{0,1\\}^3$。"
                "共有 $2^3 = 8$ 种不同奇偶模式（8 个抽屉）：<code>(0,0,0), (0,0,1), …, (1,1,1)</code>。</li>"
                "<li><strong>9 点入 8 抽屉：</strong>由鸽巢原理（$\\lceil 9/8 \\rceil = 2$），9 个整点中必有两点 $P(x_1,y_1,z_1), Q(x_2,y_2,z_2)$ 奇偶向量完全相同，"
                "故 $x_1+x_2, y_1+y_2, z_1+z_2$ 全为偶数，中点 $\\left(\\frac{x_1+x_2}{2},\\frac{y_1+y_2}{2},\\frac{z_1+z_2}{2}\\right)\\in\\mathbb{Z}^3$！</li>"
                "<li><strong>8 点反例：</strong>取单位立方体 8 个顶点 $\\{0,1\\}^3$，任意两不同顶点至少有一维坐标之和为 $0+1=1$（奇数），中点必非整点。</li>"
                "<li><strong>$d$ 维通式：</strong>在 $\\mathbb{Z}^d$ 中共有 $2^d$ 个奇偶抽屉，故至少需取 $\\mathbf{2^d + 1}$ 个整点（临界反例为单位超立方体 $\\{0,1\\}^d$ 的 $2^d$ 个顶点）。</li>"
                "</ol>"
            ),
            check_html=(
                "Python 验算 $\\{0,1\\}^3$ 全部 $\\binom{8}{2}=28$ 对中点无一为整点。"
                "<strong>速记：</strong>1D→3 点，2D→5 点，3D→9 点，4D→17 点，$d$ 维 $\\to 2^d+1$ 点！"
            ),
        )
    )

    # C6B-29: Subset sum equal (6 numbers <= 14, PPT4 Ex 12)
    probs.append(
        _make_prob(
            pid="C6B-29",
            subfamily=sub_classic,
            layout="double",
            params_tag="子集和相等 | 6 数 ≤14 | PPT4 例12（剔除全集 62 > 60！）",
            title="子集和相等母题：6 个 ≤14 互异正整数必有等和非空子集（PPT4 例 12）",
            source_ref="PPT4 例 12（全集剔除关键陷阱！）",
            answer_short="62 真子集 > 60 和（必成）",
            statement_html=(
                "从 $\\{1, 2, \\dots, 14\\}$ 中任取 $6$ 个互不相同的正整数构成集合 $S$。"
                "证明：必存在 $S$ 的两个<strong>不同（且可进一步化为不相交）</strong>的非空子集，它们的元素之和相等！"
            ),
            visual_svg="",
            visual_caption="",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>精准选鸽（必须剔除全集 $S$！）：</strong>若直接用全部 $2^6-1=63$ 个非空子集，最大和达 $9+10+11+12+13+14=69 &gt; 63$，鸽巢会失效！"
                "正确做法：只考虑 $S$ 的<strong>非空真子集</strong>（大小 $1 \\le |A| \\le 5$），个数为 $2^6 - 2 = \\mathbf{62}$ 个。</li>"
                "<li><strong>计算真子集和的抽屉上界：</strong>任意非空真子集至多含 5 个数，其元素和最小 $\\ge 1$，最大不超过 5 个最大可选数之和："
                "$10 + 11 + 12 + 13 + 14 = \\mathbf{60}$。故所有真子集和均落入 $\\{1, 2, \\dots, 60\\}$ 这 $60$ 个抽屉中。</li>"
                "<li><strong>鸽巢碰撞：</strong>$62$ 个非空真子集投入 $60$ 个和抽屉（$62 &gt; 60$），必存在两个不同真子集 $A \\neq B$ 满足 $\\sum_{x\\in A} x = \\sum_{y\\in B} y$。</li>"
                "<li><strong>消交集得不相交等和子集：</strong>令 $A' = A \\setminus (A\\cap B)$，$B' = B \\setminus (A\\cap B)$。"
                "因正整数等和且 $A\\neq B$，必无包含关系，故 $A', B'$ 非空、互斥且元素和仍相等！</li>"
                "</ol>"
            ),
            check_html=(
                "Python 暴力遍历 $\\{1..14\\}$ 全部 $\\binom{14}{6}=3003$ 个 6 元子集，100% 验证均含不相交等和非空子集！"
                "<strong>救命陷阱：</strong>千万记住 $63 &lt; 69$ 失败，<strong>删掉全集 $S$</strong> 才得 $62 &gt; 60$ 绝杀（或限大小 $\\le 4$ 得 $56 &gt; 50$）！"
            ),
        )
    )

    # C6B-30: Subset sum equal upgrade (10 numbers <= 100, disjoint)
    probs.append(
        _make_prob(
            pid="C6B-30",
            subfamily=sub_classic,
            layout="double",
            params_tag="子集和升级 | 10 数 ≤100 | 1023 > 955 + 消交集不相交证明",
            title="子集和升级题：10 个 ≤100 互异正整数必有不相交等和非空子集",
            source_ref="PPT4 例 12 经典大赛/期末升级版",
            answer_short="1023 > 955（消交集互斥）",
            statement_html=(
                "从 $\\{1, 2, \\dots, 100\\}$ 中任取 $10$ 个互不相同的正整数构成集合 $S$。"
                "证明：必存在 $S$ 的两个<strong>互不相交</strong>的非空子集 $A', B'$，使 $\\sum_{x\\in A'} x = \\sum_{y\\in B'} y$。"
            ),
            visual_svg="",
            visual_caption="",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>统计非空子集数（鸽子）：</strong>10 元集合 $S$ 的非空子集总数为 $2^{10} - 1 = 1024 - 1 = \\mathbf{1023}$ 个"
                "（若剔除全集得 $1022$ 个真子集，同样成立且余量更大）。</li>"
                "<li><strong>计算子集和上界（抽屉）：</strong>任意非空子集的元素和为正整数，最大不超过最大的 10 个可选数之和（逐项展开）："
                "$91+92+93+94+95+96+97+98+99+100 = \\frac{(91+100)\\times 10}{2} = \\mathbf{955}$。"
                "故全部子集和均落入 $\\{1, 2, \\dots, 955\\}$ 这 $955$ 个抽屉中。</li>"
                "<li><strong>鸽巢锁定等和子集：</strong>因 $1023 &gt; 955$，由鸽巢原理必存在两个不同的非空子集 $A \\neq B$ 使得 $\\sum_{x\\in A} x = \\sum_{y\\in B} y$。</li>"
                "<li><strong>严格消去公共交集（证不相交）：</strong>令 $C = A \\cap B$，$A' = A \\setminus C$，$B' = B \\setminus C$。"
                "显然 $A' \\cap B' = \\emptyset$ 且 $\\sum_{A'} = \\sum_A - \\sum_C = \\sum_B - \\sum_C = \\sum_{B'}$。"
                "若 $A' = \\emptyset$ 则 $A \\subsetneq B$，但 $B\\setminus A$ 非空且全为正整数，导致 $\\sum_B &gt; \\sum_A$（矛盾！）；故 $A', B'$ 均非空！</li>"
                "</ol>"
            ),
            check_html=(
                "Python 核验 $2^{10}-1=1023 &gt; 955$（极端集 $\\{91..100\\}$ 立得互斥对 $\\{91,94\\}$ 与 $\\{92,93\\}$，和皆 $185$）。"
                "<strong>满分细节：</strong>证明 $A', B'$ 非空时必须说明“正整数集中真子集之和严小于母集”，不能一句话带过！"
            ),
        )
    )

    # C6B-31: Sum or diff divisible by 100 (52 ints, PPT4 Ex 13)
    probs.append(
        _make_prob(
            pid="C6B-31",
            subfamily=sub_classic,
            layout="double",
            params_tag="和或差被 100 整除 | 52 个整数 | PPT4 例13（51 互补余数箱）",
            title="和或差整除母题：任取 52 个整数必有两数之和或差被 100 整除（PPT4 例 13）",
            source_ref="PPT4 例 13（互补余数配对原题）",
            answer_short="52 数（51 余数箱）",
            statement_html=(
                "任取 $52$ 个整数，证明其中必存在两个数，它们的和或差能被 $100$ 整除；"
                "并给出 $51$ 个整数的反例说明 $52$ 不可再减。"
            ),
            visual_svg="",
            visual_caption="",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>按模 100 余数构造 51 个互补抽屉：</strong>每个整数除以 100 的余数落入 $\\{0, 1, \\dots, 99\\}$。"
                "将这 100 个余数打包为 $51$ 个抽屉：2 个自补单身箱 $\\{0\\}, \\{50\\}$，以及 $49$ 个互补配对箱："
                "$\\{1, 99\\},\\; \\{2, 98\\},\\; \\dots,\\; \\{49, 51\\}$（总箱数 $= 2 + 49 = \\mathbf{51}$）。</li>"
                "<li><strong>52 数入 51 箱触发碰撞：</strong>由鸽巢原理，52 个整数中必有两数 $x, y$ 落入同一个余数抽屉。</li>"
                "<li><strong>分两类判整除：</strong>"
                "<ul><li>若 $x, y$ 余数相同（含同落 $\\{0\\}$ 或同落 $\\{50\\}$），则 $x - y \\equiv 0 \\pmod{100}$，即 $100 \\mid (x - y)$；</li>"
                "<li>若 $x, y$ 恰为互补余数 $r$ 与 $100-r$，则 $x + y \\equiv r + (100-r) \\equiv 0 \\pmod{100}$，即 $100 \\mid (x + y)$！</li></ul></li>"
                "<li><strong>51 数临界反例：</strong>取 $\\{0, 1, 2, \\dots, 50\\}$（共 51 数）。对任意 $0 \\le a &lt; b \\le 50$，"
                "有 $1 \\le b-a \\le 50$ 且 $1 \\le a+b \\le 99$，两者均不能被 $100$ 整除！</li>"
                "</ol>"
            ),
            check_html=(
                "Python 验算 $\\{0..50\\}$ 全部 $\\binom{51}{2}=1275$ 对和与差均不被 100 整除。"
                "<strong>口诀：</strong>除数为 $2m$ 时，余数箱含 $\\{0\\},\\{m\\}$ 与 $m-1$ 对，共 $m+1$ 箱 ⇒ 必取 <strong>$m+2$</strong> 数！"
            ),
        )
    )

    # C6B-32: Sum or diff divisible by 2m (50 -> 27; 20 -> 12; general floor(M/2)+2)
    probs.append(
        _make_prob(
            pid="C6B-32",
            subfamily=sub_classic,
            layout="double",
            params_tag="和或差被 2m 整除 | 27数→50 & 12数→20 | 通式 ⌊M/2⌋+2",
            title="和或差整除双练：27 数被 50 整除、12 数被 20 整除与统一通式",
            source_ref="PPT4 例 13 改数双练与奇偶除数统一通式",
            answer_short="50→27数; 20→12数; ⌊M/2⌋+2",
            statement_html=(
                "（1）证明任取 $27$ 个整数必有两数之和或差被 $50$ 整除；任取 $12$ 个整数必有两数之和或差被 $20$ 整除；"
                "（2）给出任意除数 $M \\ge 2$（兼顾偶数 $M=2m$ 与奇数 $M=2m+1$）的最紧整数个数通式与临界反例。"
            ),
            visual_svg="",
            visual_caption="",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>除数 $M = 50$（$m=25$）：</strong>余数 $\\{0,\\dots,49\\}$ 分为 $\\{0\\},\\{25\\}$ 及 24 对 $\\{1,49\\},\\dots,\\{24,26\\}$，共 $2+24=26$ 箱。"
                "$27$ 个整数入 $26$ 箱必有两数同箱 ⇒ 和或差被 $50$ 整除！（26 数反例 $\\{0,1,\\dots,25\\}$。）</li>"
                "<li><strong>除数 $M = 20$（$m=10$）：</strong>余数 $\\{0,\\dots,19\\}$ 分为 $\\{0\\},\\{10\\}$ 及 9 对 $\\{1,19\\},\\dots,\\{9,11\\}$，共 $2+9=11$ 箱。"
                "$12$ 个整数入 $11$ 箱必有两数同箱 ⇒ 和或差被 $20$ 整除！（11 数反例 $\\{0,1,\\dots,10\\}$。）</li>"
                "<li><strong>任意除数 $M \\ge 2$ 统一通式：</strong>"
                "<ul><li>$M=2m$（偶）：箱为 $\\{0\\},\\{m\\}$ 加 $m-1$ 对 $\\{r, 2m-r\\}$，箱数 $= m+1 = \\lfloor M/2\\rfloor + 1$；</li>"
                "<li>$M=2m+1$（奇）：箱为 $\\{0\\}$ 加 $m$ 对 $\\{r, 2m+1-r\\}$，箱数 $= m+1 = \\lfloor M/2\\rfloor + 1$！</li></ul>"
                "两种奇偶合并为统一最紧答案：<strong>$\\lfloor M/2 \\rfloor + 2$</strong> 个整数！</li>"
                "<li><strong>统一临界反例：</strong>取 $\\{0, 1, 2, \\dots, \\lfloor M/2 \\rfloor\\}$（共 $\\lfloor M/2 \\rfloor + 1$ 个数），任意两数差 $\\in [1, \\lfloor M/2\\rfloor]$、和 $\\in [1, M-1]$，均不被 $M$ 整除！</li>"
                "</ol>"
            ),
            check_html=(
                "Python 校验 $M=50$（反例 $0..25$）、$M=20$（反例 $0..10$）及奇数 $M=7$（箱 $\\{0\\},\\{1,6\\},\\{2,5\\},\\{3,4\\}$，需 5 数，反例 $0..3$）全部精确无误！"
            ),
        )
    )

    # C6B-33: Contiguous subarray sum divisible by m (general proof)
    probs.append(
        _make_prob(
            pid="C6B-33",
            subfamily=sub_classic,
            layout="double",
            params_tag="连续子段和整除通证 | m 个整数必有连续段和被 m 整除",
            title="连续子段和整除通证：任意 m 个整数必有连续子段和被 m 整除",
            source_ref="PPT4 经典前缀和余数构箱定理",
            answer_short="m 个必有（m−1 反例全 1）",
            statement_html=(
                "设 $m \\ge 2$ 为正整数，$a_1, a_2, \\dots, a_m$ 是任意 $m$ 个整数。"
                "证明：必存在下标 $1 \\le p \\le q \\le m$，使得连续子段和 $a_p + a_{p+1} + \\cdots + a_q$ 能被 $m$ 整除；"
                "并给出 $m-1$ 个整数的临界反例。"
            ),
            visual_svg="",
            visual_caption="",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>定义 $m$ 个前缀和（或含 $S_0=0$ 共 $m+1$ 个）：</strong>记 $S_0 = 0$，以及 $S_k = \\sum_{t=1}^{k} a_t = a_1 + a_2 + \\cdots + a_k$（$k=1,2,\\dots,m$）。</li>"
                "<li><strong>分类余数抽屉法（PPT4 经典 2 步）：</strong>考察 $S_1, S_2, \\dots, S_m$ 除以 $m$ 的余数："
                "<ul><li><strong>情况 1：</strong>若存在某 $S_k \\equiv 0 \\pmod m$，则连续子段 $a_1+\\cdots+a_k = S_k$ 直接被 $m$ 整除！</li>"
                "<li><strong>情况 2：</strong>若全部 $S_1,\\dots,S_m$ 皆不被 $m$ 整除，则这 $m$ 个前缀和的余数只能取自 $\\{1, 2, \\dots, m-1\\}$ 这 $m-1$ 个抽屉。"
                "由鸽巢原理必存在 $1 \\le i &lt; j \\le m$ 使 $S_i \\equiv S_j \\pmod m$！</li></ul></li>"
                "<li><strong>作差还原连续子段：</strong>此时 $S_j - S_i = a_{i+1} + a_{i+2} + \\cdots + a_j \\equiv 0 \\pmod m$，取 $p=i+1, q=j$ 即得证！"
                "（等价简证：直接把 $S_0, S_1, \\dots, S_m$ 共 $m+1$ 个前缀和投入 $m$ 个余数类 $\\{0,1,\\dots,m-1\\}$ 一步出同余！）</li>"
                "<li><strong>$m-1$ 个数临界反例：</strong>取 $m-1$ 个全 $1$ 序列 $(1, 1, \\dots, 1)$，任意非空连续子段和均落在 $\\{1,\\dots,m-1\\}$ 中，无一被 $m$ 整除！</li>"
                "</ol>"
            ),
            check_html=(
                "Python 验算 $m=2..12$ 的 $(1,\\dots,1)$ 临界反例均无合法子段。"
                "<strong>与 C6B-17 比赛题对比：</strong>比赛题是“平移 $+k$ 凑固定差 $k$”，本题是“模 $m$ 同余凑 $m$ 的倍数”，均以<strong>前缀和</strong>为核心引擎！"
            ),
        )
    )

    # C6B-34: Contiguous subarray sum divisible by m=7 and m=10 concrete drill
    seq7 = [3, 5, 2, 6, 4, 1, 5]
    pref7 = [0]
    for x in seq7:
        pref7.append(pref7[-1] + x)
    rem7 = [s % 7 for s in pref7]
    # Check collision in pref7: pref7 = [0, 3, 8, 10, 16, 20, 21, 26]; rem7 = [0, 3, 1, 3, 2, 6, 0, 5]
    # rem7[1]=3, rem7[3]=3 -> subarray a_2+a_3 = 5+2 = 7! Also rem7[6]=0 -> sum(seq7[:6])=21=3*7!
    assert pref7 == [0, 3, 8, 10, 16, 20, 21, 26]
    assert rem7 == [0, 3, 1, 3, 2, 6, 0, 5]
    assert (pref7[3] - pref7[1]) == 7 and sum(seq7[1:3]) == 7

    seq10 = [3, 4, 8, 9, 2, 7, 1, 6, 3, 4]
    pref10 = [0]
    for x in seq10:
        pref10.append(pref10[-1] + x)
    rem10 = [s % 10 for s in pref10]
    # pref10 = [0, 3, 7, 15, 24, 26, 33, 34, 40, 43, 47]
    # rem10  = [0, 3, 7,  5,  4,  6,  3,  4,  0,  3,  7]
    # rem10[1]=3, rem10[6]=3 -> subarray a_2..a_6 = 4+8+9+2+7 = 30! Also S_8 = 40!
    assert pref10 == [0, 3, 7, 15, 24, 26, 33, 34, 40, 43, 47]
    assert rem10 == [0, 3, 7, 5, 4, 6, 3, 4, 0, 3, 7]
    assert (pref10[6] - pref10[1]) == 30 and sum(seq10[1:6]) == 30
    assert pref10[8] == 40

    probs.append(
        _make_prob(
            pid="C6B-34",
            subfamily=sub_classic,
            layout="double",
            params_tag="连续子段和实战 | m=7 与 m=10 前缀和余数碰撞定位",
            title="连续子段和实战改数：m = 7 与 m = 10 逐项前缀和碰撞演示",
            source_ref="PPT4 前缀和整除具体数值实战（m=7, m=10）",
            answer_short="m=7: 5+2=7; m=10: 30, 40",
            statement_html=(
                "用前缀和模 $m$ 鸽巢定位法，分别对以下两组具体序列计算全部前缀和 $S_0,\\dots,S_m$ 及其模 $m$ 余数，并锁定被 $m$ 整除的连续子段："
                "（1）$m=7$，序列 $(3, 5, 2, 6, 4, 1, 5)$；（2）$m=10$，序列 $(3, 4, 8, 9, 2, 7, 1, 6, 3, 4)$。"
            ),
            visual_svg="",
            visual_caption="",
            steps_html=(
                '<ol class="step-list">'
                "<li><strong>$m = 7$ 逐项前缀和与模 7 余数（8 个前缀和入 7 余数箱）：</strong>"
                "$S_0=0(0),\\; S_1=3(\\mathbf{3}),\\; S_2=8(1),\\; S_3=10(\\mathbf{3}),\\; S_4=16(2),\\; S_5=20(6),\\; S_6=21(\\mathbf{0}),\\; S_7=26(5)$。"
                "<ul><li>首次同余碰撞 $S_1 \\equiv S_3 \\equiv 3 \\pmod 7$ ⇒ 连续子段 $a_2+a_3 = 5+2 = \\mathbf{7}$（被 7 整除！）；</li>"
                "<li>且 $S_6 \\equiv S_0 \\equiv 0 \\pmod 7$ ⇒ 前 6 项和 $3+5+2+6+4+1 = \\mathbf{21} = 3\\times 7$！</li></ul></li>"
                "<li><strong>$m = 10$ 逐项前缀和与模 10 余数（11 个前缀和入 10 余数箱）：</strong>"
                "$S_0=0(0),\\; S_1=3(\\mathbf{3}),\\; S_2=7(7),\\; S_3=15(5),\\; S_4=24(4),\\; S_5=26(6),\\; S_6=33(\\mathbf{3}),\\; S_7=34(4),\\; S_8=40(\\mathbf{0}),\\; S_9=43(3),\\; S_{10}=47(7)$。</li>"
                "<li><strong>锁定 $m=10$ 合法连续子段：</strong>"
                "$S_1 \\equiv S_6 \\equiv 3 \\pmod{10} \\Rightarrow a_2+a_3+a_4+a_5+a_6 = 4+8+9+2+7 = \\mathbf{30}$；"
                "亦见 $S_8 = \\mathbf{40}$ 已被 10 整除（$S_4 \\equiv S_7 \\equiv 4$ 得 $2+7+1=10$）。</li>"
                "<li><strong>反例复核：</strong>若少 1 个数（$m=7$ 取 6 个 $1$；$m=10$ 取 9 个 $1$），前缀和余数恰无重复且不含 0，不存在整除连续子段！</li>"
                "</ol>"
            ),
            check_html=(
                "Python 逐项核验两组序列前缀和、余数序列及碰撞子段和（$5+2=7$，$4+8+9+2+7=30$，$S_8=40$）。"
                "<strong>考场速算诀窍：</strong>只需从左到右累加并在脑中只保留模 $m$ 余数，一旦出现 0 或重复余数立刻停笔报区间！"
            ),
        )
    )

    assert len(probs) == 18
    return probs


# =============================================================================
# 4. Automated Math / SVG / KaTeX Self-Test & Public Entrypoint
# =============================================================================

_LATEX_LEAK_RE = re.compile(
    r"\\(?:binom|sum|prod|lfloor|rfloor|lceil|rceil|frac|dfrac|Rightarrow|to\b|times|cdot|operatorname|varphi|bar|cup|cap|bigcap|bigcup|mathbf|mathbb|triangle|equiv|pmod|mid|neq|le\b|ge\b|sqrt)"
)

_HTML_TAG_HAZARD_RE = re.compile(r"<([a-zA-Z])(?![a-zA-Z0-9]*\s*[^<>]*>)")


def _check_katex_delimiters(pid: str, field: str, text: str) -> None:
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
    assert m is None, f"{pid}.{field}: LaTeX command {m.group(0)!r} leaked outside math in {outside!r}"

    # Ensure no raw '<x' math inequalities that could be mistaken for HTML tags
    for bad in ("<a", "<b", "<c", "<d", "<e", "<i", "<j", "<k", "<m", "<n", "<p", "<q", "<r", "<x", "<y", "<z"):
        # Allow legitimate HTML tags: <b>, <em>, <i>, <p>, <ul>, <ol>, <li>, <div>, <span>, <table>, <tr>, <td>, <th>, <br>, <code>, <strong>
        if bad in ("<b", "<e", "<i", "<p", "<d", "<c"):
            continue
        assert bad not in text, f"{pid}.{field}: raw {bad!r} hazard in {text!r}"
    # Also ensure inside $...$ there is no raw '<' at all (should use &lt; or \lt)
    for idx, seg in enumerate(parts_dd):
        if idx % 2 == 1:
            assert "<" not in seg, f"{pid}.{field}: raw '<' inside $$...$$: {seg!r}"
        else:
            parts_d = seg.split("$")
            for j, sub in enumerate(parts_d):
                if j % 2 == 1:
                    assert "<" not in sub, f"{pid}.{field}: raw '<' inside $...$: {sub!r}"


def run_all_math_verifications() -> tuple[dict[str, Any], dict[str, Any]]:
    # Ramsey counterexamples & exhaustive checks
    verify_k5_ramsey33()
    verify_k6_min_mono_triangles()
    verify_k8_ramsey34()
    verify_k13_ramsey35()
    verify_k17_paley_ramsey44()
    verify_k16_ramsey333()

    # Recurrence & binomial table checks
    exact_ramsey = {
        (3, 3): 6,
        (3, 4): 9,
        (3, 5): 14,
        (3, 6): 18,
        (3, 7): 23,
        (4, 4): 18,
        (4, 5): 25,
    }
    for (p, q), val in exact_ramsey.items():
        b_ub = math.comb(p + q - 2, p - 1)
        assert val <= b_ub, f"R({p},{q})={val} > C({p+q-2},{p-1})={b_ub}"
    assert 6 + 6 + 6 - 1 == 17
    assert 9 + 9 + 17 - 1 == 34 and 30 <= 34
    assert (3 - 1) + (5 - 1) + (4 - 1) + 1 == 10

    # Pigeonhole high-risk pool verifications
    tiles = verify_all_colored_tiles()
    verify_geometry_cutting()
    verify_schur_partitions()
    poly_es = verify_polygon_and_es()
    verify_classic_boxes()
    return tiles, poly_es


def generate_problems() -> list[dict[str, Any]]:
    tiles, poly_es = run_all_math_verifications()

    c6a = build_c6a_problems()  # 12 single
    c6b_single = build_c6b_single_problems(tiles, poly_es)  # 16 single
    c6b_double = build_c6b_double_problems()  # 18 double

    all_probs = c6a + c6b_single + c6b_double
    assert len(c6a) == 12
    assert len(c6b_single) == 16
    assert len(c6b_double) == 18
    assert len(all_probs) == 46
    assert sum(1 for p in all_probs if p["layout"] == "double") % 2 == 0

    seen_ids: set[str] = set()
    for p in all_probs:
        assert set(p.keys()) == REQUIRED_KEYS, f"Key mismatch in {p.get('id')}: {set(p.keys()) ^ REQUIRED_KEYS}"
        assert p["id"] not in seen_ids, f"Duplicate id: {p['id']}"
        seen_ids.add(p["id"])
        assert p["module"] == MODULE_CODE
        assert p["module_title"] == MODULE_TITLE
        assert p["layout"] in ("single", "double")
        assert p["answer_short"]
        assert "$" not in p["title"] and "$" not in p["params_tag"] and "$" not in p["answer_short"]

        if p["layout"] == "single":
            svg = p["visual_svg"]
            assert svg.startswith("<svg ") and svg.endswith("</svg>"), f"{p['id']}: invalid SVG wrapper"
            ET.fromstring(svg)  # strict XML well-formedness check
            assert p["visual_caption"], f"{p['id']}: missing visual_caption"
        else:
            assert p["visual_svg"] == ""

        assert p["steps_html"].startswith('<ol class="step-list">')
        for field in ("statement_html", "visual_caption", "steps_html", "check_html"):
            _check_katex_delimiters(p["id"], field, p[field])

    return all_probs


if __name__ == "__main__":
    probs = generate_problems()
    n_c6a = sum(1 for p in probs if p["id"].startswith("C6A-"))
    n_c6b = sum(1 for p in probs if p["id"].startswith("C6B-"))
    n_single = sum(1 for p in probs if p["layout"] == "single")
    n_double = sum(1 for p in probs if p["layout"] == "double")
    print(
        f"C6 verified: {len(probs)} problems "
        f"(C6A={n_c6a}, C6B={n_c6b}; single={n_single}, double={n_double})"
    )
    for p in probs:
        svg_flag = "SVG" if p["visual_svg"] else " - "
        print(f"  {p['id']} [{p['layout']:6s}][{svg_flag}] {p['params_tag']} -> {p['answer_short']}")
