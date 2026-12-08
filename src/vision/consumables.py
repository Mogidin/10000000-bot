from __future__ import annotations

from dataclasses import dataclass

import numpy as np

import config


@dataclass(frozen=True)
class ConsumableSlot:
    index: int
    box: tuple[int, int, int, int]
    center: tuple[int, int]
    occupied: bool
    score: float


def _scale_box(
    box: tuple[int, int, int, int], width: int, height: int
) -> tuple[int, int, int, int]:
    ref_width, ref_height = config.CONSUMABLE_REFERENCE_SIZE
    x0, y0, x1, y1 = box
    return (
        max(0, min(width, int(round(x0 * width / ref_width)))),
        max(0, min(height, int(round(y0 * height / ref_height)))),
        max(0, min(width, int(round(x1 * width / ref_width)))),
        max(0, min(height, int(round(y1 * height / ref_height)))),
    )


def _scale_point(point: tuple[int, int], width: int, height: int) -> tuple[int, int]:
    ref_width, ref_height = config.CONSUMABLE_REFERENCE_SIZE
    return (
        int(round(point[0] * width / ref_width)),
        int(round(point[1] * height / ref_height)),
    )


def _slot_score(region: np.ndarray) -> float:
    if region.size == 0:
        return 0.0
    rgb = region.astype(np.float32)
    luma = rgb.mean(axis=2)
    saturation = rgb.max(axis=2) - rgb.min(axis=2)
    std_score = float(luma.std()) / config.CONSUMABLE_MIN_STD
    saturation_score = (
        float((saturation > config.CONSUMABLE_SATURATION).mean())
        / config.CONSUMABLE_MIN_SAT_FRACTION
    )
    return max(std_score, saturation_score)


def detect_consumables(frame: np.ndarray) -> list[ConsumableSlot]:
    arr = np.asarray(frame)
    if arr.ndim != 3 or arr.shape[2] < 3:
        raise ValueError("frame must be HxWx3")
    height, width = arr.shape[:2]
    slots: list[ConsumableSlot] = []
    for index, (box, center) in enumerate(
        zip(config.CONSUMABLE_SLOTS, config.CONSUMABLE_CENTERS)
    ):
        scaled_box = _scale_box(box, width, height)
        x0, y0, x1, y1 = scaled_box
        score = _slot_score(arr[y0:y1, x0:x1, :3])
        slots.append(
            ConsumableSlot(
                index=index,
                box=scaled_box,
                center=_scale_point(center, width, height),
                occupied=score >= 1.0,
                score=score,
            )
        )
    return slots
