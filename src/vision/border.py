from __future__ import annotations

import numpy as np

from config import (
    BORDER_BANDS,
    BORDER_GREEN,
    BORDER_MIN_SCORE,
    BORDER_RATIO,
    BORDER_RED,
    BORDER_REFERENCE_SIZE,
    BORDER_UNKNOWN,
)


def _scaled_bands(width: int, height: int):
    ref_width, ref_height = BORDER_REFERENCE_SIZE
    for x0, y0, x1, y1 in BORDER_BANDS:
        yield (
            max(0, min(width, int(round(x0 * width / ref_width)))),
            max(0, min(height, int(round(y0 * height / ref_height)))),
            max(0, min(width, int(round(x1 * width / ref_width)))),
            max(0, min(height, int(round(y1 * height / ref_height)))),
        )


def border_scores(frame: np.ndarray) -> tuple[float, float]:
    arr = np.asarray(frame)
    if arr.ndim != 3 or arr.shape[2] < 3:
        raise ValueError("frame must be HxWx3")
    height, width = arr.shape[:2]
    rgb = arr[:, :, :3].astype(np.int16)
    red_channel = rgb[:, :, 0]
    green_channel = rgb[:, :, 1]
    blue_channel = rgb[:, :, 2]
    red = np.clip(red_channel - np.maximum(green_channel, blue_channel), 0, None)
    green = np.clip(green_channel - np.maximum(red_channel, blue_channel), 0, None)
    red_total = 0.0
    green_total = 0.0
    pixels = 0
    for x0, y0, x1, y1 in _scaled_bands(width, height):
        if x1 <= x0 or y1 <= y0:
            continue
        red_total += float(red[y0:y1, x0:x1].sum())
        green_total += float(green[y0:y1, x0:x1].sum())
        pixels += (x1 - x0) * (y1 - y0)
    if pixels == 0:
        return 0.0, 0.0
    return red_total / pixels, green_total / pixels


def detect_border_state(frame: np.ndarray) -> str:
    red, green = border_scores(frame)
    if green >= BORDER_MIN_SCORE and green >= red * BORDER_RATIO:
        return BORDER_GREEN
    if red >= BORDER_MIN_SCORE and red >= green * BORDER_RATIO:
        return BORDER_RED
    return BORDER_UNKNOWN
