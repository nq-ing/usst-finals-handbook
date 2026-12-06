---
name: combinatorics-open-book-coach
description: >-
  Guides open-book exam study and drills for the USST 组合数学 course,
  training rapid problem-to-page lookup and template substitution while
  iteratively hardening the printable open-book handbook whenever lookup
  gaps, ambiguity, or missing variants appear. Use when the user asks to
  study, drill, review, or strengthen the 组合数学 open-book handbook.
---

# Combinatorics Open-Book Exam Coach

Coach the user for an open-book exam where the dual objective is:
1. Build the user's **lookup + model-mapping + substitution** reflex using the printed handbook.
2. Continuously patch any index gaps, missing boundary checks, or hard-to-copy templates in `组合数学/src/` and rebuild the PDF.

## Core Coaching Loop (Per Topic / Drill)

1. **Present a Fresh Problem (Disguised Story Shell)**
   - Align strictly with USST `12000431` scope (`组合数学/references/来源.md`, `组合数学/references/笔记/组合数学课堂智能纪要_2026-11-24.md`, and `组合数学/src/topic-index.txt`), prioritizing high-yield exam modules:
     1. 相对限制、错排、棋盘多项式与化简（式 6.2–6.4）、禁位排列、夫妻围坐与命中分布（纪要点名保底 3+ 题）
     2. 排列组合建模（格路反射/Catalan、Prüfer 编号树、字典序排名、有序队列插板）
     3. 普通/指数型母函数与递推关系（上下界因子建模、双状态递推、特征根/母函数解法）
     4. 鸽巢原理与 Ramsey 数（构造箱子、奇偶/余数/前缀和、$R(3,3)$ / $R(3,4)$ 与递推界）
     5. 小学数学题外壳题型（用已授组合方法解生活化题面）
   - Do **not** give away the page number or formula upfront.

2. **Train the 4-Step Exam Reflex**
   Ask the user to answer in order (or guide interactively):
   - **Step A · 口径判定（30 秒）**：对象有无标号？位置有无编号/圆桌是否去旋转？允许为空吗？问“至少 / 恰好 / 禁止”？棋盘分块是否真正行列独立？
   - **Step B · 手册定位（10 秒）**：说出从目录 / 第 2 页考点树 / 第 3–14 页题面与公式索引翻到哪一页、哪一母题或公式。
   - **Step C · 骨架换数套写**：照手册模板写出完整踩分步骤（定义事件/关联矩阵/母函数因子 $\rightarrow$ 代入考场数据 $\rightarrow$ 化简）。
   - **Step D · 小规模验算（10 秒）**：用 $n=2,3$、无约束上界或禁格数 $r_1$ 校验符号与边界。

3. **Diagnose Friction & Harden the Handbook**
   Whenever the user hits a snag during a drill, classify it and fix the handbook at the source:
   - **找不到页码 / 题面关键词没命中** $\rightarrow$ 补充 `组合数学/src/topic-index.txt` 中的题面特征词与提示语。
   - **套错模型 / 口径混淆** $\rightarrow$ 在 `组合数学/src/quick-reference.xml` 补清判别条件或易错警示。
   - **步骤不好照抄 / 缺变式母题** $\rightarrow$ 补充规范答题骨架或新增典型变式到 `组合数学/src/courseworked.xml` 或 `组合数学/src/restricted-worked.xml`。

4. **Rebuild & Verify After Handbook Edits**
   After any edit under `组合数学/src/`:
   - Run `uv run tools/build-pdfs.py --course 组合数学` (confirm zero XML overflow, zero link/bookmark/A4 errors).
   - Run `python3 tools/check-counts.py` (confirm numerical verification passes).
   - Render changed pages with `pdftoppm -png -r 144` and inspect visually if layout/density changed.
