#!/usr/bin/env python3
"""Independently enumerate the small arrangements used in the math pack."""

from collections import Counter
from itertools import combinations, permutations
from pathlib import Path
import re
from xml.etree import ElementTree as ET

MATH = Path(__file__).resolve().parents[1] / "组合数学" / "src"


def assignments(size):
    return permutations(range(1, size + 1))


def hit_counts(size, board):
    return Counter(
        sum((row, col) in board for row, col in enumerate(cols, start=1))
        for cols in assignments(size)
    )


def rook_counts(board):
    return [
        sum(
            len({row for row, _ in cells}) == k
            and len({col for _, col in cells}) == k
            for cells in combinations(board, k)
        )
        for k in range(len(board) + 1)
    ]


def adjacent(order, first, second):
    return abs(order.index(first) - order.index(second)) == 1


def fixed_points(order):
    return sum(index == item for index, item in enumerate(order, start=1))


def compatible_husbands(wives):
    size = len(wives)
    return sum(
        all(man not in (wives[i], wives[(i + 1) % size]) for i, man in enumerate(men))
        for men in assignments(size)
    )


def main():
    five_cell = {(1, 1), (1, 2), (2, 2), (2, 3), (3, 3)}
    shared_blocks = {(r, c) for r in range(1, 5) for c in range(1, 5) if (r - 1) // 2 == (c - 1) // 2}
    two_small_blocks = {(1, 1), (1, 2), (2, 2), (3, 3)}
    mock_blocks = {(1, 1), (1, 2), (2, 1), (2, 2), (3, 3), (3, 4), (4, 4)}
    chain = {(1, 1), (1, 2), (2, 2), (2, 3), (3, 3), (3, 4), (4, 4)}
    circle = {(i, j) for i in range(1, 5) for j in (i, i % 4 + 1)}
    four_wives = [wives for wives in assignments(4) if wives[0] == 1 and wives[2] == 3]

    practice = [
        sum(
            p.index("A") < p.index("B")
            and p.index("F") < p.index("C")
            and adjacent(p, "D", "E")
            and p[0] not in ("D", "E")
            for p in permutations("ABCDEF")
        ),
        sum(fixed_points(p) == 2 and p[0] != 1 for p in assignments(6)),
        hit_counts(4, five_cell)[0],
        hit_counts(5, shared_blocks)[0],
        sum(compatible_husbands(wives) for wives in assignments(3)),
        hit_counts(5, two_small_blocks)[3],
    ]
    mock = [
        sum(
            p.index("A") < p.index("B") and adjacent(p, "C", "D") and p[0] != "E"
            for p in permutations("ABCDE")
        ),
        hit_counts(6, two_small_blocks)[0],
        sum(fixed_points(p) == 2 and p[0] != 1 for p in assignments(7)),
        sum(p[0] != 1 and p[1] != 2 and fixed_points(p) > 0 for p in assignments(6)),
        hit_counts(5, mock_blocks)[0],
        hit_counts(4, chain)[0],
        hit_counts(4, circle)[1],
        sum(compatible_husbands(wives) for wives in four_wives),
        sum(
            p[0] != "0" and int(p[-1]) % 2 == 0 and not adjacent(p, "0", "1")
            for p in permutations("012345")
        ),
        sum(
            2 <= p.index("A") < p.index("B")
            and p[2] != "C"
            and adjacent(p, "D", "E")
            for p in permutations("ABCDEF")
        ),
    ]
    for filename, label, values in (
        ("practice.xml", "练习", practice),
        ("mock-exam.xml", "限时卷", mock),
    ):
        published = []
        for page in ET.parse(MATH / filename).findall("page"):
            number = None
            for block in page:
                if block.tag == "h2":
                    number = int(re.match(r"第 (\d+) 题", block.text)[1])
                elif block.tag == "h3" and block.text.startswith("完整解答"):
                    answer = int(re.fullmatch(r"完整解答(?:与评分)? · (\d+) 种", block.text)[1])
                    published.append((number, answer))
        assert published == list(enumerate(values, start=1)), (published, values)
        print(f"{label} {len(values)} 题：{values}")

    quick_example_counts = [
        sum(
            p.index("A") < p.index("B") and adjacent(p, "C", "D") and p[0] != "E"
            for p in permutations("ABCDEF")
        ),
        hit_counts(5, {(1, 1), (1, 2), (2, 2)})[0],
        hit_counts(4, {(1, 1), (1, 2), (2, 1), (2, 2), (3, 3)})[0],
        hit_counts(3, {(1, 1), (1, 2), (2, 2), (2, 3)})[0],
        sum(compatible_husbands(wives) for wives in assignments(3) if wives[0] == 1),
        hit_counts(4, {(1, 1), (2, 2)})[1],
    ]
    assert quick_example_counts == [96, 54, 4, 1, 2, 8], quick_example_counts
    assert sum(fixed_points(p) == 2 and p[0] == 1 for p in assignments(6)) == 45
    assert [sum(fixed_points(p) == 0 for p in assignments(n)) for n in range(9)] == [
        1, 0, 1, 2, 9, 44, 265, 1854, 14833
    ]

    boards = [
        (five_cell, [1, 5, 6, 1]),
        (shared_blocks, [1, 8, 20, 16, 4]),
        (two_small_blocks, [1, 4, 4, 1]),
        (mock_blocks, [1, 7, 15, 10, 2]),
        (chain, [1, 7, 15, 10, 1]),
        (circle, [1, 8, 20, 16, 2]),
    ]
    for board, coefficients in boards:
        actual = rook_counts(board)
        assert actual == coefficients + [0] * (len(actual) - len(coefficients)), actual
    print("6 个速查例题、错排表和 6 个棋盘多项式通过复核。")


if __name__ == "__main__":
    main()
