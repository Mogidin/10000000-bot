from __future__ import annotations

from dataclasses import dataclass

from config import UNKNOWN, WILDCARD_LABELS, is_wildcard


@dataclass(frozen=True)
class Match:
    tile: str
    orientation: str
    index: int
    start: int
    length: int
    cells: tuple[tuple[int, int], ...]


def make_board(rows: int, cols: int, fill: str = UNKNOWN) -> list[list[str]]:
    return [[fill for _ in range(cols)] for _ in range(rows)]


def clone(grid: list[list[str]]) -> list[list[str]]:
    return [list(row) for row in grid]


def dims(grid: list[list[str]]) -> tuple[int, int]:
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    return rows, cols


def shift_row(grid: list[list[str]], row: int, delta: int) -> list[list[str]]:
    _, cols = dims(grid)
    delta %= cols
    current = grid[row]
    shifted = current[-delta:] + current[:-delta] if delta else list(current)
    result = clone(grid)
    result[row] = shifted
    return result


def shift_col(grid: list[list[str]], col: int, delta: int) -> list[list[str]]:
    rows, _ = dims(grid)
    delta %= rows
    result = clone(grid)
    for row in range(rows):
        result[(row + delta) % rows][col] = grid[row][col]
    return result


def shift(grid: list[list[str]], kind: str, index: int, delta: int) -> list[list[str]]:
    if kind == "row":
        return shift_row(grid, index, delta)
    if kind == "col":
        return shift_col(grid, index, delta)
    raise ValueError(f"unknown line kind: {kind}")


def _scan_segments(tiles: list[str]) -> list[tuple[int, int, str]]:
    n = len(tiles)
    fallback = next(iter(WILDCARD_LABELS)) if WILDCARD_LABELS else UNKNOWN
    segments: list[tuple[int, int, str]] = []
    start = 0
    while start < n:
        end = start
        base: str | None = None
        while end < n:
            tile = tiles[end]
            if tile == UNKNOWN:
                break
            if is_wildcard(tile):
                end += 1
                continue
            if base is None:
                base = tile
                end += 1
                continue
            if tile == base:
                end += 1
                continue
            break
        length = end - start
        if length >= 3:
            segments.append((start, end, base if base is not None else fallback))
            start = end
        else:
            start += 1
    return segments


def find_matches(grid: list[list[str]]) -> list[Match]:
    rows, cols = dims(grid)
    matches: list[Match] = []

    for row in range(rows):
        for start, end, tile in _scan_segments(grid[row]):
            cells = tuple((row, x) for x in range(start, end))
            matches.append(Match(tile, "row", row, start, end - start, cells))

    for col in range(cols):
        line = [grid[row][col] for row in range(rows)]
        for start, end, tile in _scan_segments(line):
            cells = tuple((y, col) for y in range(start, end))
            matches.append(Match(tile, "col", col, start, end - start, cells))

    return matches


def has_match(grid: list[list[str]]) -> bool:
    return bool(find_matches(grid))


def matched_cells(grid: list[list[str]]) -> set[tuple[int, int]]:
    cells: set[tuple[int, int]] = set()
    for match in find_matches(grid):
        cells.update(match.cells)
    return cells
