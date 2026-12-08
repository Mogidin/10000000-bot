from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from config import TILE_INSET, UNKNOWN, UNKNOWN_DISTANCE
from config import Calibration


def _edges(length: int, parts: int) -> np.ndarray:
    return np.linspace(0, length, parts + 1).astype(np.int32)


def _block_means(values: np.ndarray, parts: int) -> np.ndarray:
    height, width = values.shape[:2]
    ys = _edges(height, parts)
    xs = _edges(width, parts)
    tail = values.shape[2:]
    out = np.empty((parts, parts) + tail, dtype=np.float32)
    for row in range(parts):
        for col in range(parts):
            block = values[ys[row] : ys[row + 1], xs[col] : xs[col + 1]]
            out[row, col] = block.reshape((-1,) + tail).mean(axis=0)
    return out


def cell_crop(
    image: np.ndarray,
    x: int,
    y: int,
    size: int,
    inset: int = TILE_INSET,
) -> np.ndarray:
    return image[y + inset : y + size - inset, x + inset : x + size - inset]


def descriptor(image: np.ndarray, x: int, y: int, size: int, inset: int = TILE_INSET) -> np.ndarray:
    crop = cell_crop(image, x, y, size, inset).astype(np.float32)
    rgb_small = _block_means(crop, 8) / 255.0
    maximum = crop.max(axis=-1)
    minimum = crop.min(axis=-1)
    saturation = np.where(maximum > 1.0, (maximum - minimum) / np.maximum(maximum, 1.0), 0.0)
    value = maximum / 255.0
    mask = ((saturation > 0.45) & (value > 0.25)).astype(np.float32)
    mask_small = _block_means(mask, 4)
    mean_rgb = crop.reshape(-1, 3).mean(axis=0) / 255.0
    vector = np.concatenate(
        [rgb_small.ravel(), mask_small.ravel(), mean_rgb, np.array([mask.mean()], dtype=np.float32)]
    )
    return vector.astype(np.float32)


def load_templates(path: Path) -> list[dict]:
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    templates: list[dict] = []
    for cluster in data.get("clusters", []):
        centroid = np.asarray(cluster.get("centroid", []), dtype=np.float32)
        if centroid.size == 0:
            continue
        templates.append(
            {
                "id": int(cluster.get("id", len(templates))),
                "label": str(cluster.get("label") or f"c{cluster.get('id', len(templates))}"),
                "category": str(cluster.get("category", "")),
                "radius": float(cluster.get("radius", 0.0)),
                "centroid": centroid,
            }
        )
    return templates


def save_templates(path: Path, clusters: list[dict], source_images: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"source_images": source_images, "clusters": clusters}
    path.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )


def classify(
    vector: np.ndarray,
    templates: list[dict],
    max_distance: float = UNKNOWN_DISTANCE,
) -> tuple[str, float]:
    if not templates:
        return UNKNOWN, 0.0
    centroids = np.stack([template["centroid"] for template in templates])
    distances = np.linalg.norm(centroids - vector[None, :], axis=1)
    order = np.argsort(distances)
    best_index = int(order[0])
    best_distance = float(distances[best_index])
    if len(order) > 1:
        second_distance = float(distances[int(order[1])])
        confidence = (second_distance - best_distance) / max(second_distance, 1e-6)
    else:
        confidence = 1.0
    radius = float(templates[best_index].get("radius", 0.0))
    threshold = max_distance
    if radius > 0.0:
        threshold = max(threshold, radius * 1.8, radius + 0.75)
    if best_distance > threshold:
        return UNKNOWN, 0.0
    return templates[best_index]["label"], max(0.0, min(1.0, confidence))


def recognize_board(
    image: np.ndarray,
    calibration: Calibration,
    templates: list[dict],
    min_confidence: float = 0.0,
    max_distance: float = UNKNOWN_DISTANCE,
) -> tuple[list[list[str]], list[list[float]]]:
    grid: list[list[str]] = []
    confidences: list[list[float]] = []
    for row in range(calibration.rows):
        grid_row: list[str] = []
        confidence_row: list[float] = []
        for col in range(calibration.cols):
            x, y = calibration.cell_origin(col, row)
            vector = descriptor(image, x, y, calibration.cell)
            label, confidence = classify(vector, templates, max_distance=max_distance)
            if min_confidence > 0.0 and confidence < min_confidence:
                label = UNKNOWN
            grid_row.append(label)
            confidence_row.append(confidence)
        grid.append(grid_row)
        confidences.append(confidence_row)
    return grid, confidences
