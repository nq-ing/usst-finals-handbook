"""Remove verified background art without changing the foreground PDF operators."""

from pypdf.generic import FloatObject


QUARTZ_FILL = [b"sc", b"m", b"l", b"l", b"l", b"h", b"f"]
TABU_PICTURES = {
    ((800, 300), (720, 0, 0, 311, 0, 264)),
    ((800, 300), (740, 0, 0, 220, 0, 378)),
    ((800, 300), (740, 0, 0, 220, 8, 368)),
    ((3000, 190), (720, 0, 0, 46, 0, 494)),
    ((3000, 190), (720, 0, 0, 46, 0, 349)),
    ((3000, 190), (720, 0, 0, 46, 0, 491)),
    ((2989, 190), (717, 0, 0, 46, 0, 494)),
}
FISH_PICTURES = {
    ((960, 720), (720, 0, 0, 540, 0, 0)),
    ((960, 75), (720, 0, 0, 56, 0, 484)),
}
IMMUNE_EQUATIONS = {
    22: [(403, 390, 498, 436), (498, 341, 644, 524)],
    25: [(3, 229, 720, 297), (208, 351, 502, 439), (273, 439, 389, 468)],
    27: [(15, 223, 720, 287), (222, 343, 524, 439), (287, 439, 412, 461)],
    29: [(4, 211, 720, 276), (204, 343, 494, 418), (267, 418, 388, 457)],
    34: [(2, 232, 387, 300), (1, 340, 385, 413), (155, 455, 462, 510)],
    35: [(145, 271, 609, 324), (154, 351, 609, 400)],
    41: [(33, 201, 336, 309), (26, 421, 352, 470)],
}


def _remove_picture_draws(page, operations, pictures, expected):
    """Match native background images by pixel dimensions and placement."""
    resources = page["/Resources"].get("/XObject", {})
    removed = 0
    for index in range(len(operations) - 2, 1, -1):
        args, op = operations[index]
        if op != b"Do" or [item[1] for item in operations[index-2:index+2]] != [b"q", b"cm", b"Do", b"Q"]:
            continue
        image = resources[args[0]]
        size = image.get("/Width"), image.get("/Height")
        placement = tuple(round(float(v)) for v in operations[index-1][0])
        if (size, placement) in pictures:
            del operations[index-2:index+2]
            removed += 1
    if removed != expected:
        raise ValueError(f"找到 {removed} 个底图绘制，预期 {expected} 个")


def _check_full_page_fill(page, operations, index, gray):
    width, height = float(page.mediabox.width), float(page.mediabox.height)
    fill, *path = operations[index:index+7]
    if ([op for _, op in (fill, *path)] != QUARTZ_FILL
            or len(fill[0]) != 3 or any(abs(float(v) - gray) > .001 for v in fill[0])
            or [tuple(round(float(v), 2) for v in args) for args, _ in path[:4]]
            != [(0, height), (width, height), (width, 0), (0, 0)]):
        raise ValueError("整页底色与已核对的 PowerPoint 原生导出不符")


def _rectangle(page, bounds):
    left, top, right, bottom = bounds
    return [FloatObject(v) for v in (left, float(page.mediabox.height)-bottom, right-left, bottom-top)]


def _background_panels(page, operations, index, rgb, rectangles):
    if not rectangles:
        return
    panels = [([], b"q"), ([FloatObject(v) for v in rgb], b"rg")]
    for bounds in rectangles:
        panels.extend([(_rectangle(page, bounds), b"re"), ([], b"f")])
    operations[index:index] = [*panels, ([], b"Q")]


def _tabu_panels(number):
    if number in range(2, 17):
        right = (244, 179, 115, 123, 115, 115, 115, 179, 244, 244, 244, 276, 147, 172, 172)[number - 2]
        aside = [(475, 314, 599, 353)] if number == 14 else []
        return [(37, 51, right, 99), *aside]
    if number in range(23, 48):
        return [(0, 1, 196, 47)]
    return {
        1: [(32, 102, 260, 150)],
        22: [(40, 50, 440, 94), (21, 145, 148, 185)],
        48: [(44, 54, 338, 94), (37, 210, 494, 261), (37, 262, 372, 309)],
        49: [(32, 88, 176, 136)],
    }.get(number, ())


def _wolves(page, operations, number):
    if number == 1:
        # The cover title and colored squares depend on the master. Remove only the left gradient.
        gradient = operations[32:46]
        if ([op for _, op in gradient] !=
                [b"q", b"m", b"l", b"l", b"l", b"h", b"W", b"n", b"ri", b"q", b"cm", b"sh", b"Q", b"Q"]
                or tuple(map(float, gradient[2][0])) != (276, 540)):
            raise ValueError("狼群封面左渐变与已核对的 PowerPoint 原生导出不符")
        del operations[32:46]
    elif number > 8:
        return
    bands = []
    swatch = (0, 0, 125) if number == 1 else (21, 21, 136)
    for index, (args, operator) in enumerate(operations):
        if operator != b"sc" or tuple(round(float(v)*255) for v in args) != swatch:
            continue
        path = operations[index:index+7]
        if [op for _, op in path] != QUARTZ_FILL:
            continue
        xs, ys = zip(*(tuple(map(float, points)) for points, _ in path[1:5]))
        width = max(xs)-min(xs)
        if number == 1 and 584 < width < 586 and 206 < min(ys) < 209 and 406 < max(ys) < 408:
            bands.append(index)
        elif number != 1 and width > 715 and min(ys) > 360 and max(ys) >= 539:
            bands.append(index)
    if len(bands) != 1:
        raise ValueError("狼群标题底色与已核对的 PowerPoint 原生导出不符")
    index = bands[0]
    if number == 1:
        bounds = (244, 187, 698, 279)
    else:
        top = (57, 50, 50, 42, 47, 47, 47)[number - 2] - 6
        bounds = (2, top, 278, top+78)
    operations[index+1:index+7] = [(_rectangle(page, bounds), b"re"), ([], b"f")]


def _white_code_panels(operations, number):
    count = 0
    for index, (args, operator) in enumerate(operations):
        if operator != b"scn" or len(args) != 3 or tuple(round(float(v)*255) for v in args) != (243, 244, 245):
            continue
        path = operations[index+1:index+13]
        if [op for _, op in path] != [b"gs", b"m", b"l", b"c", b"l", b"c", b"l", b"c", b"l", b"c", b"h", b"f*"]:
            raise ValueError("代码底色的图形与已核对原稿不符")
        operations[index] = ([FloatObject(1)]*3, operator)
        count += 1
    if count != (0 if number == 1 else 2 if number == 6 else 1):
        raise ValueError(f"代码底色数量不符：{count}")


def clear_course_slide_background(page, operations, profile, number):
    if profile == "tabu":
        expected = 2 if number == 22 else int(number not in range(17, 22))
        _remove_picture_draws(page, operations, TABU_PICTURES, expected)
        _check_full_page_fill(page, operations, 17, .588)
        operations[17] = ([FloatObject(1)]*3, b"sc")
        _background_panels(page, operations, 24, (.29,)*3, _tabu_panels(number))
        if number == 4:
            # Original formula and prose overlap at nearby baselines. Retain their common gray.
            formulas = [(75, 329, 360, 367), (99, 374, 216, 408), (546, 373, 585, 410), (293, 453, 411, 487)]
            _background_panels(page, operations, 24, (.588,)*3, formulas)
    elif profile == "fish":
        _remove_picture_draws(page, operations, FISH_PICTURES, 2 if number in {2, 3} else 1)
        if 2 <= number <= 18 and number != 4:
            _check_full_page_fill(page, operations, 17, 1)
            right = 241 if number in {2, 3, 5} else 121
            _background_panels(page, operations, 24, (.29,)*3, [(13, 12, right, 46)])
    elif profile == "wolves":
        _wolves(page, operations, number)
    elif profile == "immune":
        _check_full_page_fill(page, operations, 17, 0)
        operations[17] = ([FloatObject(.32)]*3, b"sc")
        _background_panels(page, operations, 24, (.96,)*3, IMMUNE_EQUATIONS.get(number, ()))
        if number == 31:
            # Black equations share some glyph edges with the cream pseudocode.
            equations = [(455, 177, 682, 209), (337, 260, 381, 280), (205, 344, 415, 384),
                         (228, 386, 341, 422), (406, 385, 506, 425), (561, 385, 666, 425),
                         (184, 447, 330, 480)]
            _background_panels(page, operations, 24, (.63,)*3, equations)
    elif profile == "code-panels":
        _white_code_panels(operations, number)
    else:
        raise ValueError(f"未知课件母版 {profile}")
