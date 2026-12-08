from __future__ import annotations

from config import UNKNOWN


def build_legend(grid: list[list[str]]) -> dict[str, str]:
    labels = sorted({tile for row in grid for tile in row if tile != UNKNOWN})
    letters: dict[str, str] = {}
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
    for index, label in enumerate(labels):
        letters[label] = alphabet[index] if index < len(alphabet) else "?"
    letters[UNKNOWN] = "."
    return letters


def format_grid(grid: list[list[str]], legend: dict[str, str] | None = None) -> str:
    if legend is None:
        legend = build_legend(grid)
    lines = [" ".join(legend.get(tile, "?") for tile in row) for row in grid]
    entries = " ".join(f"{symbol}={label}" for label, symbol in legend.items() if label != UNKNOWN)
    lines.append("")
    lines.append(f"legend: {entries}" if entries else "legend: (empty)")
    return "\n".join(lines)
