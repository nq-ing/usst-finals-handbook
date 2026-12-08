#!/usr/bin/env python3
"""板块二（p.16–18：排列限制全景大表）与板块三（p.19–22：标号树/分拆/格路/康托）页面生成器.

严格产出 7 页（p.16 至 p.22），全部数学结果由 Python 精确计算并在小规模通过独立暴力枚举 assert 验证。
"""

from __future__ import annotations

from collections import Counter, defaultdict
import itertools
import math
from typing import Any


def fmt(n: int) -> str:
    return f"{n:,}"


# ==============================================================================
# Core Math Engines & Independent Brute-Force Verifiers
# ==============================================================================


def derangement(n: int) -> int:
    if n == 0:
        return 1
    if n == 1:
        return 0
    a, b = 1, 0
    for k in range(2, n + 1):
        a, b = b, (k - 1) * (a + b)
    return b


def derangement_hits(n: int, j: int) -> int:
    if j < 0 or j > n:
        return 0
    return math.comb(n, j) * derangement(n - j)


def partial_derangement(n: int, m: int) -> int:
    """仅 m 人禁归位矩阵 M(n, m) = sum_{k=0}^m (-1)^k C(m,k) (n-k)!"""
    return sum(((-1) ** k) * math.comb(m, k) * math.factorial(n - k) for k in range(m + 1))


def poly_mul(a: list[int], b: list[int]) -> list[int]:
    res = [0] * (len(a) + len(b) - 1)
    for i, av in enumerate(a):
        for j, bv in enumerate(b):
            res[i + j] += av * bv
    return res


def poly_pow(base: list[int], exp: int) -> list[int]:
    res = [1]
    for _ in range(exp):
        res = poly_mul(res, base)
    return res


def twins_count(p: int, q: int) -> int:
    """p 对双胞胎（每对 2x2 禁块）+ q 个普通人（每人 1x1 禁块），N = 2p + q."""
    n = 2 * p + q
    rook = poly_mul(poly_pow([1, 4, 2], p), poly_pow([1, 1], q))
    return sum(((-1) ** k) * rk * math.factorial(n - k) for k, rk in enumerate(rook))


def adj_line_directed(n: int) -> int:
    """直线禁 i 后紧跟 i+1（有向）: Q_n = D_n + D_{n-1}."""
    if n == 1:
        return 1
    return derangement(n) + derangement(n - 1)


def adj_line_undirected(n: int) -> int:
    """直线禁 |p_k - p_{k+1}| = 1（无向，Hertzsprung 数，含翻转因子 2^c）."""
    if n <= 1:
        return 1
    total = math.factorial(n)
    for k in range(1, n):
        inner = 0
        for c in range(1, min(k, n - k) + 1):
            inner += (2 ** c) * math.comb(k - 1, c - 1) * math.comb(n - k, c)
        total += ((-1) ** k) * math.factorial(n - k) * inner
    return total


def adj_circle_directed(n: int) -> int:
    """无编号圆桌有向（仅去旋转，禁顺时针 i -> i+1，含 n -> 1）."""
    if n == 1:
        return 1
    total = sum(((-1) ** k) * math.comb(n, k) * math.factorial(n - k - 1) for k in range(n))
    total += ((-1) ** n) * 1
    return total


def adj_circle_undirected(n: int) -> int:
    """无编号圆桌无向（仅去旋转不除翻转，禁两侧旧邻座 {i, i+1} 及 {n, 1}）."""
    if n == 1:
        return 1
    if n == 2:
        return 0
    total = math.factorial(n - 1)
    for k in range(1, n):
        inner = 0
        for c in range(1, min(k, n - k) + 1):
            ways = (n * math.comb(k - 1, c - 1) * math.comb(n - k - 1, c - 1)) // c
            inner += (2 ** c) * ways
        total += ((-1) ** k) * math.factorial(n - k - 1) * inner
    total += ((-1) ** n) * 2
    return total


def menage_rook_coeffs(n: int) -> list[int]:
    """2n 格环形棋盘 C_{2n} 的棋盘多项式系数 r_0..r_n."""
    coeffs = [1]
    for k in range(1, n + 1):
        coeffs.append((2 * n * math.comb(2 * n - k - 1, k - 1)) // k)
    return coeffs


def menage_u(n: int) -> int:
    """夫妻围坐基础错位 U_n（固定女士后男士的合法排法）."""
    rc = menage_rook_coeffs(n)
    return sum(((-1) ** k) * rc[k] * math.factorial(n - k) for k in range(n + 1))


def menage_hits(n: int) -> list[int]:
    """固定女士后，恰有 t 对夫妻相邻的放法数 h_0..h_n."""
    rc = menage_rook_coeffs(n)
    hits: list[int] = []
    for t in range(n + 1):
        val = sum(
            ((-1) ** (k - t)) * math.comb(k, t) * rc[k] * math.factorial(n - k)
            for k in range(t, n + 1)
        )
        hits.append(val)
    return hits


def menage_nonalt_circle_unnumbered(n: int) -> int:
    """不要求男女交替，无编号圆桌（仅去旋转），夫妻不相邻."""
    return sum(((-1) ** k) * math.comb(n, k) * (2 ** k) * math.factorial(2 * n - k - 1) for k in range(n + 1))


def menage_nonalt_circle_numbered(n: int) -> int:
    return 2 * n * menage_nonalt_circle_unnumbered(n)


def menage_nonalt_line(n: int) -> int:
    """不要求男女交替，直线排列，夫妻不相邻."""
    return sum(((-1) ** k) * math.comb(n, k) * (2 ** k) * math.factorial(2 * n - k) for k in range(n + 1))


def substr_ie_count(n: int, patterns: list[str]) -> int:
    """连续禁模式精确容斥计数（字母集大小 n，patterns 均为互异字符组成的连续子串）.

    定理：对任意子集 S，将其所有有向边取并 E。
    若所有点出度<=1、入度<=1、无有向环且涉及字符数<=n，则 N(S) = (n - |E|)!，否则 N(S) = 0。
    """
    m = len(patterns)
    total = 0
    for mask in range(1 << m):
        edges: set[tuple[str, str]] = set()
        verts: set[str] = set()
        bits = 0
        for i in range(m):
            if (mask >> i) & 1:
                bits += 1
                pat = patterns[i]
                for ch in pat:
                    verts.add(ch)
                for a, b in zip(pat, pat[1:]):
                    edges.add((a, b))
        if len(verts) > n:
            continue
        out_deg: dict[str, str] = {}
        in_deg: dict[str, str] = {}
        ok = True
        for u, v in edges:
            if u in out_deg and out_deg[u] != v:
                ok = False
                break
            if v in in_deg and in_deg[v] != u:
                ok = False
                break
            out_deg[u] = v
            in_deg[v] = u
        if not ok:
            continue
        # Check for directed cycles
        visited: set[str] = set()
        for node in verts:
            if node in visited:
                continue
            path_seen: set[str] = set()
            cur = node
            while cur in out_deg:
                if cur in path_seen:
                    ok = False
                    break
                if cur in visited:
                    break
                path_seen.add(cur)
                cur = out_deg[cur]
            if not ok:
                break
            visited.update(path_seen)
            visited.add(cur)
        if not ok:
            continue
        term = math.factorial(n - len(edges))
        total += term if (bits % 2 == 0) else -term
    return total


def substr_bruteforce(n: int, patterns: list[str]) -> int:
    alpha = "abcdefghi"[:n]
    cnt = 0
    for perm in itertools.permutations(alpha):
        s = "".join(perm)
        if all(p not in s for p in patterns):
            cnt += 1
    return cnt


# ---------------- Trees (p.19) ----------------


def tree_canonical_code(n: int, edges: list[tuple[int, int]]) -> str:
    """AHU canonical encoding for unlabeled tree isomorphism checking."""
    if n == 1:
        return "()"
    adj: list[list[int]] = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    # Find center(s) by peeling leaves
    deg = [len(adj[i]) for i in range(n)]
    rem = set(range(n))
    while len(rem) > 2:
        leaves = [u for u in rem if deg[u] <= 1]
        for lf in leaves:
            rem.remove(lf)
            for nb in adj[lf]:
                deg[nb] -= 1

    def encode(u: int, parent: int) -> str:
        subs = sorted(encode(v, u) for v in adj[u] if v != parent)
        return "(" + "".join(subs) + ")"

    codes = [encode(c, -1) for c in rem]
    return min(codes)


def tree_aut_size(n: int, edges: list[tuple[int, int]]) -> int:
    """Exact automorphism group size |Aut(T)| for n <= 7 by direct verification."""
    edge_set = {(min(u, v), max(u, v)) for u, v in edges}
    deg = [0] * n
    for u, v in edges:
        deg[u] += 1
        deg[v] += 1
    # Group vertices by degree to prune permutations dramatically
    by_deg: dict[int, list[int]] = defaultdict(list)
    for v, d in enumerate(deg):
        by_deg[d].append(v)
    groups = [by_deg[d] for d in sorted(by_deg)]

    def gen_maps(idx: int, mapping: list[int]) -> int:
        if idx == len(groups):
            for u, v in edge_set:
                a, b = mapping[u], mapping[v]
                if (min(a, b), max(a, b)) not in edge_set:
                    return 0
            return 1
        grp = groups[idx]
        total = 0
        for perm in itertools.permutations(grp):
            for src, dst in zip(grp, perm):
                mapping[src] = dst
            total += gen_maps(idx + 1, mapping)
        return total

    return gen_maps(0, [0] * n)


def integer_partitions(n: int, max_val: int | None = None) -> list[tuple[int, ...]]:
    if max_val is None:
        max_val = n
    if n == 0:
        return [()]
    res: list[tuple[int, ...]] = []
    for first in range(min(n, max_val), 0, -1):
        for tail in integer_partitions(n - first, first):
            res.append((first,) + tail)
    return res


def partition_conjugate(part: tuple[int, ...]) -> tuple[int, ...]:
    if not part:
        return ()
    return tuple(sum(1 for x in part if x >= k) for k in range(1, part[0] + 1))


def catalan(n: int) -> int:
    return math.comb(2 * n, n) // (n + 1)


def generate_parentheses(n: int) -> list[str]:
    res: list[str] = []

    def dfs(s: str, opened: int, closed: int) -> None:
        if len(s) == 2 * n:
            res.append(s)
            return
        if opened < n:
            dfs(s + "(", opened + 1, closed)
        if closed < opened:
            dfs(s + ")", opened, closed + 1)

    dfs("", 0, 0)
    return res


def stirling2(n: int, m: int) -> int:
    if m < 0 or m > n:
        return 0
    if n == 0 and m == 0:
        return 1
    if m == 0:
        return 0
    total = sum(((-1) ** k) * math.comb(m, k) * ((m - k) ** n) for k in range(m + 1))
    assert total % math.factorial(m) == 0
    return total // math.factorial(m)


def lattice_weak(a: int, b: int) -> int:
    """(0,0)->(a,b), y <= x."""
    if b < 0 or b > a:
        return 0
    return math.comb(a + b, b) - (math.comb(a + b, b - 1) if b >= 1 else 0)


def lattice_strict(a: int, b: int) -> int:
    """(0,0)->(a,b), y < x except (0,0)."""
    if b < 0 or b >= a:
        return 0
    val = (a - b) * math.comb(a + b, b)
    assert val % (a + b) == 0
    return val // (a + b)


def lattice_shifted_strict(a: int, b: int, k: int) -> int:
    """(0,0)->(a,b) strictly below y = x + k (i.e. y < x + k, never touching y = x + k)."""
    if b >= a + k:
        return 0
    return math.comb(a + b, b) - (math.comb(a + b, b - k) if b >= k else 0)


def cantor_rank(perm: list[int]) -> tuple[int, list[int]]:
    n = len(perm)
    c = [sum(1 for x in perm[i + 1 :] if x < perm[i]) for i in range(n)]
    r0 = sum(c[i] * math.factorial(n - 1 - i) for i in range(n))
    return r0, c


def cantor_unrank(n: int, r0: int) -> list[int]:
    pool = list(range(1, n + 1))
    rem = r0
    res: list[int] = []
    for k in range(n - 1, -1, -1):
        f = math.factorial(k)
        q, rem = divmod(rem, f)
        res.append(pool.pop(q))
    return res


# ==============================================================================
# 25 Unlabeled Trees (n = 1..7) Specification with Hand-Tuned SVG Coordinates
# ==============================================================================
# Each item: (n, name, alkane_flag, edges, coords)
# Coords live inside viewBox="0 0 96 40" (safe box x in [8..88], y in [7..33]).

UNLABELED_TREES_25: list[dict[str, Any]] = [
    # n=1 (1)
    {
        "n": 1, "name": "K₁ 甲烷", "alkane": True,
        "edges": [],
        "coords": [(48, 20)],
    },
    # n=2 (1)
    {
        "n": 2, "name": "P₂ 乙烷", "alkane": True,
        "edges": [(0, 1)],
        "coords": [(28, 20), (68, 20)],
    },
    # n=3 (1)
    {
        "n": 3, "name": "P₃ 丙烷", "alkane": True,
        "edges": [(0, 1), (1, 2)],
        "coords": [(20, 20), (48, 20), (76, 20)],
    },
    # n=4 (2)
    {
        "n": 4, "name": "P₄ 正丁烷", "alkane": True,
        "edges": [(0, 1), (1, 2), (2, 3)],
        "coords": [(15, 20), (37, 20), (59, 20), (81, 20)],
    },
    {
        "n": 4, "name": "K₁,₃ 异丁烷", "alkane": True,
        "edges": [(0, 1), (0, 2), (0, 3)],
        "coords": [(48, 21), (48, 7), (26, 32), (70, 32)],
    },
    # n=5 (3)
    {
        "n": 5, "name": "P₅ 正戊烷", "alkane": True,
        "edges": [(0, 1), (1, 2), (2, 3), (3, 4)],
        "coords": [(12, 20), (30, 20), (48, 20), (66, 20), (84, 20)],
    },
    {
        "n": 5, "name": "异戊烷", "alkane": True,
        "edges": [(0, 1), (1, 2), (2, 3), (1, 4)],
        "coords": [(16, 26), (36, 24), (58, 24), (80, 24), (36, 9)],
    },
    {
        "n": 5, "name": "K₁,₄ 新戊烷", "alkane": True,
        "edges": [(0, 1), (0, 2), (0, 3), (0, 4)],
        "coords": [(48, 20), (26, 9), (70, 9), (26, 31), (70, 31)],
    },
    # n=6 (6)
    {
        "n": 6, "name": "P₆ 正己烷", "alkane": True,
        "edges": [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5)],
        "coords": [(10, 20), (25, 20), (40, 20), (56, 20), (71, 20), (86, 20)],
    },
    {
        "n": 6, "name": "2-甲基戊烷", "alkane": True,
        "edges": [(0, 1), (1, 2), (2, 3), (3, 4), (1, 5)],
        "coords": [(13, 27), (31, 27), (49, 27), (67, 27), (85, 27), (31, 10)],
    },
    {
        "n": 6, "name": "3-甲基戊烷", "alkane": True,
        "edges": [(0, 1), (1, 2), (2, 3), (3, 4), (2, 5)],
        "coords": [(13, 27), (31, 27), (49, 27), (67, 27), (85, 27), (49, 10)],
    },
    {
        "n": 6, "name": "2,3-二甲基丁烷", "alkane": True,
        "edges": [(0, 1), (1, 2), (2, 3), (1, 4), (2, 5)],
        "coords": [(16, 29), (37, 20), (59, 20), (80, 29), (16, 11), (80, 11)],
    },
    {
        "n": 6, "name": "2,2-二甲基丁烷", "alkane": True,
        "edges": [(0, 1), (1, 2), (2, 3), (1, 4), (1, 5)],
        "coords": [(14, 20), (36, 20), (60, 20), (83, 20), (36, 7), (36, 33)],
    },
    {
        "n": 6, "name": "K₁,₅ 五叉星", "alkane": False,
        "edges": [(0, 1), (0, 2), (0, 3), (0, 4), (0, 5)],
        "coords": [(48, 21), (48, 6), (25, 13), (71, 13), (31, 33), (65, 33)],
    },
    # n=7 (11: 9 alkanes + 2 non-alkanes)
    {
        "n": 7, "name": "P₇ 正庚烷", "alkane": True,
        "edges": [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6)],
        "coords": [(9, 20), (22, 20), (35, 20), (48, 20), (61, 20), (74, 20), (87, 20)],
    },
    {
        "n": 7, "name": "2-甲基己烷", "alkane": True,
        "edges": [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (1, 6)],
        "coords": [(10, 27), (25, 27), (40, 27), (56, 27), (71, 27), (86, 27), (25, 10)],
    },
    {
        "n": 7, "name": "3-甲基己烷", "alkane": True,
        "edges": [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (2, 6)],
        "coords": [(10, 27), (25, 27), (40, 27), (56, 27), (71, 27), (86, 27), (40, 10)],
    },
    {
        "n": 7, "name": "3-乙基戊烷", "alkane": True,
        "edges": [(0, 1), (1, 2), (2, 3), (3, 4), (2, 5), (5, 6)],
        "coords": [(12, 31), (30, 28), (48, 24), (66, 28), (84, 31), (48, 14), (48, 6)],
    },
    {
        "n": 7, "name": "2,3-二甲基戊烷", "alkane": True,
        "edges": [(0, 1), (1, 2), (2, 3), (3, 4), (1, 5), (2, 6)],
        "coords": [(12, 27), (30, 27), (48, 27), (66, 27), (84, 27), (30, 10), (48, 10)],
    },
    {
        "n": 7, "name": "2,4-二甲基戊烷", "alkane": True,
        "edges": [(0, 1), (1, 2), (2, 3), (3, 4), (1, 5), (3, 6)],
        "coords": [(12, 27), (30, 27), (48, 27), (66, 27), (84, 27), (30, 10), (66, 10)],
    },
    {
        "n": 7, "name": "2,2-二甲基戊烷", "alkane": True,
        "edges": [(0, 1), (1, 2), (2, 3), (3, 4), (1, 5), (1, 6)],
        "coords": [(12, 20), (30, 20), (48, 20), (66, 20), (84, 20), (30, 7), (30, 33)],
    },
    {
        "n": 7, "name": "3,3-二甲基戊烷", "alkane": True,
        "edges": [(0, 1), (1, 2), (2, 3), (3, 4), (2, 5), (2, 6)],
        "coords": [(12, 20), (30, 20), (48, 20), (66, 20), (84, 20), (48, 7), (48, 33)],
    },
    {
        "n": 7, "name": "2,2,3-三甲基丁烷", "alkane": True,
        "edges": [(0, 1), (1, 2), (2, 3), (1, 4), (1, 5), (2, 6)],
        "coords": [(12, 20), (34, 20), (60, 20), (84, 29), (34, 7), (34, 33), (84, 11)],
    },
    {
        "n": 7, "name": "五叉+长臂", "alkane": False,
        "edges": [(0, 1), (0, 2), (0, 3), (0, 4), (0, 5), (5, 6)],
        "coords": [(36, 20), (20, 9), (44, 7), (20, 31), (44, 33), (62, 20), (84, 20)],
    },
    {
        "n": 7, "name": "K₁,₆ 六叉星", "alkane": False,
        "edges": [(0, 1), (0, 2), (0, 3), (0, 4), (0, 5), (0, 6)],
        "coords": [(48, 20), (24, 10), (48, 6), (72, 10), (24, 30), (48, 34), (72, 30)],
    },
]


# ==============================================================================
# Exhaustive Mathematical Verification Suite
# ==============================================================================


def run_all_assertions() -> None:
    # 1. Page 16: Derangements, D_n(j), M(n,m), Twins
    for n in range(1, 8):
        bf_d = [0] * (n + 1)
        bf_m = [0] * (n + 1)
        for perm in itertools.permutations(range(n)):
            fixed = sum(1 for i, x in enumerate(perm) if x == i)
            bf_d[fixed] += 1
            for m in range(n + 1):
                if all(perm[i] != i for i in range(m)):
                    bf_m[m] += 1
        assert derangement(n) == bf_d[0]
        assert sum(derangement_hits(n, j) for j in range(n + 1)) == math.factorial(n)
        for j in range(n + 1):
            assert derangement_hits(n, j) == bf_d[j]
        for m in range(n + 1):
            assert partial_derangement(n, m) == bf_m[m]

    # Twins brute-force verification for all p in {1,2,3}, q in {0..5} with N = 2p + q <= 7
    for p in (1, 2, 3):
        for q in range(6):
            n = 2 * p + q
            if n <= 7:
                bf = 0
                for perm in itertools.permutations(range(n)):
                    ok = True
                    for pair_idx in range(p):
                        a, b = 2 * pair_idx, 2 * pair_idx + 1
                        if perm[a] in (a, b) or perm[b] in (a, b):
                            ok = False
                            break
                    if ok:
                        for i in range(2 * p, n):
                            if perm[i] == i:
                                ok = False
                                break
                    if ok:
                        bf += 1
                assert twins_count(p, q) == bf, f"Twins mismatch for p={p}, q={q}"

    # 2. Page 17: Adjacency 4 conventions (n <= 7 brute force)
    for n in range(1, 8):
        ld, lu, cd, cu = 0, 0, 0, 0
        for perm in itertools.permutations(range(n)):
            if all(perm[i + 1] != perm[i] + 1 for i in range(n - 1)):
                ld += 1
            if all(abs(perm[i + 1] - perm[i]) != 1 for i in range(n - 1)):
                lu += 1
            if perm[0] == 0:  # Fix 0 at top -> (n-1)! circular arrangements up to rotation
                if n == 1:
                    cd += 1
                    cu += 1
                else:
                    if all(perm[(i + 1) % n] != (perm[i] + 1) % n for i in range(n)):
                        cd += 1
                    if all(
                        perm[(i + 1) % n] != (perm[i] + 1) % n
                        and perm[i] != (perm[(i + 1) % n] + 1) % n
                        for i in range(n)
                    ):
                        cu += 1
        assert adj_line_directed(n) == ld, f"Q_{n}: {adj_line_directed(n)} != {ld}"
        assert adj_line_undirected(n) == lu, f"H_{n}: {adj_line_undirected(n)} != {lu}"
        assert adj_circle_directed(n) == cd, f"CD_{n}: {adj_circle_directed(n)} != {cd}"
        assert adj_circle_undirected(n) == cu, f"CU_{n}: {adj_circle_undirected(n)} != {cu}"

    # 3. Page 17: Menage 6 conventions + hit distribution h_t
    for n in range(2, 7):
        hits_bf = [0] * (n + 1)
        for perm in itertools.permutations(range(n)):
            # Husband i cannot sit in gap i or gap (i-1)%n
            h = sum(1 for i, seat in enumerate(perm) if seat == i or seat == (i - 1) % n)
            hits_bf[h] += 1
        assert menage_hits(n) == hits_bf
        assert sum(hits_bf) == math.factorial(n)
        assert menage_u(n) == hits_bf[0]

    # Non-alternating menage brute-force verification for n=2, 3, 4 (and n=5 circular)
    for n in (2, 3, 4):
        m_tot = 2 * n
        line_ok = 0
        circ_unnum_ok = 0
        for perm in itertools.permutations(range(m_tot)):
            # Couples are (2k, 2k+1), i.e., x // 2 == y // 2
            if all((perm[i] // 2) != (perm[i + 1] // 2) for i in range(m_tot - 1)):
                line_ok += 1
            if perm[0] == 0:
                if all((perm[i] // 2) != (perm[(i + 1) % m_tot] // 2) for i in range(m_tot)):
                    circ_unnum_ok += 1
        assert menage_nonalt_line(n) == line_ok
        assert menage_nonalt_circle_unnumbered(n) == circ_unnum_ok
        assert menage_nonalt_circle_numbered(n) == 2 * n * circ_unnum_ok

    # Brute-force n=5 circular non-alternating by fixing 0 at seat 0 (9! = 362880)
    # Use a fast recursive check for n=5 (only ~0.08s)
    used = [False] * 10
    used[0] = True

    def count_circ5(pos: int, prev: int) -> int:
        if pos == 10:
            return 0 if (prev // 2 == 0) else 1
        s = 0
        prev_c = prev // 2
        for x in range(1, 10):
            if not used[x] and (x // 2) != prev_c:
                used[x] = True
                s += count_circ5(pos + 1, x)
                used[x] = False
        return s

    assert menage_nonalt_circle_unnumbered(5) == count_circ5(1, 0)

    # 4. Page 18: Forbidden substrings IE vs brute force for all table patterns (n=5,6,7)
    for patterns in SUBSTR_TABLE_ROWS:
        pats = patterns["patterns"]
        min_n = len(set("".join(pats)))
        for n in (5, 6, 7):
            if n >= min_n:
                ie_val = substr_ie_count(n, pats)
                bf_val = substr_bruteforce(n, pats)
                assert ie_val == bf_val, f"Substr mismatch n={n}, pats={pats}: {ie_val} != {bf_val}"

    # 5. Page 19: All 25 unlabeled trees (n=1..7) & all 19 degree sequences (n=2..7)
    assert len(UNLABELED_TREES_25) == 25
    trees_by_n: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for t in UNLABELED_TREES_25:
        n = t["n"]
        edges = t["edges"]
        assert len(edges) == n - 1
        assert len(t["coords"]) == n
        # Connectivity check
        adj: dict[int, list[int]] = defaultdict(list)
        for u, v in edges:
            adj[u].append(v)
            adj[v].append(u)
        seen: set[int] = set()
        stack = [0]
        while stack:
            cur = stack.pop()
            if cur not in seen:
                seen.add(cur)
                stack.extend(adj[cur])
        assert len(seen) == n, f"Tree {t['name']} not connected!"
        deg_seq = tuple(sorted((len(adj[i]) for i in range(n)), reverse=True))
        aut = tree_aut_size(n, edges)
        assert math.factorial(n) % aut == 0
        t["deg_seq"] = deg_seq
        t["aut"] = aut
        t["labeled"] = math.factorial(n) // aut
        t["canon"] = tree_canonical_code(n, edges)
        trees_by_n[n].append(t)

    expected_unlabeled = {1: 1, 2: 1, 3: 1, 4: 2, 5: 3, 6: 6, 7: 11}
    for n, exp_cnt in expected_unlabeled.items():
        grp = trees_by_n[n]
        assert len(grp) == exp_cnt
        assert len({t["canon"] for t in grp}) == exp_cnt, f"Duplicate tree at n={n}"
        cayley = 1 if n == 1 else n ** (n - 2)
        assert sum(t["labeled"] for t in grp) == cayley

    # Cross-check degree sequences for n=2..7 + Prüfer enumeration for n=2..6
    for n in range(2, 8):
        parts = integer_partitions(n - 2)
        deg_seqs = [tuple(sorted([x + 1 for x in p] + [1] * (n - len(p)), reverse=True)) for p in parts]
        total_n = 0
        for ds in deg_seqs:
            fixed = math.factorial(n - 2)
            for d in ds:
                fixed //= math.factorial(d - 1)
            cnt_mult = Counter(ds)
            assign = math.factorial(n)
            for mult in cnt_mult.values():
                assign //= math.factorial(mult)
            tot = fixed * assign
            total_n += tot
            # Also match sum of labeled trees in UNLABELED_TREES_25 having this deg_seq!
            iso_sum = sum(t["labeled"] for t in trees_by_n[n] if t["deg_seq"] == ds)
            assert tot == iso_sum, f"Tree/degseq mismatch at n={n}, ds={ds}: {tot} != {iso_sum}"
        assert total_n == n ** (n - 2)

        if n <= 6:
            prufer_counts: Counter[tuple[int, ...]] = Counter()
            for seq in itertools.product(range(n), repeat=n - 2):
                deg = [1] * n
                for v in seq:
                    deg[v] += 1
                prufer_counts[tuple(sorted(deg, reverse=True))] += 1
            for ds in deg_seqs:
                fixed = math.factorial(n - 2)
                for d in ds:
                    fixed //= math.factorial(d - 1)
                assign = math.factorial(n)
                for mult in Counter(ds).values():
                    assign //= math.factorial(mult)
                assert prufer_counts[ds] == fixed * assign

    # 6. Page 20: Integer partitions (n=1..15) & Catalan
    for n in range(1, 16):
        all_p = integer_partitions(n)
        p_dist = [p for p in all_p if len(set(p)) == len(p)]
        p_odd = [p for p in all_p if all(x % 2 == 1 for x in p)]
        p_sc = [p for p in all_p if partition_conjugate(p) == p]
        p_odd_dist = [p for p in p_odd if len(set(p)) == len(p)]
        assert len(p_dist) == len(p_odd)
        assert len(p_sc) == len(p_odd_dist)
    assert len(generate_parentheses(3)) == catalan(3) == 5
    assert len(generate_parentheses(4)) == catalan(4) == 14

    # 7. Page 21: Lattice DP verification + Stirling/Bell/Surjections + 9p6e
    dp_w = [[0] * 10 for _ in range(10)]
    dp_w[0][0] = 1
    for x in range(10):
        for y in range(x + 1):
            if x > 0:
                dp_w[x][y] += dp_w[x - 1][y]
            if y > 0:
                dp_w[x][y] += dp_w[x][y - 1]
            assert lattice_weak(x, y) == dp_w[x][y]
    dp_s = [[0] * 10 for _ in range(10)]
    dp_s[1][0] = 1
    for x in range(1, 10):
        for y in range(x):
            if not (x == 1 and y == 0):
                if x - 1 > y:
                    dp_s[x][y] += dp_s[x - 1][y]
                if y > 0:
                    dp_s[x][y] += dp_s[x][y - 1]
            assert lattice_strict(x, y) == dp_s[x][y]
    for k in (1, 2, 3):
        dp_sh = [[0] * 10 for _ in range(10)]
        dp_sh[0][0] = 1
        for x in range(10):
            for y in range(10):
                if y >= x + k:
                    continue
                if x == 0 and y == 0:
                    continue
                if x > 0:
                    dp_sh[x][y] += dp_sh[x - 1][y]
                if y > 0:
                    dp_sh[x][y] += dp_sh[x][y - 1]
                assert lattice_shifted_strict(x, y, k) == dp_sh[x][y]
    assert math.factorial(9 + 6 - 1) // math.factorial(6 - 1) == 726_485_760
    assert math.factorial(9) * math.comb(8, 5) == 20_321_280

    # 8. Page 22: Cantor, 4 permutation algorithms (n=3), digits < 10^k, mod m sums
    r0, cvec = cantor_rank([8, 3, 9, 6, 4, 7, 5, 2, 1])
    assert cvec == [7, 2, 6, 4, 2, 3, 2, 1, 0]
    assert r0 == 297_191
    assert cantor_unrank(9, r0) == [8, 3, 9, 6, 4, 7, 5, 2, 1]

    for k in (2, 3, 4, 5):
        tot = 10 ** k - 1
        has1 = 10 ** k - 9 ** k
        has0 = tot - (9 ** (k + 1) - 9) // 8
        bf1 = sum(1 for x in range(1, 10 ** k) if "1" in str(x))
        bf0 = sum(1 for x in range(1, 10 ** k) if "0" in str(x))
        assert has1 == bf1 and has0 == bf0
        for r in (1, 2, 3):
            if r <= k:
                exact_r = math.comb(k, r) * (9 ** (k - r))
                bfr = sum(1 for x in range(1, 10 ** k) if str(x).count("1") == r)
                assert exact_r == bfr

    # Residual mod 3 on [1, 300] pick 3 distinct
    q300 = 100
    ans300 = 3 * math.comb(q300, 3) + q300 ** 3
    assert ans300 == 1_485_100
    # Brute-force check mod 3, 4, 5 on small N=12, 15
    for m, n_small in ((3, 12), (4, 12), (5, 15)):
        q = n_small // m
        bf_mod = sum(1 for comb in itertools.combinations(range(1, n_small + 1), 3) if sum(comb) % m == 0)
        if m == 3:
            form_val = 3 * math.comb(q, 3) + q ** 3
        elif m == 4:
            # Multisets of 3 residues mod 4 summing to 0 mod 4:
            # {0,0,0}: C(q,3); {0,2,2}: q*C(q,2); {1,1,2}: C(q,2)*q; {3,3,2}: C(q,2)*q; {0,1,3}: q^3
            form_val = math.comb(q, 3) + 3 * q * math.comb(q, 2) + q ** 3
        else:
            # m=5, k=3: {0,0,0}: C(q,3)
            # {0,1,4}, {0,2,3}: 2*q^3
            # {1,1,3}, {2,2,1}, {3,3,4}, {4,4,2}: 4*q*C(q,2)
            form_val = math.comb(q, 3) + 4 * q * math.comb(q, 2) + 2 * (q ** 3)
        assert bf_mod == form_val


# ==============================================================================
# Page 16: Derangements D_n(j), Partial Derangements M(n,m), Twins
# ==============================================================================


def build_p16_derange() -> dict[str, Any]:
    # Table 1: D_0..D_10 & n!D_n
    t1_rows = []
    for n in range(0, 11):
        fn = math.factorial(n)
        dn = derangement(n)
        two_round = fn * dn
        hi = ' class="num-hi"' if n in (4, 5, 6, 7) else ""
        t1_rows.append(
            f'<tr><td class="row-head">{n}</td>'
            f'<td class="right">{fmt(fn)}</td>'
            f'<td class="right"{hi}>{fmt(dn)}</td>'
            f'<td class="right">{fmt(two_round)}</td></tr>'
        )

    # Table 4: Twins p=1,2,3 x q=0..5
    t4_rows = []
    for q in range(6):
        cells = [f'<td class="row-head">q={q}</td>']
        for p in (1, 2, 3):
            tot_n = 2 * p + q
            val = twins_count(p, q)
            cells.append(
                f'<td class="right"><span style="color:#64748b;font-size:6.2pt;">N={tot_n}:</span> '
                f'<strong>{fmt(val)}</strong></td>'
            )
        t4_rows.append("<tr>" + "".join(cells) + "</tr>")

    # Table 2: D_n(j) for n=1..9, j=0..9
    t2_rows = []
    for n in range(1, 10):
        cells = [f'<td class="row-head">{n}</td>']
        for j in range(10):
            if j <= n:
                v = derangement_hits(n, j)
                cls = ' class="num-hi"' if j == 0 else ""
                cells.append(f"<td{cls}>{fmt(v)}</td>")
            else:
                cells.append('<td style="color:#cbd5e1;">—</td>')
        cells.append(f'<td class="right row-head">{fmt(math.factorial(n))}</td>')
        t2_rows.append("<tr>" + "".join(cells) + "</tr>")

    # Table 3: M(n,m) for n=1..9, m=0..n
    t3_rows = []
    for n in range(1, 10):
        cells = [f'<td class="row-head">{n}</td>']
        for m in range(10):
            if m <= n:
                v = partial_derangement(n, m)
                cls = ' class="num-hi"' if m == n else ""
                cells.append(f"<td{cls}>{fmt(v)}</td>")
            else:
                cells.append('<td style="color:#cbd5e1;">—</td>')
        t3_rows.append("<tr>" + "".join(cells) + "</tr>")

    body_html = f"""
<div class="formula-strip">
  <div class="formula-row">
    <span><strong>完全错排：</strong>$D_n = n!\\sum_{{k=0}}^n \\frac{{(-1)^k}}{{k!}} = n!\\left(1 - 1 + \\frac{{1}}{{2!}} - \\frac{{1}}{{3!}} + \\cdots + \\frac{{(-1)^n}}{{n!}}\\right)$；递推 $D_n=(n-1)(D_{{n-1}}+D_{{n-2}})=nD_{{n-1}}+(-1)^n$</span>
  </div>
  <div class="formula-row">
    <span><strong>恰 $j$ 人归位：</strong>$D_n(j)=\\binom{{n}}{{j}}D_{{n-j}}$</span>
    <span><strong>仅 $m$ 人禁归位：</strong>$M(n,m)=\\sum_{{k=0}}^m(-1)^k\\binom{{m}}{{k}}(n-k)!=n!-\\binom{{m}}{{1}}(n-1)!+\\binom{{m}}{{2}}(n-2)!-\\cdots+(-1)^m(n-m)!$</span>
  </div>
</div>

<div class="grid-2-uneven" style="gap:2mm;">
  <div class="panel">
    <div class="panel-head">
      <span class="panel-title">表 1 · 完全错排 $D_0\\text{{–}}D_{{10}}$ 与两轮重分 $n!D_n$</span>
      <span class="panel-note">$D_n/n! \\to e^{{-1}}\\approx 0.3679$</span>
    </div>
    <div class="panel-body" style="padding:1.2mm 1.6mm;">
      <table class="data-tbl">
        <thead>
          <tr><th style="width:9%;">$n$</th><th class="right" style="width:24%;">$n!$</th><th class="right" style="width:24%;">$D_n$</th><th class="right" style="width:43%;">两轮不同 $n!\\cdot D_n$</th></tr>
        </thead>
        <tbody>{"".join(t1_rows)}</tbody>
      </table>
    </div>
  </div>

  <div class="panel" style="justify-content:space-between;">
    <div class="panel-head">
      <span class="panel-title">表 4 · 多对双胞胎禁互领（$p$ 对 + $q$ 普通）</span>
      <span class="panel-note">式(6.4)</span>
    </div>
    <div class="panel-body" style="padding:1.2mm 1.6mm; display:flex; flex-direction:column; gap:1.6mm; flex:1; justify-content:space-between;">
      <div style="font-size:7.4pt; color:#1e3a8a; background:#eff6ff; padding:1.2mm 1.6mm; border-radius:1.2mm; border:0.5pt solid #bfdbfe;">
        禁格棋盘 $= p$ 块 $2\\times 2$ + $q$ 块 $1\\times 1$（$N=2p+q$）：<br/>
        $R(C,x)=(1+4x+2x^2)^p(1+x)^q=\\sum_{{k=0}}^N r_k x^k = 1+r_1x+r_2x^2+\\cdots$<br/>
        $N_0=\\sum_{{k=0}}^N(-1)^k r_k(N-k)!=N!-r_1(N-1)!+r_2(N-2)!-\\cdots$
      </div>
      <table class="data-tbl">
        <thead>
          <tr>
            <th style="width:13%;">$q\\backslash p$</th>
            <th class="right" style="width:29%;">$p=1$</th>
            <th class="right" style="width:29%;">$p=2$</th>
            <th class="right" style="width:29%;">$p=3$</th>
          </tr>
        </thead>
        <tbody>{"".join(t4_rows)}</tbody>
      </table>
      <div class="callout" style="padding:1.1mm 1.6mm; font-size:7.2pt;">
        <strong>速验技巧：</strong>$p=1,q\\le 1$ 必为 $0$（双胞胎无人可换）；$p=1,q=2\\Rightarrow N=4$ 得 $4$（双胞胎互换普通人 $2\\times 2$）；$p=2,q=0$（两对互换）得 $2!\\times 2!=4$！
      </div>
    </div>
  </div>
</div>

<div class="panel">
  <div class="panel-head">
    <span class="panel-title">表 2 · 恰好 $j$ 人归位分布矩阵 $D_n(j)=\\binom{{n}}{{j}}D_{{n-j}}$（$n=1\\text{{–}}9,\; j=0\\text{{–}}9$）</span>
    <span class="panel-note">首列 $j=0$ 即 $D_n$；次对角线 $j=n-1$ 恒为 $0$</span>
  </div>
  <div class="panel-body" style="padding:1.2mm 1.6mm;">
    <table class="data-tbl">
      <thead>
        <tr>
          <th style="width:5%;">$n\\backslash j$</th>
          <th>$0$</th><th>$1$</th><th>$2$</th><th>$3$</th><th>$4$</th><th>$5$</th><th>$6$</th><th>$7$</th><th>$8$</th><th>$9$</th>
          <th class="right" style="width:11%;">行和 $=n!$</th>
        </tr>
      </thead>
      <tbody>{"".join(t2_rows)}</tbody>
    </table>
  </div>
</div>

<div class="panel">
  <div class="panel-head">
    <span class="panel-title">表 3 · 仅 $m$ 人禁归位矩阵 $M(n,m)=\\sum_{{k=0}}^m(-1)^k\\binom{{m}}{{k}}(n-k)!$（$n=1\\text{{–}}9$）</span>
    <span class="panel-note">$m=0\\to n!$；$m=n\\to D_n$；$m=n-1\\to Q_n$</span>
  </div>
  <div class="panel-body" style="padding:1.2mm 1.6mm;">
    <table class="data-tbl">
      <thead>
        <tr>
          <th style="width:6%;">$n\\backslash m$</th>
          <th>$m=0$</th><th>$m=1$</th><th>$m=2$</th><th>$m=3$</th><th>$m=4$</th><th>$m=5$</th><th>$m=6$</th><th>$m=7$</th><th>$m=8$</th><th>$m=9$</th>
        </tr>
      </thead>
      <tbody>{"".join(t3_rows)}</tbody>
    </table>
  </div>
</div>

<div class="callout gold" style="padding:1.2mm 2mm; font-size:7.4pt;">
  <strong>三大考场秒杀桥接：</strong>① 「至少 $r$ 人归位」直接把表 2 该行 $j=r\\dots n$ 相加（或 $n!-\\sum_{{j\\lt r}} D_n(j)$）；② 「$n$ 封信仅前 $m$ 封禁归位，其余随意」直查表 3 $M(n,m)$，且次对角线 $M(n,n-1)=Q_n=D_n+D_{{n-1}}$；③ 递推验算 $M(n,m)=M(n,m-1)-M(n-1,m-1)$（删一禁格分支）。
</div>
"""
    return {
        "page_num": 16,
        "id": "p2-derange",
        "part": "part-2",
        "title": "错排分布 Dₙ(j) · 部分禁位 · 双胞胎",
        "toc_title": "错排完整分布 Dₙ(j) + 部分禁位 M(n,m) + 双胞胎",
        "toc_short": "D₀–D₁₀ / n!Dₙ / 矩阵 n≤9 / 2×2+1×1 分块",
        "subtitle": "完全错排 · 恰 j 归位 · m 人禁位 · p 对双胞胎",
        "body_html": body_html,
    }


# ==============================================================================
# Page 17: Adjacency 4 Conventions + Menage 6 Conventions + Menage Hits h_t
# ==============================================================================


def build_p17_menage() -> dict[str, Any]:
    # Table 1: Adjacency 4 conventions n=1..10
    adj_rows = []
    for n in range(1, 11):
        ld = adj_line_directed(n)
        lu = adj_line_undirected(n)
        cd = adj_circle_directed(n)
        cu = adj_circle_undirected(n)
        adj_rows.append(
            f'<tr><td class="row-head">{n}</td>'
            f'<td class="right num-hi">{fmt(ld)}</td>'
            f'<td class="right">{fmt(lu)}</td>'
            f'<td class="right">{fmt(cd)}</td>'
            f'<td class="right">{fmt(cu)}</td></tr>'
        )

    # Table 2: Menage 6 conventions n=2..9
    men_rows = []
    for n in range(2, 10):
        un = menage_u(n)
        alt_u = math.factorial(n - 1) * un
        alt_n = 2 * math.factorial(n) * un
        na_cu = menage_nonalt_circle_unnumbered(n)
        na_cn = menage_nonalt_circle_numbered(n)
        na_ln = menage_nonalt_line(n)
        hi_tr = ' style="background:#eff6ff;"' if n in (3, 4, 5) else ""
        men_rows.append(
            f'<tr{hi_tr}><td class="row-head">{n}</td>'
            f'<td class="right num-hi">{fmt(un)}</td>'
            f'<td class="right"><strong>{fmt(alt_u)}</strong></td>'
            f'<td class="right">{fmt(alt_n)}</td>'
            f'<td class="right">{fmt(na_cu)}</td>'
            f'<td class="right">{fmt(na_cn)}</td>'
            f'<td class="right">{fmt(na_ln)}</td></tr>'
        )

    # Table 3: Menage hit distribution h_t for n=3,4,5,6
    hit_rows = []
    for n in (3, 4, 5, 6):
        rc = menage_rook_coeffs(n)
        ht = menage_hits(n)
        rc_str = "(" + ",".join(str(x) for x in rc) + ")"
        cells = [
            f'<td class="row-head">$n={n}$</td>',
            f'<td class="mono" style="font-size:6.6pt;">{rc_str}</td>',
        ]
        for t in range(7):
            if t <= n:
                cls = ' class="num-hi"' if t == 0 else ""
                cells.append(f"<td{cls}>{fmt(ht[t])}</td>")
            else:
                cells.append('<td style="color:#cbd5e1;">—</td>')
        cells.append(f'<td class="right row-head">{fmt(math.factorial(n))}</td>')
        hit_rows.append("<tr>" + "".join(cells) + "</tr>")

    body_html = f"""
<div class="formula-strip">
  <div class="formula-row">
    <span><strong>① 直线有向禁 $i\\to i+1$：</strong>$Q_n=\\sum_{{k=0}}^{{n-1}}(-1)^k\\binom{{n-1}}{{k}}(n-k)!=n!-\\binom{{n-1}}{{1}}(n-1)!+\\binom{{n-1}}{{2}}(n-2)!-\\cdots=D_n+D_{{n-1}}$</span>
  </div>
  <div class="formula-row">
    <span><strong>② 直线无向（Hertzsprung，含翻转 $2^c$）：</strong>$H_n=n!+\\sum_{{k=1}}^{{n-1}}(-1)^k(n-k)!\\sum_{{c=1}}^{{k}} 2^c\\binom{{k-1}}{{c-1}}\\binom{{n-k}}{{c}}$（$k$ 边成 $c$ 条链，每链可正反 2 向）</span>
  </div>
  <div class="formula-row">
    <span><strong>③ 夫妻围坐 $U_n$：</strong>$r_k=\\frac{{2n}}{{k}}\\binom{{2n-k-1}}{{k-1}}\\Rightarrow U_n=\\sum_{{k=0}}^n(-1)^k r_k(n-k)!=n!-r_1(n-1)!+r_2(n-2)!-\\cdots+(-1)^n r_n\\cdot 0!$</span>
  </div>
</div>

<div class="panel">
  <div class="panel-head">
    <span class="panel-title">表 1 · 相邻禁位 $n=1\\text{{–}}10$ 四口径精确对照（$n\\le 7$ 全排列暴力验算）</span>
    <span class="panel-note">圆桌两列含 $n\\to 1$ 闭环边，仅去旋转；若再去翻转则④再 $\\div 2$</span>
  </div>
  <div class="panel-body" style="padding:1.2mm 1.5mm;">
    <table class="data-tbl">
      <thead>
        <tr>
          <th style="width:7%;">$n$</th>
          <th class="right" style="width:23%;">① 直线有向 $Q_n$<br><span style="font-weight:500;font-size:6.5pt;">禁 $i$ 后紧跟 $i+1$</span></th>
          <th class="right" style="width:24%;">② 直线无向 $H_n$（Hertzsprung）<br><span style="font-weight:500;font-size:6.5pt;">禁 $|p_k-p_{{k+1}}|=1$（含 $2^c$）</span></th>
          <th class="right" style="width:23%;">③ 无编号圆桌有向<br><span style="font-weight:500;font-size:6.5pt;">禁顺时针 $n$ 边（含 $n\\to 1$）</span></th>
          <th class="right" style="width:23%;">④ 无编号圆桌无向<br><span style="font-weight:500;font-size:6.5pt;">禁两侧旧邻（仅去旋转）</span></th>
        </tr>
      </thead>
      <tbody>{"".join(adj_rows)}</tbody>
    </table>
  </div>
</div>

<div class="panel">
  <div class="panel-head">
    <span class="panel-title">表 2 · 夫妻围坐 Ménage $n=2\\text{{–}}9$ 六口径全景对照表</span>
    <span class="panel-note">非交替圆桌 $=\\sum_{{k=0}}^n(-1)^k\\binom{{n}}{{k}}2^k(2n-k-1)!$；直线末项 $(2n-k)!$</span>
  </div>
  <div class="panel-body" style="padding:1.2mm 1.4mm;">
    <table class="data-tbl sm">
      <thead>
        <tr>
          <th style="width:4%;">$n$</th>
          <th class="right" style="width:9%;">基础 $U_n$<br><span style="font-weight:500;">定女放男</span></th>
          <th class="right" style="width:15%;">交替·无编号圆桌<br><span style="font-weight:500;">$(n-1)!\\,U_n$</span></th>
          <th class="right" style="width:16%;">交替·编号圆桌<br><span style="font-weight:500;">$2\\cdot n!\\,U_n$</span></th>
          <th class="right" style="width:18%;">非交替·无编号圆桌<br><span style="font-weight:500;">捆绑容斥去旋转</span></th>
          <th class="right" style="width:19%;">非交替·编号圆桌<br><span style="font-weight:500;">$2n\\times$ 左列</span></th>
          <th class="right" style="width:19%;">非交替·直线排列<br><span style="font-weight:500;">$2n$ 人排一排</span></th>
        </tr>
      </thead>
      <tbody>{"".join(men_rows)}</tbody>
    </table>
  </div>
</div>

<div class="panel">
  <div class="panel-head">
    <span class="panel-title">表 3 · 夫妻围坐完整命中分布 $h_t$（固定女士后放男士，$n=3\\text{{–}}6$）</span>
    <span class="panel-note">$h_t = \\sum_{{k=t}}^n (-1)^{{k-t}}\\binom{{k}}{{t}} r_k (n-k)! = r_t(n-t)! - \\binom{{t+1}}{{t}}r_{{t+1}}(n-t-1)! + \\cdots$</span>
  </div>
  <div class="panel-body" style="padding:1.2mm 1.5mm;">
    <table class="data-tbl">
      <thead>
        <tr>
          <th style="width:8%;">阶数</th>
          <th style="width:24%;">环棋盘 $R(C_{{2n}},x)$ 系数</th>
          <th>$h_0=U_n$</th><th>$h_1$</th><th>$h_2$</th><th>$h_3$</th><th>$h_4$</th><th>$h_5$</th><th>$h_6$</th>
          <th class="right" style="width:10%;">和 $=n!$</th>
        </tr>
      </thead>
      <tbody>{"".join(hit_rows)}</tbody>
    </table>
  </div>
</div>

<div class="callout warn" style="padding:1.2mm 2mm; font-size:7.4pt;">
  <strong>表 3 考场换算口诀（千万别忘乘女士系数！）：</strong>表 3 给出的是「固定女士后」恰有 $t$ 对夫妻相邻的男士放法 $h_t$；若题目问<strong>男女交替·无编号圆桌</strong>恰 $t$ 对相邻，须乘 <strong>$(n-1)!$</strong>（如 $n=4$ 恰 1 对相邻 $=3!\\times 8=48$）；若问<strong>男女交替·编号圆桌</strong>恰 $t$ 对相邻，须乘 <strong>$2n!$</strong>（如 $n=4$ 恰 1 对 $=48\\times 8=384$）！若只禁「夫在妻顺时针单侧」，退化为错排 $D_n$。
</div>
"""
    return {
        "page_num": 17,
        "id": "p2-menage",
        "part": "part-2",
        "title": "相邻禁位四口径 · 夫妻围坐六口径与 hₜ",
        "toc_title": "相邻禁位四口径 Qₙ/Hertzsprung + 夫妻围坐六口径 + hₜ",
        "toc_short": "直线/圆桌有向无向 / U₂–U₉ 六口径 / n=3–6 命中",
        "subtitle": "Qₙ 与 Hertzsprung 2ᶜ · Ménage Uₙ · 恰 t 对相邻",
        "body_html": body_html,
    }


# ==============================================================================
# Page 18: Forbidden Contiguous Substrings (PPT 3 Ex 6.2) Topologies + Exact Table
# ==============================================================================

SUBSTR_TABLE_ROWS: list[dict[str, Any]] = [
    {"len_tag": "(2,2)", "topo": "独立 / 头尾单字链", "ex": "ab,cd / ab,bc", "patterns": ["ab", "bc"], "ie": "$n!-2(n-1)!+(n-2)!$"},
    {"len_tag": "(2,2)", "topo": "分叉 / 互逆环（归零）", "ex": "ab,ac / ab,ba", "patterns": ["ab", "ac"], "ie": "$n!-2(n-1)!+0$"},
    {"len_tag": "(2,3)", "topo": "独立 / 头尾单字链", "ex": "ab,cde / ab,bcd", "patterns": ["ab", "bcd"], "ie": "$n!-(n-1)!-(n-2)!+(n-3)!$"},
    {"len_tag": "(2,3)", "topo": "包含冗余（$v=2$）", "ex": "ab,abc", "patterns": ["ab", "abc"], "ie": "$n!-(n-1)!$（长串冗余）"},
    {"len_tag": "(2,3)", "topo": "同字分叉 / 环（归零）", "ex": "ab,acd / ab,bca", "patterns": ["ab", "acd"], "ie": "$n!-(n-1)!-(n-2)!+0$"},
    {"len_tag": "(3,3)", "topo": "独立 / 头尾单字链", "ex": "abc,def / abc,cde", "patterns": ["abc", "cde"], "ie": "$n!-2(n-2)!+(n-4)!$"},
    {"len_tag": "(3,3)", "topo": "2 字重叠拼链（$v=2$）", "ex": "abc,bcd", "patterns": ["abc", "bcd"], "ie": "$n!-2(n-2)!+(n-3)!$"},
    {"len_tag": "(3,3)", "topo": "同字分叉 / 环（归零）", "ex": "abc,ade / abc,cda", "patterns": ["abc", "ade"], "ie": "$n!-2(n-2)!+0$"},
    {"len_tag": "(2,2,2)", "topo": "T1/T2/T3 独立或串链", "ex": "ab,bc,cd（4字）", "patterns": ["ab", "bc", "cd"], "ie": "$n!-3(n-1)!+3(n-2)!-(n-3)!$"},
    {"len_tag": "(2,2,2)", "topo": "T7 三角成环（仅三交0）", "ex": "ab,bc,ca", "patterns": ["ab", "bc", "ca"], "ie": "$n!-3(n-1)!+3(n-2)!-0$"},
    {"len_tag": "(2,2,2)", "topo": "T5 一对叉 + 一独立", "ex": "ab,ac,de", "patterns": ["ab", "ac", "de"], "ie": "$n!-3(n-1)!+2(n-2)!-0$"},
    {"len_tag": "(2,2,2)", "topo": "T6 三叉全冲突", "ex": "ab,ac,ad", "patterns": ["ab", "ac", "ad"], "ie": "$n!-3(n-1)!+0-0$"},
    {"len_tag": "(2,2,3)", "topo": "T3 三串链（$5$字）", "ex": "ab,bc,cde", "patterns": ["ab", "bc", "cde"], "ie": "$n!-2(n-1)!+2(n-3)!-(n-4)!$"},
    {"len_tag": "(2,2,3)", "topo": "T5 叉(2,2) + 独立(3)", "ex": "ab,ac,def（$n\\ge 6$）", "patterns": ["ab", "ac", "def"], "ie": "$n!-2(n-1)!-(n-2)!+2(n-3)!-0$"},
    {"len_tag": "(2,3,3)", "topo": "T3 三串链（$6$字）", "ex": "ab,bcd,def（$n\\ge 6$）", "patterns": ["ab", "bcd", "def"], "ie": "$n!-(n-1)!-2(n-2)!+2(n-3)!+(n-4)!-(n-5)!$"},
    {"len_tag": "(2,3,3)", "topo": "T4 重叠(3,3) + 独(2)", "ex": "abc,bcd,ef（$n\\ge 6$）", "patterns": ["abc", "bcd", "ef"], "ie": "$n!-(n-1)!-2(n-2)!+3(n-3)!-(n-4)!$"},
]


def _svg_node(x: float, y: float, label: str, fill: str = "#1d4ed8", stroke: str = "#1e3a8a") -> str:
    return (
        f'<circle cx="{x}" cy="{y}" r="7.2" fill="{fill}" stroke="{stroke}" stroke-width="1"/>'
        f'<text x="{x}" y="{y + 2.6}" text-anchor="middle" font-size="7.6" font-weight="800" fill="#ffffff">{label}</text>'
    )


def _svg_arrow(x1: float, y1: float, x2: float, y2: float, color: str = "#1e3a8a", mid_pad: float = 8.2) -> str:
    dx, dy = x2 - x1, y2 - y1
    dist = math.hypot(dx, dy)
    if dist < 1e-6:
        return ""
    ux, uy = dx / dist, dy / dist
    sx, sy = x1 + ux * mid_pad, y1 + uy * mid_pad
    ex, ey = x2 - ux * (mid_pad + 1.5), y2 - uy * (mid_pad + 1.5)
    # Arrowhead triangle
    px, py = -uy, ux
    tip_x, tip_y = x2 - ux * mid_pad, y2 - uy * mid_pad
    b1x, b1y = tip_x - ux * 4.5 + px * 2.5, tip_y - uy * 4.5 + py * 2.5
    b2x, b2y = tip_x - ux * 4.5 - px * 2.5, tip_y - uy * 4.5 - py * 2.5
    return (
        f'<line x1="{sx:.1f}" y1="{sy:.1f}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{color}" stroke-width="1.6"/>'
        f'<polygon points="{tip_x:.1f},{tip_y:.1f} {b1x:.1f},{b1y:.1f} {b2x:.1f},{b2y:.1f}" fill="{color}"/>'
    )


def _build_p18_top_svgs() -> str:
    # 5 topologies for 2 patterns (viewBox 0 0 116 40)
    c1 = (
        '<svg viewBox="0 0 116 40" width="100%" height="36">'
        + _svg_arrow(14, 20, 44, 20, "#1d4ed8")
        + _svg_arrow(72, 20, 102, 20, "#0e7490")
        + _svg_node(14, 20, "a", "#1d4ed8")
        + _svg_node(44, 20, "b", "#1d4ed8")
        + '<line x1="58" y1="7" x2="58" y2="33" stroke="#cbd5e1" stroke-dasharray="2 2"/>'
        + _svg_node(72, 20, "c", "#0e7490", "#155e75")
        + _svg_node(102, 20, "d", "#0e7490", "#155e75")
        + "</svg>"
    )
    c2 = (
        '<svg viewBox="0 0 116 40" width="100%" height="36">'
        + _svg_arrow(22, 20, 58, 20, "#1d4ed8")
        + _svg_arrow(58, 20, 94, 20, "#0e7490")
        + _svg_node(22, 20, "a", "#1d4ed8")
        + _svg_node(58, 20, "b", "#d97706", "#92400e")
        + _svg_node(94, 20, "c", "#0e7490", "#155e75")
        + "</svg>"
    )
    c3 = (
        '<svg viewBox="0 0 116 40" width="100%" height="36">'
        + '<rect x="36" y="7" width="44" height="26" rx="5" fill="#fef3c7" stroke="#f59e0b" stroke-width="0.9" stroke-dasharray="2 1.5"/>'
        + _svg_arrow(14, 20, 44, 20, "#1d4ed8")
        + _svg_arrow(44, 20, 72, 20, "#d97706")
        + _svg_arrow(72, 20, 102, 20, "#0e7490")
        + _svg_node(14, 20, "a", "#1d4ed8")
        + _svg_node(44, 20, "b", "#d97706", "#92400e")
        + _svg_node(72, 20, "c", "#d97706", "#92400e")
        + _svg_node(102, 20, "d", "#0e7490", "#155e75")
        + "</svg>"
    )
    c4 = (
        '<svg viewBox="0 0 116 40" width="100%" height="36">'
        + _svg_arrow(26, 20, 68, 10, "#be123c")
        + _svg_arrow(26, 20, 68, 30, "#be123c")
        + _svg_node(26, 20, "a", "#be123c", "#881337")
        + _svg_node(68, 10, "b", "#1d4ed8")
        + _svg_node(68, 30, "c", "#0e7490", "#155e75")
        + '<text x="98" y="23" text-anchor="middle" font-size="9.5" font-weight="900" fill="#be123c">×0</text>'
        + "</svg>"
    )
    c5 = (
        '<svg viewBox="0 0 116 40" width="100%" height="36">'
        + '<path d="M 30 14 Q 52 3 74 14" fill="none" stroke="#be123c" stroke-width="1.6"/>'
        + '<polygon points="75,14 69,10 71,16" fill="#be123c"/>'
        + '<path d="M 74 26 Q 52 37 30 26" fill="none" stroke="#be123c" stroke-width="1.6"/>'
        + '<polygon points="29,26 35,30 33,24" fill="#be123c"/>'
        + _svg_node(26, 20, "a", "#be123c", "#881337")
        + _svg_node(78, 20, "b", "#be123c", "#881337")
        + '<text x="103" y="23" text-anchor="middle" font-size="9.5" font-weight="900" fill="#be123c">×0</text>'
        + "</svg>"
    )
    cards = [
        ("① 独立无交集", c1, "$|E|=a+b-2$<br/>$N=(n-a-b+2)!$"),
        ("② 头尾单字链 ($v=1$)", c2, "$|E|=a+b-2$（同左！）<br/>$N=(n-a-b+2)!$"),
        ("③ 多字重叠 ($v\\ge 2$)", c3, "$|E|=a+b-v-1$<br/>$N=(n-a-b+v+1)!$"),
        ("④ 同字分叉/汇入", c4, "出度或入度 $\\ge 2$<br/><strong>交集归零 $N=0$</strong>"),
        ("⑤ 首尾成有向环", c5, "出现闭环 $a\\to\\cdots\\to a$<br/><strong>交集归零 $N=0$</strong>"),
    ]
    return "".join(
        f'<div class="topo-card"><div class="topo-title">{t}</div>{svg}<div class="topo-formula">{fm}</div></div>'
        for t, svg, fm in cards
    )


def _build_p18_mid_svgs() -> str:
    # 8 typical 3-pattern topologies (viewBox 0 0 132 38)
    s1 = (
        '<svg viewBox="0 0 132 38" width="100%" height="32">'
        + _svg_arrow(12, 19, 36, 19) + _svg_node(12, 19, "a") + _svg_node(36, 19, "b")
        + _svg_arrow(54, 19, 78, 19, "#0e7490") + _svg_node(54, 19, "c", "#0e7490") + _svg_node(78, 19, "d", "#0e7490")
        + _svg_arrow(96, 19, 120, 19, "#15803d") + _svg_node(96, 19, "e", "#15803d") + _svg_node(120, 19, "f", "#15803d")
        + "</svg>"
    )
    s2 = (
        '<svg viewBox="0 0 132 38" width="100%" height="32">'
        + _svg_arrow(14, 19, 40, 19) + _svg_arrow(40, 19, 66, 19, "#0e7490")
        + _svg_node(14, 19, "a") + _svg_node(40, 19, "b", "#d97706") + _svg_node(66, 19, "c", "#0e7490")
        + '<line x1="81" y1="6" x2="81" y2="32" stroke="#cbd5e1" stroke-dasharray="2 2"/>'
        + _svg_arrow(94, 19, 120, 19, "#15803d") + _svg_node(94, 19, "d", "#15803d") + _svg_node(120, 19, "e", "#15803d")
        + "</svg>"
    )
    s3 = (
        '<svg viewBox="0 0 132 38" width="100%" height="32">'
        + _svg_arrow(16, 19, 48, 19) + _svg_arrow(48, 19, 80, 19, "#0e7490") + _svg_arrow(80, 19, 112, 19, "#15803d")
        + _svg_node(16, 19, "a") + _svg_node(48, 19, "b", "#d97706") + _svg_node(80, 19, "c", "#d97706") + _svg_node(112, 19, "d", "#15803d")
        + "</svg>"
    )
    s4 = (
        '<svg viewBox="0 0 132 38" width="100%" height="32">'
        + '<rect x="27" y="7" width="38" height="24" rx="4" fill="#fef3c7" stroke="#f59e0b" stroke-width="0.8"/>'
        + _svg_arrow(12, 19, 34, 19) + _svg_arrow(34, 19, 58, 19, "#d97706") + _svg_arrow(58, 19, 80, 19, "#0e7490")
        + _svg_node(12, 19, "a") + _svg_node(34, 19, "b", "#d97706") + _svg_node(58, 19, "c", "#d97706") + _svg_node(80, 19, "d", "#0e7490")
        + _svg_arrow(98, 19, 120, 19, "#15803d") + _svg_node(98, 19, "e", "#15803d") + _svg_node(120, 19, "f", "#15803d")
        + "</svg>"
    )
    s5 = (
        '<svg viewBox="0 0 132 38" width="100%" height="32">'
        + _svg_arrow(20, 19, 54, 10, "#be123c") + _svg_arrow(20, 19, 54, 28, "#be123c")
        + _svg_node(20, 19, "a", "#be123c") + _svg_node(54, 10, "b") + _svg_node(54, 28, "c", "#0e7490")
        + '<line x1="72" y1="6" x2="72" y2="32" stroke="#cbd5e1" stroke-dasharray="2 2"/>'
        + _svg_arrow(86, 19, 114, 19, "#15803d") + _svg_node(86, 19, "d", "#15803d") + _svg_node(114, 19, "e", "#15803d")
        + "</svg>"
    )
    s6 = (
        '<svg viewBox="0 0 132 38" width="100%" height="32">'
        + _svg_arrow(26, 19, 76, 8, "#be123c") + _svg_arrow(26, 19, 76, 19, "#be123c") + _svg_arrow(26, 19, 76, 30, "#be123c")
        + _svg_node(26, 19, "a", "#be123c") + _svg_node(76, 8, "b") + _svg_node(76, 19, "c", "#0e7490") + _svg_node(76, 30, "d", "#15803d")
        + '<text x="108" y="22" text-anchor="middle" font-size="8.5" font-weight="900" fill="#be123c">全×0</text>'
        + "</svg>"
    )
    s7 = (
        '<svg viewBox="0 0 132 38" width="100%" height="32">'
        + _svg_arrow(44, 10, 86, 10, "#1d4ed8")
        + _svg_arrow(86, 10, 65, 30, "#0e7490")
        + _svg_arrow(65, 30, 44, 10, "#be123c")
        + _svg_node(44, 10, "a", "#1d4ed8") + _svg_node(86, 10, "b", "#0e7490") + _svg_node(65, 30, "c", "#be123c")
        + '<text x="112" y="22" text-anchor="middle" font-size="7.6" font-weight="800" fill="#be123c">三交0</text>'
        + "</svg>"
    )
    s8 = (
        '<svg viewBox="0 0 132 38" width="100%" height="32">'
        + '<path d="M 28 13 Q 48 3 68 13" fill="none" stroke="#1d4ed8" stroke-width="1.5"/>'
        + '<polygon points="69,13 63,9 65,15" fill="#1d4ed8"/>'
        + '<path d="M 68 25 Q 48 35 28 25" fill="none" stroke="#be123c" stroke-width="1.5"/>'
        + '<polygon points="27,25 33,29 31,23" fill="#be123c"/>'
        + _svg_arrow(72, 19, 108, 19, "#0e7490")
        + _svg_node(24, 19, "a", "#be123c") + _svg_node(72, 19, "b", "#d97706") + _svg_node(108, 19, "c", "#0e7490")
        + "</svg>"
    )
    cards = [
        ("T1 三独立块", s1, "全存；$|E|=\\sum(L_i-1)=L_1+L_2+L_3-3$"),
        ("T2 双链 + 独立", s2, "全存；与 T1 同 $|E|$（$v=1$）"),
        ("T3 三串长链", s3, "全存；PPT 例 6.2 <code>ace/ef/fg</code>"),
        ("T4 多字重叠 + 独", s4, "共享边去重；$|E|$ 减少 $v-1$"),
        ("T5 一叉 + 独立", s5, "$N_{12}=N_{123}=0$，余 2 对存活"),
        ("T6 三叉全冲突", s6, "两两及三交全 0：$n!-N_1-N_2-N_3$"),
        ("T7 三角成环 ⚠", s7, "<strong>三对两两全活</strong>，仅 $N_{123}=0$！"),
        ("T8 单链 + 返边", s8, "仅 <code>ab+bc</code> 1 对存活，余全 0"),
    ]
    return "".join(
        f'<div class="topo-card" style="padding:0.9mm 1.1mm;"><div class="topo-title">{t}</div>{svg}<div class="topo-formula">{fm}</div></div>'
        for t, svg, fm in cards
    )


def build_p18_substr() -> dict[str, Any]:
    rows_html = []
    for row in SUBSTR_TABLE_ROWS:
        pats = row["patterns"]
        min_n = len(set("".join(pats)))
        vals = []
        for n in (5, 6, 7, 8, 9):
            if n < min_n:
                vals.append('<td style="color:#cbd5e1;">—</td>')
            else:
                vals.append(f'<td class="right">{fmt(substr_ie_count(n, pats))}</td>')
        rows_html.append(
            f'<tr>'
            f'<td class="row-head">{row["len_tag"]}</td>'
            f'<td class="left"><strong>{row["topo"]}</strong> <span style="color:#64748b;">({row["ex"]})</span></td>'
            f'<td class="left" style="font-size:6.5pt;">{row["ie"]}</td>'
            + "".join(vals)
            + "</tr>"
        )

    body_html = f"""
<div class="formula-strip">
  <div class="formula-row">
    <span><strong>有向路径图统一万能定理（PPT 3 例 6.2）：</strong>将子集 $S$ 内各禁串拆成相邻有向边并取并集 $E(S)$；若<strong>无点出度 $\\ge 2$、无点入度 $\\ge 2$、无有向环</strong>且字符数 $\\le n$，则 $N(S)=(n-|E(S)|)!$，否则 $N(S)=0$！</span>
  </div>
  <div class="formula-row">
    <span><strong>三串容斥展开：</strong>$N_0 = \\sum_{{S\\subseteq\\{{1,2,3\\}}}}(-1)^{{|S|}}N(S) = n! - (N_1+N_2+N_3) + (N_{{12}}+N_{{13}}+N_{{23}}) - N_{{123}}$</span>
    <span class="badge-tag">去重边数 $|E|$ 秒杀</span>
  </div>
</div>

<div class="panel">
  <div class="panel-head">
    <span class="panel-title">一、2 串全部 5 种有限冲突拓扑 SVG（含容斥交集项减缩公式）</span>
    <span class="panel-note">关键发现：单字头尾拼链（$v=1$）与独立块边数 $|E|$ 完全相等！</span>
  </div>
  <div class="panel-body" style="padding:1.2mm 1.5mm;">
    <div class="topo-grid">{_build_p18_top_svgs()}</div>
  </div>
</div>

<div class="panel">
  <div class="panel-head">
    <span class="panel-title">二、3 串典型 8 种冲突拓扑 SVG（考场先画有向边图，5 秒判断哪些交集归零）</span>
    <span class="panel-note">警惕 T7 三角环：两两合法、三者才成环！</span>
  </div>
  <div class="panel-body" style="padding:1.2mm 1.5mm;">
    <div class="topo-grid-4">{_build_p18_mid_svgs()}</div>
  </div>
</div>

<div class="panel">
  <div class="panel-head">
    <span class="panel-title">三、常见串长组合（$n=5\\text{{–}}9$）精确容斥结果速查表（$n\\le 7$ 暴力验算 100% 一致）</span>
    <span class="panel-note">「—」表示串组字母数超过 $n$</span>
  </div>
  <div class="panel-body" style="padding:1.1mm 1.4mm;">
    <table class="data-tbl sm">
      <thead>
        <tr>
          <th style="width:7%;">串长</th>
          <th class="left" style="width:27%;">拓扑类型（典型示例）</th>
          <th class="left" style="width:31%;">精确容斥展开式</th>
          <th class="right" style="width:6%;">$n=5$</th>
          <th class="right" style="width:6%;">$n=6$</th>
          <th class="right" style="width:7%;">$n=7$</th>
          <th class="right" style="width:8%;">$n=8$</th>
          <th class="right" style="width:8%;">$n=9$</th>
        </tr>
      </thead>
      <tbody>{"".join(rows_html)}</tbody>
    </table>
  </div>
</div>

<div class="callout gold" style="padding:1.1mm 2mm; font-size:7.3pt;">
  <strong>考场 3 步秒算模板（例 6.2 原题 &amp; 变式）：</strong>① 把每个禁串改写为有向边集合（如 <code>ace</code> $\\to a\\to c, c\\to e$）；② 逐个子集 $S$ 合并有向边，见<strong>同起点分叉 / 同终点汇入 / 有向环</strong>立即判 $N(S)=0$；③ 合法子集直接数去重边数 $|E|$，代 $N(S)=(n-|E|)!$（注：表内 <code>(2,2,3)</code> T3 中 $-(n-2)!+(n-2)!$ 恰好对消！）。
</div>
"""
    return {
        "page_num": 18,
        "id": "p2-substr",
        "part": "part-2",
        "title": "连续禁模式（例 6.2）拓扑 SVG 与精确表",
        "toc_title": "连续禁模式（例 6.2）全部冲突拓扑 SVG + 精确值表",
        "toc_short": "2串5拓扑 / 3串8拓扑 / n=5–9 精确容斥表",
        "subtitle": "有向边图判冲突 · 链/重叠/分叉/成环 · n=5–9",
        "body_html": body_html,
    }


# ==============================================================================
# Page 19: All 25 Unlabeled Trees (n=1..7) + Complete Degree Sequence Table
# ==============================================================================


def _render_tree_svg(t: dict[str, Any]) -> str:
    coords = t["coords"]
    edges = t["edges"]
    n = t["n"]
    deg = [0] * n
    for u, v in edges:
        deg[u] += 1
        deg[v] += 1
    lines = [
        f'<line x1="{coords[u][0]}" y1="{coords[u][1]}" x2="{coords[v][0]}" y2="{coords[v][1]}" '
        f'stroke="#166534" stroke-width="1.6" stroke-linecap="round"/>'
        for u, v in edges
    ]
    dots = []
    for i, (x, y) in enumerate(coords):
        d = deg[i]
        if d >= 5:
            fill, r = "#c2410c", 3.6
        elif d >= 3:
            fill, r = "#15803d", 3.4
        else:
            fill, r = "#22c55e", 2.9
        dots.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="#0f172a" stroke-width="0.7"/>')
    return f'<svg viewBox="0 0 96 38" width="100%" height="30">{"".join(lines)}{"".join(dots)}</svg>'


def build_p19_trees() -> dict[str, Any]:
    # Populate metadata if not already run
    tree_cells = []
    for t in UNLABELED_TREES_25:
        n = t["n"]
        edges = t["edges"]
        adj: dict[int, list[int]] = defaultdict(list)
        for u, v in edges:
            adj[u].append(v)
            adj[v].append(u)
        ds = tuple(sorted((len(adj[i]) for i in range(n)), reverse=True))
        aut = tree_aut_size(n, edges)
        labeled = math.factorial(n) // aut
        ds_txt = "".join(str(x) for x in ds)
        alk_mark = "" if t["alkane"] else '<span style="color:#c2410c;font-weight:800;">★非烷</span> '
        border_style = ' style="border-color:#fdba74;background:#fffbf7;"' if not t["alkane"] else ""
        tree_cells.append(
            f'<div class="tree-cell"{border_style}>'
            f'<div style="width:100%;display:flex;justify-content:space-between;font-size:6.2pt;font-weight:800;color:#166534;">'
            f'<span>n={n} · {t["name"]}</span><span style="color:#0f172a;">{fmt(labeled)}</span>'
            f'</div>'
            f'{_render_tree_svg(t)}'
            f'<div class="tree-meta">{alk_mark}度<code>({ds_txt})</code> · |Aut|={aut}</div>'
            f'</div>'
        )

    # Complete degree sequences for n=2..7 (19 exact sequences = sum_{k=0}^5 p(k))
    # Plus 4 representative n=8 benchmark degree sequences in a clearly separated sub-section
    ds_rows_left = []   # n=2..6 (1+1+2+3+5 = 12 rows)
    ds_rows_right = []  # n=7 (7 rows) + 4 representative n=8 rows = 11 rows

    trees_by_n: dict[int, list[tuple[tuple[int, ...], int]]] = defaultdict(list)
    for t in UNLABELED_TREES_25:
        n = t["n"]
        adj2: dict[int, list[int]] = defaultdict(list)
        for u, v in t["edges"]:
            adj2[u].append(v)
            adj2[v].append(u)
        ds = tuple(sorted((len(adj2[i]) for i in range(n)), reverse=True))
        aut = tree_aut_size(n, t["edges"])
        trees_by_n[n].append((ds, math.factorial(n) // aut))

    def make_ds_row(n: int, ds: tuple[int, ...], extra_note: str = "") -> str:
        fixed = math.factorial(n - 2)
        for d in ds:
            fixed //= math.factorial(d - 1)
        assign = math.factorial(n)
        for mult in Counter(ds).values():
            assign //= math.factorial(mult)
        tot = fixed * assign
        iso_cnt = sum(1 for tds, _ in trees_by_n[n] if tds == ds) if n <= 7 else 0
        iso_txt = f"{iso_cnt}棵" if iso_cnt > 0 else extra_note
        ds_str = "(" + ",".join(str(x) for x in ds) + ")"
        hi = ' style="background:#f0fdf4;"' if iso_cnt >= 2 else ""
        return (
            f'<tr{hi}><td class="row-head">{n}</td>'
            f'<td class="mono" style="font-size:6.4pt;">{ds_str}</td>'
            f'<td class="right">{fmt(fixed)}</td>'
            f'<td class="right">{fmt(assign)}</td>'
            f'<td class="right num-hi">{fmt(tot)}</td>'
            f'<td style="font-size:6.3pt;color:#475569;">{iso_txt}</td></tr>'
        )

    for n in range(2, 7):
        for p in integer_partitions(n - 2):
            ds = tuple(sorted([x + 1 for x in p] + [1] * (n - len(p)), reverse=True))
            ds_rows_left.append(make_ds_row(n, ds))

    for p in integer_partitions(5):  # n=7
        ds = tuple(sorted([x + 1 for x in p] + [1] * (7 - len(p)), reverse=True))
        ds_rows_right.append(make_ds_row(7, ds))

    # 4 high-frequency n=8 representative degree sequences (clearly labeled)
    n8_samples = [
        ((2, 2, 2, 2, 2, 2, 1, 1), "链P₈"),
        ((3, 2, 2, 2, 2, 1, 1, 1), "单叉"),
        ((4, 2, 2, 2, 1, 1, 1, 1), "四叉"),
        ((7, 1, 1, 1, 1, 1, 1, 1), "星K₁,₇"),
    ]
    for idx, (ds8, lbl) in enumerate(n8_samples):
        row_s = make_ds_row(8, ds8, lbl)
        if idx == 0:
            row_s = row_s.replace("<tr>", '<tr class="zebra-group">')
        ds_rows_right.append(row_s)

    tbl_head = (
        '<thead><tr>'
        '<th style="width:7%;">$n$</th>'
        '<th style="width:31%;">度序列 $(d_1,\\dots,d_n)$</th>'
        '<th class="right" style="width:14%;">定顶树</th>'
        '<th class="right" style="width:14%;">配顶数</th>'
        '<th class="right" style="width:20%;">总标号树</th>'
        '<th style="width:14%;">同构类</th>'
        '</tr></thead>'
    )

    body_html = f"""
<div class="formula-strip">
  <div class="formula-row">
    <span><strong>Cayley 与固定度序列公式：</strong>$n$ 阶标号树总数 $T_n = n^{{n-2}}$；定顶点度 $(d_1,\\dots,d_n)$ 的标号树数 $= \\frac{{(n-2)!}}{{\\prod_{{i=1}}^n (d_i-1)!}} = \\frac{{(n-2)!}}{{(d_1-1)!(d_2-1)!\\cdots(d_n-1)!}}$</span>
  </div>
  <div class="formula-row">
    <span><strong>Prüfer 编码 2 步口诀：</strong>① 编码：重复删<strong>编号最小叶子</strong>并记其唯一邻居（删 $n-2$ 次，顶点 $i$ 出现 $d_i-1$ 次）；② 还原：扫当前未在剩余码中出现的最小顶点连码首元素，最后连剩 2 点。</span>
  </div>
</div>

<div class="panel">
  <div class="panel-head">
    <span class="panel-title">一、1–7 阶非标号树全宇宙（$1+1+1+2+3+6+11=25$ 棵；$\\Delta\\le 4$ 即烷烃异构体）</span>
    <span class="panel-note">右上角 $=n!/|\\text{{Aut}}(T)|$，每阶和 $=n^{{n-2}}$</span>
  </div>
  <div class="panel-body" style="padding:1.2mm 1.3mm;">
    <div class="tree-grid">{"".join(tree_cells)}</div>
  </div>
</div>

<div class="panel">
  <div class="panel-head">
    <span class="panel-title">二、2–7 阶全部 19 个合法度序列（+4 组 $n=8$ 基准，共 23 行；$n\\le 6$ 经 Prüfer 全枚举核对）</span>
    <span class="panel-note">$\\sum(d_i-1)=n-2$；浅绿含多棵不同构树</span>
  </div>
  <div class="panel-body" style="padding:1.1mm 1.3mm;">
    <div class="grid-2" style="gap:1.8mm;">
      <table class="data-tbl sm">{tbl_head}<tbody>{"".join(ds_rows_left)}</tbody></table>
      <table class="data-tbl sm">{tbl_head}<tbody>{"".join(ds_rows_right)}</tbody></table>
    </div>
  </div>
</div>

<div class="callout" style="padding:1mm 1.8mm; font-size:7.2pt;">
  <strong>Cayley 速查条（$T_n=n^{{n-2}}$）：</strong>$n=1:1 \\mid n=2:1 \\mid n=3:3 \\mid n=4:16 \\mid n=5:125 \\mid n=6:1,296 \\mid n=7:16,807 \\mid n=8:262,144 \\mid n=9:4,782,969 \\mid n=10:10^8$。同构类拆分：度序列 <code>(3,2,2,1,1,1)</code> 含 2 棵树（2-甲/3-甲戊烷，各 360 共 720）；<code>(3,2,2,2,1,1,1)</code> 含 3 棵树（2520+5040+840=8400）。
</div>
"""
    return {
        "page_num": 19,
        "id": "p3-trees",
        "part": "part-3",
        "title": "1–7 阶非标号树（25 棵）· 合法度序列",
        "toc_title": "1–7 阶非标号树全宇宙（25 棵 SVG）+ 合法度序列计数",
        "toc_short": "25 棵树含烷烃 / Prüfer 口诀 / 2–7 阶完整度序列",
        "subtitle": "25 棵非标号树矢量图 · 19+4 度序列 · Prüfer 码",
        "body_html": body_html,
    }


# ==============================================================================
# Page 20: Integer Partitions p_k(n), p(n), Distinct/Odd/Self-Conjugate + Catalan
# ==============================================================================


def _build_catalan3_svg(steps: str, diags: list[tuple[int, int]]) -> str:
    """Combined 3x3 Dyck path (left) + pentagon triangulation (right) in viewBox 0 0 116 48."""
    # Left: 3x3 grid at x0=8, y0=42, cell=11
    x0, y0, cell = 8, 42, 11
    grid = []
    for i in range(4):
        grid.append(f'<line x1="{x0 + i*cell}" y1="{y0}" x2="{x0 + i*cell}" y2="{y0 - 3*cell}" stroke="#cbd5e1" stroke-width="0.6"/>')
        grid.append(f'<line x1="{x0}" y1="{y0 - i*cell}" x2="{x0 + 3*cell}" y2="{y0 - i*cell}" stroke="#cbd5e1" stroke-width="0.6"/>')
    grid.append(f'<line x1="{x0}" y1="{y0}" x2="{x0 + 3*cell}" y2="{y0 - 3*cell}" stroke="#f59e0b" stroke-width="0.9" stroke-dasharray="2 1.5"/>')

    # Trace Dyck path: '(' -> Right (+x), ')' -> Up (-y in SVG)
    cx, cy = x0, y0
    pts = [f"{cx},{cy}"]
    for ch in steps:
        if ch == "(":
            cx += cell
        else:
            cy -= cell
        pts.append(f"{cx},{cy}")
    path_svg = (
        f'<polyline points="{" ".join(pts)}" fill="none" stroke="#15803d" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>'
        f'<circle cx="{x0}" cy="{y0}" r="2" fill="#166534"/>'
        f'<circle cx="{x0 + 3*cell}" cy="{y0 - 3*cell}" r="2" fill="#166534"/>'
    )

    # Right: regular pentagon centered at (86, 25), R=17
    px0, py0, rad = 86.0, 25.0, 17.0
    vpts = []
    for k in range(5):
        ang = -math.pi / 2 + 2 * math.pi * k / 5
        vpts.append((px0 + rad * math.cos(ang), py0 + rad * math.sin(ang)))
    poly_pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in vpts)
    diag_lines = [
        f'<line x1="{vpts[u][0]:.1f}" y1="{vpts[u][1]:.1f}" x2="{vpts[v][0]:.1f}" y2="{vpts[v][1]:.1f}" stroke="#15803d" stroke-width="1.6"/>'
        for u, v in diags
    ]
    v_dots = [f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.9" fill="#0f172a"/>' for x, y in vpts]
    pent = (
        f'<polygon points="{poly_pts}" fill="#f0fdf4" stroke="#166534" stroke-width="1.1"/>'
        + "".join(diag_lines)
        + "".join(v_dots)
    )
    return f'<svg viewBox="0 0 116 48" width="100%" height="46">{"".join(grid)}{path_svg}{pent}</svg>'


def build_p20_partitions() -> dict[str, Any]:
    # Precompute all partitions n=1..15
    t1_rows = []
    t2_rows = []
    for n in range(1, 16):
        all_p = integer_partitions(n)
        by_k = Counter(len(p) for p in all_p)
        p_dist = sum(1 for p in all_p if len(set(p)) == len(p))
        p_sc = sum(1 for p in all_p if partition_conjugate(p) == p)

        c1 = [f'<td class="row-head">{n}</td>']
        for k in range(1, 11):
            if k <= n:
                c1.append(f"<td>{by_k[k]}</td>")
            else:
                c1.append('<td style="color:#cbd5e1;">—</td>')
        c1.append(f'<td class="right num-hi">{len(all_p)}</td>')
        t1_rows.append("<tr>" + "".join(c1) + "</tr>")

        t2_rows.append(
            f'<tr><td class="row-head">{n}</td>'
            f'<td class="num-hi">{p_dist}</td>'
            f'<td>{p_sc}</td>'
            f'<td style="color:#475569;">{len(all_p) - p_dist}</td></tr>'
        )

    # n=1..7 exact enumeration (44 partitions total)
    enum_lines = []
    for n in range(1, 8):
        all_p = integer_partitions(n)
        items = []
        for p in all_p:
            s = "+".join(str(x) for x in p)
            if partition_conjugate(p) == p:
                items.append(f'<strong style="color:#15803d;">{s}*</strong>')
            else:
                items.append(s)
        enum_lines.append(
            f'<div style="display:flex;gap:1.5mm;align-items:baseline;border-bottom:0.4pt dashed #e2e8f0;padding:0.45mm 0;">'
            f'<span class="badge-tag" style="min-width:12mm;text-align:center;">n={n} ({len(all_p)})</span>'
            f'<span class="mono" style="font-size:6.8pt;line-height:1.25;">{"， ".join(items)}</span>'
            f'</div>'
        )

    # Catalan C_0..C_10 strip
    cat_cells = "".join(
        f'<td><span style="color:#64748b;font-size:6.2pt;">C<sub>{i}</sub></span><br/><strong>{fmt(catalan(i))}</strong></td>'
        for i in range(11)
    )

    # 5 Catalan n=3 cards (Dyck path + pentagon triangulation + parens)
    cat3_specs = [
        ("((()))", [(0, 2), (0, 3)]),
        ("(()())", [(1, 3), (1, 4)]),
        ("(())()", [(2, 4), (2, 0)]),
        ("()(())", [(3, 0), (3, 1)]),
        ("()()()", [(4, 1), (4, 2)]),
    ]
    cat3_cards = "".join(
        f'<div class="topo-card" style="padding:0.8mm 1mm;">'
        f'<div class="topo-title mono" style="font-size:7.6pt;">{parens}</div>'
        f'{_build_catalan3_svg(parens, diags)}'
        f'</div>'
        for parens, diags in cat3_specs
    )

    # 14 Catalan n=4 parentheses
    cat4_list = generate_parentheses(4)
    cat4_str = " &nbsp;|&nbsp; ".join(f'<code style="white-space:nowrap;">{s}</code>' for s in cat4_list)

    body_html = f"""
<div class="formula-strip">
  <div class="formula-row">
    <span><strong>分拆递推与生成函数：</strong>$p_k(n)=p_{{k-1}}(n-1)+p_k(n-k)$；$\\sum_{{n=0}}^\\infty p(n)x^n=\\prod_{{m=1}}^\\infty \\frac{{1}}{{1-x^m}}=\\frac{{1}}{{(1-x)(1-x^2)(1-x^3)\\cdots}}$</span>
  </div>
  <div class="formula-row">
    <span><strong>欧拉定理：</strong>$p_{{\\text{{dist}}}}(n)=p_{{\\text{{odd}}}}(n)$（互异部 = 奇部）</span>
    <span><strong>自共轭定理：</strong>$p_{{\\text{{sc}}}}(n)=p_{{\\text{{odd,dist}}}}(n)$（Ferrers 沿主对角对称 = 互异奇部）</span>
  </div>
</div>

<div style="display:grid; grid-template-columns: 1.95fr 1fr; gap:1.8mm;">
  <div class="panel">
    <div class="panel-head">
      <span class="panel-title">表 1 · 整数分拆矩阵 $p_k(n)$ 与 $p(n)$（$n=1\\text{{–}}15$）</span>
      <span class="panel-note">$n\\gt 10$ 时 $p(n)$ 已计入 $k\\gt 10$</span>
    </div>
    <div class="panel-body" style="padding:1mm 1.2mm;">
      <table class="data-tbl sm">
        <thead>
          <tr>
            <th>$n\\backslash k$</th>
            <th>1</th><th>2</th><th>3</th><th>4</th><th>5</th><th>6</th><th>7</th><th>8</th><th>9</th><th>10</th>
            <th class="right">$p(n)$</th>
          </tr>
        </thead>
        <tbody>{"".join(t1_rows)}</tbody>
      </table>
    </div>
  </div>

  <div class="panel">
    <div class="panel-head">
      <span class="panel-title">表 2 · 互异 / 奇部 / 自共轭</span>
      <span class="panel-note">$n=1\\text{{–}}15$</span>
    </div>
    <div class="panel-body" style="padding:1mm 1.2mm;">
      <table class="data-tbl sm">
        <thead>
          <tr><th>$n$</th><th>互异=奇部</th><th>自共轭</th><th>含重复部</th></tr>
        </thead>
        <tbody>{"".join(t2_rows)}</tbody>
      </table>
    </div>
  </div>
</div>

<div class="panel">
  <div class="panel-head">
    <span class="panel-title">三、$n=1\\text{{–}}7$ 全部 44 条具体分拆清单枚举（绿字带 <code>*</code> 为自共轭分拆）</span>
    <span class="panel-note">$1+2+3+5+7+11+15=44$ 条</span>
  </div>
  <div class="panel-body" style="padding:1mm 1.6mm;">
    {"".join(enum_lines)}
  </div>
</div>

<div class="panel">
  <div class="panel-head">
    <span class="panel-title">四、Catalan 数 $C_0\\text{{–}}C_{{10}}$ · $n=3$（5 种格路+三角剖分）· $n=4$（14 括号）</span>
    <span class="panel-note">$C_n=\\frac{{1}}{{n+1}}\\binom{{2n}}{{n}}$</span>
  </div>
  <div class="panel-body" style="padding:1.1mm 1.4mm; display:flex; flex-direction:column; gap:1.5mm;">
    <div style="font-size:7.1pt; color:#166534; background:#f0fdf4; border:0.5pt solid #86efac; border-radius:1mm; padding:0.7mm 1.4mm;">
      <strong>Catalan 通项与卷积展开：</strong>$C_n=\\frac{{1}}{{n+1}}\\binom{{2n}}{{n}}=\\binom{{2n}}{{n}}-\\binom{{2n}}{{n-1}}=\\sum_{{i=0}}^{{n-1}}C_i C_{{n-1-i}}=C_0C_{{n-1}}+C_1C_{{n-2}}+\\cdots+C_{{n-1}}C_0$
    </div>
    <table class="data-tbl sm"><tbody><tr>{cat_cells}</tr></tbody></table>
    <div class="topo-grid">{cat3_cards}</div>
    <div style="font-size:7.1pt; line-height:1.45; background:#f8fafc; border:0.5pt solid #cbd5e1; border-radius:1.2mm; padding:1.1mm 1.6mm;">
      <strong style="color:#166534;">$n=4$ 全部 $C_4=14$ 种合法括号：</strong>{cat4_str}
    </div>
  </div>
</div>
"""
    return {
        "page_num": 20,
        "id": "p3-partitions",
        "part": "part-3",
        "title": "整数分拆矩阵 · 44 条枚举 · Catalan",
        "toc_title": "整数分拆矩阵 pₖ(n)/p(n) + 互异/自共轭 + Catalan SVG",
        "toc_short": "n≤15 矩阵 / n=1–7 全44条 / C₀–C₁₀ 与五边形剖分",
        "subtitle": "pₖ(n)/p(n) · 互异=奇部 · 五边形剖分",
        "body_html": body_html,
    }


# ==============================================================================
# Page 21: Lattice Paths (Weak/Strict/Shifted) + Stirling2/Bell/Surj + 9p6e
# ==============================================================================


def build_p21_lattice() -> dict[str, Any]:
    # Table 1a: Weak boundary N_<=(a,b), 0<=b<=a<=9
    w_rows = []
    for a in range(10):
        cells = [f'<td class="row-head">{a}</td>']
        for b in range(10):
            if b <= a:
                v = lattice_weak(a, b)
                cls = ' class="num-hi"' if b == a else ""
                cells.append(f"<td{cls}>{fmt(v)}</td>")
            else:
                cells.append('<td style="color:#cbd5e1;">—</td>')
        w_rows.append("<tr>" + "".join(cells) + "</tr>")

    # Table 1b: Strict boundary N_<(a,b), 0<=b<a<=9 (a=1..9, b=0..8)
    s_rows = []
    for a in range(1, 10):
        cells = [f'<td class="row-head">{a}</td>']
        for b in range(9):
            if b < a:
                v = lattice_strict(a, b)
                cls = ' class="num-hi"' if b == a - 1 else ""
                cells.append(f"<td{cls}>{fmt(v)}</td>")
            else:
                cells.append('<td style="color:#cbd5e1;">—</td>')
        s_rows.append("<tr>" + "".join(cells) + "</tr>")

    # Shifted line y = x + k (k=1,2,3) mini strip: strict y < x+k
    sh_points = [(4, 4), (5, 5), (6, 6), (7, 7), (5, 6), (6, 7)]
    sh_cells = []
    for a, b in sh_points:
        vals = " / ".join(fmt(lattice_shifted_strict(a, b, k)) for k in (1, 2, 3))
        sh_cells.append(f'<span><strong>({a},{b})</strong>: {vals}</span>')

    # Table 2a: Stirling S(n,m) (n=1..10, m=1..9) + Bell B_n
    st_rows = []
    for n in range(1, 11):
        cells = [f'<td class="row-head">{n}</td>']
        bell_n = sum(stirling2(n, m) for m in range(1, n + 1))
        for m in range(1, 10):
            if m <= n:
                cells.append(f"<td>{fmt(stirling2(n, m))}</td>")
            else:
                cells.append('<td style="color:#cbd5e1;">—</td>')
        cells.append(f'<td class="right num-hi">{fmt(bell_n)}</td>')
        st_rows.append("<tr>" + "".join(cells) + "</tr>")

    # Table 2b: Surjections m! S(n,m) (n=1..8, m=1..7)
    surj_rows = []
    for n in range(1, 9):
        cells = [f'<td class="row-head">{n}</td>']
        for m in range(1, 8):
            if m <= n:
                cells.append(f'<td class="right">{fmt(math.factorial(m) * stirling2(n, m))}</td>')
            else:
                cells.append('<td style="color:#cbd5e1;">—</td>')
        surj_rows.append("<tr>" + "".join(cells) + "</tr>")

    # Table 3: Nine people six entrances (empty allowed vs non-empty), n=1..9, m=2..6
    q_emp_rows = []
    q_non_rows = []
    for n in range(1, 10):
        ce = [f'<td class="row-head">{n}</td>']
        cn = [f'<td class="row-head">{n}</td>']
        for m in range(2, 7):
            ve = math.factorial(n + m - 1) // math.factorial(m - 1)
            is_ppt = (n == 9 and m == 6)
            st_hi = ' style="background:#fee2e2;color:#b91c1c;font-weight:900;"' if is_ppt else ""
            ce.append(f'<td class="right"{st_hi}>{fmt(ve)}</td>')
            if n >= m:
                vn = math.factorial(n) * math.comb(n - 1, m - 1)
                cn.append(f'<td class="right"{st_hi}>{fmt(vn)}</td>')
            else:
                cn.append('<td style="color:#cbd5e1;">—</td>')
        q_emp_rows.append("<tr>" + "".join(ce) + "</tr>")
        q_non_rows.append("<tr>" + "".join(cn) + "</tr>")

    body_html = f"""
<div class="formula-strip">
  <div class="formula-row">
    <span><strong>格路反射：</strong>弱边界 $N_\\le(a,b)=\\binom{{a+b}}{{b}}-\\binom{{a+b}}{{b-1}}$；严边界 $N_{{\\lt}}(a,b)=\\frac{{a-b}}{{a+b}}\\binom{{a+b}}{{b}}=N_\\le(a-1,b)$；平移 $y\\lt x+k$ 为 $\\binom{{a+b}}{{b}}-\\binom{{a+b}}{{b-k}}$</span>
  </div>
  <div class="formula-row">
    <span><strong>Stirling / Bell：</strong>$S(n,m)=\\frac{{1}}{{m!}}\\sum_{{k=0}}^m(-1)^k\\binom{{m}}{{k}}(m-k)^n=\\frac{{1}}{{m!}}\\left(m^n-\\binom{{m}}{{1}}(m-1)^n+\\binom{{m}}{{2}}(m-2)^n-\\cdots\\right)$；$B_n=\\sum_{{m=1}}^n S(n,m)=S(n,1)+\\cdots+S(n,n)$</span>
  </div>
</div>

<div class="grid-2" style="gap:1.8mm;">
  <div class="panel">
    <div class="panel-head">
      <span class="panel-title">表 1A · 弱边界格路 $N_\\le(a,b)$（$y\\le x$，对角即 $C_a$）</span>
      <span class="panel-note">$0\\le b\\le a\\le 9$</span>
    </div>
    <div class="panel-body" style="padding:1mm 1.1mm;">
      <table class="data-tbl sm">
        <thead><tr><th>$a\\backslash b$</th><th>0</th><th>1</th><th>2</th><th>3</th><th>4</th><th>5</th><th>6</th><th>7</th><th>8</th><th>9</th></tr></thead>
        <tbody>{"".join(w_rows)}</tbody>
      </table>
    </div>
  </div>

  <div class="panel">
    <div class="panel-head">
      <span class="panel-title">表 1B · 严边界格路 $N_{{\\lt}}(a,b)$（投票问题 $y\\lt x$）</span>
      <span class="panel-note">$0\\le b\\lt a\\le 9$</span>
    </div>
    <div class="panel-body" style="padding:1mm 1.1mm; display:flex; flex-direction:column; justify-content:space-between; gap:1mm;">
      <table class="data-tbl sm">
        <thead><tr><th>$a\\backslash b$</th><th>0</th><th>1</th><th>2</th><th>3</th><th>4</th><th>5</th><th>6</th><th>7</th><th>8</th></tr></thead>
        <tbody>{"".join(s_rows)}</tbody>
      </table>
      <div style="font-size:6.6pt; background:#f0fdf4; border:0.5pt solid #86efac; border-radius:1mm; padding:0.8mm 1.2mm; line-height:1.3;">
        <strong style="color:#166534;">平移线 $y\\lt x+k$（$k=1/2/3$ 速查；若不越过 $y\\le x+k$ 查 $k+1$）：</strong><br/>
        {" &nbsp;·&nbsp; ".join(sh_cells)}
      </div>
    </div>
  </div>
</div>

<div style="display:grid; grid-template-columns: 1.24fr 1fr; gap:1.8mm;">
  <div class="panel">
    <div class="panel-head">
      <span class="panel-title">表 2A · 第二类 Stirling $S(n,m)$ 与 Bell $B_n$</span>
      <span class="panel-note">$S(n,m)=S(n-1,m-1)+mS(n-1,m)$</span>
    </div>
    <div class="panel-body" style="padding:1mm 1.1mm;">
      <table class="data-tbl xs">
        <thead><tr><th>$n\\backslash m$</th><th>1</th><th>2</th><th>3</th><th>4</th><th>5</th><th>6</th><th>7</th><th>8</th><th>9</th><th class="right">$B_n$</th></tr></thead>
        <tbody>{"".join(st_rows)}</tbody>
      </table>
    </div>
  </div>

  <div class="panel">
    <div class="panel-head">
      <span class="panel-title">表 2B · 满射数 $m!\\,S(n,m)$（异球异盒非空）</span>
      <span class="panel-note">$n\\le 8, m\\le 7$</span>
    </div>
    <div class="panel-body" style="padding:1mm 1.1mm; display:flex; flex-direction:column; justify-content:space-between; gap:1mm;">
      <table class="data-tbl xs">
        <thead><tr><th>$n\\backslash m$</th><th class="right">1</th><th class="right">2</th><th class="right">3</th><th class="right">4</th><th class="right">5</th><th class="right">6</th><th class="right">7</th></tr></thead>
        <tbody>{"".join(surj_rows)}</tbody>
      </table>
      <div style="font-size:6.7pt; color:#334155; background:#f8fafc; border:0.5pt solid #cbd5e1; border-radius:1mm; padding:0.8mm 1.2mm; line-height:1.3;">
        <strong>球盒秒选：</strong>异球异盒可空 $m^n$ / 非空 $m!S(n,m)$；异球同盒非空 $S(n,m)$ / 可空 $\\sum_{{k=1}}^m S(n,k)=S(n,1)+\\cdots+S(n,m)$；同球异盒隔板 $\\binom{{n+m-1}}{{m-1}}$ / $\\binom{{n-1}}{{m-1}}$。
      </div>
    </div>
  </div>
</div>

<div class="grid-2" style="gap:1.8mm;">
  <div class="panel">
    <div class="panel-head">
      <span class="panel-title">表 3A · 有序队列可空 $\\frac{{(n+m-1)!}}{{(m-1)!}}$（九人六入口）</span>
      <span class="panel-note">红格=PPT1 原题</span>
    </div>
    <div class="panel-body" style="padding:1mm 1.1mm;">
      <table class="data-tbl sm">
        <thead><tr><th>$n\\backslash m$</th><th class="right">m=2</th><th class="right">m=3</th><th class="right">m=4</th><th class="right">m=5</th><th class="right">m=6</th></tr></thead>
        <tbody>{"".join(q_emp_rows)}</tbody>
      </table>
    </div>
  </div>

  <div class="panel">
    <div class="panel-head">
      <span class="panel-title">表 3B · 有序队列非空 $n!\\binom{{n-1}}{{m-1}}$（每口$\\ge 1$人）</span>
      <span class="panel-note">红格 $20,321,280$</span>
    </div>
    <div class="panel-body" style="padding:1mm 1.1mm;">
      <table class="data-tbl sm">
        <thead><tr><th>$n\\backslash m$</th><th class="right">m=2</th><th class="right">m=3</th><th class="right">m=4</th><th class="right">m=5</th><th class="right">m=6</th></tr></thead>
        <tbody>{"".join(q_non_rows)}</tbody>
      </table>
    </div>
  </div>
</div>
"""
    return {
        "page_num": 21,
        "id": "p3-lattice",
        "part": "part-3",
        "title": "格路反射 · Stirling/Bell · 九人六入口",
        "toc_title": "格路反射全矩阵 + Stirling/Bell/满射 + 九人六入口",
        "toc_short": "N≤ / N< / 平移线 / S(n,m) / 726,485,760",
        "subtitle": "弱/严边界与平移反射 · 球盒核心数 · 有序队列",
        "body_html": body_html,
    }


# ==============================================================================
# Page 22: Cantor Multiples c*k! + 4 Perm Gen Algorithms + PPT1 Digits & Mod Sums
# ==============================================================================


def build_p22_cantor() -> dict[str, Any]:
    # Table 1: c * k! for k=1..9, c=1..k
    cantor_rows = []
    # Highlight cells used in PPT1 example 839647521 -> c = [7,2,6,4,2,3,2,1,0] for k=8..1
    ppt_hits = {(8, 7), (7, 2), (6, 6), (5, 4), (4, 2), (3, 3), (2, 2), (1, 1)}
    for k in range(1, 10):
        fk = math.factorial(k)
        cells = [f'<td class="row-head">{k}</td>', f'<td class="right" style="background:#f1f5f9;">{fmt(fk)}</td>']
        for c in range(1, 10):
            if c <= k:
                val = c * fk
                hi = ' style="background:#dcfce7;color:#14532d;font-weight:900;"' if (k, c) in ppt_hits else ""
                cells.append(f'<td class="right"{hi}>{fmt(val)}</td>')
            else:
                cells.append('<td style="color:#cbd5e1;">—</td>')
        cantor_rows.append("<tr>" + "".join(cells) + "</tr>")

    # Table 2: 4 permutation generation algorithms for n=3 (simulated & asserted!)
    alg_lex = [
        ("123", "00"), ("132", "01"), ("213", "10"),
        ("231", "11"), ("312", "20"), ("321", "21"),
    ]
    # Increasing base (a2, a1) with a2 in 0..2, a1 in 0..1; right-most base 2 -> place 3,2,1 from right
    alg_inc = []
    for a2 in range(3):
        for a1 in range(2):
            slots = [0, 0, 0]
            # Place 3 at (a2+1)-th empty from right
            empties = [i for i in range(2, -1, -1) if slots[i] == 0]
            slots[empties[a2]] = 3
            empties = [i for i in range(2, -1, -1) if slots[i] == 0]
            slots[empties[a1]] = 2
            empties = [i for i in range(2, -1, -1) if slots[i] == 0]
            slots[empties[0]] = 1
            alg_inc.append(("".join(str(x) for x in slots), f"{a2}{a1}"))
    assert len({p for p, _ in alg_inc}) == 6

    # Decreasing base (b1, b2) with b1 in 0..1 (for 2), b2 in 0..2 (for 3); rightmost base 3
    alg_dec = []
    for b1 in range(2):
        for b2 in range(3):
            slots = [0, 0, 0]
            empties = [i for i in range(2, -1, -1) if slots[i] == 0]
            slots[empties[b2]] = 3
            empties = [i for i in range(2, -1, -1) if slots[i] == 0]
            slots[empties[b1]] = 2
            empties = [i for i in range(2, -1, -1) if slots[i] == 0]
            slots[empties[0]] = 1
            alg_dec.append(("".join(str(x) for x in slots), f"{b1}{b2}"))
    assert len({p for p, _ in alg_dec}) == 6

    # SJT (Steinhaus-Johnson-Trotter) simulation for n=3
    arr = [[1, -1], [2, -1], [3, -1]]
    alg_sjt = []
    while True:
        perm_s = "".join(str(v) for v, _ in arr)
        arrow_s = "".join(("←" if d == -1 else "→") + str(v) for v, d in arr)
        alg_sjt.append((perm_s, arrow_s))
        best_idx = -1
        best_val = -1
        for i, (v, d) in enumerate(arr):
            ni = i + d
            if 0 <= ni < 3 and arr[ni][0] < v and v > best_val:
                best_val = v
                best_idx = i
        if best_idx == -1:
            break
        ni = best_idx + arr[best_idx][1]
        arr[best_idx], arr[ni] = arr[ni], arr[best_idx]
        for item in arr:
            if item[0] > best_val:
                item[1] *= -1
    assert len(alg_sjt) == 6 and len({p for p, _ in alg_sjt}) == 6

    alg_rows = []
    for step in range(6):
        alg_rows.append(
            f'<tr>'
            f'<td class="row-head">{step}</td>'
            f'<td class="mono"><strong>{alg_lex[step][0]}</strong> <span style="color:#64748b;">({alg_lex[step][1]})</span></td>'
            f'<td class="mono"><strong>{alg_inc[step][0]}</strong> <span style="color:#64748b;">({alg_inc[step][1]})</span></td>'
            f'<td class="mono"><strong>{alg_dec[step][0]}</strong> <span style="color:#64748b;">({alg_dec[step][1]})</span></td>'
            f'<td class="mono"><strong>{alg_sjt[step][0]}</strong> <span style="color:#15803d;">{alg_sjt[step][1]}</span></td>'
            f'</tr>'
        )

    # Table 3A: Positive integers < 10^k containing 1 / containing 0 / exact r ones
    dig_rows = []
    for k in range(2, 7):
        tot = 10 ** k - 1
        has1 = 10 ** k - 9 ** k
        has0 = tot - (9 ** (k + 1) - 9) // 8
        r1 = math.comb(k, 1) * (9 ** (k - 1))
        r2 = math.comb(k, 2) * (9 ** (k - 2))
        r3 = math.comb(k, 3) * (9 ** (k - 3)) if k >= 3 else 0
        hi = ' style="background:#fef3c7;"' if k == 4 else ""
        dig_rows.append(
            f'<tr{hi}>'
            f'<td class="row-head">$10^{k}$</td>'
            f'<td class="right num-hi">{fmt(has1)}</td>'
            f'<td class="right num-hi">{fmt(has0)}</td>'
            f'<td class="right">{fmt(r1)}</td>'
            f'<td class="right">{fmt(r2)}</td>'
            f'<td class="right">{fmt(r3) if k >= 3 else "—"}</td>'
            f'</tr>'
        )

    body_html = f"""
<div class="formula-strip">
  <div class="formula-row">
    <span><strong>康托展开（0 基序号）：</strong>$r_0 = \\sum_{{i=1}}^{{n-1}} c_i(n-i)! = c_1(n-1)! + c_2(n-2)! + \\cdots + c_{{n-1}}1!$（$c_i$ = 第 $i$ 位右侧比它小的个数；1 基序号 $=r_0+1$）</span>
  </div>
  <div class="formula-row">
    <span><strong>PPT 1 原例 <code>839647521</code> 3 秒相加（查下表绿格）：</strong>$c=(7,2,6,4,2,3,2,1,0)\\Rightarrow 282,240+10,080+4,320+480+48+18+4+1 = \\mathbf{{297,191}}$（1 基第 <strong>297,192</strong> 个）</span>
  </div>
</div>

<div class="panel">
  <div class="panel-head">
    <span class="panel-title">表 1 · 康托展开 $c\\cdot k!$ 倍数核心大表（$k=1\\text{{–}}9,\;c=1\\text{{–}}k$；绿格即 <code>839647521</code>）</span>
    <span class="panel-note">顺算相加；反算找不超余数最大格</span>
  </div>
  <div class="panel-body" style="padding:1.2mm 1.4mm;">
    <table class="data-tbl lg">
      <thead>
        <tr>
          <th style="width:5%;">$k$</th>
          <th class="right" style="width:9%;">$k!$</th>
          <th class="right">$c=1$</th><th class="right">$c=2$</th><th class="right">$c=3$</th><th class="right">$c=4$</th>
          <th class="right">$c=5$</th><th class="right">$c=6$</th><th class="right">$c=7$</th><th class="right">$c=8$</th><th class="right">$c=9$</th>
        </tr>
      </thead>
      <tbody>{"".join(cantor_rows)}</tbody>
    </table>
  </div>
</div>

<div class="panel">
  <div class="panel-head">
    <span class="panel-title">表 2 · PPT 1 四种全排列生成算法 $n=3$ 全部 6 步对照表 + 「下一步」3 步口诀</span>
    <span class="panel-note">Python 实时模拟校验 4 列恰生 6 排列</span>
  </div>
  <div class="panel-body" style="padding:1.2mm 1.4mm; display:flex; flex-direction:column; gap:1.6mm;">
    <table class="data-tbl">
      <thead>
        <tr>
          <th style="width:7%;">序号</th>
          <th style="width:23%;">① 字典序法（中介数 $c_1c_2$）</th>
          <th style="width:23%;">② 递增进位制（右逢2次逢3）</th>
          <th style="width:23%;">③ 递减进位制（右逢3次逢2）</th>
          <th style="width:24%;">④ 邻位对换法 SJT（活动箭头）</th>
        </tr>
      </thead>
      <tbody>{"".join(alg_rows)}</tbody>
    </table>
    <div class="grid-4" style="gap:1.5mm; font-size:6.9pt; line-height:1.32;">
      <div class="callout" style="padding:1mm 1.4mm;"><strong>① 字典序下一步：</strong>1) 从右找首个 $p_i\\lt p_{{i+1}}$；2) 右侧找最小 $p_j\\gt p_i$ 互换；3) 将 $p_{{i+1..n}}$ 翻转升序。</div>
      <div class="callout" style="padding:1mm 1.4mm;"><strong>② 递增进位制：</strong>1) 中介数末位 $+1$，自右向左逢 $2,3,\\dots,n$ 进位；2) 从大到小放数 $k$ 于右起第 $a_{{k-1}}+1$ 空位。</div>
      <div class="callout" style="padding:1mm 1.4mm;"><strong>③ 递减进位制：</strong>1) 中介数末位 $+1$，自右向左逢 $n,n-1,\\dots,2$ 进位；2) 同样从大到小放数 $k$ 于右起第 $b_{{k-1}}+1$ 空位。</div>
      <div class="callout" style="padding:1mm 1.4mm;"><strong>④ 邻位对换 SJT：</strong>1) 找箭头指向更小邻元的最大活动数 $m$；2) $m$ 与所指邻元互换；3) 所有 $\\gt m$ 的数箭头反向。</div>
    </div>
  </div>
</div>

<div class="grid-2" style="gap:1.8mm;">
  <div class="panel">
    <div class="panel-head">
      <span class="panel-title">表 3A · 小于 $10^k$ 含 1 / 含 0 / 恰 $r$ 个 1</span>
      <span class="panel-note">黄行=PPT1 原题</span>
    </div>
    <div class="panel-body" style="padding:1mm 1.3mm; display:flex; flex-direction:column; gap:1.2mm;">
      <table class="data-tbl sm">
        <thead>
          <tr>
            <th>上限</th><th class="right">含 1 ($10^k-9^k$)</th><th class="right">含 0 (分位数!)</th>
            <th class="right">恰 1 个 1</th><th class="right">恰 2 个 1</th><th class="right">恰 3 个 1</th>
          </tr>
        </thead>
        <tbody>{"".join(dig_rows)}</tbody>
      </table>
      <div style="font-size:6.9pt; line-height:1.32; background:#fff1f2; border:0.5pt solid #fda4af; border-radius:1mm; padding:0.9mm 1.3mm;">
        <strong style="color:#be123c;">含 0 高危坑：</strong>不含 0 严禁写 $9^k-1$！须按位数分类求和：$\\sum_{{j=1}}^k 9^j=9+9^2+\\cdots+9^k=\\frac{{9(9^k-1)}}{{8}}$；恰含 $r$ 个 1 $=\\binom{{k}}{{r}}9^{{k-r}}$（$r\\ge 1$ 无需减全零串）。
      </div>
    </div>
  </div>

  <div class="panel">
    <div class="panel-head">
      <span class="panel-title">表 3B · $[1,N]$ 取 3 不同数和被 $m$ 整除</span>
      <span class="panel-note">设 $N=mq$</span>
    </div>
    <div class="panel-body" style="padding:1mm 1.3mm; display:flex; flex-direction:column; gap:1.2mm; justify-content:space-between;">
      <table class="data-tbl sm">
        <thead>
          <tr><th style="width:12%;">$m$</th><th class="left" style="width:42%;">合法余数多重集（和 $\\equiv 0$）</th><th class="left" style="width:46%;">精确通用公式（每类 $q=N/m$）</th></tr>
        </thead>
        <tbody>
          <tr style="background:#dcfce7;">
            <td class="row-head">$m=3$</td>
            <td class="left"><code>000, 111, 222</code>；<code>012</code></td>
            <td class="left">$3\\binom{{q}}{{3}}+q^3$</td>
          </tr>
          <tr>
            <td class="row-head">$m=4$</td>
            <td class="left"><code>000</code>；<code>022,112,332</code>；<code>013</code></td>
            <td class="left">$\\binom{{q}}{{3}}+3q\\binom{{q}}{{2}}+q^3$</td>
          </tr>
          <tr>
            <td class="row-head">$m=5$</td>
            <td class="left"><code>000</code>；<code>113,221,334,442</code>；<code>014,023</code></td>
            <td class="left">$\\binom{{q}}{{3}}+4q\\binom{{q}}{{2}}+2q^3$</td>
          </tr>
        </tbody>
      </table>
      <div class="callout gold" style="padding:0.9mm 1.3mm; font-size:6.9pt; line-height:1.32;">
        <strong>PPT 1 原题精确核对（$[1,300]$ 取 3 不同数和被 3 整除）：</strong><br/>
        $q=300/3=100\\Rightarrow 3\\binom{{100}}{{3}}+100^3 = 3\\times 161,700 + 1,000,000 = \\mathbf{{1,485,100}}$！（若 $N$ 非 $m$ 倍数，把 $q$ 换为各余类实际大小 $q_0,q_1,\\dots,q_{{m-1}}$ 逐项代 $\\binom{{q_r}}{{3}}, q_a\\binom{{q_b}}{{2}}, q_a q_b q_c$ 即可。）
      </div>
    </div>
  </div>
</div>
"""
    return {
        "page_num": 22,
        "id": "p3-cantor",
        "part": "part-3",
        "title": "康托展开 c·k! · 四算法 · 含0含1与残差",
        "toc_title": "康托展开 c·k! 倍数表 + 四种全排列算法 + 含0含1/残差",
        "toc_short": "839647521→297,191 / 字典·进位·SJT / 1,485,100",
        "subtitle": "c·k! 免手算大表 · 字典/进位/SJT · 数字与余数",
        "body_html": body_html,
    }


# ==============================================================================
# Public Entry Point
# ==============================================================================


def generate_pages() -> list[dict[str, Any]]:
    run_all_assertions()
    pages = [
        build_p16_derange(),
        build_p17_menage(),
        build_p18_substr(),
        build_p19_trees(),
        build_p20_partitions(),
        build_p21_lattice(),
        build_p22_cantor(),
    ]
    nums = [int(p["page_num"]) for p in pages]
    assert nums == list(range(16, 23)), f"页码必须严格为 16..22，实际={nums}"
    required_keys = {"page_num", "id", "part", "title", "toc_title", "toc_short", "subtitle", "body_html"}
    for p in pages:
        missing = required_keys - set(p.keys())
        assert not missing, f"p.{p.get('page_num')} 缺少字段: {missing}"
    return pages


if __name__ == "__main__":
    generated = generate_pages()
    print(f"✅ gen_part2_part3.py 全部数学 assert 与 7 页契约验收通过！共生成 {len(generated)} 页：")
    for pg in generated:
        print(f"  p.{pg['page_num']} [{pg['part']}] ({pg['id']}) — {pg['title']} ({len(pg['body_html']):,} chars)")
