#!/usr/bin/env python3
"""生成《组合数学 2023 真题超详精解与五大盲区押题补丁》p.10–p.16（20 道高危升级改题 + 黄金封底）。

兼容 Python 3.9+；直接运行本文件将对 P01–P20 全部中间量与最终答案执行独立暴力/精确 assert 校验。
"""

from __future__ import annotations

from collections import Counter, defaultdict
import itertools
import math
from typing import Any


def _pcard(
    pid: str,
    title: str,
    tag: str,
    ans: str,
    stmt: str,
    steps: str,
    check: str = "",
    check_warn: bool = False,
) -> str:
    chk_cls = "p-check warn" if check_warn else "p-check"
    chk_html = f'<div class="{chk_cls}">{check}</div>' if check else ""
    return (
        f'<article class="pcard">'
        f'<div class="pcard-head">'
        f'<div class="pcard-head-l">'
        f'<span class="pid-chip">{pid}</span>'
        f'<span class="ptitle">{title}</span>'
        f'<span class="ptag">{tag}</span>'
        f'</div>'
        f'<div class="pans-box">{ans}</div>'
        f'</div>'
        f'<div class="pcard-body">'
        f'<div class="p-stmt">{stmt}</div>'
        f'<div class="p-steps">{steps}</div>'
        f'{chk_html}'
        f'</div>'
        f'</article>'
    )


def _svg_board(
    rows: list[str],
    cols: list[str],
    shaded: dict[tuple[int, int], str],
    cell: int = 17,
    block_boxes: list[tuple[int, int, int, int, str]] | None = None,
) -> str:
    """生成紧凑禁位棋盘矢量图（SVG 处于 KaTeX ignoredTags 内，不触发公式解析）。"""
    ox, oy = 18, 16
    w = ox + len(cols) * cell + 4
    h = oy + len(rows) * cell + 4
    parts = [
        f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" '
        f'style="display:block;flex:0 0 auto;">'
    ]
    for j, c in enumerate(cols):
        cx = ox + j * cell + cell / 2
        parts.append(
            f'<text x="{cx:.1f}" y="11" text-anchor="middle" font-size="8.5" '
            f'font-weight="700" fill="#0f172a">{c}</text>'
        )
    for i, r in enumerate(rows):
        cy = oy + i * cell + cell / 2 + 3
        parts.append(
            f'<text x="{ox - 4}" y="{cy:.1f}" text-anchor="end" font-size="8.5" '
            f'font-weight="700" fill="#0f172a">{r}</text>'
        )
        for j in range(len(cols)):
            x = ox + j * cell
            y = oy + i * cell
            fill = shaded.get((i, j), "#ffffff")
            parts.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" '
                f'fill="{fill}" stroke="#94a3b8" stroke-width="0.7"/>'
            )
            if (i, j) in shaded:
                parts.append(
                    f'<text x="{x + cell / 2:.1f}" y="{y + cell / 2 + 3:.1f}" '
                    f'text-anchor="middle" font-size="8.5" font-weight="800" fill="#9f1239">×</text>'
                )
    if block_boxes:
        for r0, c0, nr, nc, stroke in block_boxes:
            x = ox + c0 * cell
            y = oy + r0 * cell
            parts.append(
                f'<rect x="{x}" y="{y}" width="{nc * cell}" height="{nr * cell}" '
                f'fill="none" stroke="{stroke}" stroke-width="1.6" stroke-dasharray="2.5,1.5"/>'
            )
    parts.append("</svg>")
    return "".join(parts)


def _svg_android_lock() -> str:
    """生成安卓九宫格 8 条过中点禁对示意图（4 红过 5 + 4 蓝过边中点）。"""
    coords = {
        1: (22, 22), 2: (62, 22), 3: (102, 22),
        4: (22, 62), 5: (62, 62), 6: (102, 62),
        7: (22, 102), 8: (62, 102), 9: (102, 102),
    }
    red_pairs = [(1, 9), (3, 7), (2, 8), (4, 6)]
    blue_pairs = [(1, 3), (1, 7), (3, 9), (7, 9)]
    parts = [
        '<svg width="124" height="142" viewBox="0 0 124 142" xmlns="http://www.w3.org/2000/svg" '
        'style="display:block;flex:0 0 auto;background:#f8fafc;border:0.7pt solid #cbd5e1;border-radius:4px;">'
    ]
    for a, b in red_pairs:
        x1, y1 = coords[a]
        x2, y2 = coords[b]
        parts.append(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
            f'stroke="#be123c" stroke-width="1.3" stroke-dasharray="3,2"/>'
        )
    for a, b in blue_pairs:
        x1, y1 = coords[a]
        x2, y2 = coords[b]
        parts.append(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
            f'stroke="#1d4ed8" stroke-width="1.5" stroke-dasharray="3,2"/>'
        )
    for k, (x, y) in coords.items():
        if k == 5:
            fill, stroke, tcol = "#be123c", "#881337", "#ffffff"
        elif k in (1, 3, 7, 9):
            fill, stroke, tcol = "#ccfbf1", "#0f766e", "#0f172a"
        else:
            fill, stroke, tcol = "#dbeafe", "#1d4ed8", "#0f172a"
        parts.append(
            f'<circle cx="{x}" cy="{y}" r="10.5" fill="{fill}" stroke="{stroke}" stroke-width="1.3"/>'
            f'<text x="{x}" y="{y + 3.5}" text-anchor="middle" font-size="9.5" '
            f'font-weight="800" fill="{tcol}">{k}</text>'
        )
    parts.append(
        '<text x="62" y="125" text-anchor="middle" font-size="7.2" font-weight="700" fill="#be123c">红虚4对: 过5禁直连</text>'
        '<text x="62" y="136" text-anchor="middle" font-size="7.2" font-weight="700" fill="#1d4ed8">蓝虚4对: 过2/4/6/8禁直连</text>'
        '</svg>'
    )
    return "".join(parts)


# =============================================================================
# Page 10: P01–P04 (2023 题 01 & 题 02 升级改题)
# =============================================================================
def _build_p10() -> dict[str, Any]:
    svg_p01 = _svg_board(
        rows=["甲", "乙", "丙", "丁", "戊"],
        cols=["音", "美", "舞", "体", "棋"],
        shaded={
            (0, 0): "#ffe4e6", (0, 1): "#ffe4e6",
            (1, 1): "#ffe4e6", (1, 2): "#ffe4e6",
            (2, 2): "#ffe4e6",
            (3, 3): "#fef3c7", (3, 4): "#fef3c7",
            (4, 3): "#fef3c7",
        },
        cell=17,
        block_boxes=[(0, 0, 3, 3, "#be123c"), (3, 3, 2, 2, "#d97706")],
    )
    p01 = _pcard(
        pid="P01",
        title="5 人 5 社团分块棋盘禁位（式 6.4 乘积展开）",
        tag="题 01 升级① · 分块棋盘多项式",
        ans="答：20 种",
        stmt=(
            r"甲、乙、丙、丁、戊 5 位同学分别分配到音、美、舞、体、棋 5 个社团（每社团 1 人）。"
            r"禁区：甲禁$\{\text{音,美}\}$、乙禁$\{\text{美,舞}\}$、丙禁$\{\text{舞}\}$；"
            r"丁禁$\{\text{体,棋}\}$、戊禁$\{\text{体}\}$。求合法分配方案数。"
        ),
        steps=(
            f'<div class="p-split">{svg_p01}<div>'
            r"<p><strong>① 分块识别</strong>：禁格裂为互不同行同列的两个独立阶梯块："
            r"左上 $3\times 3$ 块 $B_1$ 构成 5 格链 $P_5$；右下 $2\times 2$ 块 $B_2$ 构成 3 格链 $P_3$。</p>"
            r"<p><strong>② 各块棋盘多项式</strong>："
            r"$R(B_1)=1+5x+6x^2+x^3$（1 车 5 格；2 车 $\binom{5}{2}-4=6$ 种：甲音配乙美/乙舞/丙舞、甲美配乙舞/丙舞、乙美配丙舞；3 车仅对角(甲音,乙美,丙舞) 1 种）；"
            r"$R(B_2)=1+3x+x^2$（1 车 3 格；2 车仅(丁棋,戊体) 1 种）。</p>"
            r"<p><strong>③ 式 (6.4) 分块手乘逐项展开</strong>："
            r"$R(B)=R(B_1)R(B_2)=(1+5x+6x^2+x^3)(1+3x+x^2)$"
            r"$=1+(5+3)x+(6+15+1)x^2+(1+18+5)x^3+(3+6)x^4+x^5$"
            r"$=1+8x+22x^2+24x^3+9x^4+x^5$。</p>"
            "</div></div>"
            r"<p style='margin-top:0.5mm;'><strong>④ 容斥公式 $N_0=\sum_{k=0}^{5}(-1)^k r_k(5-k)!$ 逐项代入核表</strong>：</p>"
            '<table class="data-tbl xs" style="margin:0.3mm 0 0 0;">'
            "<thead><tr><th>禁车数 $k$</th><th>$k=0$</th><th>$k=1$</th><th>$k=2$</th><th>$k=3$</th><th>$k=4$</th><th>$k=5$</th><th>总计 $N_0$</th></tr></thead>"
            "<tbody>"
            "<tr><td class=\"row-head\">$(-1)^k r_k \\cdot (5-k)!$</td>"
            "<td>$+1\\times 120$</td><td>$-8\\times 24$</td><td>$+22\\times 6$</td><td>$-24\\times 2$</td><td>$+9\\times 1$</td><td>$-1\\times 1$</td>"
            "<td class=\"num-hi\">正和 $261$</td></tr>"
            "<tr><td class=\"row-head\">本项精确值</td>"
            "<td>$+120$</td><td>$-192$</td><td>$+132$</td><td>$-48$</td><td>$+9$</td><td>$-1$</td>"
            "<td class=\"red-hi\">$261-241=\\mathbf{20}$</td></tr>"
            "</tbody></table>"
        ),
        check=(
            r"<strong>验算闭环</strong>：代 $x=1$ 核多项式手乘：$R(1)=R_{B_1}(1)R_{B_2}(1)=13\times 5=65=1+8+22+24+9+1$（零误差！）；"
            r"正项 $120+132+9=261$，负项 $192+48+1=241$，差为 $20$（120 排列 Python 暴力完全一致）。"
        ),
    )

    svg_p02 = _svg_board(
        rows=["甲", "乙", "丙", "丁"],
        cols=["A", "B", "C", "D", "E"],
        shaded={
            (0, 0): "#ffe4e6", (0, 1): "#ffe4e6",
            (1, 1): "#ffe4e6", (1, 2): "#ffe4e6",
        },
        cell=17,
        block_boxes=[(0, 0, 2, 3, "#be123c")],
    )
    p02 = _pcard(
        pid="P02",
        title="4 人选 5 社团矩形 4×5 非方阵禁位",
        tag="题 01 升级② · 矩形排列 P(n−k, m−k)",
        ans="答：42 种",
        stmt=(
            r"甲、乙、丙、丁 4 位同学分配到 A、B、C、D、E 共 5 个社团（每社团至多 1 人，允许 1 个空社团）。"
            r"禁区：甲禁$\{\text{A,B}\}$、乙禁$\{\text{B,C}\}$、丙丁无禁（4 格阶梯链 $P_4$）。求合法分配数。"
        ),
        steps=(
            f'<div class="p-split">{svg_p02}<div>'
            r"<p><strong>① 禁格棋盘多项式</strong>：4 格链 $P_4$ 中，1 车有 $r_1=4$ 种；2 车有 $r_2=\binom{4}{2}-3=3$ 种"
            r"（即 $(\text{甲A,乙B}),(\text{甲A,乙C}),(\text{甲B,乙C})$）；仅占 2 行故 $r_3=r_4=0$。"
            r"得 $R(B)=1+4x+3x^2$。</p>"
            r"<p><strong>② 矩形 $m\times n$（$m=4,n=5$）换算公式</strong>：放 $k$ 车后，余 $m-k$ 人从余 $n-k$ 列中选排，"
            r"方法数为排列数 $P(n-k,m-k)=\frac{(n-k)!}{(n-m)!}$：</p>"
            r"<p>$N_0(4\times 5)=\sum_{k=0}^{2}(-1)^k r_k P(5-k,\,4-k)=1\cdot P(5,4)-4\cdot P(4,3)+3\cdot P(3,2)$"
            r"$=1\times(5\cdot 4\cdot 3\cdot 2)-4\times(4\cdot 3\cdot 2)+3\times(3\cdot 2)=120-96+18=\mathbf{42}$。</p>"
            "</div></div>"
        ),
        check=(
            r"<strong>致命坑对照 & 补行秒验</strong>：若误套方阵 $(4-k)!$ 会算出 $4!-4\cdot 3!+3\cdot 2!=6$（全错！）。"
            r"<strong>神级验算</strong>：补 1 行无禁「空社团虚人」化成 $5\times 5$ 方阵（$n-m=1$ 时一一对应），"
            r"$5!-4\cdot 4!+3\cdot 3!=120-96+18=42$！（若 $n-m=d>1$ 则补 $d$ 个相同虚行需再除以 $d!$，恰等于 $P(n-k,m-k)$！）"
        ),
        check_warn=True,
    )

    p03 = _pcard(
        pid="P03",
        title="含「都不参加 T₀」反求恰 2 项、至少 2 项与恰 1 项",
        tag="题 02 升级① · 黄金式 S₁−U = T₂+2T₃",
        ans="答：T₂=11 / 至少2项=15 / T₁=24",
        stmt=(
            r"某班 45 人，有 $T_0=6$ 人三个社团都未参加；参加篮球 $|A|=22$ 人、足球 $|B|=20$ 人、羽毛球 $|C|=16$ 人，"
            r"三项全参加 $T_3=4$ 人。求：(1) 恰好参加 2 项人数 $T_2$；(2) 至少参加 2 项人数；(3) 恰好参加 1 项人数 $T_1$。"
        ),
        steps=(
            r"<p><strong>① 先扣 $T_0$ 得有效并集 $U$</strong>：$U=|A\cup B\cup C|=N-T_0=45-6=39$；"
            r"单集人次总和 $S_1=|A|+|B|+|C|=22+20+16=58$。</p>"
            r"<p><strong>② 黄金恒等式直接求 $T_2$</strong>：由 $U=T_1+T_2+T_3$ 与 $S_1=T_1+2T_2+3T_3$ 两式相减得"
            r" $S_1-U=T_2+2T_3$，代入：$58-39=T_2+2\times 4 \Rightarrow 19=T_2+8 \Rightarrow T_2=\mathbf{11}$。</p>"
            r"<p><strong>③ 顺手出另两问</strong>：至少参加 2 项 $=T_2+T_3=11+4=\mathbf{15}$；"
            r"恰好参加 1 项 $T_1=U-T_2-T_3=39-11-4=\mathbf{24}$；顺带可得两两交集之和 $S_2=T_2+3T_3=11+12=23$。</p>"
        ),
        check=(
            r"<strong>双闭环验算</strong>：① 人数闭环 $T_0+T_1+T_2+T_3=6+24+11+4=45=N$；"
            r"② 人次闭环 $T_1+2T_2+3T_3=24+2\times 11+3\times 4=24+22+12=58=S_1$；③ 容斥闭环 $S_1-S_2+T_3=58-23+4=39=U$！"
        ),
    )

    p04 = _pcard(
        pid="P04",
        title="已知恰 1 项与恰 2 项反求三交 T₃ 与两两交集和 S₂",
        tag="题 02 升级② · S₂ 与 T₂ 转换辨析",
        ans="答：T₃=6 / S₂=31",
        stmt=(
            r"某班至少参加 1 个社团的共 $U=40$ 人，其中恰好参加 1 项的 $T_1=21$ 人、恰好参加 2 项的 $T_2=13$ 人，"
            r"三社团报名人次总和 $S_1=65$。求：(1) 三项全参加人数 $T_3$ 并验证 $S_1$ 一致；(2) 两两交集之和 $S_2=|A\cap B|+|B\cap C|+|C\cap A|$。"
        ),
        steps=(
            r"<p><strong>① 由并集分拆反求 $T_3$</strong>：$U=T_1+T_2+T_3 \Rightarrow T_3=40-21-13=\mathbf{6}$。</p>"
            r"<p><strong>② 人次总和一致验算</strong>：$S_1=T_1+2T_2+3T_3=21+2\times 13+3\times 6=21+26+18=65$（与题设完全吻合！）。</p>"
            r"<p><strong>③ 求两两交集之和 $S_2$</strong>：每个三交元素在 $|A\cap B|,|B\cap C|,|C\cap A|$ 中被重复计 3 次，故"
            r" $S_2=T_2+3T_3=13+3\times 6=13+18=\mathbf{31}$。</p>"
            '<table class="data-tbl xs" style="margin:0.4mm 0 0 0;">'
            "<thead><tr><th>三集核心量对照</th><th>$T_0$（0项）</th><th>$T_1$（恰1项）</th><th>$T_2$（恰2项）</th><th>$T_3$（三交）</th><th>$U=\\sum T_i$</th><th>$S_1$（单集和）</th><th>$S_2$（两两交和）</th></tr></thead>"
            "<tbody>"
            "<tr><td class=\"row-head\">P03（$N=45$）</td><td>6</td><td>24</td><td class=\"num-hi\">11</td><td>4</td><td>39</td><td>58</td><td>23</td></tr>"
            "<tr><td class=\"row-head\">P04（$U=40$）</td><td>0</td><td>21</td><td>13</td><td class=\"num-hi\">6</td><td>40</td><td>65</td><td class=\"red-hi\">31</td></tr>"
            "</tbody></table>"
        ),
        check=(
            r"<strong>标准容斥反验</strong>：$U=S_1-S_2+T_3=65-31+6=40$（完全闭合！）。"
            r"牢记核心区分：两两交之和 $S_2=31$ 与「恰好 2 项」$T_2=13$ 相差 $3T_3=18$，考场 1 秒辨清问法！"
        ),
    )

    return {
        "page_num": 10,
        "id": "var-p10",
        "theme": "theme-var",
        "title": "升级改题 P01–P04（题 01 禁位 · 题 02 容斥）",
        "subtitle": "分块棋盘乘积 · 矩形 P(n−k,m−k) · 三集全闭环",
        "is_backcover": False,
        "body_html": p01 + p02 + p03 + p04,
    }


# =============================================================================
# Page 11: P05–P07 (2023 题 03×2 & 题 04① 升级改题)
# =============================================================================
def _build_p11() -> dict[str, Any]:
    p05 = _pcard(
        pid="P05",
        title="1–9999 奖券集齐 10 张同数位和（非均匀抽屉截断）",
        tag="题 03 升级① · 四位数对称边界",
        ans="答：307 张 / 1,535 元",
        stmt=(
            r"号码为 $1\text{–}9999$ 的奖券共 9999 张，每张 5 元。集齐 10 张各位数字之和相同的奖券即可领奖。"
            r"问至少花多少钱买奖券，才能保证一定领到奖？"
        ),
        steps=(
            r"<p><strong>① 抽屉划分与截断上界</strong>：补前导零视为 4 位数 $\overline{d_1d_2d_3d_4}\in[0001,9999]$，"
            r"数位和 $s\in[1,36]$ 共 <strong>36 个抽屉</strong>。阻止出现 10 张同和时，每屉至多拿 $k-1=9$ 张，"
            r"容量 $C_s<9$ 的边缘抽屉只能全部取空，故最大不中奖张数为 $N_{\max}=\sum_{s=1}^{36}\min(C_s,9)$。</p>"
            r"<p><strong>② 逐一精准核查边缘小抽屉（手算验证，绝不猜！）</strong>："
            r"由补数映射 $x\mapsto 9999-x$ 知 $0000\text{–}9999$ 中 $C_s=C_{36-s}$（$0000$ 不在范围内故 $C_0=0$ 而 $C_{36}=1$）：</p>"
            '<table class="data-tbl xs" style="margin:0.4mm 0 0.7mm 0;">'
            "<thead><tr><th>数位和 $s$</th><th>$s=1$</th><th>$s=2$</th><th>$s=3$（安全肩）</th><th>$4\\le s\\le 33$（30屉）</th><th>$s=34$</th><th>$s=35$</th><th>$s=36$</th></tr></thead>"
            "<tbody>"
            '<tr><td class="row-head">数字型拆解与 $C_s$</td>'
            '<td class="red-hi"><strong>4</strong><br/>{1,0,0,0}:4</td>'
            '<td><strong>10</strong><br/>{2}:4+{1,1}:6</td>'
            '<td><strong>20</strong><br/>{3}:4+{2,1}:12+{1³}:4</td>'
            '<td>单峰对称区<br/>均 $\\ge 20 > 9$</td>'
            '<td><strong>10</strong><br/>与 $s=2$ 对称</td>'
            '<td class="red-hi"><strong>4</strong><br/>{9,9,9,8}:4</td>'
            '<td class="red-hi"><strong>1</strong><br/>仅 9999</td></tr>'
            '<tr><td class="row-head">截断 $\\min(C_s,9)$</td>'
            '<td class="red-hi">4（截断!）</td><td>9</td><td>9</td><td>各 9（$9\\times 30=270$）</td>'
            '<td>9</td><td class="red-hi">4（截断!）</td><td class="red-hi">1（截断!）</td></tr>'
            "</tbody></table>"
            r"<p><strong>③ 分步求和</strong>：满额 9 张的有 $36-3=33$ 屉（$s=2\text{–}34$），3 个小抽屉为 $s\in\{1,35,36\}$："
            r"$N_{\max}=9\times 33+(4+4+1)=297+9=306$ 张 $\Rightarrow$ 最少买 $N_{\min}=306+1=\mathbf{307}$ 张，"
            r"最少花费 $307\times 5=\mathbf{1,535}$ 元。</p>"
        ),
        check=(
            r"<strong>避坑对照</strong>：若误用均匀公式 $9\times 36+1=325$ 张（1,625 元），会因忽视 $s=1,35,36$ 容量不足 9 而多算"
            r" $(9-4)+(9-4)+(9-1)=18$ 张！显式核验 $C_2=C_{34}=\binom{4}{1}+\binom{4}{2}=10\ge 9$，确保无第 4 个小抽屉。"
        ),
    )

    p06 = _pcard(
        pid="P06",
        title="1–2000 奖券集齐 8 张同数位和（非对称边界实测陷阱！）",
        tag="题 03 升级② · 上界非 9999 失对称",
        ans="答：185 张",
        stmt=(
            r"号码为 $1\text{–}2000$ 的奖券共 2000 张，集齐 8 张数位和相同即可领奖，求至少需抽取多少张才能保证中奖？"
        ),
        steps=(
            r"<p><strong>① 抽屉范围与非对称警示</strong>：最大数位和出现在 $1999$（$1+9+9+9=28$），而 $2000$ 数位和仅为 $2$！"
            r"故数位和 $s\in[1,28]$ 共 <strong>28 个抽屉</strong>，每屉上界 $8-1=7$ 张，<strong>不可盲用对称性</strong>，按千位 $0/1/2$ 分拆实算两端！</p>"
            '<table class="data-tbl xs" style="margin:0.4mm 0 0.7mm 0;">'
            "<thead><tr><th>数位和 $s$</th><th>$s=1$</th><th>$s=2$</th><th>$3\\le s\\le 24$（22屉）</th><th>$s=25$</th><th>$s=26$</th><th>$s=27$</th><th>$s=28$</th></tr></thead>"
            "<tbody>"
            '<tr><td class="row-head">按千位分拆 $C_s$</td>'
            '<td class="red-hi"><strong>4</strong><br/>0xxx:3<br/>1000:1</td>'
            '<td><strong>10</strong><br/>0xxx:6 + 1xxx:3<br/>+ 2000:1</td>'
            '<td>单峰核心区<br/>均 $\\ge 16 > 7$</td>'
            '<td><strong>16</strong><br/>0xxx:6<br/>1xxx:10</td>'
            '<td><strong>9</strong><br/>0998类:3<br/>1997/1988:6</td>'
            '<td class="red-hi"><strong>4</strong><br/>0999:1<br/>1899类:3</td>'
            '<td class="red-hi"><strong>1</strong><br/>仅 1999</td></tr>'
            '<tr><td class="row-head">截断 $\\min(C_s,7)$</td>'
            '<td class="red-hi">4</td><td>7</td><td>各 7（$7\\times 22=154$）</td>'
            '<td>7</td><td>7</td><td class="red-hi">4</td><td class="red-hi">1</td></tr>'
            "</tbody></table>"
            r"<p><strong>③ 非均匀截断算式</strong>：$N_{\max}=\sum_{s=1}^{28}\min(C_s,7)=7\times(28-3)+(4+4+1)=7\times 25+9=175+9=184$ 张；"
            r"故最少抽取 $N_{\min}=184+1=\mathbf{185}$ 张。</p>"
            r"<p><strong>④ 补数对称复核</strong>：$0000\text{–}1999$ 共 2000 个数在映射 $x\mapsto 1999-x$ 下完全对称（$s\leftrightarrow 28-s$），"
            r"仅剔除 $0000$（$s=0$）并补入 $2000$（$s=2$），因此除 $s=2$ 比 $s=26$ 多 1 张（$10$ vs $9$）外，其余 $C_s=C_{28-s}$ 均精确对称！</p>"
        ),
        check=(
            r"<strong>非对称高危提醒</strong>：注意 $C_{26}=9$ 而非 $10$（缺 2xxx 贡献），虽 $9\ge 7$ 本题不截断，"
            r"但若题目改成「集齐 11 张」（截断阈值 10），$s=26$ 立即触发第 4 处截断！考场务必按千位逐一核查两端。"
        ),
        check_warn=True,
    )

    p07 = _pcard(
        pid="P07",
        title="5 枚砝码 1, 2, 3, 5, 7g 单盘母函数四步手乘全展开",
        tag="题 04 升级① · 移位叠加系数矩阵 + 多法明细",
        ans="答：1–18g 全覆盖；8g/10g 各 3 法最多",
        stmt=(
            r"现有 $1,2,3,5,7\text{g}$ 砝码各 1 枚，只允许放在天平同一盘（单盘子集和）。用母函数四步手乘展开，"
            r"求 $1\text{–}18\text{g}$ 每个重量的称法数、称法最多的重量及所有 $\ge 2$ 种称法的组合，并验算总方案数。"
        ),
        steps=(
            r"<p><strong>① 母函数</strong>：$G(x)=\prod_{w\in\{1,2,3,5,7\}}(1+x^w)=(1+x)(1+x^2)(1+x^3)(1+x^5)(1+x^7)$。</p>"
            r"<p><strong>② 四步手乘移位叠加表</strong>（每行 = 上行原系数 + 上行右移 $w$ 列，考场手算零遗漏！）：</p>"
            '<table class="data-tbl xs" style="margin:0.4mm 0 0.6mm 0;">'
            "<thead><tr><th class=\"left\">多项式阶段</th><th>0</th><th>1</th><th>2</th><th>3</th><th>4</th><th>5</th><th>6</th><th>7</th>"
            "<th>8</th><th>9</th><th>10</th><th>11</th><th>12</th><th>13</th><th>14</th><th>15</th><th>16</th><th>17</th><th>18</th></tr></thead>"
            "<tbody>"
            "<tr><td class=\"row-head left\">$P_2=(1+x)(1+x^2)$</td><td>1</td><td>1</td><td>1</td><td>1</td><td>·</td><td>·</td><td>·</td><td>·</td><td>·</td><td>·</td><td>·</td><td>·</td><td>·</td><td>·</td><td>·</td><td>·</td><td>·</td><td>·</td><td>·</td></tr>"
            "<tr><td class=\"row-head left\">$P_3=P_2(1+x^3)$</td><td>1</td><td>1</td><td>1</td><td>2</td><td>1</td><td>1</td><td>1</td><td>·</td><td>·</td><td>·</td><td>·</td><td>·</td><td>·</td><td>·</td><td>·</td><td>·</td><td>·</td><td>·</td><td>·</td></tr>"
            "<tr><td class=\"row-head left\">$P_4=P_3(1+x^5)$</td><td>1</td><td>1</td><td>1</td><td>2</td><td>1</td><td>2</td><td>2</td><td>1</td><td>2</td><td>1</td><td>1</td><td>1</td><td>·</td><td>·</td><td>·</td><td>·</td><td>·</td><td>·</td><td>·</td></tr>"
            '<tr class="gold-row"><td class="row-head left">$G=P_4(1+x^7)$</td><td>1</td><td>1</td><td>1</td><td>2</td><td>1</td><td>2</td><td>2</td><td>2</td>'
            '<td class="red-hi">3</td><td>2</td><td class="red-hi">3</td><td>2</td><td>2</td><td>2</td><td>1</td><td>2</td><td>1</td><td>1</td><td>1</td></tr>'
            "</tbody></table>"
            r"<p><strong>③ 四步代数展开逐项对照</strong>：</p>"
            r"<ul style='margin-top:0.2mm;'>"
            r"<li>$P_2=(1+x)(1+x^2)=1+x+x^2+x^3$；$P_3=P_2(1+x^3)=1+x+x^2+2x^3+x^4+x^5+x^6$；</li>"
            r"<li>$P_4=P_3(1+x^5)=1+x+x^2+2x^3+x^4+2x^5+2x^6+x^7+2x^8+x^9+x^{10}+x^{11}$；</li>"
            r"<li>$G(x)=P_4(1+x^7)=1+x+x^2+2x^3+x^4+2x^5+2x^6+2x^7+\mathbf{3x^8}+2x^9+\mathbf{3x^{10}}+2x^{11}+2x^{12}+2x^{13}+x^{14}+2x^{15}+x^{16}+x^{17}+x^{18}$。</li>"
            r"</ul>"
            r"<p><strong>④ 全部 11 个 $\ge 2$ 种称法明细</strong>（加粗为最多 3 法）："
            r"<strong>8g</strong> $\{1,2,5\},\{3,5\},\{1,7\}$；<strong>10g</strong> $\{2,3,5\},\{1,2,7\},\{3,7\}$；"
            r"3g $\{1,2\},\{3\}$；5g $\{2,3\},\{5\}$；6g $\{1,2,3\},\{1,5\}$；7g $\{2,5\},\{7\}$；"
            r"9g $\{1,3,5\},\{2,7\}$；11g $\{1,2,3,5\},\{1,3,7\}$；12g $\{2,3,7\},\{5,7\}$；13g $\{1,2,3,7\},\{1,5,7\}$；15g $\{1,2,5,7\},\{3,5,7\}$。</p>"
        ),
        check=(
            r"<strong>双重闭环验算</strong>：① 系数和（不含常数项 1）：$1+1+2+1+2+2+2+3+2+3+2+2+2+1+2+1+1+1=31=2^5-1$；"
            r"② 互补对称性 $[x^k]=[x^{18-k}]$（子集 $S\leftrightarrow$ 补集 $\bar{S}$），表中 $1\leftrightarrow 17,\dots,8\leftrightarrow 10$ 全部完美镜像！"
        ),
    )

    tip_p11 = (
        '<div class="callout" style="padding:0.9mm 1.6mm;font-size:7.2pt;">'
        r"<strong>★ 奖券数位和抽屉 3 步速判口诀</strong>："
        r"① 先定最大数位和 $s_{\max}$ 与抽屉总数 $M$；"
        r"② 找区间最大全 $9$ 块（如 $0000\text{–}1999$ 用 $x\mapsto 1999-x$ 瞬判对称性，再单独加减端点数 $0000,2000$）；"
        r"③ 逐一核查 $C_s < k-1$ 的边缘抽屉，代入 $N_{\min}=1+\sum\min(C_s,k-1)$，切勿漏乘单价！"
        "</div>"
    )

    return {
        "page_num": 11,
        "id": "var-p11",
        "theme": "theme-var",
        "title": "升级改题 P05–P07（题 03 奖券抽屉 · 题 04 单盘母函数）",
        "subtitle": "非均匀截断 · 非对称实测 · 5 砝码移位叠加",
        "is_backcover": False,
        "body_html": p05 + p06 + p07 + tip_p11,
    }


# =============================================================================
# Page 12: P08–P10 (2023 题 04② & 题 05×2 升级改题)
# =============================================================================
def _build_p12() -> dict[str, Any]:
    p08 = _pcard(
        pid="P08",
        title="天平双盘 1, 3, 9g 加减全覆盖 1–13g 唯一性证明",
        tag="题 04 升级② · 双盘 Laurent 母函数",
        ans="答：1–13g 均恰 1 种配法",
        stmt=(
            r"现有 $1,3,9\text{g}$ 砝码各 1 枚，允许放在天平<strong>左盘（物盘，记 $-w$）或右盘（码盘，记 $+w$）</strong>或不用（记 $0$）。"
            r"用母函数证明可唯一称出 $1\text{–}13\text{g}$ 的每一个整数重量，并给出全部 13 个配法与左右盘放置方案。"
        ),
        steps=(
            r"<p><strong>① 双盘母函数</strong>：每枚砝码 3 态对应因子 $(x^{-w}+1+x^w)$，故"
            r" $F(x)=\prod_{i=0}^{2}(x^{-3^i}+1+x^{3^i})=(x^{-1}+1+x)(x^{-3}+1+x^3)(x^{-9}+1+x^9)$。</p>"
            r"<p><strong>② 两步手乘展开与化简</strong>：</p>"
            r"<ol>"
            r"<li>$(x^{-1}+1+x)(x^{-3}+1+x^3)=(x^{-4}+x^{-3}+x^{-2})+(x^{-1}+1+x)+(x^2+x^3+x^4)=\sum_{k=-4}^{4}x^k$；</li>"
            r"<li>$F(x)=\Big(\sum_{k=-4}^{4}x^k\Big)(x^{-9}+1+x^9)=\sum_{k=-13}^{-5}x^k+\sum_{k=-4}^{4}x^k+\sum_{k=5}^{13}x^k=\sum_{k=-13}^{13}x^k$。</li>"
            r"</ol>"
            r"<p>每个 $x^k\,(1\le k\le 13)$ 系数恒为 <strong>1</strong>，故 1–13g <strong>全覆盖且称法唯一</strong>（平衡三进制唯一表示）：</p>"
            '<table class="data-tbl xs" style="margin:0.4mm 0 0 0;">'
            "<thead><tr><th>重</th><th>1g</th><th>2g</th><th>3g</th><th>4g</th><th>5g</th><th>6g</th><th>7g</th>"
            "<th>8g</th><th>9g</th><th>10g</th><th>11g</th><th>12g</th><th>13g</th></tr></thead>"
            "<tbody>"
            '<tr><td class="row-head">算式</td>'
            "<td>$1$</td><td>$3{-}1$</td><td>$3$</td><td>$3{+}1$</td><td>$9{-}3{-}1$</td><td>$9{-}3$</td><td>$9{-}3{+}1$</td>"
            "<td>$9{-}1$</td><td>$9$</td><td>$9{+}1$</td><td>$9{+}3{-}1$</td><td>$9{+}3$</td><td>$9{+}3{+}1$</td></tr>"
            '<tr><td class="row-head">左盘补</td>'
            "<td>—</td><td>1</td><td>—</td><td>—</td><td>1,3</td><td>3</td><td>3</td>"
            "<td>1</td><td>—</td><td>—</td><td>1</td><td>—</td><td>—</td></tr>"
            '<tr><td class="row-head">右盘放</td>'
            "<td>1</td><td>3</td><td>3</td><td>1,3</td><td>9</td><td>9</td><td>1,9</td>"
            "<td>9</td><td>9</td><td>1,9</td><td>3,9</td><td>3,9</td><td>1,3,9</td></tr>"
            "</tbody></table>"
        ),
        check=(
            r"<strong>推广口诀</strong>：$n$ 枚 3 的幂砝码 $1,3,\dots,3^{n-1}$ 双盘唯一覆盖 $1\text{–}\frac{3^n-1}{2}$；"
            r"验算 $3^3=27=13+1+13$（负重为左右盘互换），牢记单盘 $1+x^w$ vs 双盘 $x^{-w}+1+x^w$！"
        ),
    )

    p09 = _pcard(
        pid="P09",
        title="9 位排列 769485321：0 基/1 基双口径排名与下一排列",
        tag="题 05 升级① · 9 元剩余池逐位扫描",
        ans="答：0基 271,919 / 1基 271,920；下个 769512348",
        stmt=(
            r"对 $\{1,2,\dots,9\}$ 的全排列按字典序编号，求排列 $p=769485321$ 的 0 基序号 $r_0$、1 基序号 $r_1$（即“第几个”），并求紧邻下一排列。"
        ),
        steps=(
            r"<p><strong>① 9 行剩余池逐位扫描表</strong>（$r_0=\sum_{i=1}^{9}c_i(9-i)!$，$c_i$ 为剩余池中严格小于 $p_i$ 的个数）：</p>"
            '<table class="data-tbl xs" style="margin:0.4mm 0 0.6mm 0;">'
            "<thead><tr><th>位 $i$</th><th>$p_i$</th><th class=\"left\">扫描前剩余池</th><th>更小 $c_i$</th>"
            "<th>位权 $(9-i)!$</th><th>本位贡献 $c_i(9-i)!$</th><th>累计和</th></tr></thead>"
            "<tbody>"
            "<tr><td>1</td><td><strong>7</strong></td><td class=\"left\">{1,2,3,4,5,6,<u>7</u>,8,9}</td><td>6</td><td>$8!=40,320$</td><td>$6\\times 40,320=241,920$</td><td>241,920</td></tr>"
            "<tr><td>2</td><td><strong>6</strong></td><td class=\"left\">{1,2,3,4,5,<u>6</u>,8,9}</td><td>5</td><td>$7!=5,040$</td><td>$5\\times 5,040=25,200$</td><td>267,120</td></tr>"
            "<tr><td>3</td><td><strong>9</strong></td><td class=\"left\">{1,2,3,4,5,8,<u>9</u>}</td><td>6</td><td>$6!=720$</td><td>$6\\times 720=4,320$</td><td>271,440</td></tr>"
            "<tr><td>4</td><td><strong>4</strong></td><td class=\"left\">{1,2,3,<u>4</u>,5,8}</td><td>3</td><td>$5!=120$</td><td>$3\\times 120=360$</td><td>271,800</td></tr>"
            "<tr><td>5</td><td><strong>8</strong></td><td class=\"left\">{1,2,3,5,<u>8</u>}</td><td>4</td><td>$4!=24$</td><td>$4\\times 24=96$</td><td>271,896</td></tr>"
            "<tr><td>6</td><td><strong>5</strong></td><td class=\"left\">{1,2,3,<u>5</u>}</td><td>3</td><td>$3!=6$</td><td>$3\\times 6=18$</td><td>271,914</td></tr>"
            "<tr><td>7</td><td><strong>3</strong></td><td class=\"left\">{1,2,<u>3</u>}</td><td>2</td><td>$2!=2$</td><td>$2\\times 2=4$</td><td>271,918</td></tr>"
            "<tr><td>8</td><td><strong>2</strong></td><td class=\"left\">{1,<u>2</u>}</td><td>1</td><td>$1!=1$</td><td>$1\\times 1=1$</td><td>271,919</td></tr>"
            "<tr><td>9</td><td><strong>1</strong></td><td class=\"left\">{<u>1</u>}</td><td>0</td><td>$0!=1$</td><td>$0\\times 1=0$</td><td class=\"num-hi\">271,919</td></tr>"
            "</tbody></table>"
            r"<p><strong>② 双口径与下一排列</strong>：0 基 $r_0=\mathbf{271,919}$，<strong>1 基 $r_1=r_0+1=\mathbf{271,920}$</strong>。"
            r"求下一排列四步：① 从右扫得最长递减后缀 $\text{85321}$，枢轴为 $4$；② 后缀中大于 $4$ 的最小数为 $5$；"
            r"③ 交换 $4\leftrightarrow 5$ 得 $7695|\text{84321}$；④ 后缀反序得 $\mathbf{769512348}$。</p>"
        ),
        check=(
            r"<strong>验算</strong>：后 5 位 $\text{85321}$ 是 $\{1,2,3,5,8\}$ 的最大排列（偏移 $4\cdot 4!+3\cdot 3!+2\cdot 2!+1\cdot 1!=119=5!-1$），"
            r"故下个排列必将第 4 位 $4$ 进位为 $5$、后 5 位归零为升序 $\text{12348}$，对应 $r_0=271,920$ 严丝合缝！"
        ),
    )

    p10 = _pcard(
        pid="P10",
        title="由 1 基序号 202,600 反推 9 元排列（8 步带余除法）",
        tag="题 05 升级② · 逆向解码先减 1",
        ans="答：613548792",
        stmt=(
            r"求 $\{1,2,\dots,9\}$ 按字典序排列的<strong>第 202,600 个</strong>排列（1 基口径），写出完整带余除法与剩余池还原过程。"
        ),
        steps=(
            r"<p><strong>① 口径归零（生死第一步！）</strong>：1 基转 0 基先减 1：$r_0=202,600-1=\mathbf{202,599}$。</p>"
            r"<p><strong>② 8 步带余除法求中介数 $c_1\dots c_8$ 并从剩余池取第 $c_i+1$ 个元素</strong>：</p>"
            '<table class="data-tbl xs" style="margin:0.4mm 0 0.6mm 0;">'
            "<thead><tr><th>步</th><th class=\"left\">带余除法算式 $R\\div (9-i)!$</th><th>商 $c_i$</th><th>余 $R'$</th>"
            "<th class=\"left\">当前剩余池（下标从 0 起取第 $c_i$ 项）</th><th>取数 $p_i$</th></tr></thead>"
            "<tbody>"
            "<tr><td>1</td><td class=\"left\">$202,599\\div 8!(40,320)=5\\cdots 999$（$5\\times 40320=201600$）</td><td>5</td><td>999</td><td class=\"left\">{1,2,3,4,5,<strong>6</strong>,7,8,9}</td><td class=\"num-hi\">6</td></tr>"
            "<tr><td>2</td><td class=\"left\">$999\\div 7!(5,040)=0\\cdots 999$</td><td>0</td><td>999</td><td class=\"left\">{<strong>1</strong>,2,3,4,5,7,8,9}</td><td class=\"num-hi\">1</td></tr>"
            "<tr><td>3</td><td class=\"left\">$999\\div 6!(720)=1\\cdots 279$（$999-720=279$）</td><td>1</td><td>279</td><td class=\"left\">{2,<strong>3</strong>,4,5,7,8,9}</td><td class=\"num-hi\">3</td></tr>"
            "<tr><td>4</td><td class=\"left\">$279\\div 5!(120)=2\\cdots 39$（$279-240=39$）</td><td>2</td><td>39</td><td class=\"left\">{2,4,<strong>5</strong>,7,8,9}</td><td class=\"num-hi\">5</td></tr>"
            "<tr><td>5</td><td class=\"left\">$39\\div 4!(24)=1\\cdots 15$（$39-24=15$）</td><td>1</td><td>15</td><td class=\"left\">{2,<strong>4</strong>,7,8,9}</td><td class=\"num-hi\">4</td></tr>"
            "<tr><td>6</td><td class=\"left\">$15\\div 3!(6)=2\\cdots 3$（$15-12=3$）</td><td>2</td><td>3</td><td class=\"left\">{2,7,<strong>8</strong>,9}</td><td class=\"num-hi\">8</td></tr>"
            "<tr><td>7</td><td class=\"left\">$3\\div 2!(2)=1\\cdots 1$（$3-2=1$）</td><td>1</td><td>1</td><td class=\"left\">{2,<strong>7</strong>,9}</td><td class=\"num-hi\">7</td></tr>"
            "<tr><td>8</td><td class=\"left\">$1\\div 1!(1)=1\\cdots 0$</td><td>1</td><td>0</td><td class=\"left\">{2,<strong>9</strong>}</td><td class=\"num-hi\">9</td></tr>"
            "<tr><td>9</td><td class=\"left\">末位唯一剩余</td><td>0</td><td>0</td><td class=\"left\">{<strong>2</strong>}</td><td class=\"num-hi\">2</td></tr>"
            "</tbody></table>"
        ),
        check=(
            r"<strong>逆向重算校验</strong>：中介数 $(5,0,1,2,1,2,1,1,0)$ 还原得 $\mathbf{613548792}$；"
            r"验算 $5\cdot 40320+0+720+240+24+12+2+1=202,599 \Rightarrow +1=202,600$！"
            r"（若忘记先减 1 直接用 $202600$ 除，会错算成下个排列 $\mathbf{613548927}$！）"
        ),
        check_warn=True,
    )

    fact_strip = (
        '<div class="callout" style="padding:0.8mm 1.6mm;font-size:7.2pt;text-align:center;">'
        r"<strong>考场阶乘位权 1 秒速查</strong>："
        r"$1!=1\;\;|\;\;2!=2\;\;|\;\;3!=6\;\;|\;\;4!=24\;\;|\;\;5!=120\;\;|\;\;6!=720\;\;|\;\;7!=5,040\;\;|\;\;8!=40,320\;\;|\;\;9!=362,880$"
        "</div>"
    )

    return {
        "page_num": 12,
        "id": "var-p12",
        "theme": "theme-var",
        "title": "升级改题 P08–P10（题 04 双盘砝码 · 题 05 字典序）",
        "subtitle": "平衡三进制唯一性 · 9 元双向解码 · 0基/1基零误判",
        "is_backcover": False,
        "body_html": p08 + p09 + p10 + fact_strip,
    }


# =============================================================================
# Page 13: P11–P14 (2023 题 06×2 & 题 07×2 升级改题)
# =============================================================================
def _build_p13() -> dict[str, Any]:
    p11 = _pcard(
        pid="P11",
        title="5 周 35 天共学 52h 必有连续 17h（53h 临界辨析与真反例）",
        tag="题 06 升级① · 前缀和平移抽屉",
        ans="答：70 鸽入 69 巢必成立",
        stmt=(
            r"某生在 5 周（35 天）内每天至少学习 1 小时（正整数），总学习时长不超过 52 小时。"
            r"证明：必存在连续若干天，累计恰学习 17 小时；并分析总时长放宽到 53h 时的临界情形与反例构造。"
        ),
        steps=(
            r"<p><strong>① 前缀和构造</strong>：设第 $i$ 天学 $a_i\ge 1$ 小时，前缀和 $S_i=\sum_{t=1}^{i}a_t\,(i=1,\dots,35)$。"
            r"因 $a_i\ge 1$，两组序列均严格递增："
            r"$1\le S_1 &lt; S_2 &lt; \cdots &lt; S_{35}\le 52$（35 个互异数）；"
            r"$18\le S_1+17 &lt; S_2+17 &lt; \cdots &lt; S_{35}+17\le 52+17=69$（35 个互异数）。</p>"
            r"<p><strong>② 鸽巢碰撞</strong>：合计 $2\times 35=70$ 个正整数落入 $\{1,2,\dots,69\}$ 共 <strong>69</strong> 个抽屉。"
            r"因 $70&gt;69$，必有两数相等；又同组内严格递增不能相等，故必有 $S_j=S_i+17\,(i &lt; j)$，"
            r"即第 $i+1$ 到第 $j$ 天连续累计 $\sum_{t=i+1}^{j}a_t=S_j-S_i=17$ 小时，证毕！</p>"
        ),
        check=(
            r"<strong>53h 临界深度辨析（防假反例！）</strong>：若放宽到 $T=53\text{h}$，常规平移法 <strong>70 鸽入 70 巢失效</strong>（$70\not>70$）；"
            r"但因 $\bmod\,17$ 每余类在 $\{0..53\}$ 最多含 4 数、无差 17 至多选 2 数，17 类至多容纳 $34<36$ 个前缀和（含 $S_0=0$），故 $53\text{–}68\text{h}$ <strong>实际仍必成立</strong>！"
            r"真正无连续 17h 反例的最小总时长为 <strong>$T=69\text{h}$</strong>："
            r"前 16 天各 1h、第 17 天 18h、次 16 天各 1h、第 34 天 18h、第 35 天 1h（前缀和跳过 $[17,33]$ 与 $[51,67]$ 两宽 17 禁带）。"
        ),
    )

    p12 = _pcard(
        pid="P12",
        title="11 周 77 天至多 132 场必有连续 21 场（PPT 4 例 7 通用定理）",
        tag="题 06 升级② · 通用上限 k_max = 2D−T−1",
        ans="答：154>153；k_max=2D−T−1",
        stmt=(
            r"棋手 11 周（77 天）每天至少下 1 盘棋，每周至多 12 盘（总计 $\le 132$ 盘）。"
            r"证明必有连续若干天恰下 21 盘，并总结任意 $(D,T,k)$ 通用判定公式。"
        ),
        steps=(
            r"<p><strong>① 完整证明</strong>：设 $S_i$ 为前 $i$ 天总盘数，则 $1\le S_1 &lt; \cdots &lt; S_{77}\le 132$，"
            r"平移组 $22\le S_1+21 &lt; \cdots &lt; S_{77}+21\le 132+21=153$。"
            r"共 $2\times 77=154$ 个数落入 $\{1,\dots,153\}$ 的 153 个抽屉，$154&gt;153 \Rightarrow \exists\,i &lt; j,\; S_j-S_i=21$。</p>"
            r"<p><strong>② 通用秒杀定理</strong>：$D$ 天每天 $\ge 1$、总计 $\le T$，平移抽屉法保底连续 $k$ 的充要条件："
            r"$2D\ge T+k+1 \iff \mathbf{k_{\max}=2D-T-1}$。</p>"
            '<table class="data-tbl xs" style="margin:0.35mm 0 0 0;">'
            "<thead><tr><th>考题来源</th><th>2023 真题 06</th><th>本题 P11</th><th>PPT 4 例 7（P12）</th><th>常见改数变体</th></tr></thead>"
            "<tbody><tr><td class=\"row-head\">$(D, T)\\to k_{\\max}=2D-T-1$</td>"
            "<td>$(42,64)\\to 84-64-1=\\mathbf{19}$</td>"
            "<td>$(35,52)\\to 70-52-1=\\mathbf{17}$</td>"
            "<td>$(77,132)\\to 154-132-1=\\mathbf{21}$</td>"
            "<td>$(49,80)\\to 98-80-1=\\mathbf{17}$</td></tr></tbody></table>"
        ),
    )

    p13 = _pcard(
        pid="P13",
        title="4 色各 2 个相同球：直线排 vs 无编号圆桌（Burnside 避坑！）",
        tag="题 07 升级① · 周期对称项 abcdabcd",
        ans="答：直线 864 / 无号圆桌 96",
        stmt=(
            r"4 种颜色相同球各 2 个（共 8 球），要求同色球不相邻。分别求：(1) 排成一排的方法数；(2) 排成无编号圆桌（旋转同构、翻转不同）的方法数。"
        ),
        steps=(
            r"<p><strong>① 直线排 vs 有编号圆桌逐项容斥对照表</strong>（有号圆桌固定 $k\ge 1$ 对绑定时：选 1 绑定对头占 8 个编号位之一，其余 $7-k$ 块线排 $\frac{(7-k)!}{2^{4-k}}$；$k=0$ 为 $\frac{8!}{16}=8\cdot\frac{7!}{16}$）：</p>"
            '<table class="data-tbl xs" style="margin:0.35mm 0 0.55mm 0;">'
            "<thead><tr><th>绑定对数 $k$</th><th>$k=0$</th><th>$k=1$</th><th>$k=2$</th><th>$k=3$</th><th>$k=4$</th><th>容斥总计</th></tr></thead>"
            "<tbody>"
            "<tr><td class=\"row-head\">直线 $(-1)^k\\binom{4}{k}\\frac{(8-k)!}{2^{4-k}}$</td>"
            "<td>$+\\frac{8!}{16}=+2520$</td><td>$-4\\frac{7!}{8}=-2520$</td><td>$+6\\frac{6!}{4}=+1080$</td><td>$-4\\frac{5!}{2}=-240$</td><td>$+\\frac{4!}{1}=+24$</td><td class=\"num-hi\"><strong>864</strong></td></tr>"
            "<tr><td class=\"row-head\">有号环 $(-1)^k\\binom{4}{k}\\cdot 8\\frac{(7-k)!}{2^{4-k}}$</td>"
            "<td>$+2520$</td><td>$-4(720)=-2880$</td><td>$+6(240)=+1440$</td><td>$-4(96)=-384$</td><td>$+1(48)=+48$</td><td class=\"num-hi\"><strong>744</strong></td></tr>"
            "</tbody></table>"
            r"<p><strong>② Burnside 旋转去重（无编号圆桌，$C_8$ 群 8 个旋转逐项核对）</strong>：</p>"
            '<table class="data-tbl xs" style="margin:0.35mm 0 0.5mm 0;">'
            "<thead><tr><th>旋转群元 $g\\in C_8$</th><th>恒等 $R^0$</th><th>$R^1,R^3,R^5,R^7$（4个）</th><th>$R^2,R^6$（2个）</th><th class=\"red-hi\">半圈旋转 $R^4$（1个）</th><th>Burnside 均值</th></tr></thead>"
            "<tbody><tr><td class=\"row-head\">不变合法排数 $\\mathrm{Fix}(g)$</td>"
            "<td><strong>744</strong>（全部有号环排）</td><td>各 $0$（需 8 球同色）</td><td>各 $0$（需每色 4 球）</td>"
            "<td class=\"red-hi\"><strong>24</strong>（<span class=\"mono\">abcdabcd</span>，$4!$）</td>"
            "<td class=\"num-hi\">$\\frac{744+24}{8}=\\mathbf{96}$</td></tr></tbody></table>"
            r"<p>直观轨长拆解：720 种周期 8 排法贡献 $720/8=90$ 轨 + 24 种周期 4 排法贡献 $24/4=6$ 轨 $= \mathbf{96}$ 种。</p>"
        ),
        check=(
            r"<strong>红框致命坑</strong>：绝不可直接拿有号圆桌 $744\div 8=93$！24 个半圈对称排法各只产生 4 种旋转而非 8 种，"
            r"漏加 Burnside 周期修正项 $+24/8=+3$ 必丢满分！"
        ),
        check_warn=True,
    )

    p14 = _pcard(
        pid="P14",
        title="6 色各 2 个相同球排一排同色不相邻（免计算器约分神技）",
        tag="题 07 升级② · 首两项恒抵消规律",
        ans="答：2,631,600 种",
        stmt=(
            r"6 种颜色相同球各 2 个（共 12 球）排成一排，要求同色球均不相邻。写出完整 7 项约分手算表并总结通用化简规律。"
        ),
        steps=(
            r"<p><strong>① 首两项恒抵消神技</strong>：$N=\sum_{k=0}^{6}(-1)^k\binom{6}{k}\frac{(12-k)!}{2^{6-k}}$。"
            r"对任意色数 $m$，$\frac{(2m)!}{2^m}-m\frac{(2m-1)!}{2^{m-1}}=\frac{(2m-1)!}{2^{m-1}}(\frac{2m}{2}-m)\equiv \mathbf{0}$！"
            r"考场直接划掉 $k=0,1$，免算 $12!$ 与 $11!$！</p>"
            '<table class="data-tbl xs" style="margin:0.35mm 0 0.45mm 0;">'
            "<thead><tr><th>$k$</th><th>符号$\\times\\binom{6}{k}$</th><th>$(12-k)!/2^{6-k}$ 约分值</th><th>本项精确值</th><th>累计和</th></tr></thead>"
            "<tbody>"
            '<tr><td>0</td><td>$+1$</td><td>$12!/64=479,001,600/64=7,484,400$</td><td>$+7,484,400$</td><td>7,484,400</td></tr>'
            '<tr class="gold-row"><td>1</td><td>$-6$</td><td>$11!/32=39,916,800/32=1,247,400$</td><td>$-7,484,400$</td><td class="num-hi">0（精确归零!）</td></tr>'
            '<tr><td>2</td><td>$+15$</td><td>$10!/16=3,628,800/16=226,800$</td><td>$+3,402,000$</td><td>3,402,000</td></tr>'
            '<tr><td>3</td><td>$-20$</td><td>$9!/8=362,880/8=45,360$</td><td>$-907,200$</td><td>2,494,800</td></tr>'
            '<tr><td>4</td><td>$+15$</td><td>$8!/4=40,320/4=10,080$</td><td>$+151,200$</td><td>2,646,000</td></tr>'
            '<tr><td>5</td><td>$-6$</td><td>$7!/2=5,040/2=2,520$</td><td>$-15,120$</td><td>2,630,880</td></tr>'
            '<tr><td>6</td><td>$+1$</td><td>$6!/1=720$</td><td>$+720$</td><td class="num-hi">2,631,600</td></tr>'
            "</tbody></table>"
        ),
        check=(
            r"<strong>提公因子秒算 & 常见 $m$ 速查</strong>：提 $6!=720$ 得 $720\times[15(315)-20(63)+15(14)-6(3.5)+1]=720\times 3655=\mathbf{2,631,600}$；"
            r"同色各 2 球直线排速查：$m=3\to \mathbf{30}$，$m=4\to \mathbf{864}$，$m=5\to \mathbf{39,480}$（2023真题），$m=6\to \mathbf{2,631,600}$！"
        ),
    )

    tip_p13 = (
        '<div class="callout" style="padding:0.85mm 1.6mm;font-size:7.15pt;">'
        r"<strong>★ 同色相同球 vs 夫妻（不同人）不相邻 1 秒对照</strong>："
        r"相同球直线 $\sum_{k=0}^{m}(-1)^k\binom{m}{k}\frac{(2m-k)!}{2^{m-k}}$（首两项恒抵消）；"
        r"不同人直线 $\sum_{k=0}^{m}(-1)^k\binom{m}{k}2^k(2m-k)!$（每对夫妻内部 2 种顺序，首两项不抵消！）。"
        "</div>"
    )

    return {
        "page_num": 13,
        "id": "var-p13",
        "theme": "theme-var",
        "title": "升级改题 P11–P14（题 06 连续抽屉 · 题 07 同色球）",
        "subtitle": "53h/69h 临界 · Burnside 去重 · 首两项归零",
        "is_backcover": False,
        "body_html": p11 + p12 + p13 + p14 + tip_p13,
    }


# =============================================================================
# Page 14: P15–P18 (2023 题 08×2 & 题 09×2 升级改题)
# =============================================================================
def _build_p14() -> dict[str, Any]:
    p15 = _pcard(
        pid="P15",
        title="非互素陷阱：1–10000 不能被 12, 18, 30 整除的整数个数",
        tag="题 08 升级① · 必取 LCM 禁直乘",
        ans="答：8,778 个",
        stmt=(
            r"求 $1\text{–}10000$ 中既不能被 $12$ 整除、也不能被 $18$ 整除、还不能被 $30$ 整除的整数个数。"
        ),
        steps=(
            r"<p><strong>① 质因数分解求最小公倍数（严禁直接相乘！）</strong>："
            r"$12=2^2\cdot 3,\; 18=2\cdot 3^2,\; 30=2\cdot 3\cdot 5 \Rightarrow$ "
            r"$\mathrm{lcm}(12,18)=2^2\cdot 3^2=\mathbf{36},\; \mathrm{lcm}(12,30)=2^2\cdot 3\cdot 5=\mathbf{60},\; \mathrm{lcm}(18,30)=2\cdot 3^2\cdot 5=\mathbf{90},\; \mathrm{lcm}(12,18,30)=2^2\cdot 3^2\cdot 5=\mathbf{180}$。</p>"
            '<table class="data-tbl xs" style="margin:0.4mm 0 0.6mm 0;">'
            "<thead><tr><th>项</th><th>$|A_{12}|$</th><th>$|A_{18}|$</th><th>$|A_{30}|$</th>"
            "<th>$|A_{12}\cap A_{18}|$</th><th>$|A_{12}\cap A_{30}|$</th><th>$|A_{18}\cap A_{30}|$</th><th>三交</th></tr></thead>"
            "<tbody>"
            "<tr><td class=\"row-head\">除数 $d$</td><td>12</td><td>18</td><td>30</td>"
            "<td class=\"num-hi\">36</td><td class=\"num-hi\">60</td><td class=\"num-hi\">90</td><td class=\"num-hi\">180</td></tr>"
            "<tr><td class=\"row-head\">商余验算</td><td>$12\\times 833+4$</td><td>$18\\times 555+10$</td><td>$30\\times 333+10$</td>"
            "<td>$36\\times 277+28$</td><td>$60\\times 166+40$</td><td>$90\\times 111+10$</td><td>$180\\times 55+100$</td></tr>"
            "<tr><td class=\"row-head\">$\\lfloor 10000/d\\rfloor$</td><td>833</td><td>555</td><td>333</td>"
            "<td>277</td><td>166</td><td>111</td><td>55</td></tr>"
            "</tbody></table>"
            r"<p><strong>② 容斥汇总</strong>：$S_1=833+555+333=1,721$；$S_2=277+166+111=554$；$S_3=55$。"
            r"$N_0=10000-S_1+S_2-S_3=10000-1721+554-55=8279+499=\mathbf{8,778}$。</p>"
        ),
        check=(
            r"<strong>致命坑警告</strong>：若照搬 2023 题 08 互素习惯误乘 $12\times 18=216,\; 12\times 30=360,\; 18\times 30=540,\; 12\cdot 18\cdot 30=6480$，"
            r"会算出 $S_2=46+27+18=91,\; S_3=1 \Rightarrow 8,369$（暴错 409 个！）。"
        ),
        check_warn=True,
    )

    p16 = _pcard(
        pid="P16",
        title="1–2026 恰好被 3, 5, 7 之一整除（广义容斥 1, −2, +3）",
        tag="题 08 升级② · 恰好 1 个 vs 至少 1 个",
        ans="答：850 个（至少 1 个为 1,100）",
        stmt=(
            r"求 $1\text{–}2026$ 中<strong>恰好</strong>被 $3,5,7$ 中的<strong>一个</strong>整除的整数个数，并与「至少被一个整除」对比。"
        ),
        steps=(
            r"<p><strong>① 两两互素，7 项带余长除法全验算</strong>（$\mathrm{lcm}$ 即乘积 $15,21,35,105$）：</p>"
            '<table class="data-tbl xs" style="margin:0.4mm 0 0.55mm 0;">'
            "<thead><tr><th>除数 $d$</th><th>3</th><th>5</th><th>7</th><th>15</th><th>21</th><th>35</th><th>105</th></tr></thead>"
            "<tbody>"
            "<tr><td class=\"row-head\">$2026=d\\cdot q+r$</td><td>$3\\times 675+1$</td><td>$5\\times 405+1$</td><td>$7\\times 289+3$</td>"
            "<td>$15\\times 135+1$</td><td>$21\\times 96+10$</td><td>$35\\times 57+31$</td><td>$105\\times 19+31$</td></tr>"
            "<tr><td class=\"row-head\">商 $q$</td><td>675</td><td>405</td><td>289</td><td>135</td><td>96</td><td>57</td><td>19</td></tr>"
            "</tbody></table>"
            r"<p>得 $S_1=675+405+289=1,369$；$S_2=135+96+57=288$；$S_3=19$。</p>"
            r"<p><strong>② 广义容斥「恰好 1 个」系数 $(+1,-2,+3)$ 与三集系数全表</strong>："
            r"$T_1=\sum_{k=1}^{3}(-1)^{k-1}\binom{k}{1}S_k=S_1-2S_2+3S_3=1369-2\times 288+3\times 19=1369-576+57=\mathbf{850}$。</p>"
            '<table class="data-tbl xs" style="margin:0.35mm 0 0 0;">'
            "<thead><tr><th>目标口径</th><th>都不整除 $T_0$</th><th>至少 1 个 $U$</th><th class=\"num-hi\">恰好 1 个 $T_1$</th><th>恰好 2 个 $T_2$</th><th>恰好 3 个 $T_3$</th></tr></thead>"
            "<tbody><tr><td class=\"row-head\">公式与本题值</td>"
            "<td>$N-S_1+S_2-S_3=926$</td><td>$S_1-S_2+S_3=1,100$</td>"
            "<td class=\"red-hi\">$S_1-2S_2+3S_3=\\mathbf{850}$</td><td>$S_2-3S_3=231$</td><td>$S_3=19$</td></tr></tbody></table>"
        ),
        check=(
            r"<strong>全分区闭环验算</strong>：$T_0+T_1+T_2+T_3=926+850+231+19=2,026=N$，且 $T_1+T_2+T_3=1,100=U$！"
        ),
    )

    p17 = _pcard(
        pid="P17",
        title="偶模陷阱：52 个整数必有两数和或差被 100 整除",
        tag="题 09 升级① · 单身抽屉 {50}",
        ans="答：51 抽屉 → 52 数必成立",
        stmt=(
            r"证明：任取 52 个整数，其中必存在两个整数，它们的和或差能被 $100$ 整除；并给出 51 个数的反例。"
        ),
        steps=(
            r"<p><strong>① 构造 51 个模 100 互补抽屉</strong>（余数 $r\in\{0,1,\dots,99\}$）：</p>"
            '<table class="data-tbl xs" style="margin:0.35mm 0 0.55mm 0;">'
            "<thead><tr><th>抽屉组</th><th>$D_0=\\{0\\}$（单身）</th><th class=\"red-hi\">$D_{50}=\\{50\\}$（偶模单身!）</th><th>$D_k=\\{k,100-k\\}\\,(1\\le k\\le 49)$</th><th>抽屉总数</th></tr></thead>"
            "<tbody><tr><td class=\"row-head\">屉数与同屉效应</td>"
            "<td>1 屉（同入和差均整除）</td><td class=\"red-hi\">1 屉（$50+50=100$ 和差均整除!）</td>"
            "<td>49 屉（同余差整除 / 互补和整除）</td><td class=\"num-hi\">$1+1+49=\\mathbf{51}$</td></tr></tbody></table>"
            r"<p><strong>② 鸽巢结论</strong>：52 个整数按 $\bmod\,100$ 余数投入 51 抽屉，必有两数 $x,y$ 落入同一抽屉："
            r"若同余（含同入 $D_0$ 或 $D_{50}$）则 $100\mid(x-y)$；若分占 $k$ 与 $100-k$（或同入 $D_{50}$）则 $100\mid(x+y)$。</p>"
        ),
        check=(
            r"<strong>偶模红框陷阱 & 临界反例</strong>：偶模 $m=100$ 多出<strong>单身抽屉 $\{50\}$</strong>（只能放 1 个！）。"
            r"51 个数的最大临界反例：$\{0,1,2,\dots,50\}$（每屉恰取 1 数，任两数和 $\in[1,99]$、差 $\in[1,50]$，均不被 100 整除）。"
        ),
        check_warn=True,
    )

    p18 = _pcard(
        pid="P18",
        title="任意模 m 通用奇偶公式与临界反例速查",
        tag="题 09 升级② · 统一公式 ⌊m/2⌋+2",
        ans="答：最少 ⌊m/2⌋ + 2 个",
        stmt=(
            r"对任意正整数模 $m\ge 2$，至少任取多少个整数，才能保证必有两数之和或差被 $m$ 整除？统一证明奇偶两种情况。"
        ),
        steps=(
            r"<p><strong>① 奇偶统一分屉证明</strong>：</p>"
            '<table class="data-tbl xs" style="margin:0.35mm 0 0.5mm 0;">'
            "<thead><tr><th>模 $m$ 奇偶</th><th>单身抽屉</th><th>互补对抽屉</th><th>总抽屉数 $M$</th><th>最少取数 $M+1$</th><th>最大反例（$M$ 个）</th></tr></thead>"
            "<tbody>"
            "<tr><td class=\"row-head\">奇模 $m=2k+1$</td><td>$\\{0\\}$（1 个）</td><td>$\\{r,m-r\\}\\,(1\\le r\\le k)$（$k$ 对）</td><td>$k+1=\\lfloor m/2\\rfloor+1$</td><td class=\"num-hi\">$\\lfloor m/2\\rfloor+2$</td><td>$\\{0,1,\\dots,k\\}$</td></tr>"
            "<tr><td class=\"row-head\">偶模 $m=2k$</td><td>$\\{0\\},\\{k\\}$（2 个）</td><td>$\\{r,m-r\\}\\,(1\\le r\\le k-1)$（$k-1$ 对）</td><td>$2+(k-1)=\\lfloor m/2\\rfloor+1$</td><td class=\"num-hi\">$\\lfloor m/2\\rfloor+2$</td><td>$\\{0,1,\\dots,k\\}$</td></tr>"
            "</tbody></table>"
            r"<p><strong>② 高频模值一行速查</strong>（无论奇偶均严格等于 $\lfloor m/2\rfloor+2$）：</p>"
            '<table class="data-tbl xs" style="margin:0.35mm 0 0 0;">'
            "<thead><tr><th>模 $m$</th><th>10（偶）</th><th>50（偶）</th><th>99（奇）</th><th>100（偶）</th><th>109（2023真题）</th><th>2026（偶）</th></tr></thead>"
            "<tbody><tr><td class=\"row-head\">抽屉数 / 最少取数 $n_{\\min}$</td>"
            "<td>6 / <strong>7</strong></td><td>26 / <strong>27</strong></td><td>50 / <strong>51</strong></td>"
            "<td>51 / <strong>52</strong></td><td class=\"num-hi\">55 / <strong>56</strong></td><td class=\"num-hi\">1014 / <strong>1015</strong></td></tr></tbody></table>"
        ),
    )

    tip_p14 = (
        '<div class="callout" style="padding:0.9mm 1.6mm;font-size:7.2pt;">'
        r"<strong>★ 整除容斥 & 模 $m$ 和差抽屉双保险口诀</strong>："
        r"① 见整除先查 $\gcd$：非互素必取 $\mathrm{lcm}$，商余全部乘回验算 $d\cdot q+r=N$；"
        r"② 见「恰好 $t$ 个性质」必用广义容斥 $T_t=\sum_{k=t}^{n}(-1)^{k-t}\binom{k}{t}S_k$；"
        r"③ 见「和或差被 $m$ 整除」无论奇偶一律 $\lfloor m/2\rfloor+2$，遇偶模务必点名写出单身屉 $\{m/2\}$！"
        "</div>"
    )

    return {
        "page_num": 14,
        "id": "var-p14",
        "theme": "theme-var",
        "title": "升级改题 P15–P18（题 08 整除容斥 · 题 09 和差抽屉）",
        "subtitle": "非互素 LCM 排雷 · 广义容斥 T₁ · 偶模 {m/2} 统一式",
        "is_backcover": False,
        "body_html": p15 + p16 + p17 + p18 + tip_p14,
    }


# =============================================================================
# Page 15: P19–P20 (2023 题 10×2 电子锁与完整安卓锁)
# =============================================================================
def _build_p15() -> dict[str, Any]:
    p19 = _pcard(
        pid="P19",
        title="2023 九键电子锁改「3 键序列」与「5 键序列」（按 5 号键分类）",
        tag="题 10 升级① · 仅禁未过 5 的 4 条中心对角",
        ans="答：3键 400 / 5键 10,464",
        stmt=(
            r"沿用 2023 题 10 规则（$3\times 3$ 九键不重复，<strong>仅</strong>禁止未按 5 时直连过 5 的 4 组对角对"
            r" $\{1,9\},\{2,8\},\{3,7\},\{4,6\}$；按下 5 后全部解锁）。分别求合法 <strong>3 键</strong>与 <strong>5 键</strong>序列总数。"
        ),
        steps=(
            r"<p><strong>① 核心难点：先拆「不含 5」全外圈第 3→4→5 键状态转移</strong>（4 组外圈对角对，盯住「末键对角是否已用」）：</p>"
            '<table class="data-tbl xs" style="margin:0.35mm 0 0.55mm 0;">'
            "<thead><tr><th class=\"left\">第 3 键后状态（共 240）</th><th class=\"left\">第 4 键分支拆解（共 1,008）</th><th class=\"left\">第 5 键可选数与乘积（共 3,456）</th></tr></thead>"
            "<tbody>"
            "<tr><td class=\"left\">A. 第3键取第1键对角：$8\\times 6\\times 1=\\mathbf{48}$<br/>（1完整对+1半对，<strong>末对角已用</strong>，第4键无禁5选）</td>"
            "<td class=\"left\">① 取第2键对角闭合第2对：$48\\times 1=48$（2完整对，末对角已用）<br/>② 取空对新键：$48\\times 4=192$（1完整对+2半对，末对角未用）</td>"
            "<td class=\"left\">① 剩4键无禁：$48\\times 4=\\mathbf{192}$<br/>② 剩4键禁末对角1个：$192\\times 3=\\mathbf{576}$</td></tr>"
            "<tr><td class=\"left\">B. 第3键取新对：$8\\times 6\\times 4=\\mathbf{192}$<br/>（3半对，<strong>末对角未用</strong>，第4键禁1剩4选）</td>"
            "<td class=\"left\">③ 取前两键对角：$192\\times 2=384$（1完整对+2半对，末对角已用）<br/>④ 取最后空对：$192\\times 2=384$（4半对，末对角未用）</td>"
            "<td class=\"left\">③ 剩4键无禁：$384\\times 4=\\mathbf{1,536}$<br/>④ 剩4键禁末对角1个：$384\\times 3=\\mathbf{1,152}$</td></tr>"
            "</tbody></table>"
            r"<p><strong>② 3 键 / 4 键（2023 原题）/ 5 键按 5 号键位置互斥全表</strong>（5 在第 $p$ 位 $=$ 前 $p-1$ 位无 5 $\times$ 后 $L-p$ 位自由排列！）：</p>"
            '<table class="data-tbl xs" style="margin:0.35mm 0 0 0;">'
            "<thead><tr><th>长度</th><th>5 在第 1 位</th><th>5 在第 2 位</th><th>5 在第 3 位</th><th>5 在第 4 位</th><th>5 在第 5 位</th><th>不含 5</th><th>总计</th></tr></thead>"
            "<tbody>"
            "<tr><td class=\"row-head\">3 键</td><td>$8\\cdot 7=56$</td><td>$8\\cdot 7=56$</td><td>$8\\cdot 6=48$</td><td>—</td><td>—</td><td>$8\\cdot 6\\cdot 5=240$</td><td class=\"num-hi\"><strong>400</strong></td></tr>"
            "<tr><td class=\"row-head\">4 键(原)</td><td>$8\\cdot 7\\cdot 6=336$</td><td>$8\\cdot 7\\cdot 6=336$</td><td>$(8\\cdot 6)\\cdot 6=288$</td><td>$240\\cdot 1=240$</td><td>—</td><td>$240+768=1,008$</td><td><strong>2,208</strong></td></tr>"
            "<tr class=\"gold-row\"><td class=\"row-head\">5 键</td><td>$8\\cdot 7\\cdot 6\\cdot 5=1,680$</td><td>$8\\cdot 7\\cdot 6\\cdot 5=1,680$</td><td>$(8\\cdot 6)(6\\cdot 5)=1,440$</td><td>$240\\cdot 5=1,200$</td><td>$1,008\\cdot 1=1,008$</td><td>$192+576+1536+1152=3,456$</td><td class=\"red-hi\"><strong>10,464</strong></td></tr>"
            "</tbody></table>"
        ),
        check=(
            r"<strong>递推衔接秒验</strong>：无 5 序列数 $L=1,2,3,4,5$ 依次为 $8,48,240,1008,3456$；"
            r"5 键总和 $1680+1680+1440+1200+1008+3456=4800+2208+3456=\mathbf{10,464}$（Python 全排列 15,120 条 100% 校验！）。"
        ),
    )

    svg_android = _svg_android_lock()
    p20 = _pcard(
        pid="P20",
        title="升级版「完整安卓九宫格图案锁」3 键与 4 键精确计算",
        tag="题 10 升级② · 8 条过中点禁对 × 首键对称手算树",
        ans="答：3键 320 / 4键 1,624",
        stmt=(
            r"完整安卓九宫格锁：9 键不重复，除 4 条过 5 禁对外，<strong>新增 4 条过四边中点禁对</strong>"
            r"（$1\text{-}3$ 过 $2$、$1\text{-}7$ 过 $4$、$3\text{-}9$ 过 $6$、$7\text{-}9$ 过 $8$，共 8 条禁对；中点已按过则解锁）。求 3 键与 4 键合法图案数。"
        ),
        steps=(
            f'<div class="p-split">{svg_android}<div>'
            r"<p><strong>① 首键三类对称归并</strong>：角键 $\{1,3,7,9\}$（$\times 4$）、边中键 $\{2,4,6,8\}$（$\times 4$）、中心键 $\{5\}$（$\times 1$）。</p>"
            r"<p><strong>② 3 键完整手算树（每路标明解锁与残余禁点）</strong>：</p>"
            r"<ul style='margin-top:0.2mm;'>"
            r"<li><strong>首键=角 1（$\times 4$）</strong>：第 2 键禁 $\{3,7,9\}$，仅 5 路：<br/>"
            r"• $1\to 2$ 或 $1\to 4$（2 路）：末键 2 只禁 8（过 5 未用），余 7 键禁 1 剩 <strong>6</strong> $\Rightarrow 2\times 6=12$；<br/>"
            r"• $1\to 5$（1 路）：5 无任何过中点禁对，余 7 键全通 <strong>7</strong> $\Rightarrow 7$；<br/>"
            r"• $1\to 6$ 或 $1\to 8$（2 路）：6 只禁 4（过 5 未用），余 7 键禁 1 剩 <strong>6</strong> $\Rightarrow 2\times 6=12$；<br/>"
            r"角 1 合计 $=12+7+12=\mathbf{31}$。</li>"
            r"<li><strong>首键=边 2（$\times 4$）</strong>：第 2 键只禁 $\{8\}$，有 7 路：<br/>"
            r"• $2\to 1$ 或 $2\to 3$（2 路）：因 2 已用，<strong>$1\to 3$ 解锁</strong>！仍禁 $\{7,9\}$，余 7 键禁 2 剩 <strong>5</strong> $\Rightarrow 2\times 5=10$；<br/>"
            r"• $2\to 4$ 或 $2\to 6$（2 路）：4 只禁 6，剩 <strong>6</strong> $\Rightarrow 12$；"
            r"• $2\to 5$（1 路）：全通 <strong>7</strong>；<br/>"
            r"• $2\to 7$ 或 $2\to 9$（2 路）：7 禁 $\{1,3,9\}$（中点 $4,5,8$ 均未用），余 7 键禁 3 剩 <strong>4</strong> $\Rightarrow 2\times 4=8$；<br/>"
            r"边 2 合计 $=10+12+7+8=\mathbf{37}$。</li>"
            r"<li><strong>首键=心 5（$\times 1$）</strong>：第 2 键 8 路全通，所有过 5 禁对全解锁：<br/>"
            r"• $5\to$ 角 $\{1,3,7,9\}$（4 路）：每角仍禁 2 条边对角，剩 $7-2=\mathbf{5}$ $\Rightarrow 4\times 5=20$；<br/>"
            r"• $5\to$ 边 $\{2,4,6,8\}$（4 路）：边中键唯一禁对（过 5）已解锁，全通 <strong>7</strong> $\Rightarrow 4\times 7=28$；<br/>"
            r"心 5 合计 $=20+28=\mathbf{48}$。</li>"
            r"</ul>"
            r"<p><strong>3 键总计</strong>：$4\times 31 + 4\times 37 + 1\times 48 = 124 + 148 + 48 = \mathbf{320}$。</p>"
            "</div></div>"
            r"<p style='margin-top:0.5mm;'><strong>③ 4 键全 9 类不等价前缀逐枝手算明细（零黑箱！）</strong>：</p>"
            '<table class="data-tbl xs" style="margin:0.35mm 0 0.5mm 0;">'
            "<thead><tr><th>代表前缀</th><th class=\"left\">第 3 键各合法去向与对应的第 4 键可选数（括号内为第 4 键数）</th><th>本枝 4 键数</th><th>对称重数</th><th>贡献</th></tr></thead>"
            "<tbody>"
            "<tr><td class=\"row-head\">$1\\to 2$ (同 $1\\to 4$)</td><td class=\"left\">$3(4)+4(5)+5(6)+6(5)+7(4)+9(4)$（注：$2$ 已解锁 $1\\text{-}3$，但 $3$ 仍禁 $7,9$）</td><td><strong>28</strong></td><td>$4\\times 2$</td><td>224</td></tr>"
            "<tr><td class=\"row-head\">$1\\to 5$</td><td class=\"left\">边键 $2,4,6,8$ 各全通 $(6\\times 4=24)+$ 邻角 $3,7$ 各禁 $9\\,(5\\times 2=10)+$ 对角 $9$ 禁 $3,7\\,(4)$</td><td><strong>38</strong></td><td>$4\\times 1$</td><td>152</td></tr>"
            "<tr><td class=\"row-head\">$1\\to 6$ (同 $1\\to 8$)</td><td class=\"left\">$2(5)+3(5)+5(6)+7(4)+8(5)+9(5)$（$6$ 已解锁 $3\\text{-}9$，故 $3,9$ 仅各禁 1 条边对角）</td><td><strong>30</strong></td><td>$4\\times 2$</td><td>240</td></tr>"
            "<tr><td class=\"row-head\">$2\\to 1$ (同 $2\\to 3$)</td><td class=\"left\">$3(4)+4(5)+5(6)+6(5)+8(6)$（$8$ 原唯一禁对 $8\\text{-}2$ 因 $2$ 已用而解锁，故全通 $6$！）</td><td><strong>26</strong></td><td>$4\\times 2$</td><td>208</td></tr>"
            "<tr><td class=\"row-head\">$2\\to 4$ (同 $2\\to 6$)</td><td class=\"left\">$1(5)+3(4)+5(6)+7(4)+8(6)+9(3)$（$9$ 仍同时禁 $1,3,7$ 三角，余 6 键禁 3 仅剩 3！）</td><td><strong>28</strong></td><td>$4\\times 2$</td><td>224</td></tr>"
            "<tr><td class=\"row-head\">$2\\to 5$</td><td class=\"left\">邻角 $1,3$ 各 $(5)+$ 边键 $4,6,8$ 各 $(6)+$ 远角 $7,9$ 各 $(4)$</td><td><strong>36</strong></td><td>$4\\times 1$</td><td>144</td></tr>"
            "<tr><td class=\"row-head\">$2\\to 7$ (同 $2\\to 9$)</td><td class=\"left\">$7$ 禁 $\\{1,3,9\\}$ 仅 4 路：$4(5)+5(6)+6(5)+8(6)$</td><td><strong>22</strong></td><td>$4\\times 2$</td><td>176</td></tr>"
            "<tr><td class=\"row-head\">$5\\to 1$ (4 角)</td><td class=\"left\">4 边键 $2,4,6,8$ 各全通 $(6\\times 4=24)+$ 对角 $9$ 禁 $3,7\\,(4)$</td><td><strong>28</strong></td><td>$1\\times 4$</td><td>112</td></tr>"
            "<tr><td class=\"row-head\">$5\\to 2$ (4 边)</td><td class=\"left\">邻角 $1,3$ 解锁各 $(5)+3$ 边键 $4,6,8$ 各 $(6)+$ 远角 $7,9$ 各 $(4)$</td><td><strong>36</strong></td><td>$1\\times 4$</td><td>144</td></tr>"
            "<tr class=\"gold-row\"><td class=\"row-head\" colspan=\"4\"><strong>完整安卓锁 4 键总计</strong>（角 $4\\times 154=616$ + 边 $4\\times 188=752$ + 心 $256$）</td>"
            "<td class=\"red-hi\"><strong>1,624</strong></td></tr>"
            "</tbody></table>"
        ),
        check=(
            r"<strong>对比 2023 真题题 10</strong>：2023 题 10（仅禁过 5）4 键为 $2,208$、3 键为 $400$；"
            r"加上 4 条边中点禁对后，3 键少 $400-320=80$ 种，4 键少 $2,208-1,624=584$ 种！考场务必先看清禁 4 对还是禁 8 对！"
        ),
        check_warn=True,
    )

    return {
        "page_num": 15,
        "id": "var-p15",
        "theme": "theme-var",
        "title": "升级改题 P19–P20（题 10 九键锁 · 完整安卓锁）",
        "subtitle": "按 5 号键互斥拆解 · 8 条过中点禁对 · 首键对称树",
        "is_backcover": False,
        "body_html": p19 + p20,
    }


# =============================================================================
# Page 16: Golden Backcover (黄金封底)
# =============================================================================
def _build_p16() -> dict[str, Any]:
    banner = (
        '<div class="back-banner">'
        '<div>'
        '<h2>★ 黄金封底 · 考场十大防丢冤枉分口径开关清单</h2>'
        '<div class="sub">2023 真题血泪复盘 × PPT 1–4 高频 1 秒错位点 × 本补丁速查地图 × 四册桌边协同定位条</div>'
        '</div>'
        '<div style="text-align:right;font-weight:900;font-size:8.6pt;background:rgba(255,255,255,0.16);'
        'padding:1.2mm 2.4mm;border-radius:1.4mm;white-space:nowrap;">'
        'p.16 / 16 · 封底<br/><span style="font-size:6.8pt;font-weight:600;">USST 12000431</span>'
        '</div>'
        '</div>'
    )

    rows_10 = [
        (
            "01",
            "字典序序号<br/>（2023 题 05）",
            "<strong>1 基（“第几个”）</strong><br/>$r_1=r_0+1$；反推先 $-1$",
            "<strong>0 基（排名/中介数）</strong><br/>$r_0=\\sum c_i(n-i)!$",
            "看到「第几个 / 排在第几位」<strong>必 $+1$</strong>！反推第 $k$ 个必先算 $k-1$ 再除阶乘。",
        ),
        (
            "02",
            "同色球不相邻<br/>（2023 题 07）",
            "<strong>同色相同球</strong><br/>除以 $2^{m-k}$，无 $2^k$",
            "<strong>不同人（夫妻/男女）</strong><br/>每对内部可互换，乘 $2^k$",
            "相同球：$\\sum(-1)^k\\binom{m}{k}\\frac{(2m-k)!}{2^{m-k}}$（<strong>首两项必抵消为 0</strong>）；夫妻：$\\sum(-1)^k\\binom{m}{k}2^k(2m-k)!$。",
        ),
        (
            "03",
            "抽屉容量截断<br/>（2023 题 03）",
            "<strong>不均匀抽屉（数位和）</strong><br/>$\\sum\\min(C_s,k-1)+1$",
            "<strong>均匀抽屉（硬套）</strong><br/>$M(k-1)+1$（多算边缘!）",
            "只要题设区间有限（如 $1\\text{–}9999$ 或 $1\\text{–}2000$），<strong>先核查两端小抽屉容量 $C_s$</strong>，小于 $k-1$ 必须截断！",
        ),
        (
            "04",
            "三集合容斥<br/>（2023 题 02）",
            "<strong>恰好 2 项 $T_2$</strong><br/>$S_1-U=T_2+2T_3$",
            "<strong>两两交集之和 $S_2$</strong><br/>$S_2=T_2+3T_3$",
            "先扣「都不参加 $T_0$」得 $U=N-T_0$！牢记 $S_2-T_2=3T_3$，别把 $S_2$ 当 $T_2$ 交卷！",
        ),
        (
            "05",
            "砝码母函数<br/>（2023 题 04）",
            "<strong>单盘子集和</strong><br/>$\\prod(1+x^w)$",
            "<strong>天平双盘加减</strong><br/>$\\prod(x^{-w}+1+x^w)$",
            "看清「只放一盘」还是「左右盘都可放」；多枚同重 $m$ 个改用 $1+x^w+\\cdots+x^{mw}$；验算系数和 $=2^n$ 或 $3^n$。",
        ),
        (
            "06",
            "整除容斥<br/>（2023 题 08）",
            "<strong>非互素必须取 $\\mathrm{lcm}$</strong><br/>如 $\\mathrm{lcm}(12,18)=36$",
            "<strong>两两互素才可直乘</strong><br/>如 $3,5,7\\to 15,21,35$",
            "算交集前先扫一遍 $\\gcd(a,b)$！并看清问法：都不整除 $(1,-1,+1,-1)$、至少一个 $(1,-1,+1)$、<strong>恰好 1 个 $(1,-2,+3)$</strong>。",
        ),
        (
            "07",
            "和差整除抽屉<br/>（2023 题 09）",
            "<strong>统一公式 $\\lfloor m/2\\rfloor+2$</strong><br/>最大反例 $\\{0..\\lfloor m/2\\rfloor\\}$",
            "<strong>偶模漏掉单身屉 $\\{m/2\\}$</strong><br/>误按 $m/2$ 屉算错 1 个!",
            "奇模 $2k+1$ 有 $1+k$ 屉，偶模 $2k$ 有 $\\{0\\},\\{k\\}$ 加 $k-1$ 对仍是 $k+1$ 屉！$m=100\\to 52$，$m=109\\to 56$。",
        ),
        (
            "08",
            "禁位棋盘公式<br/>（2023 题 01）",
            "<strong>方阵 $n\\times n$</strong><br/>$\\sum(-1)^k r_k(n-k)!$",
            "<strong>矩形 $m\\times n\\,(m &lt; n)$</strong><br/>$\\sum(-1)^k r_k P(n-k,m-k)$",
            "人少于社团（允许空社团）必用排列数 $P(n-k,m-k)$，切忌套 $(m-k)!$；分块禁区直接乘 $R(B)=R(B_1)R(B_2)$。",
        ),
        (
            "09",
            "棋盘矩阵 0/1<br/>（PPT 3 禁位）",
            "<strong>阴影/禁格标 1</strong><br/>算禁格 $R(B)$ 后容斥减",
            "<strong>允许格标 1（积和式）</strong><br/>直接求满秩匹配，不减!",
            "画棋盘先写图注「×=禁格」！禁格少时算禁格多项式容斥减；若题给的是允许矩阵，先取补矩阵再算禁格！",
        ),
        (
            "10",
            "圆桌/相邻围坐<br/>（P13 & 夫妻）",
            "<strong>无号圆桌（仅旋转同构）</strong><br/>有对称周期须用 Burnside!",
            "<strong>有号圆桌 / 可翻转项链</strong><br/>有号不除 $n$；可翻再除 2",
            "圆桌四问：<strong>① 交替否 ② 编号否 ③ 翻转否 ④ 有无相同元素周期对称</strong>（如 P13 <span class=\"mono\">abcdabcd</span> 严禁粗暴 $744/8=93$！）。",
        ),
    ]

    tbody_rows = []
    for idx, topic, ka, kb, tip in rows_10:
        row_cls = ' class="hi-row"' if idx in ("01", "02", "03", "06", "10") else ""
        tbody_rows.append(
            f"<tr{row_cls}>"
            f'<td class="row-head">{idx}</td>'
            f'<td class="left"><strong>{topic}</strong></td>'
            f'<td class="left">{ka}</td>'
            f'<td class="left">{kb}</td>'
            f'<td class="left">{tip}</td>'
            f"</tr>"
        )

    tbody_html = "".join(tbody_rows).replace("<td", '<td style="padding:1.35mm 1.2mm;"')
    main_table = (
        '<table class="data-tbl" style="flex:0 0 auto;font-size:7.9pt;line-height:1.38;">'
        '<thead><tr>'
        '<th style="width:4.5%;padding:1.2mm 1mm;">#</th>'
        '<th class="left" style="width:15.5%;padding:1.2mm 1.2mm;">高危题型 / 出处</th>'
        '<th class="left" style="width:21%;padding:1.2mm 1.2mm;">口径 A（默认 / 真题口径）</th>'
        '<th class="left" style="width:21%;padding:1.2mm 1.2mm;">口径 B（变体 / 高危陷阱）</th>'
        '<th class="left" style="width:38%;padding:1.2mm 1.2mm;">1 秒自检口诀与防错算式</th>'
        '</tr></thead>'
        f'<tbody>{tbody_html}</tbody>'
        '</table>'
    )

    patch_map = (
        '<div class="panel" style="flex:0 0 auto;">'
        '<div class="panel-head">'
        '<span class="panel-title">本补丁 16 页全册秒查索引（真题 p.1–4 · 五大盲区表 p.5–9 · 20 升级改题 p.10–15）</span>'
        '<span class="panel-note">遇同构真题 3 秒直达</span>'
        '</div>'
        '<div class="panel-body" style="padding:1.3mm 1.8mm;">'
        '<table class="data-tbl sm">'
        '<thead><tr>'
        '<th>2023 原题</th><th class="left">核心题型</th><th>对应升级题 & 页码</th>'
        '<th>2023 原题</th><th class="left">核心题型</th><th>对应升级题 & 页码</th>'
        '</tr></thead>'
        '<tbody>'
        '<tr><td class="row-head">题 01</td><td class="left">棋盘禁位（分块 / 矩形）</td><td class="num-hi">P01–P02（p.10）</td>'
        '<td class="row-head">题 06</td><td class="left">连续若干天前缀和抽屉</td><td class="num-hi">P11–P12（p.13）</td></tr>'
        '<tr><td class="row-head">题 02</td><td class="left">三集容斥（$T_0,T_1,T_2,T_3,S_2$）</td><td class="num-hi">P03–P04（p.10）</td>'
        '<td class="row-head">题 07</td><td class="left">同色相同球不相邻（直/环）</td><td class="num-hi">P13–P14（p.13）</td></tr>'
        '<tr><td class="row-head">题 03</td><td class="left">奖券数位和非均匀抽屉</td><td class="num-hi">P05–P06（p.11）</td>'
        '<td class="row-head">题 08</td><td class="left">区间整除容斥（LCM / 恰 1 个）</td><td class="num-hi">P15–P16（p.14）</td></tr>'
        '<tr><td class="row-head">题 04</td><td class="left">砝码母函数（单盘 / 双盘）</td><td class="num-hi">P07–P08（p.11–12）</td>'
        '<td class="row-head">题 09</td><td class="left">和或差被 $m$ 整除抽屉</td><td class="num-hi">P17–P18（p.14）</td></tr>'
        '<tr><td class="row-head">题 05</td><td class="left">字典序排名与逆向反推</td><td class="num-hi">P09–P10（p.12）</td>'
        '<td class="row-head">题 10</td><td class="left">九键电子锁 / 完整安卓锁</td><td class="num-hi">P19–P20（p.15）</td></tr>'
        '</tbody></table>'
        '</div>'
        '</div>'
    )

    collab_panel = (
        '<div class="panel" style="flex:0 0 auto;">'
        '<div class="panel-head">'
        '<span class="panel-title">四册桌边协同 1 秒定位条（考场翻册最短动线）</span>'
        '<span class="panel-note">先定题型 → 再翻对应册 → 交卷前扫封底 10 开关</span>'
        '</div>'
        '<div class="panel-body" style="padding:1.4mm 1.8mm;display:flex;flex-direction:column;gap:1.4mm;">'
        '<table class="data-tbl" style="font-size:7.6pt;line-height:1.34;">'
        '<thead><tr>'
        '<th style="width:19%;">手册册别</th>'
        '<th style="width:9%;">体量</th>'
        '<th class="left" style="width:40%;">核心主战场（什么时候立刻翻它？）</th>'
        '<th class="left" style="width:32%;">考场 1 秒跳转入口</th>'
        '</tr></thead>'
        '<tbody>'
        '<tr><td class="row-head">① 主册 · 速查圣经</td><td><strong>152p</strong></td>'
        '<td class="left">30 秒速判树、四份原 PPT 全页、棋盘多项式/夫妻围坐/鸽巢 Ramsey 定义与 A/B 原创预测卷</td>'
        '<td class="left">封面目录 → 对应章速查或原 PPT → 核对口径</td></tr>'
        '<tr><td class="row-head">② 390 题全集</td><td><strong>296p</strong></td>'
        '<td class="left">C1–C8 全四章 390 道暴力笛卡尔积变式（夫妻围坐、棋盘、错排、相对禁位、容斥、鸽巢、母函数、基础计数）</td>'
        '<td class="left">大白话分组目录（p.2–13）→ 找同构题抄模板</td></tr>'
        '<tr><td class="row-head">③ 组合周期表</td><td><strong>32p</strong></td>'
        '<td class="left">封二 67 棋盘指纹 1 秒索引、命中分布、25 棵树、分拆/格路/康托倍数表、骰子硬币、素数/欧拉、封底杨辉三角计算器</td>'
        '<td class="left">常驻桌面左侧（翻面封底即纸质计算器）！</td></tr>'
        '<tr class="gold-row"><td class="row-head">④ 本补丁（第 4 册）</td><td><strong>16p</strong></td>'
        '<td class="left"><strong>2023 真题 10 题原样精解（p.1–4）+ 五大盲区暴力表（p.5–9）+ 20 道高危升级改题（p.10–15）</strong></td>'
        '<td class="left">遇棋盘/奖券/砝码/字典序/电子锁/同色球 → <strong>首翻本册！</strong></td></tr>'
        '</tbody></table>'
        '<div class="callout gold" style="padding:1mm 1.6mm;font-size:7.35pt;line-height:1.34;">'
        '<strong>★ 交卷前 60 秒终极四查</strong>：'
        '① <strong>算术闭环</strong>（容斥正负项分开加、整除商余乘回核对、多项式代 $x=1$ 核系数和）；'
        '② <strong>口径核对</strong>（0 基/1 基、相同球/不同人、单盘/双盘、互素/非互素）；'
        '③ <strong>边界特判</strong>（抽屉两端小抽屉截断、偶模 $\\{m/2\\}$ 单身屉、圆桌周期对称）；'
        '④ <strong>答案单位</strong>（张数 vs 金额元、方案数 vs 概率、至少 vs 恰好）。'
        '</div>'
        '</div>'
        '</div>'
    )

    return {
        "page_num": 16,
        "id": "back-p16",
        "theme": "theme-back",
        "title": "黄金封底：考场十大防丢冤枉分口径开关清单与四册协同索引",
        "subtitle": "2023 真题血泪汇总 · 10 大口径开关 · 四册桌边 1 秒定位",
        "is_backcover": True,
        "body_html": banner + main_table + patch_map + collab_panel,
    }


def generate_pages() -> list[dict[str, Any]]:
    """返回 p.10–p.16 共 7 页页面规格字典列表。"""
    return [
        _build_p10(),
        _build_p11(),
        _build_p12(),
        _build_p13(),
        _build_p14(),
        _build_p15(),
        _build_p16(),
    ]


# =============================================================================
# 100% 独立 Python 暴力 / 精确数学验算（P01–P20 全部中间量 + 最终答案）
# =============================================================================
def _rook_poly(cells: list[tuple[int, int]]) -> list[int]:
    counts: Counter[int] = Counter()
    for k in range(len(cells) + 1):
        for comb in itertools.combinations(cells, k):
            rows = {r for r, _ in comb}
            cols = {c for _, c in comb}
            if len(rows) == k and len(cols) == k:
                counts[k] += 1
    max_k = max(counts) if counts else 0
    return [counts[k] for k in range(max_k + 1)]


def _poly_mul(a: list[int], b: list[int]) -> list[int]:
    res = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            res[i + j] += x * y
    return res


def _verify_all_math() -> None:
    # P01: 5x5 block rook board (P5 + P3)
    b1 = [(0, 0), (0, 1), (1, 1), (1, 2), (2, 2)]
    b2 = [(3, 3), (3, 4), (4, 3)]
    rp1, rp2 = _rook_poly(b1), _rook_poly(b2)
    assert rp1 == [1, 5, 6, 1], rp1
    assert rp2 == [1, 3, 1], rp2
    rp = _poly_mul(rp1, rp2)
    assert rp == [1, 8, 22, 24, 9, 1], rp
    assert sum(rp) == sum(rp1) * sum(rp2) == 65
    n0_p1 = sum(((-1) ** k) * rk * math.factorial(5 - k) for k, rk in enumerate(rp))
    forb1 = {0: {0, 1}, 1: {1, 2}, 2: {2}, 3: {3, 4}, 4: {3}}
    bf_p1 = sum(
        1 for p in itertools.permutations(range(5)) if all(p[i] not in forb1[i] for i in range(5))
    )
    assert n0_p1 == bf_p1 == 20

    # P02: 4x5 rectangular staircase P4
    rp_p2 = _rook_poly([(0, 0), (0, 1), (1, 1), (1, 2)])
    assert rp_p2 == [1, 4, 3]
    n0_p2 = sum(((-1) ** k) * rk * math.perm(5 - k, 4 - k) for k, rk in enumerate(rp_p2))
    forb2 = {0: {0, 1}, 1: {1, 2}, 2: set(), 3: set()}
    bf_p2 = sum(
        1 for p in itertools.permutations(range(5), 4) if all(p[i] not in forb2[i] for i in range(4))
    )
    assert n0_p2 == bf_p2 == 42
    assert math.factorial(5) - 4 * math.factorial(4) + 3 * math.factorial(3) == 42

    # P03: 3-set IE with T0=6
    n_tot, t0, s1_p3, t3_p3 = 45, 6, 22 + 20 + 16, 4
    u_p3 = n_tot - t0
    assert u_p3 == 39 and s1_p3 == 58
    t2_p3 = (s1_p3 - u_p3) - 2 * t3_p3
    t1_p3 = u_p3 - t2_p3 - t3_p3
    s2_p3 = t2_p3 + 3 * t3_p3
    assert t2_p3 == 11 and t2_p3 + t3_p3 == 15 and t1_p3 == 24 and s2_p3 == 23
    assert t0 + t1_p3 + t2_p3 + t3_p3 == 45
    assert t1_p3 + 2 * t2_p3 + 3 * t3_p3 == 58
    assert s1_p3 - s2_p3 + t3_p3 == u_p3

    # P04: U=40, T1=21, T2=13, S1=65
    u_p4, t1_p4, t2_p4, s1_p4 = 40, 21, 13, 65
    t3_p4 = u_p4 - t1_p4 - t2_p4
    assert t3_p4 == 6
    assert t1_p4 + 2 * t2_p4 + 3 * t3_p4 == s1_p4
    s2_p4 = t2_p4 + 3 * t3_p4
    assert s2_p4 == 31 and s1_p4 - s2_p4 + t3_p4 == u_p4

    # P05: 1..9999 digit sum, 10 same -> cap 9
    c5 = Counter(sum(int(ch) for ch in str(x)) for x in range(1, 10000))
    assert min(c5) == 1 and max(c5) == 36 and len(c5) == 36
    assert {s: v for s, v in c5.items() if v < 9} == {1: 4, 35: 4, 36: 1}
    assert c5[2] == 10 and c5[3] == 20 and c5[34] == 10
    nmax5 = sum(min(v, 9) for v in c5.values())
    assert nmax5 == 306 and (nmax5 + 1) == 307 and (nmax5 + 1) * 5 == 1535

    # P06: 1..2000 digit sum, 8 same -> cap 7
    c6 = Counter(sum(int(ch) for ch in str(x)) for x in range(1, 2001))
    assert min(c6) == 1 and max(c6) == 28 and len(c6) == 28
    assert {s: v for s, v in c6.items() if v < 7} == {1: 4, 27: 4, 28: 1}
    assert c6[2] == 10 and c6[3] == 16 and c6[25] == 16 and c6[26] == 9 and min(c6[s] for s in range(3, 26)) == 16
    nmax6 = sum(min(v, 7) for v in c6.values())
    assert nmax6 == 184 and nmax6 + 1 == 185

    # P07: 5 weights [1,2,3,5,7] single-pan GF (check every stage P2, P3, P4, G)
    p2 = _poly_mul([1, 1], [1, 0, 1])
    assert p2 == [1, 1, 1, 1]
    p3 = _poly_mul(p2, [1, 0, 0, 1])
    assert p3 == [1, 1, 1, 2, 1, 1, 1]
    p4 = _poly_mul(p3, [1, 0, 0, 0, 0, 1])
    assert p4 == [1, 1, 1, 2, 1, 2, 2, 1, 2, 1, 1, 1]
    p7 = _poly_mul(p4, [1, 0, 0, 0, 0, 0, 0, 1])
    expected_p7 = [1, 1, 1, 2, 1, 2, 2, 2, 3, 2, 3, 2, 2, 2, 1, 2, 1, 1, 1]
    assert p7 == expected_p7
    assert sum(p7[1:]) == 31 == (1 << 5) - 1
    assert [w for w in range(1, 19) if p7[w] == 3] == [8, 10]
    assert [w for w in range(1, 19) if p7[w] >= 2] == [3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15]

    # P08: two-pan 1,3,9
    c8: Counter[int] = Counter()
    for a, b, c in itertools.product((-1, 0, 1), repeat=3):
        c8[a * 1 + b * 3 + c * 9] += 1
    assert len(c8) == 27 and all(c8[k] == 1 for k in range(-13, 14))

    # P09: 769485321 rank0, rank1, next perm
    p9 = [7, 6, 9, 4, 8, 5, 3, 2, 1]
    rem = list(range(1, 10))
    r0_p9 = 0
    expected_steps = [
        (6, 241920), (5, 25200), (6, 4320), (3, 360),
        (4, 96), (3, 18), (2, 4), (1, 1), (0, 0),
    ]
    for idx, x in enumerate(p9):
        ci = rem.index(x)
        rem.pop(ci)
        contrib = ci * math.factorial(8 - idx)
        assert (ci, contrib) == expected_steps[idx]
        r0_p9 += contrib
    assert r0_p9 == 271919 and r0_p9 + 1 == 271920
    p9_next = [7, 6, 9, 5, 1, 2, 3, 4, 8]
    rem = list(range(1, 10))
    r0_p9_next = 0
    for idx, x in enumerate(p9_next):
        ci = rem.index(x)
        rem.pop(ci)
        r0_p9_next += ci * math.factorial(8 - idx)
    assert r0_p9_next == r0_p9 + 1

    # P10: 1-based 202600 -> 613548792
    rem = list(range(1, 10))
    r = 202600 - 1
    decoded = []
    expected_divs = [(5, 999), (0, 999), (1, 279), (2, 39), (1, 15), (2, 3), (1, 1), (1, 0), (0, 0)]
    for idx, k in enumerate(range(8, -1, -1)):
        q, r = divmod(r, math.factorial(k))
        assert (q, r) == expected_divs[idx]
        decoded.append(rem.pop(q))
    assert "".join(str(d) for d in decoded) == "613548792"

    # P11: 35 days, 52h -> 70 > 69; T=69 tight counterexample
    assert 2 * 35 == 70 > 52 + 17 == 69
    arr69 = [1] * 16 + [18] + [1] * 16 + [18] + [1]
    assert len(arr69) == 35 and sum(arr69) == 69
    pref69 = [0]
    for v in arr69:
        pref69.append(pref69[-1] + v)
    pset69 = set(pref69)
    assert all((p + 17) not in pset69 for p in pref69)

    # P12: 77 days, 132 games, 21 consecutive + instance table
    assert 2 * 77 == 154 > 132 + 21 == 153
    assert 2 * 77 - 132 - 1 == 21
    assert 2 * 30 - 45 - 1 == 14
    assert 2 * 49 - 80 - 1 == 17

    # P13: 4 colors x 2 identical balls: linear=864, labelled circle=744, unlabelled circle=96
    perms13 = set(itertools.permutations([1, 1, 2, 2, 3, 3, 4, 4]))
    assert len(perms13) == 2520
    lin13 = [p for p in perms13 if all(p[i] != p[i + 1] for i in range(7))]
    lin13_ie = sum(
        ((-1) ** k) * math.comb(4, k) * math.factorial(8 - k) // (2 ** (4 - k)) for k in range(5)
    )
    assert len(lin13) == lin13_ie == 864
    circ13_lbl = [p for p in lin13 if p[0] != p[-1]]
    circ13_ie = sum(
        ((-1) ** k) * math.comb(4, k) * 8 * math.factorial(7 - k) // (2 ** (4 - k)) for k in range(5)
    )
    assert len(circ13_lbl) == circ13_ie == 744
    fix_r4 = [p for p in circ13_lbl if p[:4] == p[4:]]
    assert len(fix_r4) == 24
    orbits13 = {min(p[i:] + p[:i] for i in range(8)) for p in circ13_lbl}
    assert len(orbits13) == (744 + 24) // 8 == 96

    # P14: 6 colors x 2 identical balls linear = 2,631,600 + m=3..6 reference
    terms14 = [
        ((-1) ** k) * math.comb(6, k) * math.factorial(12 - k) // (2 ** (6 - k)) for k in range(7)
    ]
    assert terms14 == [7484400, -7484400, 3402000, -907200, 151200, -15120, 720]
    assert sum(terms14) == 2631600 == 720 * 3655
    for m, exp_m in [(3, 30), (4, 864), (5, 39480), (6, 2631600)]:
        val_m = sum(
            ((-1) ** k) * math.comb(m, k) * math.factorial(2 * m - k) // (2 ** (m - k))
            for k in range(m + 1)
        )
        assert val_m == exp_m

    # P15: 1..10000 not div by 12, 18, 30
    assert math.lcm(12, 18) == 36
    assert math.lcm(12, 30) == 60
    assert math.lcm(18, 30) == 90
    assert math.lcm(12, 18, 30) == 180
    bf15 = sum(1 for x in range(1, 10001) if x % 12 and x % 18 and x % 30)
    ie15 = (
        10000
        - (10000 // 12 + 10000 // 18 + 10000 // 30)
        + (10000 // 36 + 10000 // 60 + 10000 // 90)
        - (10000 // 180)
    )
    assert bf15 == ie15 == 8778

    # P16: 1..2026 div by exact 1 of 3, 5, 7
    bf16 = sum(1 for x in range(1, 2027) if ((x % 3 == 0) + (x % 5 == 0) + (x % 7 == 0)) == 1)
    s1_16 = 2026 // 3 + 2026 // 5 + 2026 // 7
    s2_16 = 2026 // 15 + 2026 // 21 + 2026 // 35
    s3_16 = 2026 // 105
    assert (s1_16, s2_16, s3_16) == (1369, 288, 19)
    assert bf16 == s1_16 - 2 * s2_16 + 3 * s3_16 == 850
    assert s1_16 - s2_16 + s3_16 == 1100
    assert 2026 - 1100 == 926 and s2_16 - 3 * s3_16 == 231

    # P17 & P18: mod m sum/diff divisibility
    for m, expected_min in [(10, 7), (50, 27), (99, 51), (100, 52), (109, 56), (2026, 1015)]:
        k = m // 2
        assert k + 2 == expected_min
        counter_set = list(range(k + 1))
        assert len(counter_set) == k + 1
        if m <= 120:
            for a, b in itertools.combinations(counter_set, 2):
                assert (a + b) % m != 0 and (b - a) % m != 0

    # P19: 2023 9-key lock L=3 (400) & L=5 (10464)
    skip5 = {(1, 9), (9, 1), (2, 8), (8, 2), (3, 7), (7, 3), (4, 6), (6, 4)}
    for length, exp_tot, exp_map in [
        (3, 400, {0: 240, 1: 56, 2: 56, 3: 48}),
        (4, 2208, {0: 1008, 1: 336, 2: 336, 3: 288, 4: 240}),
        (5, 10464, {0: 3456, 1: 1680, 2: 1680, 3: 1440, 4: 1200, 5: 1008}),
    ]:
        by_pos: Counter[int] = Counter()
        for seq in itertools.permutations(range(1, 10), length):
            seen = {seq[0]}
            ok = True
            for a, b in zip(seq, seq[1:]):
                if (a, b) in skip5 and 5 not in seen:
                    ok = False
                    break
                seen.add(b)
            if ok:
                by_pos[seq.index(5) + 1 if 5 in seq else 0] += 1
        assert sum(by_pos.values()) == exp_tot and dict(by_pos) == exp_map

    # P20: Full Android 3x3 lock L=3 (320) & L=4 (1624) + representative 4-key prefixes
    skip_android = {
        (1, 9): 5, (9, 1): 5, (2, 8): 5, (8, 2): 5, (3, 7): 5, (7, 3): 5, (4, 6): 5, (6, 4): 5,
        (1, 3): 2, (3, 1): 2, (1, 7): 4, (7, 1): 4, (3, 9): 6, (9, 3): 6, (7, 9): 8, (9, 7): 8,
    }
    for length, exp_tot, exp_c, exp_e, exp_m in [
        (3, 320, {2: 6, 4: 6, 5: 7, 6: 6, 8: 6}, {1: 5, 3: 5, 4: 6, 5: 7, 6: 6, 7: 4, 9: 4}, {1: 5, 2: 7, 3: 5, 4: 7, 6: 7, 7: 5, 8: 7, 9: 5}),
        (4, 1624, {2: 28, 4: 28, 5: 38, 6: 30, 8: 30}, {1: 26, 3: 26, 4: 28, 5: 36, 6: 28, 7: 22, 9: 22}, {1: 28, 2: 36, 3: 28, 4: 36, 6: 36, 7: 28, 8: 36, 9: 28}),
    ]:
        tree: dict[int, Counter[int]] = defaultdict(Counter)
        sub3: dict[tuple[int, int], Counter[int]] = defaultdict(Counter)
        tot = 0
        for seq in itertools.permutations(range(1, 10), length):
            seen = {seq[0]}
            ok = True
            for a, b in zip(seq, seq[1:]):
                mid = skip_android.get((a, b))
                if mid is not None and mid not in seen:
                    ok = False
                    break
                seen.add(b)
            if ok:
                tot += 1
                tree[seq[0]][seq[1]] += 1
                if length == 4:
                    sub3[(seq[0], seq[1])][seq[2]] += 1
        assert tot == exp_tot
        assert dict(tree[1]) == exp_c
        assert dict(tree[2]) == exp_e
        assert dict(tree[5]) == exp_m
        assert 4 * sum(exp_c.values()) + 4 * sum(exp_e.values()) + sum(exp_m.values()) == exp_tot
        if length == 4:
            assert dict(sub3[(1, 2)]) == {3: 4, 4: 5, 5: 6, 6: 5, 7: 4, 9: 4}
            assert dict(sub3[(1, 5)]) == {2: 6, 3: 5, 4: 6, 6: 6, 7: 5, 8: 6, 9: 4}
            assert dict(sub3[(1, 6)]) == {2: 5, 3: 5, 5: 6, 7: 4, 8: 5, 9: 5}
            assert dict(sub3[(2, 1)]) == {3: 4, 4: 5, 5: 6, 6: 5, 8: 6}
            assert dict(sub3[(2, 4)]) == {1: 5, 3: 4, 5: 6, 7: 4, 8: 6, 9: 3}
            assert dict(sub3[(2, 5)]) == {1: 5, 3: 5, 4: 6, 6: 6, 7: 4, 8: 6, 9: 4}
            assert dict(sub3[(2, 7)]) == {4: 5, 5: 6, 6: 5, 8: 6}
            assert dict(sub3[(5, 1)]) == {2: 6, 4: 6, 6: 6, 8: 6, 9: 4}
            assert dict(sub3[(5, 2)]) == {1: 5, 3: 5, 4: 6, 6: 6, 7: 4, 8: 6, 9: 4}


if __name__ == "__main__":
    _verify_all_math()
    pages = generate_pages()
    assert [p["page_num"] for p in pages] == list(range(10, 17))
    assert [p["id"] for p in pages] == [
        "var-p10", "var-p11", "var-p12", "var-p13", "var-p14", "var-p15", "back-p16"
    ]
    assert [bool(p["is_backcover"]) for p in pages] == [False, False, False, False, False, False, True]
    print(f"✅ P01–P20 全部独立暴力/精确 assert 验算通过！产出 {len(pages)} 页（p.10–p.16）。")
