"""Obtain PowerPoint's native PDF and prepare its dark master for print."""

from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from pypdf import PdfReader, PdfWriter
from pypdf.generic import FloatObject, RectangleObject

from pdf_slide_backgrounds import clear_course_slide_background
from pdf_slide_fixes import apply_slide_fixes


PRINT_COLORS = {
    (1, 1, 1): (0, 0, 0),
    (0, 0, 0.4): (1, 1, 1),  # Blue masks match the new white master.
    (1, 0.8, 0.4): (0.48, 0.28, 0.04),
    (1, 1, 0): (0.42, 0.35, 0),
    (1, 0.6, 0): (0.57, 0.28, 0),
    (0.4, 1, 0.4): (0.08, 0.38, 0.23),
}
COLOR_OPERATORS = {b"sc", b"SC", b"scn", b"SCN", b"rg", b"RG"}


def native_pdf(source, expected_count, *, hide_master_from=0):
    cache = source.parent / ("PowerPoint省墨导出" if hide_master_from else "PowerPoint导出")
    if hide_master_from > 1:
        cache /= f"从第{hide_master_from}张"
    output = cache / source.with_suffix(".pdf").name
    if output.is_file() and output.stat().st_mtime >= source.stat().st_mtime:
        found = len(PdfReader(output).pages)
        if found == expected_count:
            return output

    office_documents = Path.home() / "Library/Containers/com.microsoft.Powerpoint/Data/Documents"
    if not office_documents.is_dir():
        raise SystemExit(f"缺少 PowerPoint 原生导出 {output}。请在 macOS 的 Microsoft PowerPoint 导出全部 {expected_count} 张。")
    script = Path(__file__).with_name("export-powerpoint.applescript")
    # Office can access these temporary copies without an additional file picker.
    with TemporaryDirectory(prefix="usst-export-", dir=office_documents) as working:
        directory = Path(working)
        copy = directory / directory.with_suffix(source.suffix).name
        exported = directory / "export.pdf"
        shutil.copyfile(source, copy)
        command = ["osascript", script, copy, exported, copy.name]
        if hide_master_from:
            command.append(str(hide_master_from))
        subprocess.run(command, check=True)
        found = len(PdfReader(exported).pages)
        if found != expected_count:
            raise ValueError(f"{source.name}: 预期 {expected_count} 张，PowerPoint 导出 {found} 张")
        output.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=output.parent) as cache:
            pending = Path(cache) / output.name
            shutil.copyfile(exported, pending)
            pending.replace(output)
    return output


def _master_blocks(operations, page):
    """Locate the contiguous PowerPoint master art before foreground content."""
    depth = 0
    start = 0
    blocks = []
    for position, (_, operator) in enumerate(operations):
        if operator == b"q":
            if not depth:
                start = position
            depth += 1
        elif operator == b"Q":
            depth -= 1
            if not depth:
                blocks.append((start, position + 1))
    shading_blocks = [
        (start, end) for start, end in blocks
        if any(operator == b"sh" for _, operator in operations[start:end])
    ]
    if not shading_blocks:
        raise ValueError("找不到 PPT 蓝底图层")
    first, last = shading_blocks[0][0], shading_blocks[-1][1]
    master = operations[first:last]
    if (sum(operator == b"sh" for _, operator in master) not in (10, 11)
            or any(operator in {b"BT", b"Do", b"INLINE IMAGE"} for _, operator in operations[:last])):
        raise ValueError("PPT 蓝底图层与已核对的 PowerPoint 版式不符")
    if len(shading_blocks) == 9:
        # Slide 64 paints the master base with a solid navy fill instead of a gradient.
        prior_start, prior_end = next(block for block in blocks if block[1] == first)
        prior = operations[prior_start:prior_end]
        points = {(round(float(args[0])), round(float(args[1]))) for args, op in prior if op in (b"m", b"l")}
        width, height = round(float(page.cropbox.width)), round(float(page.cropbox.height))
        if points != {(0, 0), (0, height), (width, 0), (width, height)} or not any(
            op == b"sc" and tuple(map(float, args)) == (0, 0, 0.4) for args, op in prior
        ):
            raise ValueError("无法确认 PPT 蓝底实色图层")
        first = prior_start
    return first, last


def _use_white_master(page):
    stream = page.get_contents()
    operations = stream.operations
    first, last = _master_blocks(operations, page)
    foreground = []
    for args, operator in operations[last:]:
        if operator in COLOR_OPERATORS and len(args) == 3 and all(isinstance(arg, (int, float)) for arg in args):
            color = PRINT_COLORS.get(tuple(map(float, args)))
            if color is not None:
                args = [FloatObject(value) for value in color]
        foreground.append((args, operator))
    stream.operations = operations[:first] + foreground
    page.replace_contents(stream)
    page.compress_content_streams()


def print_slide_pdf(source, output, *, white_master=False, background=None, extra_margins=None, slide_fixes=None):
    writer = PdfWriter(clone_from=source)
    if white_master:
        for ordinal, page in enumerate(writer.pages, 1):
            try:
                _use_white_master(page)
            except (ValueError, StopIteration) as error:
                raise ValueError(f"{source.name} 第 {ordinal} 张: {error}") from error
    if background:
        for ordinal, page in enumerate(writer.pages, 1):
            stream = page.get_contents()
            operations = stream.operations
            try:
                clear_course_slide_background(page, operations, background, ordinal)
            except ValueError as error:
                raise ValueError(f"{source.name} 第 {ordinal} 张: {error}") from error
            stream.operations = operations
            page.replace_contents(stream)
            page.compress_content_streams()
    if slide_fixes:
        for ordinal, page in enumerate(writer.pages, 1):
            stream = page.get_contents()
            operations = list(stream.operations)
            try:
                apply_slide_fixes(operations, slide_fixes, ordinal)
            except ValueError as error:
                raise ValueError(f"{source.name} 第 {ordinal} 张: {error}") from error
            stream.operations = operations
            page.replace_contents(stream)
            page.compress_content_streams()
    for slide, (extra_left, extra_right) in (extra_margins or {}).items():
        page = writer.pages[int(slide) - 1]
        left, bottom, right, top = map(float, page.cropbox)
        # Quartz retains objects beyond the slide edge. Include them in the print crop.
        enlarged = RectangleObject((left - extra_left, bottom, right + extra_right, top))
        page.mediabox = enlarged
        page.cropbox = enlarged
    writer.write(output)
