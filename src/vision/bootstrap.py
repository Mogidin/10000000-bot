from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import config
from config import Calibration
from debug.overlay import format_grid
from vision.tiles import cell_crop, descriptor, save_templates


def _sq_distances(points: np.ndarray, centers: np.ndarray) -> np.ndarray:
    return ((points[:, None, :] - centers[None, :, :]) ** 2).sum(axis=2)


def _kmeans_plusplus(points: np.ndarray, count: int, rng: np.random.Generator) -> np.ndarray:
    size = points.shape[0]
    first = int(rng.integers(size))
    centers = [points[first]]
    distances = ((points - points[first]) ** 2).sum(axis=1)
    for _ in range(1, count):
        total = float(distances.sum())
        if total <= 0.0:
            index = int(rng.integers(size))
        else:
            index = int(rng.choice(size, p=distances / total))
        centers.append(points[index])
        distances = np.minimum(distances, ((points - points[index]) ** 2).sum(axis=1))
    return np.stack(centers)


def kmeans(
    points: np.ndarray,
    count: int,
    iterations: int = 60,
    seed: int = 0,
    restarts: int = 6,
) -> tuple[np.ndarray, np.ndarray, float]:
    size = points.shape[0]
    count = max(1, min(count, size))
    rng = np.random.default_rng(seed)
    best: tuple[float, np.ndarray, np.ndarray] | None = None
    for _ in range(restarts):
        centers = _kmeans_plusplus(points, count, rng)
        labels = np.zeros(size, dtype=np.int64)
        for _ in range(iterations):
            distances = _sq_distances(points, centers)
            new_labels = distances.argmin(axis=1)
            if np.array_equal(new_labels, labels):
                labels = new_labels
                break
            labels = new_labels
            for cluster in range(count):
                members = points[labels == cluster]
                if members.size:
                    centers[cluster] = members.mean(axis=0)
        inertia = float(((points - centers[labels]) ** 2).sum())
        if best is None or inertia < best[0]:
            best = (inertia, labels.copy(), centers.copy())
    assert best is not None
    return best[1], best[2], best[0]


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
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


def make_contact_sheet(entries: list[dict], path: Path, scale: int = 3, columns: int = 4) -> Path:
    cell = max(entry["crop"].shape[0] for entry in entries)
    tile = cell * scale
    label_height = 76
    gap = 18
    rows = max(1, math.ceil(len(entries) / columns))
    width = columns * tile + (columns + 1) * gap
    height = rows * (tile + label_height) + (rows + 1) * gap
    sheet = Image.new("RGB", (width, height), (18, 18, 22))
    draw = ImageDraw.Draw(sheet)
    big = _font(44)
    small = _font(22)

    for position, entry in enumerate(entries):
        row = position // columns
        col = position % columns
        x = gap + col * (tile + gap)
        y = gap + row * (tile + label_height + gap)
        crop = Image.fromarray(entry["crop"]).resize((tile, tile), Image.NEAREST)
        sheet.paste(crop, (x, y))
        draw.rectangle([x, y, x + tile - 1, y + tile - 1], outline=(90, 90, 100), width=2)
        draw.text((x + 4, y + tile + 2), f"#{entry['id']}", fill=(255, 255, 255), font=big)
        draw.text(
            (x + 4, y + tile + 48),
            f"x{entry['count']}  {entry['hex']}",
            fill=(170, 180, 200),
            font=small,
        )

    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)
    return path


def _load_images(paths: list[Path], calibration: Calibration) -> list[tuple[str, np.ndarray]]:
    images: list[tuple[str, np.ndarray]] = []
    for path in paths:
        image = np.asarray(Image.open(path).convert("RGB"), dtype=np.uint8)
        height, width = image.shape[:2]
        if calibration.right > width or calibration.bottom > height:
            raise ValueError(f"{path.name} is smaller than the calibrated board")
        images.append((path.name, image))
    return images


def run_bootstrap(
    image_paths: list[Path],
    calibration: Calibration,
    cluster_count: int = config.BOOTSTRAP_CLUSTERS,
    templates_path: Path = config.TEMPLATES_PATH,
    sheet_path: Path = config.CONTACT_SHEET_PATH,
) -> list[dict]:
    images = _load_images(image_paths, calibration)
    vectors: list[np.ndarray] = []
    crops: list[np.ndarray] = []
    cells: list[tuple[int, int, int]] = []

    for image_index, (_, image) in enumerate(images):
        for row in range(calibration.rows):
            for col in range(calibration.cols):
                x, y = calibration.cell_origin(col, row)
                vectors.append(descriptor(image, x, y, calibration.cell))
                crops.append(cell_crop(image, x, y, calibration.cell, inset=4))
                cells.append((image_index, row, col))

    points = np.stack(vectors)
    labels, centroids, inertia = kmeans(points, cluster_count)

    groups: dict[int, list[int]] = {}
    for index, label in enumerate(labels):
        groups.setdefault(int(label), []).append(index)

    ordered = sorted(groups.items(), key=lambda item: (-len(item[1]), item[0]))
    clusters: list[dict] = []
    entries: list[dict] = []
    for new_id, (_, members) in enumerate(ordered):
        member_points = points[members]
        centroid = member_points.mean(axis=0)
        distances = np.linalg.norm(member_points - centroid[None, :], axis=1)
        representative = members[int(distances.argmin())]
        radius = float(distances.max())
        mean_rgb = np.clip(centroid[-4:-1] * 255.0, 0, 255).astype(int)
        hex_color = "#{:02x}{:02x}{:02x}".format(*mean_rgb)
        clusters.append(
            {
                "id": new_id,
                "label": f"c{new_id}",
                "category": "",
                "count": len(members),
                "radius": round(radius, 5),
                "mean_rgb": [int(v) for v in mean_rgb],
                "centroid": [round(float(v), 6) for v in centroid],
            }
        )
        entries.append(
            {
                "id": new_id,
                "count": len(members),
                "hex": hex_color,
                "crop": crops[representative],
            }
        )

    save_templates(templates_path, clusters, [name for name, _ in images])
    make_contact_sheet(entries, sheet_path)

    print(f"clusters={len(clusters)} inertia={inertia:.2f} cells={len(points)}")
    for cluster in clusters:
        hex_color = "#{:02x}{:02x}{:02x}".format(*cluster["mean_rgb"])
        print(
            f"  #{cluster['id']:2d} count={cluster['count']:3d} "
            f"radius={cluster['radius']:.2f} {hex_color}"
        )

    for image_index, (name, _) in enumerate(images):
        grid = [["?" for _ in range(calibration.cols)] for _ in range(calibration.rows)]
        for index, (image_id, row, col) in enumerate(cells):
            if image_id == image_index:
                grid[row][col] = f"c{_cluster_id(int(labels[index]), ordered)}"
        print(f"\n{name} cluster grid:")
        print(format_grid(grid))

    print(f"\ncontact sheet: {sheet_path}")
    print(f"templates:     {templates_path}")
    return clusters


def _cluster_id(raw_label: int, ordered: list[tuple[int, list[int]]]) -> int:
    for new_id, (old_label, _) in enumerate(ordered):
        if old_label == raw_label:
            return new_id
    return raw_label


def apply_labels(mapping: str, templates_path: Path = config.TEMPLATES_PATH) -> dict[int, str]:
    data = json.loads(templates_path.read_text(encoding="utf-8"))
    by_id = {int(cluster["id"]): cluster for cluster in data.get("clusters", [])}
    updated: dict[int, str] = {}
    for item in mapping.split(","):
        item = item.strip()
        if not item:
            continue
        key, value = item.split("=", 1)
        cluster_id = int(key.strip())
        parts = value.split(":")
        label = parts[0].strip()
        if len(parts) > 2:
            raise ValueError(
                f"cluster {cluster_id}: expected label[:category], got {value!r}"
            )
        if cluster_id not in by_id:
            raise KeyError(f"unknown cluster id: {cluster_id}")
        by_id[cluster_id]["label"] = label
        if len(parts) > 1 and parts[1].strip():
            by_id[cluster_id]["category"] = parts[1].strip()
        updated[cluster_id] = label
    templates_path.write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    return updated
