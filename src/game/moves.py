from __future__ import annotations

from dataclasses import dataclass, field

from config import GRID_COLS, GRID_ROWS
from game.board import Match, find_matches, shift
from game.strategy import score_matches


@dataclass
class Move:
    kind: str
    index: int
    delta: int
    score: float
    matches: list[Match] = field(default_factory=list)
    result: list[list[str]] = field(default_factory=list)

    @property
    def line_size(self) -> int:
        if self.result:
            return len(self.result[0]) if self.kind == "row" else len(self.result)
        return GRID_COLS if self.kind == "row" else GRID_ROWS

    @property
    def distance(self) -> int:
        return min(self.delta, self.line_size - self.delta)

    @property
    def direction(self) -> int:
        return 1 if self.delta <= self.line_size - self.delta else -1

    @property
    def horizontal(self) -> bool:
        return self.kind == "row"

    @property
    def drag_span(self) -> tuple[tuple[int, int], tuple[int, int]]:
        size = self.line_size
        candidates: list[
            tuple[int, int, int, tuple[int, int], tuple[int, int]]
        ] = []
        for match in self.matches:
            for row, col in match.cells:
                if self.kind == "row":
                    if row != self.index:
                        continue
                    target = col
                    source = (target - self.delta) % size
                    start_cell = (self.index, source)
                    end_cell = (self.index, target)
                else:
                    if col != self.index:
                        continue
                    target = row
                    source = (target - self.delta) % size
                    start_cell = (source, self.index)
                    end_cell = (target, self.index)
                candidates.append(
                    (
                        abs(target - source),
                        -match.length,
                        target,
                        start_cell,
                        end_cell,
                    )
                )
        if not candidates:
            raise ValueError("move has no match cell on the shifted line")
        candidates.sort(key=lambda item: item[:3])
        _, _, _, start_cell, end_cell = candidates[0]
        return start_cell, end_cell

    @property
    def drag_start(self) -> tuple[int, int]:
        return self.drag_span[0]

    @property
    def drag_end(self) -> tuple[int, int]:
        return self.drag_span[1]

    @property
    def drag_distance(self) -> int:
        start, end = self.drag_span
        return abs(end[0] - start[0]) + abs(end[1] - start[1])

    def describe(self) -> str:
        sign = "+" if self.direction > 0 else "-"
        start, end = self.drag_span
        return (
            f"{self.kind} {self.index} {sign}{self.distance} "
            f"(shift {self.delta}) grip={start}->{end} score={self.score:.2f} "
            f"matches={[(m.tile, m.orientation, m.length) for m in self.matches]}"
        )


def is_split_match(match: Match, delta: int, size: int) -> bool:
    if match.length >= size:
        return False
    source_start = (match.start - delta) % size
    return source_start + match.length > size


def _usable_matches(
    matches: list[Match],
    kind: str,
    index: int,
    delta: int,
    size: int,
) -> list[Match]:
    usable: list[Match] = []
    for match in matches:
        same_line = match.orientation == kind and match.index == index
        if same_line and is_split_match(match, delta, size):
            continue
        usable.append(match)
    return usable


def enumerate_moves(
    grid: list[list[str]],
    type_weights: dict[str, float] | None = None,
    cols: int = GRID_COLS,
    rows: int = GRID_ROWS,
) -> list[Move]:
    moves: list[Move] = []

    for row in range(rows):
        for delta in range(1, cols):
            result = shift(grid, "row", row, delta)
            matches = _usable_matches(
                [m for m in find_matches(result) if any(r == row for r, _ in m.cells)],
                "row",
                row,
                delta,
                cols,
            )
            if not matches:
                continue
            score, _ = score_matches(matches, type_weights)
            moves.append(Move("row", row, delta, score, matches, result))

    for col in range(cols):
        for delta in range(1, rows):
            result = shift(grid, "col", col, delta)
            matches = _usable_matches(
                [m for m in find_matches(result) if any(c == col for _, c in m.cells)],
                "col",
                col,
                delta,
                rows,
            )
            if not matches:
                continue
            score, _ = score_matches(matches, type_weights)
            moves.append(Move("col", col, delta, score, matches, result))

    return moves


def choose_move(
    grid: list[list[str]],
    type_weights: dict[str, float] | None = None,
    cols: int = GRID_COLS,
    rows: int = GRID_ROWS,
    exclude: set[tuple[str, int, int]] | None = None,
) -> Move | None:
    moves = enumerate_moves(grid, type_weights, cols, rows)
    if exclude:
        moves = [
            move for move in moves if (move.kind, move.index, move.delta) not in exclude
        ]
    if not moves:
        return None
    moves.sort(
        key=lambda m: (
            -m.score,
            m.drag_distance,
            m.distance,
            0 if m.kind == "row" else 1,
            m.index,
        )
    )
    return moves[0]
