"""Repair verified macOS PowerPoint PDF export defects on specific course slides."""

from pypdf.generic import ArrayObject, FloatObject, NameObject, TextStringObject


def _shift_cm(operations, tx, ty, dx=0.0, dy=0.0, *, expect_tj=None):
    matched = 0
    for index, (args, operator) in enumerate(operations):
        if operator != b"cm" or len(args) != 6:
            continue
        if abs(float(args[4]) - tx) >= 0.05 or abs(float(args[5]) - ty) >= 0.05:
            continue
        if expect_tj is not None:
            tjs = [
                str(operations[pos][0][0])
                for pos in range(index + 1, min(index + 9, len(operations)))
                if operations[pos][1] == b"Tj"
            ]
            if not tjs or tjs[0] != expect_tj:
                continue
        updated = list(args)
        updated[4] = FloatObject(float(args[4]) + dx)
        updated[5] = FloatObject(float(args[5]) + dy)
        operations[index] = (updated, operator)
        matched += 1
    if matched != 1:
        raise ValueError(f"位移定位 ({tx}, {ty}) 命中 {matched} 处，预期 1 处")


def _replace_tj_array(operations, tx, ty, new_array, *, dx=0.0, dy=0.0, expect_tj=None):
    matched = 0
    for index, (args, operator) in enumerate(operations):
        if operator != b"cm" or len(args) != 6:
            continue
        if abs(float(args[4]) - tx) >= 0.05 or abs(float(args[5]) - ty) >= 0.05:
            continue
        for pos in range(index + 1, min(index + 9, len(operations))):
            if operations[pos][1] not in (b"Tj", b"TJ"):
                continue
            if expect_tj is not None and (
                operations[pos][1] != b"Tj" or str(operations[pos][0][0]) != expect_tj
            ):
                continue
            if dx or dy:
                updated = list(args)
                updated[4] = FloatObject(float(args[4]) + dx)
                updated[5] = FloatObject(float(args[5]) + dy)
                operations[index] = (updated, operator)
            array = ArrayObject([
                TextStringObject(item) if isinstance(item, str) else FloatObject(item)
                for item in new_array
            ])
            operations[pos] = ([array], b"TJ")
            matched += 1
            break
    if matched != 1:
        raise ValueError(f"改写文本数组 ({tx}, {ty}) 命中 {matched} 处，预期 1 处")


def _fix_combinatorics_ppt1(operations, ordinal):
    """Correct Windows-to-macOS font-metric drift on hand-placed floating textboxes."""
    if ordinal == 19:
        # Separate red vertical bar from '用' and 'P(n,r)' on line 4.
        _shift_cm(operations, 475.2, -270.48, dx=7.5, expect_tj="'")
        _shift_cm(operations, 481.2, -271.68, dx=9.0, expect_tj="IJ:K?")
        _shift_cm(operations, 577.2, -271.68, dx=9.0, expect_tj="L")
    elif ordinal == 31:
        # Wallis formula: realign floating exponents and integral limits.
        _shift_cm(operations, 199.2, -191.52, dx=-24.0, dy=2.0, expect_tj="!")
        for ty in (-195.6, -204.48, -213.6):
            _shift_cm(operations, 368.575, ty, dx=-19.0)
        _shift_cm(operations, 373.075, -213.6, dx=-19.0)
        for tx in (205.2, 215.2, 221.825):
            _shift_cm(operations, tx, -267.36, dx=-3.0)
        _replace_tj_array(operations, 439.2, -268.56, ["!"], dx=-21.0, expect_tj='!"""""""""""')
        for tx in (504.2, 514.2, 520.825):
            _shift_cm(operations, tx, -268.56, dx=-27.0)
        for tx, ty in ((211.2, -297.84), (211.2, -304.8), (215.2, -312.96), (215.2, -335.76)):
            _shift_cm(operations, tx, ty, dx=-14.0)
        _replace_tj_array(operations, 331.2, -306.96, ["!"], dx=-29.0, expect_tj='!"""""""""""""')
        for tx in (406.2, 416.2, 422.825):
            _shift_cm(operations, tx, -306.96, dx=-30.0)
    elif ordinal == 32:
        # Align 'k+1' and 'k' over 'sin x < sin x'.
        _replace_tj_array(operations, 331.2, -376.56, ["#%", 1.5, "&", -4150, "#"], dx=-21.0, dy=2.0)
    elif ordinal == 36:
        # Align three integral upper/lower limit pairs (n/1) over ∫, |, ∫.
        _replace_tj_array(
            operations, 184.7, -134.64, ["4", -5800, "4", -1420, "4"],
            dx=-21.0, dy=7.0, expect_tj='4""""""""""""""""""""""""4""""""""4',
        )
        _replace_tj_array(
            operations, 184.7, -163.68, ["(", -5800, "(", -1420, "("],
            dx=-21.0, dy=-6.0, expect_tj='(""""""""""""""""""""""""(""""""""(',
        )
    elif ordinal == 38:
        # Stirling derivation: separate √ from 'ln' and '1-b_n', center n/e over bar.
        _shift_cm(operations, 470.7, -362.4, dx=11.0, expect_tj="X")
        _shift_cm(operations, 522.0, 198.0, dy=3.0)
        _shift_cm(operations, 350.7, -408.96, dx=10.0, expect_tj="X")
        _shift_cm(operations, 402.0, 151.375, dy=3.0)
        for tx in (151.2, 161.2, 167.825, 177.825):
            _shift_cm(operations, tx, -452.4, dx=-14.0, dy=9.0)
        _shift_cm(operations, 169.2, -466.56, dx=-5.0, expect_tj="X")
        _shift_cm(operations, 220.5, 93.75, dx=-6.0, dy=2.0)
        _shift_cm(operations, 241.2, -447.6, dx=-13.0, expect_tj="1")
        _shift_cm(operations, 241.2, -470.64, dx=-13.0, expect_tj=",")
        _shift_cm(operations, 277.2, -440.64, dx=-10.0, expect_tj="4")
    elif ordinal == 39:
        # Stirling conclusion: align 1-b_n, radical overbars, and centered n/e.
        for tx in (181.2, 191.2, 197.825, 207.825):
            _shift_cm(operations, tx, -136.56, dx=-12.0)
        _shift_cm(operations, 336.0, 330.0, dx=-14.0, dy=3.0)
        _shift_cm(operations, 348.0, 192.0, dx=-12.0, dy=3.0)
        _shift_cm(operations, 379.2, -359.52, dx=-16.0, expect_tj="(")
        _shift_cm(operations, 379.2, -386.64, dx=-16.0, expect_tj="D")
        _shift_cm(operations, 409.2, -348.48, dx=-6.0, expect_tj="1")


# Exact EMR_EXTTEXTOUTW OutputDx arrays extracted from MathType EMF BLIP#45
# in 上理一网畅学-组合数学-第3章.ppt (dropped by macOS PowerPoint PDF export).
PPT3_SLIDE35_EMF_RUNS = [
    (
        (("/TT193", "&'()*#"),),
        list(zip(["/TT193"] * 6, "&'()*#", [192, 600, 679, 492, 180, 768])),
    ),
    (
        (("/TT193", "$$$"),),
        list(zip(["/TT193"] * 3, "$$$", [984, 975, 768])),
    ),
    (
        (("/TT193", "\"&'!&'\"$!\"$!\"$!$&"),),
        list(zip(
            ["/TT193"] * 17,
            "\"&'!&'\"$!\"$!\"$!$&",
            [132, 192, 192, 534, 192, 192, 96, 774, 126, 96, 750, 126, 96, 756, 498, 192, 768],
        )),
    ),
    (
        (("/TT193", "()*"),),
        list(zip(["/TT193"] * 3, "()*", [984, 972, 768])),
    ),
    (
        (("/TT184", "=="), ("/TT185", "##")),
        [("/TT184", "=", 786), ("/TT184", "=", 727), ("/TT185", "#", 492), ("/TT185", "#", 768)],
    ),
    (
        (("/TT184", "="), ("/TT185", "!!!"), ("/TT184", "=")),
        [
            ("/TT184", "=", 1020),
            ("/TT185", "!", 996),
            ("/TT185", "!", 972),
            ("/TT185", "!", 750),
            ("/TT184", "=", 768),
        ],
    ),
]


def _match_tm_run(operations, start, expected_pairs):
    if operations[start][1] != b"Tm":
        return None
    cursor = start + 1
    for font_name, text in expected_pairs:
        if cursor + 1 >= len(operations):
            return None
        tf_args, tf_op = operations[cursor]
        tj_args, tj_op = operations[cursor + 1]
        if tf_op != b"Tf" or str(tf_args[0]) != font_name or tj_op != b"Tj" or str(tj_args[0]) != text:
            return None
        cursor += 2
    return cursor


def _fix_combinatorics_ppt3(operations, ordinal):
    """Restore per-character EMF OutputDx spacing on slide 35 (Euler totient example)."""
    if ordinal != 35:
        return
    matched_runs = 0
    rebuilt = []
    index = 0
    while index < len(operations):
        replaced = False
        for expected_pairs, expanded in PPT3_SLIDE35_EMF_RUNS:
            end = _match_tm_run(operations, index, expected_pairs)
            if end is None:
                continue
            a, b, c, d, x, y = (float(value) for value in operations[index][0])
            cur_x = x
            for font_name, ch, dx in expanded:
                rebuilt.append((
                    [FloatObject(a), FloatObject(b), FloatObject(c), FloatObject(d), FloatObject(cur_x), FloatObject(y)],
                    b"Tm",
                ))
                rebuilt.append(([NameObject(font_name), FloatObject(1)], b"Tf"))
                rebuilt.append(([TextStringObject(ch)], b"Tj"))
                cur_x += dx
            index = end
            matched_runs += 1
            replaced = True
            break
        if not replaced:
            rebuilt.append(operations[index])
            index += 1
    if matched_runs != len(PPT3_SLIDE35_EMF_RUNS):
        raise ValueError(f"第 35 张 EMF 文本段命中 {matched_runs} 处，预期 {len(PPT3_SLIDE35_EMF_RUNS)} 处")
    operations[:] = rebuilt


SLIDE_FIXERS = {
    "combinatorics-ppt1": _fix_combinatorics_ppt1,
    "combinatorics-ppt3": _fix_combinatorics_ppt3,
}


def apply_slide_fixes(operations, profile, ordinal):
    fixer = SLIDE_FIXERS.get(profile)
    if fixer is None:
        raise ValueError(f"未知的幻灯片修复配置：{profile}")
    fixer(operations, ordinal)
