# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "opencv-python-headless", "pymupdf"]
# ///
"""Make a white-paper, searchable print copy of the numbered textbook pages on macOS."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import math
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import cv2
import numpy as np
import pymupdf


SOURCE_DIR = Path(__file__).resolve().parent
ORIGINALS = SOURCE_DIR.parent / "references" / "原件"
ORIGINAL = ORIGINALS / "高教社2024版教材-下载原件.pdf"
OUTPUT = ORIGINALS / "高教社2024版教材-白底OCR.pdf"
FIRST_PDF_PAGE = 10
LAST_PRINTED_PAGE = 329
TABLES = {
    # The two tables use pale cell fills that can otherwise look like paper.
    84: (0.174, 0.112, 0.958, 0.853),
    201: (0.103, 0.111, 0.883, 0.882),
}


def protect_callouts(page, rgb, pictures):
    """Find the printed red quotation icon and protect its pale callout fill."""
    height, width = rgb.shape[:2]
    small = cv2.resize(rgb, None, fx=0.20, fy=0.20, interpolation=cv2.INTER_AREA)
    h, w = small.shape[:2]
    red = small[:, :, 0].astype(np.int16)
    rose = red - np.maximum(small[:, :, 1], small[:, :, 2])
    icon = cv2.morphologyEx((rose > 24).astype(np.uint8), cv2.MORPH_CLOSE,
                           cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    _, _, stats, _ = cv2.connectedComponentsWithStats(icon, connectivity=8)
    candidates = [(x, y, dx, dy) for x, y, dx, dy, area in stats[1:]
                  if w * 0.019 <= dx <= w * 0.066 and h * 0.018 <= dy <= h * 0.055
                  and w * 0.025 <= x <= w * 0.35 and h * 0.09 <= y <= h * 0.89
                  and 0.62 <= dx / dy <= 1.55 and area >= dx * dy * 0.30]
    if not candidates:
        return
    words = page.get_text("dict", flags=pymupdf.TEXTFLAGS_DICT & ~pymupdf.TEXT_PRESERVE_IMAGES)
    lines = [line for block in words["blocks"] for line in block["lines"]]
    right_edges = [line["bbox"][2] / page.rect.width for line in lines
                   if line["bbox"][2] - line["bbox"][0] >= 0.40 * page.rect.width]
    if not right_edges:
        return
    signatures = []
    for line in lines:
        if line["bbox"][0] < 0.59 * page.rect.width:
            continue
        text = "".join(span["text"] for span in line["spans"])
        if "".join(text.split()).strip("—–-一") == "习近平":
            signatures.append(round(line["bbox"][3] / page.rect.height * h))
    right = min(w, round((np.quantile(right_edges, 0.9) + 0.011) * w))
    reach = max(2, round(h * 0.010))
    for x, y, dx, dy in candidates:
        left = max(0, x - 2)
        if right - left < 0.48 * w:
            continue
        # A real box has a downward drop in warm fill over most of its width.
        inner_left, inner_right = x + dx + round(w * 0.03), right - round(w * 0.04)
        profile = np.median(rose[:, inner_left:inner_right], axis=1)
        profile = cv2.GaussianBlur(profile.astype(np.float32), (1, 5), 0).ravel()
        drop = profile[:-2 * reach] - profile[2 * reach:]
        lower = y + dy + round(h * 0.02)
        upper = min(len(drop) + reach, y + round(h * 0.24))
        signature = min((end for end in signatures if lower <= end <= y + 0.43 * h), default=None)
        if signature is not None:
            # Long quotations share the short, right-aligned attribution near the bottom.
            lower = max(lower, signature + round(h * 0.006))
            upper = min(len(drop) + reach, signature + round(h * 0.038))
        if lower >= upper:
            continue
        scores = drop[lower - reach:upper - reach]
        if scores.max() < 1.1 and signature is None:
            continue
        bottom = (lower + int(np.argmax(scores)) if scores.max() >= 1.1
                  else signature + round(h * 0.021)) + 3
        x0, y0 = round(left / w * width), round((y - 2) / h * height)
        x1, y1 = round(right / w * width), min(height, round(bottom / h * height))
        pictures[y0:y1, x0:x1] = 255


def render_scan(page, number):
    # Render the full page. Some graphics are separate PDF image objects.
    raster = page.get_pixmap(dpi=250, alpha=False, annots=False)
    rgb = np.frombuffer(raster.samples, np.uint8).reshape(raster.height, raster.width, 3)
    pictures = np.zeros(rgb.shape[:2], np.uint8)
    for image in page.get_image_info():
        box = pymupdf.Rect(image["bbox"]) & page.rect
        fraction = box.get_area() / page.rect.get_area()
        if not 0.008 <= fraction <= 0.75:
            continue
        x0, y0, x1, y1 = (box * pymupdf.Matrix(raster.width / page.rect.width,
                                                raster.height / page.rect.height)).irect
        pictures[y0:y1, x0:x1] = 255
    if number in TABLES:
        limits = (raster.width, raster.height, raster.width, raster.height)
        x0, y0, x1, y1 = np.round(np.array(TABLES[number]) * limits).astype(int)
        pictures[y0:y1, x0:x1] = 255
    for title in page.search_for("教学要点"):
        if 0.28 < title.y0 / page.rect.height < 0.40:
            # Protect the intentional salmon gradient, including its pale tail.
            x0 = max(0, round((title.x0 / page.rect.width - 0.067) * raster.width))
            x1 = min(raster.width, x0 + round(0.785 * raster.width))
            y0 = round((title.y0 / page.rect.height - 0.010) * raster.height)
            y1 = round((title.y1 / page.rect.height + 0.010) * raster.height)
            pictures[y0:y1, x0:x1] = 255
    protect_callouts(page, rgb, pictures)
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), pictures


def remove_scan_edges(gray, ink):
    """Only clear connected scanner marks touching the edge of a narrow border."""
    height, width = gray.shape
    dark = np.zeros_like(gray, dtype=np.uint8)
    border_y, border_x = round(height * 0.045), round(width * 0.045)
    dark[:border_y] = gray[:border_y] < 119
    dark[-border_y:] = gray[-border_y:] < 119
    dark[:, :border_x] = gray[:, :border_x] < 119
    dark[:, -border_x:] = gray[:, -border_x:] < 119
    _, labels, stats, _ = cv2.connectedComponentsWithStats(dark, connectivity=8)
    marks = np.zeros_like(gray, dtype=np.uint8)
    for label, (x, y, w, h, area) in enumerate(stats[1:], 1):
        touches_edge = x <= 1 or y <= 1 or x + w >= width - 1 or y + h >= height - 1
        if touches_edge and area >= 70 and max(w / width, h / height) >= 0.045:
            # Measure only within the thin strip. A long side shadow may meet a corner.
            mask = labels[y:y + h, x:x + w] == label
            marks[y:y + h, x:x + w][mask] = 255
    marks = cv2.dilate(marks, np.ones((9, 9), np.uint8))
    ink[marks > 0] = 255


def whiten(scan, pictures):
    gray = cv2.cvtColor(scan, cv2.COLOR_BGR2GRAY)
    small = cv2.resize(gray, None, fx=0.2, fy=0.2, interpolation=cv2.INTER_AREA)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (19, 19))
    paper = cv2.morphologyEx(small, cv2.MORPH_CLOSE, kernel)
    paper = cv2.GaussianBlur(paper, (0, 0), 2)
    paper = cv2.resize(paper, (gray.shape[1], gray.shape[0])).astype(np.float32)
    deficit = np.maximum(paper - gray, 0) * 220 / np.maximum(paper, 120)
    cleaned_gray = np.clip(255 - (deficit - 17) * 1.55, 0, 255).astype(np.uint8)
    remove_scan_edges(gray, cleaned_gray)
    cleaned = cv2.cvtColor(cleaned_gray, cv2.COLOR_GRAY2BGR)

    # Preserve red headings and whole colored regions such as shaded tables.
    chroma = scan.max(axis=2) - scan.min(axis=2)
    saturation = cv2.resize(chroma, (small.shape[1], small.shape[0]), interpolation=cv2.INTER_AREA)
    dense_color = cv2.GaussianBlur((saturation > 27).astype(np.float32), (0, 0), 3)
    zone = cv2.morphologyEx((dense_color > 0.19).astype(np.uint8), cv2.MORPH_CLOSE,
                            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
    # A colored table header can be connected to a shaded column. Also protect
    # the unshaded cells inside that rectangle, including pale rules and figures.
    _, _, blocks, _ = cv2.connectedComponentsWithStats(zone, connectivity=8)
    for x, y, width, height, area in blocks[1:]:
        if width >= zone.shape[1] * 0.27 and height >= zone.shape[0] * 0.12 and area >= 450:
            zone[max(y - 2, 0):y + height + 2, max(x - 2, 0):x + width + 2] = 1
    region = cv2.resize(zone * 255, (gray.shape[1], gray.shape[0]))
    protected = np.maximum(region, pictures)
    adjusted_color = np.clip(scan.astype(np.float32) + (255 - paper[:, :, None]) * 0.72, 0, 255)
    weight = np.minimum(np.clip((chroma.astype(np.float32) - 10) / 18, 0, 1),
                        np.clip((deficit - 14) / 22, 0, 1))[:, :, None]
    cleaned = (cleaned * (1 - weight) + adjusted_color * weight).astype(np.uint8)
    cleaned[protected >= 128] = scan[protected >= 128]
    return cleaned


def robust_line(x, y, tolerance, span):
    """Fit comparable points and require support across the page."""
    slope, intercept = np.polyfit(x, y, 1)
    residuals = np.abs(y - (slope * x + intercept))
    keep = residuals < tolerance
    if keep.sum() < max(5, len(x) * 0.65) or np.ptp(x[keep]) < span:
        return None
    return np.polyfit(x[keep], y[keep], 1)


def correction(lines, width, height):
    """Use observed text baselines to estimate skew and projective convergence."""
    long_lines = []
    for line in lines:
        if line["confidence"] < 0.65 or len(line["text"]) < 13:
            continue
        a, b, c, d = np.array(line["corners"]) * (width, height)
        left, right = (a + d) / 2, (b + c) / 2
        if right[0] - left[0] >= width * 0.30:
            angle = (right[1] - left[1]) / (right[0] - left[0])
            if abs(angle) < 0.08:
                long_lines.append((left[0] / width, right[0] / width, (left[1] + right[1]) / height / 2, angle))
    if len(long_lines) < 5:
        return np.eye(3), "保留几何"

    left, right, y, angles = np.array(long_lines).T
    center = float(np.median(angles))
    horizontal = robust_line(y - 0.5, angles, 0.009, 0.35)
    fan, center = horizontal if horizontal is not None else (0, center)
    if not 0.007 <= abs(fan) <= 0.085:
        fan = 0
        center = float(np.median(angles))
    if abs(center) < 0.0025:
        center = 0

    # Full-length lines share a right margin. Their left edges can be indented.
    complete = right >= np.quantile(right, 0.55) - 0.014
    right_edge = robust_line(y[complete], right[complete], 0.012, 0.30) if complete.sum() >= 5 else None
    left_edge = robust_line(y[complete], left[complete], 0.025, 0.30) if complete.sum() >= 5 else None
    taper = 0
    if right_edge is not None and left_edge is not None:
        taper = (right_edge[0] - left_edge[0]) / np.median((right - left)[complete])
    if not 0.014 <= abs(taper) <= 0.085:
        taper = 0
    if not (center or fan or taper):
        return np.eye(3), "保留几何"

    # Center the transform, and keep the entire scan inside the output canvas.
    normalize = np.array([[1 / width, 0, -0.5], [0, 1 / height, -0.5], [0, 0, 1]])
    straighten = np.array([[1, 0, 0], [-center * width / height, 1, 0],
                           [fan * width / height, taper, 1]])
    transform = np.linalg.inv(normalize) @ straighten @ normalize
    return transform, "梯形" if fan or taper else "倾斜"


def transform_page(image, lines):
    height, width = image.shape[:2]
    transform, mode = correction(lines, width, height)
    if mode == "保留几何":
        return image, lines, mode

    edges = np.float32([[[0, 0], [width, 0], [width, height], [0, height]]])
    corners = cv2.perspectiveTransform(edges, transform)[0]
    left, top = np.floor(corners.min(axis=0)).astype(int)
    right, bottom = np.ceil(corners.max(axis=0)).astype(int)
    shift = np.array([[1, 0, -left], [0, 1, -top], [0, 0, 1]])
    transform = shift @ transform
    warped = cv2.warpPerspective(image, transform, (right - left, bottom - top),
                                 flags=cv2.INTER_CUBIC, borderValue=(255, 255, 255))
    for line in lines:
        corners = np.float32(line["corners"]) * (width, height)
        mapped = cv2.perspectiveTransform(corners[None, :, :], transform)[0]
        line["corners"] = (mapped / (right - left, bottom - top)).tolist()
    return warped, lines, mode


def process_scans(original, executable, staging, numbers):
    cv2.setNumThreads(2)
    with pymupdf.open(original) as book, subprocess.Popen(
        [executable], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1,
    ) as vision:
        for number in numbers:
            scan, pictures = render_scan(book[FIRST_PDF_PAGE + number - 2], number)
            image = whiten(scan, pictures)
            path = staging / f"{number:03}.jpg"
            if not cv2.imwrite(str(path), image, [cv2.IMWRITE_JPEG_QUALITY, 94]):
                raise OSError(f"无法保存教材第 {number} 页 OCR 输入")
            vision.stdin.write(f"{path}\n")
            response = vision.stdout.readline()
            if not response:
                raise RuntimeError(f"Vision 无法识别教材第 {number} 页")
            image, lines, mode = transform_page(image, json.loads(response))
            if not cv2.imwrite(str(path), image, [cv2.IMWRITE_JPEG_QUALITY, 87,
                                                  cv2.IMWRITE_JPEG_OPTIMIZE, 1]):
                raise OSError(f"无法保存教材第 {number} 页")
            if not any(line["text"].strip() for line in lines):
                raise ValueError(f"教材第 {number} 页未识别到文字")
            metrics = {"size": image.shape[:2][::-1], "geometry": mode, "lines": lines}
            path.with_suffix(".json").write_text(json.dumps(metrics, ensure_ascii=False), encoding="utf-8")
            if number % 40 == 0:
                print(f"教材第 {number} 页已处理", flush=True)
        vision.stdin.close()
        if vision.wait() != 0:
            raise RuntimeError("Vision OCR 进程异常退出")


def write_pdf(staging, output, numbers):
    with pymupdf.open() as book:
        font = pymupdf.Font(fontname="china-s")
        for number in numbers:
            path = staging / f"{number:03}.jpg"
            data = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
            width, height = (pixels * 72 / 250 for pixels in data["size"])
            page = book.new_page(width=width, height=height)
            page.insert_image(page.rect, filename=path)
            shape = page.new_shape()
            for line in data["lines"]:
                content = line["text"].strip()
                if not content or line["confidence"] < 0.35:
                    continue
                a, b, c, d = np.array(line["corners"]) * (width, height)
                length = np.linalg.norm(b - a)
                size = max(1, (np.linalg.norm(d - a) + np.linalg.norm(c - b)) / 2)
                baseline = a * 0.17 + d * 0.83
                origin = pymupdf.Point(*baseline)
                angle = math.atan2(b[1] - a[1], b[0] - a[0])
                scale = length / max(font.text_length(content, fontsize=size), 0.01)
                matrix = pymupdf.Matrix(scale, 1) * pymupdf.Matrix(-math.degrees(angle))
                shape.insert_text(origin, content, fontname="china-s", fontsize=size,
                                  morph=(origin, matrix), render_mode=3)
            shape.commit()
        book.set_page_labels([{"startpage": index, "style": "D", "firstpagenum": number}
                              for index, number in enumerate(numbers)
                              if index == 0 or number != numbers[index - 1] + 1])
        book.set_metadata({"title": "新时代中国特色社会主义理论与实践（2024 年版）· 白底 OCR",
                           "producer": "Apple Vision · OpenCV · PyMuPDF"})
        book.save(output, garbage=4, deflate=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ORIGINAL)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--sample", type=int, nargs="+", help="仅生成指定的印刷页，用于对照校样")
    args = parser.parse_args()
    if args.source.resolve() == args.output.resolve() or (args.sample and args.output == OUTPUT):
        parser.error("请为处理副本或校样指定独立的输出文件")
    numbers = sorted(set(args.sample)) if args.sample else list(range(1, LAST_PRINTED_PAGE + 1))
    if args.jobs < 1 or not 1 <= numbers[0] <= numbers[-1] <= LAST_PRINTED_PAGE:
        parser.error("并行任务至少为 1，印刷页须在 1–329 之间")
    with pymupdf.open(args.source) as source:
        if source.page_count != 340:
            parser.error("预期下载原件为 340 页")
    workers = min(args.jobs, len(numbers))
    with TemporaryDirectory(dir=args.output.parent) as directory:
        staging = Path(directory)
        executable = staging / "textbook-ocr"
        subprocess.run(["swiftc", "-O", SOURCE_DIR / "textbook-ocr.swift", "-o", executable], check=True)
        print(f"本地 OCR · {len(numbers)} 个印刷页 · {workers} 个进程", flush=True)
        with ProcessPoolExecutor(max_workers=workers) as pool:
            jobs = [pool.submit(process_scans, args.source, executable, staging, numbers[i::workers])
                    for i in range(workers)]
            for job in jobs:
                job.result()
        output = staging / "textbook.pdf"
        write_pdf(staging, output, numbers)
        with pymupdf.open(output) as result:
            if len(result) != len(numbers) or any(
                page.get_label() != str(number) or not page.get_text().strip()
                for page, number in zip(result, numbers, strict=True)
            ):
                raise ValueError("白底副本缺页、缺少 OCR 文字或印刷页号有误")
        output.replace(args.output)
        geometry = [json.loads((staging / f"{number:03}.json").read_text())["geometry"]
                    for number in numbers]
        print(f"{args.output.name} · 梯形 {geometry.count('梯形')} 页 · 旋正 {geometry.count('倾斜')} 页"
              f" · 保留几何 {geometry.count('保留几何')} 页")


if __name__ == "__main__":
    main()
