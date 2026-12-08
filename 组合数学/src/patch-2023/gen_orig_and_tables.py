#!/usr/bin/env python3
"""生成《组合数学 2023 真题超详精解与五大盲区押题补丁》第 1–9 页。

- p.1–p.4 (theme-orig): 2023 真题全 10 题超详精解（矢量图 + 双法互验 + 逐项手算表）
- p.5–p.9 (theme-tbl):  五大高频盲区暴力速查周期表（Python 100% 暴力/精确交叉验算）

严格兼容 Python 3.9+。所有含 LaTeX 的模板均采用 raw string + 显式占位替换，彻底杜绝反斜杠转义或花括号冲突。
"""

from __future__ import annotations

from collections import Counter
from fractions import Fraction
from functools import lru_cache
import itertools
import math
from typing import Any


# ============================================================================
# 精确数学计算引擎（供页面生成与独立暴力 assert 交叉验算共用）
# ============================================================================


def calc_2023_01_club_assignment() -> tuple[list[tuple[str, str, str, str]], list[int], int]:
    """2023-01: 甲禁美, 乙禁美音, 丙禁音, 丁禁舞体."""
    clubs = ["美", "音", "舞", "体"]
    forb = {
        0: {"美"},
        1: {"美", "音"},
        2: {"音"},
        3: {"舞", "体"},
    }
    valid: list[tuple[str, str, str, str]] = []
    for perm in itertools.permutations(clubs):
        if all(perm[i] not in forb[i] for i in range(4)):
            valid.append(perm)
    r_coeffs = [1, 6, 10, 4, 0]
    n0 = sum(((-1) ** k) * r_coeffs[k] * math.factorial(4 - k) for k in range(5))
    return valid, r_coeffs, n0


def calc_2023_04_weights(weights: list[int]) -> tuple[dict[int, int], dict[int, int]]:
    """计算单盘子集母函数 ∏(1+x^w) 与天平双盘母函数 ∏(x^-w+1+x^w) 正幂展开."""
    single: Counter[int] = Counter({0: 1})
    for w in weights:
        nxt = Counter(single)
        for k, v in single.items():
            nxt[k + w] += v
        single = nxt

    double: Counter[int] = Counter({0: 1})
    for w in weights:
        nxt2: Counter[int] = Counter()
        for k, v in double.items():
            nxt2[k - w] += v
            nxt2[k] += v
            nxt2[k + w] += v
        double = nxt2

    return dict(sorted(single.items())), {k: v for k, v in sorted(double.items()) if k > 0}


def calc_balanced_ternary(target: int, weights: tuple[int, ...] = (27, 9, 3, 1)) -> str:
    """将 1..40 唯一表示为 {27, 9, 3, 1} 的有符号和（平衡三进制称法）."""
    n = target
    signs: dict[int, int] = {}
    for w in reversed(weights):
        rem = n % 3
        if rem == 0:
            signs[w] = 0
            n //= 3
        elif rem == 1:
            signs[w] = 1
            n = (n - 1) // 3
        else:
            signs[w] = -1
            n = (n + 1) // 3
    assert n == 0
    assert sum(w * s for w, s in signs.items()) == target
    parts: list[str] = []
    for w in weights:
        s = signs[w]
        if s == 0:
            continue
        if not parts:
            parts.append(str(w) if s > 0 else f"-{w}")
        else:
            parts.append(f"+{w}" if s > 0 else f"-{w}")
    return "".join(parts)


def calc_2023_05_cantor(perm: list[int]) -> tuple[list[dict[str, Any]], int, int, list[int]]:
    """康托逐位展开（返回每步详情、0基序号、1基序号、下一个排列）."""
    n = len(perm)
    pool = sorted(perm)
    rows: list[dict[str, Any]] = []
    cum = 0
    for idx, val in enumerate(perm, start=1):
        smaller = [x for x in pool if x < val]
        ci = len(smaller)
        fact = math.factorial(n - idx)
        prod = ci * fact
        cum += prod
        rows.append(
            {
                "i": idx,
                "p": val,
                "pool": list(pool),
                "smaller": smaller,
                "ci": ci,
                "rem": n - idx,
                "fact": fact,
                "prod": prod,
                "cum": cum,
            }
        )
        pool.remove(val)

    nxt = list(perm)
    pivot = n - 2
    while pivot >= 0 and nxt[pivot] >= nxt[pivot + 1]:
        pivot -= 1
    if pivot >= 0:
        j = n - 1
        while nxt[j] <= nxt[pivot]:
            j -= 1
        nxt[pivot], nxt[j] = nxt[j], nxt[pivot]
        nxt[pivot + 1 :] = reversed(nxt[pivot + 1 :])
    return rows, cum, cum + 1, nxt


def calc_inverse_cantor(rank_1based: int, n: int = 9) -> tuple[list[int], list[tuple[int, int, int, int, int]]]:
    """逆康托展开：由 1 基序号还原排列，并返回每步 (rem_in, fact, q, r, picked)."""
    rem = rank_1based - 1
    pool = list(range(1, n + 1))
    out: list[int] = []
    steps: list[tuple[int, int, int, int, int]] = []
    for k in range(n - 1, -1, -1):
        f = math.factorial(k)
        q, r = divmod(rem, f)
        picked = pool.pop(q)
        out.append(picked)
        steps.append((rem, f, q, r, picked))
        rem = r
    return out, steps


def calc_samecolor_pairs(m: int) -> dict[str, Any]:
    """m 种颜色各 2 个相同球同色不相邻（直线、标号圆桌、无编号圆桌旋转去重、夫妻不同人）."""
    lin_terms: list[int] = []
    for k in range(m + 1):
        val = math.comb(m, k) * math.factorial(2 * m - k) // (2 ** (m - k))
        lin_terms.append(((-1) ** k) * val)
    lin_total = sum(lin_terms)

    circ_labeled = 0
    for k in range(m + 1):
        val = math.comb(m, k) * (2 * m * math.factorial(2 * m - k - 1)) // (2 ** (m - k))
        circ_labeled += ((-1) ** k) * val
    assert (circ_labeled + math.factorial(m)) % (2 * m) == 0
    circ_rot = (circ_labeled + math.factorial(m)) // (2 * m)

    return {
        "m": m,
        "total_perm": math.factorial(2 * m) // (2**m),
        "lin_terms": lin_terms,
        "lin_total": lin_total,
        "circ_labeled": circ_labeled,
        "circ_rot": circ_rot,
        "couples_lin": lin_total * (2**m),
        "couples_circ_labeled": circ_labeled * (2**m),
        "couples_circ_rot": (circ_labeled * (2**m)) // (2 * m),
    }


def calc_multiset_no_adj_dp(counts: tuple[int, ...]) -> int:
    """DP 精确计算任意多重集（同色不相邻）直线排列数."""
    @lru_cache(maxsize=None)
    def dfs(last: int, rem: tuple[int, ...]) -> int:
        if sum(rem) == 0:
            return 1
        ans = 0
        for idx, c in enumerate(rem):
            if c > 0 and idx != last:
                nxt = list(rem)
                nxt[idx] -= 1
                ans += dfs(idx, tuple(nxt))
        return ans

    return dfs(-1, tuple(counts))


def calc_multiset_no_adj_laguerre(counts: tuple[int, ...]) -> int:
    """Laguerre 多项式容斥法精确计算任意多重集直线同色不相邻排列数."""
    def poly_mul(a: list[Fraction], b: list[Fraction]) -> list[Fraction]:
        res = [Fraction(0)] * (len(a) + len(b) - 1)
        for i, x in enumerate(a):
            for j, y in enumerate(b):
                res[i + j] += x * y
        return res

    poly = [Fraction(1)]
    for n in counts:
        q = [Fraction(0)] * (n + 1)
        for j in range(1, n + 1):
            q[j] = Fraction(((-1) ** (n - j)) * math.comb(n - 1, j - 1), math.factorial(j))
        poly = poly_mul(poly, q)
    ans = sum(coeff * math.factorial(deg) for deg, coeff in enumerate(poly))
    assert ans.denominator == 1
    return int(ans)


def calc_digit_sum_caps(limit: int) -> dict[int, int]:
    """统计 1..limit 各数位和张数容量 C_s."""
    cnt: Counter[int] = Counter()
    for x in range(1, limit + 1):
        s = 0
        v = x
        while v:
            s += v % 10
            v //= 10
        cnt[s] += 1
    return dict(sorted(cnt.items()))


def calc_pigeonhole_min(caps: dict[int, int], k: int) -> int:
    """不均匀抽屉最不利公式 N_min = 1 + sum min(C_s, k-1)."""
    return 1 + sum(min(c, k - 1) for c in caps.values())


SIMPLE_KEYPAD_FORB: dict[tuple[int, int], int] = {
    (1, 9): 5,
    (9, 1): 5,
    (2, 8): 5,
    (8, 2): 5,
    (3, 7): 5,
    (7, 3): 5,
    (4, 6): 5,
    (6, 4): 5,
}

ANDROID_KEYPAD_FORB: dict[tuple[int, int], int] = {
    **SIMPLE_KEYPAD_FORB,
    (1, 3): 2,
    (3, 1): 2,
    (1, 7): 4,
    (7, 1): 4,
    (3, 9): 6,
    (9, 3): 6,
    (7, 9): 8,
    (9, 7): 8,
}


def calc_keypad_counts(length: int, forb: dict[tuple[int, int], int]) -> dict[str, Any]:
    """暴力遍历 P(9, length) 统计合法序列总数、按 5 的位置分解、按首键类型分解."""
    total = 0
    by_five: Counter[int] = Counter()
    by_first: Counter[str] = Counter()
    for perm in itertools.permutations(range(1, 10), length):
        seen = {perm[0]}
        ok = True
        for i in range(length - 1):
            mid = forb.get((perm[i], perm[i + 1]))
            if mid is not None and mid not in seen:
                ok = False
                break
            seen.add(perm[i + 1])
        if ok:
            total += 1
            if 5 not in perm:
                by_five[0] += 1
            else:
                by_five[perm.index(5) + 1] += 1
            if perm[0] in (1, 3, 7, 9):
                by_first["corner"] += 1
            elif perm[0] in (2, 4, 6, 8):
                by_first["edge"] += 1
            else:
                by_first["center"] += 1
    return {
        "L": length,
        "perm_all": math.perm(9, length),
        "total": total,
        "by_five": dict(sorted(by_five.items())),
        "by_first": dict(by_first),
    }


def calc_android_all_lengths() -> list[tuple[int, int, int, int, int]]:
    """位掩码 DP 精确计算安卓九宫格锁 L=1..9 各首键类型与总数."""
    @lru_cache(maxsize=None)
    def dfs(last: int, mask: int, rem: int) -> int:
        if rem == 0:
            return 1
        ans = 0
        for nxt in range(1, 10):
            bit = 1 << (nxt - 1)
            if mask & bit:
                continue
            mid = ANDROID_KEYPAD_FORB.get((last, nxt))
            if mid is not None and not (mask & (1 << (mid - 1))):
                continue
            ans += dfs(nxt, mask | bit, rem - 1)
        return ans

    out: list[tuple[int, int, int, int, int]] = []
    for L in range(1, 10):
        n1 = dfs(1, 1 << 0, L - 1)
        n2 = dfs(2, 1 << 1, L - 1)
        n5 = dfs(5, 1 << 4, L - 1)
        out.append((L, n1, n2, n5, 4 * n1 + 4 * n2 + n5))
    return out


def _fmt_poly(coeffs: dict[int, int], hi_multi: bool = True) -> str:
    """将单盘多项式系数格式化为紧凑 HTML（支持标红重系数）."""
    parts: list[str] = []
    for deg, c in sorted(coeffs.items()):
        if c == 0:
            continue
        if deg == 0:
            parts.append("1")
        elif deg == 1:
            parts.append("x" if c == 1 else f'<span class="red-hi">{c}x</span>')
        else:
            if c == 1:
                parts.append(f"x<sup>{deg}</sup>")
            elif hi_multi:
                parts.append(f'<span class="red-hi">{c}x<sup>{deg}</sup></span>')
            else:
                parts.append(f"{c}x<sup>{deg}</sup>")
    return " + ".join(parts)


def _fill(tmpl: str, mapping: dict[str, str]) -> str:
    out = tmpl
    for k, v in mapping.items():
        out = out.replace(k, v)
    return out


# ============================================================================
# 矢量 SVG 绘制函数
# ============================================================================


def _svg_rook_board_2023_01() -> str:
    """2023-01 重排后的 4×4 禁格棋盘矢量 SVG（清晰标出 C1 与 C2 两个独立分块）."""
    rows = ["甲", "乙", "丙", "丁"]
    cols = ["美", "音", "舞", "体"]
    c1_cells = {(0, 0), (1, 0), (1, 1), (2, 1)}
    c2_cells = {(3, 2), (3, 3)}
    cell = 28
    x0, y0 = 26, 22
    w, h = x0 + 4 * cell + 8, y0 + 4 * cell + 22
    elems = [
        f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" '
        f'style="display:block;flex:0 0 auto;">',
        f'<rect x="0" y="0" width="{w}" height="{h}" rx="5" fill="#ffffff" stroke="#fecdd3" stroke-width="1"/>',
    ]
    for c, name in enumerate(cols):
        cx = x0 + c * cell + cell / 2
        elems.append(
            f'<text x="{cx}" y="15" text-anchor="middle" font-size="9.5" font-weight="800" fill="#0f172a">{name}</text>'
        )
    for r, name in enumerate(rows):
        cy = y0 + r * cell + cell / 2 + 3.5
        elems.append(
            f'<text x="13" y="{cy}" text-anchor="middle" font-size="9.5" font-weight="800" fill="#0f172a">{name}</text>'
        )
        for c in range(4):
            rx = x0 + c * cell
            ry = y0 + r * cell
            if (r, c) in c1_cells:
                fill, stroke, sym, tcol = "#fda4af", "#be123c", "×", "#881337"
            elif (r, c) in c2_cells:
                fill, stroke, sym, tcol = "#bfdbfe", "#1d4ed8", "×", "#1e3a8a"
            else:
                fill, stroke, sym, tcol = "#f8fafc", "#cbd5e1", "○", "#94a3b8"
            elems.append(
                f'<rect x="{rx}" y="{ry}" width="{cell}" height="{cell}" fill="{fill}" stroke="{stroke}" stroke-width="0.9"/>'
            )
            elems.append(
                f'<text x="{rx + cell/2}" y="{ry + cell/2 + 3.8}" text-anchor="middle" '
                f'font-size="11.5" font-weight="900" fill="{tcol}">{sym}</text>'
            )
    elems.append(
        f'<rect x="{x0 - 1.5}" y="{y0 - 1.5}" width="{2*cell + 3}" height="{3*cell + 3}" '
        f'fill="none" stroke="#9f1239" stroke-width="1.6" stroke-dasharray="3,2"/>'
    )
    elems.append(
        f'<rect x="{x0 + 2*cell - 1.5}" y="{y0 + 3*cell - 1.5}" width="{2*cell + 3}" height="{cell + 3}" '
        f'fill="none" stroke="#1d4ed8" stroke-width="1.6" stroke-dasharray="3,2"/>'
    )
    ly = y0 + 4 * cell + 14
    elems.append(
        f'<text x="{x0}" y="{ly}" font-size="8.4" font-weight="800" fill="#9f1239">■ C₁(4禁格)</text>'
    )
    elems.append(
        f'<text x="{x0 + 58}" y="{ly}" font-size="8.4" font-weight="800" fill="#1d4ed8">■ C₂(2禁格)</text>'
    )
    elems.append("</svg>")
    return "".join(elems)


def _svg_venn_2023_02() -> str:
    """2023-02 三集合容斥韦恩图矢量 SVG（标出 T1 / T2 / T3×3 重叠）."""
    w, h = 154, 124
    return (
        f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" '
        f'style="display:block;flex:0 0 auto;">'
        f'<rect x="0" y="0" width="{w}" height="{h}" rx="5" fill="#ffffff" stroke="#fecdd3" stroke-width="1"/>'
        f'<circle cx="77" cy="44" r="33" fill="#fecdd3" fill-opacity="0.45" stroke="#be123c" stroke-width="1.2"/>'
        f'<circle cx="53" cy="78" r="33" fill="#bfdbfe" fill-opacity="0.45" stroke="#1d4ed8" stroke-width="1.2"/>'
        f'<circle cx="101" cy="78" r="33" fill="#bbf7d0" fill-opacity="0.45" stroke="#15803d" stroke-width="1.2"/>'
        f'<text x="77" y="23" text-anchor="middle" font-size="8.8" font-weight="800" fill="#881337">篮 A(18)</text>'
        f'<text x="42" y="94" text-anchor="middle" font-size="8.3" font-weight="800" fill="#1e3a8a">足 B(15)</text>'
        f'<text x="112" y="94" text-anchor="middle" font-size="8.3" font-weight="800" fill="#166534">羽 C(12)</text>'
        f'<text x="56" y="56" text-anchor="middle" font-size="8.2" font-weight="800" fill="#0f172a">x₁</text>'
        f'<text x="98" y="56" text-anchor="middle" font-size="8.2" font-weight="800" fill="#0f172a">x₂</text>'
        f'<text x="77" y="90" text-anchor="middle" font-size="8.2" font-weight="800" fill="#0f172a">x₃</text>'
        f'<circle cx="77" cy="66" r="10.8" fill="#fff1f2" stroke="#9f1239" stroke-width="1.3"/>'
        f'<text x="77" y="69.5" text-anchor="middle" font-size="9.8" font-weight="900" fill="#9f1239">5</text>'
        f'<text x="77" y="118" text-anchor="middle" font-size="7.8" font-weight="800" fill="#9f1239">'
        f'Σ两两交 = (x₁+x₂+x₃) + 3×5</text>'
        f"</svg>"
    )


def _svg_keypad(mode: str = "simple", size: int = 148) -> str:
    """九宫格矢量 SVG：mode='simple' 为 2023-10 四条过中心禁对；mode='android' 再加四边四条禁对."""
    pos = {
        1: (32, 30),
        2: (74, 30),
        3: (116, 30),
        4: (32, 72),
        5: (74, 72),
        6: (116, 72),
        7: (32, 114),
        8: (74, 114),
        9: (116, 114),
    }
    w, h = 148, 146
    border = "#fecdd3" if mode == "simple" else "#bfdbfe"
    elems = [
        f'<svg width="{size}" height="{round(size * h / w)}" viewBox="0 0 {w} {h}" '
        f'xmlns="http://www.w3.org/2000/svg" style="display:block;flex:0 0 auto;">',
        f'<rect x="0" y="0" width="{w}" height="{h}" rx="6" fill="#ffffff" stroke="{border}" stroke-width="1"/>',
    ]
    for a, b in [(1, 9), (2, 8), (3, 7), (4, 6)]:
        x1, y1 = pos[a]
        x2, y2 = pos[b]
        elems.append(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#e11d48" '
            f'stroke-width="1.6" stroke-dasharray="3.2,2.2"/>'
        )
    if mode == "android":
        for a, b in [(1, 3), (1, 7), (3, 9), (7, 9)]:
            x1, y1 = pos[a]
            x2, y2 = pos[b]
            elems.append(
                f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#1d4ed8" '
                f'stroke-width="1.6" stroke-dasharray="3.2,2.2"/>'
            )
    for k, (cx, cy) in pos.items():
        if k == 5:
            fill, stroke, tcol = "#9f1239", "#7f1030", "#ffffff"
        elif mode == "android" and k in (2, 4, 6, 8):
            fill, stroke, tcol = "#eff6ff", "#1d4ed8", "#1e3a8a"
        else:
            fill, stroke, tcol = "#f8fafc", "#334155", "#0f172a"
        elems.append(
            f'<circle cx="{cx}" cy="{cy}" r="12.5" fill="{fill}" stroke="{stroke}" stroke-width="1.3"/>'
        )
        elems.append(
            f'<text x="{cx}" y="{cy + 4}" text-anchor="middle" font-size="11.5" font-weight="900" fill="{tcol}">{k}</text>'
        )
    cap = "红虚线：5按下前禁连4对" if mode == "simple" else "红4对(过5) + 蓝4对(过2/4/6/8)"
    cap_col = "#9f1239" if mode == "simple" else "#1d4ed8"
    elems.append(
        f'<text x="74" y="139" text-anchor="middle" font-size="7.8" font-weight="800" fill="{cap_col}">{cap}</text>'
    )
    elems.append("</svg>")
    return "".join(elems)


# ============================================================================
# p.1 – p.4：2023 真题全 10 题超详精解 (theme-orig)
# ============================================================================


def _page_01_orig() -> dict[str, Any]:
    tmpl = r"""
<article class="pcard">
  <div class="pcard-head">
    <div class="pcard-head-l">
      <span class="pid-chip">2023-01</span>
      <span class="ptitle">兴趣社团分配（禁位排列 / 棋盘多项式）</span>
      <span class="ptag">Ch6 · 禁位双射</span>
    </div>
    <span class="pans-box">答案：4 种</span>
  </div>
  <div class="pcard-body">
    <div class="p-stmt"><strong>原题</strong>：甲、乙、丙、丁 4 人参加音乐、美术、舞蹈、体育 4 个社团（一一对应）。已知<strong>甲禁美，乙禁美音，丙禁音，丁禁舞体</strong>，求每位同学都能参加擅长社团的安排方案数。</div>
    <div class="p-split">
      __SVG_BOARD__
      <div class="p-steps">
        <p><strong>方法一（标准棋盘多项式 · 式 6.4+6.5）</strong>：把行列重排为（甲乙丙|丁）×（美音|舞体），6 个禁格裂为互不共行共列的两独立子块 $C_1$ 与 $C_2$：</p>
        <ol>
          <li><strong>块 $C_1$</strong>（甲美、乙美、乙音、丙音，4 禁格）：0 子 $=1$；1 子 $=4$；2 子需不同行同列，仅 <code>(甲美,乙音)</code> 与 <code>(甲美,丙音)</code>（因乙美与乙音同行、乙音与丙音同列均冲突）共 $2$ 种；3 子 $=0 \implies R(C_1,x)=1+4x+2x^2$。</li>
          <li><strong>块 $C_2$</strong>（丁舞、丁体，同行 2 禁格）：最多放 1 子 $\implies R(C_2,x)=1+2x$。</li>
          <li><strong>乘积展开</strong>：$R(C,x)=(1+4x+2x^2)(1+2x)=1+(4+2)x+(2+8)x^2+4x^3=1+6x+10x^2+4x^3$（系数组 $r_0=1,r_1=6,r_2=10,r_3=4,r_4=0$）。</li>
          <li><strong>容斥逐项手算</strong>：$N_0=\sum_{k=0}^{4}(-1)^k r_k(4-k)!=1\cdot 24 - 6\cdot 6 + 10\cdot 2 - 4\cdot 1 + 0 = 24 - 36 + 20 - 4 = \mathbf{4}$。</li>
        </ol>
      </div>
    </div>
    <table class="data-tbl xs">
      <thead>
        <tr>
          <th style="width:18%;">方法二 · 4 组完整方案</th>
          <th>甲（禁美）</th><th>乙（禁美音）</th><th>丙（禁音）</th><th>丁（禁舞体）</th>
          <th class="left" style="width:30%;">分类推导与禁位复核</th>
        </tr>
      </thead>
      <tbody>
        <tr><td class="row-head">方案 ①（丁=美）</td><td>音</td><td>舞</td><td>体</td><td><strong>美</strong></td><td class="left">丁选美后甲必音，乙/丙分舞体 2 种</td></tr>
        <tr><td class="row-head">方案 ②（丁=美）</td><td>音</td><td>体</td><td>舞</td><td><strong>美</strong></td><td class="left">全部 4 人均避开禁格 ✓</td></tr>
        <tr><td class="row-head">方案 ③（丁=音）</td><td>体</td><td>舞</td><td>美</td><td><strong>音</strong></td><td class="left">丁选音后甲禁美故丙必美，甲/乙分舞体</td></tr>
        <tr><td class="row-head">方案 ④（丁=音）</td><td>舞</td><td>体</td><td>美</td><td><strong>音</strong></td><td class="left">两类互斥穷尽：$2+2=\mathbf{4}$ 种 ✓</td></tr>
      </tbody>
    </table>
  </div>
</article>

<article class="pcard">
  <div class="pcard-head">
    <div class="pcard-head-l">
      <span class="pid-chip">2023-02</span>
      <span class="ptitle">社团人数与容斥反求「恰好两项」</span>
      <span class="ptag">Ch5 · 三集合反求</span>
    </div>
    <span class="pans-box">答案：5 人</span>
  </div>
  <div class="pcard-body">
    <div class="p-stmt"><strong>原题</strong>：全班 30 人每人至少参加 1 个俱乐部：篮球 18 人、足球 15 人、羽毛球 12 人，已知 5 人同时参加 3 个，求<strong>恰好参加 2 个</strong>俱乐部的人数。</div>
    <div class="p-split">
      __SVG_VENN__
      <div class="p-steps">
        <p><strong>方法一（标准容斥展开，说透 $3\times 5$ 来源）</strong>：设恰 1/2/3 项人数为 $T_1,T_2,T_3$，令 $T_2=x_1+x_2+x_3=x$，已知 $U=|A\cup B\cup C|=30$，$T_3=|A\cap B\cap C|=5$。</p>
        <p>三交区 5 人在 $A\cap B, B\cap C, C\cap A$ 中各计 1 次，故两两交之和 $\sum|A\cap B|=(x_1+5)+(x_2+5)+(x_3+5)=x+3\times 5=x+15$。</p>
        <p>代入 $|A\cup B\cup C|=\sum|A|-\sum|A\cap B|+|A\cap B\cap C|$：</p>
        <p style="margin-left:3mm;">$30=(18+15+12)-(x+15)+5=45-x-15+5=35-x \implies x=35-30=\mathbf{5}$。</p>
        <p><strong>方法二（3 秒黄金恒等式秒杀 · 详见 p.6）</strong>：由 $S_1-U=T_2+2T_3$，立得 $T_2=(45-30)-2\times 5=15-10=\mathbf{5}$。</p>
      </div>
    </div>
    <div class="p-check"><strong>全口径反代验算 + 常见变式</strong>：恰 1 项 $T_1=U-T_2-T_3=30-5-5=\mathbf{20}$ 人 $\Rightarrow$ 人数和 $20+5+5=30$ ✓，人次和 $1\times 20+2\times 5+3\times 5=45=18+15+12$ ✓。<strong>若改为「有 3 人三项都不参加」</strong>：先扣 $T_0$ 得 $U=30-3=27$，立刻出 $T_2=(45-27)-10=8$！<strong>高危错坑</strong>：漏减 $3\times 5$ 会误得 $x=20$！</div>
  </div>
</article>

<article class="pcard">
  <div class="pcard-head">
    <div class="pcard-head-l">
      <span class="pid-chip">2023-03</span>
      <span class="ptitle">奖券 1–3000 数位和鸽巢（不均匀抽屉）</span>
      <span class="ptag">Ch1 · 边缘小抽屉</span>
    </div>
    <span class="pans-box">答案：1400 元（140 张）</span>
  </div>
  <div class="pcard-body">
    <div class="p-stmt"><strong>原题</strong>：买 10 元年货赠 1 张奖券，编号 $1\text{–}3000$ 共 3000 张。集齐 6 张数位和相等即可领奖，求保证领奖的最少消费金额。</div>
    <div class="p-steps">
      <p><strong>Step 1（确定全部抽屉）</strong>：最小数位和 $s(1)=1$；最大数位和 $s(2999)=2+9+9+9=29$（注意 $s(3000)=3$），故 $s=1\text{–}29$ 共 <strong>29 个抽屉</strong>。</p>
      <p><strong>Step 2（逐一穷举容量不足 $k-1=5$ 的全部 3 个小抽屉，并举证相邻抽屉 $\ge 5$）</strong>：</p>
    </div>
    <table class="data-tbl xs">
      <thead>
        <tr>
          <th style="width:14%;">抽屉分段</th>
          <th style="width:10%;">抽屉个数</th>
          <th class="left" style="width:48%;">全部编号明细 / 达标举证</th>
          <th style="width:12%;">容量 $C_s$</th>
          <th style="width:16%;">最不利上限 $\min(C_s,5)$</th>
        </tr>
      </thead>
      <tbody>
        <tr class="hi-row"><td class="row-head">$s=1$</td><td>1 个</td><td class="left mono">1, 10, 100, 1000（全部 4 张）</td><td class="red-hi">4 张</td><td class="red-hi">全取 4 张</td></tr>
        <tr><td class="row-head">$s=2\text{–}27$</td><td>26 个</td><td class="left mono">例 s=2: 2,11,20,101,110,200,1001,1010,1100,2000 (10张); s=27: 999,1899,1989,1998,2799… (10张)</td><td>均 $\ge 10$ 张</td><td>$26\times 5 = \mathbf{130}$ 张</td></tr>
        <tr class="hi-row"><td class="row-head">$s=28$</td><td>1 个</td><td class="left mono">1999, 2899, 2989, 2998（全部 4 张）</td><td class="red-hi">4 张</td><td class="red-hi">全取 4 张</td></tr>
        <tr class="hi-row"><td class="row-head">$s=29$</td><td>1 个</td><td class="left mono">2999（全部 1 张）</td><td class="red-hi">1 张</td><td class="red-hi">全取 1 张</td></tr>
      </tbody>
    </table>
    <div class="p-steps">
      <p><strong>Step 3（最不利手算与金额换算）</strong>：$N_{\max}=\sum_{s=1}^{29}\min(C_s,5)=130+4+4+1=139\text{ 张} \implies N_{\min}=139+1=\mathbf{140\text{ 张}} \implies 140\times 10=\mathbf{1400\text{ 元}}$。</p>
    </div>
    <div class="p-check warn"><strong>双重失分警戒</strong>：① 忽略边缘小抽屉硬套 $5\times 29+1=146$ 张（错！$s=1,28,29$ 根本凑不满 5 张）；② 算完 140 张忘了乘单价 10 元/张（全套 $1\text{–}999$ 至 $1\text{–}9999$ 容量矩阵见 p.7）。</div>
  </div>
</article>
"""
    body = _fill(
        tmpl,
        {
            "__SVG_BOARD__": _svg_rook_board_2023_01(),
            "__SVG_VENN__": _svg_venn_2023_02(),
        },
    )
    return {
        "page_num": 1,
        "id": "orig-p1",
        "theme": "theme-orig",
        "title": "2023 真题 01–03：社团棋盘 · 三集合容斥 · 奖券鸽巢",
        "subtitle": "双法互验 · 矢量图解 · 小抽屉穷举",
        "body_html": body,
    }


def _page_02_orig() -> dict[str, Any]:
    ways_04 = {
        1: "1",
        2: '<span class="red-hi">缺</span><br/><span style="font-size:6pt;color:#475569">双盘3-1</span>',
        3: "3",
        4: "1+3",
        5: "5",
        6: "1+5",
        7: "7",
        8: '<span class="red-hi">2种:3+5,1+7</span>',
        9: "1+3+5",
        10: "3+7",
        11: "1+3+7",
        12: "5+7",
        13: "1+5+7",
        14: '<span class="red-hi">缺</span><br/><span style="font-size:6pt;color:#475569">双盘3+5+7-1</span>',
        15: "3+5+7",
        16: "1+3+5+7",
    }
    row1_h = "".join(f"<th>{w}g</th>" for w in range(1, 9))
    row1_d = "".join(f"<td>{ways_04[w]}</td>" for w in range(1, 9))
    row2_h = "".join(f"<th>{w}g</th>" for w in range(9, 17))
    row2_d = "".join(f"<td>{ways_04[w]}</td>" for w in range(9, 17))

    c_rows, rank0, rank1, nxt_perm = calc_2023_05_cantor([8, 5, 9, 3, 7, 6, 4, 2, 1])
    cantor_trs: list[str] = []
    for r in c_rows:
        pool_s = ",".join(str(x) for x in r["pool"])
        sm_s = "{" + ",".join(str(x) for x in r["smaller"]) + "}" if r["smaller"] else "∅"
        cantor_trs.append(
            f'<tr>'
            f'<td class="row-head">{r["i"]}</td>'
            f'<td><strong class="num-hi">{r["p"]}</strong></td>'
            f'<td class="left mono">{{{pool_s}}}</td>'
            f'<td class="left mono">{sm_s} <strong>(c<sub>{r["i"]}</sub>={r["ci"]})</strong></td>'
            f'<td class="mono">{r["rem"]}! = {r["fact"]:,}</td>'
            f'<td class="right mono">{r["ci"]}×{r["fact"]:,} = <strong>{r["prod"]:,}</strong></td>'
            f'<td class="right mono num-hi">{r["cum"]:,}</td>'
            f'</tr>'
        )
    cantor_tbody = "\n".join(cantor_trs)
    nxt_str = "".join(str(x) for x in nxt_perm)

    inv_perm, inv_steps = calc_inverse_cantor(rank1, 9)
    assert inv_perm == [8, 5, 9, 3, 7, 6, 4, 2, 1]
    inv_parts = [
        f"{rem:,}={q}×{8 - idx}!+{r:,}⇒<b>{pk}</b>"
        for idx, (rem, _f, q, r, pk) in enumerate(inv_steps)
    ]
    inv_chain = "；".join(inv_parts)

    tmpl = r"""
<article class="pcard">
  <div class="pcard-head">
    <div class="pcard-head-l">
      <span class="pid-chip">2023-04</span>
      <span class="ptitle">四枚砝码 1g, 3g, 5g, 7g 子集母函数</span>
      <span class="ptag">Ch3 · 0-1 母函数手乘</span>
    </div>
    <span class="pans-box">答案：14 种重量 / 15 方案</span>
  </div>
  <div class="pcard-body">
    <div class="p-stmt"><strong>原题</strong>：有 1g、3g、5g、7g 的砝码各一枚，问可以称出哪几种重量，每种重量有几种使用方案。</div>
    <div class="p-steps">
      <p><strong>Step 1（建模）</strong>：组合计数标准单盘模型下，每枚砝码仅「不放 ($1$) / 放 ($x^w$)」两态，母函数 $G(x)=\prod_{w\in\{1,3,5,7\}}(1+x^w)=(1+x)(1+x^3)(1+x^5)(1+x^7)$，$x^k$ 系数即称出 $k\text{g}$ 的方案数。</p>
    </div>
    <table class="data-tbl xs">
      <thead>
        <tr>
          <th style="width:12%;">手乘步骤</th>
          <th class="left" style="width:24%;">已有指数集</th>
          <th class="left" style="width:27%;">整体移位（$+w$）新增指数</th>
          <th class="left" style="width:23%;">合并同类项</th>
          <th style="width:14%;">项数 / 系数和</th>
        </tr>
      </thead>
      <tbody>
        <tr><td class="row-head">① ×(1+x³)</td><td class="left mono">{0, 1}</td><td class="left mono">+3 ⇒ {3, 4}</td><td class="left">无重合</td><td class="mono">4 项 / 2²=4 ✓</td></tr>
        <tr><td class="row-head">② ×(1+x⁵)</td><td class="left mono">{0, 1, 3, 4}</td><td class="left mono">+5 ⇒ {5, 6, 8, 9}</td><td class="left">无重合</td><td class="mono">8 项 / 2³=8 ✓</td></tr>
        <tr class="hi-row"><td class="row-head">③ ×(1+x⁷)</td><td class="left mono">{0,1,3,4,5,6,8,9}</td><td class="left mono">+7 ⇒ {7,<strong class="red-hi">8</strong>,10,11,12,13,15,16}</td><td class="left red-hi">唯一重合：x⁸+x⁸ = 2x⁸</td><td class="mono">15 项 / 2⁴=16 ✓</td></tr>
      </tbody>
    </table>
    <div class="p-steps">
      <p><strong>Step 2（完整展开与结论）</strong>：$G(x)=1+x+x^3+x^4+x^5+x^6+x^7+\mathbf{2x^8}+x^9+x^{10}+x^{11}+x^{12}+x^{13}+x^{15}+x^{16}$。除去 $0\text{g}$（常数项 1），非空方案 $16-1=\mathbf{15}$ 个；因 $8\text{g}$ 有 2 方案，可称正重量 $15-1=\mathbf{14}$ 种（缺 <code>2g, 14g</code>）。</p>
    </div>
    <table class="data-tbl xs">
      <thead><tr><th class="row-head">1–8g</th>__ROW1_H__</tr></thead>
      <tbody><tr><td class="row-head">称法</td>__ROW1_D__</tr></tbody>
      <thead><tr><th class="row-head">9–16g</th>__ROW2_H__</tr></thead>
      <tbody><tr><td class="row-head">称法</td>__ROW2_D__</tr></tbody>
    </table>
    <div class="p-check"><strong>天平双盘补充</strong>：若允许把砝码放物品同侧做减法，因子改为 $(x^{-w}+1+x^w)$，可补出 $2\text{g}=3-1$ 与 $14\text{g}=3+5+7-1$，实现 $1\text{–}16\text{g}$ 全覆盖（详见 p.8 八组砝码大表）。</div>
  </div>
</article>

<article class="pcard">
  <div class="pcard-head">
    <div class="pcard-head-l">
      <span class="pid-chip">2023-05</span>
      <span class="ptitle">9 位字典序 859376421 序号（1 基）与下一个排列</span>
      <span class="ptag">Ch2 · 康托展开 + 枢轴反转</span>
    </div>
    <span class="pans-box">答案：307,080 / __NXT_STR__</span>
  </div>
  <div class="pcard-body">
    <div class="p-stmt"><strong>原题</strong>：在 1–9 的全排列中，规定字典序序号 1 对应 <code>123456789</code>。求排列 <code>859376421</code> 的序号及其下一个排列。</div>
    <div class="p-steps">
      <p><strong>第一问：9 行完整康托逐位展开表</strong>（公式：$\text{0基序号}=\sum_{i=1}^{9} c_i(9-i)!$，$c_i$ 为<strong>尚未使用的剩余池</strong>中严格小于 $p_i$ 的个数）：</p>
    </div>
    <table class="data-tbl sm">
      <thead>
        <tr>
          <th style="width:7%;">位次 $i$</th>
          <th style="width:8%;">当前 $p_i$</th>
          <th class="left" style="width:23%;">尚未使用的剩余数字池</th>
          <th class="left" style="width:24%;">池中 $&lt;p_i$ 的数字（个数 $c_i$）</th>
          <th style="width:13%;">权值 $(9-i)!$</th>
          <th class="right" style="width:15%;">本位乘积</th>
          <th class="right" style="width:10%;">累计和</th>
        </tr>
      </thead>
      <tbody>
        __CANTOR_TBODY__
      </tbody>
    </table>
    <div class="p-steps">
      <p><strong>0 基转 1 基关键一步</strong>：$\text{0基序号} = 282240+20160+4320+240+96+18+4+1+0 = \mathbf{__RANK0__}$。因题干指定 <code>123456789</code> 为<strong>第 1 号（1 基）</strong>，必须 $+1$：$\text{序号} = __RANK0__ + 1 = \mathbf{__RANK1__}$！</p>
      <p><strong>第二问：求下一排列（3 步机械定位法）</strong>：</p>
      <ol>
        <li><strong>右扫找最右上升点（枢轴）</strong>：扫 <code>8 5 9 <span class="red-hi">3</span> | 7 6 4 2 1</code>，后缀 <code>7&gt;6&gt;4&gt;2&gt;1</code> 严格递减，首次上升 <code>3&lt;7</code> $\implies$ 枢轴为第 4 位 <strong class="red-hi">3</strong>，前缀 <code>859</code> 冻结；</li>
        <li><strong>后缀中找比 3 大的最小数并交换</strong>：后缀 <code>{7,6,<span class="red-hi">4</span>,2,1}</code> 中 $&gt;3$ 的最小数是 <strong class="red-hi">4</strong>，互换 <code>3 ↔ 4</code> 得 <code>8 5 9 <span class="num-hi">4</span> | 7 6 3 2 1</code>；</li>
        <li><strong>后缀整体反转成升序</strong>：把递减后缀 <code>7 6 3 2 1</code> 反转成 <code>1 2 3 6 7</code> $\implies$ 下一个排列为 <strong class="mono num-hi">__NXT_STR__</strong>。</li>
      </ol>
    </div>
    <div class="p-check"><strong>双向互验 + 逆康托还原示范（防考题反问「第 307,080 号排列是什么」）</strong>：① 反算 <code>__NXT_STR__</code> 序号 $=306720+3\times 120+1=\mathbf{307,081}=307,080+1$ ✓；② 由 1 基序号还原排列：先减 1 得 $307,079$，依次做阶乘带余除（商 $q$ 即从剩余升序池取第 $q+1$ 小数）：<span class="mono">__INV_CHAIN__</span> $\Rightarrow$ 精确还原 <code>859376421</code> ✓！</div>
  </div>
</article>
"""
    body = _fill(
        tmpl,
        {
            "__ROW1_H__": row1_h,
            "__ROW1_D__": row1_d,
            "__ROW2_H__": row2_h,
            "__ROW2_D__": row2_d,
            "__NXT_STR__": nxt_str,
            "__CANTOR_TBODY__": cantor_tbody,
            "__RANK0__": f"{rank0:,}",
            "__RANK1__": f"{rank1:,}",
            "__INV_CHAIN__": inv_chain,
        },
    )
    return {
        "page_num": 2,
        "id": "orig-p2",
        "theme": "theme-orig",
        "title": "2023 真题 04–05：四枚砝码母函数 · 9 位字典序超详表",
        "subtitle": "3步手乘 · 14称法 · 9行康托全表",
        "body_html": body,
    }


def _page_03_orig() -> dict[str, Any]:
    p07_rows = [
        (0, "+", 1, "10! = 3,628,800", 32, "3,628,800 ÷ 32 = 90×7×6×5×6", "+113,400"),
        (1, "−", 5, "9! = 362,880", 16, "5 × (362,880 ÷ 16) = 5 × 22,680（与 k=0 抵消！）", "−113,400"),
        (2, "+", 10, "8! = 40,320", 8, "10 × (40,320 ÷ 8) = 10 × 5,040", "+50,400"),
        (3, "−", 10, "7! = 5,040", 4, "10 × (5,040 ÷ 4) = 10 × 1,260", "−12,600"),
        (4, "+", 5, "6! = 720", 2, "5 × (720 ÷ 2) = 5 × 360", "+1,800"),
        (5, "−", 1, "5! = 120", 1, "1 × (120 ÷ 1) = 120", "−120"),
    ]
    p07_tbody = "\n".join(
        f'<tr class="{"gold-row" if k in (0, 1) else ""}">'
        f'<td class="row-head">{k}</td><td><strong>{sgn}</strong></td>'
        f'<td class="mono">{ck}</td><td class="mono">{fstr}</td><td class="mono">{pw}</td>'
        f'<td class="left mono">{how}</td><td class="right mono num-hi">{val}</td></tr>'
        for k, sgn, ck, fstr, pw, how, val in p07_rows
    )

    divs_08 = [
        ("单集合", "17", 17),
        ("单集合", "23", 23),
        ("单集合", "31", 31),
        ("两两交", "17×23 = 340+51 = 391", 391),
        ("两两交", "17×31 = 510+17 = 527", 527),
        ("两两交", "23×31 = 690+23 = 713", 713),
        ("三交集", "391×31 = 11730+391 = 12,121", 12121),
    ]
    p08_trs: list[str] = []
    for idx, (grp, expr, d) in enumerate(divs_08):
        q, r = divmod(50000, d)
        assert d * q + r == 50000
        sub_cell = ""
        if idx == 0:
            sub_cell = '<td rowspan="3" class="num-hi">S₁ = 2941+2173+1612<br/>= <strong>6,726</strong></td>'
        elif idx == 3:
            sub_cell = '<td rowspan="3" class="num-hi">S₂ = 127+94+70<br/>= <strong>291</strong></td>'
        elif idx == 6:
            sub_cell = '<td class="num-hi">S₃ = <strong>4</strong></td>'
        p08_trs.append(
            f"<tr>"
            f'<td class="row-head">{grp}</td>'
            f'<td class="left mono">{expr}</td>'
            f'<td class="right mono"><strong>{q:,}</strong></td>'
            f'<td class="left mono">{d:,} × {q:,} + {r:,} = {d*q:,} + {r:,} = 50,000 ✓</td>'
            f"{sub_cell}"
            f"</tr>"
        )
    p08_tbody = "\n".join(p08_trs)

    tmpl = r"""
<article class="pcard">
  <div class="pcard-head">
    <div class="pcard-head-l">
      <span class="pid-chip">2023-06</span>
      <span class="ptitle">6 周 42 天学习 64 小时必有连续 19 小时</span>
      <span class="ptag">Ch1 · 前缀和鸽巢证明</span>
    </div>
    <span class="pans-box">84 鸽入 83 巢（标准证明）</span>
  </div>
  <div class="pcard-body">
    <div class="p-stmt"><strong>原题</strong>：某同学用 6 个星期（42 天）学习一门课程，总时长 64 小时，每天至少学 1 小时（正整数）。证明无论怎样安排，必存在连续若干天学习总时长恰为 19 小时。</div>
    <div class="p-steps">
      <p><strong>证明</strong>：设第 $i$ 天学习时长为正整数 $t_i \ge 1$（$i=1,2,\dots,42$），令前 $i$ 天累计前缀和 $S_i = \sum_{r=1}^{i} t_r$。构造两组共 84 个正整数：</p>
      <ol>
        <li><strong>第一组（42 个）</strong>：因 $t_i \ge 1$ 恒成立，前缀和<strong>严格递增</strong>：$1 \le S_1 &lt; S_2 &lt; \cdots &lt; S_{42} = 64$（组内两两互异）；</li>
        <li><strong>第二组（42 个）</strong>：全体平移 $+19$，同样<strong>严格递增</strong>：$20 \le S_1+19 &lt; S_2+19 &lt; \cdots &lt; S_{42}+19 = 64+19 = 83$（组内两两互异）；</li>
        <li><strong>鸽巢归谬</strong>：两组共 $42+42=84$ 个数全部落入 $\{1,2,\dots,83\}$ 共 <strong>83 个抽屉</strong>，由鸽巢原理必有两数相等。因每组内部严格递增不可能相等，相等必跨组发生：$\exists\, 1\le i &lt; j \le 42$ 使 $S_j = S_i + 19 \implies \sum_{r=i+1}^{j} t_r = S_j - S_i = 19$，即第 $i+1$ 天至第 $j$ 天连续学习恰 19 小时。$\square$</li>
      </ol>
    </div>
    <table class="data-tbl xs">
      <thead>
        <tr>
          <th>通用秒判条件：$2D &gt; T + k$</th>
          <th>2023-06 原题</th>
          <th>边界失效反例</th>
          <th>Brualdi 教材名题</th>
          <th>30 天 45h 改题</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td class="row-head">参数 $(D, T, k)$ 与 $2D$ vs $T+k$</td>
          <td class="mono num-hi">(42, 64, 19) ⇒ 84&gt;83 ✓</td>
          <td class="mono red-hi">(42, 64, 20) ⇒ 84=84 ✗</td>
          <td class="mono">(77, 132, 21) ⇒ 154&gt;153 ✓</td>
          <td class="mono">(30, 45, 14) ⇒ 60&gt;59 ✓</td>
        </tr>
      </tbody>
    </table>
    <div class="p-check"><strong>阅卷得分点</strong>：证明必写明「<strong>两列各自严格递增故只能跨组相等</strong>」及下界 $S_j=S_i+19\Rightarrow j&gt;i$，缺此句扣 2 分！</div>
  </div>
</article>

<article class="pcard">
  <div class="pcard-head">
    <div class="pcard-head-l">
      <span class="pid-chip">2023-07</span>
      <span class="ptitle">五色各 2 个相同球排一排，同色不相邻</span>
      <span class="ptag">Ch5 · 多重集容斥</span>
    </div>
    <span class="pans-box">答案：39,480 种</span>
  </div>
  <div class="pcard-body">
    <div class="p-stmt"><strong>原题</strong>：现有红、黄、蓝、白、绿球各 2 个（同色球无区别），排成一排，求颜色相同的球互不相邻的排列数。</div>
    <div class="p-steps">
      <p><strong>建模推导</strong>：设 $A_c$ 表示颜色 $c$ 两球相邻。强制指定 $k$ 种颜色相邻时，将此 $k$ 对各自捆成 1 个整体，余 $5-k$ 色各剩 2 个相同球；共 $k+2(5-k)=10-k$ 个对象，除以余 $5-k$ 色的重排 $(2!)^{5-k}$，得 $|A_{c_1}\cap\cdots\cap A_{c_k}|=\frac{(10-k)!}{2^{5-k}}$。由容斥原理：$N=\sum_{k=0}^{5}(-1)^k\binom{5}{k}\frac{(10-k)!}{2^{5-k}}$。</p>
    </div>
    <table class="data-tbl sm">
      <thead>
        <tr>
          <th style="width:5%;">$k$</th>
          <th style="width:5%;">符号</th>
          <th style="width:7%;">$\binom{5}{k}$</th>
          <th style="width:16%;">$(10-k)!$</th>
          <th style="width:8%;">$2^{5-k}$</th>
          <th class="left" style="width:45%;">无计算器分步约分手算过程（先约 2 的幂再乘）</th>
          <th class="right" style="width:14%;">本项值</th>
        </tr>
      </thead>
      <tbody>
        __P07_TBODY__
      </tbody>
    </table>
    <div class="p-steps">
      <p><strong>手算汇总（首两项恒抵消证明）</strong>：对任意 $m$，$\frac{(2m)!}{2^m}=\frac{2m\cdot(2m-1)!}{2\cdot 2^{m-1}}=m\cdot\frac{(2m-1)!}{2^{m-1}}=\binom{m}{1}\frac{(2m-1)!}{2^{m-1}}$，故 $k=0$ 与 $k=1$ 永远直接划掉！仅算后四项：$N = 50,400 - 12,600 + 1,800 - 120 = 37,800 + 1,680 = \mathbf{39,480}$。</p>
    </div>
  </div>
</article>

<article class="pcard">
  <div class="pcard-head">
    <div class="pcard-head-l">
      <span class="pid-chip">2023-08</span>
      <span class="ptitle">1–50000 不能被 17、23、31 整除的整数个数</span>
      <span class="ptag">Ch5 · 整除容斥 + 带余长除</span>
    </div>
    <span class="pans-box">答案：43,561 个</span>
  </div>
  <div class="pcard-body">
    <div class="p-stmt"><strong>原题</strong>：求 $1$ 到 $50,000$ 的整数中，不能被 $17, 23, 31$ 中任何一个整除的整数个数。</div>
    <div class="p-steps">
      <p><strong>建模</strong>：17, 23, 31 均为素数故两两互素，$\text{lcm}$ 即直接相乘；记 $A,B,C$ 为分别被 $17,23,31$ 整除的集合，有 $N = 50000 - |A\cup B\cup C| = 50000 - S_1 + S_2 - S_3$。下表给出全部 7 次精确带余除法验算（防考场长除商差 1）：</p>
    </div>
    <table class="data-tbl sm">
      <thead>
        <tr>
          <th style="width:9%;">层级</th>
          <th class="left" style="width:27%;">除数 $d$（拆分心算确认）</th>
          <th class="right" style="width:9%;">商 $q$</th>
          <th class="left" style="width:36%;">带余验算：$d\times q + r = 50000$（$0\le r &lt; d$）</th>
          <th style="width:19%;">分层小计</th>
        </tr>
      </thead>
      <tbody>
        __P08_TBODY__
      </tbody>
    </table>
    <div class="p-steps">
      <p><strong>分步加减汇总</strong>：$50,000 - 6,726 = 43,274 \xrightarrow{+291} 43,565 \xrightarrow{-4} \mathbf{43,561}$。</p>
    </div>
    <div class="p-check"><strong>欧拉密度快检</strong>：估计值 $=50000\times\frac{16}{17}\times\frac{22}{23}\times\frac{30}{31}\approx 43,561.7$，与精确值 $43,561$ 仅差 $0.7$（必落在误差 $\pm 4$ 内），若考场长除错位几百立刻能察觉！</div>
  </div>
</article>
"""
    body = _fill(tmpl, {"__P07_TBODY__": p07_tbody, "__P08_TBODY__": p08_tbody})
    return {
        "page_num": 3,
        "id": "orig-p3",
        "theme": "theme-orig",
        "title": "2023 真题 06–08：连续 19h · 五色球不相邻 · 三素数整除",
        "subtitle": "前缀和证明 · 约分手算 · 7次带余除",
        "body_html": body,
    }


def _page_04_orig() -> dict[str, Any]:
    tmpl = r"""
<article class="pcard">
  <div class="pcard-head">
    <div class="pcard-head-l">
      <span class="pid-chip">2023-09</span>
      <span class="ptitle">56 个正整数必有两数和或差被 109 整除</span>
      <span class="ptag">Ch1 · 互补余数抽屉</span>
    </div>
    <span class="pans-box">56 鸽入 55 巢（标准证明）</span>
  </div>
  <div class="pcard-body">
    <div class="p-stmt"><strong>原题</strong>：证明：从任意 56 个正整数中，必能找出两个数，它们的和或差可被 109 整除。</div>
    <div class="p-steps">
      <p><strong>证明</strong>：把每个正整数 $a_t$ 除以 109 取余数 $r_t \in \{0,1,2,\dots,108\}$（$t=1,\dots,56$）。将全部 109 个余数按「互补和为 109」划成 <strong>55 个互斥抽屉</strong>：</p>
      <p style="margin-left:3.5mm;">$B_0 = \{0\},\quad B_1 = \{1,\,108\},\quad B_2 = \{2,\,107\},\quad \dots,\quad B_{54} = \{54,\,55\}\quad\text{（核验：}1 + 54\times 2 = 109\text{ 个余数全覆盖）}$。</p>
      <p>把 56 个数按余数投入上述 55 个抽屉，由鸽巢原理必有两数 $a_i, a_j$ 落入同一抽屉 $B_k$，分两种情形：</p>
      <ol>
        <li><strong>两数同余（$r_i = r_j$，含同落入 $B_0=\{0\}$）</strong>：则 $a_i - a_j \equiv r_i - r_j = 0 \pmod{109} \implies 109 \mid (a_i - a_j)$（差整除）；</li>
        <li><strong>两数互补（$r_i \ne r_j$ 且同在 $B_k=\{k, 109-k\}$）</strong>：则 $r_i + r_j = 109 \implies a_i + a_j \equiv 109 \equiv 0 \pmod{109} \implies 109 \mid (a_i + a_j)$（和整除）。</li>
      </ol>
      <p>综上，必存在两数使其和或差被 109 整除。$\square$</p>
    </div>
    <table class="data-tbl xs">
      <thead>
        <tr>
          <th style="width:16%;">模数类型</th>
          <th class="left" style="width:38%;">完整抽屉划分（均恰 $\lfloor m/2\rfloor+1$ 个抽屉）</th>
          <th style="width:14%;">最少取数</th>
          <th class="left" style="width:32%;">极值反例（少 1 个即失效！）</th>
        </tr>
      </thead>
      <tbody>
        <tr class="hi-row">
          <td class="row-head">奇模 $m=109$</td>
          <td class="left mono">{0}, {1,108}, {2,107}, …, {54,55}（1 单 + 54 对 = 55 巢）</td>
          <td class="red-hi">56 个</td>
          <td class="left mono">{109, 1, 2, …, 54} 共 55 数无和/差被 109 整除</td>
        </tr>
        <tr>
          <td class="row-head">偶模 $m=100$</td>
          <td class="left mono">{0}, {1,99}, …, {49,51}, <strong class="num-hi">{50}</strong>（2 单 + 49 对 = 51 巢）</td>
          <td class="num-hi">52 个</td>
          <td class="left mono">{100, 1, 2, …, 50} 共 51 数（注意 {50} 单抽屉！）</td>
        </tr>
        <tr>
          <td class="row-head">通用模 $m$</td>
          <td class="left">奇模 $2k+1$：1 单+$k$ 对；偶模 $2k$：2 单 $\{0\},\{k\}$+$(k-1)$ 对</td>
          <td class="num-hi">$\lfloor m/2\rfloor+2$</td>
          <td class="left">偶模落入 $\{k\}$ 两数既同余又互补，和差均被 $m$ 整除</td>
        </tr>
      </tbody>
    </table>
  </div>
</article>

<article class="pcard">
  <div class="pcard-head">
    <div class="pcard-head-l">
      <span class="pid-chip">2023-10</span>
      <span class="ptitle">九键电子锁 4 键序列（5 按下前禁连正对键）</span>
      <span class="ptag">Ch2 · 分类乘法 + 树状分叉</span>
    </div>
    <span class="pans-box">答案：2,208 次</span>
  </div>
  <div class="pcard-body">
    <div class="p-stmt"><strong>原题</strong>：九键数字小键盘（1–9）中，每次按 4 个<strong>不同</strong>按键组成一次尝试。在 <code>5</code> 号键被按下之前，不能连续按下正对的两个按键（如 1 和 9、2 和 8）。问最多需要尝试多少次？</div>
    <div class="p-split">
      __SVG_KP__
      <div class="p-steps">
        <p><strong>规则拆解</strong>：关于中心 5 正对的 4 组禁对为 $\{1,9\},\{2,8\},\{3,7\},\{4,6\}$（记外围键 $u$ 的正对键为 $\bar{u}=10-u$）。按键互不重复且总长固定为 4；<strong>一旦按过 5，后续所有禁对全部解锁</strong>！按「5 是否出现及位置」分 5 类互斥情形。</p>
        <p><strong>核心难点「情形一：4 键中无 5」逐键分叉精算（彻底消灭第 4 键迷糊！）</strong>：</p>
        <ol>
          <li><strong>第 1 键 $k_1$</strong>：从 8 个外围键任选 $\implies \mathbf{8}$ 选；</li>
          <li><strong>第 2 键 $k_2$</strong>：须避开 $k_1$ 与 $\bar{k}_1$（2 键）$\implies 8-2=\mathbf{6}$ 选；</li>
          <li><strong>第 3 键 $k_3$</strong>：须避开 $k_1, k_2$ 及 $\bar{k}_2$（因 $k_2\ne\bar{k}_1\Rightarrow \bar{k}_2\ne k_1$，此 3 键必互异）$\implies 8-3=\mathbf{5}$ 选。至此 <strong>3 键合法前缀共 $8\times 6\times 5 = 240$ 个</strong>；</li>
          <li><strong>第 4 键 $k_4$（必按「$\bar{k}_3$ 是否已被 $k_1$ 用掉」分两支！）</strong>：</li>
        </ol>
      </div>
    </div>
    <table class="data-tbl xs">
      <thead>
        <tr>
          <th style="width:16%;">情形一分支</th>
          <th class="left" style="width:24%;">具体样例前缀（以 $k_1=1, k_2=2$ 为例）</th>
          <th style="width:16%;">3 键前缀数</th>
          <th class="left" style="width:30%;">第 4 键须避开的键集合与可选数</th>
          <th class="right" style="width:14%;">本支计数</th>
        </tr>
      </thead>
      <tbody>
        <tr class="gold-row">
          <td class="row-head">支 A：$k_3 = \bar{k}_1$</td>
          <td class="left mono">1 → 2 → <strong>9</strong>（9 的正对键 1 已用！）</td>
          <td class="mono">8×6×1 = <strong>48</strong></td>
          <td class="left mono">仅避 {1,2,9}（3键）⇒ 剩 {3,4,6,7,8} <strong>5 选</strong></td>
          <td class="right mono num-hi">48×5 = 240</td>
        </tr>
        <tr class="gold-row">
          <td class="row-head">支 B：$k_3 \ne \bar{k}_1$</td>
          <td class="left mono">1 → 2 → <strong>3</strong>（3 的正对键 7 未用！）</td>
          <td class="mono">240−48 = <strong>192</strong></td>
          <td class="left mono">须避 {1,2,3,7}（4键）⇒ 剩 {4,6,8,9} <strong>4 选</strong></td>
          <td class="right mono num-hi">192×4 = 768</td>
        </tr>
      </tbody>
    </table>
    <table class="data-tbl sm">
      <thead>
        <tr>
          <th style="width:17%;">五类互斥分类</th>
          <th class="left" style="width:27%;">受限段（按 5 之前）</th>
          <th class="left" style="width:23%;">自由段（按 5 之后）</th>
          <th class="left" style="width:23%;">分步乘法算式</th>
          <th class="right" style="width:10%;">计数</th>
        </tr>
      </thead>
      <tbody>
        <tr class="gold-row">
          <td class="row-head">情形一：无 5</td>
          <td class="left">第 1–4 键全程禁正对（支 A + 支 B）</td>
          <td class="left">无</td>
          <td class="left mono">240 + 768</td>
          <td class="right mono num-hi">1,008</td>
        </tr>
        <tr>
          <td class="row-head">情形二：5 在第 1 位</td>
          <td class="left">无（开局即解锁）</td>
          <td class="left">后 3 位从余 8 键有序任排</td>
          <td class="left mono">1 × P(8,3) = 8×7×6</td>
          <td class="right mono num-hi">336</td>
        </tr>
        <tr>
          <td class="row-head">情形三：5 在第 2 位</td>
          <td class="left">仅第 1 键（8 个外围键任选）</td>
          <td class="left">后 2 位从余 7 键有序任排</td>
          <td class="left mono">8 × 1 × P(7,2) = 8×7×6</td>
          <td class="right mono num-hi">336</td>
        </tr>
        <tr>
          <td class="row-head">情形四：5 在第 3 位</td>
          <td class="left">前 2 键互不正对（$8\times 6=48$）</td>
          <td class="left">第 4 位从余 6 键任选</td>
          <td class="left mono">8 × 6 × 1 × 6</td>
          <td class="right mono num-hi">288</td>
        </tr>
        <tr>
          <td class="row-head">情形五：5 在第 4 位</td>
          <td class="left">前 3 键相邻不正对（$8\times 6\times 5=240$）</td>
          <td class="left">无</td>
          <td class="left mono">8 × 6 × 5 × 1</td>
          <td class="right mono num-hi">240</td>
        </tr>
        <tr class="hi-row">
          <td class="row-head" colspan="3">五类互斥且穷尽 · 总计最大尝试次数（含 5 共 336+336+288+240 = 1,200）</td>
          <td class="left mono">1,008 + 1,200</td>
          <td class="right mono red-hi">2,208</td>
        </tr>
      </tbody>
    </table>
    <div class="p-check"><strong>全排列交叉验算</strong>：无限制总排列 $P(9,4)=9\times 8\times 7\times 6=3,024$，本题排除掉 5 之前出现相邻正对的非法序列共 $3024-2208=816$ 个（Python 全遍历 3,024 组精确一致 ✓；升级 3/5 键及完整安卓九宫格锁全表见 p.9）。</div>
  </div>
</article>
"""
    body = _fill(tmpl, {"__SVG_KP__": _svg_keypad("simple", size=144)})
    return {
        "page_num": 4,
        "id": "orig-p4",
        "theme": "theme-orig",
        "title": "2023 真题 09–10：模 109 和差整除 · 九键电子锁 4 键",
        "subtitle": "奇偶抽屉通式 · 九宫格 · 支A/B精算",
        "body_html": body,
    }


# ============================================================================
# p.5 – p.9：五大高频盲区暴力速查周期表 (theme-tbl)
# ============================================================================


def _page_05_tbl_samecolor() -> dict[str, Any]:
    rows_pair = [calc_samecolor_pairs(m) for m in range(2, 8)]
    t1_trs: list[str] = []
    for d in rows_pair:
        m = d["m"]
        net_terms = d["lin_terms"][2:]
        term_str = " ".join(
            (f"{v:,}" if i == 0 else (f"+ {v:,}" if v >= 0 else f"− {-v:,}"))
            for i, v in enumerate(net_terms)
        )
        cls = "hi-row" if m == 5 else ""
        tag = " ★2023-07" if m == 5 else ""
        t1_trs.append(
            f'<tr class="{cls}">'
            f'<td class="row-head">{m} 色{tag}</td>'
            f'<td class="right mono">{d["total_perm"]:,}</td>'
            f'<td class="left mono">{term_str}</td>'
            f'<td class="right mono num-hi">{d["lin_total"]:,}</td>'
            f'<td class="right mono">{d["circ_labeled"]:,}</td>'
            f'<td class="right mono red-hi">{d["circ_rot"]:,}</td>'
            f"</tr>"
        )
    t1_tbody = "\n".join(t1_trs)

    t2_trs: list[str] = []
    for d in rows_pair[:5]:
        m = d["m"]
        cls = "hi-row" if m == 5 else ""
        t2_trs.append(
            f'<tr class="{cls}">'
            f'<td class="row-head">{m} 对</td>'
            f'<td class="right mono">{d["lin_total"]:,}</td>'
            f'<td class="mono">× {2**m}</td>'
            f'<td class="right mono num-hi">{d["couples_lin"]:,}</td>'
            f'<td class="right mono">{d["couples_circ_labeled"]:,}</td>'
            f'<td class="right mono">{d["couples_circ_rot"]:,}</td>'
            f"</tr>"
        )
    t2_tbody = "\n".join(t2_trs)

    mixed_specs = [
        ("红3 黄2 蓝2", (3, 2, 2), "先排4他球(6种)再插3红, 扣他球相邻"),
        ("红3 黄3 蓝2", (3, 3, 2), "Laguerre：P₃²P₂ 展开替换 xʳ→r!"),
        ("红3 黄3 蓝3", (3, 3, 3), "三色各 3 球经典高频改题（9 球）"),
        ("红4 黄2 蓝2", (4, 2, 2), "4红必隔开(仅5空): 4空全填余2选/3空法"),
        ("红4 黄3 蓝2", (4, 3, 2), "Laguerre：P₄P₃P₂ 展开替换 xʳ→r!"),
        ("四色各 3 球", (3, 3, 3, 3), "12 球高阶题：P₃⁴ 展开替换 xʳ→r!"),
    ]
    t3_trs: list[str] = []
    for label, cnt, note in mixed_specs:
        tot = math.factorial(sum(cnt)) // math.prod(math.factorial(c) for c in cnt)
        ans_dp = calc_multiset_no_adj_dp(cnt)
        t3_trs.append(
            f"<tr>"
            f'<td class="row-head left">{label}</td>'
            f'<td class="mono">{cnt}</td>'
            f'<td class="right mono">{tot:,}</td>'
            f'<td class="right mono num-hi">{ans_dp:,}</td>'
            f'<td class="left">{note}</td>'
            f"</tr>"
        )
    t3_tbody = "\n".join(t3_trs)

    tmpl = r"""
<div class="callout">
  <strong>核心通式与考场省算律</strong>：① <strong>直线</strong> $m$ 色各 2 相同球：$L(m)=\sum_{k=0}^{m}(-1)^k\binom{m}{k}\frac{(2m-k)!}{2^{m-k}}$，且 <strong>$k=0$ 项与 $k=1$ 项恒相等抵消</strong>（因 $\frac{(2m)!}{2^m}=m\cdot\frac{(2m-1)!}{2^{m-1}}$），手算直接从 $k=2$ 起步！② <strong>无编号圆桌（旋转去重）</strong>：由 Burnside 引理，$C_{\text{rot}}(m)=\frac{L_{\text{circ}}(m)+m!}{2m}$，其中 $L_{\text{circ}}(m)=\sum_{k=0}^{m}(-1)^k\binom{m}{k}\frac{2m(2m-k-1)!}{2^{m-k}}$（加 $m!$ 是因对径同色环如 <code>ABAB</code>、<code>ABCABC</code> 仅 $m$ 个不同旋转，<strong>绝不能直接 $L_{\text{circ}}/(2m)$</strong>！）。
</div>

<section class="panel">
  <div class="panel-head">
    <span class="panel-title">表 1 · m = 2..7 种颜色各 2 相同球同色不相邻精确值（直线 vs 圆桌）</span>
    <span class="panel-note">Python 暴力全排列验证 m≤4 旋转去重 + DP/Burnside 全校验</span>
  </div>
  <div class="panel-body">
    <table class="data-tbl sm">
      <thead>
        <tr>
          <th style="width:12%;">颜色数 $m$</th>
          <th class="right" style="width:13%;">总排列 $(2m)!/2^m$</th>
          <th class="left" style="width:36%;">直线容斥净展开（$k=0,1$ 抵消后仅算 $k=2\dots m$）</th>
          <th class="right" style="width:14%;">直线精确 $L(m)$</th>
          <th class="right" style="width:13%;">标号圆桌 $L_{\text{circ}}$</th>
          <th class="right" style="width:12%;">无编号圆桌</th>
        </tr>
      </thead>
      <tbody>
        __T1_TBODY__
      </tbody>
    </table>
  </div>
</section>

<section class="panel">
  <div class="panel-head">
    <span class="panel-title">表 2 · 口径铁律：同色相同球 vs 夫妻不同人（非男女交替，仅夫妻不相邻）</span>
    <span class="panel-note">核心倍率：$N_{\text{夫妻}}(m) = 2^m \cdot L(m)$</span>
  </div>
  <div class="panel-body">
    <div style="font-size:7.2pt;margin-bottom:1mm;">
      <strong>一眼分辨本质</strong>：同色球<strong>无区别</strong>，未捆对须除以 $2^{m-k}$；夫妻每人<strong>互异</strong>，捆绑 $k$ 对每对有「夫左妻右 / 妻左夫右」2 种内序须乘 $2^k$：$N_{\text{夫妻}}(m)=\sum_{k=0}^{m}(-1)^k\binom{m}{k}2^k(2m-k)! = 2^m\sum_{k=0}^{m}(-1)^k\binom{m}{k}\frac{(2m-k)!}{2^{m-k}} = \mathbf{2^m L(m)}$！且无编号圆桌中 $2m$ 人全异，旋转轨道均为 $2m$，直接除 $2m$ 无需 $+m!$。
    </div>
    <table class="data-tbl sm">
      <thead>
        <tr>
          <th style="width:10%;">对数 $m$</th>
          <th class="right" style="width:16%;">同色相同球（直线）</th>
          <th style="width:10%;">倍率 $2^m$</th>
          <th class="right" style="width:22%;">夫妻不同人（直线）</th>
          <th class="right" style="width:22%;">夫妻不同人（标号圆桌）</th>
          <th class="right" style="width:20%;">夫妻不同人（无编号圆桌）</th>
        </tr>
      </thead>
      <tbody>
        __T2_TBODY__
      </tbody>
    </table>
  </div>
</section>

<section class="panel">
  <div class="panel-head">
    <span class="panel-title">表 3 · 进阶：各 3 球 / 混色多重集同色不相邻精确速查（Laguerre 通用法）</span>
    <span class="panel-note">DP 与 Laguerre 多项式双引擎交叉验算</span>
  </div>
  <div class="panel-body">
    <div style="font-size:7.2pt;margin-bottom:1mm;">
      <strong>Laguerre 通用公式</strong>：颜色 $i$ 有 $n_i$ 个相同球，配多项式 $P_n(x)=\sum_{j=1}^{n}(-1)^{n-j}\binom{n-1}{j-1}\frac{x^j}{j!}$（常用：$P_2=\frac{x^2}{2}-x,\; P_3=\frac{x^3}{6}-x^2+x,\; P_4=\frac{x^4}{24}-\frac{x^3}{2}+\frac{3x^2}{2}-x$），将 $\prod_i P_{n_i}(x)$ 展开后，把每个 $x^r$ 替换为 $r!$ 即得精确答案！
    </div>
    <table class="data-tbl sm">
      <thead>
        <tr>
          <th class="left" style="width:18%;">球色配置</th>
          <th style="width:14%;">重数向量</th>
          <th class="right" style="width:14%;">多重集总排列</th>
          <th class="right" style="width:15%;">同色不相邻精确值</th>
          <th class="left" style="width:39%;">手算切入提示</th>
        </tr>
      </thead>
      <tbody>
        __T3_TBODY__
      </tbody>
    </table>
  </div>
</section>

<section class="panel">
  <div class="panel-head">
    <span class="panel-title">手算示范 · ① 三色各 3 球 Laguerre 全展开（174） ② 无编号圆桌 Burnside 验算</span>
    <span class="panel-note">考场可直接套模板写满过程分</span>
  </div>
  <div class="panel-body">
    <div class="grid-2" style="font-size:7.2pt;line-height:1.36;">
      <div>
        <p style="margin:0 0 0.6mm 0;"><strong>① 红3黄3蓝3（Laguerre 逐步替换 $x^r\mapsto r!$）</strong>：</p>
        <p style="margin:0 0 0.6mm 0;">$(P_3(x))^3 = \left(\frac{x^3}{6}-x^2+x\right)^3 = \frac{1}{216}x^9 - \frac{1}{12}x^8 + \frac{7}{12}x^7 - 2x^6 + \frac{7}{2}x^5 - 3x^4 + x^3$</p>
        <p style="margin:0;">逐项代 $r!$：$\frac{9!}{216}-\frac{8!}{12}+\frac{7\cdot 7!}{12}-2\cdot 6!+\frac{7\cdot 5!}{2}-3\cdot 4!+3! = 1680-3360+2940-1440+420-72+6 = \mathbf{174}$ ✓！</p>
      </div>
      <div>
        <p style="margin:0 0 0.6mm 0;"><strong>② 无编号圆桌 Burnside 精确手算示范（$m=4, 5$）</strong>：</p>
        <p style="margin:0 0 0.6mm 0;">• <strong>$m=4$</strong>：$L_{\text{circ}}(4) = 8\!\cdot\!\frac{7!}{16}-4\!\cdot\!8\!\cdot\!\frac{6!}{8}+6\!\cdot\!8\!\cdot\!\frac{5!}{4}-4\!\cdot\!8\!\cdot\!\frac{4!}{2}+8\!\cdot\!3! = 2520-2880+1440-384+48 = 744 \implies C_{\text{rot}}(4)=\frac{744+4!}{8}=\frac{768}{8}=\mathbf{96}$ ✓！</p>
        <p style="margin:0;">• <strong>$m=5$</strong>：$L_{\text{circ}}(5)=35,160$（注：$35160$ 不能被 $10$ 除完直接当答案，因少算了 $5!=120$ 个半周对称环）$\implies C_{\text{rot}}(5)=\frac{35160+120}{10}=\mathbf{3,528}$ ✓！</p>
      </div>
    </div>
  </div>
</section>
"""
    body = _fill(tmpl, {"__T1_TBODY__": t1_tbody, "__T2_TBODY__": t2_tbody, "__T3_TBODY__": t3_tbody})
    return {
        "page_num": 5,
        "id": "tbl-p5-samecolor",
        "theme": "theme-tbl",
        "title": "盲区 ① · 多重集同色不相邻全家族大表",
        "subtitle": "直线/圆桌 · 夫妻倍率 · Laguerre",
        "body_html": body,
    }


def _page_06_tbl_setpie() -> dict[str, Any]:
    body = r"""
<section class="panel">
  <div class="panel-head">
    <span class="panel-title">核心推导 · 三集合「各层恰好 $T_j$」与「标准交集和 $S_k$」黄金恒等式</span>
    <span class="panel-note">先扣 $T_0$ 得 $U=N-T_0$，再 3 秒直出答案</span>
  </div>
  <div class="panel-body">
    <div class="grid-2">
      <div style="font-size:7.35pt;line-height:1.36;">
        <p style="margin:0 0 0.7mm 0;"><strong>标准记号</strong>（全集 $N$，三项均不参加为 $T_0$，至少参加 1 项 $U=|A\cup B\cup C|=N-T_0$）：</p>
        <ul style="margin:0 0 0 3.5mm;padding:0;">
          <li>$U = T_1 + T_2 + T_3$（总人数不重不漏）</li>
          <li>$S_1 = \sum|A| = |A|+|B|+|C| = T_1 + 2T_2 + 3T_3$（总人次）</li>
          <li>$S_2 = \sum|A\cap B| = |A\cap B|+|B\cap C|+|C\cap A| = T_2 + \mathbf{3}T_3$</li>
          <li>$S_3 = |A\cap B\cap C| = T_3$</li>
        </ul>
      </div>
      <div class="callout gold" style="margin:0;">
        <p style="margin:0 0 0.6mm 0;"><strong>四大考场秒杀黄金式（由 $S_1 - U$ 直接消掉 $T_1$）</strong>：</p>
        <p style="margin:0 0 0.5mm 0;">① <strong class="red-hi">$S_1 - U = T_2 + 2T_3$</strong> $\implies$ <strong class="red-hi">$T_2 = S_1 - U - 2T_3$</strong>（2023-02 三秒出！）</p>
        <p style="margin:0 0 0.5mm 0;">② <strong>恰 1 项</strong>：$T_1 = 2U - S_1 + T_3$（$2U-S_1 = T_1 - T_3$）</p>
        <p style="margin:0 0 0.5mm 0;">③ <strong>至少 2 项</strong>：$T_{\ge 2} = T_2 + T_3 = S_1 - U - T_3$；<strong>至多 1 项</strong>：$T_0+T_1=N-T_{\ge 2}$</p>
        <p style="margin:0;">④ <strong>含「都不参加 $T_0$」时</strong>：先算 $U = N - T_0$，再无脑套 ①②③！</p>
      </div>
    </div>
  </div>
</section>

<section class="panel">
  <div class="panel-head">
    <span class="panel-title">表 1 · 考场 6 种「已知 3 量反求第 4 量」一键套用公式矩阵（三集合）</span>
    <span class="panel-note">所有算例均对应 $U=30,S_1=45,S_2=20,T_1=20,T_2=5,T_3=5$</span>
  </div>
  <div class="panel-body">
    <table class="data-tbl sm">
      <thead>
        <tr>
          <th style="width:6%;">型</th>
          <th class="left" style="width:20%;">题目已知条件</th>
          <th class="left" style="width:14%;">所求目标</th>
          <th class="left" style="width:32%;">一键套用精确公式</th>
          <th class="left" style="width:28%;">考场代值示范与自检</th>
        </tr>
      </thead>
      <tbody>
        <tr class="hi-row">
          <td class="row-head">①</td>
          <td class="left"><strong>$U, S_1, T_3$</strong>（2023-02 原题）</td>
          <td class="left">恰 2 项 $T_2$ / 恰 1 项 $T_1$</td>
          <td class="left">$T_2 = S_1 - U - 2T_3$；$T_1 = 2U - S_1 + T_3$</td>
          <td class="left mono">45−30−2×5 = <strong>5</strong>；60−45+5 = <strong>20</strong></td>
        </tr>
        <tr>
          <td class="row-head">②</td>
          <td class="left"><strong>$U, S_1, T_2$</strong></td>
          <td class="left">三项全交 $T_3$</td>
          <td class="left">$T_3 = \dfrac{S_1 - U - T_2}{2}$；$T_1 = U - T_2 - T_3$</td>
          <td class="left mono">(45−30−5)/2 = <strong>5</strong>（分子必偶数！）</td>
        </tr>
        <tr>
          <td class="row-head">③</td>
          <td class="left"><strong>$U, S_1, S_2$</strong>（标准两两交和）</td>
          <td class="left">$T_3, T_2, T_1$ 全求</td>
          <td class="left">$T_3 = U - S_1 + S_2$；$T_2 = S_2 - 3T_3$；$T_1 = S_1 - 2S_2 + 3T_3$</td>
          <td class="left mono">T₃=30−45+20=<strong>5</strong>；T₂=20−15=<strong>5</strong></td>
        </tr>
        <tr>
          <td class="row-head">④</td>
          <td class="left"><strong>$U, S_1, T_1$</strong></td>
          <td class="left">$T_3$ 与 $T_2$</td>
          <td class="left">$T_3 = S_1 - 2U + T_1$；$T_2 = 3U - S_1 - 2T_1$</td>
          <td class="left mono">T₃=45−60+20=<strong>5</strong>；T₂=90−45−40=<strong>5</strong></td>
        </tr>
        <tr>
          <td class="row-head">⑤</td>
          <td class="left"><strong>$N, S_1, T_2, T_3$</strong>（含不参加）</td>
          <td class="left">全不参加 $T_0$</td>
          <td class="left">先得 $U = S_1 - T_2 - 2T_3$，再 $T_0 = N - U$</td>
          <td class="left mono">若 N=35：U=45−5−10=30 ⇒ T₀=<strong>5</strong></td>
        </tr>
        <tr>
          <td class="row-head">⑥</td>
          <td class="left"><strong>$U, S_1, T_{\ge 2}$</strong>（至少 2 项）</td>
          <td class="left">$T_3$ 与 $T_2$</td>
          <td class="left">$T_3 = S_1 - U - T_{\ge 2}$；$T_2 = T_{\ge 2} - T_3$</td>
          <td class="left mono">若 T≥2=10：T₃=45−30−10=<strong>5</strong>；T₂=<strong>5</strong></td>
        </tr>
      </tbody>
    </table>
  </div>
</section>

<section class="panel">
  <div class="panel-head">
    <span class="panel-title">表 2 · 四集合广义容斥：$S_1, S_2, S_3, S_4 \leftrightarrow T_1, T_2, T_3, T_4$ 完整互化与杨辉系数表</span>
    <span class="panel-note">系数呈杨辉三角交错规律 $(-1)^{k-j}\binom{k}{j}$</span>
  </div>
  <div class="panel-body">
    <div style="font-size:7.25pt;margin-bottom:1.1mm;">
      <strong>$n$ 集合广义容斥总定理</strong>（保留标准 $\sum$）：
      $$T_j = \sum_{k=j}^{n}(-1)^{k-j}\binom{k}{j}S_k \quad (S_0=N),\qquad S_k = \sum_{j=k}^{n}\binom{j}{k}T_j,\qquad T_{\ge m} = \sum_{k=m}^{n}(-1)^{k-m}\binom{k-1}{m-1}S_k$$
    </div>
    <div class="grid-2">
      <table class="data-tbl sm">
        <thead>
          <tr>
            <th style="width:20%;">目标</th>
            <th class="left">用 $N, S_1, S_2, S_3, S_4$ 展开（交错杨辉列）</th>
          </tr>
        </thead>
        <tbody>
          <tr><td class="row-head">恰 0 项 $T_0$</td><td class="left">$N - S_1 + S_2 - S_3 + S_4$</td></tr>
          <tr><td class="row-head">恰 1 项 $T_1$</td><td class="left">$S_1 - 2S_2 + 3S_3 - 4S_4$</td></tr>
          <tr><td class="row-head">恰 2 项 $T_2$</td><td class="left">$S_2 - 3S_3 + 6S_4$</td></tr>
          <tr><td class="row-head">恰 3 项 $T_3$</td><td class="left">$S_3 - 4S_4$</td></tr>
          <tr><td class="row-head">恰 4 项 $T_4$</td><td class="left">$S_4$</td></tr>
          <tr class="gold-row"><td class="row-head">至少 1 项 $U$</td><td class="left">$S_1 - S_2 + S_3 - S_4$</td></tr>
          <tr class="gold-row"><td class="row-head">至少 2 项 $T_{\ge 2}$</td><td class="left">$S_2 - 2S_3 + 3S_4$</td></tr>
          <tr class="gold-row"><td class="row-head">至少 3 项 $T_{\ge 3}$</td><td class="left">$S_3 - 3S_4$</td></tr>
        </tbody>
      </table>
      <table class="data-tbl sm">
        <thead>
          <tr>
            <th style="width:22%;">交集和 / 恒等式</th>
            <th class="left">用 $T_1, T_2, T_3, T_4$ 展开（正杨辉行）</th>
          </tr>
        </thead>
        <tbody>
          <tr><td class="row-head">$U$（至少 1 项）</td><td class="left">$T_1 + T_2 + T_3 + T_4$</td></tr>
          <tr><td class="row-head">$S_1$（单集和）</td><td class="left">$T_1 + 2T_2 + 3T_3 + 4T_4$</td></tr>
          <tr><td class="row-head">$S_2$（两两交）</td><td class="left">$T_2 + 3T_3 + 6T_4$（注意 $\binom{4}{2}=6$！）</td></tr>
          <tr><td class="row-head">$S_3$（三三交）</td><td class="left">$T_3 + 4T_4$</td></tr>
          <tr><td class="row-head">$S_4$（四交）</td><td class="left">$T_4$</td></tr>
          <tr class="hi-row"><td class="row-head">四集黄金式①</td><td class="left">$S_1 - U = T_2 + 2T_3 + 3T_4$</td></tr>
          <tr class="hi-row"><td class="row-head">四集黄金式②</td><td class="left">$S_2 - (S_1 - U) = T_3 + 3T_4$</td></tr>
          <tr><td class="row-head">防错验算律</td><td class="left">$\sum_{j=0}^{4} T_j = N$ 且 $\sum_{j=1}^{4} j\,T_j = S_1$</td></tr>
        </tbody>
      </table>
    </div>
  </div>
</section>

<section class="panel">
  <div class="panel-head">
    <span class="panel-title">考场实战算例演练（直接照抄写步骤）</span>
    <span class="panel-note">双关守恒验算 100% 闭合</span>
  </div>
  <div class="panel-body">
    <div class="grid-2" style="font-size:7.2pt;line-height:1.36;">
      <div style="background:#f8fafc;border:0.6pt solid #cbd5e1;border-radius:1mm;padding:1mm 1.5mm;">
        <p style="margin:0 0 0.5mm 0;"><strong>实战 A（三集合含「全不参加 $T_0$」）</strong>：全班 $N=50$ 人，有 $T_0=6$ 人三项都不报；三社团单人总和 $S_1=26+22+20=68$，三项全报 $T_3=4$，求恰 2 项与恰 1 项。</p>
        <p style="margin:0;"><strong>秒解</strong>：先扣 $T_0$ 得 $U=50-6=\mathbf{44}$ $\implies T_2=S_1-U-2T_3=68-44-8=\mathbf{16}$，$T_1=44-16-4=\mathbf{24}$。验算：$6+24+16+4=50$ ✓，$24+32+12=68$ ✓！</p>
      </div>
      <div style="background:#f8fafc;border:0.6pt solid #cbd5e1;border-radius:1mm;padding:1mm 1.5mm;">
        <p style="margin:0 0 0.5mm 0;"><strong>实战 B（四集合全层展开）</strong>：已知 $N=100, S_1=140, S_2=62, S_3=18, S_4=3$，求 $T_0..T_4$。</p>
        <p style="margin:0;"><strong>秒解</strong>：$T_4=\mathbf{3}$；$T_3=18-4\times 3=\mathbf{6}$；$T_2=62-3\times 18+6\times 3=62-54+18=\mathbf{26}$；$T_1=140-2\times 62+3\times 18-4\times 3=140-124+54-12=\mathbf{58}$；$T_0=100-(58+26+6+3)=\mathbf{7}$。验算：$58+52+18+12=140$ ✓！</p>
      </div>
    </div>
  </div>
</section>

<div class="callout warn">
  <strong>考场三秒自检铁律</strong>：解完 $T_0,\dots,T_n$ 立刻核三关：① <strong>人数守恒</strong> $\sum T_j = N$；② <strong>人次守恒</strong> $\sum j\,T_j = S_1$；③ <strong>非负整数</strong> $T_j \in \mathbb{Z}_{\ge 0}$。特别注意中文措辞：「<strong>同时参加两项</strong>」在 USST 真题中常指<strong>恰好两项 $T_2$</strong>（如 2023-02），而「<strong>既参加 A 又参加 B</strong>」指交集 $|A\cap B|$（含三交 $T_3$）。
</div>
"""
    return {
        "page_num": 6,
        "id": "tbl-p6-setpie",
        "theme": "theme-tbl",
        "title": "盲区 ② · 三集合 / 四集合容斥反求万能速查页",
        "subtitle": "黄金式 · 6型矩阵 · 四集广义容斥",
        "body_html": body,
    }


def _page_07_tbl_digitsum() -> dict[str, Any]:
    limits = [999, 1000, 2000, 3000, 5000, 9999]
    caps_map = {n: calc_digit_sum_caps(n) for n in limits}

    def _fmt_cap_cell(val: int, highlight_col: bool = False) -> str:
        if val == 0:
            return '<td style="color:#cbd5e1;">—</td>'
        if val < 10:
            bg = "background:#ffe4e6;" if highlight_col else "background:#fff1f2;"
            return f'<td class="red-hi mono" style="{bg}">{val}</td>'
        if highlight_col:
            return f'<td class="mono" style="background:#eff6ff;font-weight:700;">{val}</td>'
        return f'<td class="mono">{val}</td>'

    def _build_half_table(s_start: int, s_end: int, footer_row: str = "") -> str:
        trs: list[str] = []
        for s in range(s_start, s_end + 1):
            cells = "".join(_fmt_cap_cell(caps_map[n].get(s, 0), highlight_col=(n == 3000)) for n in limits)
            trs.append(f'<tr><td class="row-head">{s}</td>{cells}</tr>')
        return (
            '<table class="data-tbl xs">'
            "<thead><tr>"
            "<th>和 s</th><th>1–999</th><th>1–1000</th><th>1–2000</th>"
            '<th style="background:#ffe4e6;color:#9f1239;">1–3000★</th>'
            "<th>1–5000</th><th>1–9999</th>"
            "</tr></thead>"
            f"<tbody>{''.join(trs)}{footer_row}</tbody></table>"
        )

    tot_cells = "".join(f'<td class="mono num-hi">{sum(caps_map[n].values()):,}</td>' for n in limits)
    cnt_cells = "".join(f'<td class="mono">{len(caps_map[n])} 个</td>' for n in limits)
    left_tbl = _build_half_table(1, 18, f'<tr class="gold-row"><td class="row-head">总张数</td>{tot_cells}</tr>')
    right_tbl = _build_half_table(19, 36, f'<tr class="gold-row"><td class="row-head">抽屉数</td>{cnt_cells}</tr>')

    ks = [5, 6, 8, 10, 15, 20]
    p2_trs: list[str] = []
    for n in limits:
        caps = caps_map[n]
        nonempty = len(caps)
        small5 = [f"s={s}({c})" for s, c in caps.items() if c < 5]
        small_str = ", ".join(small5)
        cls = "hi-row" if n == 3000 else ""
        k_cells: list[str] = []
        for k in ks:
            val = calc_pigeonhole_min(caps, k)
            if n == 3000 and k == 6:
                k_cells.append(f'<td class="red-hi mono" style="background:#fecdd3 !important;">{val}★</td>')
            else:
                k_cells.append(f'<td class="mono num-hi">{val}</td>')
        p2_trs.append(
            f'<tr class="{cls}">'
            f'<td class="row-head">1–{n:,}</td>'
            f'<td class="mono">{nonempty} 个</td>'
            f'<td class="left mono">{small_str}</td>'
            f"{''.join(k_cells)}"
            f"</tr>"
        )
    p2_tbody = "\n".join(p2_trs)

    tmpl = r"""
<div class="callout">
  <strong>不均匀抽屉最不利通用公式</strong>（记数位和 $s$ 共有 $C_s$ 张奖券，目标集齐 $k$ 张同数位和）：每个抽屉最多取 $\min(C_s, k-1)$ 张仍不达标，故保证达标最少需买：
  $$N_{\min} = 1 + \sum_{s=1}^{s_{\max}} \min(C_s,\; k-1) = 1 + (k-1)\cdot \#\{s : C_s \ge k-1\} + \sum_{s : C_s < k-1} C_s$$
</div>

<section class="panel">
  <div class="panel-head">
    <span class="panel-title">表 1 · 1–999 至 1–9999 数位和 $s = 1\dots 36$ 精确容量矩阵 $C_s$（红底标出所有 $C_s &lt; 10$ 的边缘小抽屉！）</span>
    <span class="panel-note">Python 逐号遍历验算 $\sum C_s = N$</span>
  </div>
  <div class="panel-body">
    <div class="grid-2">
      __LEFT_TBL__
      __RIGHT_TBL__
    </div>
  </div>
</section>

<section class="panel">
  <div class="panel-head">
    <span class="panel-title">表 2 · 6 种编号上限 × 6 种目标集齐张数 $k \in \{5, 6, 8, 10, 15, 20\}$ 最少需买张数 $N_{\min}$ 速查矩阵</span>
    <span class="panel-note">标红 140★ 即 2023-03 原题（×10 元 = 1400 元）</span>
  </div>
  <div class="panel-body">
    <table class="data-tbl sm">
      <thead>
        <tr>
          <th style="width:11%;">编号范围</th>
          <th style="width:9%;">非空抽屉</th>
          <th class="left" style="width:36%;">边缘小抽屉（容量 $C_s &lt; 5$ 全部明细）</th>
          <th style="width:7.3%;">$k=5$</th>
          <th style="width:7.3%;">$k=6$</th>
          <th style="width:7.3%;">$k=8$</th>
          <th style="width:7.3%;">$k=10$</th>
          <th style="width:7.3%;">$k=15$</th>
          <th style="width:7.5%;">$k=20$</th>
        </tr>
      </thead>
      <tbody>
        __P2_TBODY__
      </tbody>
    </table>
  </div>
</section>

<section class="panel">
  <div class="panel-head">
    <span class="panel-title">表 3 · 边缘小抽屉全部编号速抄字典（大题直接照抄拿满分过程！）</span>
    <span class="panel-note">所有容量 ≤4 的抽屉编号无遗漏穷举</span>
  </div>
  <div class="panel-body">
    <table class="data-tbl xs">
      <thead>
        <tr>
          <th style="width:13%;">上限</th>
          <th class="left" style="width:27%;">左端小抽屉（$s=1$）</th>
          <th class="left" style="width:60%;">右端极值小抽屉全部编号（考场写全这几个即 100% 严谨！）</th>
        </tr>
      </thead>
      <tbody>
        <tr><td class="row-head">1–999</td><td class="left mono">s=1(3): 1, 10, 100</td><td class="left mono">s=26(3): 899, 989, 998；s=27(1): 999</td></tr>
        <tr><td class="row-head">1–2000</td><td class="left mono">s=1(4): 1, 10, 100, 1000</td><td class="left mono">s=27(4): 999, 1899, 1989, 1998；s=28(1): 1999</td></tr>
        <tr class="hi-row"><td class="row-head">1–3000★</td><td class="left mono">s=1(4): 1, 10, 100, 1000</td><td class="left mono">s=28(4): 1999, 2899, 2989, 2998；s=29(1): 2999</td></tr>
        <tr><td class="row-head">1–5000</td><td class="left mono">s=1(4): 1, 10, 100, 1000</td><td class="left mono">s=30(4): 3999, 4899, 4989, 4998；s=31(1): 4999</td></tr>
        <tr><td class="row-head">1–9999</td><td class="left mono">s=1(4): 1, 10, 100, 1000</td><td class="left mono">s=35(4): 8999, 9899, 9989, 9998；s=36(1): 9999（与 s=1,2 完美左右对称！）</td></tr>
      </tbody>
    </table>
  </div>
</section>

<div class="callout warn">
  <strong>三大考场改题防坑</strong>：① <strong>问金额还是问张数？</strong>若 10 元/张或 5 元/张，查出 $N_{\min}$ 后务必乘单价！② <strong>编号含 0 吗？</strong>若编号 <code>0–2999</code>（共 3000 张），少了 <code>3000</code>（$s=3$ 仍 $\ge 5$），多了 <code>0</code>（新增 $s=0$ 的 1 张小抽屉），$N_{\min}$ 立刻 $+1$（变 141 张）！③ <strong><code>1–999</code> vs <code>1–1000</code></strong>：仅差 <code>1000</code>（$s=1$）使 $C_1$ 从 3 变 4，对一切 $k\ge 5$，<code>1–1000</code> 恒比 <code>1–999</code> 多 1 张！
</div>
"""
    body = _fill(tmpl, {"__LEFT_TBL__": left_tbl, "__RIGHT_TBL__": right_tbl, "__P2_TBODY__": p2_tbody})
    return {
        "page_num": 7,
        "id": "tbl-p7-digitsum",
        "theme": "theme-tbl",
        "title": "盲区 ③ · 不均匀抽屉鸽巢全表（数位和容量矩阵）",
        "subtitle": "36抽屉容量 · 6×6最少张数 · 字典",
        "body_html": body,
    }


def _page_08_tbl_weights() -> dict[str, Any]:
    weight_specs = [
        ([1, 2, 4, 8], "二进制完美单盘", ""),
        ([1, 3, 5, 7], "2023-04 原题 ★", "hi-row"),
        ([1, 2, 3, 5], "斐波那契无缺口", ""),
        ([1, 2, 5, 10], "人民币面额组", ""),
        ([1, 2, 3, 5, 7], "5 枚全覆盖组", ""),
        ([2, 3, 5, 7], "四素数组（缺16!）", ""),
        ([1, 3, 9], "3 枚平衡三进制 ★", "gold-row"),
        ([1, 3, 9, 27], "4 枚平衡三进制 ★", "gold-row"),
    ]

    trs: list[str] = []
    for ws, tag, row_cls in weight_specs:
        single, double = calc_2023_04_weights(ws)
        max_w = sum(ws)
        pos_single = {k: v for k, v in single.items() if k > 0}
        miss_s = [k for k in range(1, max_w + 1) if k not in pos_single]
        multi_s = {k: v for k, v in pos_single.items() if v > 1}
        miss_d = [k for k in range(1, max_w + 1) if k not in double]
        uniq_d = (not miss_d) and all(v == 1 for v in double.values())

        poly_html = _fmt_poly(single, hi_multi=True)
        w_str = "{" + ",".join(str(x) for x in ws) + "}"
        s_stat = f"<strong>{len(pos_single)}</strong>/{max_w} 种<br/>({2**len(ws)-1} 方案)"

        if not miss_s:
            miss_txt = "缺口：无"
        elif len(miss_s) <= 8:
            miss_txt = "缺：" + ",".join(str(x) for x in miss_s)
        else:
            miss_txt = f"缺 {len(miss_s)} 个（2,5..38）"

        if not multi_s:
            multi_txt = "多方案：<strong>全唯一</strong>"
        elif len(multi_s) <= 5:
            multi_txt = "重：" + ", ".join(f"{k}g({v})" for k, v in multi_s.items())
        else:
            top = ", ".join(f"{k}g({v})" for k, v in multi_s.items() if v >= 3)
            multi_txt = f"共 {len(multi_s)} 个重（3法：{top}）"

        if uniq_d:
            d_txt = f'<span class="red-hi">1–{max_w} 全覆盖且唯一！</span>'
        elif not miss_d:
            d_txt = f"1–{max_w} 全覆盖（{len(double)}/{max_w}，不唯一）"
        else:
            d_txt = f'<span class="red-hi">{len(double)}/{max_w}，仍缺 {",".join(str(x) for x in miss_d)}g</span>'

        trs.append(
            f'<tr class="{row_cls}">'
            f'<td class="row-head mono">{w_str}<br/><span style="font-size:6pt;font-weight:700;color:#475569;">{tag}</span></td>'
            f'<td class="left mono" style="line-height:1.25;">{poly_html}</td>'
            f'<td class="mono">{s_stat}</td>'
            f'<td class="left">{miss_txt}<br/>{multi_txt}</td>'
            f'<td class="left">{d_txt}</td>'
            f"</tr>"
        )
    tbody = "\n".join(trs)

    # 平衡三进制 {1,3,9,27} 1..40g 唯一天平双盘称法速查矩阵（4 行 × 10 列）
    bt_rows: list[str] = []
    for base in (0, 10, 20, 30):
        tds = "".join(
            f'<td class="mono"><b>{base+j}</b>: {calc_balanced_ternary(base+j)}</td>'
            for j in range(1, 11)
        )
        bt_rows.append(f"<tr>{tds}</tr>")
    bt_tbody = "\n".join(bt_rows)

    tmpl = r"""
<div class="callout">
  <strong>双模型对照</strong>：① <strong>单盘子集（默认）</strong>：$G_1(x)=\prod_{i=1}^{n}(1+x^{w_i})$，非空总方案恒为 $2^n-1$，正重量种数 $=$ 正幂非零项数；② <strong>天平双盘加减</strong>：$G_2(x)=\prod_{i=1}^{n}(x^{-w_i}+1+x^{w_i})$，仅看正幂项 $k&gt;0$（负幂项与正幂项对称）。下表全部 8 组均由 Python 精确乘开，<strong>所有系数 $\ge 2$ 的重方案已标红</strong>！
</div>

<section class="panel">
  <div class="panel-head">
    <span class="panel-title">表 1 · 8 组高频砝码 / 硬币 0-1 母函数全展开大表（单盘 vs 天平双盘）</span>
    <span class="panel-note">Python 精确多项式乘法 + 系数和 $G_1(1)=2^n$ 全验算</span>
  </div>
  <div class="panel-body">
    <table class="data-tbl sm">
      <thead>
        <tr>
          <th style="width:12%;">砝码组</th>
          <th class="left" style="width:41%;">单盘完整展开 $G_1(x)=\prod(1+x^{w_i})$（重系数标红）</th>
          <th style="width:10%;">种数 / 方案</th>
          <th class="left" style="width:19%;">单盘缺口与重方案</th>
          <th class="left" style="width:18%;">天平双盘覆盖与唯一性</th>
        </tr>
      </thead>
      <tbody>
        __TBODY__
      </tbody>
    </table>
  </div>
</section>

<section class="panel">
  <div class="panel-head">
    <span class="panel-title">表 2 · 巴谢平衡三进制 {1, 3, 9, 27}：1–40g 天平双盘唯一称法全表</span>
    <span class="panel-note">正号放砝码盘，负号放物品盘；1–13g 仅需 {1,3,9}</span>
  </div>
  <div class="panel-body">
    <table class="data-tbl xs">
      <tbody>
        __BT_TBODY__
      </tbody>
    </table>
  </div>
</section>

<div class="grid-2">
  <section class="panel">
    <div class="panel-head">
      <span class="panel-title">有重数砝码 / 硬币母函数因子速查</span>
      <span class="panel-note">防漏幂次三连检</span>
    </div>
    <div class="panel-body" style="font-size:7.25pt;line-height:1.36;">
      <ul style="margin:0 0 0 3.5mm;padding:0;">
        <li><strong>重数有限（$w_i$ 有 $m_i$ 枚）</strong>：单盘因子 $1+x^{w_i}+x^{2w_i}+\cdots+x^{m_i w_i}=\frac{1-x^{(m_i+1)w_i}}{1-x^{w_i}}$（如 2 枚 3g $\to 1+x^3+x^6$）。</li>
        <li><strong>重数无限（任意张硬币找零）</strong>：因子 $\frac{1}{1-x^{w_i}}=\sum_{t=0}^{\infty}x^{t w_i}$。</li>
        <li><strong>手乘防错三连检</strong>：① 每次只乘一个新因子，把原指数集整体 $+w$ 再合并；② 每步核对<strong>系数之和 $= \prod(m_i+1)$</strong>（0-1 砝码即 $2^t$）；③ 核对<strong>最高次 $= \sum m_i w_i$</strong> 且首尾系数严格回文对称（$c_k = c_{W-k}$）！</li>
      </ul>
    </div>
  </section>

  <section class="panel">
    <div class="panel-head">
      <span class="panel-title">三大经典砝码极值结论（选择/填空秒杀）</span>
      <span class="panel-note">二进制 vs 三进制</span>
    </div>
    <div class="panel-body" style="font-size:7.25pt;line-height:1.36;">
      <ul style="margin:0 0 0 3.5mm;padding:0;">
        <li><strong>单盘最少砝码</strong>：二进制 $\{1,2,4,\dots,2^{n-1}\}$ 最优，可唯一称出 $1\text{–}(2^n-1)$，共需 $\lceil\log_2(N+1)\rceil$ 枚。</li>
        <li><strong>双盘最少砝码（巴谢定理）</strong>：三进制 $\{1,3,9,\dots,3^{n-1}\}$ 最优，可<strong>唯一</strong>称出 $1\text{–}\frac{3^n-1}{2}$！例：称 $1\text{–}13$ 只需 3 枚 <code>{1,3,9}</code>；称 $1\text{–}40$ 只需 4 枚 <code>{1,3,9,27}</code>（$n=5$ 可达 $121$）。</li>
        <li><strong>2023-04 双盘补缺实操</strong>：$\{1,3,5,7\}$ 单盘缺 <code>2g, 14g</code>，双盘补法为 $2=3-1$、$14=3+5+7-1$；而 $\{2,3,5,7\}$ 即使双盘也<strong>无法称出 16g</strong>（总和 17，缺 1g 做减数）。</li>
      </ul>
    </div>
  </section>
</div>
"""
    body = _fill(tmpl, {"__TBODY__": tbody, "__BT_TBODY__": bt_tbody})
    return {
        "page_num": 8,
        "id": "tbl-p8-weights",
        "theme": "theme-tbl",
        "title": "盲区 ④ · 8 组高频砝码 / 硬币 0-1 母函数全展开大表",
        "subtitle": "单盘全展开 · 双盘对照 · 三进制表",
        "body_html": body,
    }


def _page_09_tbl_keypad() -> dict[str, Any]:
    t1_trs: list[str] = []
    t2_trs: list[str] = []
    for L in (2, 3, 4, 5):
        s_res = calc_keypad_counts(L, SIMPLE_KEYPAD_FORB)
        a_res = calc_keypad_counts(L, ANDROID_KEYPAD_FORB)
        bf = s_res["by_five"]
        cls = "hi-row" if L == 4 else ""
        tag = " ★2023-10" if L == 4 else ""
        cols_5 = "".join(
            f'<td class="right mono">{bf[p]:,}</td>' if p in bf else '<td style="color:#cbd5e1;">—</td>'
            for p in range(1, 6)
        )
        t1_trs.append(
            f'<tr class="{cls}">'
            f'<td class="row-head">L = {L}{tag}</td>'
            f'<td class="right mono">{s_res["perm_all"]:,}</td>'
            f'<td class="right mono num-hi">{bf.get(0, 0):,}</td>'
            f"{cols_5}"
            f'<td class="right mono red-hi">{s_res["total"]:,}</td>'
            f'<td class="right mono">{s_res["perm_all"] - s_res["total"]:,}</td>'
            f"</tr>"
        )

        c_tot = a_res["by_first"]["corner"]
        e_tot = a_res["by_first"]["edge"]
        m_tot = a_res["by_first"]["center"]
        t2_trs.append(
            f'<tr class="{cls}">'
            f'<td class="row-head">L = {L}</td>'
            f'<td class="mono">{c_tot // 4:,} × 4 = <strong>{c_tot:,}</strong></td>'
            f'<td class="mono">{e_tot // 4:,} × 4 = <strong>{e_tot:,}</strong></td>'
            f'<td class="mono"><strong>{m_tot:,}</strong></td>'
            f'<td class="right mono red-hi">{a_res["total"]:,}</td>'
            f'<td class="right mono">−{s_res["total"] - a_res["total"]:,}</td>'
            f"</tr>"
        )

    all_and = calc_android_all_lengths()
    and_hdr = "".join(f"<th>L={L}</th>" for L, *_ in all_and)
    and_vals = "".join(
        f'<td class="mono{" red-hi" if L in (4, 5) else ""}">{tot:,}</td>' for L, _n1, _n2, _n5, tot in all_and
    )

    tmpl = r"""
<div class="grid-2">
  <section class="panel">
    <div class="panel-head">
      <span class="panel-title">模型 A · 2023 简版九键锁（仅 4 条过 5 禁对）</span>
      <span class="panel-note">2023-10 原型</span>
    </div>
    <div class="panel-body">
      <div class="p-split">
        __SVG_S__
        <div style="font-size:7.2pt;line-height:1.35;">
          <p style="margin:0 0 0.7mm 0;"><strong>禁连对（共 4 对）</strong>：<code>{1,9}, {2,8}, {3,7}, {4,6}</code>。</p>
          <p style="margin:0 0 0.7mm 0;"><strong>解锁条件</strong>：仅在 <strong>5 号键按下前</strong>禁止连续按上述正对键；按过 5 后立刻全部解锁。</p>
          <p style="margin:0 0 0.7mm 0;"><strong>与安卓区别</strong>：四边跨角（如 <code>1↔3</code>、<code>1↔7</code>）在简版中<strong>允许直连</strong>！</p>
          <p style="margin:0;"><strong>恒等对称</strong>：对任意 $L\ge 2$，<strong>5 在第 1 位 $\equiv$ 5 在第 2 位</strong>（均等于 $P(8,L-1)=8\cdot P(7,L-2)$）！</p>
        </div>
      </div>
    </div>
  </section>

  <section class="panel">
    <div class="panel-head">
      <span class="panel-title">模型 B · 完整安卓九宫格图案锁（8 条共线禁对）</span>
      <span class="panel-note">高危升级变式</span>
    </div>
    <div class="panel-body">
      <div class="p-split">
        __SVG_A__
        <div style="font-size:7.2pt;line-height:1.35;">
          <p style="margin:0 0 0.7mm 0;"><strong>禁连对（共 8 对）</strong>：红 4 对（过 5）<strong>再加蓝 4 对</strong>：<code>1↔3(过2)</code>、<code>1↔7(过4)</code>、<code>3↔9(过6)</code>、<code>7↔9(过8)</code>。</p>
          <p style="margin:0 0 0.7mm 0;"><strong>解锁条件</strong>：某条线段的中点若<strong>此前已被访问</strong>，即可合法跨过！</p>
          <p style="margin:0 0 0.7mm 0;"><strong>骑士跳始终合法</strong>：如 <code>1↔6</code>、<code>1↔8</code>、<code>2↔7</code> 等无格点遮挡，随时可直连。</p>
          <p style="margin:0;"><strong>$D_4$ 8 重对称</strong>：角 <code>1,3,7,9</code> 等价、边中 <code>2,4,6,8</code> 等价，只需算 3 棵树：$4N(1)+4N(2)+N(5)$！</p>
        </div>
      </div>
    </div>
  </section>
</div>

<section class="panel">
  <div class="panel-head">
    <span class="panel-title">表 1 · 2023 简版九键锁（$L = 2, 3, 4, 5$）按「5 的位置」精确全分解</span>
    <span class="panel-note">Python 暴力遍历全部 $P(9,L)$ 精确核验</span>
  </div>
  <div class="panel-body">
    <table class="data-tbl sm">
      <thead>
        <tr>
          <th style="width:13%;">按键长 $L$</th>
          <th class="right" style="width:10%;">$P(9,L)$</th>
          <th class="right" style="width:9%;">无 5</th>
          <th class="right" style="width:9%;">5在第1位</th>
          <th class="right" style="width:9%;">5在第2位</th>
          <th class="right" style="width:9%;">5在第3位</th>
          <th class="right" style="width:9%;">5在第4位</th>
          <th class="right" style="width:9%;">5在第5位</th>
          <th class="right" style="width:12%;">合法总数</th>
          <th class="right" style="width:11%;">淘汰非法数</th>
        </tr>
      </thead>
      <tbody>
        __T1_TRS__
      </tbody>
    </table>
    <div style="font-size:7pt;color:#475569;margin-top:0.8mm;">
      <strong>手算核对规律</strong>：5 在第 $j$ 位（$j\ge 2$）的计数 $= \text{「长 }(j-1)\text{ 无 5 合法前缀数」}\times P(9-j,\, L-j)$！例：$L=5$ 时 5 在第 5 位即长 4 无 5 数 $\mathbf{1,008}$；5 在第 4 位 $=240\times 5=\mathbf{1,200}$；5 在第 3 位 $=48\times P(6,2)=48\times 30=\mathbf{1,440}$。
    </div>
  </div>
</section>

<section class="panel">
  <div class="panel-head">
    <span class="panel-title">表 2 · 完整安卓九宫格图案锁（$L = 2, 3, 4, 5$）首键对称分解全表</span>
    <span class="panel-note">总计 $= 4\times N(\text{角}) + 4\times N(\text{边中}) + N(5)$</span>
  </div>
  <div class="panel-body">
    <table class="data-tbl sm">
      <thead>
        <tr>
          <th style="width:11%;">图案长 $L$</th>
          <th style="width:24%;">角键起（1, 3, 7, 9 ×4）</th>
          <th style="width:24%;">边中键起（2, 4, 6, 8 ×4）</th>
          <th style="width:12%;">中心键 5 起</th>
          <th class="right" style="width:15%;">安卓精确总数</th>
          <th class="right" style="width:14%;">比简版少</th>
        </tr>
      </thead>
      <tbody>
        __T2_TRS__
      </tbody>
    </table>
  </div>
</section>

<section class="panel">
  <div class="panel-head">
    <span class="panel-title">表 3 · 完整安卓锁手算树状分解示范（$L=2, 3$）+ 全长度 $L=1\dots 9$ 速查条</span>
    <span class="panel-note">考场遇 $L=3$ 升级题 30 秒直接手推出 320</span>
  </div>
  <div class="panel-body">
    <table class="data-tbl xs" style="margin-bottom:1mm;">
      <thead>
        <tr>
          <th style="width:14%;">首键类型（权重）</th>
          <th style="width:11%;">$L=2$ 可达</th>
          <th class="left" style="width:60%;">$L=3$ 第 2 键分枝与第 3 键可选数（逐枝相加，零遗漏！）</th>
          <th class="right" style="width:15%;">$L=3$ 小计</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td class="row-head">角键 1（×4）</td>
          <td class="mono">5 键</td>
          <td class="left mono">1→{2,4,6,8} 各余 <strong>6</strong> 选（4×6=24；注 1→2 已解锁 3 但仍不可回 1）；1→5 余 <strong>7</strong> 选</td>
          <td class="right mono num-hi">31 × 4 = 124</td>
        </tr>
        <tr>
          <td class="row-head">边中 2（×4）</td>
          <td class="mono">7 键</td>
          <td class="left mono">2→{1,3} 各 <strong>5</strong> 选(10)；2→{4,6} 各 <strong>6</strong> 选(12)；2→{7,9} 各 <strong>4</strong> 选(8)；2→5 余 <strong>7</strong> 选</td>
          <td class="right mono num-hi">37 × 4 = 148</td>
        </tr>
        <tr>
          <td class="row-head">中心 5（×1）</td>
          <td class="mono">8 键</td>
          <td class="left mono">5→{1,3,7,9} 各避 2 邻角剩 <strong>5</strong> 选(20)；5→{2,4,6,8} 对边已解锁故全通剩 <strong>7</strong> 选(28)</td>
          <td class="right mono num-hi">48 × 1 = 48</td>
        </tr>
      </tbody>
    </table>
    <table class="data-tbl xs">
      <thead><tr><th>安卓全长</th>__AND_HDR__<th>4–9 键总计</th></tr></thead>
      <tbody><tr><td class="row-head">精确图案数</td>__AND_VALS__<td class="mono red-hi">389,112</td></tr></tbody>
    </table>
  </div>
</section>

<div class="callout warn">
  <strong>考场三大审题防坑</strong>：① <strong>先看清是 4 禁对（简版）还是 8 禁对（完整安卓）</strong>：简版 $L=4$ 为 <strong>2,208</strong>，安卓 $L=4$ 为 <strong>1,624</strong>，差 584 种！② <strong>问「恰好 $L$ 键」还是「至少 $L$ 键」</strong>？如问「3 键或 4 键」则简版为 $400+2208=\mathbf{2,608}$，安卓为 $320+1624=\mathbf{1,944}$；③ <strong>骑士跳不共线</strong>：<code>1↔6, 1↔8, 2↔7, 2↔9, 3↔4, 3↔8, 4↔9, 6↔7</code> 中间无格点，两种模型均<strong>始终合法</strong>！
</div>
"""
    body = _fill(
        tmpl,
        {
            "__SVG_S__": _svg_keypad("simple", size=136),
            "__SVG_A__": _svg_keypad("android", size=136),
            "__T1_TRS__": "".join(t1_trs),
            "__T2_TRS__": "".join(t2_trs),
            "__AND_HDR__": and_hdr,
            "__AND_VALS__": and_vals,
        },
    )
    return {
        "page_num": 9,
        "id": "tbl-p9-keypad",
        "theme": "theme-tbl",
        "title": "盲区 ⑤ · 九键电子锁（简版）+ 完整安卓图案锁全解大表",
        "subtitle": "4对vs8对 · L=2..5 · 首键对称",
        "body_html": body,
    }


# ============================================================================
# 对外契约接口
# ============================================================================


def generate_pages() -> list[dict[str, Any]]:
    """返回第 1–9 页字典列表（严格符合 build_patch.py 契约）."""
    return [
        _page_01_orig(),
        _page_02_orig(),
        _page_03_orig(),
        _page_04_orig(),
        _page_05_tbl_samecolor(),
        _page_06_tbl_setpie(),
        _page_07_tbl_digitsum(),
        _page_08_tbl_weights(),
        _page_09_tbl_keypad(),
    ]


# ============================================================================
# 独立暴力/精确数学 assert 交叉验算套件
# ============================================================================


def run_all_assertions() -> None:
    """对全部 10 道 2023 真题 + 5 页速查表的每一个数值执行独立暴力交叉验算."""
    # --- 2023-01 ---
    valid_01, r_01, n0_01 = calc_2023_01_club_assignment()
    assert len(valid_01) == 4 and n0_01 == 4
    assert r_01 == [1, 6, 10, 4, 0]

    # --- 2023-02 ---
    u02, a02, b02, c02, t3_02 = 30, 18, 15, 12, 5
    s1_02 = a02 + b02 + c02
    t2_02 = (s1_02 - u02) - 2 * t3_02
    t1_02 = u02 - t2_02 - t3_02
    assert t2_02 == 5 and t1_02 == 20
    assert t1_02 + 2 * t2_02 + 3 * t3_02 == s1_02

    # --- 2023-03 ---
    caps_3000 = calc_digit_sum_caps(3000)
    assert sum(caps_3000.values()) == 3000
    assert len(caps_3000) == 29 and min(caps_3000) == 1 and max(caps_3000) == 29
    assert caps_3000[1] == 4 and caps_3000[28] == 4 and caps_3000[29] == 1
    assert caps_3000[2] == 10 and caps_3000[27] == 10
    assert [s for s, c in caps_3000.items() if c < 5] == [1, 28, 29]
    assert calc_pigeonhole_min(caps_3000, 6) == 140
    assert calc_pigeonhole_min(caps_3000, 6) * 10 == 1400

    # --- 2023-04 ---
    s04, d04 = calc_2023_04_weights([1, 3, 5, 7])
    assert sum(s04.values()) == 16
    assert len([k for k in s04 if k > 0]) == 14
    assert s04[8] == 2 and 2 not in s04 and 14 not in s04
    assert all(s04[k] == 1 for k in s04 if k not in (0, 8))
    assert len(d04) == 16 and set(d04.keys()) == set(range(1, 17))

    # --- 2023-05 ---
    rows_05, r0_05, r1_05, nxt_05 = calc_2023_05_cantor([8, 5, 9, 3, 7, 6, 4, 2, 1])
    assert len(rows_05) == 9
    assert r0_05 == 307079 and r1_05 == 307080
    assert nxt_05 == [8, 5, 9, 4, 1, 2, 3, 6, 7]
    _, _, r1_nxt, _ = calc_2023_05_cantor(nxt_05)
    assert r1_nxt == r1_05 + 1
    inv_p, _ = calc_inverse_cantor(307080, 9)
    assert inv_p == [8, 5, 9, 3, 7, 6, 4, 2, 1]

    # --- 2023-06 ---
    assert 2 * 42 == 84 > 64 + 19 == 83

    # --- 2023-07 ---
    d07 = calc_samecolor_pairs(5)
    assert d07["lin_total"] == 39480
    assert d07["lin_terms"] == [113400, -113400, 50400, -12600, 1800, -120]
    assert calc_multiset_no_adj_dp((2, 2, 2, 2, 2)) == 39480

    # --- 2023-08 ---
    brute_08 = sum(1 for x in range(1, 50001) if x % 17 and x % 23 and x % 31)
    pie_08 = (
        50000
        - (50000 // 17 + 50000 // 23 + 50000 // 31)
        + (50000 // (17 * 23) + 50000 // (17 * 31) + 50000 // (23 * 31))
        - (50000 // (17 * 23 * 31))
    )
    assert brute_08 == pie_08 == 43561

    # --- 2023-09 ---
    assert 1 + 54 * 2 == 109 and (109 // 2) + 1 == 55 and (109 // 2) + 2 == 56

    # --- 2023-10 ---
    kp4 = calc_keypad_counts(4, SIMPLE_KEYPAD_FORB)
    assert kp4["total"] == 2208
    assert kp4["by_five"] == {0: 1008, 1: 336, 2: 336, 3: 288, 4: 240}

    # --- p.5 全家族大表（含 m<=4 全排列暴力旋转去重） ---
    expected_lin = {2: 2, 3: 30, 4: 864, 5: 39480, 6: 2631600, 7: 241133760}
    expected_rot = {2: 1, 3: 5, 4: 96, 5: 3528, 6: 199620, 7: 15908400}
    for m in range(2, 8):
        res = calc_samecolor_pairs(m)
        assert res["lin_total"] == expected_lin[m]
        assert res["circ_rot"] == expected_rot[m]
        assert res["lin_terms"][0] + res["lin_terms"][1] == 0
    for m in (2, 3, 4):
        balls = [c for c in range(m) for _ in range(2)]
        lin_brute = 0
        rot_set: set[tuple[int, ...]] = set()
        for perm in set(itertools.permutations(balls)):
            if all(perm[i] != perm[i + 1] for i in range(2 * m - 1)):
                lin_brute += 1
            if all(perm[i] != perm[(i + 1) % (2 * m)] for i in range(2 * m)):
                rots = [perm[r:] + perm[:r] for r in range(2 * m)]
                rot_set.add(min(rots))
        assert lin_brute == expected_lin[m]
        assert len(rot_set) == expected_rot[m]
    for cnt, exp in [
        ((3, 2, 2), 38),
        ((3, 3, 2), 74),
        ((3, 3, 3), 174),
        ((4, 2, 2), 24),
        ((4, 3, 2), 79),
        ((3, 3, 3, 3), 41304),
    ]:
        assert calc_multiset_no_adj_dp(cnt) == exp
        assert calc_multiset_no_adj_laguerre(cnt) == exp
    assert 1680 - 3360 + 2940 - 1440 + 420 - 72 + 6 == 174

    # --- p.6 三集合实战A + 四集合实战B 核验 ---
    assert 6 + 24 + 16 + 4 == 50 and 24 + 2 * 16 + 3 * 4 == 68
    T_ex = [7, 58, 26, 6, 3]
    assert sum(T_ex) == 100
    S_ex = [100] + [sum(math.comb(j, k) * T_ex[j] for j in range(k, 5)) for k in range(1, 5)]
    assert S_ex == [100, 140, 62, 18, 3]
    for j in range(5):
        rec = sum(((-1) ** (k - j)) * math.comb(k, j) * S_ex[k] for k in range(j, 5))
        assert rec == T_ex[j]

    # --- p.7 数位和容量与最不利矩阵 ---
    for lim in (999, 1000, 2000, 3000, 5000, 9999):
        caps = calc_digit_sum_caps(lim)
        assert sum(caps.values()) == lim
    assert calc_pigeonhole_min(calc_digit_sum_caps(999), 6) == 128
    assert calc_pigeonhole_min(calc_digit_sum_caps(1000), 6) == 129
    assert calc_pigeonhole_min(calc_digit_sum_caps(2000), 6) == 135
    assert calc_pigeonhole_min(calc_digit_sum_caps(5000), 6) == 150
    assert calc_pigeonhole_min(calc_digit_sum_caps(9999), 6) == 175

    # --- p.8 八组砝码 + 平衡三进制 1..40 ---
    for ws, exp_s, exp_d in [
        ([1, 2, 4, 8], 15, 15),
        ([1, 3, 5, 7], 14, 16),
        ([1, 2, 3, 5], 11, 11),
        ([1, 2, 5, 10], 15, 18),
        ([1, 2, 3, 5, 7], 18, 18),
        ([2, 3, 5, 7], 11, 16),
        ([1, 3, 9], 7, 13),
        ([1, 3, 9, 27], 15, 40),
    ]:
        s_m, d_m = calc_2023_04_weights(ws)
        assert sum(s_m.values()) == 2 ** len(ws)
        assert len([k for k in s_m if k > 0]) == exp_s
        assert len(d_m) == exp_d
    _, d_tern = calc_2023_04_weights([1, 3, 9, 27])
    assert all(v == 1 for v in d_tern.values()) and len(d_tern) == 40
    for w in range(1, 41):
        expr = calc_balanced_ternary(w)
        assert eval(expr) == w  # noqa: S307 (纯整数加减验证)

    # --- p.9 简版九键锁 vs 完整安卓九宫格锁 ---
    exp_simple = {2: 64, 3: 400, 4: 2208, 5: 10464}
    exp_android = {2: 56, 3: 320, 4: 1624, 5: 7152}
    for L in (2, 3, 4, 5):
        sr = calc_keypad_counts(L, SIMPLE_KEYPAD_FORB)
        ar = calc_keypad_counts(L, ANDROID_KEYPAD_FORB)
        assert sr["total"] == exp_simple[L]
        assert sr["by_five"][1] == sr["by_five"][2]
        assert ar["total"] == exp_android[L]
        assert ar["by_first"]["corner"] % 4 == 0 and ar["by_first"]["edge"] % 4 == 0
    all_and = calc_android_all_lengths()
    assert [x[4] for x in all_and] == [9, 56, 320, 1624, 7152, 26016, 72912, 140704, 140704]
    assert sum(x[4] for x in all_and if x[0] >= 4) == 389112

    # --- 页面契约校验 ---
    pages = generate_pages()
    assert [p["page_num"] for p in pages] == list(range(1, 10))
    assert [p["theme"] for p in pages] == ["theme-orig"] * 4 + ["theme-tbl"] * 5
    for p in pages:
        for req_k in ("page_num", "id", "theme", "title", "subtitle", "body_html"):
            assert req_k in p and p[req_k]


if __name__ == "__main__":
    run_all_assertions()
    print("✅ gen_orig_and_tables.py: 全部 10 道 2023 真题 + 5 页速查表数学 assert 100% 通过！（p.1–p.9 共 9 页）")
