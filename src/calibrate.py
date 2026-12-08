from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from config import (
    BOARD_LEFT,
    BOARD_TOP,
    CALIBRATION_PATH,
    CELL,
    GRID_COLS,
    GRID_ROWS,
    OUT,
    Calibration,
)


def load_image(path: str | Path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.uint8)


def _saturation_mask(image: np.ndarray) -> np.ndarray:
    values = image.astype(np.float32) / 255.0
    maximum = values.max(axis=2)
    minimum = values.min(axis=2)
    saturation = np.where(maximum > 1e-4, (maximum - minimum) / np.maximum(maximum, 1e-4), 0.0)
    return (saturation > 0.45) & (maximum > 0.25)


def _best_period(signal: np.ndarray, low: int, high: int) -> int:
    values = np.asarray(signal, dtype=np.float32)
    values = values - values.mean()
    scored: list[tuple[float, int]] = []
    for period in range(low, high + 1):
        left = values[:-period]
        right = values[period:]
        if left.size == 0:
            continue
        scored.append((float((left * right).mean()), period))
    if not scored:
        return (low + high) // 2
    scored.sort(reverse=True)
    return scored[0][1]


def _best_axis_offset(signal: np.ndarray, cell: int, count: int) -> tuple[int, float]:
    margin = max(3, int(round(cell * 0.10)))
    boundary = max(1, int(round(cell * 0.025)))
    limit = len(signal) - count * cell
    if limit < 0:
        return 0, float("-inf")

    best_start = 0
    best_score = float("-inf")
    for start in range(limit + 1):
        interior = float(
            np.mean(
                [
                    signal[start + index * cell + margin : start + (index + 1) * cell - margin].mean()
                    for index in range(count)
                ]
            )
        )
        border = float(
            np.mean(
                [
                    signal[max(0, start + index * cell - boundary) : min(len(signal), start + index * cell + boundary + 1)].mean()
                    for index in range(1, count)
                ]
            )
        )
        score = interior - border
        if score > best_score:
            best_score = score
            best_start = start
    return best_start, best_score


def detect_board(image: np.ndarray) -> Calibration | None:
    height, width = image.shape[:2]
    mask = _saturation_mask(image)

    row_signal = mask[:, int(width * 0.35) : int(width * 0.97)].mean(axis=1)
    col_signal = mask[int(height * 0.25) : int(height * 0.98), :].mean(axis=0)
    if row_signal.size == 0 or col_signal.size == 0:
        return None

    row_period = _best_period(row_signal, 70, 110)
    col_period = _best_period(col_signal, 70, 110)
    estimate = int(round((row_period + col_period) / 2))

    best: tuple[float, int, int, int, float, float] | None = None
    for cell in range(max(60, estimate - 2), min(120, estimate + 2) + 1):
        top, row_score = _best_axis_offset(row_signal, cell, GRID_ROWS)
        left, col_score = _best_axis_offset(col_signal, cell, GRID_COLS)
        score = row_score + col_score
        if best is None or score > best[0]:
            best = (score, cell, left, top, row_score, col_score)

    if best is None:
        return None
    _, cell, left, top, row_score, col_score = best
    if row_score < 0.25 or col_score < 0.25:
        return None
    if left < 0 or top < 0 or left + GRID_COLS * cell > width or top + GRID_ROWS * cell > height:
        return None

    return Calibration(left=left, top=top, cell=cell, cols=GRID_COLS, rows=GRID_ROWS, source="detected")


def default_calibration() -> Calibration:
    return Calibration(
        left=BOARD_LEFT,
        top=BOARD_TOP,
        cell=CELL,
        cols=GRID_COLS,
        rows=GRID_ROWS,
        source="run.png",
    )


def load_calibration(path: Path = CALIBRATION_PATH) -> Calibration:
    if not path.exists():
        return default_calibration()
    return Calibration.from_dict(json.loads(path.read_text(encoding="utf-8")))


def save_calibration(calibration: Calibration, path: Path = CALIBRATION_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(calibration.to_dict(), indent=2), encoding="utf-8")


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\segoeui.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def draw_overlay(image: np.ndarray, calibration: Calibration, path: Path) -> Path:
    canvas = Image.fromarray(image.copy())
    draw = ImageDraw.Draw(canvas)
    left, top = calibration.left, calibration.top
    cell = calibration.cell
    for col in range(calibration.cols + 1):
        x = left + col * cell
        draw.line([(x, top), (x, top + calibration.height)], fill=(0, 255, 255), width=1)
    for row in range(calibration.rows + 1):
        y = top + row * cell
        draw.line([(left, y), (left + calibration.width, y)], fill=(0, 255, 255), width=1)
    font = _font(14)
    for row in range(calibration.rows):
        for col in range(calibration.cols):
            cx, cy = calibration.cell_center(col, row)
            draw.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=(255, 255, 0))
            draw.text((cx - 9, cy - 20), f"{col},{row}", fill=(255, 255, 255), font=font)
    path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(path)
    return path


def calibrate_from_image(image_path: str | Path, use_detection: bool = True) -> Calibration:
    image = load_image(image_path)
    calibration = detect_board(image) if use_detection else None
    if calibration is None:
        calibration = default_calibration()
        calibration.source = f"{Path(image_path).name} (defaults)"
    else:
        calibration.source = Path(image_path).name
    save_calibration(calibration)
    draw_overlay(image, calibration, OUT / "calibration_overlay.png")
    return calibration
