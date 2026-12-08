#!/usr/bin/env python3
"""Generate Vol.1/Full Handbook problems for C7:
PPT 2 Ordinary Generating Functions (Dice / Equations / Coins / Balls-in-Boxes)
& Recurrence Relations Sniper Pool (64 problems total).

Breakdown (64 problems = 6 single + 58 double = 35 A4 pages):
  - C7A: Dice sum OGF full sweep (20 double = 10 pages)
  - C7B: Constrained integer equations, coins & balls-in-boxes OGF (14 double = 7 pages)
  - C7C: Digit '5'/'0' parity coupled recurrences & OGF/EGF (6 single w/ SVG + 6 double = 9 pages)
  - C7D: Combinatorial recurrences & clean-integer characteristic-root sniper pool (18 double = 9 pages)

Every mathematical result is strictly cross-verified in Python via `assert`:
  - All dice / equation / coin problems: polynomial multiplication AND itertools.product brute force.
  - All recurrence problems: closed form evaluated at n = 0..6 (or 1..6) asserted equal to
    direct recurrence iteration (plus brute-force enumeration & OGF series expansion).
"""

from __future__ import annotations

from fractions import Fraction
import itertools
import math
import re
import xml.etree.ElementTree as ET
from typing import Any, Callable


MODULE_CODE = "C7"
MODULE_TITLE = "C7 · 母函数 OGF 计数与递推关系精准狙击池"


# =============================================================================
# 1. Exact Mathematical Primitives (Polynomials, Quadratic Fields, Verification)
# =============================================================================


def poly_mul(a: list[int], b: list[int], max_deg: int | None = None) -> list[int]:
    """Exact integer polynomial multiplication, optionally truncated to degree <= max_deg."""
    if not a or not b:
        return [0]
    out_len = len(a) + len(b) - 1
    if max_deg is not None:
        out_len = min(out_len, max_deg + 1)
    res = [0] * out_len
    for i, ai in enumerate(a):
        if ai == 0 or i >= out_len:
            continue
        limit_j = min(len(b), out_len - i)
        for j in range(limit_j):
            bj = b[j]
            if bj:
                res[i + j] += ai * bj
    return res


def poly_pow(base: list[int], exp: int, max_deg: int | None = None) -> list[int]:
    """Exact integer polynomial exponentiation."""
    res = [1]
    b = list(base)
    e = exp
    while e > 0:
        if e & 1:
            res = poly_mul(res, b, max_deg)
        e >>= 1
        if e > 0:
            b = poly_mul(b, b, max_deg)
    return res


def poly_div_series(num: list[Fraction], den: list[Fraction], n_terms: int) -> list[Fraction]:
    """Expand rational function num(x)/den(x) up to x^(n_terms-1) with den[0] != 0."""
    assert den and den[0] != 0
    d0 = den[0]
    out: list[Fraction] = []
    for k in range(n_terms):
        val = num[k] if k < len(num) else Fraction(0)
        for j in range(1, min(k + 1, len(den))):
            val -= den[j] * out[k - j]
        out.append(val / d0)
    return out


class QuadField:
    """Exact arithmetic in Q(sqrt(d)) represented as a + b*sqrt(d)."""

    __slots__ = ("a", "b", "d")

    def __init__(self, a: Fraction | int, b: Fraction | int, d: int) -> None:
        self.a = Fraction(a)
        self.b = Fraction(b)
        self.d = d

    def __add__(self, other: QuadField) -> QuadField:
        assert self.d == other.d
        return QuadField(self.a + other.a, self.b + other.b, self.d)

    def __sub__(self, other: QuadField) -> QuadField:
        assert self.d == other.d
        return QuadField(self.a - other.a, self.b - other.b, self.d)

    def __mul__(self, other: QuadField) -> QuadField:
        assert self.d == other.d
        return QuadField(
            self.a * other.a + self.b * other.b * self.d,
            self.a * other.b + self.b * other.a,
            self.d,
        )

    def __truediv__(self, other: QuadField) -> QuadField:
        assert self.d == other.d
        norm = other.a * other.a - other.b * other.b * self.d
        assert norm != 0
        conj = QuadField(other.a, -other.b, self.d)
        prod = self * conj
        return QuadField(prod.a / norm, prod.b / norm, self.d)

    def __pow__(self, n: int) -> QuadField:
        assert n >= 0
        res = QuadField(1, 0, self.d)
        base = self
        e = n
        while e > 0:
            if e & 1:
                res = res * base
            e >>= 1
            if e > 0:
                base = base * base
        return res

    def as_exact_int(self) -> int:
        assert self.b == 0, f"Expected rational integer, got {self.a} + {self.b}*sqrt({self.d})"
        assert self.a.denominator == 1, f"Expected integer, got {self.a}"
        return self.a.numerator


def comb_exact(n: int, r: int) -> int:
    if r < 0 or r > n:
        return 0
    return math.comb(n, r)


def fmt_signed_terms(terms: list[tuple[int, str]]) -> str:
    """Join (sign, expr) pairs into 'e0 - e1 + e2 ...'."""
    parts: list[str] = []
    for idx, (sgn, expr) in enumerate(terms):
        if idx == 0:
            parts.append(expr if sgn >= 0 else f"-{expr}")
        else:
            parts.append(f" + {expr}" if sgn >= 0 else f" - {expr}")
    return "".join(parts)


def fmt_binom_expansion_1_minus_xd(k: int, d: int, max_deg: int) -> str:
    """Format (1 - x^d)^k showing all terms up to max_deg plus ellipsis if truncated."""
    parts: list[str] = []
    shown_all = True
    for j in range(k + 1):
        deg = d * j
        if deg > max_deg:
            shown_all = False
            break
        c = math.comb(k, j)
        sgn = 1 if j % 2 == 0 else -1
        if j == 0:
            term = "1"
        else:
            coeff_s = "" if c == 1 else str(c)
            term = f"{coeff_s}x^{{{deg}}}"
        if j == 0:
            parts.append(term)
        else:
            parts.append(f" + {term}" if sgn > 0 else f" - {term}")
    if not shown_all:
        parts.append(" + \\cdots")
    return "".join(parts)


# =============================================================================
# 2. C7A: Dice Sum OGF Full Sweep (20 double = 10 pages)
# =============================================================================


def solve_dice_verified(k: int, S: int) -> dict[str, Any]:
    """Compute dice sum count for k distinguishable 6-sided dice summing to S.
    Triple-verified: polynomial multiplication, brute-force itertools.product, and formula.
    """
    m = S - k
    # 1) Polynomial multiplication
    die_poly = [0, 1, 1, 1, 1, 1, 1]
    prod_poly = poly_pow(die_poly, k)
    poly_ans = prod_poly[S] if 0 <= S < len(prod_poly) else 0

    # 2) Brute-force enumeration via itertools.product
    bf_ans = sum(1 for tup in itertools.product(range(1, 7), repeat=k) if sum(tup) == S)

    # 3) Negative binomial / inclusion-exclusion formula
    j_max = m // 6
    terms: list[dict[str, int]] = []
    formula_ans = 0
    for j in range(j_max + 1):
        sgn = 1 if j % 2 == 0 else -1
        c_k_j = math.comb(k, j)
        n_top = m - 6 * j + k - 1
        c_nb = math.comb(n_top, k - 1)
        val = sgn * c_k_j * c_nb
        formula_ans += val
        terms.append(
            {
                "j": j,
                "sgn": sgn,
                "c_k_j": c_k_j,
                "rem": m - 6 * j,
                "n_top": n_top,
                "c_nb": c_nb,
                "abs_val": c_k_j * c_nb,
                "val": val,
            }
        )

    assert poly_ans == bf_ans == formula_ans, (
        f"Dice mismatch k={k}, S={S}: poly={poly_ans}, bf={bf_ans}, formula={formula_ans}"
    )

    # Symmetry check: S_sym = 7k - S
    S_sym = 7 * k - S
    sym_ans = prod_poly[S_sym] if 0 <= S_sym < len(prod_poly) else 0
    assert sym_ans == formula_ans

    return {
        "k": k,
        "S": S,
        "m": m,
        "j_max": j_max,
        "terms": terms,
        "answer": formula_ans,
        "S_sym": S_sym,
    }


def build_c7a_problems() -> list[dict[str, Any]]:
    specs: list[tuple[int, int, str, str]] = [
        # 3 dice: S in {7, 8, 9, 10, 11(A6), 12, 13, 14} (8 problems)
        (3, 7, "C7A 3骰全覆盖 · PPT2 变式", ""),
        (3, 8, "C7A 3骰全覆盖 · PPT2 变式", ""),
        (3, 9, "C7A 3骰全覆盖 · PPT2 变式", ""),
        (3, 10, "C7A 3骰全覆盖 · 峰值对称点", ""),
        (3, 11, "讲义 A6 原题 · PPT2 S15–24", "（A6 原题）"),
        (3, 12, "C7A 3骰全覆盖 · PPT2 变式", ""),
        (3, 13, "C7A 3骰全覆盖 · PPT2 变式", ""),
        (3, 14, "C7A 3骰全覆盖 · PPT2 变式", ""),
        # 4 dice: S in {10..19} (10 problems, S=15 is PPT2 例1 原题)
        (4, 10, "C7A 4骰全覆盖 · PPT2 例1邻域", ""),
        (4, 11, "C7A 4骰全覆盖 · PPT2 例1邻域", ""),
        (4, 12, "C7A 4骰全覆盖 · PPT2 例1邻域", ""),
        (4, 13, "C7A 4骰全覆盖 · PPT2 例1邻域", ""),
        (4, 14, "C7A 4骰全覆盖 · 4骰峰值点", ""),
        (4, 15, "PPT2 例1 原题（S24）", "（PPT2 例1 原题）"),
        (4, 16, "C7A 4骰全覆盖 · PPT2 例1邻域", ""),
        (4, 17, "C7A 4骰全覆盖 · PPT2 例1邻域", ""),
        (4, 18, "C7A 4骰全覆盖 · PPT2 例1邻域", ""),
        (4, 19, "C7A 4骰全覆盖 · PPT2 例1邻域", ""),
        # 5 dice: S in {15, 18} (2 problems)
        (5, 15, "C7A 5骰高频狙击 · PPT2 拓展", ""),
        (5, 18, "C7A 5骰高频狙击 · 5骰峰值点", ""),
    ]
    assert len(specs) == 20

    problems: list[dict[str, Any]] = []
    for idx, (k, S, src, tag_suffix) in enumerate(specs, start=1):
        pid = f"C7A-{idx:02d}"
        res = solve_dice_verified(k, S)
        m = res["m"]
        j_max = res["j_max"]
        ans = res["answer"]
        S_sym = res["S_sym"]

        # Build explicit numerator polynomial up to m + next cutoff term
        num_poly_str = fmt_binom_expansion_1_minus_xd(k, 6, m)
        cutoff_deg = 6 * (j_max + 1)

        # Build symbolic term-by-term expression and numeric term-by-term expression
        sym_pairs: list[tuple[int, str]] = []
        mid_pairs: list[tuple[int, str]] = []
        num_pairs: list[tuple[int, str]] = []
        detail_bits: list[str] = []
        for t in res["terms"]:
            j = t["j"]
            sgn = t["sgn"]
            ckj = t["c_k_j"]
            ntop = t["n_top"]
            cnb = t["c_nb"]
            aval = t["abs_val"]
            sym_pairs.append((sgn, f"\\binom{{{k}}}{{{j}}}\\binom{{{ntop}}}{{{k - 1}}}"))
            if ckj == 1:
                mid_pairs.append((sgn, f"{cnb}"))
                detail_bits.append(f"$j={j}$：$\\binom{{{ntop}}}{{{k - 1}}}={cnb}$")
            else:
                mid_pairs.append((sgn, f"{ckj}\\times {cnb}"))
                detail_bits.append(
                    f"$j={j}$：$\\binom{{{k}}}{{{j}}}\\binom{{{ntop}}}{{{k - 1}}}={ckj}\\times {cnb}={aval}$"
                )
            num_pairs.append((sgn, str(aval)))

        sym_exp = fmt_signed_terms(sym_pairs)
        num_exp = fmt_signed_terms(num_pairs)
        vars_str = "+".join(f"y_{i}" for i in range(1, k + 1))

        statement_html = (
            f"同时掷 ${k}$ 颗<strong>有区分</strong>（编号 $1\\text{{–}}{k}$）的六面骰子，每颗点数为 $1\\text{{–}}6$。"
            f"求这 ${k}$ 颗骰子点数之和恰好为 ${S}$ 的结果数（等价于方程 ${vars_str}={S},\\;1\\le y_i\\le 6$ 的整数解数）。"
        )

        steps_html = (
            '<ol class="step-list">'
            f"<li><strong>建 OGF 并提 $x^{{{k}}}$ 降次：</strong>"
            f"每颗骰子对应因子 $x+x^2+\\cdots+x^6=x\\dfrac{{1-x^6}}{{1-x}}$，总母函数 $G(x)=(x+x^2+\\cdots+x^6)^{{{k}}}$。"
            f"令 $z_i=y_i-1\\in\\{{0,\\dots,5\\}}$ 提公因子 $x^{{{k}}}$（目标次降为 $m={S}-{k}={m}$）："
            f"$[x^{{{S}}}]G(x)=[x^{{{m}}}](1+x+\\cdots+x^5)^{{{k}}}=[x^{{{m}}}](1-x^6)^{{{k}}}(1-x)^{{-{k}}}$。</li>"
            f"<li><strong>分子二项展开与分母负二项展开：</strong>"
            f"分子 $(1-x^6)^{{{k}}}=\\sum_{{j=0}}^{{{k}}}(-1)^j\\binom{{{k}}}{{j}}x^{{6j}}={num_poly_str}$"
            f"（$x^{{{cutoff_deg}}}$ 及更高次超出 $x^{{{m}}}$ 截断，有效上限 $\\lfloor {m}/6\\rfloor={j_max}$）；"
            f"分母 $(1-x)^{{-{k}}}=\\sum_{{t=0}}^{{\\infty}}\\binom{{t+{k - 1}}}{{{k - 1}}}x^t$。</li>"
            f"<li><strong>套用提系数公式：</strong>"
            f"$[x^{{{m}}}](1-x^6)^{{{k}}}(1-x)^{{-{k}}}=\\sum_{{j=0}}^{{{j_max}}}(-1)^j\\binom{{{k}}}{{j}}\\binom{{{m}-6j+{k - 1}}}{{{k - 1}}}={sym_exp}$。</li>"
            f"<li><strong>逐项代入数值计算：</strong>{'；'.join(detail_bits)}。合计得 "
            f"${num_exp}=\\mathbf{{{ans}}}$ 种。</li>"
            "</ol>"
        )

        sym_note = (
            f"对称中心自检：$2\\times {S}=7\\times {k}$ 恰为对称轴（均值点）。"
            if S == S_sym
            else f"对称性速检：$f({k},{S})=f({k},7\\times {k}-{S})=f({k},{S_sym})={ans}$（翻转每颗骰子 $y_i\\mapsto 7-y_i$ 一一对应）。"
        )
        check_html = (
            f"Python 多项式乘法 $[x^{{{S}}}](x+\\cdots+x^6)^{{{k}}}={ans}$ 与 $6^{{{k}}}={6**k}$ 暴力枚举双重断言一致。"
            f"{sym_note} <strong>易错点：</strong>提 $x^{{{k}}}$ 后目标次必减 ${k}$ 得 $m={m}$，负二项组合数上标是 $m-6j+({k}-1)$。"
        )

        problems.append(
            {
                "id": pid,
                "module": MODULE_CODE,
                "module_title": MODULE_TITLE,
                "subfamily": "C7A · 骰子点数和 OGF 全打穿",
                "layout": "double",
                "params_tag": f"{k}颗有区分6面骰 | 总点数 S={S} (m={m}) | 有效项 j≤{j_max}",
                "title": f"{k} 颗有区分六面骰点数和为 {S}{tag_suffix}",
                "source_ref": src,
                "answer_short": str(ans),
                "statement_html": statement_html,
                "visual_svg": "",
                "visual_caption": "",
                "steps_html": steps_html,
                "check_html": check_html,
            }
        )

    assert len(problems) == 20
    return problems


# =============================================================================
# 3. C7B: Constrained Equations, Coins & Balls-in-Boxes OGF (14 double = 7 pages)
# =============================================================================


def solve_homogeneous_bounded_eq(k: int, bounds: list[tuple[int, int]], S: int) -> dict[str, Any]:
    """Solve x_1+...+x_k = S with lo_i <= x_i <= hi_i where all spans (hi_i - lo_i + 1) are equal."""
    assert len(bounds) == k
    spans = {hi - lo + 1 for lo, hi in bounds}
    assert len(spans) == 1
    w = next(iter(spans))
    shift = sum(lo for lo, _ in bounds)
    m = S - shift

    # 1) Polynomial multiplication
    poly = [1]
    for lo, hi in bounds:
        f = [0] * (hi + 1)
        for v in range(lo, hi + 1):
            f[v] = 1
        poly = poly_mul(poly, f, S)
    poly_ans = poly[S] if 0 <= S < len(poly) else 0

    # 2) Brute force
    bf_ans = sum(
        1 for tup in itertools.product(*[range(lo, hi + 1) for lo, hi in bounds]) if sum(tup) == S
    )

    # 3) Formula
    j_max = m // w if m >= 0 else -1
    terms: list[dict[str, int]] = []
    formula_ans = 0
    for j in range(j_max + 1):
        sgn = 1 if j % 2 == 0 else -1
        ckj = math.comb(k, j)
        ntop = m - w * j + k - 1
        cnb = math.comb(ntop, k - 1)
        val = sgn * ckj * cnb
        formula_ans += val
        terms.append({"j": j, "sgn": sgn, "ckj": ckj, "ntop": ntop, "cnb": cnb, "abs_val": ckj * cnb, "val": val})

    assert poly_ans == bf_ans == formula_ans, f"Bounded eq mismatch: {poly_ans}, {bf_ans}, {formula_ans}"
    return {"k": k, "bounds": bounds, "w": w, "shift": shift, "m": m, "j_max": j_max, "terms": terms, "answer": formula_ans}


def solve_domain_eq_verified(domains: list[list[int]], S: int) -> int:
    """Solve sum(x_i)=S over finite per-variable domains via poly mult AND brute force."""
    poly = [1]
    for dom in domains:
        f = [0] * (S + 1)
        for v in dom:
            if 0 <= v <= S:
                f[v] += 1
        poly = poly_mul(poly, f, S)
    poly_ans = poly[S] if 0 <= S < len(poly) else 0
    bf_ans = sum(1 for tup in itertools.product(*domains) if sum(tup) == S)
    assert poly_ans == bf_ans, f"Domain eq mismatch: poly={poly_ans}, bf={bf_ans}"
    return poly_ans


def build_c7b_problems() -> list[dict[str, Any]]:
    problems: list[dict[str, Any]] = []
    subfam = "C7B · 约束不定方程、硬币兑换与球盒 OGF"

    # --- Part 1: 6 Bounded Integer Equation Problems (C7B-01 .. C7B-06) ---
    eq_specs: list[tuple[str, list[tuple[int, int]], int, str, str]] = [
        (
            "C7B-01",
            [(0, 5), (0, 5), (0, 5)],
            12,
            "同上界不定方程：x₁+x₂+x₃=12 (0≤xᵢ≤5)",
            "PPT2 约束方程高频型",
        ),
        (
            "C7B-02",
            [(1, 4), (1, 4), (1, 4)],
            10,
            "正整数上下界方程：x₁+x₂+x₃=10 (1≤xᵢ≤4)",
            "PPT2 约束方程高频型",
        ),
        (
            "C7B-03",
            [(0, 3), (1, 4), (2, 5)],
            9,
            "异上下界平移齐化：x₁+x₂+x₃=9 (0≤x₁≤3, 1≤x₂≤4, 2≤x₃≤5)",
            "PPT2 异界平移技巧",
        ),
        (
            "C7B-04",
            [(1, 5), (1, 5), (1, 5), (1, 5)],
            14,
            "四元上下界方程：x₁+x₂+x₃+x₄=14 (1≤xᵢ≤5)",
            "PPT2 四元超界容斥",
        ),
        (
            "C7B-05",
            [(0, 3), (0, 3), (0, 3), (0, 3)],
            10,
            "四元同上界与互补对称：x₁+x₂+x₃+x₄=10 (0≤xᵢ≤3)",
            "PPT2 互补对称速算",
        ),
        (
            "C7B-06",
            [(2, 7), (2, 7), (2, 7)],
            15,
            "高下界平移方程：x₁+x₂+x₃=15 (2≤xᵢ≤7)",
            "PPT2 高下界归零型",
        ),
    ]

    for pid, bounds, S, title, src in eq_specs:
        k = len(bounds)
        res = solve_homogeneous_bounded_eq(k, bounds, S)
        w = res["w"]
        shift = res["shift"]
        m = res["m"]
        j_max = res["j_max"]
        ans = res["answer"]

        var_sum = "+".join(f"x_{i}" for i in range(1, k + 1))
        if len(set(bounds)) == 1:
            lo, hi = bounds[0]
            cond_tex = f"{lo}\\le x_i\\le {hi}\\;(i=1,\\dots,{k})"
            cond_plain = f"{lo}≤xᵢ≤{hi}"
            shift_desc = (
                f"下界已为 $0$（无需平移，$m={S}$）"
                if shift == 0
                else f"令 $y_i=x_i-{lo}\\in\\{{0,\\dots,{w - 1}\\}}$，提 $x^{{{shift}}}$ 得降次目标 $m={S}-{shift}={m}$"
            )
            factor_tex = (
                f"(1+x+\\cdots+x^{{{hi}}})^{{{k}}}"
                if lo == 0
                else f"(x^{{{lo}}}+\\cdots+x^{{{hi}}})^{{{k}}}"
            )
        else:
            cond_tex = ",\\;".join(f"{lo}\\le x_{i}\\le {hi}" for i, (lo, hi) in enumerate(bounds, 1))
            cond_plain = ", ".join(f"{lo}≤x_{i}≤{hi}" for i, (lo, hi) in enumerate(bounds, 1))
            shift_desc = (
                "令 $y_1=x_1,\\;y_2=x_2-1,\\;y_3=x_3-2$，三变量神奇齐化为同一区间 $0\\le y_i\\le 3$！"
                f"提 $x^{{0+1+2}}=x^{{{shift}}}$ 后目标降为 $m={S}-{shift}={m}$"
            )
            factor_tex = "(1+\\cdots+x^3)(x+\\cdots+x^4)(x^2+\\cdots+x^5)"

        num_str = fmt_binom_expansion_1_minus_xd(k, w, m)
        sym_pairs = [(t["sgn"], f"\\binom{{{k}}}{{{t['j']}}}\\binom{{{t['ntop']}}}{{{k - 1}}}") for t in res["terms"]]
        num_pairs = [(t["sgn"], str(t["abs_val"])) for t in res["terms"]]
        detail_bits = [
            f"$j={t['j']}$：$\\binom{{{k}}}{{{t['j']}}}\\binom{{{t['ntop']}}}{{{k - 1}}}={t['ckj']}\\times {t['cnb']}={t['abs_val']}$"
            for t in res["terms"]
        ]

        # Complement symmetry note (if sum(hi)-S is smaller than m)
        comp_m = sum(hi for _, hi in bounds) - S
        sym_tip = ""
        if 0 <= comp_m < m:
            assert comb_exact(comp_m + k - 1, k - 1) == ans if comp_m < w else True
            sym_tip = (
                f" <strong>互补偷懒法：</strong>令 $u_i=\\text{{上界}}-x_i$，则 $\\sum u_i={comp_m}&lt;{w}$，无超界项，秒得 $\\binom{{{comp_m}+{k - 1}}}{{{k - 1}}}={ans}$！"
                if comp_m < w
                else f" 互补换元 $\\sum u_i={comp_m}$ 亦可交叉验证。"
            )

        statement_html = f"求不定方程 ${var_sum}={S}$ 满足 ${cond_tex}$ 的整数解个数。"
        steps_html = (
            '<ol class="step-list">'
            f"<li><strong>构造 OGF 与下界归零：</strong>总母函数 $G(x)={factor_tex}$。{shift_desc}，"
            f"故所求为 $[x^{{{S}}}]G(x)=[x^{{{m}}}](1+x+\\cdots+x^{{{w - 1}}})^{{{k}}}=[x^{{{m}}}]\\dfrac{{(1-x^{{{w}}})^{{{k}}}}}{{(1-x)^{{{k}}}}}$。</li>"
            f"<li><strong>分子二项 + 分母负二项：</strong>"
            f"$(1-x^{{{w}}})^{{{k}}}=\\sum_{{j=0}}^{{{k}}}(-1)^j\\binom{{{k}}}{{j}}x^{{{w}j}}={num_str}$（有效上限 $\\lfloor {m}/{w}\\rfloor={j_max}$）；"
            f"$(1-x)^{{-{k}}}=\\sum_{{t\\ge 0}}\\binom{{t+{k - 1}}}{{{k - 1}}}x^t$。</li>"
            f"<li><strong>套用提系数公式：</strong>"
            f"$[x^{{{m}}}]G_0(x)=\\sum_{{j=0}}^{{{j_max}}}(-1)^j\\binom{{{k}}}{{j}}\\binom{{{m}-{w}j+{k - 1}}}{{{k - 1}}}={fmt_signed_terms(sym_pairs)}$。</li>"
            f"<li><strong>逐项求值：</strong>{'；'.join(detail_bits)}，合计 ${fmt_signed_terms(num_pairs)}=\\mathbf{{{ans}}}$ 组。</li>"
            "</ol>"
        )
        check_html = (
            f"Python 多项式乘法与暴力枚举双重断言均为 $\\mathbf{{{ans}}}$。{sym_tip}"
            f"注意闭区间 $[a,b]$ 的等比分子幂次是 $(b-a+1)={w}$，不是 $b-a$！"
        )

        problems.append(
            {
                "id": pid,
                "module": MODULE_CODE,
                "module_title": MODULE_TITLE,
                "subfamily": subfam,
                "layout": "double",
                "params_tag": f"{k}元方程 Σxᵢ={S} | {cond_plain} | 跨度 w={w}",
                "title": title,
                "source_ref": src,
                "answer_short": str(ans),
                "statement_html": statement_html,
                "visual_svg": "",
                "visual_caption": "",
                "steps_html": steps_html,
                "check_html": check_html,
            }
        )

    # --- Part 2: 4 Mixed Parity / Multiple / Bound Constraint Problems (C7B-07 .. C7B-10) ---
    # C7B-07: A5 original: a+b+c=7, 0<=a<=2, b non-neg even, c>=1
    ans07 = solve_domain_eq_verified([list(range(0, 3)), list(range(0, 8, 2)), list(range(1, 8))], 7)
    assert ans07 == 10
    problems.append(
        {
            "id": "C7B-07",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "a+b+c=7 | 0≤a≤2, b非负偶, c≥1 | A5原题",
            "title": "混合约束方程：a+b+c=7，0≤a≤2，b 非负偶，c≥1（A5 原题）",
            "source_ref": "讲义 A5 原题 · PPT2 S15–28",
            "answer_short": str(ans07),
            "statement_html": (
                "求不定方程 $a+b+c=7$ 的整数解个数，满足局部约束：$0\\le a\\le 2$，$b$ 为非负偶数（$0,2,4,\\dots$），$c\\ge 1$。"
            ),
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>逐变量翻译为 OGF 因子：</strong>"
                "$a\\in\\{0,1,2\\}\\to 1+x+x^2$；$b\\in\\{0,2,4,\\dots\\}\\to 1+x^2+x^4+\\cdots=\\dfrac{1}{1-x^2}$；"
                "$c\\ge 1\\to x+x^2+\\cdots=\\dfrac{x}{1-x}$。所求为 $[x^7](1+x+x^2)\\dfrac{1}{1-x^2}\\cdot\\dfrac{x}{1-x}$。</li>"
                "<li><strong>提 $x$ 降次并识别卷积系数：</strong>"
                "提出 $x$ 得 $[x^6](1+x+x^2)\\cdot\\dfrac{1}{(1-x)(1-x^2)}$。"
                "先记 $h_m=[x^m]\\dfrac{1}{(1-x)(1-x^2)}=\\sum_{j=0}^{\\lfloor m/2\\rfloor}1=\\lfloor m/2\\rfloor+1$（即 $m=0,1,2,3,4,5,6$ 对应 $1,1,2,2,3,3,4$）。</li>"
                "<li><strong>按 $(1+x+x^2)$ 拆成三项求和：</strong>"
                "$[x^6](1+x+x^2)\\sum_{m\\ge 0}h_m x^m = h_6 + h_5 + h_4 = (\\lfloor 6/2\\rfloor+1)+(\\lfloor 5/2\\rfloor+1)+(\\lfloor 4/2\\rfloor+1) = 4+3+3=\\mathbf{10}$。</li>"
                "<li><strong>按 $a$ 分类复核：</strong>$a=0\\Rightarrow b\\in\\{0,2,4,6\\}$（$4$ 组）；$a=1\\Rightarrow b\\in\\{0,2,4\\}$（$3$ 组）；$a=2\\Rightarrow b\\in\\{0,2,4\\}$（$3$ 组），合计 $4+3+3=10$ 组。</li>"
                "</ol>"
            ),
            "check_html": (
                "Python 截断多项式乘法与暴力枚举双重断言均为 $\\mathbf{10}$。"
                "<strong>速记技巧：</strong>$[x^m]\\frac{1}{(1-x)(1-x^2)}=\\lfloor m/2\\rfloor+1$ 考场极高频，碰到“一偶一任意”直接秒用！"
            ),
        }
    )

    # C7B-08: Neighbor variant S=8 with positive odd b
    ans08 = solve_domain_eq_verified([list(range(0, 4)), list(range(1, 9, 2)), list(range(1, 9))], 8)
    assert ans08 == 12
    problems.append(
        {
            "id": "C7B-08",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "a+b+c=8 | 0≤a≤3, b正奇数, c≥1 | A5奇次变式",
            "title": "混合约束变式：a+b+c=8，0≤a≤3，b 正奇数，c≥1",
            "source_ref": "A5 邻域变式（和=8 · 奇次因子）",
            "answer_short": str(ans08),
            "statement_html": (
                "求不定方程 $a+b+c=8$ 的整数解个数，满足：$0\\le a\\le 3$，$b$ 为正奇数（$1,3,5,\\dots$），$c\\ge 1$。"
            ),
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>写 OGF 因子：</strong>"
                "$a\\to 1+x+x^2+x^3$；$b\\in\\{1,3,5,\\dots\\}\\to x+x^3+x^5+\\cdots=\\dfrac{x}{1-x^2}$；"
                "$c\\ge 1\\to \\dfrac{x}{1-x}$。乘积 $G(x)=(1+x+x^2+x^3)\\dfrac{x^2}{(1-x)(1-x^2)}$。</li>"
                "<li><strong>提 $x^2$ 降次：</strong>"
                "提取 $x^2$ 后目标次降为 $8-2=6$，所求即 $[x^6](1+x+x^2+x^3)\\cdot\\dfrac{1}{(1-x)(1-x^2)}$。</li>"
                "<li><strong>用 $h_m=[x^m]\\dfrac{1}{(1-x)(1-x^2)}=\\lfloor m/2\\rfloor+1$ 逐项展开：</strong>"
                "$\\sum_{a=0}^{3} h_{6-a} = h_6+h_5+h_4+h_3 = (\\lfloor 6/2\\rfloor+1)+(\\lfloor 5/2\\rfloor+1)+(\\lfloor 4/2\\rfloor+1)+(\\lfloor 3/2\\rfloor+1)"
                "= 4+3+3+2=\\mathbf{12}$。</li>"
                "<li><strong>按 $a$ 分类复核（需 $b\\le 7-a$ 为正奇数）：</strong>"
                "$a=0\\to\\{1,3,5,7\\}(4)$；$a=1\\to\\{1,3,5\\}(3)$；$a=2\\to\\{1,3,5\\}(3)$；$a=3\\to\\{1,3\\}(2)$，总计 $4+3+3+2=12$ 组。</li>"
                "</ol>"
            ),
            "check_html": (
                "Python 多项式乘法与暴力枚举双重断言均为 $\\mathbf{12}$。"
                "<strong>防坑点：</strong>正奇数因子是 $\\frac{x}{1-x^2}$，自带一次幂 $x$，与 $c\\ge 1$ 的 $x$ 合计必须提 $x^2$！"
            ),
        }
    )

    # C7B-09: Neighbor variant S=9 with multiple of 3 (cancellation trick!)
    ans09 = solve_domain_eq_verified([list(range(0, 3)), list(range(0, 10, 3)), list(range(2, 10))], 9)
    assert ans09 == 8
    problems.append(
        {
            "id": "C7B-09",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "a+b+c=9 | 0≤a≤2, 3|b, c≥2 | 因子约分秒杀",
            "title": "混合约束变式：a+b+c=9，0≤a≤2，b 为 3 的倍数，c≥2",
            "source_ref": "A5 邻域变式（和=9 · 3的倍数约分）",
            "answer_short": str(ans09),
            "statement_html": (
                "求不定方程 $a+b+c=9$ 的整数解个数，满足：$0\\le a\\le 2$，$b$ 为非负 $3$ 的倍数（$0,3,6,\\dots$），$c\\ge 2$。"
            ),
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>写出三变量的 OGF 因子：</strong>"
                "$a\\to 1+x+x^2=\\dfrac{1-x^3}{1-x}$；$b\\in\\{0,3,6,\\dots\\}\\to 1+x^3+x^6+\\cdots=\\dfrac{1}{1-x^3}$；"
                "$c\\ge 2\\to x^2+x^3+\\cdots=\\dfrac{x^2}{1-x}$。</li>"
                "<li><strong>分子分母约分大化简：</strong>"
                "$G(x)=\\dfrac{1-x^3}{1-x}\\cdot\\dfrac{1}{1-x^3}\\cdot\\dfrac{x^2}{1-x}=\\dfrac{x^2}{(1-x)^2}$"
                "（组合含义：$a+b$ 恰是任意非负整数的 $3$ 进制余数+商唯一分解！）。</li>"
                "<li><strong>提 $x^2$ 并用负二项秒提系数：</strong>"
                "$[x^9]\\dfrac{x^2}{(1-x)^2}=[x^7](1-x)^{-2}=\\binom{7+2-1}{2-1}=\\binom{8}{1}=\\mathbf{8}$。</li>"
                "<li><strong>逐项枚举验算（$u=a+b=9-c\\in\\{0,1,\\dots,7\\}$）：</strong>"
                "$a=0\\to b\\in\\{0,3,6\\}(3)$；$a=1\\to b\\in\\{0,3,6\\}(3)$；$a=2\\to b\\in\\{0,3\\}(2)$，合计 $3+3+2=8$ 组。</li>"
                "</ol>"
            ),
            "check_html": (
                "Python 多项式乘法与暴力枚举双重断言均为 $\\mathbf{8}$。"
                "<strong>考场金手指：</strong>见到 $(1+x+\\cdots+x^{d-1})\\cdot\\frac{1}{1-x^d}$ 立刻约成 $\\frac{1}{1-x}$，直接免分类！"
            ),
        }
    )

    # C7B-10: Neighbor variant S=10 with double parity (even b, odd c)
    ans10 = solve_domain_eq_verified([list(range(1, 5)), list(range(0, 11, 2)), list(range(1, 11, 2))], 10)
    assert ans10 == 9
    problems.append(
        {
            "id": "C7B-10",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "a+b+c=10 | 1≤a≤4, b非负偶, c正奇 | 偶次负二项",
            "title": "混合约束变式：a+b+c=10，1≤a≤4，b 非负偶，c 正奇数",
            "source_ref": "A5 邻域变式（和=10 · 双奇偶过滤）",
            "answer_short": str(ans10),
            "statement_html": (
                "求不定方程 $a+b+c=10$ 的整数解个数，满足：$1\\le a\\le 4$，$b$ 为非负偶数（$0,2,4,\\dots$），$c$ 为正奇数（$1,3,5,\\dots$）。"
            ),
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>逐变量写 OGF 并提公因子：</strong>"
                "$a\\to x+x^2+x^3+x^4=x(1+x+x^2+x^3)$；$b\\to\\dfrac{1}{1-x^2}$；$c\\to\\dfrac{x}{1-x^2}$。"
                "提 $x^2$ 后所求为 $[x^{10}]G(x)=[x^8](1+x+x^2+x^3)\\cdot\\dfrac{1}{(1-x^2)^2}$。</li>"
                "<li><strong>展开偶次负二项级数：</strong>"
                "$(1-x^2)^{-2}=\\sum_{m=0}^{\\infty}\\binom{m+1}{1}x^{2m}=\\sum_{m=0}^{\\infty}(m+1)x^{2m}=1+2x^2+3x^4+4x^6+5x^8+\\cdots$（只含偶次项！）。</li>"
                "<li><strong>奇偶过滤配对提取 $[x^8]$：</strong>"
                "因 $(1-x^2)^{-2}$ 全为偶次幂，$(1+x+x^2+x^3)$ 中仅 $1$ 与 $x^2$ 能配出 $x^8$（$x,x^3$ 贡献为 $0$）："
                "$[x^8]G_0 = 1\\cdot[x^8](1-x^2)^{-2} + 1\\cdot[x^6](1-x^2)^{-2} = \\binom{4+1}{1}+\\binom{3+1}{1}=5+4=\\mathbf{9}$。</li>"
                "<li><strong>枚举核对：</strong>$b$ 偶 $c$ 奇且和为偶 $10\\Rightarrow a$ 必为奇数 $1$ 或 $3$：$a=1$ 时 $b\\in\\{0,2,4,6,8\\}$ 共 $5$ 组；$a=3$ 时 $b\\in\\{0,2,4,6\\}$ 共 $4$ 组，总计 $5+4=9$ 组。</li>"
                "</ol>"
            ),
            "check_html": (
                "Python 多项式乘法与暴力枚举双重断言均为 $\\mathbf{9}$。"
                "<strong>提速窍门：</strong>分母为 $(1-x^2)^k$ 时只含偶次幂，求偶次目标 $[x^{2N}]$ 可直接扔掉分子里所有奇次项！"
            ),
        }
    )

    # --- Part 3: 4 Coin Exchange & Balls-in-Boxes OGF Problems (C7B-11 .. C7B-14) ---
    # C7B-11: PPT2 例2: 1, 2, 4, ..., 2^p coin uniqueness / telescoping product
    for p_test in (1, 2, 3, 4):
        poly_p = [1]
        for k_bit in range(p_test + 1):
            w_bit = 1 << k_bit
            f = [0] * (w_bit + 1)
            f[0] = 1
            f[w_bit] = 1
            poly_p = poly_mul(poly_p, f)
        expected_len = 1 << (p_test + 1)
        assert poly_p == [1] * expected_len
        bf_counts = [0] * expected_len
        for bits in itertools.product((0, 1), repeat=p_test + 1):
            val = sum(b * (1 << i) for i, b in enumerate(bits))
            bf_counts[val] += 1
        assert bf_counts == [1] * expected_len

    problems.append(
        {
            "id": "C7B-11",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "硬币 1,2,4,…,2ᵖ 各1枚 | 望远镜连乘 | PPT2例2",
            "title": "硬币 1, 2, 4, …, 2ᵖ 兑换唯一性与母函数化简证明（PPT2 例 2）",
            "source_ref": "PPT2 例2 原题（二进制唯一表示）",
            "answer_short": "∀n∈[0,2ᵖ⁺¹-1] 恰 1 种",
            "statement_html": (
                "现有面值为 $1,2,4,\\dots,2^p$ 元的硬币各 $1$ 枚（共 $p+1$ 枚）。"
                "用普通母函数证明：对任意整数 $0\\le n\\le 2^{p+1}-1$，凑出 $n$ 元的方案数<strong>恰好为 $1$</strong>；"
                "并写出 $p=3$（面值 $1,2,4,8$）的展开校验。"
            ),
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>逐枚写出 OGF 连乘式：</strong>"
                "面值 $2^k$ 的硬币只能选 $0$ 枚或 $1$ 枚，对应因子 $(1+x^{2^k})$，总母函数为"
                "$G_p(x)=\\prod_{k=0}^{p}(1+x^{2^k})=(1+x)(1+x^2)(1+x^4)\\cdots(1+x^{2^p})$。</li>"
                "<li><strong>平方差裂项 + 望远镜相消：</strong>"
                "对每一因子代入恒等式 $1+x^{2^k}=\\dfrac{1-x^{2^{k+1}}}{1-x^{2^k}}$，分子分母首尾逐项约去："
                "$G_p(x)=\\prod_{k=0}^{p}\\dfrac{1-x^{2^{k+1}}}{1-x^{2^k}}=\\dfrac{1-x^2}{1-x}\\cdot\\dfrac{1-x^4}{1-x^2}\\cdot\\dfrac{1-x^8}{1-x^4}\\cdots\\dfrac{1-x^{2^{p+1}}}{1-x^{2^p}}=\\dfrac{1-x^{2^{p+1}}}{1-x}$。</li>"
                "<li><strong>等比展开读系数：</strong>"
                "$\\dfrac{1-x^{2^{p+1}}}{1-x}=\\sum_{n=0}^{2^{p+1}-1}x^n=1+x+x^2+\\cdots+x^{2^{p+1}-1}$，"
                "故每个 $0\\le n\\le 2^{p+1}-1$ 均有 $[x^n]G_p(x)=\\mathbf{1}$（当 $p\\to\\infty$ 得 $\\prod_{k=0}^{\\infty}(1+x^{2^k})=\\frac{1}{1-x}$，即任意自然数二进制表示唯一）。</li>"
                "<li><strong>$p=3$ 数值验证：</strong>$(1+x)(1+x^2)(1+x^4)(1+x^8)=\\frac{1-x^{16}}{1-x}=1+x+x^2+\\cdots+x^{15}$，$0\\text{–}15$ 元各恰 $1$ 种凑法。</li>"
                "</ol>"
            ),
            "check_html": (
                "Python 对 $p=1,2,3,4$ 均以多项式连乘与 $2^{p+1}$ 暴力枚举双重断言全系数恒为 $1$。"
                "<strong>延申考点：</strong>天平双边砝码 $1,3,9,\\dots,3^p$ 因子为 $(x^{-3^k}+1+x^{3^k})$，同理用立方差裂项化简！"
            ),
        }
    )

    # C7B-12: 1, 2, 5 cent coins to make n=10
    ans12 = solve_domain_eq_verified([list(range(0, 11, 1)), list(range(0, 11, 2)), list(range(0, 11, 5))], 10)
    assert ans12 == 10
    problems.append(
        {
            "id": "C7B-12",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "硬币 1/2/5 分无限枚 | 凑 n=10 分 | OGF提系数",
            "title": "1 分、2 分、5 分硬币凑 10 分的 OGF 计数",
            "source_ref": "PPT2 硬币兑换高频原题",
            "answer_short": str(ans12),
            "statement_html": (
                "有足够多枚 $1$ 分、$2$ 分、$5$ 分硬币（同面值硬币无区分）。"
                "用普通母函数求凑出 $n=10$ 分钱的不同兑换方案数（等价于 $x_1+2x_2+5x_5=10,\\;x_i\\ge 0$）。"
            ),
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>按面值写 OGF 因子：</strong>"
                "$1$ 分 $\\to 1+x+x^2+\\cdots=\\dfrac{1}{1-x}$；$2$ 分 $\\to 1+x^2+x^4+\\cdots=\\dfrac{1}{1-x^2}$；"
                "$5$ 分 $\\to 1+x^5+x^{10}+\\cdots=\\dfrac{1}{1-x^5}$。所求为 $[x^{10}]\\dfrac{1}{(1-x)(1-x^2)(1-x^5)}$。</li>"
                "<li><strong>先合并前两因子得 $h_m$：</strong>"
                "$H(x)=\\dfrac{1}{(1-x)(1-x^2)}=\\sum_{m=0}^{\\infty}(\\lfloor m/2\\rfloor+1)x^m$，"
                "具体系数 $h_0=1,\\;h_5=\\lfloor 5/2\\rfloor+1=3,\\;h_{10}=\\lfloor 10/2\\rfloor+1=6$。</li>"
                "<li><strong>与 $(1+x^5+x^{10}+\\cdots)$ 卷积提 $[x^{10}]$：</strong>"
                "$[x^{10}]H(x)(1+x^5+x^{10}+\\cdots)=\\sum_{k=0}^{2}h_{10-5k}=h_{10}+h_5+h_0=6+3+1=\\mathbf{10}$。</li>"
                "<li><strong>按 $5$ 分枚数 $k$ 复核：</strong>"
                "$k=0$（用 $1,2$ 分凑 $10$）：$2$ 分可取 $0\\text{–}5$ 共 $6$ 种；$k=1$（凑 $5$）：$2$ 分取 $0\\text{–}2$ 共 $3$ 种；$k=2$（凑 $0$）：$1$ 种；合计 $6+3+1=10$ 种。</li>"
                "</ol>"
            ),
            "check_html": (
                "Python 截断多项式乘法与暴力枚举双重断言均为 $\\mathbf{10}$。"
                "<strong>考场最优顺序：</strong>硬币凑钱永远<strong>按最大面值枚数 $k$ 展开</strong>，剩余两面值直接套 $h_m=\\lfloor m/2\\rfloor+1$！"
            ),
        }
    )

    # C7B-13: 1, 2, 5 cent coins to make n=15
    ans13 = solve_domain_eq_verified([list(range(0, 16, 1)), list(range(0, 16, 2)), list(range(0, 16, 5))], 15)
    assert ans13 == 18
    problems.append(
        {
            "id": "C7B-13",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "硬币 1/2/5 分无限枚 | 凑 n=15 分 | OGF提系数",
            "title": "1 分、2 分、5 分硬币凑 15 分的 OGF 计数",
            "source_ref": "PPT2 硬币兑换进阶变式（n=15）",
            "answer_short": str(ans13),
            "statement_html": (
                "有足够多枚 $1$ 分、$2$ 分、$5$ 分硬币（同面值无区分）。"
                "用普通母函数求凑出 $n=15$ 分钱的不同方案数（即 $x_1+2x_2+5x_5=15,\\;x_i\\ge 0$ 的非负整数解数）。"
            ),
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>构造母函数：</strong>"
                "$G(x)=\\dfrac{1}{(1-x)(1-x^2)(1-x^5)}=\\Bigl(\\sum_{m=0}^{\\infty}h_m x^m\\Bigr)(1+x^5+x^{10}+x^{15}+\\cdots)$，"
                "其中 $h_m=[x^m]\\dfrac{1}{(1-x)(1-x^2)}=\\lfloor m/2\\rfloor+1$。</li>"
                "<li><strong>写出 $[x^{15}]G(x)$ 卷积求和式：</strong>"
                "取 $5$ 分硬币枚数 $k\\in\\{0,1,2,3\\}$，余下金额 $15-5k\\in\\{15,10,5,0\\}$："
                "$[x^{15}]G(x)=\\sum_{k=0}^{3}h_{15-5k}=h_{15}+h_{10}+h_5+h_0$。</li>"
                "<li><strong>逐项计算各 $h_m$ 值：</strong>"
                "$h_{15}=\\lfloor 15/2\\rfloor+1=8$；$h_{10}=\\lfloor 10/2\\rfloor+1=6$；"
                "$h_5=\\lfloor 5/2\\rfloor+1=3$；$h_0=\\lfloor 0/2\\rfloor+1=1$。</li>"
                "<li><strong>汇总得最终答案：</strong>"
                "$[x^{15}]G(x)=8+6+3+1=\\mathbf{18}$ 种。</li>"
                "</ol>"
            ),
            "check_html": (
                "Python 截断多项式乘法与暴力枚举双重断言均为 $\\mathbf{18}$。"
                "<strong>增量递推校验：</strong>由 $\\frac{1}{1-x^5}=1+\\frac{x^5}{1-x^5}$ 得 $c(n)=c(n-5)+h_n$，故 $c(15)=c(10)+h_{15}=10+8=18$，2 秒复核！"
            ),
        }
    )

    # C7B-14: PPT2 例3-4: r identical balls into n distinct boxes (empty vs non-empty)
    for r_t, n_t in ((6, 4), (5, 3), (7, 4)):
        ans_allow = solve_domain_eq_verified([list(range(0, r_t + 1)) for _ in range(n_t)], r_t)
        assert ans_allow == math.comb(r_t + n_t - 1, n_t - 1)
        ans_nonempty = solve_domain_eq_verified([list(range(1, r_t + 1)) for _ in range(n_t)], r_t)
        assert ans_nonempty == math.comb(r_t - 1, n_t - 1)
    assert math.comb(6 + 4 - 1, 4 - 1) == 84
    assert math.comb(6 - 1, 4 - 1) == 10

    problems.append(
        {
            "id": "C7B-14",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "r同球入n异盒 | 允许空 vs 非空 | PPT2例3–4",
            "title": "r 个同球入 n 个异盒（允许空 / 非空）的 OGF 推导（PPT2 例 3–4）",
            "source_ref": "PPT2 例3–例4 原题（球盒 OGF 基准）",
            "answer_short": "C(r+n-1,n-1) / C(r-1,n-1)",
            "statement_html": (
                "将 $r$ 个<strong>相同（无区分）</strong>球放入 $n$ 个<strong>不同（有区分）</strong>盒子。"
                "用普通母函数分别推导：① 允许空盒；② 每个盒子至少放 $1$ 球（非空，$r\\ge n$）的放法数通项，并计算 $r=6,\\;n=4$ 的精确值。"
            ),
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>① 允许空盒（PPT2 例 3）：</strong>"
                "每盒放球数 $x_i\\ge 0$，对应因子 $1+x+x^2+\\cdots=\\dfrac{1}{1-x}$。$n$ 个异盒连乘得"
                "$G_1(x)=\\prod_{i=1}^{n}\\dfrac{1}{1-x}=(1-x)^{-n}=\\sum_{r=0}^{\\infty}\\binom{r+n-1}{n-1}x^r$，故 $[x^r]G_1=\\mathbf{\\binom{r+n-1}{n-1}}$。</li>"
                "<li><strong>② 每盒非空（PPT2 例 4）：</strong>"
                "每盒至少 $1$ 球，因子改为 $x+x^2+\\cdots=\\dfrac{x}{1-x}$。连乘得"
                "$G_2(x)=\\prod_{i=1}^{n}\\dfrac{x}{1-x}=x^n(1-x)^{-n}$，提 $x^n$ 得 $[x^r]G_2=[x^{r-n}](1-x)^{-n}=\\binom{(r-n)+n-1}{n-1}=\\mathbf{\\binom{r-1}{n-1}}$。</li>"
                "<li><strong>代入 $r=6,\\;n=4$ 数值展开：</strong>"
                "允许空盒 $\\binom{6+4-1}{4-1}=\\binom{9}{3}=\\dfrac{9\\times 8\\times 7}{3\\times 2\\times 1}=\\mathbf{84}$；"
                "每盒非空 $\\binom{6-1}{4-1}=\\binom{5}{3}=\\dfrac{5\\times 4}{2\\times 1}=\\mathbf{10}$。</li>"
                "<li><strong>模型对照：</strong>若改为每盒至少 $k$ 球，因子为 $\\frac{x^k}{1-x}$，提 $x^{nk}$ 即得 $\\binom{r-nk+n-1}{n-1}$。</li>"
                "</ol>"
            ),
            "check_html": (
                "Python 多项式乘法与暴力枚举对 $(r,n)=(6,4),(5,3),(7,4)$ 全部断言通过（$84$ 与 $10$）。"
                "<strong>口径红线：</strong>OGF 专解<strong>球同盒异</strong>；若<strong>球异盒异</strong>（非空）则是满射 $m!S(r,m)$，应走容斥或 EGF！"
            ),
        }
    )

    assert len(problems) == 14
    return problems


# =============================================================================
# 4. C7C: Digit '5'/'0' Parity Coupled Recurrences (6 single w/ SVG + 6 double)
# =============================================================================


def verify_2state_digit_parity(
    base: int,
    target_digit: int,
    leading_nonzero: bool,
    closed_E: Callable[[int], int],
    closed_O: Callable[[int], int],
    n_bf_max: int,
    ogf_E_num: list[Fraction],
    ogf_O_num: list[Fraction],
    ogf_den: list[Fraction],
    n_rec_max: int = 6,
) -> tuple[dict[int, int], dict[int, int]]:
    """Verify 2-state digit-parity recurrence by:
    1) Direct recurrence iteration n = n0..n_rec_max
    2) Closed-form formula equality
    3) Brute-force enumeration up to n_bf_max
    4) OGF rational series expansion up to n_rec_max
    """
    n0 = 1 if leading_nonzero else 0
    E_rec: dict[int, int] = {}
    O_rec: dict[int, int] = {}

    if leading_nonzero:
        if target_digit == 0:
            E_rec[1] = base - 1
            O_rec[1] = 0
        else:
            E_rec[1] = base - 2
            O_rec[1] = 1
    else:
        E_rec[0] = 1
        O_rec[0] = 0

    for n in range(n0 + 1, n_rec_max + 1):
        E_rec[n] = (base - 1) * E_rec[n - 1] + O_rec[n - 1]
        O_rec[n] = E_rec[n - 1] + (base - 1) * O_rec[n - 1]

    # Check closed form for all n in n0..n_rec_max
    for n in range(n0, n_rec_max + 1):
        assert closed_E(n) == E_rec[n], f"E mismatch at n={n}: closed={closed_E(n)}, rec={E_rec[n]}"
        assert closed_O(n) == O_rec[n], f"O mismatch at n={n}: closed={closed_O(n)}, rec={O_rec[n]}"

    # Check OGF rational series expansion
    ser_E = poly_div_series(ogf_E_num, ogf_den, n_rec_max + 1)
    ser_O = poly_div_series(ogf_O_num, ogf_den, n_rec_max + 1)
    for n in range(n0, n_rec_max + 1):
        assert ser_E[n] == Fraction(E_rec[n]), f"OGF E mismatch at n={n}"
        assert ser_O[n] == Fraction(O_rec[n]), f"OGF O mismatch at n={n}"

    # Brute-force check for n = n0..n_bf_max
    all_digits = list(range(base))
    lead_digits = list(range(1, base)) if leading_nonzero else all_digits
    for n in range(n0, n_bf_max + 1):
        if n == 0:
            bf_e, bf_o = 1, 0
        else:
            bf_e = 0
            bf_o = 0
            for first in lead_digits:
                f_hit = 1 if first == target_digit else 0
                if n == 1:
                    if f_hit % 2 == 0:
                        bf_e += 1
                    else:
                        bf_o += 1
                else:
                    for rest in itertools.product(all_digits, repeat=n - 1):
                        cnt = f_hit + sum(1 for d in rest if d == target_digit)
                        if cnt % 2 == 0:
                            bf_e += 1
                        else:
                            bf_o += 1
        assert bf_e == E_rec[n] and bf_o == O_rec[n], (
            f"BF mismatch base={base}, target={target_digit}, nz={leading_nonzero}, n={n}: "
            f"bf=({bf_e},{bf_o}) vs rec=({E_rec[n]},{O_rec[n]})"
        )

    return E_rec, O_rec


def verify_4state_56_parity(n_bf_max: int = 5, n_rec_max: int = 6) -> dict[str, dict[int, int]]:
    """Verify 10-base n-digit positive integers with even '5' AND even '6'."""
    A = {1: 7}
    B = {1: 1}
    C = {1: 1}
    D = {1: 0}
    for n in range(2, n_rec_max + 1):
        A[n] = 8 * A[n - 1] + B[n - 1] + C[n - 1]
        B[n] = 8 * B[n - 1] + A[n - 1] + D[n - 1]
        C[n] = 8 * C[n - 1] + A[n - 1] + D[n - 1]
        D[n] = 8 * D[n - 1] + B[n - 1] + C[n - 1]

    for n in range(1, n_rec_max + 1):
        a_f = (9 * (10 ** (n - 1)) + 14 * (8 ** (n - 1)) + 5 * (6 ** (n - 1))) // 4
        b_f = (9 * (10 ** (n - 1)) - 5 * (6 ** (n - 1))) // 4
        d_f = (9 * (10 ** (n - 1)) - 14 * (8 ** (n - 1)) + 5 * (6 ** (n - 1))) // 4
        assert (9 * (10 ** (n - 1)) + 14 * (8 ** (n - 1)) + 5 * (6 ** (n - 1))) % 4 == 0
        assert A[n] == a_f and B[n] == b_f and C[n] == b_f and D[n] == d_f

    # Brute force n = 1..n_bf_max
    for n in range(1, n_bf_max + 1):
        cnts = [0, 0, 0, 0]  # (0,0), (0,1), (1,0), (1,1)
        lo = 10 ** (n - 1)
        hi = 10 ** n
        for num in range(lo, hi):
            s = str(num)
            p5 = s.count("5") & 1
            p6 = s.count("6") & 1
            cnts[(p5 << 1) | p6] += 1
        assert cnts == [A[n], B[n], C[n], D[n]], f"4-state BF mismatch at n={n}"

    # Verify OGF A(x) = (1/4)*(9x/(1-10x) + 14x/(1-8x) + 5x/(1-6x))
    # Common denominator: (1-10x)(1-8x)(1-6x) = 1 - 24x + 188x^2 - 480x^3
    den = [Fraction(1), Fraction(-24), Fraction(188), Fraction(-480)]
    # Numerator: (1/4)*x*(9(1-14x+48x^2) + 14(1-16x+60x^2) + 5(1-18x+80x^2))
    # = (1/4)*x*(28 - 440x + 1672x^2) = 7x - 110x^2 + 418x^3
    num_A = [Fraction(0), Fraction(7), Fraction(-110), Fraction(418)]
    ser_A = poly_div_series(num_A, den, n_rec_max + 1)
    for n in range(1, n_rec_max + 1):
        assert ser_A[n] == Fraction(A[n])

    return {"A": A, "B": B, "C": C, "D": D}


def _svg_2state_automaton(
    uid: str,
    title_text: str,
    init_badge: str,
    init_warn: bool,
    e_sub: str,
    o_sub: str,
    stay_label: str,
    flip_label: str,
    eigen_label: str,
) -> str:
    """Clean 2-state Markov/combinatorial transition diagram SVG."""
    init_bg = "#fef3c7" if init_warn else "#eff6ff"
    init_bd = "#f59e0b" if init_warn else "#93c5fd"
    init_tx = "#92400e" if init_warn else "#1e3a8a"
    return (
        f'<svg viewBox="0 0 640 164" width="100%" xmlns="http://www.w3.org/2000/svg" '
        f'style="font-family:\'PingFang SC\',\'Noto Sans CJK SC\',sans-serif;">'
        "<defs>"
        f'<marker id="{uid}-t" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
        '<path d="M 0 1 L 10 5 L 0 9 z" fill="#0f766e"/></marker>'
        f'<marker id="{uid}-r" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
        '<path d="M 0 1 L 10 5 L 0 9 z" fill="#9f1239"/></marker>'
        "</defs>"
        '<rect x="2" y="2" width="636" height="160" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>'
        f'<text x="16" y="21" font-size="10.5" font-weight="800" fill="#0f172a">{title_text}</text>'
        f'<rect x="392" y="7" width="234" height="22" rx="11" fill="{init_bg}" stroke="{init_bd}" stroke-width="1"/>'
        f'<text x="509" y="21.5" text-anchor="middle" font-size="9.5" font-weight="800" fill="{init_tx}">{init_badge}</text>'
        # Left state E_n
        '<circle cx="215" cy="94" r="34" fill="#f0fdfa" stroke="#0f766e" stroke-width="2.2"/>'
        '<text x="215" y="90" text-anchor="middle" font-size="14" font-weight="900" fill="#115e59">Eₙ</text>'
        f'<text x="215" y="106" text-anchor="middle" font-size="9.5" font-weight="700" fill="#0f766e">{e_sub}</text>'
        # Right state O_n
        '<circle cx="425" cy="94" r="34" fill="#fff1f2" stroke="#9f1239" stroke-width="2.2"/>'
        '<text x="425" y="90" text-anchor="middle" font-size="14" font-weight="900" fill="#881337">Oₙ</text>'
        f'<text x="425" y="106" text-anchor="middle" font-size="9.5" font-weight="700" fill="#9f1239">{o_sub}</text>'
        # Left self-loop (E -> E)
        f'<path d="M 183 78 C 122 44, 122 144, 183 110" fill="none" stroke="#0f766e" stroke-width="2" marker-end="url(#{uid}-t)"/>'
        '<rect x="24" y="78" width="112" height="32" rx="6" fill="#ffffff" stroke="#99f6e4" stroke-width="1"/>'
        '<text x="80" y="92" text-anchor="middle" font-size="9.5" font-weight="800" fill="#115e59">奇偶不变（自环）</text>'
        f'<text x="80" y="104.5" text-anchor="middle" font-size="9" font-weight="700" fill="#0f766e">{stay_label}</text>'
        # Right self-loop (O -> O)
        f'<path d="M 457 78 C 518 44, 518 144, 457 110" fill="none" stroke="#0f766e" stroke-width="2" marker-end="url(#{uid}-t)"/>'
        '<rect x="504" y="78" width="112" height="32" rx="6" fill="#ffffff" stroke="#99f6e4" stroke-width="1"/>'
        '<text x="560" y="92" text-anchor="middle" font-size="9.5" font-weight="800" fill="#115e59">奇偶不变（自环）</text>'
        f'<text x="560" y="104.5" text-anchor="middle" font-size="9" font-weight="700" fill="#0f766e">{stay_label}</text>'
        # Top transition E -> O
        f'<path d="M 248 76 Q 320 44 391 76" fill="none" stroke="#9f1239" stroke-width="2.1" marker-end="url(#{uid}-r)"/>'
        '<rect x="271" y="45" width="98" height="19" rx="5" fill="#fff1f2" stroke="#fecdd3" stroke-width="0.9"/>'
        f'<text x="320" y="58" text-anchor="middle" font-size="9.2" font-weight="800" fill="#9f1239">{flip_label}</text>'
        # Bottom transition O -> E
        f'<path d="M 391 112 Q 320 144 248 112" fill="none" stroke="#9f1239" stroke-width="2.1" marker-end="url(#{uid}-r)"/>'
        '<rect x="271" y="124" width="98" height="19" rx="5" fill="#fff1f2" stroke="#fecdd3" stroke-width="0.9"/>'
        f'<text x="320" y="137" text-anchor="middle" font-size="9.2" font-weight="800" fill="#9f1239">{flip_label}</text>'
        # Bottom eigen bar
        f'<text x="320" y="156" text-anchor="middle" font-size="9" font-weight="700" fill="#334155">{eigen_label}</text>'
        "</svg>"
    )


def _svg_4state_56_automaton(uid: str) -> str:
    """Clean 4-state parity square diagram for simultaneous even '5' and even '6'."""
    return (
        f'<svg viewBox="0 0 640 178" width="100%" xmlns="http://www.w3.org/2000/svg" '
        f'style="font-family:\'PingFang SC\',\'Noto Sans CJK SC\',sans-serif;">'
        "<defs>"
        f'<marker id="{uid}-b" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse">'
        '<path d="M 0 1 L 10 5 L 0 9 z" fill="#1d4ed8"/></marker>'
        f'<marker id="{uid}-r" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse">'
        '<path d="M 0 1 L 10 5 L 0 9 z" fill="#9f1239"/></marker>'
        "</defs>"
        '<rect x="2" y="2" width="636" height="174" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>'
        '<text x="16" y="20" font-size="10.2" font-weight="800" fill="#0f172a">四状态奇偶翻转图（每状态均有 8 种非5非6 自环）</text>'
        '<rect x="372" y="6" width="254" height="21" rx="10" fill="#eff6ff" stroke="#93c5fd" stroke-width="1"/>'
        '<text x="499" y="19.5" text-anchor="middle" font-size="9.2" font-weight="800" fill="#1e3a8a">n=1 初值：A₁=7, B₁=1, C₁=1, D₁=0</text>'
        # 4 state boxes (left side: x=60..370)
        # A (top-left)
        '<rect x="52" y="36" width="112" height="44" rx="7" fill="#f0fdfa" stroke="#0f766e" stroke-width="2.2"/>'
        '<text x="108" y="54" text-anchor="middle" font-size="11.5" font-weight="900" fill="#115e59">Aₙ (偶5, 偶6)</text>'
        '<text x="108" y="70" text-anchor="middle" font-size="8.8" font-weight="700" fill="#0f766e">目标状态 · 自环 ×8</text>'
        # B (top-right)
        '<rect x="256" y="36" width="112" height="44" rx="7" fill="#eff6ff" stroke="#1d4ed8" stroke-width="1.6"/>'
        '<text x="312" y="54" text-anchor="middle" font-size="11.5" font-weight="800" fill="#1e3a8a">Bₙ (偶5, 奇6)</text>'
        '<text x="312" y="70" text-anchor="middle" font-size="8.8" fill="#1d4ed8">对称 Bₙ=Cₙ · 自环 ×8</text>'
        # C (bottom-left)
        '<rect x="52" y="120" width="112" height="44" rx="7" fill="#eff6ff" stroke="#1d4ed8" stroke-width="1.6"/>'
        '<text x="108" y="138" text-anchor="middle" font-size="11.5" font-weight="800" fill="#1e3a8a">Cₙ (奇5, 偶6)</text>'
        '<text x="108" y="154" text-anchor="middle" font-size="8.8" fill="#1d4ed8">对称 Cₙ=Bₙ · 自环 ×8</text>'
        # D (bottom-right)
        '<rect x="256" y="120" width="112" height="44" rx="7" fill="#fff1f2" stroke="#9f1239" stroke-width="1.6"/>'
        '<text x="312" y="138" text-anchor="middle" font-size="11.5" font-weight="800" fill="#881337">Dₙ (奇5, 奇6)</text>'
        '<text x="312" y="154" text-anchor="middle" font-size="8.8" fill="#9f1239">双奇状态 · 自环 ×8</text>'
        # Horizontal edges (flip 6)
        f'<line x1="168" y1="53" x2="252" y2="53" stroke="#1d4ed8" stroke-width="1.8" marker-end="url(#{uid}-b)" marker-start="url(#{uid}-b)"/>'
        '<text x="210" y="47" text-anchor="middle" font-size="8.8" font-weight="800" fill="#1d4ed8">填 6 (×1)</text>'
        f'<line x1="168" y1="142" x2="252" y2="142" stroke="#1d4ed8" stroke-width="1.8" marker-end="url(#{uid}-b)" marker-start="url(#{uid}-b)"/>'
        '<text x="210" y="136" text-anchor="middle" font-size="8.8" font-weight="800" fill="#1d4ed8">填 6 (×1)</text>'
        # Vertical edges (flip 5)
        f'<line x1="108" y1="84" x2="108" y2="116" stroke="#9f1239" stroke-width="1.8" marker-end="url(#{uid}-r)" marker-start="url(#{uid}-r)"/>'
        '<text x="80" y="103" text-anchor="middle" font-size="8.8" font-weight="800" fill="#9f1239">填5(×1)</text>'
        f'<line x1="312" y1="84" x2="312" y2="116" stroke="#9f1239" stroke-width="1.8" marker-end="url(#{uid}-r)" marker-start="url(#{uid}-r)"/>'
        '<text x="340" y="103" text-anchor="middle" font-size="8.8" font-weight="800" fill="#9f1239">填5(×1)</text>'
        # Right summary box: Walsh-Hadamard decoupling
        '<rect x="394" y="36" width="232" height="128" rx="7" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.1"/>'
        '<text x="510" y="54" text-anchor="middle" font-size="10" font-weight="800" fill="#0f172a">四组正交和差解耦（特征值 10, 8, 8, 6）</text>'
        '<line x1="406" y1="61" x2="614" y2="61" stroke="#e2e8f0" stroke-width="1"/>'
        '<text x="408" y="79" font-size="9.2" font-weight="700" fill="#0f766e">S₁ = A+B+C+D → 公比 10，初值 9</text>'
        '<text x="408" y="99" font-size="9.2" font-weight="700" fill="#1d4ed8">S₂ = A+B−C−D → 公比 8，初值 7</text>'
        '<text x="408" y="119" font-size="9.2" font-weight="700" fill="#1d4ed8">S₃ = A−B+C−D → 公比 8，初值 7</text>'
        '<text x="408" y="139" font-size="9.2" font-weight="700" fill="#9f1239">S₄ = A−B−C+D → 公比 6，初值 5</text>'
        '<text x="510" y="157" text-anchor="middle" font-size="9.2" font-weight="900" fill="#0f172a">四式相加 ÷ 4 ⇒ Aₙ = (S₁+S₂+S₃+S₄)/4</text>'
        "</svg>"
    )


def _svg_base4_compare(uid: str) -> str:
    """Side-by-side comparison SVG for base-4 positive integers: even '1' vs even '0'."""
    return (
        f'<svg viewBox="0 0 640 156" width="100%" xmlns="http://www.w3.org/2000/svg" '
        f'style="font-family:\'PingFang SC\',\'Noto Sans CJK SC\',sans-serif;">'
        "<defs>"
        f'<marker id="{uid}-t" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse">'
        '<path d="M 0 1 L 10 5 L 0 9 z" fill="#0f766e"/></marker>'
        f'<marker id="{uid}-r" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse">'
        '<path d="M 0 1 L 10 5 L 0 9 z" fill="#9f1239"/></marker>'
        "</defs>"
        '<rect x="2" y="2" width="636" height="152" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>'
        '<text x="320" y="20" text-anchor="middle" font-size="10.2" font-weight="800" fill="#0f172a">4 进制 {0,1,2,3} 正整数（首位禁 0）：转移矩阵完全相同，仅初值不同！</text>'
        # Left box: even '1'
        '<rect x="14" y="30" width="186" height="114" rx="7" fill="#eff6ff" stroke="#93c5fd" stroke-width="1.2"/>'
        '<text x="107" y="48" text-anchor="middle" font-size="10" font-weight="800" fill="#1e3a8a">情形 A：统计非零数字「1」</text>'
        '<text x="107" y="66" text-anchor="middle" font-size="9.2" fill="#334155">1 位数集合 {1, 2, 3}</text>'
        '<text x="107" y="84" text-anchor="middle" font-size="9.8" font-weight="800" fill="#1d4ed8">E₁ = 2 ({2,3})，O₁ = 1 ({1})</text>'
        '<text x="107" y="103" text-anchor="middle" font-size="9.2" font-weight="700" fill="#1e3a8a">和 = 3，差 = 1</text>'
        '<text x="107" y="124" text-anchor="middle" font-size="9.8" font-weight="900" fill="#0f172a">Eₙ⁽¹⁾ = (3·4ⁿ⁻¹ + 2ⁿ⁻¹) / 2</text>'
        # Center: shared transition core
        '<rect x="214" y="30" width="212" height="114" rx="7" fill="#ffffff" stroke="#0f766e" stroke-width="1.4"/>'
        '<text x="320" y="47" text-anchor="middle" font-size="9.5" font-weight="800" fill="#115e59">共用转移核（末位 0,1,2,3）</text>'
        '<circle cx="268" cy="88" r="24" fill="#f0fdfa" stroke="#0f766e" stroke-width="2"/>'
        '<text x="268" y="92" text-anchor="middle" font-size="12" font-weight="900" fill="#115e59">Eₙ</text>'
        '<circle cx="372" cy="88" r="24" fill="#fff1f2" stroke="#9f1239" stroke-width="2"/>'
        '<text x="372" y="92" text-anchor="middle" font-size="12" font-weight="900" fill="#881337">Oₙ</text>'
        f'<path d="M 290 74 Q 320 56 349 74" fill="none" stroke="#9f1239" stroke-width="1.8" marker-end="url(#{uid}-r)"/>'
        '<text x="320" y="64" text-anchor="middle" font-size="8.6" font-weight="800" fill="#9f1239">×1 翻转</text>'
        f'<path d="M 349 102 Q 320 120 290 102" fill="none" stroke="#9f1239" stroke-width="1.8" marker-end="url(#{uid}-r)"/>'
        '<text x="320" y="122" text-anchor="middle" font-size="8.6" font-weight="800" fill="#9f1239">×1 翻转</text>'
        '<text x="233" y="91" text-anchor="middle" font-size="8.5" font-weight="800" fill="#0f766e">×3</text>'
        '<text x="407" y="91" text-anchor="middle" font-size="8.5" font-weight="800" fill="#0f766e">×3</text>'
        '<text x="320" y="137" text-anchor="middle" font-size="8.6" font-weight="700" fill="#334155">公比 4 与 2 · 分母 (1−4x)(1−2x)</text>'
        # Right box: even '0'
        '<rect x="440" y="30" width="186" height="114" rx="7" fill="#fffbeb" stroke="#f59e0b" stroke-width="1.2"/>'
        '<text x="533" y="48" text-anchor="middle" font-size="10" font-weight="800" fill="#92400e">情形 B：统计受禁数字「0」</text>'
        '<text x="533" y="66" text-anchor="middle" font-size="9.2" fill="#334155">1 位数 {1, 2, 3} 均不含 0</text>'
        '<text x="533" y="84" text-anchor="middle" font-size="9.8" font-weight="800" fill="#b45309">E₁ = 3，O₁ = 0（巨坑！）</text>'
        '<text x="533" y="103" text-anchor="middle" font-size="9.2" font-weight="700" fill="#92400e">和 = 3，差 = 3</text>'
        '<text x="533" y="124" text-anchor="middle" font-size="9.8" font-weight="900" fill="#0f172a">Eₙ⁽⁰⁾ = (3·4ⁿ⁻¹ + 3·2ⁿ⁻¹) / 2</text>'
        "</svg>"
    )


def _svg_egf_dual_pipeline(uid: str) -> str:
    """Dual-view SVG: 2-state automaton (left) + EGF multiplication pipeline (right) for {1,2,3,4}^n."""
    return (
        f'<svg viewBox="0 0 640 154" width="100%" xmlns="http://www.w3.org/2000/svg" '
        f'style="font-family:\'PingFang SC\',\'Noto Sans CJK SC\',sans-serif;">'
        "<defs>"
        f'<marker id="{uid}-t" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse">'
        '<path d="M 0 1 L 10 5 L 0 9 z" fill="#0f766e"/></marker>'
        f'<marker id="{uid}-r" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse">'
        '<path d="M 0 1 L 10 5 L 0 9 z" fill="#9f1239"/></marker>'
        "</defs>"
        '<rect x="2" y="2" width="636" height="150" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>'
        # Left panel: Recurrence
        '<rect x="12" y="12" width="292" height="130" rx="7" fill="#ffffff" stroke="#99f6e4" stroke-width="1.2"/>'
        '<text x="158" y="29" text-anchor="middle" font-size="10" font-weight="800" fill="#115e59">路线一：双状态联立递推（初值 E₀=1, O₀=0）</text>'
        '<circle cx="102" cy="82" r="26" fill="#f0fdfa" stroke="#0f766e" stroke-width="2"/>'
        '<text x="102" y="86" text-anchor="middle" font-size="12.5" font-weight="900" fill="#115e59">Eₙ</text>'
        '<circle cx="214" cy="82" r="26" fill="#fff1f2" stroke="#9f1239" stroke-width="2"/>'
        '<text x="214" y="86" text-anchor="middle" font-size="12.5" font-weight="900" fill="#881337">Oₙ</text>'
        f'<path d="M 127 68 Q 158 50 188 68" fill="none" stroke="#9f1239" stroke-width="1.8" marker-end="url(#{uid}-r)"/>'
        '<text x="158" y="56" text-anchor="middle" font-size="8.6" font-weight="800" fill="#9f1239">填 1 (×1)</text>'
        f'<path d="M 188 96 Q 158 114 127 96" fill="none" stroke="#9f1239" stroke-width="1.8" marker-end="url(#{uid}-r)"/>'
        '<text x="158" y="114" text-anchor="middle" font-size="8.6" font-weight="800" fill="#9f1239">填 1 (×1)</text>'
        '<text x="52" y="85" text-anchor="middle" font-size="8.6" font-weight="800" fill="#0f766e">2,3,4 (×3)</text>'
        '<text x="264" y="85" text-anchor="middle" font-size="8.6" font-weight="800" fill="#0f766e">2,3,4 (×3)</text>'
        '<text x="158" y="133" text-anchor="middle" font-size="9" font-weight="700" fill="#334155">Eₙ+Oₙ=4ⁿ, Eₙ−Oₙ=2ⁿ ⇒ Eₙ=(4ⁿ+2ⁿ)/2</text>'
        # Right panel: EGF
        '<rect x="316" y="12" width="312" height="130" rx="7" fill="#ffffff" stroke="#c7d2fe" stroke-width="1.2"/>'
        '<text x="472" y="29" text-anchor="middle" font-size="10" font-weight="800" fill="#312e81">路线二：指数型母函数 EGF 一行秒杀</text>'
        '<rect x="330" y="43" width="128" height="36" rx="5" fill="#eef2ff" stroke="#818cf8" stroke-width="1"/>'
        '<text x="394" y="58" text-anchor="middle" font-size="9.2" font-weight="800" fill="#312e81">数字 1（偶数次）</text>'
        '<text x="394" y="72" text-anchor="middle" font-size="9.5" font-weight="700" fill="#4338ca">(eˣ + e⁻ˣ) / 2</text>'
        '<text x="472" y="65" text-anchor="middle" font-size="13" font-weight="900" fill="#312e81">×</text>'
        '<rect x="486" y="43" width="128" height="36" rx="5" fill="#f0fdfa" stroke="#5eead4" stroke-width="1"/>'
        '<text x="550" y="58" text-anchor="middle" font-size="9.2" font-weight="800" fill="#115e59">数字 2, 3, 4（任取）</text>'
        '<text x="550" y="72" text-anchor="middle" font-size="9.5" font-weight="700" fill="#0f766e">(eˣ)³ = e³ˣ</text>'
        '<path d="M 472 82 L 472 95" stroke="#4338ca" stroke-width="2"/>'
        '<polygon points="468,95 476,95 472,102" fill="#4338ca"/>'
        '<rect x="336" y="103" width="272" height="31" rx="6" fill="#312e81"/>'
        '<text x="472" y="117" text-anchor="middle" font-size="9.5" font-weight="800" fill="#ffffff">Gₑ(x) = (e⁴ˣ + e²ˣ) / 2</text>'
        '<text x="472" y="129.5" text-anchor="middle" font-size="8.6" font-weight="700" fill="#c7d2fe">读 n![xⁿ]Gₑ(x) ⇒ Eₙ = (4ⁿ + 2ⁿ) / 2</text>'
        "</svg>"
    )


def _parity_table_html(ns: list[int], E_map: dict[int, int], O_map: dict[int, int], extra_label: str = "总数 Eₙ+Oₙ") -> str:
    ths = "".join(f"<th>$n={n}$</th>" for n in ns)
    e_tds = "".join(f"<td>{E_map[n]}</td>" for n in ns)
    o_tds = "".join(f"<td>{O_map[n]}</td>" for n in ns)
    s_tds = "".join(f"<td>{E_map[n] + O_map[n]}</td>" for n in ns)
    return (
        '<table class="term-table">'
        f"<thead><tr><th>序列 \\ 位数</th>{ths}</tr></thead>"
        "<tbody>"
        f"<tr><td><strong>$E_n$（偶次）</strong></td>{e_tds}</tr>"
        f"<tr><td><strong>$O_n$（奇次）</strong></td>{o_tds}</tr>"
        f'<tr class="sum-row"><td>{extra_label}</td>{s_tds}</tr>'
        "</tbody></table>"
    )


def build_c7c_problems() -> list[dict[str, Any]]:
    problems: list[dict[str, Any]] = []
    subfam = "C7C · 数字 5/0 奇偶次双状态联立全笛卡尔积"

    # ==================== 6 SINGLE PROBLEMS (with State Transition SVGs) ====================

    # C7C-01: Base 10 positive integer, even/odd '5' (PPT2 S50-53 原题)
    E1, O1 = verify_2state_digit_parity(
        base=10,
        target_digit=5,
        leading_nonzero=True,
        closed_E=lambda n: (9 * (10 ** (n - 1)) + 7 * (8 ** (n - 1))) // 2,
        closed_O=lambda n: (9 * (10 ** (n - 1)) - 7 * (8 ** (n - 1))) // 2,
        n_bf_max=5,
        ogf_E_num=[Fraction(0), Fraction(8), Fraction(-71)],
        ogf_O_num=[Fraction(0), Fraction(1), Fraction(-1)],
        ogf_den=[Fraction(1), Fraction(-18), Fraction(80)],
    )
    problems.append(
        {
            "id": "C7C-01",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "single",
            "params_tag": "10进制 n位正整数(首位≠0) | 偶/奇个5 | PPT2 S50–53原题",
            "title": "10 进制 n 位正整数含偶数 / 奇数个数字「5」（PPT2 S50–53 原题）",
            "source_ref": "PPT2 第50–53张原题 · 讲义 A8a",
            "answer_short": "Eₙ=(9·10ⁿ⁻¹+7·8ⁿ⁻¹)/2",
            "statement_html": (
                "对任意正整数 $n\\ge 1$，在全部 $n$ 位十进制<strong>正整数</strong>（首位取 $1\\text{–}9$，禁止前导 $0$）中，"
                "求数字 <code>5</code> 恰好出现<strong>偶数次</strong>（含 $0$ 次）的个数 $E_n$ 与恰好出现<strong>奇数次</strong>的个数 $O_n$。"
                "要求给出双状态联立递推、和差解耦与联立母函数（OGF）两种完整解法。"
            ),
            "visual_svg": _svg_2state_automaton(
                uid="c7c01",
                title_text="10 进制 n 位正整数 · 数字 5 奇偶双状态转移图",
                init_badge="初值 n=1：E₁=8 (非5), O₁=1 (数字5)",
                init_warn=False,
                e_sub="含偶数个 5",
                o_sub="含奇数个 5",
                stay_label="末位非 5（9 种）",
                flip_label="末位填 5（1 种）",
                eigen_label="联立递推特征值：9+1 = 10 与 9−1 = 8 ｜ OGF 公共分母 1−18x+80x² = (1−10x)(1−8x)",
            ),
            "visual_caption": "末尾追加 1 位（0–9 共 10 种）：9 种非 5 保持状态，1 种数字 5 翻转状态；首位限 1–9 锁定初值 E₁=8, O₁=1。",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>列双状态初值与联立递推：</strong>"
                "$n=1$ 时一位正整数为 $1\\text{–}9$，不含 $5$ 有 $8$ 个、含 $5$ 有 $1$ 个，故初值 $E_1=8,\\;O_1=1$。"
                "对 $n\\ge 2$，在合法 $(n-1)$ 位数末尾追加 $0\\text{–}9$ 中任意 $1$ 位（非 $5$ 共 $9$ 种保奇偶，填 $5$ 共 $1$ 种翻奇偶）："
                '<div class="formula-box">$E_n = 9E_{n-1} + O_{n-1},\\qquad O_n = E_{n-1} + 9O_{n-1}\\qquad (n\\ge 2).$</div></li>'
                "<li><strong>解法一 · 和差解耦法（考场最快零失误）：</strong>"
                "两式相加得 $E_n+O_n=10(E_{n-1}+O_{n-1})$，由 $E_1+O_1=9$ 得 $E_n+O_n=9\\cdot 10^{n-1}$（恰好是全部 $n$ 位正整数总数）；"
                "两式相减得 $E_n-O_n=8(E_{n-1}-O_{n-1})$，由 $E_1-O_1=8-1=7$ 得 $E_n-O_n=7\\cdot 8^{n-1}$。"
                "半和半差即得通项："
                '<div class="formula-box">$E_n=\\dfrac{9\\cdot 10^{n-1}+7\\cdot 8^{n-1}}{2},\\qquad O_n=\\dfrac{9\\cdot 10^{n-1}-7\\cdot 8^{n-1}}{2}\\qquad (n\\ge 1).$</div></li>'
                "<li><strong>解法二 · 联立母函数法（PPT2 S52 原版骨架）：</strong>"
                "设 $E(x)=\\sum_{n=1}^{\\infty}E_n x^n$，$O(x)=\\sum_{n=1}^{\\infty}O_n x^n$。将两递推式同乘 $x^n$ 并对 $n\\ge 2$ 求和："
                "$E(x)-8x = 9xE(x)+xO(x)$，$O(x)-x = xE(x)+9xO(x)$，移项得线性方程组"
                "$(1-9x)E(x)-xO(x)=8x$，$-xE(x)+(1-9x)O(x)=x$。"
                "系数行列式 $\\Delta(x)=(1-9x)^2-x^2=1-18x+80x^2=(1-10x)(1-8x)$。"
                "由 Cramer 法则并做部分分式拆解："
                "$E(x)=\\dfrac{8x(1-9x)+x^2}{(1-10x)(1-8x)}=\\dfrac{8x-71x^2}{(1-10x)(1-8x)}=\\dfrac{\\tfrac{9}{2}x}{1-10x}+\\dfrac{\\tfrac{7}{2}x}{1-8x}$；"
                "$O(x)=\\dfrac{x(1-9x)+8x^2}{(1-10x)(1-8x)}=\\dfrac{x-x^2}{(1-10x)(1-8x)}=\\dfrac{\\tfrac{9}{2}x}{1-10x}-\\dfrac{\\tfrac{7}{2}x}{1-8x}$。"
                "用 $\\dfrac{x}{1-rx}=\\sum_{n=1}^{\\infty}r^{n-1}x^n$ 读 $[x^n]$，与解法一完全一致！</li>"
                f"<li><strong>前 5 项精确数值对照表（逐项回代检验）：</strong>{_parity_table_html([1, 2, 3, 4, 5], E1, O1)}</li>"
                "</ol>"
            ),
            "check_html": (
                "Python 已对 $n=1\\text{–}5$（全量 $90\\,000$ 个五位数）暴力枚举、递推迭代 $n=1\\text{–}6$、通项公式与 OGF 级数展开四重断言一致。"
                "<strong>高频失分警报：</strong>一位正整数不含 $0$，故 $E_1=8$（不是 $9$！），差数列首项是 $7$（不是 $8$ 或 $9$！）！"
            ),
        }
    )

    # C7C-02: Base 10 positive integer, even/odd '0' (巨坑变式!)
    E2, O2 = verify_2state_digit_parity(
        base=10,
        target_digit=0,
        leading_nonzero=True,
        closed_E=lambda n: (9 * (10 ** (n - 1)) + 9 * (8 ** (n - 1))) // 2,
        closed_O=lambda n: (9 * (10 ** (n - 1)) - 9 * (8 ** (n - 1))) // 2,
        n_bf_max=5,
        ogf_E_num=[Fraction(0), Fraction(9), Fraction(-81)],
        ogf_O_num=[Fraction(0), Fraction(0), Fraction(9)],
        ogf_den=[Fraction(1), Fraction(-18), Fraction(80)],
    )
    problems.append(
        {
            "id": "C7C-02",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "single",
            "params_tag": "10进制 n位正整数(首位≠0) | 偶/奇个0 | 初值E₁=9,O₁=0巨坑",
            "title": "10 进制 n 位正整数含偶数 / 奇数个数字「0」（首位禁 0 巨坑变式）",
            "source_ref": "PPT2 S50–53 变式 · A8a 变式2",
            "answer_short": "Eₙ=9(10ⁿ⁻¹+8ⁿ⁻¹)/2",
            "statement_html": (
                "对任意正整数 $n\\ge 1$，在全部 $n$ 位十进制<strong>正整数</strong>（首位取 $1\\text{–}9$，禁止前导 $0$）中，"
                "求数字 <code>0</code> 恰好出现<strong>偶数次</strong>（含 $0$ 次）的个数 $E_n$ 与恰好出现<strong>奇数次</strong>的个数 $O_n$。"
            ),
            "visual_svg": _svg_2state_automaton(
                uid="c7c02",
                title_text="10 进制 n 位正整数 · 数字 0 奇偶双状态转移图（注意初值突变！）",
                init_badge="巨坑初值 n=1：E₁=9, O₁=0 (首位禁0!)",
                init_warn=True,
                e_sub="含偶数个 0",
                o_sub="含奇数个 0",
                stay_label="末位非 0（9 种）",
                flip_label="末位填 0（1 种）",
                eigen_label="转移方程与「数字5」完全一致，但 E₁−O₁ 由 7 暴涨为 9 ⇒ 8ⁿ⁻¹ 系数变成 9/2！",
            ),
            "visual_caption": "首位不能填 0 导致 n=1 时全部 9 个一位正整数均含 0 个「0」（偶数次），故 E₁=9, O₁=0！",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>审清「首位禁 0」对初值的致命影响：</strong>"
                "$n=1$ 时一位正整数为 $\\{1,2,\\dots,9\\}$，<strong>没有任何一个含数字 $0$</strong>（即全含 $0$ 个 $0$，属偶数次），"
                "因此初值与「统计数字 $5$」截然不同：$E_1=9,\\;O_1=0$！而当 $n\\ge 2$ 时末位允许填 $0\\text{–}9$（非 $0$ 有 $9$ 种、填 $0$ 有 $1$ 种），"
                "转移方程保持不变："
                '<div class="formula-box">$E_n = 9E_{n-1} + O_{n-1},\\qquad O_n = E_{n-1} + 9O_{n-1}\\qquad (n\\ge 2).$</div></li>'
                "<li><strong>解法一 · 和差解耦法：</strong>"
                "相加：$E_n+O_n=10(E_{n-1}+O_{n-1})$，首项 $E_1+O_1=9\\Rightarrow E_n+O_n=9\\cdot 10^{n-1}$；"
                "相减：$E_n-O_n=8(E_{n-1}-O_{n-1})$，首项 $E_1-O_1=9-0=\\mathbf{9}\\Rightarrow E_n-O_n=9\\cdot 8^{n-1}$。"
                "半和半差立得："
                '<div class="formula-box">$E_n=\\dfrac{9\\cdot 10^{n-1}+9\\cdot 8^{n-1}}{2}=\\dfrac{9(10^{n-1}+8^{n-1})}{2},\\qquad O_n=\\dfrac{9(10^{n-1}-8^{n-1})}{2}.$</div></li>'
                "<li><strong>解法二 · 联立母函数法：</strong>"
                "设 $E(x)=\\sum_{n=1}^{\\infty}E_n x^n,\\;O(x)=\\sum_{n=1}^{\\infty}O_n x^n$，代入初值 $E_1=9, O_1=0$ 得："
                "$(1-9x)E(x)-xO(x)=9x$，$-xE(x)+(1-9x)O(x)=0$。"
                "分母行列式仍为 $(1-9x)^2-x^2=1-18x+80x^2=(1-10x)(1-8x)$。"
                "解得 $E(x)=\\dfrac{9x(1-9x)}{(1-10x)(1-8x)}=\\dfrac{\\tfrac{9}{2}x}{1-10x}+\\dfrac{\\tfrac{9}{2}x}{1-8x}$；"
                "$O(x)=\\dfrac{9x^2}{(1-10x)(1-8x)}=\\dfrac{\\tfrac{9}{2}x}{1-10x}-\\dfrac{\\tfrac{9}{2}x}{1-8x}$（$O_1=[x^1]O(x)=0$ 自动吻合！）。</li>"
                f"<li><strong>前 5 项精确数值对照表（$n=2$ 速验：含奇个 0 即 10,20,…,90 恰 9 个！）：</strong>{_parity_table_html([1, 2, 3, 4, 5], E2, O2)}</li>"
                "</ol>"
            ),
            "check_html": (
                "Python 暴力枚举 $n=1\\text{–}5$（全量五位数）+ 递推 + 通项 + OGF 四重断言通过。"
                "<strong>与 C7C-01 对照记忆：</strong>统计非零数字（如 <code>5</code>）差首项 $=7$；统计 <code>0</code> 差首项 $=9$，两者恒差 $E_n^{(0)}-E_n^{(5)}=8^{n-1}$！"
            ),
        }
    )

    # C7C-03: Base 10 strings allowing leading 0, even/odd '5'
    E3, O3 = verify_2state_digit_parity(
        base=10,
        target_digit=5,
        leading_nonzero=False,
        closed_E=lambda n: (10**n + 8**n) // 2,
        closed_O=lambda n: (10**n - 8**n) // 2,
        n_bf_max=5,
        ogf_E_num=[Fraction(1), Fraction(-9)],
        ogf_O_num=[Fraction(0), Fraction(1)],
        ogf_den=[Fraction(1), Fraction(-18), Fraction(80)],
    )
    problems.append(
        {
            "id": "C7C-03",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "single",
            "params_tag": "10进制 n位串(允许前导0) | 偶/奇个5 | 初值E₀=1,O₀=0",
            "title": "10 进制允许前导 0 的 n 位数字串含偶数 / 奇数个「5」",
            "source_ref": "PPT2 S50–53 变式 · A8a 变式1",
            "answer_short": "Eₙ=(10ⁿ+8ⁿ)/2",
            "statement_html": (
                "对任意非负整数 $n\\ge 0$，由数字 $0\\text{–}9$ 构成的、<strong>允许前导 $0$</strong> 的 $n$ 位数字串（共 $10^n$ 个）中，"
                "求数字 <code>5</code> 恰好出现<strong>偶数次</strong>的个数 $E_n$ 与恰好出现<strong>奇数次</strong>的个数 $O_n$。"
            ),
            "visual_svg": _svg_2state_automaton(
                uid="c7c03",
                title_text="10 进制允许前导 0 数字串 · 数字 5 奇偶双状态转移图",
                init_badge="空串初值 n=0：E₀=1, O₀=0（E₁=9, O₁=1）",
                init_warn=False,
                e_sub="含偶数个 5",
                o_sub="含奇数个 5",
                stay_label="末位非 5（9 种）",
                flip_label="末位填 5（1 种）",
                eigen_label="允许前导 0 时 0–9 完全对称：统计任意单个数字（含 0）公式全为 (10ⁿ±8ⁿ)/2！",
            ),
            "visual_caption": "无首位禁 0 限制，可直接从空串 n=0（E₀=1, O₀=0）起步，亦可直接用 EGF 秒出。",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>定空串初值与联立递推：</strong>"
                "允许前导 $0$ 时每位地位完全相同，空串（$n=0$）含 $0$ 个 $5$，故初值 $E_0=1,\\;O_0=0$（验 $n=1$：$E_1=9,O_1=1$）。"
                "对 $n\\ge 1$，末尾追加 $0\\text{–}9$ 得："
                '<div class="formula-box">$E_n = 9E_{n-1} + O_{n-1},\\qquad O_n = E_{n-1} + 9O_{n-1}\\qquad (n\\ge 1).$</div></li>'
                "<li><strong>解法一 · 和差解耦法：</strong>"
                "$E_n+O_n=10(E_{n-1}+O_{n-1})$ 且 $E_0+O_0=1\\Rightarrow E_n+O_n=10^n$；"
                "$E_n-O_n=8(E_{n-1}-O_{n-1})$ 且 $E_0-O_0=1\\Rightarrow E_n-O_n=8^n$。"
                "相加相减除以 $2$ 得："
                '<div class="formula-box">$E_n=\\dfrac{10^n+8^n}{2},\\qquad O_n=\\dfrac{10^n-8^n}{2}\\qquad (n\\ge 0).$</div></li>'
                "<li><strong>解法二 · 联立 OGF + 指数型母函数 EGF 双验证：</strong>"
                "① <strong>OGF：</strong>设 $E(x)=\\sum_{n=0}^{\\infty}E_n x^n,\\;O(x)=\\sum_{n=0}^{\\infty}O_n x^n$，"
                "联立 $(1-9x)E-xO=1$ 与 $-xE+(1-9x)O=0$，行列式 $(1-10x)(1-8x)$，"
                "解得 $E(x)=\\dfrac{1-9x}{(1-10x)(1-8x)}=\\dfrac{1/2}{1-10x}+\\dfrac{1/2}{1-8x}$，$O(x)=\\dfrac{x}{(1-10x)(1-8x)}=\\dfrac{1/2}{1-10x}-\\dfrac{1/2}{1-8x}$。<br>"
                "② <strong>EGF 秒杀：</strong>数字 $5$ 偶次对应 $\\dfrac{e^x+e^{-x}}{2}$，其余 $9$ 个数字各任意次对应 $(e^x)^9=e^{9x}$，"
                "乘积 $G_e(x)=\\dfrac{e^x+e^{-x}}{2}\\cdot e^{9x}=\\dfrac{e^{10x}+e^{8x}}{2}\\Rightarrow E_n=n![x^n]G_e(x)=\\dfrac{10^n+8^n}{2}$！</li>"
                f"<li><strong>前 6 项精确数值对照表（$n=0\\text{{–}}5$）：</strong>{_parity_table_html([0, 1, 2, 3, 4, 5], E3, O3)}</li>"
                "</ol>"
            ),
            "check_html": (
                "Python 暴力枚举 $n=0\\text{–}5$（至 $10^5=100\\,000$ 串）+ 递推 + 通项 + OGF 四重断言通过。"
                "<strong>审题黄金分水岭：</strong>见“<strong>$n$ 位正整数 / $n$ 位数</strong>”→首位禁 $0$（走 C7C-01/02）；见“<strong>$n$ 位数字串 / 密码</strong>”→允许前导 $0$（走本题）！"
            ),
        }
    )

    # C7C-04: Base 10 positive integer, simultaneously even '5' AND even '6' (4-state!)
    st4 = verify_4state_56_parity(n_bf_max=5, n_rec_max=6)
    A4, B4, D4 = st4["A"], st4["B"], st4["D"]
    t4_ths = "".join(f"<th>$n={n}$</th>" for n in (1, 2, 3, 4, 5))
    t4_a = "".join(f"<td>{A4[n]}</td>" for n in (1, 2, 3, 4, 5))
    t4_b = "".join(f"<td>{B4[n]}</td>" for n in (1, 2, 3, 4, 5))
    t4_d = "".join(f"<td>{D4[n]}</td>" for n in (1, 2, 3, 4, 5))
    t4_s = "".join(f"<td>{A4[n] + 2 * B4[n] + D4[n]}</td>" for n in (1, 2, 3, 4, 5))
    table_4state = (
        '<table class="term-table">'
        f"<thead><tr><th>状态 \\ 位数</th>{t4_ths}</tr></thead>"
        "<tbody>"
        f"<tr><td><strong>$A_n$（偶5,偶6）</strong></td>{t4_a}</tr>"
        f"<tr><td>$B_n=C_n$（单奇）</td>{t4_b}</tr>"
        f"<tr><td>$D_n$（奇5,奇6）</td>{t4_d}</tr>"
        f'<tr class="sum-row"><td>总数 $A_n+2B_n+D_n$</td>{t4_s}</tr>'
        "</tbody></table>"
    )
    problems.append(
        {
            "id": "C7C-04",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "single",
            "params_tag": "10进制 n位正整数 | 同时偶个5且偶个6 | 4状态正交解耦",
            "title": "10 进制 n 位正整数同时含偶数个「5」且偶数个「6」（4 状态压轴变式）",
            "source_ref": "PPT2 S50–53 高阶双数字压轴变式",
            "answer_short": "(9·10ⁿ⁻¹+14·8ⁿ⁻¹+5·6ⁿ⁻¹)/4",
            "statement_html": (
                "对任意正整数 $n\\ge 1$，在全部 $n$ 位十进制<strong>正整数</strong>（首位 $1\\text{–}9$）中，"
                "求数字 <code>5</code> 与数字 <code>6</code> <strong>同时</strong>出现偶数次（均含 $0$ 次）的整数个数 $A_n$。"
            ),
            "visual_svg": _svg_4state_56_automaton("c7c04"),
            "visual_caption": "四状态 (偶5,偶6)/(偶5,奇6)/(奇5,偶6)/(奇5,奇6) 构成二维奇偶超立方体，经 Walsh-Hadamard 四组正交和差瞬间解耦为公比 10, 8, 8, 6。",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>建 4 状态与 $n=1$ 初值：</strong>"
                "记 $A_n,B_n,C_n,D_n$ 分别为 (偶5,偶6)、(偶5,奇6)、(奇5,偶6)、(奇5,奇6) 的个数。"
                "$n=1$（首位 $1\\text{–}9$）：非 $5$ 非 $6$ 有 $7$ 个，数字 $6$ 有 $1$ 个，数字 $5$ 有 $1$ 个，不能同时出现 $5,6$，故初值 $A_1=7,\\;B_1=1,\\;C_1=1,\\;D_1=0$。"
                "对 $n\\ge 2$，末位非 $5$ 非 $6$ 有 $8$ 种保状态，填 $5$（$1$ 种）翻 $5$，填 $6$（$1$ 种）翻 $6$："
                '<div class="formula-box">$A_n=8A_{n-1}+B_{n-1}+C_{n-1},\\quad B_n=8B_{n-1}+A_{n-1}+D_{n-1},\\quad C_n=B_n,\\quad D_n=8D_{n-1}+B_{n-1}+C_{n-1}.$</div></li>'
                "<li><strong>解法一 · 四组正交和差解耦（最稳秒杀）：</strong>"
                "构造 $4$ 组正交线性组合并代入递推（利用 $B_n=C_n$）：<br>"
                "① $S_1(n)=A_n+B_n+C_n+D_n=10S_1(n-1)$，$S_1(1)=9\\Rightarrow S_1(n)=9\\cdot 10^{n-1}$；<br>"
                "② $S_2(n)=A_n+B_n-C_n-D_n=8S_2(n-1)$，$S_2(1)=7+1-1-0=7\\Rightarrow S_2(n)=7\\cdot 8^{n-1}$；<br>"
                "③ $S_3(n)=A_n-B_n+C_n-D_n=8S_3(n-1)$，$S_3(1)=7-1+1-0=7\\Rightarrow S_3(n)=7\\cdot 8^{n-1}$；<br>"
                "④ $S_4(n)=A_n-B_n-C_n+D_n=6S_4(n-1)$，$S_4(1)=7-1-1+0=5\\Rightarrow S_4(n)=5\\cdot 6^{n-1}$。"
                "四式相加消去 $B_n,C_n,D_n$ 得 $4A_n=S_1+S_2+S_3+S_4$："
                '<div class="formula-box">$A_n=\\dfrac{9\\cdot 10^{n-1}+14\\cdot 8^{n-1}+5\\cdot 6^{n-1}}{4}\\qquad (n\\ge 1).$</div></li>'
                "<li><strong>解法二 · 联立 OGF 部分分式对照：</strong>"
                "将 $S_1\\text{–}S_4$ 直接写成几何级数 OGF 相加除以 $4$，得"
                "$A(x)=\\dfrac{1}{4}\\Bigl(\\dfrac{9x}{1-10x}+\\dfrac{14x}{1-8x}+\\dfrac{5x}{1-6x}\\Bigr)=\\dfrac{7x-110x^2+418x^3}{(1-10x)(1-8x)(1-6x)}$，"
                "展开 $[x^n]A(x)$ 与解法一完全一致（同理 $B_n=\\frac{9\\cdot 10^{n-1}-5\\cdot 6^{n-1}}{4}$，$D_n=\\frac{9\\cdot 10^{n-1}-14\\cdot 8^{n-1}+5\\cdot 6^{n-1}}{4}$）。</li>"
                f"<li><strong>前 5 项全状态数值核对（$n=2$ 速验：$D_2=2$ 恰为 $56,65$；$A_2=58$）：</strong>{table_4state}</li>"
                "</ol>"
            ),
            "check_html": (
                "Python 已暴力遍历全部 $1\\text{–}5$ 位正整数（共 $99\\,999$ 个）并校验 4 状态递推、通项与三次分母 OGF 四重一致！"
                "<strong>防误陷阱：</strong>绝不可把两个单数字概率相乘估算（有首位耦合且需精确整数），务必用 $S_1,S_2,S_3,S_4$ 四组正交组合！"
            ),
        }
    )

    # C7C-05: Base 4 positive integer: even '1' vs even '0' side-by-side comparison
    E5_1, O5_1 = verify_2state_digit_parity(
        base=4,
        target_digit=1,
        leading_nonzero=True,
        closed_E=lambda n: (3 * (4 ** (n - 1)) + (2 ** (n - 1))) // 2,
        closed_O=lambda n: (3 * (4 ** (n - 1)) - (2 ** (n - 1))) // 2,
        n_bf_max=6,
        ogf_E_num=[Fraction(0), Fraction(2), Fraction(-5)],
        ogf_O_num=[Fraction(0), Fraction(1), Fraction(-1)],
        ogf_den=[Fraction(1), Fraction(-6), Fraction(8)],
    )
    E5_0, O5_0 = verify_2state_digit_parity(
        base=4,
        target_digit=0,
        leading_nonzero=True,
        closed_E=lambda n: (3 * (4 ** (n - 1)) + 3 * (2 ** (n - 1))) // 2,
        closed_O=lambda n: (3 * (4 ** (n - 1)) - 3 * (2 ** (n - 1))) // 2,
        n_bf_max=6,
        ogf_E_num=[Fraction(0), Fraction(3), Fraction(-9)],
        ogf_O_num=[Fraction(0), Fraction(0), Fraction(3)],
        ogf_den=[Fraction(1), Fraction(-6), Fraction(8)],
    )
    for n_chk in range(1, 7):
        assert E5_0[n_chk] - E5_1[n_chk] == 2 ** (n_chk - 1)

    t5_ths = "".join(f"<th>$n={n}$</th>" for n in (1, 2, 3, 4, 5, 6))
    t5_e1 = "".join(f"<td>{E5_1[n]}</td>" for n in (1, 2, 3, 4, 5, 6))
    t5_e0 = "".join(f"<td>{E5_0[n]}</td>" for n in (1, 2, 3, 4, 5, 6))
    t5_df = "".join(f"<td>+{E5_0[n] - E5_1[n]}</td>" for n in (1, 2, 3, 4, 5, 6))
    table_b4 = (
        '<table class="term-table">'
        f"<thead><tr><th>对比序列 \\ 位数</th>{t5_ths}</tr></thead>"
        "<tbody>"
        f"<tr><td><strong>$E_n^{{(1)}}$（偶个 1）</strong></td>{t5_e1}</tr>"
        f"<tr><td><strong>$E_n^{{(0)}}$（偶个 0）</strong></td>{t5_e0}</tr>"
        f'<tr class="sum-row"><td>差值 $E_n^{{(0)}}-E_n^{{(1)}}=2^{{n-1}}$</td>{t5_df}</tr>'
        "</tbody></table>"
    )
    problems.append(
        {
            "id": "C7C-05",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "single",
            "params_tag": "4进制 n位正整数(首位≠0) | 偶个1 vs 偶个0 双对比",
            "title": "4 进制 {0,1,2,3} 的 n 位正整数：含偶数个「1」vs 含偶数个「0」双对比",
            "source_ref": "PPT2 跨进制对比题（非零数字 vs 受禁0）",
            "answer_short": "(3·4ⁿ⁻¹+2ⁿ⁻¹)/2 vs (3·4ⁿ⁻¹+3·2ⁿ⁻¹)/2",
            "statement_html": (
                "对任意正整数 $n\\ge 1$，在 $4$ 进制数字集 $\\{0,1,2,3\\}$ 构成的全部 $n$ 位<strong>正整数</strong>（首位取 $\\{1,2,3\\}$，禁前导 $0$）中，"
                "分别求：① 含偶数个数字 <code>1</code> 的个数 $E_n^{(1)}$；② 含偶数个数字 <code>0</code> 的个数 $E_n^{(0)}$，并用联立递推与 OGF 解释两者差异。"
            ),
            "visual_svg": _svg_base4_compare("c7c05"),
            "visual_caption": "同一 4 进制递推核（自环 ×3、翻转 ×1），仅因 0 被首位排除导致差数列首项从 1 跃升为 3。",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>共用转移方程与特征根（$n\\ge 2$）：</strong>"
                "无论统计 <code>1</code> 还是 <code>0</code>，从第 $2$ 位起末位均可取 $\\{0,1,2,3\\}$ 共 $4$ 种（$3$ 种保持、$1$ 种翻转）："
                "$E_n=3E_{n-1}+O_{n-1},\\;O_n=E_{n-1}+3O_{n-1}$。"
                "和差解耦公比分别为 $3+1=4$ 与 $3-1=2$，对应 OGF 公共分母 $\\Delta(x)=(1-3x)^2-x^2=1-6x+8x^2=(1-4x)(1-2x)$。</li>"
                "<li><strong>情形 A · 偶数个非零数字「1」：</strong>"
                "$n=1$ 时首位 $\\{1,2,3\\}$ 中非 $1$ 有 $2$ 个、数字 $1$ 有 $1$ 个 $\\Rightarrow E_1^{(1)}=2,\\;O_1^{(1)}=1$。"
                "和首项 $3$、差首项 $2-1=1$，故 $E_n^{(1)}+O_n^{(1)}=3\\cdot 4^{n-1}$，$E_n^{(1)}-O_n^{(1)}=1\\cdot 2^{n-1}$："
                '<div class="formula-box">$E_n^{(1)}=\\dfrac{3\\cdot 4^{n-1}+2^{n-1}}{2},\\qquad E^{(1)}(x)=\\dfrac{2x-5x^2}{(1-4x)(1-2x)}=\\dfrac{\\tfrac{3}{2}x}{1-4x}+\\dfrac{\\tfrac{1}{2}x}{1-2x}.$</div></li>'
                "<li><strong>情形 B · 偶数个受禁数字「0」：</strong>"
                "$n=1$ 时首位 $\\{1,2,3\\}$ 全不含 $0\\Rightarrow E_1^{(0)}=3,\\;O_1^{(0)}=0$。"
                "和首项仍为 $3$、差首项变为 $3-0=3$，故 $E_n^{(0)}-O_n^{(0)}=3\\cdot 2^{n-1}$："
                '<div class="formula-box">$E_n^{(0)}=\\dfrac{3\\cdot 4^{n-1}+3\\cdot 2^{n-1}}{2},\\qquad E^{(0)}(x)=\\dfrac{3x(1-3x)}{(1-4x)(1-2x)}=\\dfrac{\\tfrac{3}{2}x}{1-4x}+\\dfrac{\\tfrac{3}{2}x}{1-2x}.$</div></li>'
                f"<li><strong>双序列前 6 项精确对照与恒等差值（$E_n^{{(0)}}-E_n^{{(1)}}=2^{{n-1}}&gt;0$）：</strong>{table_b4}</li>"
                "</ol>"
            ),
            "check_html": (
                "Python 暴力遍历 $n=1\\text{–}6$（全量 $3\\cdot 4^5=3072$ 个 6 位 4 进制正整数）+ 递推 + OGF 全部断言通过。"
                "<strong>通用 $b$ 进制秒杀公式：</strong>正整数偶个非零数 $\\frac{(b-1)b^{n-1}+(b-3)(b-2)^{n-1}}{2}$；偶个 $0$ 为 $\\frac{(b-1)b^{n-1}+(b-1)(b-2)^{n-1}}{2}$，两者恒差 $(b-2)^{n-1}$！"
            ),
        }
    )

    # C7C-06: Alphabet {1,2,3,4} length-n strings with even '1' (Recurrence + EGF dual!)
    E6, O6 = verify_2state_digit_parity(
        base=4,
        target_digit=0,  # in 0-indexed alphabet {0,1,2,3} representing {1,2,3,4}, no leading restriction
        leading_nonzero=False,
        closed_E=lambda n: (4**n + 2**n) // 2,
        closed_O=lambda n: (4**n - 2**n) // 2,
        n_bf_max=6,
        ogf_E_num=[Fraction(1), Fraction(-3)],
        ogf_O_num=[Fraction(0), Fraction(1)],
        ogf_den=[Fraction(1), Fraction(-6), Fraction(8)],
    )
    # Also verify EGF Taylor coefficients directly: (e^(4x)+e^(2x))/2 -> n! * [x^n]
    for n_t in range(0, 7):
        egf_coeff = Fraction(4**n_t + 2**n_t, 2 * math.factorial(n_t))
        assert egf_coeff * math.factorial(n_t) == E6[n_t]

    problems.append(
        {
            "id": "C7C-06",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "single",
            "params_tag": "{1,2,3,4} n位串 | 偶个1 | 递推+OGF+EGF三栖",
            "title": "{1,2,3,4} 组成的 n 位串含偶数个「1」（联立递推 + EGF 双解法）",
            "source_ref": "PPT2 EGF/递推双解法标杆题",
            "answer_short": "Eₙ=(4ⁿ+2ⁿ)/2",
            "statement_html": (
                "用数字集合 $\\{1,2,3,4\\}$ 构成长度为 $n$（$n\\ge 0$）的数字串（允许重复，无前导 $0$ 限制）。"
                "分别用<strong>双状态联立递推（+ OGF）</strong>与<strong>指数型母函数（EGF）</strong>求数字 <code>1</code> 出现偶数次的串数 $E_n$。"
            ),
            "visual_svg": _svg_egf_dual_pipeline("c7c06"),
            "visual_caption": "无首位限制时，双状态递推（左）与 EGF 因子乘积（右）两条路线完美合流至 Eₙ=(4ⁿ+2ⁿ)/2。",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>解法一 · 双状态联立递推与和差解耦：</strong>"
                "设 $E_n,O_n$ 为长 $n$ 串含偶/奇个 $1$ 的个数。空串初值 $E_0=1,\\;O_0=0$（验 $n=1$：$E_1=3,O_1=1$）。"
                "末位填 $2,3,4$（$3$ 种）保奇偶，填 $1$（$1$ 种）翻奇偶："
                "$E_n=3E_{n-1}+O_{n-1},\\;O_n=E_{n-1}+3O_{n-1}\\;(n\\ge 1)$。"
                "相加得 $E_n+O_n=4^n$，相减得 $E_n-O_n=2^n$，半和半差即得："
                '<div class="formula-box">$E_n=\\dfrac{4^n+2^n}{2},\\qquad O_n=\\dfrac{4^n-2^n}{2}\\qquad \\bigl(\\text{OGF: }E(x)=\\dfrac{1-3x}{(1-4x)(1-2x)}=\\dfrac{1/2}{1-4x}+\\dfrac{1/2}{1-2x}\\bigr).$</div></li>'
                "<li><strong>解法二 · 指数型母函数 EGF 一步直出：</strong>"
                "串内数字讲究排列位置，属<strong>多重集排列计数</strong>，直接用 EGF（每类字母出现 $k$ 次对应 $\\frac{x^k}{k!}$）：<br>"
                "① 数字 $1$ 只取偶数次 $\\to 1+\\dfrac{x^2}{2!}+\\dfrac{x^4}{4!}+\\cdots=\\dfrac{e^x+e^{-x}}{2}$；<br>"
                "② 数字 $2,3,4$ 各可取任意非负次 $\\to e^x\\cdot e^x\\cdot e^x = e^{3x}$。</li>"
                "<li><strong>乘积展开并读取 $n![x^n]G_e(x)$：</strong>"
                '<div class="formula-box">$G_e(x)=\\dfrac{e^x+e^{-x}}{2}\\cdot e^{3x}=\\dfrac{e^{4x}+e^{2x}}{2}=\\sum_{n=0}^{\\infty}\\dfrac{4^n+2^n}{2}\\cdot\\dfrac{x^n}{n!}\\;\\Longrightarrow\\;E_n=\\mathbf{\\dfrac{4^n+2^n}{2}}.$</div>'
                "（若求奇数个 $1$，把因子换为 $\\frac{e^x-e^{-x}}{2}$ 即得 $\\frac{e^{4x}-e^{2x}}{2}\\Rightarrow O_n=\\frac{4^n-2^n}{2}$。）</li>"
                f"<li><strong>前 7 项精确数值对照表（$n=0\\text{{–}}6$）：</strong>{_parity_table_html([0, 1, 2, 3, 4, 5, 6], E6, O6)}</li>"
                "</ol>"
            ),
            "check_html": (
                "Python 暴力遍历 $n=0\\text{–}6$（至 $4^6=4096$ 串）+ 递推 + OGF + EGF 泰勒系数四重断言通过。"
                "<strong>何时能用 EGF？</strong>所有位置对称（无首位禁 $0$）时 EGF 最快；一旦出现<strong>首位禁 $0$</strong>，请回退到双状态递推（或先用 EGF 算长 $n-1$ 后缀再乘首位分类）！"
            ),
        }
    )

    # ==================== 6 DOUBLE PROBLEMS (3 pages) ====================

    # C7C-07: Base 8 positive integer, even/odd '5'
    E7, O7 = verify_2state_digit_parity(
        base=8,
        target_digit=5,
        leading_nonzero=True,
        closed_E=lambda n: (7 * (8 ** (n - 1)) + 5 * (6 ** (n - 1))) // 2,
        closed_O=lambda n: (7 * (8 ** (n - 1)) - 5 * (6 ** (n - 1))) // 2,
        n_bf_max=5,
        ogf_E_num=[Fraction(0), Fraction(6), Fraction(-41)],
        ogf_O_num=[Fraction(0), Fraction(1), Fraction(-1)],
        ogf_den=[Fraction(1), Fraction(-14), Fraction(48)],
    )
    problems.append(
        {
            "id": "C7C-07",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "8进制 n位正整数(首位1–7) | 偶/奇个5 | E₁=6,O₁=1",
            "title": "8 进制 n 位正整数含偶数 / 奇数个「5」",
            "source_ref": "C7C 跨进制全覆盖 · 8进制非零数",
            "answer_short": "Eₙ=(7·8ⁿ⁻¹+5·6ⁿ⁻¹)/2",
            "statement_html": (
                "对任意正整数 $n\\ge 1$，在 $8$ 进制 $\\{0,1,\\dots,7\\}$ 的全部 $n$ 位<strong>正整数</strong>（首位 $1\\text{–}7$）中，"
                "求数字 <code>5</code> 出现偶数次与奇数次的个数 $E_n, O_n$。"
            ),
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>初值与联立递推：</strong>首位取 $1\\text{–}7$（非 $5$ 有 $6$ 个、$5$ 有 $1$ 个），故 $E_1=6,\\;O_1=1$。"
                "对 $n\\ge 2$，末位 $0\\text{–}7$ 中 $7$ 种非 $5$ 保奇偶、$1$ 种填 $5$ 翻奇偶：$E_n=7E_{n-1}+O_{n-1},\\;O_n=E_{n-1}+7O_{n-1}$。</li>"
                "<li><strong>和差解耦：</strong>"
                "$E_n+O_n=8(E_{n-1}+O_{n-1})=7\\cdot 8^{n-1}$（首项 $6+1=7$）；"
                "$E_n-O_n=6(E_{n-1}-O_{n-1})=5\\cdot 6^{n-1}$（首项 $6-1=5$）。</li>"
                "<li><strong>通项与 OGF：</strong>"
                "$E_n=\\mathbf{\\dfrac{7\\cdot 8^{n-1}+5\\cdot 6^{n-1}}{2}},\\;O_n=\\mathbf{\\dfrac{7\\cdot 8^{n-1}-5\\cdot 6^{n-1}}{2}}$；"
                "联立 OGF 分母 $(1-7x)^2-x^2=(1-8x)(1-6x)$，$E(x)=\\dfrac{6x-41x^2}{(1-8x)(1-6x)}$。</li>"
                f"<li><strong>前 4 项验算：</strong>$E_1\\text{{–}}E_4={E7[1]},{E7[2]},{E7[3]},{E7[4]}$；$O_1\\text{{–}}O_4={O7[1]},{O7[2]},{O7[3]},{O7[4]}$。</li>"
                "</ol>"
            ),
            "check_html": (
                f"Python 暴力枚举 $n=1\\text{{–}}5$（至 $7\\cdot 8^4=28\\,672$ 个）与递推、OGF 全部断言一致。套 $b=8$ 通式 $(b-3)=5$ 秒验！"
            ),
        }
    )

    # C7C-08: Base 8 positive integer, even/odd '0'
    E8, O8 = verify_2state_digit_parity(
        base=8,
        target_digit=0,
        leading_nonzero=True,
        closed_E=lambda n: (7 * (8 ** (n - 1)) + 7 * (6 ** (n - 1))) // 2,
        closed_O=lambda n: (7 * (8 ** (n - 1)) - 7 * (6 ** (n - 1))) // 2,
        n_bf_max=5,
        ogf_E_num=[Fraction(0), Fraction(7), Fraction(-49)],
        ogf_O_num=[Fraction(0), Fraction(0), Fraction(7)],
        ogf_den=[Fraction(1), Fraction(-14), Fraction(48)],
    )
    problems.append(
        {
            "id": "C7C-08",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "8进制 n位正整数(首位1–7) | 偶/奇个0 | E₁=7,O₁=0",
            "title": "8 进制 n 位正整数含偶数 / 奇数个「0」",
            "source_ref": "C7C 跨进制全覆盖 · 8进制首位禁0",
            "answer_short": "Eₙ=7(8ⁿ⁻¹+6ⁿ⁻¹)/2",
            "statement_html": (
                "对任意正整数 $n\\ge 1$，在 $8$ 进制 $\\{0,1,\\dots,7\\}$ 的全部 $n$ 位<strong>正整数</strong>（首位 $1\\text{–}7$）中，"
                "求数字 <code>0</code> 出现偶数次与奇数次的个数 $E_n, O_n$。"
            ),
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>首位禁 0 锁定初值：</strong>一位 $8$ 进制正整数 $1\\text{–}7$ 均不含 $0$，故 $E_1=7,\\;O_1=0$。"
                "对 $n\\ge 2$，末位 $0\\text{–}7$ 仍满足 $E_n=7E_{n-1}+O_{n-1},\\;O_n=E_{n-1}+7O_{n-1}$。</li>"
                "<li><strong>和差解耦：</strong>"
                "$E_n+O_n=7\\cdot 8^{n-1}$；差首项 $E_1-O_1=7-0=7\\Rightarrow E_n-O_n=7\\cdot 6^{n-1}$。</li>"
                "<li><strong>通项与 OGF：</strong>"
                "$E_n=\\mathbf{\\dfrac{7(8^{n-1}+6^{n-1})}{2}},\\;O_n=\\mathbf{\\dfrac{7(8^{n-1}-6^{n-1})}{2}}$；"
                "$E(x)=\\dfrac{7x(1-7x)}{(1-8x)(1-6x)}=\\dfrac{\\tfrac{7}{2}x}{1-8x}+\\dfrac{\\tfrac{7}{2}x}{1-6x}$。</li>"
                f"<li><strong>前 4 项验算：</strong>$E_1\\text{{–}}E_4={E8[1]},{E8[2]},{E8[3]},{E8[4]}$；$O_1\\text{{–}}O_4={O8[1]},{O8[2]},{O8[3]},{O8[4]}$（$n=2$ 恰为 $10,20,\\dots,70$ 共 $7$ 个）。</li>"
                "</ol>"
            ),
            "check_html": (
                f"Python 暴力枚举 $n=1\\text{{–}}5$ + 递推 + OGF 全通过。与 C7C-07 比较：$E_n^{{(0)}}-E_n^{{(5)}}=6^{{n-1}}$（$n=2$ 时 $49-43=6$）！"
            ),
        }
    )

    # C7C-09: Base 5 positive integer, even/odd '3'
    E9, O9 = verify_2state_digit_parity(
        base=5,
        target_digit=3,
        leading_nonzero=True,
        closed_E=lambda n: 2 * (5 ** (n - 1)) + (3 ** (n - 1)),
        closed_O=lambda n: 2 * (5 ** (n - 1)) - (3 ** (n - 1)),
        n_bf_max=6,
        ogf_E_num=[Fraction(0), Fraction(3), Fraction(-11)],
        ogf_O_num=[Fraction(0), Fraction(1), Fraction(-1)],
        ogf_den=[Fraction(1), Fraction(-8), Fraction(15)],
    )
    problems.append(
        {
            "id": "C7C-09",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "5进制 n位正整数(首位1–4) | 偶/奇个3 | 无分母整式",
            "title": "5 进制 n 位正整数含偶数 / 奇数个「3」",
            "source_ref": "C7C 跨进制全覆盖 · 5进制（奇进制约分）",
            "answer_short": "Eₙ=2·5ⁿ⁻¹+3ⁿ⁻¹",
            "statement_html": (
                "对任意正整数 $n\\ge 1$，在 $5$ 进制 $\\{0,1,2,3,4\\}$ 的全部 $n$ 位<strong>正整数</strong>（首位 $1\\text{–}4$）中，"
                "求数字 <code>3</code> 出现偶数次与奇数次的个数 $E_n, O_n$。"
            ),
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>初值与联立递推：</strong>一位 $5$ 进制正整数 $\\{1,2,3,4\\}$ 中非 $3$ 有 $3$ 个、$3$ 有 $1$ 个 $\\Rightarrow E_1=3,\\;O_1=1$。"
                "对 $n\\ge 2$，末位 $0\\text{–}4$ 中 $4$ 种非 $3$ 保状态、$1$ 种填 $3$ 翻状态：$E_n=4E_{n-1}+O_{n-1},\\;O_n=E_{n-1}+4O_{n-1}$。</li>"
                "<li><strong>和差解耦：</strong>"
                "$E_n+O_n=5(E_{n-1}+O_{n-1})=4\\cdot 5^{n-1}$（首项 $4$）；"
                "$E_n-O_n=3(E_{n-1}-O_{n-1})=2\\cdot 3^{n-1}$（首项 $3-1=2$）。</li>"
                "<li><strong>约去分母 2 得整洁通项：</strong>"
                "$E_n=\\dfrac{4\\cdot 5^{n-1}+2\\cdot 3^{n-1}}{2}=\\mathbf{2\\cdot 5^{n-1}+3^{n-1}}$；"
                "$O_n=\\mathbf{2\\cdot 5^{n-1}-3^{n-1}}$；"
                "OGF：$E(x)=\\dfrac{3x-11x^2}{(1-5x)(1-3x)}=\\dfrac{2x}{1-5x}+\\dfrac{x}{1-3x}$。</li>"
                f"<li><strong>前 4 项验算：</strong>$E_1\\text{{–}}E_4={E9[1]},{E9[2]},{E9[3]},{E9[4]}$；$O_1\\text{{–}}O_4={O9[1]},{O9[2]},{O9[3]},{O9[4]}$。</li>"
                "</ol>"
            ),
            "check_html": (
                "Python 暴力枚举 $n=1\\text{–}6$（至 $4\\cdot 5^5=12\\,500$ 个）+ 递推 + OGF 全通过。"
                "<strong>奇进制特征：</strong>当基数 $b$ 为奇数时，$b-1$ 与 $b-3$ 皆为偶数，结果可直接约去分母 $2$！"
            ),
        }
    )

    # C7C-10: Base 3 string {0,1,2} allowing leading 0, even '1'
    E10, O10 = verify_2state_digit_parity(
        base=3,
        target_digit=1,
        leading_nonzero=False,
        closed_E=lambda n: (3**n + 1) // 2,
        closed_O=lambda n: (3**n - 1) // 2,
        n_bf_max=6,
        ogf_E_num=[Fraction(1), Fraction(-2)],
        ogf_O_num=[Fraction(0), Fraction(1)],
        ogf_den=[Fraction(1), Fraction(-4), Fraction(3)],
    )
    problems.append(
        {
            "id": "C7C-10",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "3进制 {0,1,2} 串(允许前导0) | 偶/奇个1 | (3ⁿ±1)/2",
            "title": "3 进制 {0,1,2} 串（允许前导 0）含偶数 / 奇数个「1」",
            "source_ref": "C7C 跨进制全覆盖 · 速查卡 EGF 经典例",
            "answer_short": "Eₙ=(3ⁿ+1)/2",
            "statement_html": (
                "用 $\\{0,1,2\\}$ 组成长度为 $n$（$n\\ge 0$）的三进制串（允许前导 $0$），"
                "求数字 <code>1</code> 恰好出现偶数次与奇数次的串数 $E_n, O_n$。"
            ),
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>递推与和差解耦：</strong>空串初值 $E_0=1,\\;O_0=0$；对 $n\\ge 1$，末位 $0,2$（$2$ 种）保状态、$1$（$1$ 种）翻状态："
                "$E_n=2E_{n-1}+O_{n-1},\\;O_n=E_{n-1}+2O_{n-1}$。"
                "相加得 $E_n+O_n=3^n$，相减得 $E_n-O_n=1^n=1$（差恒为 $1$！）。</li>"
                "<li><strong>通项与 OGF：</strong>"
                "$E_n=\\mathbf{\\dfrac{3^n+1}{2}},\\;O_n=\\mathbf{\\dfrac{3^n-1}{2}}$；"
                "$E(x)=\\dfrac{1-2x}{(1-3x)(1-x)}=\\dfrac{1/2}{1-3x}+\\dfrac{1/2}{1-x}$。</li>"
                "<li><strong>EGF 一行复核：</strong>"
                "$G_e(x)=\\dfrac{e^x+e^{-x}}{2}\\cdot e^{2x}=\\dfrac{e^{3x}+e^x}{2}\\Rightarrow E_n=\\dfrac{3^n+1^n}{2}=\\dfrac{3^n+1}{2}$。</li>"
                f"<li><strong>前 5 项验算（$n=0\\text{{–}}4$）：</strong>$E_0\\text{{–}}E_4={E10[0]},{E10[1]},{E10[2]},{E10[3]},{E10[4]}$；$O_0\\text{{–}}O_4={O10[0]},{O10[1]},{O10[2]},{O10[3]},{O10[4]}$。</li>"
                "</ol>"
            ),
            "check_html": (
                "Python 暴力遍历 $n=0\\text{–}6$ + 递推 + OGF 全通过。"
                "<strong>特例妙处：</strong>$b=3$ 时特征根 $b-2=1$，故差数列退化为常数 $1$，偶次永远比奇次多恰好 $1$ 个！"
            ),
        }
    )

    # C7C-11: Base 3 positive integer, even/odd '0'
    E11, O11 = verify_2state_digit_parity(
        base=3,
        target_digit=0,
        leading_nonzero=True,
        closed_E=lambda n: (3 ** (n - 1)) + 1,
        closed_O=lambda n: (3 ** (n - 1)) - 1,
        n_bf_max=6,
        ogf_E_num=[Fraction(0), Fraction(2), Fraction(-4)],
        ogf_O_num=[Fraction(0), Fraction(0), Fraction(2)],
        ogf_den=[Fraction(1), Fraction(-4), Fraction(3)],
    )
    problems.append(
        {
            "id": "C7C-11",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "3进制 n位正整数(首位1–2) | 偶/奇个0 | 3ⁿ⁻¹±1",
            "title": "3 进制 n 位正整数（首位禁 0）含偶数 / 奇数个「0」",
            "source_ref": "C7C 跨进制全覆盖 · 3进制首位禁0",
            "answer_short": "Eₙ=3ⁿ⁻¹+1",
            "statement_html": (
                "对任意正整数 $n\\ge 1$，在 $3$ 进制 $\\{0,1,2\\}$ 的全部 $n$ 位<strong>正整数</strong>（首位取 $\\{1,2\\}$）中，"
                "求数字 <code>0</code> 恰好出现偶数次与奇数次的个数 $E_n, O_n$。"
            ),
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>初值与递推：</strong>一位 $3$ 进制正整数为 $\\{1,2\\}$，均不含 $0\\Rightarrow E_1=2,\\;O_1=0$。"
                "对 $n\\ge 2$，末位 $0,1,2$ 满足 $E_n=2E_{n-1}+O_{n-1},\\;O_n=E_{n-1}+2O_{n-1}$。</li>"
                "<li><strong>和差解耦：</strong>"
                "$E_n+O_n=3(E_{n-1}+O_{n-1})=2\\cdot 3^{n-1}$；"
                "$E_n-O_n=1\\cdot(E_{n-1}-O_{n-1})=2$（恒等于 $2$！）。</li>"
                "<li><strong>约分得极简通项与 OGF：</strong>"
                "$E_n=\\dfrac{2\\cdot 3^{n-1}+2}{2}=\\mathbf{3^{n-1}+1},\\;O_n=\\mathbf{3^{n-1}-1}$；"
                "$E(x)=\\dfrac{2x(1-2x)}{(1-3x)(1-x)}=\\dfrac{x}{1-3x}+\\dfrac{x}{1-x}$。</li>"
                f"<li><strong>前 5 项验算（$n=1\\text{{–}}5$）：</strong>$E_1\\text{{–}}E_5={E11[1]},{E11[2]},{E11[3]},{E11[4]},{E11[5]}$；$O_1\\text{{–}}O_5={O11[1]},{O11[2]},{O11[3]},{O11[4]},{O11[5]}$。</li>"
                "</ol>"
            ),
            "check_html": (
                "Python 暴力遍历 $n=1\\text{–}6$ + 递推 + OGF 全通过。"
                "<strong>快速直觉验证：</strong>固定首位（$2$ 种选法），余下 $n-1$ 位是 C7C-10 的任意 $3$ 进制串，乘 $2$ 得 $2\\cdot\\frac{3^{n-1}+1}{2}=3^{n-1}+1$！"
            ),
        }
    )

    # C7C-12: Base 2 n-bit string (n >= 1), even/odd '1' -> 2^(n-1)
    E12, O12 = verify_2state_digit_parity(
        base=2,
        target_digit=1,
        leading_nonzero=False,
        closed_E=lambda n: 1 if n == 0 else 2 ** (n - 1),
        closed_O=lambda n: 0 if n == 0 else 2 ** (n - 1),
        n_bf_max=6,
        ogf_E_num=[Fraction(1), Fraction(-1)],
        ogf_O_num=[Fraction(0), Fraction(1)],
        ogf_den=[Fraction(1), Fraction(-2)],
    )
    problems.append(
        {
            "id": "C7C-12",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "2进制 n位串 (n≥1) | 偶/奇个1 | 退化根0得 2ⁿ⁻¹",
            "title": "2 进制 n 位串含偶数 / 奇数个「1」（奇偶平分 2ⁿ⁻¹）",
            "source_ref": "C7C 跨进制边界 · 二项式定理对照",
            "answer_short": "Eₙ=Oₙ=2ⁿ⁻¹ (n≥1)",
            "statement_html": (
                "对任意正整数 $n\\ge 1$，求长度为 $n$ 的二进制串 $\\{0,1\\}^n$ 中含偶数个 <code>1</code> 与奇数个 <code>1</code> 的个数 $E_n, O_n$（并注明 $n=0$ 边界）。"
            ),
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>递推与退化特征根：</strong>空串 $E_0=1,\\;O_0=0$。对 $n\\ge 1$，末位填 $0$（$1$ 种）保奇偶，填 $1$（$1$ 种）翻奇偶："
                "$E_n=E_{n-1}+O_{n-1},\\;O_n=E_{n-1}+O_{n-1}$。</li>"
                "<li><strong>和差解耦（差数列一步归零）：</strong>"
                "相加 $E_n+O_n=2(E_{n-1}+O_{n-1})=2^n$；相减 $E_n-O_n=0\\cdot(E_{n-1}-O_{n-1})=0$（对一切 $n\\ge 1$ 成立！）。"
                "故对一切 $n\\ge 1$ 有 $E_n=O_n=\\mathbf{2^{n-1}}$（仅 $n=0$ 时 $E_0=1,O_0=0$）。</li>"
                "<li><strong>OGF 与二项式定理交叉印证：</strong>"
                "OGF：$E(x)=\\dfrac{1-x}{1-2x}=1+\\dfrac{x}{1-2x}=1+\\sum_{n=1}^{\\infty}2^{n-1}x^n$；"
                "二项式展开：$(1+1)^n=2^n$ 与 $(1-1)^n=0\\;(n\\ge 1)$ 相加除以 $2$ 得 $\\sum_{k\\text{ 偶}}\\binom{n}{k}=2^{n-1}$。</li>"
                f"<li><strong>前 6 项验算（$n=1\\text{{–}}6$）：</strong>$E_n=O_n={E12[1]},{E12[2]},{E12[3]},{E12[4]},{E12[5]},{E12[6]}$。</li>"
                "</ol>"
            ),
            "check_html": (
                "Python 暴力遍历 $n=0\\text{–}6$ + 递推 + OGF 全通过。"
                "<strong>边界避坑：</strong>通式 $(2^n+0^n)/2$ 仅在约定 $0^0=1$ 时兼容 $n=0$；对 $n\\ge 1$ 偶奇严格平分（末位当作奇偶校验位一一对应）！"
            ),
        }
    )

    assert len(problems) == 12
    assert sum(1 for p in problems if p["layout"] == "single") == 6
    assert sum(1 for p in problems if p["layout"] == "double") == 6
    return problems


# =============================================================================
# 5. C7D: Combinatorial Recurrences & Integer-Root Sniper Pool (18 double = 9 pages)
# =============================================================================


def verify_rec(
    init: list[int],
    step: Callable[[int, list[int]], int],
    closed: Callable[[int], int],
    n_max: int = 6,
    ogf_num: list[Fraction] | None = None,
    ogf_den: list[Fraction] | None = None,
) -> list[int]:
    """Iterate recurrence from init up to n_max and assert closed(n) == a[n] for ALL n=0..n_max."""
    seq = list(init)
    while len(seq) <= n_max:
        n = len(seq)
        seq.append(step(n, seq))
    for n in range(n_max + 1):
        c_val = closed(n)
        assert c_val == seq[n], f"Recurrence mismatch at n={n}: closed={c_val}, iter={seq[n]}"
    if ogf_num is not None and ogf_den is not None:
        ser = poly_div_series(ogf_num, ogf_den, n_max + 1)
        for n in range(n_max + 1):
            assert ser[n] == Fraction(seq[n]), f"OGF mismatch at n={n}: ser={ser[n]}, iter={seq[n]}"
    return seq


def _fmt_check_vals(seq: list[int], var: str = "a", count: int = 4) -> str:
    return ",\\;".join(f"{var}_{i}={seq[i]}" for i in range(count))


def build_c7d_problems() -> list[dict[str, Any]]:
    problems: list[dict[str, Any]] = []
    subfam = "C7D · 组合背景递推与小整数特征根撞车池"

    # ==================== Part 1: 6 Combinatorial Background Recurrences (C7D-01..06) ====================

    # C7D-01: Tower of Hanoi (PPT2 例 3.3)
    s01 = verify_rec(
        init=[0],
        step=lambda n, a: 2 * a[n - 1] + 1,
        closed=lambda n: (1 << n) - 1,
        ogf_num=[Fraction(0), Fraction(1)],
        ogf_den=[Fraction(1), Fraction(-3), Fraction(2)],
    )
    problems.append(
        {
            "id": "C7D-01",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "Hanoi 塔 | hₙ=2hₙ₋₁+1, h₀=0 | PPT2例3.3",
            "title": "经典 Hanoi 塔最少移动步数递推（PPT2 例 3.3）",
            "source_ref": "PPT2 例3.3 原题 · A8 变式2",
            "answer_short": "hₙ=2ⁿ-1",
            "statement_html": (
                "有三根柱子 A、B、C，柱 A 上套着 $n$ 个大小各异的圆盘（大在下小在上）。"
                "每次只移 $1$ 盘且大盘不可压小盘，求把全部 $n$ 盘从 A 移到 C 的最少步数 $h_n$ 的递推式与通项。"
            ),
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>按最大盘分解建立递推：</strong>"
                "① 先把顶部 $n-1$ 盘从 A 借 C 移到 B（$h_{n-1}$ 步）；② 把最底最大盘从 A 移到 C（$1$ 步）；"
                "③ 把 $n-1$ 盘从 B 借 A 移到 C（$h_{n-1}$ 步）。得 $h_n=2h_{n-1}+1\\;(n\\ge 1)$，初值 $h_0=0$（$h_1=1$）。</li>"
                "<li><strong>解法一（平移化齐次 / 特解）：</strong>"
                "设常数特解 $h_n^*=C\\Rightarrow C=2C+1\\Rightarrow C=-1$。令 $u_n=h_n+1$，则 $u_n=2u_{n-1}$ 且 $u_0=1\\Rightarrow u_n=2^n$，回代得 $h_n=\\mathbf{2^n-1}$。</li>"
                "<li><strong>解法二（母函数验证）：</strong>"
                "$(1-2x)H(x)=\\sum_{n\\ge 1}x^n=\\dfrac{x}{1-x}\\Rightarrow H(x)=\\dfrac{x}{(1-x)(1-2x)}=\\dfrac{1}{1-2x}-\\dfrac{1}{1-x}\\Rightarrow h_n=2^n-1$。</li>"
                f"<li><strong>前 7 项逐项核对（$n=0\\text{{–}}6$）：</strong>$h_0\\text{{–}}h_6={', '.join(map(str, s01))}$。</li>"
                "</ol>"
            ),
            "check_html": (
                f"Python 对 $n=0\\text{{–}}6$ 递推迭代、通项 $2^n-1$ 与 OGF 展开三方断言一致（${_fmt_check_vals(s01, 'h')}$）。"
                "<strong>延伸提醒：</strong>若改为 $n=1$ 初值 $h_1=1$，写通项仍为 $2^n-1$（$h_0=0$ 自动兼容）。"
            ),
        }
    )

    # C7D-02: Adjacent-peg Hanoi: h_n = 3 h_{n-1} + 2
    s02 = verify_rec(
        init=[0],
        step=lambda n, a: 3 * a[n - 1] + 2,
        closed=lambda n: (3**n) - 1,
        ogf_num=[Fraction(0), Fraction(2)],
        ogf_den=[Fraction(1), Fraction(-4), Fraction(3)],
    )
    problems.append(
        {
            "id": "C7D-02",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "相邻柱 Hanoi | hₙ=3hₙ₋₁+2, h₀=0 | 3ⁿ-1",
            "title": "相邻柱限制 Hanoi 塔（仅允许 A↔B↔C 移动）",
            "source_ref": "PPT2 Hanoi 经典进阶变式",
            "answer_short": "hₙ=3ⁿ-1",
            "statement_html": (
                "三根柱子排成一列 A–B–C，在经典 Hanoi 塔规则上增加限制：<strong>每次只能把圆盘移到相邻柱子</strong>（禁止 A 与 C 直接互移）。"
                "求将 $n$ 个圆盘从 A 全部移到 C 的最少步数 $h_n$ 的递推式与通项。"
            ),
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>五步分解建递推：</strong>"
                "最大盘不能一步跨 A→C，必须经 B 中转：① 顶 $n-1$ 盘 A→C（$h_{n-1}$）；② 最大盘 A→B（$+1$）；"
                "③ 顶 $n-1$ 盘 C→A（$h_{n-1}$）；④ 最大盘 B→C（$+1$）；⑤ 顶 $n-1$ 盘 A→C（$h_{n-1}$）。"
                "得 $h_n=3h_{n-1}+2\\;(n\\ge 1)$，初值 $h_0=0$（$h_1=2$）。</li>"
                "<li><strong>特解平移求通项：</strong>"
                "常数特解 $C=3C+2\\Rightarrow C=-1$。令 $u_n=h_n+1$ 得 $u_n=3u_{n-1},\\;u_0=1\\Rightarrow u_n=3^n$，故 $h_n=\\mathbf{3^n-1}$。</li>"
                "<li><strong>母函数交叉验证：</strong>"
                "$(1-3x)H(x)=\\dfrac{2x}{1-x}\\Rightarrow H(x)=\\dfrac{2x}{(1-x)(1-3x)}=\\dfrac{1}{1-3x}-\\dfrac{1}{1-x}\\Rightarrow h_n=3^n-1$。</li>"
                f"<li><strong>前 7 项逐项核对（$n=0\\text{{–}}6$）：</strong>$h_0\\text{{–}}h_6={', '.join(map(str, s02))}$。</li>"
                "</ol>"
            ),
            "check_html": (
                f"Python 对 $n=0\\text{{–}}6$ 递推、通项与 OGF 三方断言一致（${_fmt_check_vals(s02, 'h')}$）。"
                "<strong>图论彩蛋：</strong>$n$ 盘共有 $3^n$ 种合法盘面，相邻柱 Hanoi 恰走遍全部 $3^n$ 个状态（Hamilton 路），步数正好 $3^n-1$！"
            ),
        }
    )

    # C7D-03: Binary strings with no adjacent '11' (A7 原题)
    phi5 = QuadField(Fraction(1, 2), Fraction(1, 2), 5)
    psi5 = QuadField(Fraction(1, 2), Fraction(-1, 2), 5)
    sqrt5 = QuadField(0, 1, 5)
    s03 = verify_rec(
        init=[1, 2],
        step=lambda n, a: a[n - 1] + a[n - 2],
        closed=lambda n: ((phi5 ** (n + 2) - psi5 ** (n + 2)) / sqrt5).as_exact_int(),
        ogf_num=[Fraction(1), Fraction(1)],
        ogf_den=[Fraction(1), Fraction(-1), Fraction(-1)],
    )
    for n_bf in range(7):
        bf_bin = sum(1 for tup in itertools.product("01", repeat=n_bf) if "11" not in "".join(tup))
        assert bf_bin == s03[n_bf]
    assert s03[6] == 21
    problems.append(
        {
            "id": "C7D-03",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "无相邻11二进串 | aₙ=aₙ₋₁+aₙ₋₂ | a₀=1,a₁=2,a₆=21",
            "title": "无相邻「11」的 n 位二进制串递推与 a₆ 求解（A7 原题）",
            "source_ref": "讲义 A7 原题 · PPT2 S34–38, S54–60",
            "answer_short": "aₙ=Fₙ₊₂ (a₆=21)",
            "statement_html": (
                "设 $a_n$ 表示长度为 $n$、且不含两个相邻 <code>1</code>（即不出现子串 <code>11</code>）的二进制串个数。"
                "建立递推关系与初值，写出通项并求出 $a_6$。"
            ),
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>按末位互斥分类建递推：</strong>"
                "① 末位为 <code>0</code>：前 $n-1$ 位任意合法，有 $a_{n-1}$ 种；"
                "② 末位为 <code>1</code>：倒数第 $2$ 位必为 <code>0</code>（串尾为 <code>01</code>），前 $n-2$ 位任意合法，有 $a_{n-2}$ 种。"
                "故 $a_n=a_{n-1}+a_{n-2}\\;(n\\ge 2)$。</li>"
                "<li><strong>定准初值并逐项算到 $a_6$：</strong>"
                "空串 $a_0=1$，长 $1$ 串 $\\{0,1\\}$ 得 $a_1=2$（验 $a_2=3$ 对应 $00,01,10$）。"
                f"逐项迭代：$a_0\\text{{–}}a_6={', '.join(map(str, s03))}$，故 $a_6=\\mathbf{{21}}$。</li>"
                "<li><strong>特征根通项与母函数：</strong>"
                "特征根 $r_{1,2}=\\dfrac{1\\pm\\sqrt{5}}{2}$，与 Fibonacci 平移两位得 $a_n=F_{n+2}=\\dfrac{1}{\\sqrt{5}}\\Bigl[\\bigl(\\tfrac{1+\\sqrt{5}}{2}\\bigr)^{n+2}-\\bigl(\\tfrac{1-\\sqrt{5}}{2}\\bigr)^{n+2}\\Bigr]$；"
                "OGF：$A(x)=\\dfrac{1+x}{1-x-x^2}$。</li>"
                "<li><strong>插空求和复核 $a_6$：</strong>含 $k$ 个不相邻 $1$ 的方案数为 $\\binom{n-k+1}{k}$，$n=6$ 时 $\\sum_{k=0}^{3}\\binom{7-k}{k}=\\binom{7}{0}+\\binom{6}{1}+\\binom{5}{2}+\\binom{4}{3}=1+6+10+4=21$。</li>"
                "</ol>"
            ),
            "check_html": (
                "Python 已在精确域 $\\mathbb{Q}(\\sqrt{5})$ 上验证通项、递推迭代与 $2^n$ 暴力枚举 $n=0\\text{–}6$ 全部一致。"
                "<strong>初值防错：</strong>A7 初值是 $a_0=1,a_1=2$（对应 $F_{n+2}$），千万别误背成标准 Fibonacci $F_1=1,F_2=1$！"
            ),
        }
    )

    # C7D-04: Ternary {0,1,2} strings with no adjacent '11': a_n = 2 a_{n-1} + 2 a_{n-2}
    r3_p = QuadField(1, 1, 3)
    r3_m = QuadField(1, -1, 3)
    four_sqrt3 = QuadField(0, 4, 3)
    s04 = verify_rec(
        init=[1, 3],
        step=lambda n, a: 2 * a[n - 1] + 2 * a[n - 2],
        closed=lambda n: ((r3_p ** (n + 2) - r3_m ** (n + 2)) / four_sqrt3).as_exact_int(),
        ogf_num=[Fraction(1), Fraction(1)],
        ogf_den=[Fraction(1), Fraction(-2), Fraction(-2)],
    )
    for n_bf in range(7):
        bf_ter = sum(1 for tup in itertools.product("012", repeat=n_bf) if "11" not in "".join(tup))
        assert bf_ter == s04[n_bf]
    problems.append(
        {
            "id": "C7D-04",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "无相邻11三进串 | aₙ=2aₙ₋₁+2aₙ₋₂ | a₀=1,a₁=3",
            "title": "无相邻「11」的 n 位三进制 {0,1,2} 串递推与通项",
            "source_ref": "A7 三进制推广变式（PPT2 末位分类）",
            "answer_short": "[(1+√3)ⁿ⁺²-(1-√3)ⁿ⁺²]/(4√3)",
            "statement_html": (
                "设 $a_n$ 为由 $\\{0,1,2\\}$ 构成、长度为 $n$ 且不含子串 <code>11</code> 的三进制串个数。"
                "建立递推关系与初值，求母函数、通项及 $a_0\\text{–}a_5$。"
            ),
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>按末位互斥分类建递推：</strong>"
                "① 末位为 <code>0</code> 或 <code>2</code>（$2$ 种）：前 $n-1$ 位任意合法，贡献 $2a_{n-1}$；"
                "② 末位为 <code>1</code>：倒数第 $2$ 位必为 <code>0</code> 或 <code>2</code>（即尾为 <code>01</code> 或 <code>21</code>，共 $2$ 种），前 $n-2$ 位任意合法，贡献 $2a_{n-2}$。"
                "得 $a_n=2a_{n-1}+2a_{n-2}\\;(n\\ge 2)$，初值 $a_0=1,\\;a_1=3$（$a_2=3^2-1=8$）。</li>"
                "<li><strong>特征方程求根与定常数：</strong>"
                "$r^2-2r-2=0\\Rightarrow r_{1,2}=1\\pm\\sqrt{3}$。设 $a_n=c_1(1+\\sqrt{3})^n+c_2(1-\\sqrt{3})^n$，"
                "由 $c_1+c_2=1$、$(1+\\sqrt{3})c_1+(1-\\sqrt{3})c_2=3$ 得 $c_1-c_2=\\dfrac{2}{\\sqrt{3}}$，解得 $c_{1,2}=\\dfrac{1}{2}\\pm\\dfrac{1}{\\sqrt{3}}=\\dfrac{\\pm(1\\pm\\sqrt{3})^2}{4\\sqrt{3}}$。</li>"
                "<li><strong>化简通项与 OGF：</strong>"
                "$a_n=\\mathbf{\\dfrac{(1+\\sqrt{3})^{n+2}-(1-\\sqrt{3})^{n+2}}{4\\sqrt{3}}}$；"
                "母函数 $(1-2x-2x^2)A(x)=a_0+(a_1-2a_0)x=1+x\\Rightarrow A(x)=\\dfrac{1+x}{1-2x-2x^2}$。</li>"
                f"<li><strong>前 7 项递推值核对（$n=0\\text{{–}}6$）：</strong>$a_0\\text{{–}}a_6={', '.join(map(str, s04))}$。</li>"
                "</ol>"
            ),
            "check_html": (
                "Python 在精确域 $\\mathbb{Q}(\\sqrt{3})$ 验算通项、递推与 $3^n$ 暴力枚举 $n=0\\text{–}6$（至 $729$ 串）全部一致。"
                "<strong>防漏系数 2：</strong>末位为 <code>1</code> 时前面有 <code>01</code>、<code>21</code> <strong>两种</strong>后缀，故是 $+2a_{n-2}$ 而非 $+a_{n-2}$！"
            ),
        }
    )

    # C7D-05: 2xn tiling with 1x2 dominoes and 2x2 squares: a_n = a_{n-1} + 2 a_{n-2}
    s05 = verify_rec(
        init=[1, 1],
        step=lambda n, a: a[n - 1] + 2 * a[n - 2],
        closed=lambda n: ((1 << (n + 1)) + ((-1) ** n)) // 3,
        ogf_num=[Fraction(1)],
        ogf_den=[Fraction(1), Fraction(-1), Fraction(-2)],
    )
    problems.append(
        {
            "id": "C7D-05",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "1×2与2×2铺2×n | aₙ=aₙ₋₁+2aₙ₋₂ | a₀=1,a₁=1",
            "title": "用 1×2 骨牌与 2×2 方砖密铺 2×n 棋盘",
            "source_ref": "PPT2 铺砖递推高频经典题",
            "answer_short": "aₙ=[2ⁿ⁺¹+(-1)ⁿ]/3",
            "statement_html": (
                "用若干块 $1\\times 2$ 骨牌（可横放或竖放）与 $2\\times 2$ 方砖无重叠密铺 $2\\times n$ 矩形棋盘。"
                "求不同铺法数 $a_n$ 的递推关系、特征根通项与母函数。"
            ),
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>按最右列（或两列）拆解建递推：</strong>"
                "① 最右 $1$ 列竖放 $1$ 块 $1\\times 2$ 骨牌，剩余 $2\\times(n-1)$ 棋盘有 $a_{n-1}$ 种；"
                "② 最右 $2$ 列上下横放 $2$ 块 $1\\times 2$ 骨牌，<strong>或</strong>直接放 $1$ 块 $2\\times 2$ 方砖（共 $2$ 种），剩余 $2\\times(n-2)$ 有 $a_{n-2}$ 种。"
                "故 $a_n=a_{n-1}+2a_{n-2}\\;(n\\ge 2)$，初值 $a_0=1,\\;a_1=1$（验 $a_2=3$：两竖、两横、一方砖）。</li>"
                "<li><strong>特征根法解通项：</strong>"
                "特征方程 $r^2-r-2=(r-2)(r+1)=0\\Rightarrow r_1=2,\\;r_2=-1$。"
                "设 $a_n=c_1\\cdot 2^n+c_2(-1)^n$，代 $a_0=1,\\;a_1=1$ 得 $c_1+c_2=1,\\;2c_1-c_2=1\\Rightarrow c_1=\\dfrac{2}{3},\\;c_2=\\dfrac{1}{3}$，"
                "故 $a_n=\\mathbf{\\dfrac{2^{n+1}+(-1)^n}{3}}$。</li>"
                "<li><strong>母函数部分分式复核：</strong>"
                "$A(x)=\\dfrac{1}{1-x-2x^2}=\\dfrac{1}{(1-2x)(1+x)}=\\dfrac{2/3}{1-2x}+\\dfrac{1/3}{1+x}\\Rightarrow a_n=\\dfrac{2^{n+1}+(-1)^n}{3}$。</li>"
                f"<li><strong>前 7 项逐项核对（$n=0\\text{{–}}6$）：</strong>$a_0\\text{{–}}a_6={', '.join(map(str, s05))}$。</li>"
                "</ol>"
            ),
            "check_html": (
                f"Python 对 $n=0\\text{{–}}6$ 递推、通项与 OGF 三方断言一致（${_fmt_check_vals(s05)}$）。"
                "<strong>易错防重：</strong>不要把“两块竖骨牌”放进第 ② 类（它已在第 ① 类中覆盖），否则会错写成 $+3a_{n-2}$！"
            ),
        }
    )

    # C7D-06: n lines dividing the plane: a_n = a_{n-1} + n
    s06 = verify_rec(
        init=[1],
        step=lambda n, a: a[n - 1] + n,
        closed=lambda n: (n * n + n + 2) // 2,
        ogf_num=[Fraction(1), Fraction(-1), Fraction(1)],
        ogf_den=[Fraction(1), Fraction(-3), Fraction(3), Fraction(-1)],
    )
    problems.append(
        {
            "id": "C7D-06",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "n直线分平面 | aₙ=aₙ₋₁+n, a₀=1 | (n²+n+2)/2",
            "title": "平面上 n 条一般位置直线分区域数递推",
            "source_ref": "PPT2 几何递推经典原题",
            "answer_short": "aₙ=(n²+n+2)/2",
            "statement_html": (
                "平面上有 $n$ 条直线，任意两条不平行且任意三条不共点（一般位置）。"
                "求这 $n$ 条直线最多将平面分成多少个区域 $a_n$（给出递推、累加与母函数双解）。"
            ),
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>新增区域分析建递推：</strong>"
                "加入第 $n$ 条直线时，它与前 $n-1$ 条直线交于 $n-1$ 个互异点，这些交点把第 $n$ 条直线分成 $n$ 段（$n-2$ 条线段 + $2$ 条射线）；"
                "每段穿过并一分为二 $1$ 个原有区域，故新增 $n$ 个区域：$a_n=a_{n-1}+n\\;(n\\ge 1)$，初值 $a_0=1$（$a_1=2$）。</li>"
                "<li><strong>解法一（望远镜累加）：</strong>"
                "$a_n=a_0+\\sum_{k=1}^{n}k=1+(1+2+\\cdots+n)=1+\\dfrac{n(n+1)}{2}=\\mathbf{\\dfrac{n^2+n+2}{2}}$。</li>"
                "<li><strong>解法二（母函数展开）：</strong>"
                "$(1-x)A(x)=1+\\sum_{n\\ge 1}nx^n=1+\\dfrac{x}{(1-x)^2}\\Rightarrow A(x)=\\dfrac{1}{1-x}+\\dfrac{x}{(1-x)^3}$，"
                "负二项提取 $[x^n]A(x)=1+\\binom{(n-1)+2}{2}=1+\\binom{n+1}{2}=\\dfrac{n^2+n+2}{2}$。</li>"
                f"<li><strong>前 7 项逐项核对（$n=0\\text{{–}}6$）：</strong>$a_0\\text{{–}}a_6={', '.join(map(str, s06))}$。</li>"
                "</ol>"
            ),
            "check_html": (
                f"Python 对 $n=0\\text{{–}}6$ 递推、通项与 OGF 三方断言一致（${_fmt_check_vals(s06)}$）。"
                "<strong>类比速记：</strong>写成 $a_n=\\binom{n}{0}+\\binom{n}{1}+\\binom{n}{2}$；三维 $n$ 平面分空间同理为 $\\binom{n}{0}+\\binom{n}{1}+\\binom{n}{2}+\\binom{n}{3}$！"
            ),
        }
    )

    # ==================== Part 2: 12 Clean-Integer-Root Sniper Pool (C7D-07..18) ====================

    # --- 4 Distinct-Root Homogeneous (C7D-07 .. C7D-10) ---

    # C7D-07: a_n = 3a_{n-1} - 2a_{n-2}, a_0=1, a_1=3 -> 2^{n+1} - 1
    s07 = verify_rec(
        init=[1, 3],
        step=lambda n, a: 3 * a[n - 1] - 2 * a[n - 2],
        closed=lambda n: (1 << (n + 1)) - 1,
        ogf_num=[Fraction(1)],
        ogf_den=[Fraction(1), Fraction(-3), Fraction(2)],
    )
    problems.append(
        {
            "id": "C7D-07",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "两异根 r=1,2 | aₙ=3aₙ₋₁-2aₙ₋₂ | a₀=1,a₁=3",
            "title": "两异根齐次递推：aₙ = 3aₙ₋₁ − 2aₙ₋₂（r = 1, 2）",
            "source_ref": "C7D 漂亮小整数根撞车池 · 两异根 #1",
            "answer_short": "aₙ=2ⁿ⁺¹-1",
            "statement_html": "求解二阶常系数齐次线性递推 $a_n=3a_{n-1}-2a_{n-2}\\;(n\\ge 2)$，初值 $a_0=1,\\;a_1=3$。",
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>特征根法：</strong>特征方程 $r^2-3r+2=(r-1)(r-2)=0\\Rightarrow r_1=1,\\;r_2=2$。"
                "设通解 $a_n=c_1\\cdot 1^n+c_2\\cdot 2^n=c_1+c_2\\cdot 2^n$。</li>"
                "<li><strong>代初值定系数：</strong>"
                "$\\begin{cases}c_1+c_2=1\\\\c_1+2c_2=3\\end{cases}\\Rightarrow c_2=2,\\;c_1=-1$，得 $a_n=\\mathbf{2^{n+1}-1}$。</li>"
                "<li><strong>母函数部分分式对照：</strong>"
                "$(1-3x+2x^2)A(x)=a_0+(a_1-3a_0)x=1+0x=1\\Rightarrow A(x)=\\dfrac{1}{(1-x)(1-2x)}=\\dfrac{2}{1-2x}-\\dfrac{1}{1-x}\\Rightarrow a_n=2\\cdot 2^n-1=2^{n+1}-1$。</li>"
                f"<li><strong>代 $n=0,1,2,3$ 验算：</strong>通项得 ${', '.join(str(s07[i]) for i in range(4))}$；递推 $a_2=3(3)-2(1)=7,\\;a_3=3(7)-2(3)=15$，完全吻合！</li>"
                "</ol>"
            ),
            "check_html": (
                f"Python 已断言 $n=0\\text{{–}}6$（${', '.join(map(str, s07))}$）三方完全一致。"
                "<strong>一般初值速通：</strong>任意 $a_0,a_1$ 均满足 $c_2=a_1-a_0,\\;c_1=2a_0-a_1$，即 $a_n=(a_1-a_0)2^n+(2a_0-a_1)$！"
            ),
        }
    )

    # C7D-08: a_n = 5a_{n-1} - 6a_{n-2}, a_0=2, a_1=5 -> 2^n + 3^n
    s08 = verify_rec(
        init=[2, 5],
        step=lambda n, a: 5 * a[n - 1] - 6 * a[n - 2],
        closed=lambda n: (2**n) + (3**n),
        ogf_num=[Fraction(2), Fraction(-5)],
        ogf_den=[Fraction(1), Fraction(-5), Fraction(6)],
    )
    problems.append(
        {
            "id": "C7D-08",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "两异根 r=2,3 | aₙ=5aₙ₋₁-6aₙ₋₂ | a₀=2,a₁=5",
            "title": "两异根齐次递推：aₙ = 5aₙ₋₁ − 6aₙ₋₂（r = 2, 3）",
            "source_ref": "C7D 漂亮小整数根撞车池 · 两异根 #2",
            "answer_short": "aₙ=2ⁿ+3ⁿ",
            "statement_html": "求解二阶常系数齐次线性递推 $a_n=5a_{n-1}-6a_{n-2}\\;(n\\ge 2)$，初值 $a_0=2,\\;a_1=5$。",
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>特征根法：</strong>特征方程 $r^2-5r+6=(r-2)(r-3)=0\\Rightarrow r_1=2,\\;r_2=3$。"
                "设通解 $a_n=c_1\\cdot 2^n+c_2\\cdot 3^n$。</li>"
                "<li><strong>代初值定系数：</strong>"
                "$\\begin{cases}c_1+c_2=2\\\\2c_1+3c_2=5\\end{cases}\\Rightarrow c_2=5-4=1,\\;c_1=1$，得 $a_n=\\mathbf{2^n+3^n}$。</li>"
                "<li><strong>母函数部分分式对照：</strong>"
                "$(1-5x+6x^2)A(x)=a_0+(a_1-5a_0)x=2-5x\\Rightarrow A(x)=\\dfrac{2-5x}{(1-2x)(1-3x)}=\\dfrac{1}{1-2x}+\\dfrac{1}{1-3x}$"
                "（盖住法：令 $x=\\tfrac{1}{2}$ 得 $\\frac{2-5/2}{1-3/2}=1$；令 $x=\\tfrac{1}{3}$ 得 $\\frac{2-5/3}{1-2/3}=1$），读 $[x^n]$ 得 $2^n+3^n$。</li>"
                f"<li><strong>代 $n=0,1,2,3$ 验算：</strong>通项得 ${', '.join(str(s08[i]) for i in range(4))}$；递推 $a_2=5(5)-6(2)=13,\\;a_3=5(13)-6(5)=35$，吻合！</li>"
                "</ol>"
            ),
            "check_html": (
                f"Python 已断言 $n=0\\text{{–}}6$（${', '.join(map(str, s08))}$）三方完全一致。"
                "<strong>一般初值速通：</strong>$c_1=3a_0-a_1,\\;c_2=a_1-2a_0$，考场换初值 5 秒重算！"
            ),
        }
    )

    # C7D-09: a_n = a_{n-1} + 2a_{n-2}, a_0=2, a_1=7 -> 3*2^n - (-1)^n
    s09 = verify_rec(
        init=[2, 7],
        step=lambda n, a: a[n - 1] + 2 * a[n - 2],
        closed=lambda n: 3 * (2**n) - ((-1) ** n),
        ogf_num=[Fraction(2), Fraction(5)],
        ogf_den=[Fraction(1), Fraction(-1), Fraction(-2)],
    )
    problems.append(
        {
            "id": "C7D-09",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "两异根 r=2,-1 | aₙ=aₙ₋₁+2aₙ₋₂ | a₀=2,a₁=7",
            "title": "正负两异根齐次递推：aₙ = aₙ₋₁ + 2aₙ₋₂（r = 2, −1）",
            "source_ref": "C7D 漂亮小整数根撞车池 · 两异根 #3",
            "answer_short": "aₙ=3·2ⁿ-(-1)ⁿ",
            "statement_html": "求解二阶常系数齐次线性递推 $a_n=a_{n-1}+2a_{n-2}\\;(n\\ge 2)$，初值 $a_0=2,\\;a_1=7$。",
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>特征根法：</strong>特征方程 $r^2-r-2=(r-2)(r+1)=0\\Rightarrow r_1=2,\\;r_2=-1$。"
                "设通解 $a_n=c_1\\cdot 2^n+c_2(-1)^n$。</li>"
                "<li><strong>代初值定系数：</strong>"
                "$\\begin{cases}c_1+c_2=2\\\\2c_1-c_2=7\\end{cases}\\Rightarrow 3c_1=9\\Rightarrow c_1=3,\\;c_2=-1$，得 $a_n=\\mathbf{3\\cdot 2^n-(-1)^n}$。</li>"
                "<li><strong>母函数部分分式对照：</strong>"
                "$(1-x-2x^2)A(x)=2+(7-2)x=2+5x\\Rightarrow A(x)=\\dfrac{2+5x}{(1-2x)(1+x)}=\\dfrac{3}{1-2x}-\\dfrac{1}{1+x}$"
                "（注意 $\\dfrac{1}{1+x}=\\sum_{n\\ge 0}(-1)^n x^n$），读 $[x^n]$ 得 $3\\cdot 2^n-(-1)^n$。</li>"
                f"<li><strong>代 $n=0,1,2,3$ 验算：</strong>通项得 ${', '.join(str(s09[i]) for i in range(4))}$；递推 $a_2=7+2(2)=11,\\;a_3=11+2(7)=25$，吻合！</li>"
                "</ol>"
            ),
            "check_html": (
                f"Python 已断言 $n=0\\text{{–}}6$（${', '.join(map(str, s09))}$）三方完全一致。"
                "<strong>负根防错：</strong>分母因子 $(1+x)$ 展开是交替符号 $(-1)^n$，一般初值速通：$c_1=\\frac{a_0+a_1}{3},\\;c_2=\\frac{2a_0-a_1}{3}$！"
            ),
        }
    )

    # C7D-10: a_n = 2a_{n-1} + 3a_{n-2}, a_0=3, a_1=5 -> 2*3^n + (-1)^n
    s10 = verify_rec(
        init=[3, 5],
        step=lambda n, a: 2 * a[n - 1] + 3 * a[n - 2],
        closed=lambda n: 2 * (3**n) + ((-1) ** n),
        ogf_num=[Fraction(3), Fraction(-1)],
        ogf_den=[Fraction(1), Fraction(-2), Fraction(-3)],
    )
    problems.append(
        {
            "id": "C7D-10",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "两异根 r=3,-1 | aₙ=2aₙ₋₁+3aₙ₋₂ | a₀=3,a₁=5",
            "title": "正负两异根齐次递推：aₙ = 2aₙ₋₁ + 3aₙ₋₂（r = 3, −1）",
            "source_ref": "C7D 漂亮小整数根撞车池 · 两异根 #4",
            "answer_short": "aₙ=2·3ⁿ+(-1)ⁿ",
            "statement_html": "求解二阶常系数齐次线性递推 $a_n=2a_{n-1}+3a_{n-2}\\;(n\\ge 2)$，初值 $a_0=3,\\;a_1=5$。",
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>特征根法：</strong>特征方程 $r^2-2r-3=(r-3)(r+1)=0\\Rightarrow r_1=3,\\;r_2=-1$。"
                "设通解 $a_n=c_1\\cdot 3^n+c_2(-1)^n$。</li>"
                "<li><strong>代初值定系数：</strong>"
                "$\\begin{cases}c_1+c_2=3\\\\3c_1-c_2=5\\end{cases}\\Rightarrow 4c_1=8\\Rightarrow c_1=2,\\;c_2=1$，得 $a_n=\\mathbf{2\\cdot 3^n+(-1)^n}$。</li>"
                "<li><strong>母函数部分分式对照：</strong>"
                "$(1-2x-3x^2)A(x)=3+(5-6)x=3-x\\Rightarrow A(x)=\\dfrac{3-x}{(1-3x)(1+x)}=\\dfrac{2}{1-3x}+\\dfrac{1}{1+x}\\Rightarrow a_n=2\\cdot 3^n+(-1)^n$。</li>"
                f"<li><strong>代 $n=0,1,2,3$ 验算：</strong>通项得 ${', '.join(str(s10[i]) for i in range(4))}$；递推 $a_2=2(5)+3(3)=19,\\;a_3=2(19)+3(5)=53$，吻合！</li>"
                "</ol>"
            ),
            "check_html": (
                f"Python 已断言 $n=0\\text{{–}}6$（${', '.join(map(str, s10))}$）三方完全一致。"
                "<strong>一般初值速通：</strong>$c_1=\\frac{a_0+a_1}{4},\\;c_2=\\frac{3a_0-a_1}{4}$（涂色环/染色链经典递推同款特征根 $3,-1$！）"
            ),
        }
    )

    # --- 2 Repeated-Root Homogeneous (C7D-11 .. C7D-12) ---

    # C7D-11: a_n = 4a_{n-1} - 4a_{n-2}, a_0=1, a_1=6 -> (2n+1)2^n
    s11 = verify_rec(
        init=[1, 6],
        step=lambda n, a: 4 * a[n - 1] - 4 * a[n - 2],
        closed=lambda n: (2 * n + 1) * (2**n),
        ogf_num=[Fraction(1), Fraction(2)],
        ogf_den=[Fraction(1), Fraction(-4), Fraction(4)],
    )
    problems.append(
        {
            "id": "C7D-11",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "二重根 r=2 | aₙ=4aₙ₋₁-4aₙ₋₂ | a₀=1,a₁=6",
            "title": "二重特征根齐次递推：aₙ = 4aₙ₋₁ − 4aₙ₋₂（r₁ = r₂ = 2）",
            "source_ref": "C7D 漂亮小整数根撞车池 · 重根 #1",
            "answer_short": "aₙ=(2n+1)2ⁿ",
            "statement_html": "求解二阶重根常系数齐次线性递推 $a_n=4a_{n-1}-4a_{n-2}\\;(n\\ge 2)$，初值 $a_0=1,\\;a_1=6$。",
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>识别二重根并写通解骨架：</strong>"
                "特征方程 $r^2-4r+4=(r-2)^2=0\\Rightarrow r_1=r_2=2$（二重根！）。"
                "通解必须带 $n$ 因子：$a_n=(c_1+c_2 n)2^n$。</li>"
                "<li><strong>代初值定系数：</strong>"
                "$n=0\\Rightarrow c_1=1$；$n=1\\Rightarrow 2(1+c_2)=6\\Rightarrow c_2=2$，故 $a_n=\\mathbf{(2n+1)2^n}$。</li>"
                "<li><strong>母函数负二项对照：</strong>"
                "$(1-4x+4x^2)A(x)=1+(6-4)x=1+2x\\Rightarrow A(x)=\\dfrac{1+2x}{(1-2x)^2}=\\dfrac{2-(1-2x)}{(1-2x)^2}=\\dfrac{2}{(1-2x)^2}-\\dfrac{1}{1-2x}$。"
                "由 $[x^n](1-2x)^{-2}=(n+1)2^n$ 得 $a_n=2(n+1)2^n-2^n=(2n+1)2^n$！</li>"
                f"<li><strong>代 $n=0,1,2,3$ 验算：</strong>通项得 ${', '.join(str(s11[i]) for i in range(4))}$；递推 $a_2=4(6)-4(1)=20,\\;a_3=4(20)-4(6)=56$，吻合！</li>"
                "</ol>"
            ),
            "check_html": (
                f"Python 已断言 $n=0\\text{{–}}6$（${', '.join(map(str, s11))}$）三方完全一致。"
                "<strong>重根防坑：</strong>$(1-rx)^{-2}$ 展开系数是 $(n+1)r^n$（不是 $nr^n$！），分子拆成 $A(1-rx)+B$ 最不易出错！"
            ),
        }
    )

    # C7D-12: a_n = 6a_{n-1} - 9a_{n-2}, a_0=2, a_1=9 -> (n+2)3^n
    s12 = verify_rec(
        init=[2, 9],
        step=lambda n, a: 6 * a[n - 1] - 9 * a[n - 2],
        closed=lambda n: (n + 2) * (3**n),
        ogf_num=[Fraction(2), Fraction(-3)],
        ogf_den=[Fraction(1), Fraction(-6), Fraction(9)],
    )
    problems.append(
        {
            "id": "C7D-12",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "二重根 r=3 | aₙ=6aₙ₋₁-9aₙ₋₂ | a₀=2,a₁=9",
            "title": "二重特征根齐次递推：aₙ = 6aₙ₋₁ − 9aₙ₋₂（r₁ = r₂ = 3）",
            "source_ref": "C7D 漂亮小整数根撞车池 · 重根 #2",
            "answer_short": "aₙ=(n+2)3ⁿ",
            "statement_html": "求解二阶重根常系数齐次线性递推 $a_n=6a_{n-1}-9a_{n-2}\\;(n\\ge 2)$，初值 $a_0=2,\\;a_1=9$。",
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>重根通解骨架：</strong>"
                "特征方程 $r^2-6r+9=(r-3)^2=0\\Rightarrow r_1=r_2=3$（二重根），设 $a_n=(c_1+c_2 n)3^n$。</li>"
                "<li><strong>代初值定系数：</strong>"
                "$n=0\\Rightarrow c_1=2$；$n=1\\Rightarrow 3(2+c_2)=9\\Rightarrow c_2=1$，故 $a_n=\\mathbf{(n+2)3^n}$。</li>"
                "<li><strong>母函数负二项对照：</strong>"
                "$(1-6x+9x^2)A(x)=2+(9-12)x=2-3x=(1-3x)+1\\Rightarrow A(x)=\\dfrac{1}{1-3x}+\\dfrac{1}{(1-3x)^2}$，"
                "读系数得 $a_n=3^n+(n+1)3^n=(n+2)3^n$。</li>"
                f"<li><strong>代 $n=0,1,2,3$ 验算：</strong>通项得 ${', '.join(str(s12[i]) for i in range(4))}$；递推 $a_2=6(9)-9(2)=36,\\;a_3=6(36)-9(9)=135$，吻合！</li>"
                "</ol>"
            ),
            "check_html": (
                f"Python 已断言 $n=0\\text{{–}}6$（${', '.join(map(str, s12))}$）三方完全一致。"
                "<strong>一般初值速通：</strong>对 $a_n=2ra_{n-1}-r^2a_{n-2}$，必有 $c_1=a_0,\\;c_2=\\frac{a_1}{r}-a_0$！"
            ),
        }
    )

    # --- 5 Non-Homogeneous & Resonance Problems (C7D-13 .. C7D-17) ---

    # C7D-13: A8 原题: b_n = 2 b_{n-1} + n, b_0 = 0 -> 2^{n+1} - n - 2
    s13 = verify_rec(
        init=[0],
        step=lambda n, b: 2 * b[n - 1] + n,
        closed=lambda n: (1 << (n + 1)) - n - 2,
        ogf_num=[Fraction(0), Fraction(1)],
        ogf_den=[Fraction(1), Fraction(-4), Fraction(5), Fraction(-2)],
    )
    problems.append(
        {
            "id": "C7D-13",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "非齐次多项式 | bₙ=2bₙ₋₁+n, b₀=0 | A8原题",
            "title": "一阶多项式非齐次递推：bₙ = 2bₙ₋₁ + n（A8 原题）",
            "source_ref": "讲义 A8 原题 · PPT2 S34–40",
            "answer_short": "bₙ=2ⁿ⁺¹-n-2",
            "statement_html": "求解一阶常系数非齐次递推 $b_n=2b_{n-1}+n\\;(n\\ge 1)$，初值 $b_0=0$。",
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>齐次通解与待定特解：</strong>"
                "齐次根 $r=2\\ne 1$（与多项式底数 $1$ 不共振），设特解 $b_n^*=An+B$ 代入："
                "$An+B=2[A(n-1)+B]+n=(2A+1)n+(2B-2A)$。"
                "比较系数：$A=2A+1\\Rightarrow A=-1$；$B=2B-2A\\Rightarrow B=2A=-2$，故 $b_n^*=-n-2$。</li>"
                "<li><strong>通解定常数：</strong>"
                "$b_n=c\\cdot 2^n-n-2$，代 $b_0=0\\Rightarrow c-2=0\\Rightarrow c=2$，故 $b_n=\\mathbf{2^{n+1}-n-2}$。</li>"
                "<li><strong>母函数部分分式对照：</strong>"
                "$(1-2x)B(x)=\\sum_{n\\ge 1}nx^n=\\dfrac{x}{(1-x)^2}\\Rightarrow B(x)=\\dfrac{x}{(1-2x)(1-x)^2}=\\dfrac{2}{1-2x}-\\dfrac{1}{1-x}-\\dfrac{1}{(1-x)^2}$，"
                "提 $[x^n]$ 得 $2\\cdot 2^n-1-(n+1)=2^{n+1}-n-2$。</li>"
                f"<li><strong>代 $n=0,1,2,3$ 验算：</strong>通项得 ${', '.join(str(s13[i]) for i in range(4))}$；递推 $b_1=1,b_2=4,b_3=11$，全吻合！</li>"
                "</ol>"
            ),
            "check_html": (
                f"Python 已断言 $n=0\\text{{–}}6$（${', '.join(map(str, s13))}$）三方一致。"
                "<strong>初值秒改（A8 变式1）：</strong>若初值改为 $b_0=k$，仅改常数 $c=k+2$，得 $b_n=(k+2)2^n-n-2$！"
            ),
        }
    )

    # C7D-14: First-order Resonance: b_n = 2 b_{n-1} + 2^n, b_0 = 1 -> (n+1)2^n
    s14 = verify_rec(
        init=[1],
        step=lambda n, b: 2 * b[n - 1] + (2**n),
        closed=lambda n: (n + 1) * (2**n),
        ogf_num=[Fraction(1)],
        ogf_den=[Fraction(1), Fraction(-4), Fraction(4)],
    )
    problems.append(
        {
            "id": "C7D-14",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "1阶指数共振! | bₙ=2bₙ₋₁+2ⁿ, b₀=1 | 特解乘n",
            "title": "一阶指数共振递推：bₙ = 2bₙ₋₁ + 2ⁿ（r = q = 2 共振！）",
            "source_ref": "C7D 共振重根狙击池 · 一阶共振",
            "answer_short": "bₙ=(n+1)2ⁿ",
            "statement_html": "求解一阶非齐次递推 $b_n=2b_{n-1}+2^n\\;(n\\ge 1)$，初值 $b_0=1$（重点警惕齐次根与驱动底数共振！）。",
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>判共振并设乘 $n$ 特解：</strong>"
                "齐次特征根 $r=2$ 与右端底数 $q=2$ <strong>完全撞车（1 重共振）</strong>！"
                "设 $A\\cdot 2^n$ 会使左边归零，必须乘 $n$ 设特解 $b_n^*=A n\\cdot 2^n$。</li>"
                "<li><strong>代入求 $A$ 并定通解：</strong>"
                "$An2^n=2\\cdot A(n-1)2^{n-1}+2^n=(An-A+1)2^n\\Rightarrow A=1\\Rightarrow b_n^*=n\\cdot 2^n$。"
                "通解 $b_n=(c+n)2^n$，代 $b_0=1\\Rightarrow c=1$，故 $b_n=\\mathbf{(n+1)2^n}$。</li>"
                "<li><strong>母函数法（自动化解共振）：</strong>"
                "$(1-2x)B(x)=1+\\sum_{n\\ge 1}2^n x^n=\\dfrac{1}{1-2x}\\Rightarrow B(x)=\\dfrac{1}{(1-2x)^2}\\Rightarrow b_n=(n+1)2^n$（负二项一眼出答案！）。</li>"
                f"<li><strong>代 $n=0,1,2,3$ 验算：</strong>通项得 ${', '.join(str(s14[i]) for i in range(4))}$；递推 $b_1=2(1)+2=4,\\;b_2=2(4)+4=12,\\;b_3=2(12)+8=32$，吻合！</li>"
                "</ol>"
            ),
            "check_html": (
                f"Python 已断言 $n=0\\text{{–}}6$（${', '.join(map(str, s14))}$）三方一致。"
                "<strong>除 $2^n$ 秒杀技巧：</strong>同除 $2^n$ 得 $\\frac{b_n}{2^n}=\\frac{b_{n-1}}{2^{n-1}}+1$，成公差 $1$ 的等差数列，直接得 $(b_0+n)2^n$！"
            ),
        }
    )

    # C7D-15: First-order Non-Resonance: b_n = 3 b_{n-1} + 2^n, b_0 = 1 -> 3^{n+1} - 2^{n+1}
    s15 = verify_rec(
        init=[1],
        step=lambda n, b: 3 * b[n - 1] + (2**n),
        closed=lambda n: (3 ** (n + 1)) - (2 ** (n + 1)),
        ogf_num=[Fraction(1)],
        ogf_den=[Fraction(1), Fraction(-5), Fraction(6)],
    )
    problems.append(
        {
            "id": "C7D-15",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "1阶指数非共振 | bₙ=3bₙ₋₁+2ⁿ, b₀=1 | 3ⁿ⁺¹-2ⁿ⁺¹",
            "title": "一阶指数非共振递推：bₙ = 3bₙ₋₁ + 2ⁿ（r = 3 ≠ q = 2）",
            "source_ref": "C7D 非齐次狙击池 · 与共振对照",
            "answer_short": "bₙ=3ⁿ⁺¹-2ⁿ⁺¹",
            "statement_html": "求解一阶非齐次递推 $b_n=3b_{n-1}+2^n\\;(n\\ge 1)$，初值 $b_0=1$。",
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>判非共振并设特解：</strong>"
                "齐次特征根 $r=3$，右端底数 $q=2\\ne 3$（不共振），直接设特解 $b_n^*=A\\cdot 2^n$。</li>"
                "<li><strong>代入求 $A$ 并定通解：</strong>"
                "$A\\cdot 2^n=3A\\cdot 2^{n-1}+2^n$，同除 $2^{n-1}$ 得 $2A=3A+2\\Rightarrow A=-2\\Rightarrow b_n^*=-2^{n+1}$。"
                "通解 $b_n=c\\cdot 3^n-2^{n+1}$，代 $b_0=1\\Rightarrow c-2=1\\Rightarrow c=3$，故 $b_n=\\mathbf{3^{n+1}-2^{n+1}}$。</li>"
                "<li><strong>母函数部分分式对照：</strong>"
                "$(1-3x)B(x)=1+\\sum_{n\\ge 1}2^n x^n=\\dfrac{1}{1-2x}\\Rightarrow B(x)=\\dfrac{1}{(1-3x)(1-2x)}=\\dfrac{3}{1-3x}-\\dfrac{2}{1-2x}\\Rightarrow b_n=3^{n+1}-2^{n+1}$。</li>"
                f"<li><strong>代 $n=0,1,2,3$ 验算：</strong>通项得 ${', '.join(str(s15[i]) for i in range(4))}$；递推 $b_1=5,\\;b_2=3(5)+4=19,\\;b_3=3(19)+8=65$，吻合！</li>"
                "</ol>"
            ),
            "check_html": (
                f"Python 已断言 $n=0\\text{{–}}6$（${', '.join(map(str, s15))}$）三方一致。"
                "<strong>与 C7D-14 对比：</strong>底数不同 $\\to$ 两项幂相减（$3^{n+1}-2^{n+1}$）；底数相同 $\\to$ 共振出 $n$（$(n+1)2^n$）！"
            ),
        }
    )

    # C7D-16: Second-order r=1 Resonance: a_n - 3a_{n-1} + 2a_{n-2} = 1, a_0=0, a_1=1 -> 2^{n+1} - n - 2
    s16 = verify_rec(
        init=[0, 1],
        step=lambda n, a: 3 * a[n - 1] - 2 * a[n - 2] + 1,
        closed=lambda n: (1 << (n + 1)) - n - 2,
        ogf_num=[Fraction(0), Fraction(1)],
        ogf_den=[Fraction(1), Fraction(-4), Fraction(5), Fraction(-2)],
    )
    problems.append(
        {
            "id": "C7D-16",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "2阶常数共振 r=1! | aₙ-3aₙ₋₁+2aₙ₋₂=1 | a₀=0,a₁=1",
            "title": "二阶常数共振递推：aₙ − 3aₙ₋₁ + 2aₙ₋₂ = 1（r = 1 共振！）",
            "source_ref": "C7D 共振重根狙击池 · 二阶 r=1 共振",
            "answer_short": "aₙ=2ⁿ⁺¹-n-2",
            "statement_html": "求解二阶非齐次递推 $a_n-3a_{n-1}+2a_{n-2}=1\\;(n\\ge 2)$，初值 $a_0=0,\\;a_1=1$。",
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>特征根与 $r=1$ 共振识别：</strong>"
                "齐次特征方程 $r^2-3r+2=(r-1)(r-2)=0\\Rightarrow r_1=1,\\;r_2=2$。"
                "右端常数 $1=1\\cdot 1^n$ 与特征根 $r_1=1$ <strong>发生 1 重共振</strong>！特解不能设常数 $A$，必须乘 $n$ 设为 $a_n^*=An$。</li>"
                "<li><strong>代入求 $A$ 并定通解：</strong>"
                "$An-3A(n-1)+2A(n-2)=1\\Rightarrow (1-3+2)An+(3-4)A=1\\Rightarrow -A=1\\Rightarrow A=-1$，即 $a_n^*=-n$。"
                "通解 $a_n=c_1+c_2\\cdot 2^n-n$；代 $a_0=0,a_1=1$ 得 $c_1+c_2=0,\\;c_1+2c_2-1=1\\Rightarrow c_2=2,c_1=-2$，故 $a_n=\\mathbf{2^{n+1}-n-2}$。</li>"
                "<li><strong>母函数部分分式对照：</strong>"
                "$(1-3x+2x^2)A(x)=x+\\sum_{n\\ge 2}x^n=x+\\dfrac{x^2}{1-x}=\\dfrac{x}{1-x}\\Rightarrow A(x)=\\dfrac{x}{(1-2x)(1-x)^2}=\\dfrac{2}{1-2x}-\\dfrac{1}{1-x}-\\dfrac{1}{(1-x)^2}$，"
                "读 $[x^n]$ 得 $2^{n+1}-1-(n+1)=2^{n+1}-n-2$。</li>"
                f"<li><strong>代 $n=0,1,2,3$ 验算：</strong>通项得 ${', '.join(str(s16[i]) for i in range(4))}$；递推 $a_2=3(1)-0+1=4,\\;a_3=3(4)-2(1)+1=11$，吻合！</li>"
                "</ol>"
            ),
            "check_html": (
                f"Python 已断言 $n=0\\text{{–}}6$（${', '.join(map(str, s16))}$）三方一致。"
                "<strong>深刻联系：</strong>把 A8（C7D-13）的 $b_n-2b_{n-1}=n$ 前后相减即得本题，两者共享同一母函数 $\\frac{x}{(1-2x)(1-x)^2}$！"
            ),
        }
    )

    # C7D-17: Second-order r=2 Resonance: a_n - 3a_{n-1} + 2a_{n-2} = 2^n, a_0=1, a_1=3 -> 3 + (n-1)2^{n+1}
    s17 = verify_rec(
        init=[1, 3],
        step=lambda n, a: 3 * a[n - 1] - 2 * a[n - 2] + (2**n),
        closed=lambda n: 3 + (n - 1) * (1 << (n + 1)),
        ogf_num=[Fraction(1), Fraction(-2), Fraction(4)],
        ogf_den=[Fraction(1), Fraction(-5), Fraction(8), Fraction(-4)],
    )
    problems.append(
        {
            "id": "C7D-17",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "2阶指数共振 r=2! | aₙ-3aₙ₋₁+2aₙ₋₂=2ⁿ | a₀=1,a₁=3",
            "title": "二阶指数共振递推：aₙ − 3aₙ₋₁ + 2aₙ₋₂ = 2ⁿ（r = 2 共振！）",
            "source_ref": "C7D 共振重根狙击池 · 二阶 r=2 共振",
            "answer_short": "aₙ=3+(n-1)2ⁿ⁺¹",
            "statement_html": "求解二阶非齐次递推 $a_n-3a_{n-1}+2a_{n-2}=2^n\\;(n\\ge 2)$，初值 $a_0=1,\\;a_1=3$。",
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>特征根与 $r=2$ 共振识别：</strong>"
                "齐次根 $r_1=1,\\;r_2=2$；右端 $2^n$ 与 $r_2=2$ <strong>发生 1 重共振</strong>，故设特解 $a_n^*=An\\cdot 2^n$。</li>"
                "<li><strong>代入求 $A$ 并定通解：</strong>"
                "$An2^n-3A(n-1)2^{n-1}+2A(n-2)2^{n-2}=2^n$，同除 $2^{n-2}$ 得 $4An-6A(n-1)+2A(n-2)=4\\Rightarrow 2A=4\\Rightarrow A=2$，即 $a_n^*=n\\cdot 2^{n+1}$。"
                "通解 $a_n=c_1+c_2\\cdot 2^n+n\\cdot 2^{n+1}$；代 $a_0=1,a_1=3$ 得 $c_1+c_2=1,\\;c_1+2c_2+4=3\\Rightarrow c_2=-2,c_1=3$，故 $a_n=\\mathbf{3+(n-1)2^{n+1}}$。</li>"
                "<li><strong>母函数部分分式对照：</strong>"
                "$(1-3x+2x^2)A(x)=1+\\sum_{n\\ge 2}2^n x^n=1+\\dfrac{4x^2}{1-2x}=\\dfrac{1-2x+4x^2}{1-2x}$，"
                "拆成 $A(x)=\\dfrac{3}{1-x}-\\dfrac{4}{1-2x}+\\dfrac{2}{(1-2x)^2}\\Rightarrow a_n=3-4\\cdot 2^n+2(n+1)2^n=3+(n-1)2^{n+1}$。</li>"
                f"<li><strong>代 $n=0,1,2,3$ 验算：</strong>通项得 ${', '.join(str(s17[i]) for i in range(4))}$；递推 $a_2=3(3)-2(1)+4=11,\\;a_3=3(11)-2(3)+8=35$，吻合！</li>"
                "</ol>"
            ),
            "check_html": (
                f"Python 已断言 $n=0\\text{{–}}6$（${', '.join(map(str, s17))}$）三方一致。"
                "<strong>共振口诀：</strong>右端 $P(n)q^n$ 若与 $m$ 重特征根撞车，特解必乘 $n^m$！且代入后 $n\\cdot q^n$ 项系数必自动抵消，正好用来检验算错没有！"
            ),
        }
    )

    # C7D-18: Fibonacci OGF -> Binet Formula full 5 steps (PPT2 例 3.5)
    s18 = verify_rec(
        init=[0, 1],
        step=lambda n, f: f[n - 1] + f[n - 2],
        closed=lambda n: ((phi5**n - psi5**n) / sqrt5).as_exact_int(),
        ogf_num=[Fraction(0), Fraction(1)],
        ogf_den=[Fraction(1), Fraction(-1), Fraction(-1)],
    )
    problems.append(
        {
            "id": "C7D-18",
            "module": MODULE_CODE,
            "module_title": MODULE_TITLE,
            "subfamily": subfam,
            "layout": "double",
            "params_tag": "Fibonacci → Binet | 母函数完整5步 | PPT2例3.5",
            "title": "Fibonacci 数列母函数推导 Binet 通项公式（PPT2 例 3.5）",
            "source_ref": "PPT2 例3.5 原题（母函数解递推5步标杆）",
            "answer_short": "Fₙ=[(1+√5)ⁿ-(1-√5)ⁿ]/(2ⁿ√5)",
            "statement_html": (
                "已知 Fibonacci 数列满足 $F_0=0,\\;F_1=1$ 与 $F_n=F_{n-1}+F_{n-2}\\;(n\\ge 2)$。"
                "严格按母函数解递推的完整 5 步骨架推导出 Binet 通项公式，并代 $n=0\\text{–}6$ 验算。"
            ),
            "visual_svg": "",
            "visual_caption": "",
            "steps_html": (
                '<ol class="step-list">'
                "<li><strong>① 设 OGF 并移位对齐：</strong>设 $F(x)=\\sum_{n=0}^{\\infty}F_n x^n$。将 $F_n=F_{n-1}+F_{n-2}$ 乘 $x^n$ 对 $n\\ge 2$ 求和："
                "$F(x)-F_0-F_1 x = x(F(x)-F_0)+x^2 F(x)$，代 $F_0=0,F_1=1$ 得 $(1-x-x^2)F(x)=x$。</li>"
                "<li><strong>② 解封闭母函数并分解分母：</strong>$F(x)=\\dfrac{x}{1-x-x^2}$。令 $1-x-x^2=(1-\\alpha x)(1-\\beta x)$，"
                "由 $\\alpha+\\beta=1,\\;\\alpha\\beta=-1$ 解 $r^2-r-1=0$ 得 $\\alpha=\\dfrac{1+\\sqrt{5}}{2},\\;\\beta=\\dfrac{1-\\sqrt{5}}{2}$，且 $\\alpha-\\beta=\\sqrt{5}$。</li>"
                "<li><strong>③ 部分分式拆解：</strong>$F(x)=\\dfrac{x}{(1-\\alpha x)(1-\\beta x)}=\\dfrac{A}{1-\\alpha x}+\\dfrac{B}{1-\\beta x}$。"
                "盖住法得 $A=\\dfrac{1/\\alpha}{1-\\beta/\\alpha}=\\dfrac{1}{\\alpha-\\beta}=\\dfrac{1}{\\sqrt{5}}$，$B=-\\dfrac{1}{\\sqrt{5}}$，即 $F(x)=\\dfrac{1}{\\sqrt{5}}\\Bigl(\\dfrac{1}{1-\\alpha x}-\\dfrac{1}{1-\\beta x}\\Bigr)$。</li>"
                "<li><strong>④ 几何级数展开提 $[x^n]$ + ⑤ 验算：</strong>"
                "$F_n=\\dfrac{1}{\\sqrt{5}}(\\alpha^n-\\beta^n)=\\mathbf{\\dfrac{1}{\\sqrt{5}}\\Bigl[\\Bigl(\\dfrac{1+\\sqrt{5}}{2}\\Bigr)^n-\\Bigl(\\dfrac{1-\\sqrt{5}}{2}\\Bigr)^n\\Bigr]}$；"
                f"逐项验算 $F_0\\text{{–}}F_6={', '.join(map(str, s18))}$。</li>"
                "</ol>"
            ),
            "check_html": (
                "Python 已在精确域 $\\mathbb{Q}(\\sqrt{5})$ 上对 $n=0\\text{–}6$ 断言 Binet 公式、递推迭代与 $\\frac{x}{1-x-x^2}$ 展开严格相等！"
                "<strong>符号防错：</strong>若题目改从 $f_0=1,f_1=1$ 起步（兔子月数版），分子变成 $1$ 而非 $x$，通项平移为 $F_{n+1}$！"
            ),
        }
    )

    assert len(problems) == 18
    return problems


# =============================================================================
# 6. Public Entrypoint & Automated Math / KaTeX / SVG Self-Test Suite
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
    r"\\(?:binom|sum|prod|lfloor|rfloor|frac|dfrac|tfrac|Rightarrow|Longrightarrow|to\b|times|cdot|mathbf|begin|end|Bigl|Bigr)"
)
_BARE_LT_TAG_RE = re.compile(r"<(?![/a-zA-Z!])|<(?=[a-z]\b(?![^>]*>))")


def _check_katex_delimiters(pid: str, field: str, text: str) -> None:
    """Verify balanced $ / $$ delimiters and zero LaTeX commands leaking outside math mode."""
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
            else:
                # Inside math mode, disallow raw '<' (must use &lt; or \le)
                assert "<" not in sub, f"{pid}.{field}: raw '<' inside math mode: {sub!r}"
    outside = " ".join(outside_parts)
    m = _LATEX_LEAK_RE.search(outside)
    assert m is None, f"{pid}.{field}: LaTeX command {m.group(0)!r} outside math mode in {outside!r}"


def generate_problems() -> list[dict[str, Any]]:
    c7a = build_c7a_problems()  # 20 double (10 pages)
    c7b = build_c7b_problems()  # 14 double (7 pages)
    c7c = build_c7c_problems()  # 6 single + 6 double (9 pages)
    c7d = build_c7d_problems()  # 18 double (9 pages)

    all_probs = c7a + c7b + c7c + c7d
    assert len(c7a) == 20
    assert len(c7b) == 14
    assert len(c7c) == 12
    assert len(c7d) == 18
    assert len(all_probs) == 64

    double_cnt = sum(1 for p in all_probs if p["layout"] == "double")
    single_cnt = sum(1 for p in all_probs if p["layout"] == "single")
    assert single_cnt == 6
    assert double_cnt == 58 and double_cnt % 2 == 0

    seen_ids: set[str] = set()
    for p in all_probs:
        assert set(p.keys()) == REQUIRED_KEYS, f"Key mismatch in {p.get('id')}: {set(p.keys()) ^ REQUIRED_KEYS}"
        assert p["id"] not in seen_ids, f"Duplicate id: {p['id']}"
        seen_ids.add(p["id"])
        assert p["module"] == MODULE_CODE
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
        # Plain-text fields should not contain raw LaTeX delimiters
        for plain_f in ("title", "params_tag", "source_ref", "answer_short"):
            assert "$" not in p[plain_f], f"{p['id']}.{plain_f} should be plain Unicode, not LaTeX"
        for html_f in ("statement_html", "visual_caption", "steps_html", "check_html"):
            _check_katex_delimiters(p["id"], html_f, p[html_f])

    return all_probs


if __name__ == "__main__":
    probs = generate_problems()
    s_cnt = sum(1 for p in probs if p["layout"] == "single")
    d_cnt = sum(1 for p in probs if p["layout"] == "double")
    pages = s_cnt + d_cnt // 2
    print(f"C7 verified: {len(probs)} problems (single={s_cnt}, double={d_cnt}, total_pages={pages})")
    for p in probs:
        print(f"  {p['id']} [{p['layout']:6s}] {p['params_tag']} -> {p['answer_short']}")
