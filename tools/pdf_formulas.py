"""Draw TeX math as positioned, searchable glyphs in a ReportLab PDF."""

from dataclasses import dataclass
from functools import lru_cache
import re

from matplotlib.font_manager import FontProperties
from matplotlib.mathtext import MathTextParser
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

PARSER = MathTextParser("path")
BOX = re.compile(r"\\boxed\{([^{}]+)\}")
CJK_ROMAN = re.compile(r"\\mathrm\{([\u3400-\u9fff]+)\}")


@lru_cache(maxsize=None)
def math_font(path):
    name = f"Math-{len(pdfmetrics.getRegisteredFontNames())}"
    pdfmetrics.registerFont(TTFont(name, path))
    return name


def parse(tex, size):
    properties = FontProperties(size=size, math_fontfamily="stix")
    return PARSER.parse(f"${tex}$", dpi=72, prop=properties)


@dataclass(frozen=True)
class Formula:
    width: float
    height: float
    depth: float
    glyphs: tuple
    rules: tuple
    boxes: tuple

    def draw(self, canvas, x, baseline):
        canvas.saveState()
        for font, size, char, dx, dy in self.glyphs:
            canvas.setFont(font, size)
            canvas.drawString(x + dx, baseline + dy, char)
        for dx, dy, width, height in self.rules:
            canvas.rect(x + dx, baseline + dy, width, height, stroke=0, fill=1)
        canvas.setLineWidth(0.5)
        for left, bottom, width, height in self.boxes:
            canvas.rect(x + left, baseline + bottom, width, height)
        canvas.restoreState()


@lru_cache(maxsize=None)
def equation(tex, size):
    # MathText lacks CJK in STIX. Reserve one em per character and draw the
    # original characters at those positions with the embedded body font.
    chinese = {}
    def reserve(match):
        for char in match[1]:
            chinese["□♢○△"[len(chinese)]] = char
        return r"\mathrm{" + "".join(chinese) + "}"

    expanded = CJK_ROMAN.sub(reserve, tex)
    boxes = []
    for match in reversed(tuple(BOX.finditer(expanded))):
        before = expanded[:match.start()]
        answer = r"\;\mathbf{" + match[1] + r"}\;"
        left = parse(before, size).width if before else 0
        right = parse(before + answer, size).width
        boxes.append((left + 0.5, -3, right - left - 1, size + 4))
        expanded = before + answer + expanded[match.end():]

    math = parse(expanded, size)
    glyphs = []
    for face, font_size, number, *position in math.glyphs:
        # Matplotlib 3.11 added the glyph index before the two coordinates.
        x, y = position[-2:]
        char = chr(number)
        name = "Handbook" if char in chinese else math_font(face.fname)
        char = chinese.get(char, char)
        if ord(char) not in pdfmetrics.getFont(name).face.charWidths:
            raise ValueError(f"Missing math glyph {char!r} in {tex!r}")
        glyphs.append((name, font_size, char, x, y))
    height = max(math.height, size + 4 if boxes else 0)
    depth = max(math.depth, 3 if boxes else 0)
    return Formula(math.width, height, depth, tuple(glyphs), tuple(math.rects), tuple(boxes))
