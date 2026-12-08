from __future__ import annotations

from config import length_weight
from game.board import Match


def match_value(match: Match, type_weights: dict[str, float] | None = None) -> float:
    weights = type_weights or {}
    return length_weight(match.length) * float(weights.get(match.tile, 1.0))


def score_matches(
    matches: list[Match],
    type_weights: dict[str, float] | None = None,
) -> tuple[float, list[tuple[Match, float]]]:
    detail = [(match, match_value(match, type_weights)) for match in matches]
    return sum(value for _, value in detail), detail
