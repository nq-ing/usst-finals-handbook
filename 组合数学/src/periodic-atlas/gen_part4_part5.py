#!/usr/bin/env python3
"""《组合数学全科可枚举大观与速查周期表》板块四（p.23–26）与板块五（p.27–32，含★黄金封底 p.32）生成器.

严格产出 10 页（p.23–32）：
- p.23 (p4-dice):       2–5 颗六面骰 100% 全点数分布 + 五大常见硬币凑钱表（含 PPT 2 二进制硬币）
- p.24 (p4-bounded-ogf): 有界不定方程解数矩阵 + 25 组高频母函数双向字典（含广义二项式与 EGF）
- p.25 (p4-recur):      漂亮整数根 (r1,r2) 盖住法速查 + 二阶重根与非齐次特解/共振翻倍速查表
- p.26 (p4-digit-fib):  数字 5/0 全进制偶奇总表 + Fibonacci/Lucas/Hanoi/无11 + PPT 2 五大恒等式与生日悖论
- p.27 (p5-ramsey):     Ramsey 精确/紧界矩阵 + 循环/Paley/Clebsch 反例 + 彩砖矩形极小尺寸 + Schur/弱 Schur
- p.28 (p5-pigeon):     PPT 4 全部 15 类鸽巢构箱总表 + 小学数学题生活壳→PPT 原型 1 秒映射表
- p.29 (p5-primes):     1–300 全部 62 素数与累计 π(N) + 1–100 & 20 大合数分解/d(n)/φ(n) + 15 组非互素 lcm
- p.30 (p5-identities): 组合恒等式 12 条（含逐项展开）+ P(n,k) 大表 + PPT 2 双阶乘 n!!（含负奇数）+ Stirling/Wallis
- p.31 (p5-powers):     幂次大字速查矩阵 m^n (m=2..12, n=1..10) + 组合数/Cayley 树/阶乘比值速算辅助
- p.32 (p5-backcover):  ★黄金封底 · 翻面免掀书超大字杨辉三角 C(n,k) (n=0..20, k=0..10) + 0!–12! + 2^k/3^k

全部核心数学数据均由 Python 精确计算并在导入/运行时通过独立暴力枚举与数学恒等式 assert 交叉校验。
"""

from __future__ import annotations

from collections import Counter
from fractions import Fraction
import itertools
import math
from typing import Any


# =============================================================================
# 通用格式化与数学验算工具
# =============================================================================

def fmt_int(n: int) -> str:
    return f"{n:,}"


def _sup_digits(exp: int) -> str:
    trans = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
    return str(exp).translate(trans)


def factorize_int(n: int) -> list[tuple[int, int]]:
    """返回 n >= 1 的质因子分解 [(p, e), ...]."""
    if n <= 1:
        return []
    res: list[tuple[int, int]] = []
    d = 2
    x = n
    while d * d <= x:
        if x % d == 0:
            e = 0
            while x % d == 0:
                x //= d
                e += 1
            res.append((d, e))
        d += 1 if d == 2 else 2
    if x > 1:
        res.append((x, 1))
    return res


def format_factors_html(n: int) -> str:
    if n == 1:
        return "1"
    facs = factorize_int(n)
    if len(facs) == 1 and facs[0][1] == 1:
        return f'<span class="num-hi">素</span>'
    parts = []
    for p, e in facs:
        if e == 1:
            parts.append(str(p))
        else:
            parts.append(f"{p}{_sup_digits(e)}")
    return "·".join(parts)


def euler_phi(n: int) -> int:
    res = n
    for p, _ in factorize_int(n):
        res = res // p * (p - 1)
    return res


def divisor_count(n: int) -> int:
    res = 1
    for _, e in factorize_int(n):
        res *= (e + 1)
    return res


def sieve_primes(limit: int) -> list[int]:
    is_p = [True] * (limit + 1)
    is_p[0] = is_p[1] = False
    for p in range(2, int(limit ** 0.5) + 1):
        if is_p[p]:
            for m in range(p * p, limit + 1, p):
                is_p[m] = False
    return [i for i, flag in enumerate(is_p) if flag]


def double_factorial_pos(n: int) -> int:
    if n <= 1:
        return 1
    res = 1
    for k in range(n, 0, -2):
        res *= k
    return res


def gen_binom_half(num: int, k: int) -> Fraction:
    """精确计算广义二项系数 C(num/2, k)."""
    val = Fraction(1, 1)
    for j in range(k):
        val *= Fraction(num - 2 * j, 2)
    val /= math.factorial(k)
    return val


def fmt_frac_tex(f: Fraction) -> str:
    if f.denominator == 1:
        return str(f.numerator)
    if f.numerator < 0:
        return f"-\\frac{{{-f.numerator}}}{{{f.denominator}}}"
    return f"\\frac{{{f.numerator}}}{{{f.denominator}}}"


# =============================================================================
# p.23 (p4-dice): 2–5 颗六面骰 100% 全点数分布 + 五大常见硬币凑钱表
# =============================================================================

def _compute_and_verify_dice() -> dict[int, dict[int, int]]:
    dists: dict[int, dict[int, int]] = {}
    for k in (2, 3, 4, 5):
        # 1) DP 计算
        dp: dict[int, int] = {0: 1}
        for _ in range(k):
            nxt: dict[int, int] = {}
            for s, cnt in dp.items():
                for face in range(1, 7):
                    nxt[s + face] = nxt.get(s + face, 0) + cnt
            dp = nxt

        # 2) 暴力笛卡尔积交叉验证
        brute = Counter(sum(t) for t in itertools.product(range(1, 7), repeat=k))
        assert dp == dict(brute), f"Dice DP != brute for k={k}"
        assert sum(dp.values()) == 6 ** k

        # 3) 容斥闭式验证
        for s in range(k, 6 * k + 1):
            pie = 0
            for j in range((s - k) // 6 + 1):
                pie += ((-1) ** j) * math.comb(k, j) * math.comb(s - 6 * j - 1, k - 1)
            assert pie == dp[s], f"Dice PIE mismatch k={k}, s={s}: {pie} != {dp[s]}"
            assert dp[s] == dp[7 * k - s], f"Dice symmetry fail k={k}, s={s}"

        dists[k] = dp

    assert dists[4][15] == 140
    assert dists[4][14] == 146
    assert dists[5][17] == 780 and dists[5][18] == 780
    return dists


def _compute_and_verify_coins() -> tuple[list[tuple[str, tuple[int, ...]]], dict[tuple[int, ...], list[int]]]:
    coin_sets: list[tuple[str, tuple[int, ...]]] = [
        ("{1,2,4,8,16}", (1, 2, 4, 8, 16)),
        ("{1,2,3}", (1, 2, 3)),
        ("{1,2,5}", (1, 2, 5)),
        ("{1,2,5,10}", (1, 2, 5, 10)),
        ("{1,3,5}", (1, 3, 5)),
    ]
    max_n = 30
    results: dict[tuple[int, ...], list[int]] = {}
    for _, coins in coin_sets:
        # 1) 完全背包 DP
        dp = [0] * (max_n + 1)
        dp[0] = 1
        for c in coins:
            for s in range(c, max_n + 1):
                dp[s] += dp[s - c]

        # 2) 独立 OGF 多项式连乘交叉验证
        poly = [0] * (max_n + 1)
        poly[0] = 1
        for c in coins:
            nxt = [0] * (max_n + 1)
            for deg, coef in enumerate(poly):
                if coef == 0:
                    continue
                for m in range(0, max_n - deg + 1, c):
                    nxt[deg + m] += coef
            poly = nxt
        assert dp == poly, f"Coin DP != OGF poly for {coins}"
        results[coins] = dp

    # 验证 PPT 2 例 2（限用 1 枚的 0-1 型二进制硬币）
    poly_01 = [0] * 32
    poly_01[0] = 1
    for c in (1, 2, 4, 8, 16):
        nxt = poly_01[:]
        for s in range(32 - c):
            nxt[s + c] += poly_01[s]
        poly_01 = nxt
    assert all(v == 1 for v in poly_01), "PPT2 例2 0-1 二进制硬币必须全为 1"
    return coin_sets, results


def build_p23_dice_coins() -> dict[str, Any]:
    dists = _compute_and_verify_dice()
    coin_sets, coin_dp = _compute_and_verify_coins()

    # 上半部：2–5 颗骰子 S=2..30 左右分栏（左 2..16 共 15 行；右 17..30 共 14 行 + 样本空间/对称轴汇总行）
    dice_rows_html = []
    for i in range(15):
        s_left = 2 + i
        s_right = 17 + i

        def _dcell(k: int, s: int) -> str:
            val = dists[k].get(s)
            if val is None:
                return '<td style="color:#cbd5e1;">—</td>'
            if k == 4 and s == 15:
                return (
                    '<td style="background:#ffe4e6 !important;color:#be123c;'
                    'font-weight:900;border:1pt solid #be123c;">140 ★</td>'
                )
            if (k == 2 and s == 7) or (k == 3 and s in (10, 11)) or (k == 4 and s == 14) or (k == 5 and s in (17, 18)):
                return f'<td class="num-hi">{fmt_int(val)}</td>'
            return f"<td>{fmt_int(val)}</td>"

        left_cells = f'<td class="row-head">{s_left}</td>' + "".join(_dcell(k, s_left) for k in (2, 3, 4, 5))
        if s_right <= 30:
            right_cells = (
                f'<td class="row-head" style="border-left:1.5pt solid var(--accent);">{s_right}</td>'
                + "".join(_dcell(k, s_right) for k in (2, 3, 4, 5))
            )
        else:
            right_cells = (
                '<td class="row-head" style="border-left:1.5pt solid var(--accent);background:var(--accent-soft);">总计</td>'
                '<td style="background:var(--accent-soft);font-weight:800;">36</td>'
                '<td style="background:var(--accent-soft);font-weight:800;">216</td>'
                '<td style="background:var(--accent-soft);font-weight:800;">1,296</td>'
                '<td style="background:var(--accent-soft);font-weight:800;">7,776</td>'
            )
        tr_cls = ' class="zebra-group"' if i in (5, 10) else ""
        dice_rows_html.append(f"<tr{tr_cls}>{left_cells}{right_cells}</tr>")

    # 下半部：五大硬币 n=1..30 左右分栏（左 1..15，右 16..30）
    coin_rows_html = []
    hi_cls = ' class="num-hi"'
    for i in range(15):
        n_l = 1 + i
        n_r = 16 + i
        l_cells = f'<td class="row-head">{n_l}</td>' + "".join(
            f'<td{hi_cls if idx == 0 else ""}>{fmt_int(coin_dp[coins][n_l])}</td>'
            for idx, (_, coins) in enumerate(coin_sets)
        )
        r_cells = (
            f'<td class="row-head" style="border-left:1.5pt solid var(--accent);">{n_r}</td>'
            + "".join(
                f'<td{hi_cls if idx == 0 else ""}>{fmt_int(coin_dp[coins][n_r])}</td>'
                for idx, (_, coins) in enumerate(coin_sets)
            )
        )
        tr_cls = ' class="zebra-group"' if i in (5, 10) else ""
        coin_rows_html.append(f"<tr{tr_cls}>{l_cells}{r_cells}</tr>")

    coin_headers = "".join(f"<th>{label}</th>" for label, _ in coin_sets)

    body_html = f"""
<div class="panel">
  <div class="panel-head">
    <span class="panel-title">一、2–5 颗六面骰 100% 全点数分布（粗体峰值 · 红框 PPT 2 例 1）</span>
    <span class="panel-note">对称律 $N(k,S)=N(k,7k-S)$ · $6^k$ 暴力验算 ✓</span>
  </div>
  <div class="panel-body" style="padding:1.4mm 1.8mm;">
    <table class="data-tbl" style="font-size:8pt;line-height:1.3;">
      <thead>
        <tr>
          <th style="width:6.5%;">和 $S$</th>
          <th style="width:10%;">2 骰 ($6^2$)</th>
          <th style="width:10.5%;">3 骰 ($6^3$)</th>
          <th style="width:11.5%;">4 骰 ($6^4$)</th>
          <th style="width:11.5%;">5 骰 ($6^5$)</th>
          <th style="width:6.5%;border-left:1.5pt solid var(--accent);">和 $S$</th>
          <th style="width:10%;">2 骰 ($6^2$)</th>
          <th style="width:10.5%;">3 骰 ($6^3$)</th>
          <th style="width:11.5%;">4 骰 ($6^4$)</th>
          <th style="width:11.5%;">5 骰 ($6^5$)</th>
        </tr>
      </thead>
      <tbody>
        {"".join(dice_rows_html)}
      </tbody>
    </table>
    <div class="callout" style="margin-top:1.5mm;padding:1.3mm 2mm;font-size:7.8pt;">
      <strong>$k$ 骰总和 OGF 与容斥展开口诀：</strong>
      $N(k,S)=[x^S](x+x^2+\cdots+x^6)^k=[x^{{S-k}}]\\left(\\dfrac{{1-x^6}}{{1-x}}\\right)^k=\\sum\\limits_{{j=0}}^{{\\lfloor(S-k)/6\\rfloor}}(-1)^j\\binom{{k}}{{j}}\\binom{{S-6j-1}}{{k-1}}$。
      <strong>4 骰逐项展开：</strong>$N(4,S)=\\binom{{S-1}}{{3}}-4\\binom{{S-7}}{{3}}+6\\binom{{S-13}}{{3}}-4\\binom{{S-19}}{{3}}$（负上标项取 0）。
      <span style="color:#be123c;font-weight:800;">★ PPT 2 例 1（$k=4,S=15$）：</span>$\\binom{{14}}{{3}}-4\\binom{{8}}{{3}}+6\\binom{{2}}{{3}}=364-4\\times 56+0=\\mathbf{{140}}$！对称轴：$2$骰 $7$、$3$骰 $10.5$、$4$骰 $14$、$5$骰 $17.5$。
    </div>
  </div>
</div>

<div class="panel">
  <div class="panel-head">
    <span class="panel-title">二、五大常见硬币凑 $n=1\\text{{–}}30$ 分方案数表（无限枚 $[x^n]\\prod (1-x^{{c_i}})^{{-1}}$）</span>
    <span class="panel-note">DP 与 OGF 连乘双重校验 ✓</span>
  </div>
  <div class="panel-body" style="padding:1.4mm 1.8mm;">
    <table class="data-tbl" style="font-size:8pt;line-height:1.3;">
      <thead>
        <tr>
          <th style="width:5.5%;">$n$</th>
          {coin_headers}
          <th style="width:5.5%;border-left:1.5pt solid var(--accent);">$n$</th>
          {coin_headers}
        </tr>
      </thead>
      <tbody>
        {"".join(coin_rows_html)}
      </tbody>
    </table>
    <div class="callout gold" style="margin-top:1.5mm;padding:1.3mm 2mm;font-size:7.8pt;">
      <strong>★ PPT 2 例 2（二进制硬币 0-1 型 vs 无限枚辨析）：</strong>
      ① 上表首列为<strong>每种面额无限枚</strong>的二进制分拆数 $b(n)=[x^n]\\prod\\limits_{{j=0}}^{{4}}\\dfrac{{1}}{{1-x^{{2^j}}}}=[x^n]\\dfrac{{1}}{{(1-x)(1-x^2)(1-x^4)(1-x^8)(1-x^{{16}})}}$；
      ② <strong>若每种硬币限用至多 1 枚（PPT 2 例 2 原题）</strong>，则 OGF 为 $\\prod\\limits_{{j=0}}^{{p}}(1+x^{{2^j}})=(1+x)(1+x^2)(1+x^4)\\cdots(1+x^{{2^p}})=\\dfrac{{1-x^{{2^{{p+1}}}}}}{{1-x}}=1+x+x^2+\\cdots+x^{{2^{{p+1}}-1}}$，故一切 $0\\le n\\le 2^{{p+1}}-1$ 方案数<strong>恒为 $1$</strong>（二进制唯一表示）！
    </div>
  </div>
</div>
"""
    return {
        "page_num": 23,
        "id": "p4-dice",
        "part": "part-4",
        "title": "2–5 颗六面骰全分布 + 五大硬币表",
        "toc_title": "2–5 颗六面骰全分布 + 五大硬币凑钱表",
        "toc_short": "6^k全点数(标红4骰15=140) · 5组硬币 n=1..30",
        "subtitle": "4 骰和 15 = 140（PPT 2 例 1）· 二进制硬币（例 2）",
        "body_html": body_html,
    }


# =============================================================================
# p.24 (p4-bounded-ogf): 有界不定方程解数矩阵 + 25 组高频母函数双向字典
# =============================================================================

def _compute_and_verify_bounded() -> list[tuple[int, int, list[int]]]:
    rows: list[tuple[int, int, list[int]]] = []
    for k in (3, 4):
        for b in (2, 3, 4, 5):
            max_s = k * b
            # 1) PIE 闭式计算
            vals = []
            for n in range(max_s + 1):
                tot = 0
                for j in range(n // (b + 1) + 1):
                    tot += ((-1) ** j) * math.comb(k, j) * math.comb(n - j * (b + 1) + k - 1, k - 1)
                vals.append(tot)
            # 2) 暴力笛卡尔积校验
            brute = Counter(sum(t) for t in itertools.product(range(b + 1), repeat=k))
            for n in range(max_s + 1):
                assert vals[n] == brute[n], f"Bounded fail k={k},b={b},n={n}"
            assert sum(vals) == (b + 1) ** k
            rows.append((k, b, vals))
    return rows


def build_p24_bounded_ogf() -> dict[str, Any]:
    bounded = _compute_and_verify_bounded()

    # 上半部：n = 0..20（共 21 列）+ 参数列 + 对称轴列
    n_headers = "".join(f"<th>{n}</th>" for n in range(21))
    b_rows = []
    for idx, (k, b, vals) in enumerate(bounded):
        axis = k * b / 2
        axis_str = f"{int(axis)}" if axis.is_integer() else f"{axis:.1f}"
        cells = []
        for n in range(21):
            if n < len(vals):
                is_peak = (abs(n - axis) <= 0.5)
                cls = ' class="num-hi"' if is_peak else ""
                cells.append(f"<td{cls}>{vals[n]}</td>")
            else:
                cells.append('<td style="color:#cbd5e1;">·</td>')
        tr_cls = ' class="zebra-group"' if idx == 4 else ""
        b_rows.append(
            f"<tr{tr_cls}>"
            f'<td class="row-head">$k={k},\\,b={b}$</td>'
            f'<td style="background:var(--accent-tint);font-weight:700;">{axis_str}</td>'
            f'{"".join(cells)}'
            f"</tr>"
        )

    # 下半部：25 组高频母函数双向字典（左 13 条，右 12 条）
    ogf_left = [
        ("1", r"$\frac{1}{1-x}$", r"$1+x+x^2+x^3+\cdots$", r"$a_n=1$"),
        ("2", r"$\frac{1}{1+x}$", r"$1-x+x^2-x^3+\cdots$", r"$a_n=(-1)^n$"),
        ("3", r"$\frac{1}{1-ax}$", r"$1+ax+a^2x^2+a^3x^3+\cdots$", r"$a_n=a^n$"),
        ("4", r"$\frac{1}{1-x^m}$", r"$1+x^m+x^{2m}+x^{3m}+\cdots$", r"$a_n=[m\mid n]$"),
        ("5", r"$\frac{1-x^{m+1}}{1-x}$", r"$1+x+x^2+\cdots+x^m$", r"$a_n=1\;(0\le n\le m)$"),
        ("6", r"$\frac{1}{(1-x)^2}$", r"$1+2x+3x^2+4x^3+\cdots$", r"$a_n=n+1$"),
        ("7", r"$\frac{x}{(1-x)^2}$", r"$x+2x^2+3x^3+4x^4+\cdots$", r"$a_n=n$"),
        ("8", r"$\frac{x(1+x)}{(1-x)^3}$", r"$x+4x^2+9x^3+16x^4+\cdots$", r"$a_n=n^2$"),
        ("9", r"$\frac{1}{(1-x)^k}$", r"$1+kx+\binom{k+1}{2}x^2+\cdots$", r"$a_n=\binom{n+k-1}{k-1}$"),
        ("10", r"$\frac{1}{(1-ax)^k}$", r"$1+kax+\binom{k+1}{2}a^2x^2+\cdots$", r"$a_n=\binom{n+k-1}{k-1}a^n$"),
        ("11", r"$\frac{1}{(1-x)(1-ax)}$", r"$1+(1+a)x+(1+a+a^2)x^2+\cdots$", r"$a_n=\frac{a^{n+1}-1}{a-1}$"),
        ("12", r"$\frac{A(x)}{1-x}$", r"$a_0+(a_0+a_1)x+\cdots$", r"$S_n=\sum_{j=0}^n a_j$（前缀和）"),
        ("13", r"$\frac{1}{1-x^2}$", r"$1+x^2+x^4+x^6+\cdots$", r"$a_{2k}=1,\;a_{2k+1}=0$"),
    ]
    ogf_right = [
        ("14", r"$\frac{x}{1-x^2}$", r"$x+x^3+x^5+x^7+\cdots$", r"$a_{2k+1}=1,\;a_{2k}=0$"),
        ("15", r"$\frac{x}{1-x-x^2}$", r"$x+x^2+2x^3+3x^4+5x^5+\cdots$", r"$a_n=F_n$（Fibonacci）"),
        ("16", r"$\frac{2-x}{1-x-x^2}$", r"$2+x+3x^2+4x^3+7x^4+\cdots$", r"$a_n=L_n$（Lucas）"),
        ("17", r"$\frac{1-\sqrt{1-4x}}{2x}$", r"$1+x+2x^2+5x^3+14x^4+\cdots$", r"$a_n=C_n=\frac{1}{n+1}\binom{2n}{n}$"),
        ("18", r"$\frac{1}{\sqrt{1-4x}}$", r"$1+2x+6x^2+20x^3+70x^4+\cdots$", r"$a_n=\binom{2n}{n}$"),
        ("19", r"$(1+x)^{1/2}$", r"$1+\frac{1}{2}x-\frac{1}{8}x^2+\frac{1}{16}x^3-\cdots$", r"$\binom{1/2}{n}=\frac{(-1)^{n-1}(2n-3)!!}{2^n n!}$"),
        ("20", r"$(1-x)^{-1/2}$", r"$1+\frac{1}{2}x+\frac{3}{8}x^2+\frac{5}{16}x^3+\cdots$", r"$(-1)^n\binom{-1/2}{n}=\frac{1}{4^n}\binom{2n}{n}$"),
        ("21", r"$-\ln(1-x)$", r"$x+\frac{x^2}{2}+\frac{x^3}{3}+\frac{x^4}{4}+\cdots$", r"$a_n=\frac{1}{n}\;(n\ge 1)$"),
        ("22", r"$e^{ax}$ (EGF)", r"$1+ax+\frac{a^2x^2}{2!}+\frac{a^3x^3}{3!}+\cdots$", r"$[x^n/n!]=a^n$（$a=1$ 得 $1$）"),
        ("23", r"$\cosh x$ (EGF)", r"$1+\frac{x^2}{2!}+\frac{x^4}{4!}+\cdots$", r"偶次允许：$a_{2k}=1$"),
        ("24", r"$\sinh x$ (EGF)", r"$x+\frac{x^3}{3!}+\frac{x^5}{5!}+\cdots$", r"奇次允许：$a_{2k+1}=1$"),
        ("25", r"$\frac{e^{-x}}{1-x}$ (EGF)", r"$1+0x+\frac{x^2}{2!}+\frac{2x^3}{3!}+\frac{9x^4}{4!}+\cdots$", r"$a_n=D_n$（错排数）"),
    ]
    assert len(ogf_left) + len(ogf_right) == 25

    def _render_dict_tbl(items: list[tuple[str, str, str, str]]) -> str:
        trs = []
        for idx_s, fx, exp, an in items:
            trs.append(
                f'<tr><td class="row-head" style="width:6%;">{idx_s}</td>'
                f'<td style="width:27%;">{fx}</td>'
                f'<td class="left" style="width:35%;">{exp}</td>'
                f'<td class="left" style="width:32%;">{an}</td></tr>'
            )
        return (
            '<table class="data-tbl sm" style="font-size:7.1pt;line-height:1.34;">'
            '<thead><tr><th>#</th><th>封闭形式 $F(x)$</th><th class="left">级数前项展开</th><th class="left">通项 $a_n$</th></tr></thead>'
            f'<tbody>{"".join(trs)}</tbody></table>'
        )

    body_html = f"""
<div class="panel">
  <div class="panel-head">
    <span class="panel-title">一、有界不定方程 $x_1+\\cdots+x_k=n\\;(0\\le x_i\\le b)$ 精确解数矩阵（$k=3,4;\\;b=2..5$）</span>
    <span class="panel-note">粗体为对称轴 $kb/2$ · 暴力验算 ✓</span>
  </div>
  <div class="panel-body" style="padding:1.3mm 1.6mm;">
    <table class="data-tbl sm" style="font-size:7pt;line-height:1.28;">
      <thead>
        <tr>
          <th style="width:11%;padding:0.7mm 0.5mm;">参数</th>
          <th style="width:4.5%;padding:0.7mm 0.4mm;">轴</th>
          {n_headers}
        </tr>
      </thead>
      <tbody>
        {"".join(b_rows)}
      </tbody>
    </table>
    <div class="formula-strip" style="margin-top:1.4mm;padding:1.2mm 1.8mm;font-size:7.6pt;">
      <strong>有界 OGF 容斥通式（标准 + 逐项展开）：</strong>
      $[x^n]\\left(\\dfrac{{1-x^{{b+1}}}}{{1-x}}\\right)^k
      =\\sum\\limits_{{j=0}}^{{\\lfloor n/(b+1)\\rfloor}}(-1)^j\\binom{{k}}{{j}}\\binom{{n-j(b+1)+k-1}}{{k-1}}
      =\\binom{{n+k-1}}{{k-1}}-\\binom{{k}}{{1}}\\binom{{n-b+k-2}}{{k-1}}+\\binom{{k}}{{2}}\\binom{{n-2b+k-3}}{{k-1}}-\\cdots$。
      （若下界为 $x_i\\ge c_i$，先换元 $y_i=x_i-c_i\\ge 0$ 得 $n'=n-\\sum c_i$、上界 $b'_i=b_i-c_i$ 再直接查表！）
    </div>
  </div>
</div>

<div class="panel">
  <div class="panel-head">
    <span class="panel-title">二、25 组高频母函数双向字典（OGF 封闭式 $\\leftrightarrow$ 展开 $\\leftrightarrow$ 通项 $a_n$）</span>
    <span class="panel-note">含对称筛、Catalan、广义二项式、错排 EGF</span>
  </div>
  <div class="panel-body" style="padding:1.4mm 1.6mm;">
    <div class="grid-2" style="gap:1.8mm;">
      <div>{_render_dict_tbl(ogf_left)}</div>
      <div>
        {_render_dict_tbl(ogf_right)}
        <div class="callout gold" style="margin-top:1.6mm;padding:1.2mm 1.6mm;font-size:7.4pt;">
          <strong>EGF 换算铁律：</strong>$A(x)=\\sum_{{n\\ge 0}} a_n\\dfrac{{x^n}}{{n!}}$ 乘积对应<strong>带标号</strong>分配 $\\binom{{n}}{{k}}a_k b_{{n-k}}$；取偶项用 $\\frac{{A(x)+A(-x)}}{{2}}$，取奇项用 $\\frac{{A(x)-A(-x)}}{{2}}$。
        </div>
      </div>
    </div>
  </div>
</div>
"""
    return {
        "page_num": 24,
        "id": "p4-bounded-ogf",
        "part": "part-4",
        "title": "有界不定方程矩阵 + 25 组母函数字典",
        "toc_title": "有界不定方程矩阵 + 25 组高频母函数字典",
        "toc_short": "k=3,4; b=2..5 全表 · OGF/广义二项式/EGF 25条",
        "subtitle": "OGF 容斥 · 负二项 / Catalan / 广义二项式 / EGF",
        "body_html": body_html,
    }


# =============================================================================
# p.25 (p4-recur): 漂亮整数根 (r1,r2) 盖住法速查 + 重根与非齐次共振翻倍
# =============================================================================

def _verify_recurrence_tables() -> tuple[list[tuple[int, int, int, int]], list[tuple[int, int, int]]]:
    roots_pool = [-2, -1, 1, 2, 3, 4]
    distinct_pairs: list[tuple[int, int, int, int]] = []
    for i in range(len(roots_pool)):
        for j in range(i + 1, len(roots_pool)):
            r1, r2 = roots_pool[i], roots_pool[j]
            c1 = r1 + r2
            c2 = -r1 * r2
            # 用具体初值 (a0=1, a1=2) 验证盖住法与递推完全一致
            a0, a1 = 1, 2
            p = a0
            q = a1 - c1 * a0
            A = Fraction(p * r1 + q, r1 - r2)
            B = Fraction(p * r2 + q, r2 - r1)
            seq = [a0, a1]
            for n in range(2, 8):
                seq.append(c1 * seq[-1] + c2 * seq[-2])
            for n, val in enumerate(seq):
                closed = A * (r1 ** n) + B * (r2 ** n)
                assert closed == val, f"Distinct root mismatch ({r1},{r2}) n={n}"
            distinct_pairs.append((r1, r2, c1, c2))
    assert len(distinct_pairs) == 15

    repeated_list: list[tuple[int, int, int]] = []
    for r in roots_pool:
        c1 = 2 * r
        c2 = -(r * r)
        a0, a1 = 1, 3
        p = a0
        q = a1 - c1 * a0
        seq = [a0, a1]
        for n in range(2, 8):
            seq.append(c1 * seq[-1] + c2 * seq[-2])
        for n, val in enumerate(seq):
            closed = (Fraction(p) + (Fraction(p) + Fraction(q, r)) * n) * (r ** n)
            assert closed == val, f"Repeated root mismatch r={r}, n={n}"
        repeated_list.append((r, c1, c2))
    assert len(repeated_list) == 6

    # 验证 3 个非齐次小例
    # 例1: a_n - 2 a_{n-1} = 3^n, a_0 = 1 => a_n = 3^{n+1} - 2^{n+1}
    e1 = [1]
    for n in range(1, 8):
        e1.append(2 * e1[-1] + 3 ** n)
    for n, v in enumerate(e1):
        assert v == 3 ** (n + 1) - 2 ** (n + 1)

    # 例2: a_n - 2 a_{n-1} = 2^n, a_0 = 1 => a_n = (n+1) 2^n
    e2 = [1]
    for n in range(1, 8):
        e2.append(2 * e2[-1] + 2 ** n)
    for n, v in enumerate(e2):
        assert v == (n + 1) * (2 ** n)

    # 例3: a_n - 4 a_{n-1} + 4 a_{n-2} = 2^n, a_0 = 0, a_1 = 2 => a_n = n(n+1)/2 * 2^n
    e3 = [0, 2]
    for n in range(2, 8):
        e3.append(4 * e3[-1] - 4 * e3[-2] + 2 ** n)
    for n, v in enumerate(e3):
        assert v == (n * (n + 1) // 2) * (2 ** n)

    return distinct_pairs, repeated_list


def _fmt_factor(r: int) -> str:
    if r == 1:
        return "(1-x)"
    if r == -1:
        return "(1+x)"
    if r > 0:
        return f"(1-{r}x)"
    return f"(1+{-r}x)"


def _fmt_ogf_denom(c1: int, c2: int) -> str:
    # 1 - c1 x - c2 x^2
    s = "1"
    if c1 != 0:
        sign = "-" if c1 > 0 else "+"
        mag = abs(c1)
        s += f"{sign}{'' if mag == 1 else mag}x"
    if c2 != 0:
        sign = "-" if c2 > 0 else "+"
        mag = abs(c2)
        s += f"{sign}{'' if mag == 1 else mag}x^2"
    return s


def build_p25_recur() -> dict[str, Any]:
    distinct_pairs, repeated_list = _verify_recurrence_tables()

    def _fmt_lin(coef: int) -> str:
        if coef == 1:
            return "p+q"
        if coef == -1:
            return "-p+q"
        return f"{coef}p+q"

    dist_rows = []
    for idx, (r1, r2, c1, c2) in enumerate(distinct_pairs):
        denom = _fmt_ogf_denom(c1, c2)
        fac = f"{_fmt_factor(r1)}{_fmt_factor(r2)}"
        diff = r2 - r1
        num_a = _fmt_lin(r1)
        num_b = _fmt_lin(r2)
        if diff == 1:
            a_str = f"-({num_a})"
            b_str = num_b
        else:
            a_str = f"\\frac{{-({num_a})}}{{{diff}}}"
            b_str = f"\\frac{{{num_b}}}{{{diff}}}"
        ab_txt = f"$A={a_str}$, $B={b_str}$"
        tr_cls = ' class="zebra-group"' if idx in (5, 10) else ""
        dist_rows.append(
            f"<tr{tr_cls}>"
            f'<td class="row-head">$({r1},{r2})$</td>'
            f"<td>$({c1},{c2})$</td>"
            f"<td>${denom}={fac}$</td>"
            f'<td class="left">{ab_txt}</td>'
            f"</tr>"
        )

    rep_rows = []
    for r, c1, c2 in repeated_list:
        denom = _fmt_ogf_denom(c1, c2)
        fac = f"{_fmt_factor(r)}^2"
        rep_rows.append(
            f"<tr>"
            f'<td class="row-head">$r={r}$</td>'
            f"<td>$({c1},{c2})$</td>"
            f"<td>${denom}={fac}$</td>"
            f"</tr>"
        )

    nonhom_rows = [
        ("1", "常数 $d$", "$r=1$ 非特征根（$s=0$）", "$a_n^* = A$", "代入直接解 $A=\\frac{d}{1-c_1-c_2}$"),
        ("2", "常数 $d$", "$r=1$ 为单根（$s=1$，共振）", "$a_n^* = A n$", "原常数为齐次解，必须乘 $n$！"),
        ("3", "常数 $d$", "$r=1$ 为二重根（$s=2$，重共振）", "$a_n^* = A n^2$", "如 $a_n-2a_{n-1}+a_{n-2}=d$"),
        ("4", "一次 $d_1 n + d_0$", "$r=1$ 非特征根（$s=0$）", "$a_n^* = A n + B$", "注意即使 $d_0=0$ 也必留 $+B$！"),
        ("5", "一次 $d_1 n + d_0$", "$r=1$ 为单根（$s=1$，共振）", "$a_n^* = n(A n + B)$", "整体乘 $n$：$An^2+Bn$"),
        ("6", "二次 $d_2 n^2+d_1 n+d_0$", "$r=1$ 为 $s$ 重根（$s\\in\\{0,1,2\\}$）", "$a_n^* = n^s(A n^2+B n+C)$", "缺项也须保留完整二次式"),
        ("7", "指数 $d\\cdot c^n$", "$c$ 非特征根（$s=0$）", "$a_n^* = A\\cdot c^n$", "代入消 $c^{n-2}$ 即得线性方程"),
        ("8", "指数 $d\\cdot c^n$", "$c$ 为单特征根（$s=1$，共振）", "$a_n^* = A\\cdot n c^n$", "单根共振必翻倍乘 $n$！"),
        ("9", "指数 $d\\cdot c^n$", "$c$ 为二重特征根（$s=2$，重共振）", "$a_n^* = A\\cdot n^2 c^n$", "二重根共振必乘 $n^2$！"),
        ("10", "混项 $P_k(n)\\,c^n$", "$c$ 为 $s$ 重特征根（$s\\in\\{0,1,2\\}$）", "$a_n^* = n^s Q_k(n)\\,c^n$", "$Q_k(n)=A_k n^k+\\cdots+A_0$"),
    ]
    nh_html = "".join(
        f'<tr><td class="row-head">{idx}</td><td class="left">{rhs}</td>'
        f'<td class="left">{cond}</td><td class="num-hi">{tpl}</td><td class="left">{tip}</td></tr>'
        for idx, rhs, cond, tpl, tip in nonhom_rows
    )

    body_html = f"""
<div class="panel">
  <div class="panel-head">
    <span class="panel-title">一、二阶齐次线性递推 $a_n=c_1 a_{{n-1}}+c_2 a_{{n-2}}$ 漂亮整数根速查与一步“盖住法”</span>
    <span class="panel-note">15 组异根 + 6 组重根全验算 ✓</span>
  </div>
  <div class="panel-body" style="padding:1.3mm 1.6mm;">
    <div class="grid-2-wideleft" style="gap:1.8mm;">
      <div>
        <table class="data-tbl sm" style="font-size:7pt;line-height:1.28;">
          <thead>
            <tr>
              <th style="width:15%;">根 $(r_1,r_2)$</th>
              <th style="width:14%;">$(c_1,c_2)$</th>
              <th style="width:36%;">OGF 分母因式分解</th>
              <th class="left" style="width:35%;">盖住法系数 $A, B$</th>
            </tr>
          </thead>
          <tbody>{"".join(dist_rows)}</tbody>
        </table>
      </div>
      <div style="display:flex;flex-direction:column;gap:1.8mm;">
        <table class="data-tbl sm" style="font-size:7.1pt;line-height:1.3;">
          <thead>
            <tr>
              <th style="width:20%;">重根 $r$</th>
              <th style="width:24%;">$(c_1,c_2)$</th>
              <th style="width:56%;">重根分母 $(1-rx)^2$</th>
            </tr>
          </thead>
          <tbody>{"".join(rep_rows)}</tbody>
        </table>
        <div class="callout" style="padding:1.3mm 1.7mm;font-size:7.4pt;line-height:1.38;">
          <strong>★ 一步“盖住法”（异根 $r_1\\ne r_2$）：</strong><br>
          由初值 $(a_0,a_1)$ 得分子 $p=a_0,\\; q=a_1-c_1 a_0$：<br>
          $\\dfrac{{p+qx}}{{(1-r_1 x)(1-r_2 x)}}=\\dfrac{{A}}{{1-r_1 x}}+\\dfrac{{B}}{{1-r_2 x}}$，<br>
          <strong>直接代公式：</strong>$A=\\dfrac{{p r_1+q}}{{r_1-r_2}},\\; B=\\dfrac{{p r_2+q}}{{r_2-r_1}}$，$a_n=A r_1^n+B r_2^n$。<br>
          <strong>范例：</strong>$a_n=5a_{{n-1}}-6a_{{n-2}},\\;a_0=1,a_1=4 \\Rightarrow r=(2,3),\\;p=1,q=-1 \\Rightarrow A=-1,\\;B=2 \\Rightarrow a_n=2\\cdot 3^n-2^n$。
        </div>
        <div class="callout gold" style="padding:1.3mm 1.7mm;font-size:7.4pt;line-height:1.38;">
          <strong>★ 重根 $r_1=r_2=r$ 一步闭式（免解方程）：</strong><br>
          $\\dfrac{{p+qx}}{{(1-rx)^2}}=\\dfrac{{-q/r}}{{1-rx}}+\\dfrac{{p+q/r}}{{(1-rx)^2}}$，直接出通项：<br>
          $a_n=\\bigl(a_0+(\\tfrac{{a_1}}{{r}}-a_0)\\,n\\bigr)\\,r^n$（$n=0\\to a_0,\\;n=1\\to a_1$ 秒验！）。
        </div>
      </div>
    </div>
  </div>
</div>

<div class="panel">
  <div class="panel-head">
    <span class="panel-title">二、非齐次线性递推特解试探与“共振翻倍”速查表（$a_n - c_1 a_{{n-1}} - c_2 a_{{n-2}} = f(n)$）</span>
    <span class="panel-note">通解 $a_n = a_n^{{(h)}} + a_n^*$ · 定常数须用全解！</span>
  </div>
  <div class="panel-body" style="padding:1.3mm 1.6mm;">
    <table class="data-tbl" style="font-size:7.6pt;line-height:1.3;">
      <thead>
        <tr>
          <th style="width:4%;">#</th>
          <th class="left" style="width:20%;">右端项 $f(n)$</th>
          <th class="left" style="width:26%;">与特征根重合度（重数 $s$）</th>
          <th style="width:23%;">特解试探模板 $a_n^*$</th>
          <th class="left" style="width:27%;">避坑提醒</th>
        </tr>
      </thead>
      <tbody>{nh_html}</tbody>
    </table>
    <div class="grid-3" style="margin-top:1.6mm;gap:1.8mm;">
      <div class="callout" style="padding:1.2mm 1.6mm;font-size:7.4pt;line-height:1.36;">
        <strong>例 1（无共振指数）：</strong>$a_n-2a_{{n-1}}=3^n,\\;a_0=1$<br>
        根 $r=2\\ne 3$，设 $a_n^*=A\\cdot 3^n$ 代入得 $A\\cdot 3^n-2A\\cdot 3^{{n-1}}=3^n\\Rightarrow A=3$。全解 $C\\cdot 2^n+3^{{n+1}}$，由 $a_0=1\\Rightarrow C=-2$，$a_n=3^{{n+1}}-2^{{n+1}}$（$1,5,19,\\dots$）。
      </div>
      <div class="callout warn" style="padding:1.2mm 1.6mm;font-size:7.4pt;line-height:1.36;">
        <strong>例 2（单根共振×$n$）：</strong>$a_n-2a_{{n-1}}=2^n,\\;a_0=1$<br>
        根 $r=2=c$（$s=1$），设 $a_n^*=A n 2^n$ 代入：$A n 2^n - 2A(n-1)2^{{n-1}}=A\\cdot 2^n=2^n\\Rightarrow A=1$。全解 $(C+n)2^n$，由 $a_0=1\\Rightarrow C=1$，$a_n=(n+1)2^n$（$1,4,12,\\dots$）。
      </div>
      <div class="callout gold" style="padding:1.2mm 1.6mm;font-size:7.4pt;line-height:1.36;">
        <strong>例 3（二重根共振×$n^2$）：</strong>$a_n-4a_{{n-1}}+4a_{{n-2}}=2^n,\\;a_0=0,a_1=2$<br>
        $r=2$ 二重（$s=2$），设 $a_n^*=A n^2 2^n$ 代入得 $2A\\cdot 2^n=2^n\\Rightarrow A=\\frac{{1}}{{2}}$。全解 $(c_1+c_2 n+\\frac{{1}}{{2}}n^2)2^n$，定值 $c_1=0,c_2=\\frac{{1}}{{2}}\\Rightarrow a_n=\\frac{{n(n+1)}}{{2}}2^n$（$0,2,12,48,\\dots$）。
      </div>
    </div>
  </div>
</div>
"""
    return {
        "page_num": 25,
        "id": "p4-recur",
        "part": "part-4",
        "title": "整数根盖住法 + 重根与非齐次共振",
        "toc_title": "漂亮整数根盖住法 + 非齐次特解与共振翻倍",
        "toc_short": "15异根+6重根 · 10类共振特解模板与3验证例",
        "subtitle": "一步部分分式盖住法 · 重根闭式 · 10 类共振模板",
        "body_html": body_html,
    }


# =============================================================================
# p.26 (p4-digit-fib): 数字 5/0 全进制偶奇总表 + Fib/Lucas/Hanoi + 生日悖论
# =============================================================================

def _pow0(base: int, exp: int) -> int:
    return 1 if exp == 0 else base ** exp


def _verify_digit_parity_and_fib() -> tuple[dict[tuple[int, str], list[int]], list[int], list[int], list[tuple[int, float, float]]]:
    bases = [2, 3, 4, 5, 8, 10]
    table_vals: dict[tuple[int, str], list[int]] = {}

    for b in bases:
        # 1) 允许前导 0 串（任意单数字偶/奇）
        e_str = [(b ** n + _pow0(b - 2, n)) // 2 for n in range(1, 7)]
        o_str = [(b ** n - _pow0(b - 2, n)) // 2 for n in range(1, 7)]
        # 2) 正整数（无前导 0），非零数字（如 5，或 b=2 时 1）
        e_nz = [((b - 1) * (b ** (n - 1)) + (b - 3) * _pow0(b - 2, n - 1)) // 2 for n in range(1, 7)]
        o_nz = [((b - 1) * (b ** (n - 1)) - (b - 3) * _pow0(b - 2, n - 1)) // 2 for n in range(1, 7)]
        # 3) 正整数（无前导 0），数字 0
        e_z = [((b - 1) * (b ** (n - 1) + _pow0(b - 2, n - 1))) // 2 for n in range(1, 7)]
        o_z = [((b - 1) * (b ** (n - 1) - _pow0(b - 2, n - 1))) // 2 for n in range(1, 7)]

        # 小规模暴力枚举交叉验证！
        max_check = 5 if b <= 5 else 4
        for n in range(1, max_check + 1):
            c_es = c_os = c_enz = c_onz = c_ez = c_oz = 0
            target_nz = 5 if b > 5 else 1
            for digits in itertools.product(range(b), repeat=n):
                cnt_nz = digits.count(target_nz)
                if cnt_nz % 2 == 0:
                    c_es += 1
                else:
                    c_os += 1
                if digits[0] != 0:
                    if cnt_nz % 2 == 0:
                        c_enz += 1
                    else:
                        c_onz += 1
                    cnt_z = digits.count(0)
                    if cnt_z % 2 == 0:
                        c_ez += 1
                    else:
                        c_oz += 1
            assert c_es == e_str[n - 1] and c_os == o_str[n - 1]
            assert c_enz == e_nz[n - 1] and c_onz == o_nz[n - 1]
            assert c_ez == e_z[n - 1] and c_oz == o_z[n - 1]

        table_vals[(b, "str_e")] = e_str
        table_vals[(b, "str_o")] = o_str
        table_vals[(b, "nz_e")] = e_nz
        table_vals[(b, "nz_o")] = o_nz
        table_vals[(b, "z_e")] = e_z
        table_vals[(b, "z_o")] = o_z

    # 核对 PPT 2 原例 b=10 偶个 5: a_1=8, a_2=73, a_3=674, a_4=6292
    assert table_vals[(10, "nz_e")][:4] == [8, 73, 674, 6292]
    assert table_vals[(10, "nz_o")][:4] == [1, 17, 226, 2708]

    # Fibonacci F_0..F_22, Lucas L_0..L_20
    fib = [0, 1]
    for _ in range(21):
        fib.append(fib[-1] + fib[-2])
    luc = [2, 1]
    for _ in range(19):
        luc.append(luc[-1] + luc[-2])
    assert fib[20] == 6765 and luc[12] == 322

    # 验证五大 Fibonacci 恒等式 (n=1..15)
    for n in range(1, 16):
        assert sum(fib[1 : n + 1]) == fib[n + 2] - 1
        if 2 * n < len(fib):
            assert sum(fib[2 * k - 1] for k in range(1, n + 1)) == fib[2 * n]
        if 2 * n + 1 < len(fib):
            assert sum(fib[2 * k] for k in range(1, n + 1)) == fib[2 * n + 1] - 1
        assert sum(fib[k] ** 2 for k in range(1, n + 1)) == fib[n] * fib[n + 1]
        assert fib[n + 1] * fib[n - 1] - fib[n] ** 2 == (-1) ** n
        assert luc[n] == fib[n - 1] + fib[n + 1]

    # 验证 Zeckendorf 示例
    assert 11 == fib[6] + fib[4]
    assert 20 == fib[7] + fib[5] + fib[3]
    assert 50 == fib[9] + fib[7] + fib[4]
    assert 100 == fib[11] + fib[6] + fib[4]

    # 验证无相邻 1 的二进制串（暴力对比 n=1..10）
    for n in range(1, 11):
        cnt = sum(
            1 for bits in itertools.product((0, 1), repeat=n)
            if all(not (bits[i] == 1 and bits[i + 1] == 1) for i in range(n - 1))
        )
        assert cnt == fib[n + 2], f"No-11 mismatch n={n}"

    # 生日悖论精确值
    bday_ms = [10, 15, 20, 22, 23, 25, 30, 40, 50]
    bday_rows: list[tuple[int, float, float]] = []
    for m in bday_ms:
        q = 1.0
        for k in range(m):
            q *= (365 - k) / 365.0
        bday_rows.append((m, q * 100.0, (1.0 - q) * 100.0))
    assert round(bday_rows[4][2], 2) == 50.73  # m=23

    return table_vals, fib, luc, bday_rows


def build_p26_digit_fib() -> dict[str, Any]:
    tv, fib, luc, bday_rows = _verify_digit_parity_and_fib()

    # 表 1：选关键高价值组合（所有 b in {2,3,4,5,8,10} 的正整数非零数字偶/奇、正整数数字0偶、允许前导0偶，结构清晰不挤！）
    # 展示 12 行：每个进制 2 行（非零正整数 偶/奇 + 数字0正整数偶 / 串偶），并把通用闭式写在表头上方！
    digit_rows = []
    for b in (2, 3, 4, 5, 8, 10):
        # Row A: 正整数 · 非零数字（b=10 标红 PPT 2 原例！）
        is_ppt2 = (b == 10)
        hi_style = ' style="background:#fff1f2 !important;"' if is_ppt2 else ""
        tag = '<span class="badge-warn">PPT2</span>' if is_ppt2 else ""
        e_nz_s = [fmt_int(v) for v in tv[(b, "nz_e")]]
        o_nz_s = [fmt_int(v) for v in tv[(b, "nz_o")]]
        e_z_s = [fmt_int(v) for v in tv[(b, "z_e")]]
        e_st_s = [fmt_int(v) for v in tv[(b, "str_e")]]

        nz_formula = (
            r"$\frac{9\cdot 10^{n-1}+7\cdot 8^{n-1}}{2}$" if b == 10
            else (r"$0\;(n=1),\;2^{n-2}\;(n\ge 2)$" if b == 2
                  else (r"$3^{n-1}$" if b == 3
                        else f"$\\frac{{{b-1}\\cdot {b}^{{n-1}}+{b-3}\\cdot {b-2}^{{n-1}}}}{{2}}$"))
        )
        z_formula = (
            r"$1\;(n=1),\;2^{n-2}\;(n\ge 2)$" if b == 2
            else (r"$3^{n-1}+1$" if b == 3
                  else f"$\\frac{{{b-1}({b}^{{n-1}}+{b-2}^{{n-1}})}}{{2}}$")
        )

        red_st = ' style="color:#be123c;"' if is_ppt2 else ""
        digit_rows.append(
            f'<tr class="zebra-group">'
            f'<td class="row-head" rowspan="2">$b={b}$</td>'
            f'<td class="left"{hi_style}>{tag}正整数 · 非零(如5) <strong>偶 / 奇</strong></td>'
            f'<td{hi_style}>{nz_formula}</td>'
            + "".join(
                f'<td{hi_style}><strong{red_st}>{e_nz_s[i]}</strong> / {o_nz_s[i]}</td>'
                for i in range(6)
            )
            + "</tr>"
        )
        digit_rows.append(
            f"<tr>"
            f'<td class="left">正整数 · 含偶个 <code>0</code> / 串偶</td>'
            f"<td>{z_formula}</td>"
            + "".join(f"<td><strong>{e_z_s[i]}</strong> / {e_st_s[i]}</td>" for i in range(6))
            + "</tr>"
        )

    # 表 2：Fibonacci F_0..F_20, Lucas L_0..L_12(+..20), Hanoi 2^n-1, 无11串 F_{n+2}
    # 两段横排：n=0..10 与 n=11..20
    def _seq_strip(start: int, end: int) -> str:
        ns = list(range(start, end + 1))
        hdr = "".join(f"<th>$n={n}$</th>" for n in ns)
        r_f = "".join(f'<td class="num-hi">{fmt_int(fib[n])}</td>' for n in ns)
        r_l = "".join(
            f'<td>{fmt_int(luc[n])}</td>' if n <= 12 else f'<td style="color:#64748b;">{fmt_int(luc[n])}</td>'
            for n in ns
        )
        r_h = "".join(f'<td>{fmt_int(2**n - 1) if n >= 1 else "0"}</td>' for n in ns)
        y_st = ' style="background:#fef3c7 !important;font-weight:800;color:#92400e;"'
        r_b = "".join(
            f'<td{y_st if n == 6 else ""}>{fmt_int(fib[n+2]) if n >= 1 else "1"}</td>'
            for n in ns
        )
        return (
            '<table class="data-tbl xs">'
            f'<thead><tr><th style="width:12%;">数列 \\ $n$</th>{hdr}</tr></thead>'
            "<tbody>"
            f'<tr><td class="row-head">Fibonacci $F_n$</td>{r_f}</tr>'
            f'<tr><td class="row-head">Lucas $L_n$</td>{r_l}</tr>'
            f'<tr><td class="row-head">Hanoi $2^n-1$</td>{r_h}</tr>'
            f'<tr><td class="row-head">无11串 $F_{{n+2}}$</td>{r_b}</tr>'
            "</tbody></table>"
        )

    col_cls = ' class="collide-row"'
    bday_trs = "".join(
        f'<tr{col_cls if m == 23 else ""}>'
        f'<td class="row-head">{m}{" ★" if m == 23 else ""}</td>'
        f"<td>{q:.2f}%</td>"
        f'<td class="num-hi" style="{"color:#be123c;" if m == 23 else ""}">{p:.2f}%</td>'
        f"</tr>"
        for m, q, p in bday_rows
    )

    body_html = f"""
<div class="panel">
  <div class="panel-head">
    <span class="panel-title">一、数字 <code>5</code>（任意非零数字）与数字 <code>0</code> 全进制偶/奇次总表（$n=1..6$，暴力验算 ✓）</span>
    <span class="panel-note">允许前导 0 串：$E_n=\\frac{{b^n+(b-2)^n}}{{2}}$ · 奇次 $=$ 总数 $-$ 偶次</span>
  </div>
  <div class="panel-body" style="padding:1mm 1.6mm;">
    <table class="data-tbl xs">
      <thead>
        <tr>
          <th style="width:5.5%;">进制</th>
          <th class="left" style="width:20%;">统计口径（左 / 右对应各列数值）</th>
          <th style="width:18.5%;">偶次通项闭式（约定 $0^0=1$）</th>
          <th>$n=1$</th><th>$n=2$</th><th>$n=3$</th><th>$n=4$</th><th>$n=5$</th><th>$n=6$</th>
        </tr>
      </thead>
      <tbody>{"".join(digit_rows)}</tbody>
    </table>
    <div class="callout warn" style="margin-top:1mm;padding:0.8mm 1.6mm;font-size:7pt;">
      <strong>★ PPT 2 偶个 5 递推速记（$b=10$）：</strong>$a_n=9a_{{n-1}}+b_{{n-1}},\\;b_n=a_{{n-1}}+9b_{{n-1}}$（初值 $a_1=8,b_1=1$），相加 $a_n+b_n=9\\cdot 10^{{n-1}}$、相减 $a_n-b_n=7\\cdot 8^{{n-1}} \\Rightarrow a_n=\\dfrac{{9\\cdot 10^{{n-1}}+7\\cdot 8^{{n-1}}}}{{2}}=\\dfrac{{10^n+8^n}}{{2}}-\\dfrac{{10^{{n-1}}+8^{{n-1}}}}{{2}}$（切勿误写成 $-10^{{n-1}}$！）。
    </div>
  </div>
</div>

<div class="panel">
  <div class="panel-head">
    <span class="panel-title">二、Fibonacci $F_0\\text{{–}}F_{{20}}$ / Lucas $L_0\\text{{–}}L_{{12}}$ / Hanoi $2^n-1$ / 无相邻 <code>1</code> 串 $F_{{n+2}}$ 对照表</span>
    <span class="panel-note">黄格 $n=6\\Rightarrow a_6=21$（A7 原题）· $L_n=F_{{n-1}}+F_{{n+1}}$</span>
  </div>
  <div class="panel-body" style="padding:1mm 1.6mm;display:flex;flex-direction:column;gap:1.1mm;">
    {_seq_strip(0, 10)}
    {_seq_strip(11, 20)}
  </div>
</div>

<div class="grid-2-wideleft" style="gap:1.8mm;">
  <div class="panel">
    <div class="panel-head">
      <span class="panel-title">三、PPT 2 S61–62：Fibonacci 五大恒等式（含逐项展开）+ Zeckendorf</span>
    </div>
    <div class="panel-body" style="padding:1.3mm 1.8mm;font-size:7.8pt;line-height:1.45;">
      <div class="formula-row"><span>① 前缀和</span><span>$\\sum\\limits_{{k=1}}^n F_k = F_1+F_2+\\cdots+F_n = F_{{n+2}}-1$</span></div>
      <div class="formula-row"><span>② 奇项和</span><span>$\\sum\\limits_{{k=1}}^n F_{{2k-1}} = F_1+F_3+\\cdots+F_{{2n-1}} = F_{{2n}}$</span></div>
      <div class="formula-row"><span>③ 偶项和</span><span>$\\sum\\limits_{{k=1}}^n F_{{2k}} = F_2+F_4+\\cdots+F_{{2n}} = F_{{2n+1}}-1$</span></div>
      <div class="formula-row"><span>④ 平方和</span><span>$\\sum\\limits_{{k=1}}^n F_k^2 = F_1^2+F_2^2+\\cdots+F_n^2 = F_n F_{{n+1}}$</span></div>
      <div class="formula-row"><span>⑤ Cassini</span><span>$F_{{n+1}}F_{{n-1}} - F_n^2 = (-1)^n$（且 $F_{{m+n}}=F_m F_{{n+1}}+F_{{m-1}}F_n$）</span></div>
      <div class="callout gold" style="margin-top:1.5mm;padding:1.2mm 1.6mm;font-size:7.4pt;line-height:1.42;">
        <strong>Zeckendorf 唯一贪心表示</strong>（任正整数可唯一写为不相邻 $F_k$ 之和，每次取最大 $F_k\\le N$）：<br>
        • $11=8+3=F_6+F_4$ &emsp;&emsp; • $20=13+5+2=F_7+F_5+F_3$<br>
        • $50=34+13+3=F_9+F_7+F_4$ &emsp; • $100=89+8+3=F_{{11}}+F_6+F_4$
      </div>
    </div>
  </div>
  <div class="panel">
    <div class="panel-head">
      <span class="panel-title">四、PPT 2 S43 生日悖论</span>
      <span class="panel-note">$p(m)=1-\\prod_{{k=0}}^{{m-1}}(1-\\frac{{k}}{{365}})$</span>
    </div>
    <div class="panel-body" style="padding:1.2mm 1.6mm;">
      <table class="data-tbl sm" style="font-size:7.3pt;">
        <thead>
          <tr><th>人数 $m$</th><th>无冲突 $q(m)$</th><th>同生日 $p(m)$</th></tr>
        </thead>
        <tbody>{bday_trs}</tbody>
      </table>
      <div style="font-size:7.2pt;color:#475569;margin-top:1.1mm;line-height:1.34;">
        逐项展开：$q(m)=1\\cdot\\frac{{364}}{{365}}\\cdot\\frac{{363}}{{365}}\\cdots\\frac{{365-m+1}}{{365}}=\\frac{{P(365,m)}}{{365^m}}$；临界 $m\\approx 1.177\\sqrt{{365}}\\approx 22.5\\Rightarrow\\mathbf{{23}}$ 人过半！
      </div>
    </div>
  </div>
</div>
"""
    return {
        "page_num": 26,
        "id": "p4-digit-fib",
        "part": "part-4",
        "title": "数字 5/0 偶奇 + Fib 与生日悖论",
        "toc_title": "数字 5/0 全进制偶奇 + Fib/Lucas/生日悖论",
        "toc_short": "b=2..10全表 · F0–F20/L0–L12 · 五大恒等式 · m=23",
        "subtitle": "双状态解耦 · PPT 2 偶个 5 · Zeckendorf",
        "body_html": body_html,
    }


# =============================================================================
# p.27 (p5-ramsey): Ramsey 数矩阵与反例图 + 彩砖矩形 + Schur / 弱 Schur
# =============================================================================

def _verify_ramsey_and_schur() -> None:
    # 1) 验证循环图反例：无红 K_p 且无蓝 K_q
    def _has_clique(adj: list[set[int]], n: int, k: int) -> bool:
        for comb in itertools.combinations(range(n), k):
            if all(comb[j] in adj[comb[i]] for i in range(k) for j in range(i + 1, k)):
                return True
        return False

    def _check_circulant(n: int, red_diffs: set[int], p: int, q: int) -> None:
        red_adj = [set() for _ in range(n)]
        blue_adj = [set() for _ in range(n)]
        for u in range(n):
            for v in range(u + 1, n):
                d = (v - u) % n
                if d in red_diffs or (n - d) in red_diffs:
                    red_adj[u].add(v)
                    red_adj[v].add(u)
                else:
                    blue_adj[u].add(v)
                    blue_adj[v].add(u)
        assert not _has_clique(red_adj, n, p), f"Found red K_{p} in Circ({n})"
        assert not _has_clique(blue_adj, n, q), f"Found blue K_{q} in Circ({n})"

    _check_circulant(5, {1}, 3, 3)                  # C_5: R(3,3) > 5
    _check_circulant(8, {1, 4}, 3, 4)               # C_8{1,4}: R(3,4) > 8
    _check_circulant(13, {1, 5}, 3, 5)              # C_13{1,5}: R(3,5) > 13
    qr17 = {(x * x) % 17 for x in range(1, 17)}
    assert qr17 == {1, 2, 4, 8, 9, 13, 15, 16}
    _check_circulant(17, qr17, 4, 4)                # Paley(17): R(4,4) > 17

    # 2) 验证 GF(16) 三色 Clebsch 图：R(3,3,3) > 16
    def gf16_mul(a: int, b: int) -> int:
        res = 0
        for i in range(4):
            if (b >> i) & 1:
                res ^= (a << i)
        for deg in range(6, 3, -1):
            if (res >> deg) & 1:
                res ^= (0b10011 << (deg - 4))
        return res

    cur = 1
    coset: dict[int, int] = {}
    for idx in range(15):
        coset[cur] = idx % 3
        cur = gf16_mul(cur, 2)
    assert len(coset) == 15
    for u, v, w in itertools.combinations(range(16), 3):
        c1, c2, c3 = coset[u ^ v], coset[u ^ w], coset[v ^ w]
        assert not (c1 == c2 == c3), f"GF(16) monochromatic K_3 at {(u,v,w)}"

    # 3) 验证彩砖 3×6 与 4×6 零同色矩形反例
    def _check_rect_free(cols: list[str]) -> None:
        r = len(cols[0])
        m = len(cols)
        for r1, r2 in itertools.combinations(range(r), 2):
            for c1, c2 in itertools.combinations(range(m), 2):
                if cols[c1][r1] == cols[c1][r2] == cols[c2][r1] == cols[c2][r2]:
                    raise AssertionError(f"Monochromatic rect at rows {(r1,r2)}, cols {(c1,c2)}")

    _check_rect_free(["RRB", "RBR", "BRR", "BBR", "BRB", "RBB"])
    _check_rect_free(["RRBB", "RBRB", "RBBR", "BRRB", "BRBR", "BBRR"])

    # 4) 验证 Schur S(1..4) 与弱 Schur WS(1..3) 划分严格无解
    def _check_schur(parts: list[set[int]], n: int, weak: bool) -> None:
        assert set().union(*parts) == set(range(1, n + 1))
        assert sum(len(s) for s in parts) == n
        for s in parts:
            for x in s:
                for y in s:
                    if weak and x == y:
                        continue
                    assert (x + y) not in s, f"Schur fail weak={weak}: {x}+{y} in {s}"

    _check_schur([{1}], 1, False)
    _check_schur([{1, 4}, {2, 3}], 4, False)
    _check_schur([{1, 4, 10, 13}, {2, 3, 11, 12}, {5, 6, 7, 8, 9}], 13, False)
    _check_schur([
        {1, 3, 5, 15, 17, 19, 26, 28, 40, 42, 44},
        {2, 7, 8, 18, 21, 24, 27, 37, 38, 43},
        {4, 6, 13, 20, 22, 23, 25, 30, 32, 39, 41},
        {9, 10, 11, 12, 14, 16, 29, 31, 33, 34, 35, 36},
    ], 44, False)
    _check_schur([{1, 2}], 2, True)
    _check_schur([{1, 2, 4, 8}, {3, 5, 6, 7}], 8, True)
    _check_schur([
        {1, 2, 4, 8, 11, 16, 22},
        {3, 5, 6, 7, 19, 21, 23},
        {9, 10, 12, 13, 14, 15, 17, 18, 20},
    ], 23, True)


def build_p27_ramsey() -> dict[str, Any]:
    _verify_ramsey_and_schur()

    ramsey_matrix = [
        ("2", "2", "3", "4", "5", "6"),
        ("3", "3", "<strong>6</strong>", "<strong>9</strong>", "<strong>14</strong>", "<strong>18</strong>"),
        ("4", "4", "<strong>9</strong>", "<strong>18</strong>", "<strong>25</strong>", "36–40"),
        ("5", "5", "<strong>14</strong>", "<strong>25</strong>", "43–46", "59–85"),
        ("6", "6", "<strong>18</strong>", "36–40", "59–85", "102–165"),
    ]
    rm_trs = "".join(
        f'<tr><td class="row-head">$p={r[0]}$</td>'
        + "".join(f"<td>{c}</td>" for c in r[1:])
        + "</tr>"
        for r in ramsey_matrix
    )

    ce_rows = [
        ("$R(3,3)&gt;5$", "$C_5 = \\mathrm{Circ}(5;\\{\\pm 1\\})$", "红边差 $\\pm 1$，蓝边差 $\\pm 2$；自补图，0 红/蓝 $K_3$"),
        ("$R(3,4)&gt;8$", "$C_8\\{1,4\\}=\\mathrm{Circ}(8;\\{1,4,7\\})$", "8 圈加 4 条主对角线为红；红无 $K_3$，蓝无 $K_4$"),
        ("$R(3,5)&gt;13$", "$C_{13}\\{1,5\\}=\\mathrm{Circ}(13;\\{\\pm 1,\\pm 5\\})$", "模 13 差 $\\pm 1,\\pm 5$ 为红；红无 $K_3$，蓝无 $K_5$"),
        ("$R(4,4)&gt;17$", "$\\mathrm{Paley}(17)$ 二次剩余图", "红边差 $\\{1,2,4,8,9,13,15,16\\}$；自补，0 红/蓝 $K_4$"),
        ("$R(3,3,3)&gt;16$", "$\\mathbb{F}_{16}$ 三色 Clebsch 图", "$\\mathbb{F}_{16}^*$ 立方陪集 $C_0,C_1,C_2$（各 5 元），每色 5-正则无 $K_3$"),
    ]
    ce_trs = "".join(
        f'<tr><td class="row-head">{a}</td><td class="num-hi">{b}</td><td class="left">{c}</td></tr>'
        for a, b, c in ce_rows
    )

    brick_rows = [
        ("2 色", "$2\\times m$", "永不保证", "全列填 <code>RB</code>（$2\\times 5$ 有同列但无同色矩形！）"),
        ("2 色 ★", "$3\\times 7$", "$2\\binom{3}{2}+1=7$（PPT4 例11）", "紧反例 $3\\times 6$：<code>RRB,RBR,BRR,BBR,BRB,RBB</code>"),
        ("2 色", "$4\\times 7$", "每列 $\\ge 2$ 对：$7\\times 2=14 &gt; 12$", "紧反例 $4\\times 6$：全部 6 个 2红2蓝平衡列"),
        ("2 色", "$5\\times 5$", "主色 $\\ge 13$ 格，行对 $\\ge 11 &gt; \\binom{5}{2}=10$", "$4\\times 5$ 无同色矩形（截取 $4\\times 6$ 前 5 列）"),
        ("3 色", "$4\\times 19$", "$3\\binom{4}{2}+1=19$", "紧反例 $4\\times 18$（每色 6 行对各出现 1 次）"),
        ("3 色", "$5\\times 16$ / $7\\times 13$", "列对界：$16\\times 2=32&gt;30$；$13\\times 5=65&gt;63$", "注：$7\\times 10$ 与 $10\\times 10$ 皆可 3-色避矩形！方阵 $11\\times 11$ 必成"),
        ("4 色", "$5\\times 41$", "$4\\binom{5}{2}+1=41$", "紧反例 $5\\times 40$（每色 10 行对各 1 次；方阵界 $19\\times 19$）"),
    ]
    col_cls = ' class="collide-row"'
    br_trs = "".join(
        f'<tr{col_cls if "★" in r[0] else ""}>'
        f'<td class="row-head">{r[0]}</td><td class="num-hi">{r[1]}</td>'
        f'<td class="left">{r[2]}</td><td class="left">{r[3]}</td></tr>'
        for r in brick_rows
    )

    schur_rows = [
        ("$k=1$", "<strong>1</strong>（$N=2$ 必成）", "<code>{1}</code>", "<strong>2</strong>（$N=3$ 必成）", "<code>{1, 2}</code>"),
        ("$k=2$", "<strong>4</strong>（$N=5$ 必成）", "<code>{1,4} | {2,3}</code>", "<strong>8</strong>（$N=9$ 必成）", "<code>{1,2,4,8} | {3,5,6,7}</code>"),
        ("$k=3$", "<strong>13</strong>（$N=14$ 必成；Ramsey 界 16）", "<code>{1,4,10,13} | {2,3,11,12} | {5,6,7,8,9}</code>", "<strong>23</strong>（$N=24$ 必成）", "<code>{1,2,4,8,11,16,22} | {3,5,6,7,19,21,23} | 余9数</code>"),
        ("$k=4$", "<strong>44</strong>（$N=45$ 必成；$S(5)=160$）", "<code>{1,3,5,15,17,19,26,28,40,42,44}</code> 等 4 组（Python 验 ✓）", "<strong>66</strong>（$N=67$ 必成）", "弱 Schur 要求 $x\\ne y$，比 $S(k)$ 更宽松"),
    ]
    sc_trs = "".join(
        f'<tr><td class="row-head">{r[0]}</td><td>{r[1]}</td><td class="left" style="font-size:6.8pt;">{r[2]}</td>'
        f'<td>{r[3]}</td><td class="left" style="font-size:6.8pt;">{r[4]}</td></tr>'
        for r in schur_rows
    )

    body_html = f"""
<div class="panel">
  <div class="panel-head">
    <span class="panel-title">一、Ramsey 数矩阵 $R(p,q)$ + 全部核心循环 / Paley / Clebsch 反例图</span>
    <span class="panel-note">上界 $R(p,q)\\le R(p-1,q)+R(p,q-1)$（同偶减 1）</span>
  </div>
  <div class="panel-body" style="padding:1.5mm 1.8mm;">
    <div class="grid-2-wideright" style="gap:2mm;">
      <div>
        <table class="data-tbl" style="font-size:8pt;">
          <thead>
            <tr><th>$p\\setminus q$</th><th>2</th><th>3</th><th>4</th><th>5</th><th>6</th></tr>
          </thead>
          <tbody>{rm_trs}</tbody>
        </table>
        <div class="callout gold" style="margin-top:1.2mm;padding:1mm 1.4mm;font-size:7pt;line-height:1.34;">
          <strong>PPT4 全部已知 $R(3,q)$ 精确值补全：</strong>$R(3,7)=\\mathbf{{23}}$，$R(3,8)=\\mathbf{{28}}$，$R(3,9)=\\mathbf{{36}}$，$R(3,10)\\in[40,43]$。<br>
          <strong>三大核心公式：</strong>① 组合数界 $R(p,q)\\le\\binom{{p+q-2}}{{p-1}}$；② 点染色 $R(p_1,\\dots,p_k;1)=\\sum p_i - k + 1$；③ 多色递推 $R(p_1,\\dots,p_k;2)\\le\\sum R(\\dots,p_i-1,\\dots)-(k-2)$（$R(3,3,3)=\\mathbf{{17}},\\;R(3,3,4)=\\mathbf{{30}},\\;R(3,3,3,3)\\in[51,62]\\le 66$）。<br>
          <strong>双偶减一诀：</strong>$R(3,4)\\le 4+6-1=9$（因 4,6 同偶减 1 压紧）；$R(4,4)\\le 9+9=18$。
        </div>
      </div>
      <div>
        <table class="data-tbl" style="font-size:7.8pt;line-height:1.34;">
          <thead>
            <tr><th style="width:20%;">下界目标</th><th style="width:33%;">反例图构造</th><th class="left" style="width:47%;">边染色参数（Python 全团验证 ✓）</th></tr>
          </thead>
          <tbody>{ce_trs}</tbody>
        </table>
      </div>
    </div>
  </div>
</div>

<div class="panel">
  <div class="panel-head">
    <span class="panel-title">二、彩砖同色四角矩形极小必成尺寸表（$m=c\\binom{{r}}{{2}}+1$ 与列对计数界）</span>
    <span class="panel-note">任意 $r&gt;c$：$m\\ge\\lfloor c\\binom{{r}}{{2}}/p(r,c)\\rfloor+1$</span>
  </div>
  <div class="panel-body" style="padding:1.5mm 1.8mm;">
    <table class="data-tbl" style="font-size:7.8pt;line-height:1.32;">
      <thead>
        <tr>
          <th style="width:10%;">色数 $c$</th>
          <th style="width:15%;">必成尺寸</th>
          <th class="left" style="width:34%;">鸽巢临界证明式</th>
          <th class="left" style="width:41%;">紧反例与避坑说明</th>
        </tr>
      </thead>
      <tbody>{br_trs}</tbody>
    </table>
    <div class="callout" style="margin-top:1.4mm;padding:1.1mm 1.7mm;font-size:7.5pt;line-height:1.38;">
      <strong>二次鸽巢通式：</strong>$r=c+1$ 行染 $c$ 色，每列必含 $\\ge 1$ 个同色行对；标签 “(行对, 颜色)” 共 $c\\binom{{r}}{{2}}$ 个 $\\Rightarrow m=c\\binom{{r}}{{2}}+1$ 列必撞矩形。一般 $r=qc+t\\;(0\\le t&lt;c)$ 时，每列至少产生 $p(r,c)=t\\binom{{q+1}}{{2}}+(c-t)\\binom{{q}}{{2}}$ 个同色行对。
    </div>
  </div>
</div>

<div class="panel">
  <div class="panel-head">
    <span class="panel-title">三、Schur 数 $S(k)$（允许 $x=y$）与弱 Schur 数 $WS(k)$（$x\\ne y$）最大无解划分</span>
    <span class="panel-note">全部划分已 Python 验证 0 组 $x+y=z$ ✓</span>
  </div>
  <div class="panel-body" style="padding:1.5mm 1.8mm;">
    <table class="data-tbl" style="font-size:7.7pt;line-height:1.34;">
      <thead>
        <tr>
          <th style="width:7%;">组数</th>
          <th style="width:18%;">Schur $S(k)$</th>
          <th class="left" style="width:31%;">$\\{{1..S(k)\\}}$ 无 $x+y=z$ 划分</th>
          <th style="width:15%;">弱 $WS(k)$</th>
          <th class="left" style="width:29%;">$\\{{1..WS(k)\\}}$ 无 $x+y=z\\;(x\\ne y)$ 划分</th>
        </tr>
      </thead>
      <tbody>{sc_trs}</tbody>
    </table>
    <div class="callout gold" style="margin-top:1.4mm;padding:1.1mm 1.7mm;font-size:7.5pt;line-height:1.38;">
      <strong>考场反证秒杀链：</strong>证明 $N=5$ 二分必有 $x+y=z$，只需假定 $1\\in A\\Rightarrow 2\\in B\\Rightarrow 4\\in A\\Rightarrow 3\\in B$，最后 $5=1+4=2+3$ 放哪组都爆！$k=3, N=16$ 直接借 $R(3,3,3)=17$：给 $K_{{17}}$ 边 $(i,j)$ 染 $|i-j|$ 之色，同色三角形 $i&lt;j&lt;k$ 即得 $(j-i)+(k-j)=(k-i)$！
    </div>
  </div>
</div>
"""
    return {
        "page_num": 27,
        "id": "p5-ramsey",
        "part": "part-5",
        "title": "Ramsey 反例 + 彩砖 + Schur 划分",
        "toc_title": "Ramsey 矩阵与反例 + 彩砖矩形 + Schur/弱 Schur",
        "toc_short": "R(p,q)≤6 · 5大反例图 · 彩砖极小表 · S(1..4)/WS(1..4)",
        "subtitle": "Paley(17)/Clebsch · 彩砖二次鸽巢 · Schur",
        "body_html": body_html,
    }


# =============================================================================
# p.28 (p5-pigeon): PPT 4 全部 15 类鸽巢构箱总表 + 小学数学题生活壳映射
# =============================================================================

def build_p28_pigeon() -> dict[str, Any]:
    pigeon_15 = [
        ("1", "整除前缀和", "$n$ 个前缀和 $S_1..S_n$", "模 $n$ 余数 $1..n-1$（含 0 直接赢）", "必有连续段和 $S_j-S_i$ 被 $n$ 整除", "$n-1$ 个 1（和皆非 $n$ 倍数）"),
        ("2", "差 / 和被 $m$ 整除", "差：$m+1$ 数；和差：$\\lfloor m/2\\rfloor+2$ 数", "差：余数 $0..m-1$；和差：互补对 $\\{r,m-r\\}$", "必有两数差（或和/差）为 $m$ 倍数", "取 $0,1,\\dots,\\lfloor m/2\\rfloor$"),
        ("3", "两倍比 / 整除关系", "$\\{1..2n\\}$ 中任取 $n+1$ 数", "写 $a=2^k\\cdot\\mathrm{odd}$，按奇数部 $1,3,\\dots,2n-1$ 分 $n$ 箱", "同箱两数同奇部 $\\Rightarrow$ 小数整除大数", "取 $\\{n+1,\\dots,2n\\}$ 共 $n$ 数"),
        ("4", "几何区域切割", "正方形/正$\\triangle$ 5点；单位圆 7点", "均分 4 小正方形($\\frac{\\sqrt{2}}{2}$) / 4 小正$\\triangle$($\\frac{1}{2}$) / 6 扇形+圆心", "必有两点距 $\\le\\frac{\\sqrt{2}}{2}$ / $\\le\\frac{1}{2}$ / $\\le 1$", "四角点(4) / 顶点+中心 / 正六边形6顶"),
        ("5", "任意 $n+1$ 数互素", "$\\{1..2n\\}$ 中任取 $n+1$ 数", "相邻数对 $\\{1,2\\},\\{3,4\\},\\dots,\\{2n-1,2n\\}$ 共 $n$ 箱", "必有相邻两数入选 $\\Rightarrow\\gcd(x,x+1)=1$", "全取偶数 $\\{2,4,\\dots,2n\\}$"),
        ("6", "连续天数练题（例7）", "平移前缀和 $S_1..S_N$ 与 $S_1+k..S_N+k$", "值域 $\\{1,\\dots,S_N+k\\}$，令 $2N &gt; S_N+k$", "必有 $S_j=S_i+k\\Rightarrow$ 连续几天恰做 $k$ 题", "每天步长避开 $k$ 且总数不足"),
        ("7", "Erdős–Szekeres 子列", "$mn+1$ 个互异实数", "以 $x_k$ 结尾最长增/减长 $(a_k,b_k)\\in[1..m]\\times[1..n]$", "必有长 $m+1$ 递增或长 $n+1$ 递减子列", "$m$ 块各长 $n$ 的降序块（共 $mn$）"),
        ("8", "彩砖 / 棋盘同色矩形", "$3\\times 7$ 红蓝 7 列（或 $4\\times 19$ 三色）", "二次鸽巢：每列必有同色行对，标签 <code>(行对,色)</code> 共 6 箱", "必有两列同标签 $\\Rightarrow$ 同色四角矩形", "$3\\times 6$ 六列恰用尽 6 标签"),
        ("9", "同班朋友度数", "$n\\ge 2$ 人的熟人数 $d_1..d_n$", "度数 $0$ 与 $n-1$ 互斥，实仅 $n-1$ 个抽屉", "必有两人朋友数完全相同", "$n=1$（退化）；任何 $n\\ge 2$ 无反例"),
        ("10", "圆周 / 数轴点距", "单位圆周 $n$ 点；$[0,1]$ 中 $n+1$ 数", "圆周均分 $n$ 段弧；$[0,1]$ 均分 $n$ 个长 $\\frac{1}{n}$ 区间", "必有两点弧距/差值 $\\le\\frac{1}{n}$", "正 $n$ 边形等分点（恰取等号）"),
        ("11", "Dirichlet 无理逼近", "$N+1$ 个小数部 $\\{k\\alpha\\}\\;(k=0..N)$", "$[0,1)$ 均分 $N$ 个半开区间 $[\\frac{j}{N},\\frac{j+1}{N})$", "必有 $1\\le q\\le N,\\;|q\\alpha-p|&lt;\\frac{1}{N}$", "有理数 $\\alpha=a/N$ 临界"),
        ("12", "子集和相等", "10 个两位数非空子集 $2^{10}-1=1023$", "子集和范围 $[10, 90+\\cdots+99=945]$ 共 $\\le 936$ 箱", "必有两不同子集同和（去交即得不交）", "$\\{1,2,4,8,\\dots,2^{k-1}\\}$ 和互异"),
        ("13", "抽手套 / 袜子保底", "从 $k$ 种颜色中盲抽", "最坏每种都拿 $r-1$ 只（共 $(r-1)k$）", "再抽 1 只即 $(r-1)k+1$ 必凑 $r$ 只同色", "手套分左右手：先抽完所有左手！"),
        ("14", "循环赛胜场 / 积分", "$n$ 队单循环赛胜场数", "全胜($n-1$)与全败($0$)互斥，仅 $n-1$ 箱", "必有两队胜场相同", "允许平局时积分档位增多"),
        ("15", "Ramsey 六人聚会", "任选 1 人连出 5 条红/蓝边", "按红/蓝 2 色分箱，$\\lceil 5/2\\rceil=3$ 条同色边", "3 邻点内部若有红边成红$\\triangle$，否则成蓝$\\triangle$", "5 人围成 $C_5$（0 同色 $\\triangle$）"),
    ]
    z_cls = ' class="zebra-group"'
    p15_trs = "".join(
        f'<tr{z_cls if idx in (5, 10) else ""}>'
        f'<td class="row-head">{r[0]}</td>'
        f'<td class="left num-hi">{r[1]}</td>'
        f'<td class="left">{r[2]}</td>'
        f'<td class="left">{r[3]}</td>'
        f'<td class="left">{r[4]}</td>'
        f'<td class="left" style="color:#475569;">{r[5]}</td></tr>'
        for idx, r in enumerate(pigeon_15)
    )

    shells = [
        ("切蛋糕 / 切西瓜 / 直线分平面", "平面递推 $a_n=a_{n-1}+n=\\frac{n^2+n+2}{2}$（PPT 2 递推）", "圆分割 $n^2-n+2$；空间平面 $\\frac{n^3+5n+6}{6}$"),
        ("分苹果 / 分名额 / 装球入盒", "球同盒异隔板 $\\binom{n+k-1}{k-1}$ 或有界 OGF（PPT 1/2）", "先看球盒异同与允许空盒与否（见 p.21）"),
        ("握手 / 聚会相识与陌生", "度数互斥鸽巢（同度数）或 Ramsey $R(3,3)=6$（PPT 4）", "看到“6人/3人互认或互不认”秒切 Ramsey"),
        ("赛制淘汰 / 连续练题凑场次", "单败 $n-1$ 场（双射）；连续练题平移前缀和 $S_i,S_i+k$（PPT 4 例7）", "看到“必有连续几天恰好做了 $k$ 题”秒套例 7"),
        ("走廊开关灯 / 倍数整除计数", "平方数约数个数为奇数（开着）；整除用容斥+<code>lcm</code>（PPT 3）", "非互素切记用 $\\mathrm{lcm}$ 勿直接相乘（见 p.29）"),
        ("邮票 / 硬币 / 砝码凑面额", "母函数乘积 $[x^n]\\prod$ 或 0-1 二进制唯一表示（PPT 2 例2）", "问“有几种凑法”列 OGF；问“能否唯一表示”用 $\\prod(1+x^{2^k})$"),
        ("环形涂色 / 传球回原点", "线/环涂色递推 $a_n=(k-1)^n+(-1)^n(k-1)$（PPT 2 递推）", "传球 $n$ 次回甲：设 $a_n$ 与非甲 $b_n$ 联立或直接用涂色闭式"),
        ("爬楼梯跨步 / 铺 $2\\times n$ 骨牌", "Fibonacci 递推 $F_{n+1}$ 与无相邻 <code>1</code> 串（PPT 2）", "每次跨 1 或 2 级到第 $n$ 级 $=F_{n+1}$；跨 1/2/3 级得 Tribonacci"),
    ]
    sh_trs = "".join(
        f'<tr><td class="left num-hi">{s[0]}</td><td class="left">{s[1]}</td><td class="left" style="color:#475569;">{s[2]}</td></tr>'
        for s in shells
    )

    body_html = f"""
<div class="panel">
  <div class="panel-head">
    <span class="panel-title">一、PPT 4 全部 15 类高频鸽巢构箱总表（鸽子 / 抽屉 / 结论 / 反例）</span>
    <span class="panel-note">广义鸽巢：$N$ 鸽入 $k$ 箱 $\\Rightarrow$ 必有一箱 $\\ge\\lceil N/k\\rceil$</span>
  </div>
  <div class="panel-body" style="padding:1.2mm 1.6mm;">
    <table class="data-tbl sm" style="font-size:7.2pt;line-height:1.3;">
      <thead>
        <tr>
          <th style="width:3.2%;">#</th>
          <th class="left" style="width:13.5%;">题型原型</th>
          <th class="left" style="width:17.5%;">鸽子数（对象）</th>
          <th class="left" style="width:26%;">抽屉数与构箱法</th>
          <th class="left" style="width:23.8%;">必成结论</th>
          <th class="left" style="width:16%;">临界反例</th>
        </tr>
      </thead>
      <tbody>{p15_trs}</tbody>
    </table>
  </div>
</div>

<div class="panel">
  <div class="panel-head">
    <span class="panel-title">二、小学数学思维题“生活外壳” $\\to$ PPT 1–4 真实组合模型 1 秒映射表</span>
    <span class="panel-note">撕掉文字伪装，直接定位标准方法与公式</span>
  </div>
  <div class="panel-body" style="padding:1.2mm 1.6mm;">
    <table class="data-tbl sm" style="font-size:7.4pt;line-height:1.32;">
      <thead>
        <tr>
          <th class="left" style="width:24%;">高频“生活外壳”题面关键词</th>
          <th class="left" style="width:41%;">底层真实模型与直达公式</th>
          <th class="left" style="width:35%;">考场易错点 / 变体提醒</th>
        </tr>
      </thead>
      <tbody>{sh_trs}</tbody>
    </table>
  </div>
</div>
"""
    return {
        "page_num": 28,
        "id": "p5-pigeon",
        "part": "part-5",
        "title": "15 类鸽巢构箱 + 小学壳 1 秒映射",
        "toc_title": "15 类鸽巢构箱总表 + 小学数学题外壳 1 秒映射",
        "toc_short": "前缀和/奇数部/几何/ES/彩砖/Ramsey · 8类外壳拆解",
        "subtitle": "PPT 4 构箱套路与反例 · 识破生活包装直达原型",
        "body_html": body_html,
    }


# =============================================================================
# p.29 (p5-primes): 1–300 素数 + 1–100 & 20大合数 φ(n) + 非互素 lcm
# =============================================================================

def _compute_and_verify_number_theory() -> tuple[list[int], list[int], list[tuple[int, str, int, int]], list[tuple[int, str, int, int]], list[tuple[tuple[int, ...], str, str, str]]]:
    primes = sieve_primes(300)
    assert len(primes) == 62
    milestones = {30: 10, 48: 15, 50: 15, 100: 25, 120: 30, 150: 35, 200: 46, 250: 53, 300: 62}
    for lim, expected in milestones.items():
        actual = sum(1 for p in primes if p <= lim)
        assert actual == expected, f"pi({lim}) = {actual} != {expected}"

    def _build_nt_rows(nums: list[int]) -> list[tuple[int, str, int, int]]:
        out = []
        for n in nums:
            phi = euler_phi(n)
            d_cnt = divisor_count(n)
            # 暴力 gcd 验证欧拉函数与约数个数
            brute_phi = sum(1 for k in range(1, n + 1) if math.gcd(k, n) == 1)
            brute_d = sum(1 for k in range(1, n + 1) if n % k == 0)
            assert phi == brute_phi, f"phi({n}) mismatch"
            assert d_cnt == brute_d, f"d({n}) mismatch"
            out.append((n, format_factors_html(n), d_cnt, phi))
        return out

    nt_1_100 = _build_nt_rows(list(range(1, 101)))
    large_nums = [120, 144, 150, 180, 200, 210, 240, 250, 252, 300, 360, 400, 420, 480, 500, 600, 720, 840, 900, 1000]
    nt_large = _build_nt_rows(large_nums)

    tuples_15: list[tuple[int, ...]] = [
        (2, 3, 4), (2, 4, 6), (3, 4, 6), (4, 6, 8), (4, 6, 9),
        (4, 6, 10), (4, 6, 15), (6, 8, 10), (6, 8, 12), (6, 9, 15),
        (2, 3, 4, 6), (3, 4, 6, 8), (4, 6, 8, 10), (4, 6, 9, 12), (6, 8, 10, 15),
    ]
    lcm_rows = []
    for tup in tuples_15:
        pairs = [math.lcm(a, b) for a, b in itertools.combinations(tup, 2)]
        triples = [math.lcm(a, b, c) for a, b, c in itertools.combinations(tup, 3)]
        quad_str = str(math.lcm(*tup)) if len(tup) == 4 else "—"
        lcm_rows.append((
            tup,
            ",".join(str(x) for x in pairs),
            ",".join(str(x) for x in triples),
            quad_str,
        ))

    return primes, large_nums, nt_1_100, nt_large, lcm_rows


def build_p29_primes() -> dict[str, Any]:
    primes, _, nt_1_100, nt_large, lcm_rows = _compute_and_verify_number_theory()

    # 表 1：1–300 全部 62 素数按每 50 分组
    p_groups = []
    cum = 0
    for start in range(1, 300, 50):
        end = start + 49
        grp = [p for p in primes if start <= p <= end]
        cum += len(grp)
        p_groups.append(
            f'<tr><td class="row-head">{start}–{end}</td>'
            f'<td class="left mono" style="letter-spacing:0.15pt;">{" ".join(str(p) for p in grp)}</td>'
            f"<td>{len(grp)}</td>"
            f'<td class="num-hi">{cum}</td></tr>'
        )

    # 表 2A：1–100（5 大列 × 20 行）
    nt100_trs = []
    for r in range(20):
        cells = []
        for col in range(5):
            idx = col * 20 + r
            n, fac_h, d_c, phi = nt_1_100[idx]
            sep = ' style="border-left:1.2pt solid var(--accent);"' if col > 0 else ""
            cells.append(
                f'<td class="row-head"{sep}>{n}</td>'
                f"<td>{fac_h}</td>"
                f"<td>{d_c}</td>"
                f'<td class="num-hi">{phi}</td>'
            )
        tr_cls = ' class="zebra-group"' if r in (5, 10, 15) else ""
        nt100_trs.append(f'<tr{tr_cls}>{"".join(cells)}</tr>')

    sep_th = ' style="border-left:1.2pt solid var(--accent);"'
    nt100_hdr = "".join(
        f'<th{sep_th if c > 0 else ""}>$n$</th>'
        f"<th>分解</th><th>$d$</th><th>$\\varphi$</th>"
        for c in range(5)
    )

    # 表 2B：20 个高频大合数（4 大列 × 5 行）
    ntlg_trs = []
    for r in range(5):
        cells = []
        for col in range(4):
            idx = col * 5 + r
            n, fac_h, d_c, phi = nt_large[idx]
            sep = ' style="border-left:1.2pt solid var(--accent);"' if col > 0 else ""
            cells.append(
                f'<td class="row-head"{sep}>{n}</td>'
                f"<td>{fac_h}</td>"
                f"<td>{d_c}</td>"
                f'<td class="num-hi">{phi}</td>'
            )
        ntlg_trs.append(f'<tr>{"".join(cells)}</tr>')

    ntlg_hdr = "".join(
        f'<th{sep_th if c > 0 else ""}>$n$</th>'
        f"<th>质因子分解</th><th>$d(n)$</th><th>$\\varphi(n)$</th>"
        for c in range(4)
    )

    # 表 3：15 组高频非互素 lcm（3 大列 × 5 行）
    lcm_trs = []
    for r in range(5):
        cells = []
        for col in range(3):
            idx = col * 5 + r
            tup, p_s, t_s, q_s = lcm_rows[idx]
            sep = ' style="border-left:1.2pt solid var(--accent);"' if col > 0 else ""
            tup_s = "(" + ",".join(str(x) for x in tup) + ")"
            # 三重/四重简洁呈现
            tri_quad = t_s if q_s == "—" else f"{t_s} | <strong>{q_s}</strong>"
            cells.append(
                f'<td class="row-head mono"{sep}>{tup_s}</td>'
                f'<td class="mono" style="font-size:6.3pt;">{p_s}</td>'
                f'<td class="mono num-hi" style="font-size:6.3pt;">{tri_quad}</td>'
            )
        lcm_trs.append(f'<tr>{"".join(cells)}</tr>')

    lcm_hdr = "".join(
        f'<th{sep_th if c > 0 else ""}>元组</th>'
        f"<th>两两 lcm</th><th>三重 | <strong>四重</strong></th>"
        for c in range(3)
    )

    body_html = f"""
<div class="panel">
  <div class="panel-head">
    <span class="panel-title">一、1–300 全部 62 个素数分组速查表</span>
    <span class="panel-note">$\\pi(30)=10,\\;\\pi(48)=\\pi(50)=15,\\;\\pi(100)=25,\\;\\pi(120)=30,\\;\\pi(150)=35,\\;\\pi(200)=46,\\;\\pi(250)=53,\\;\\pi(300)=62$</span>
  </div>
  <div class="panel-body" style="padding:1.1mm 1.5mm;">
    <table class="data-tbl sm" style="font-size:7.3pt;line-height:1.28;">
      <thead>
        <tr>
          <th style="width:10.5%;">区间</th>
          <th class="left" style="width:74.5%;">区间内全部素数（共 62 个 · 埃氏筛与容斥筛免手算）</th>
          <th style="width:7.5%;">段内</th>
          <th style="width:7.5%;">累计 $\\pi$</th>
        </tr>
      </thead>
      <tbody>{"".join(p_groups)}</tbody>
    </table>
  </div>
</div>

<div class="panel">
  <div class="panel-head">
    <span class="panel-title">二、1–100 + 20 大合数：质因子分解、$d(n)$ 与 $\\varphi(n)$</span>
    <span class="panel-note">$\\varphi(n)=n\\prod_{{p\\mid n}}(1-\\frac{{1}}{{p}})=n(1-\\frac{{1}}{{p_1}})(1-\\frac{{1}}{{p_2}})\\cdots$ · 暴力 gcd ✓</span>
  </div>
  <div class="panel-body" style="padding:1.1mm 1.4mm;display:flex;flex-direction:column;gap:1.4mm;">
    <table class="data-tbl sm" style="font-size:6.9pt;line-height:1.2;">
      <thead><tr>{nt100_hdr}</tr></thead>
      <tbody>{"".join(nt100_trs)}</tbody>
    </table>
    <table class="data-tbl sm" style="font-size:7.1pt;line-height:1.24;">
      <thead><tr>{ntlg_hdr}</tr></thead>
      <tbody>{"".join(ntlg_trs)}</tbody>
    </table>
  </div>
</div>

<div class="panel">
  <div class="panel-head">
    <span class="panel-title">三、15 组高频非互素 3–4 元组 <code>lcm</code> 容斥防踩坑表</span>
    <span class="panel-note">例：4 与 6 的公倍数周期是 $\\mathrm{{lcm}}(4,6)=12$ 而非 $24$！</span>
  </div>
  <div class="panel-body" style="padding:1.1mm 1.4mm;">
    <table class="data-tbl sm" style="font-size:7pt;line-height:1.26;">
      <thead><tr>{lcm_hdr}</tr></thead>
      <tbody>{"".join(lcm_trs)}</tbody>
    </table>
  </div>
</div>
"""
    return {
        "page_num": 29,
        "id": "p5-primes",
        "part": "part-5",
        "title": "1–300 素数 + 欧拉函数 φ(n) + lcm",
        "toc_title": "1–300 素数 + 1–100 & 大合数 φ(n) + 15 组 lcm",
        "toc_short": "62素数与π(N) · 120数分解/d/φ · 容斥lcm防坑表",
        "subtitle": "数论容斥免手算大表 · 素数筛 / 欧拉函数 / 最小公倍数",
        "body_html": body_html,
    }


# =============================================================================
# p.30 (p5-identities): 组合恒等式 12 条 + P(n,k) 大表 + 双阶乘 n!! + Stirling/Wallis
# =============================================================================

def _verify_p30_math() -> tuple[list[int], list[tuple[int, str, str]], list[Fraction], list[Fraction], list[tuple[int, int, float, float]]]:
    # 1) 验算 12 条组合恒等式（取典型值）
    for n in range(1, 9):
        assert sum(math.comb(n, k) for k in range(n + 1)) == 2 ** n
        assert sum(((-1) ** k) * math.comb(n, k) for k in range(n + 1)) == 0
        assert sum(k * math.comb(n, k) for k in range(n + 1)) == n * (2 ** (n - 1))
        assert sum((k ** 2) * math.comb(n, k) for k in range(n + 1)) == n * (n + 1) * (2 ** (n - 2))
        assert sum(math.comb(n, k) ** 2 for k in range(n + 1)) == math.comb(2 * n, n)
        for k in range(n + 1):
            assert sum(math.comb(j, k) for j in range(k, n + 1)) == math.comb(n + 1, k + 1)
    # 范德蒙卷积
    assert sum(math.comb(5, k) * math.comb(7, 4 - k) for k in range(5)) == math.comb(12, 4)

    # 2) 双阶乘正整数 0!!..15!!
    df_pos = [double_factorial_pos(n) for n in range(16)]
    assert df_pos[7] == 105 and df_pos[10] == 3840 and df_pos[15] == 2027025

    # 3) 负奇数双阶乘（标准带符号版 vs PPT2 S20 绝对值正号版）
    # 标准递推: (2k-1)!! = (2k+1)!! / (2k+1) => (-1)!!=1, (-3)!!=-1, (-5)!!=1/3, (-7)!!=-1/15, (-9)!!=1/105, (-11)!!=-1/945
    neg_odd: list[tuple[int, str, str]] = []
    cur = Fraction(1, 1)  # (-1)!! = 1
    for idx, m in enumerate((-1, -3, -5, -7, -9, -11)):
        if idx > 0:
            # m = prev - 2 => prev = m + 2; (m)!! = (m+2)!! / (m+2)
            cur = cur / Fraction(m + 2, 1)
        abs_val = Fraction(1, double_factorial_pos(abs(m) - 2)) if abs(m) >= 3 else Fraction(1, 1)
        assert abs(cur) == abs_val
        neg_odd.append((m, fmt_frac_tex(cur), fmt_frac_tex(abs_val)))

    # 4) 广义二项系数 C(1/2, k) 与 C(-1/2, k), k=0..6
    c_pos_half = [gen_binom_half(1, k) for k in range(7)]
    c_neg_half = [gen_binom_half(-1, k) for k in range(7)]
    assert c_pos_half[3] == Fraction(1, 16) and c_neg_half[3] == Fraction(-5, 16)
    assert c_pos_half[6] == Fraction(-21, 1024) and c_neg_half[6] == Fraction(231, 1024)

    # 5) Stirling 近似 n=1..10
    stirling_rows = []
    for n in range(1, 11):
        exact = math.factorial(n)
        approx = math.sqrt(2.0 * math.pi * n) * ((n / math.e) ** n)
        rel_err = (approx - exact) / exact * 100.0
        stirling_rows.append((n, exact, approx, rel_err))

    # 6) Wallis 乘积验证收敛到 pi/2
    w = 1.0
    for k in range(1, 500):
        w *= (4.0 * k * k) / ((2 * k - 1) * (2 * k + 1))
    assert abs(w - math.pi / 2.0) < 1e-3

    return df_pos, neg_odd, c_pos_half, c_neg_half, stirling_rows


def build_p30_identities() -> dict[str, Any]:
    df_pos, neg_odd, c_ph, c_nh, stirling_rows = _verify_p30_math()

    id_12 = [
        ("1", "对称律", r"$\binom{n}{k}=\binom{n}{n-k}$", r"查大 $k$ 改查 $n-k$（封底 p.32）"),
        ("2", "Pascal 递推", r"$\binom{n}{k}=\binom{n-1}{k-1}+\binom{n-1}{k}$", r"杨辉三角逐行相加"),
        ("3", "吸收 / 变步", r"$k\binom{n}{k}=n\binom{n-1}{k-1}$", r"$\binom{n}{r}\binom{r}{k}=\binom{n}{k}\binom{n-k}{r-k}$"),
        ("4", "二项式定理", r"$(x+y)^n=\sum_{k=0}^n\binom{n}{k}x^{n-k}y^k$", r"$=\binom{n}{0}x^n+\binom{n}{1}x^{n-1}y+\cdots+\binom{n}{n}y^n$（$x=y=1\Rightarrow 2^n$）"),
        ("5", "交错和", r"$\sum_{k=0}^n(-1)^k\binom{n}{k}=0\;(n\ge 1)$", r"$\binom{n}{0}-\binom{n}{1}+\binom{n}{2}-\cdots=0$（偶和=奇和=$2^{n-1}$）"),
        ("6", "带权求和", r"$\sum_{k=1}^n k\binom{n}{k}=n\cdot 2^{n-1}$", r"$1\binom{n}{1}+2\binom{n}{2}+\cdots+n\binom{n}{n}=n2^{n-1}$；$\sum k^2\binom{n}{k}=n(n+1)2^{n-2}$"),
        ("7", "曲棍球棒", r"$\sum_{j=k}^n\binom{j}{k}=\binom{n+1}{k+1}$", r"$\binom{k}{k}+\binom{k+1}{k}+\cdots+\binom{n}{k}=\binom{n+1}{k+1}$"),
        ("8", "平行求和", r"$\sum_{k=0}^m\binom{n+k}{k}=\binom{n+m+1}{m}$", r"$\binom{n}{0}+\binom{n+1}{1}+\cdots+\binom{n+m}{m}=\binom{n+m+1}{m}$"),
        ("9", "范德蒙卷积", r"$\sum_{k=0}^r\binom{m}{k}\binom{n}{r-k}=\binom{m+n}{r}$", r"$\binom{m}{0}\binom{n}{r}+\binom{m}{1}\binom{n}{r-1}+\cdots+\binom{m}{r}\binom{n}{0}=\binom{m+n}{r}$"),
        ("10", "平方和", r"$\sum_{k=0}^n\binom{n}{k}^2=\binom{2n}{n}$", r"$\binom{n}{0}^2+\binom{n}{1}^2+\cdots+\binom{n}{n}^2=\binom{2n}{n}$"),
        ("11", "多项式定理", r"$(x_1+\cdots+x_m)^n=\sum\frac{n!}{k_1!\cdots k_m!}x_1^{k_1}\cdots x_m^{k_m}$", r"三项式系数 $[x^a y^b z^c](x+y+z)^n=\frac{n!}{a!b!c!}$"),
        ("12", "二项反演", r"$g(n)=\sum_{k=0}^n\binom{n}{k}f(k)\iff f(n)=\sum_{k=0}^n(-1)^{n-k}\binom{n}{k}g(k)$", r"$f(n)=g(n)-\binom{n}{1}g(n-1)+\binom{n}{2}g(n-2)-\cdots$"),
    ]
    id_trs = "".join(
        f'<tr><td class="row-head">{r[0]}</td><td class="num-hi">{r[1]}</td>'
        f'<td class="left">{r[2]}</td><td class="left">{r[3]}</td></tr>'
        for r in id_12
    )

    # 表 2：排列数 P(n,k) (n=1..12, k=1..7)
    p_trs = []
    for n in range(1, 13):
        cells = []
        for k in range(1, 8):
            if k <= n:
                val = math.perm(n, k)
                cls = ' class="num-hi"' if k == n else ""
                cells.append(f"<td{cls}>{fmt_int(val)}</td>")
            else:
                cells.append('<td style="color:#cbd5e1;">·</td>')
        tr_cls = ' class="zebra-group"' if n in (5, 9) else ""
        p_trs.append(f'<tr{tr_cls}><td class="row-head">{n}</td>{"".join(cells)}</tr>')

    # 表 3：双阶乘正 0..15（两行横排）+ 负奇数 + C(±1/2, k)
    df_pos_top = "".join(f"<th>{n}!!</th>" for n in range(8))
    df_pos_top_v = "".join(f"<td>{fmt_int(df_pos[n])}</td>" for n in range(8))
    df_pos_bot = "".join(f"<th>{n}!!</th>" for n in range(8, 16))
    df_pos_bot_v = "".join(f"<td>{fmt_int(df_pos[n])}</td>" for n in range(8, 16))

    neg_hdr = "".join(f"<th>$({m})!!$</th>" for m, _, _ in neg_odd)
    neg_std = "".join(f'<td class="num-hi">${s}$</td>' for _, s, _ in neg_odd)
    neg_ppt = "".join(f"<td>${p}$</td>" for _, _, p in neg_odd)

    gb_hdr = "".join(f"<th>$k={k}$</th>" for k in range(7))
    gb_p = "".join(f"<td>${fmt_frac_tex(c_ph[k])}$</td>" for k in range(7))
    gb_m = "".join(f"<td>${fmt_frac_tex(c_nh[k])}$</td>" for k in range(7))

    # 表 4：Stirling n=1..10（两栏紧凑 5+5 行）
    st_trs = []
    for i in range(5):
        n1, ex1, ap1, er1 = stirling_rows[i]
        n2, ex2, ap2, er2 = stirling_rows[i + 5]
        st_trs.append(
            f"<tr>"
            f'<td class="row-head">{n1}</td><td>{fmt_int(ex1)}</td><td>{ap1:,.1f}</td><td>{er1:+.2f}%</td>'
            f'<td class="row-head" style="border-left:1.2pt solid var(--accent);">{n2}</td>'
            f"<td>{fmt_int(ex2)}</td><td>{ap2:,.0f}</td><td>{er2:+.2f}%</td>"
            f"</tr>"
        )

    body_html = f"""
<div class="panel">
  <div class="panel-head">
    <span class="panel-title">一、12 条必背组合恒等式（全部同步保留标准 $\\sum$ 符号与逐项展开）</span>
    <span class="panel-note">均经 Python 数值恒等校验 ✓</span>
  </div>
  <div class="panel-body" style="padding:1.1mm 1.5mm;">
    <table class="data-tbl sm" style="font-size:7.2pt;line-height:1.28;">
      <thead>
        <tr>
          <th style="width:3.5%;">#</th>
          <th style="width:11%;">名称</th>
          <th class="left" style="width:37.5%;">标准公式</th>
          <th class="left" style="width:48%;">逐项展开 / 考场秒用备注</th>
        </tr>
      </thead>
      <tbody>{id_trs}</tbody>
    </table>
  </div>
</div>

<div class="panel">
  <div class="panel-head">
    <span class="panel-title">二、排列数 $P(n,k)=\\dfrac{{n!}}{{(n-k)!}}=n(n-1)\\cdots(n-k+1)$ 速查大表（$n=1..12,\\;k=1..7$）</span>
    <span class="panel-note">粗体对角线为 $P(n,n)=n!$</span>
  </div>
  <div class="panel-body" style="padding:1.1mm 1.5mm;">
    <table class="data-tbl sm" style="font-size:7.5pt;line-height:1.26;">
      <thead>
        <tr>
          <th style="width:6%;">$n\\setminus k$</th>
          <th>$k=1$</th><th>$k=2$</th><th>$k=3$</th><th>$k=4$</th><th>$k=5$</th><th>$k=6$</th><th>$k=7$</th>
        </tr>
      </thead>
      <tbody>{"".join(p_trs)}</tbody>
    </table>
  </div>
</div>

<div class="grid-2" style="gap:1.8mm;">
  <div class="panel">
    <div class="panel-head">
      <span class="panel-title">三、PPT 2 S20 双阶乘 $n!!$（含负奇数）+ $\\binom{{\\pm 1/2}}{{k}}$</span>
    </div>
    <div class="panel-body" style="padding:1.1mm 1.4mm;display:flex;flex-direction:column;gap:1.3mm;">
      <table class="data-tbl sm" style="font-size:6.9pt;">
        <thead><tr>{df_pos_top}</tr></thead>
        <tbody><tr>{df_pos_top_v}</tr></tbody>
        <thead><tr>{df_pos_bot}</tr></thead>
        <tbody><tr>{df_pos_bot_v}</tr></tbody>
      </table>
      <table class="data-tbl sm" style="font-size:6.9pt;">
        <thead><tr><th style="width:24%;">负奇数定义</th>{neg_hdr}</tr></thead>
        <tbody>
          <tr><td class="row-head">标准带符号版</td>{neg_std}</tr>
          <tr class="collide-row"><td class="row-head">PPT2 S20 绝对值</td>{neg_ppt}</tr>
        </tbody>
      </table>
      <div style="font-size:6.8pt;color:#9f1239;line-height:1.3;">
        <span class="badge-warn">注意差异</span>标准递推 $(2k-1)!!=\\frac{{(2k+1)!!}}{{2k+1}}$ 带正负交替；PPT 2 S20 原文定义为“绝对值小于 $|n|$ 的负奇数绝对值积之倒数”，如 $(-7)!!=\\frac{{1}}{{|-5|\\cdot|-3|\\cdot|-1|}}=\\frac{{1}}{{15}}$（无负号）。
      </div>
      <table class="data-tbl sm" style="font-size:6.9pt;">
        <thead><tr><th>广义二项式</th>{gb_hdr}</tr></thead>
        <tbody>
          <tr><td class="row-head">$\\binom{{1/2}}{{k}}$</td>{gb_p}</tr>
          <tr><td class="row-head">$\\binom{{-1/2}}{{k}}$</td>{gb_m}</tr>
        </tbody>
      </table>
    </div>
  </div>
  <div class="panel">
    <div class="panel-head">
      <span class="panel-title">四、PPT 1 Stirling 近似（$n=1..10$）+ Wallis 乘积</span>
    </div>
    <div class="panel-body" style="padding:1.1mm 1.4mm;display:flex;flex-direction:column;gap:1.4mm;">
      <div class="formula-strip" style="padding:1.1mm 1.5mm;font-size:7.5pt;">
        <strong>Stirling 公式：</strong>$n!\\sim\\sqrt{{2\\pi n}}\\left(\\dfrac{{n}}{{e}}\\right)^n$（精修乘 $e^{{\\frac{{1}}{{12n}}}}$，相对误差 $\\approx -\\frac{{1}}{{12n}}$）。
      </div>
      <table class="data-tbl sm" style="font-size:7pt;">
        <thead>
          <tr>
            <th>$n$</th><th>$n!$ 精确</th><th>Stirling</th><th>误差</th>
            <th style="border-left:1.2pt solid var(--accent);">$n$</th><th>$n!$ 精确</th><th>Stirling</th><th>误差</th>
          </tr>
        </thead>
        <tbody>{"".join(st_trs)}</tbody>
      </table>
      <div class="callout gold" style="padding:1.2mm 1.5mm;font-size:7.4pt;line-height:1.4;">
        <strong>Wallis 乘积（标准 $\\prod$ + 逐项展开 + 双阶乘版）：</strong><br>
        $\\dfrac{{\\pi}}{{2}}=\\prod\\limits_{{k=1}}^{{\\infty}}\\dfrac{{(2k)^2}}{{(2k-1)(2k+1)}}
        =\\dfrac{{2\\cdot 2}}{{1\\cdot 3}}\\cdot\\dfrac{{4\\cdot 4}}{{3\\cdot 5}}\\cdot\\dfrac{{6\\cdot 6}}{{5\\cdot 7}}\\cdots
        =\\lim\\limits_{{k\\to\\infty}}\\dfrac{{[(2k)!!]^2}}{{(2k-1)!!(2k+1)!!}}$。
      </div>
    </div>
  </div>
</div>
"""
    return {
        "page_num": 30,
        "id": "p5-identities",
        "part": "part-5",
        "title": "12 恒等式 + P(n,k) + 双阶乘/Stirling",
        "toc_title": "组合恒等式 12 条 + P(n,k) + 双阶乘 + Stirling/Wallis",
        "toc_short": "含逐项展开 · 负奇数n!!两口径 · 广义二项式",
        "subtitle": "必背恒等式 · 排列大表 · PPT 2 双阶乘 · Wallis",
        "body_html": body_html,
    }


# =============================================================================
# p.31 (p5-powers): 幂次大字速查矩阵 m^n (m=2..12, n=1..10) + 常用速算辅助
# =============================================================================

def build_p31_powers() -> dict[str, Any]:
    # 1) m^n 矩阵 (m=2..12, n=1..10)
    pow_trs = []
    for m in range(2, 13):
        cells = []
        for n in range(1, 11):
            val = m ** n
            assert val == int(round(pow(m, n)))
            cls = ' class="num-hi"' if n in (3, 5, 10) else ""
            cells.append(f"<td{cls}>{fmt_int(val)}</td>")
        tr_cls = ' class="zebra-group"' if m in (5, 10) else ""
        pow_trs.append(f'<tr{tr_cls}><td class="row-head">{m}</td>{"".join(cells)}</tr>')

    # 2) C(n,2), C(n,3), C(n,4) 速查条 (n=2..25 分两段: 2..13 与 14..25)
    def _comb234_tbl(n_start: int, n_end: int) -> str:
        ns = list(range(n_start, n_end + 1))
        hdr = "".join(f"<th>{n}</th>" for n in ns)
        r2 = "".join(f"<td>{fmt_int(math.comb(n, 2))}</td>" for n in ns)
        r3 = "".join(f"<td>{fmt_int(math.comb(n, 3)) if n >= 3 else '·'}</td>" for n in ns)
        r4 = "".join(f"<td>{fmt_int(math.comb(n, 4)) if n >= 4 else '·'}</td>" for n in ns)
        return (
            '<table class="data-tbl" style="font-size:7.8pt;line-height:1.32;">'
            f'<thead><tr><th style="width:8.5%;">$n$</th>{hdr}</tr></thead>'
            "<tbody>"
            f'<tr><td class="row-head">$\\binom{{n}}{{2}}$</td>{r2}</tr>'
            f'<tr><td class="row-head">$\\binom{{n}}{{3}}$</td>{r3}</tr>'
            f'<tr><td class="row-head">$\\binom{{n}}{{4}}$</td>{r4}</tr>'
            "</tbody></table>"
        )

    # 3) Cayley 标号树 n^{n-2} (n=1..10) 与常见容斥大数差 m^n - m(m-1)^n
    cayley_hdr = "".join(f"<th>$n={n}$</th>" for n in range(1, 11))
    cayley_vals = "".join(
        f'<td class="num-hi">{fmt_int(1 if n <= 2 else n ** (n - 2))}</td>'
        for n in range(1, 11)
    )

    # 4) 常见阶乘比值 n!/k! 与满射容斥前两项 m^n - m(m-1)^n (n=5,6,7,8; m=3..6)
    ratio_items = [
        ("6!/3!", 6 * 5 * 4),
        ("7!/3!", 7 * 6 * 5 * 4),
        ("7!/4!", 7 * 6 * 5),
        ("8!/4!", 8 * 7 * 6 * 5),
        ("8!/5!", 8 * 7 * 6),
        ("9!/5!", 9 * 8 * 7 * 6),
        ("9!/6!", 9 * 8 * 7),
        ("10!/6!", 10 * 9 * 8 * 7),
        ("10!/7!", 10 * 9 * 8),
        ("11!/8!", 11 * 10 * 9),
        ("12!/8!", 12 * 11 * 10 * 9),
        ("12!/9!", 12 * 11 * 10),
    ]
    for label, v in ratio_items:
        a, b = [int(x.replace("!", "")) for x in label.split("/")]
        assert v == math.factorial(a) // math.factorial(b)

    ratio_rows_l = ratio_items[:6]
    ratio_rows_r = ratio_items[6:]
    ratio_trs = "".join(
        f'<tr><td class="row-head">{l[0]}</td><td class="num-hi">{fmt_int(l[1])}</td>'
        f'<td class="row-head" style="border-left:1.2pt solid var(--accent);">{r[0]}</td>'
        f'<td class="num-hi">{fmt_int(r[1])}</td></tr>'
        for l, r in zip(ratio_rows_l, ratio_rows_r)
    )

    # 容斥大数差值表：D(m,n) = m^n - m(m-1)^n，并附完整满射 onto(n,m) 校验
    pie_trs = []
    for n in (5, 6, 7, 8, 9):
        cells = []
        for m in (3, 4, 5, 6):
            # 完整满射数 sum_{j=0}^m (-1)^j C(m,j) (m-j)^n
            onto = sum(((-1) ** j) * math.comb(m, j) * ((m - j) ** n) for j in range(m + 1))
            cells.append(f"<td>{fmt_int(onto)}</td>")
        pie_trs.append(f'<tr><td class="row-head">$n={n}$</td>{"".join(cells)}</tr>')

    body_html = f"""
<div class="panel">
  <div class="panel-head">
    <span class="panel-title">一、无计算器救命幂次大字速查矩阵 $m^n$（$m=2\\text{{–}}12,\\;n=1\\text{{–}}10$，千分位清晰分组）</span>
    <span class="panel-note">容斥 $m^n$ / 满射 / 涂色 / 样本空间直接抄数</span>
  </div>
  <div class="panel-body" style="padding:1.4mm 1.5mm;">
    <table class="data-tbl lg" style="font-size:7.9pt;line-height:1.42;">
      <thead>
        <tr>
          <th style="width:4.6%;padding:1.2mm 0.5mm;">$m\\setminus n$</th>
          <th style="padding:1.2mm 0.5mm;">$n=1$</th>
          <th style="padding:1.2mm 0.5mm;">$n=2$</th>
          <th style="padding:1.2mm 0.5mm;">$n=3$</th>
          <th style="padding:1.2mm 0.5mm;">$n=4$</th>
          <th style="padding:1.2mm 0.5mm;">$n=5$</th>
          <th style="padding:1.2mm 0.5mm;">$n=6$</th>
          <th style="padding:1.2mm 0.5mm;">$n=7$</th>
          <th style="padding:1.2mm 0.5mm;">$n=8$</th>
          <th style="padding:1.2mm 0.5mm;">$n=9$</th>
          <th style="padding:1.2mm 0.5mm;">$n=10$</th>
        </tr>
      </thead>
      <tbody>{"".join(pow_trs)}</tbody>
    </table>
  </div>
</div>

<div class="panel">
  <div class="panel-head">
    <span class="panel-title">二、超高频组合数 $\\binom{{n}}{{2}},\\;\\binom{{n}}{{3}},\\;\\binom{{n}}{{4}}$ 免手算速查条（$n=2\\text{{–}}25$）</span>
    <span class="panel-note">鸽巢行对 $\\binom{{r}}{{2}}$ · 隔板法 · 4 骰容斥直接秒查</span>
  </div>
  <div class="panel-body" style="padding:1.3mm 1.5mm;display:flex;flex-direction:column;gap:1.5mm;">
    {_comb234_tbl(2, 13)}
    {_comb234_tbl(14, 25)}
  </div>
</div>

<div class="panel">
  <div class="panel-head">
    <span class="panel-title">三、Cayley 标号树总数 $T_n = n^{{n-2}}$（$n=1\\text{{–}}10$）</span>
    <span class="panel-note">Prüfer 码长 $n-2$ · $k$ 棵标号森林 $k n^{{n-k-1}}$</span>
  </div>
  <div class="panel-body" style="padding:1.2mm 1.5mm;">
    <table class="data-tbl" style="font-size:8.2pt;">
      <thead><tr><th style="width:9%;">阶数</th>{cayley_hdr}</tr></thead>
      <tbody><tr><td class="row-head">$n^{{n-2}}$</td>{cayley_vals}</tr></tbody>
    </table>
  </div>
</div>

<div class="grid-2" style="gap:1.8mm;">
  <div class="panel">
    <div class="panel-head">
      <span class="panel-title">四、高频阶乘比值 $n!/k!$ 速查（多项式/排列化简）</span>
    </div>
    <div class="panel-body" style="padding:1.3mm 1.5mm;">
      <table class="data-tbl" style="font-size:8pt;line-height:1.36;">
        <thead>
          <tr><th>比值</th><th>精确值</th><th style="border-left:1.2pt solid var(--accent);">比值</th><th>精确值</th></tr>
        </thead>
        <tbody>{ratio_trs}</tbody>
      </table>
    </div>
  </div>
  <div class="panel">
    <div class="panel-head">
      <span class="panel-title">五、满射容斥 $m!S(n,m)=\\sum_{{j=0}}^m(-1)^j\\binom{{m}}{{j}}(m-j)^n$</span>
    </div>
    <div class="panel-body" style="padding:1.3mm 1.5mm;">
      <table class="data-tbl" style="font-size:8pt;line-height:1.38;">
        <thead>
          <tr><th>球 $n\\setminus$盒 $m$</th><th>$m=3$</th><th>$m=4$</th><th>$m=5$</th><th>$m=6$</th></tr>
        </thead>
        <tbody>{"".join(pie_trs)}</tbody>
      </table>
      <div style="font-size:7.3pt;color:#475569;margin-top:1.1mm;">
        逐项展开：$m^n-\\binom{{m}}{{1}}(m-1)^n+\\binom{{m}}{{2}}(m-2)^n-\\cdots$；配表一幂次直接手算任意容斥！
      </div>
    </div>
  </div>
</div>

<div class="callout gold" style="padding:1.3mm 2mm;font-size:7.6pt;">
  <strong>★ 考场大数手算避错口诀：</strong>① 算容斥 $m^n-\\binom{{m}}{{1}}(m-1)^n+\\cdots$ 时，<strong>先把全部正项相加、全部负项相加，最后只做 1 次大数减法</strong>；② 查 $m^n$ 先对准千分位逗号再竖式对齐；③ 满射答案必被 $m!$ 整除（如 $m=4$ 必被 24 整除，$m=5$ 末尾必为 0 且被 120 整除），1 秒自检！
</div>
"""
    return {
        "page_num": 31,
        "id": "p5-powers",
        "part": "part-5",
        "title": "幂次大字矩阵 m^n + 高频速算",
        "toc_title": "幂次大字矩阵 m^n (m=2..12, n=1..10) + 速算补给",
        "toc_short": "全千分位 · C(n,2..4) n≤25 · Cayley树 · 满射容斥",
        "subtitle": "无计算器考场救命表 · 幂次 / 组合数 / Cayley 树",
        "body_html": body_html,
    }


# =============================================================================
# p.32 (p5-backcover, is_backcover=True): ★ 黄金封底 · 翻面免掀书纸质计算器
# =============================================================================

def build_p32_backcover() -> dict[str, Any]:
    # 校验杨辉三角全部值与行和 2^n
    pascal_trs = []
    for n in range(21):
        row_sum = 0
        for k in range(n + 1):
            row_sum += math.comb(n, k)
        assert row_sum == 2 ** n

        cells = []
        for k in range(11):
            if k <= n:
                v = math.comb(n, k)
                is_central = (n == 2 * k)
                cls = ' class="num-hi" style="background:#ffedd5 !important;"' if is_central else ""
                cells.append(f"<td{cls}>{fmt_int(v)}</td>")
            else:
                cells.append('<td style="color:#e2e8f0;">·</td>')
        tr_cls = ' class="zebra-group"' if n in (5, 10, 15, 20) else ""
        pascal_trs.append(
            f"<tr{tr_cls}>"
            f'<td class="row-head">{n}</td>'
            f'{"".join(cells)}'
            f'<td class="row-head" style="border-left:1pt solid var(--accent);">{n}</td>'
            f'<td class="num-hi">{fmt_int(2 ** n)}</td>'
            f"</tr>"
        )

    # 阶乘 0!–12!（两行大字块：0!–6! 与 7!–12!）
    fac_top = [(n, math.factorial(n)) for n in range(0, 7)]
    fac_bot = [(n, math.factorial(n)) for n in range(7, 13)]
    assert fac_bot[-1][1] == 479001600

    fac_top_cells = "".join(
        f'<td style="padding:1.6mm 1mm;"><div style="font-size:7.6pt;color:#9a3412;font-weight:800;">{n}!</div>'
        f'<div style="font-size:10pt;font-weight:900;color:#0f172a;">{fmt_int(v)}</div></td>'
        for n, v in fac_top
    )
    fac_bot_cells = "".join(
        f'<td style="padding:1.6mm 1mm;"><div style="font-size:7.6pt;color:#9a3412;font-weight:800;">{n}!</div>'
        f'<div style="font-size:9.6pt;font-weight:900;color:#9a3412;">{fmt_int(v)}</div></td>'
        for n, v in fac_bot
    ) + '<td style="background:#fffbeb;padding:1.6mm 0.8mm;"><div style="font-size:7.4pt;color:#92400e;font-weight:800;">对称律</div><div style="font-size:8.4pt;font-weight:900;color:#78350f;">$k&gt;10\\to n-k$</div></td>'

    # 2^0..2^16（两段）与 3^1..3^10
    p2_a_h = "".join(f"<th>$2^{{{k}}}$</th>" for k in range(0, 9))
    p2_a_v = "".join(f'<td class="num-hi">{fmt_int(2 ** k)}</td>' for k in range(0, 9))
    p2_b_h = "".join(f"<th>$2^{{{k}}}$</th>" for k in range(9, 17)) + "<th>$2^{20}$</th>"
    p2_b_v = "".join(f'<td class="num-hi">{fmt_int(2 ** k)}</td>' for k in range(9, 17)) + f'<td style="background:#ffedd5;font-weight:900;color:#9a3412;">{fmt_int(2 ** 20)}</td>'

    p3_h = "".join(f"<th>$3^{{{k}}}$</th>" for k in range(1, 11))
    p3_v = "".join(f'<td class="num-hi">{fmt_int(3 ** k)}</td>' for k in range(1, 11))

    body_html = f"""
<div class="backcover-banner" style="padding:2.6mm 4mm;">
  <div>
    <h2 style="font-size:13pt;">★ 黄金封底 · 翻面即用纸质计算器（$\\binom{{n}}{{k}}=\\binom{{n}}{{n-k}}$）</h2>
    <div class="sub" style="font-size:8.2pt;">双面装订背面常驻 · 无需掀页直查杨辉三角 $n\\le 20$、阶乘 $0!\\text{{–}}12!$ 与 $2^k / 3^k$ 超高频幂次</div>
  </div>
  <div style="text-align:right;font-size:8.2pt;font-weight:800;background:rgba(255,255,255,0.2);padding:1.4mm 2.6mm;border-radius:1.4mm;white-space:nowrap;">
    第 32 / 32 页 · 封底
  </div>
</div>

<div class="panel">
  <div class="panel-head">
    <span class="panel-title" style="font-size:9pt;">一、超大字完整杨辉三角 $\\binom{{n}}{{k}}$ 矩阵（$n=0\\text{{–}}20,\\;k=0\\text{{–}}10$；$k&gt;10$ 用 $\\binom{{n}}{{n-k}}$ 秒查！）</span>
    <span class="panel-note">橙底为中心二项式 $\\binom{{2m}}{{m}}$ · 双侧标 $n$ 防串行</span>
  </div>
  <div class="panel-body" style="padding:1.3mm 1.4mm;">
    <table class="data-tbl lg" style="font-size:8.1pt;line-height:1.44;">
      <thead>
        <tr>
          <th style="width:3.8%;padding:1.2mm 0.5mm;">$n$</th>
          <th style="padding:1.2mm 0.5mm;">$k=0$</th><th style="padding:1.2mm 0.5mm;">$k=1$</th>
          <th style="padding:1.2mm 0.5mm;">$k=2$</th><th style="padding:1.2mm 0.5mm;">$k=3$</th>
          <th style="padding:1.2mm 0.5mm;">$k=4$</th><th style="padding:1.2mm 0.5mm;">$k=5$</th>
          <th style="padding:1.2mm 0.5mm;">$k=6$</th><th style="padding:1.2mm 0.5mm;">$k=7$</th>
          <th style="padding:1.2mm 0.5mm;">$k=8$</th><th style="padding:1.2mm 0.5mm;">$k=9$</th>
          <th style="padding:1.2mm 0.5mm;">$k=10$</th>
          <th style="width:3.8%;border-left:1pt solid var(--accent);padding:1.2mm 0.5mm;">$n$</th>
          <th style="width:11%;padding:1.2mm 0.5mm;">行和 $2^n$</th>
        </tr>
      </thead>
      <tbody>{"".join(pascal_trs)}</tbody>
    </table>
  </div>
</div>

<div class="panel">
  <div class="panel-head">
    <span class="panel-title" style="font-size:9pt;">二、阶乘大字速查条 $0!\\text{{–}}12!$（错排 / 棋盘容斥 / 康托展开直接抄数）</span>
    <span class="panel-note">速记：$10!=362.88$万 · $12!\\approx 4.79$亿</span>
  </div>
  <div class="panel-body" style="padding:1.2mm 1.4mm;">
    <table class="data-tbl" style="table-layout:fixed;">
      <tbody>
        <tr>{fac_top_cells}</tr>
        <tr>{fac_bot_cells}</tr>
      </tbody>
    </table>
  </div>
</div>

<div class="panel">
  <div class="panel-head">
    <span class="panel-title" style="font-size:9pt;">三、超高频幂次大字速查条：$2^0\\text{{–}}2^{{16}}$（+$2^{{20}}$）与 $3^1\\text{{–}}3^{{10}}$</span>
    <span class="panel-note">子集数 / 汉诺塔 $2^n-1$ / 3色涂色 / 容斥速算</span>
  </div>
  <div class="panel-body" style="padding:1.2mm 1.4mm;display:flex;flex-direction:column;gap:1.5mm;">
    <table class="data-tbl lg" style="font-size:8.6pt;table-layout:fixed;">
      <thead><tr>{p2_a_h}</tr></thead>
      <tbody><tr>{p2_a_v}</tr></tbody>
      <thead><tr>{p2_b_h}</tr></thead>
      <tbody><tr>{p2_b_v}</tr></tbody>
    </table>
    <table class="data-tbl lg" style="font-size:8.6pt;table-layout:fixed;">
      <thead><tr>{p3_h}</tr></thead>
      <tbody><tr>{p3_v}</tr></tbody>
    </table>
  </div>
</div>

<div class="callout gold" style="padding:1.3mm 2mm;font-size:7.6pt;">
  <strong>★ 封底一秒急救常量：</strong>
  错排 $D_1=0,\\;D_2=1,\\;D_3=2,\\;D_4=9,\\;D_5=44,\\;D_6=265,\\;D_7=1,854,\\;D_8=14,833$ ｜
  Catalan $C_3=5,\\;C_4=14,\\;C_5=42,\\;C_6=132,\\;C_7=429,\\;C_8=1,430$ ｜
  Bell $B_4=15,\\;B_5=52,\\;B_6=203$
</div>
"""
    return {
        "page_num": 32,
        "id": "p5-backcover",
        "part": "part-5",
        "title": "黄金封底 · 超大字杨辉三角 + 阶乘 + 2^k/3^k",
        "toc_title": "黄金封底 · 超大字杨辉三角 + 0!–12! + 2^k/3^k",
        "toc_short": "翻面免掀书纸质计算器 · C(n,k) n≤20",
        "subtitle": "翻面免掀书纸质计算器",
        "is_backcover": True,
        "body_html": body_html,
    }


# =============================================================================
# 统一导出接口与命令行自测
# =============================================================================

def generate_pages() -> list[dict[str, Any]]:
    pages = [
        build_p23_dice_coins(),
        build_p24_bounded_ogf(),
        build_p25_recur(),
        build_p26_digit_fib(),
        build_p27_ramsey(),
        build_p28_pigeon(),
        build_p29_primes(),
        build_p30_identities(),
        build_p31_powers(),
        build_p32_backcover(),
    ]
    nums = [int(p["page_num"]) for p in pages]
    assert nums == list(range(23, 33)), f"页码必须严格为 23..32，实际={nums}"
    assert sum(1 for p in pages if p.get("is_backcover")) == 1 and pages[-1].get("is_backcover") is True
    for p in pages:
        for req in ("page_num", "id", "part", "title", "toc_title", "toc_short", "subtitle", "body_html"):
            assert req in p and p[req], f"p.{p.get('page_num')} 缺少字段 {req}"
    return pages


if __name__ == "__main__":
    out_pages = generate_pages()
    print(f"✅ gen_part4_part5.py 自测通过：共 {len(out_pages)} 页（p.{out_pages[0]['page_num']}–{out_pages[-1]['page_num']}），全部数学 assert 100% 校验无误！")
    for pg in out_pages:
        bc = " [★黄金封底]" if pg.get("is_backcover") else ""
        print(f"  p.{pg['page_num']:2d} | {pg['part']} | {pg['id']:16s} | {pg['title']}{bc}")
