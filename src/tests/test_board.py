from __future__ import annotations

import unittest

from config import GRID_COLS, GRID_ROWS, UNKNOWN, length_weight
from game.board import Match, find_matches, has_match, make_board, shift_col, shift_row
from game.moves import choose_move, enumerate_moves, is_split_match


def unique_board(rows: int = GRID_ROWS, cols: int = GRID_COLS) -> list[list[str]]:
    return [[f"t{r}_{c}" for c in range(cols)] for r in range(rows)]


def vertical_move_board() -> list[list[str]]:
    grid = unique_board()
    grid[3][3] = grid[4][3] = "A"
    grid[2][0] = "A"
    return grid


def unknown_edge_drag_board() -> list[list[str]]:
    grid = unique_board()
    grid[0][2] = grid[0][4] = "A"
    grid[4][3] = "A"
    grid[0][3] = UNKNOWN
    return grid


class ShiftTests(unittest.TestCase):
    def test_shift_row_cyclic(self) -> None:
        grid = [["A", "B", "C", "D"], ["E", "F", "G", "H"]]
        shifted = shift_row(grid, 0, 1)
        self.assertEqual(shifted[0], ["D", "A", "B", "C"])
        self.assertEqual(shifted[1], grid[1])
        self.assertEqual(grid[0], ["A", "B", "C", "D"])

    def test_shift_row_full_cycle_is_identity(self) -> None:
        grid = unique_board(2, 4)
        self.assertEqual(shift_row(grid, 1, 4), grid)

    def test_shift_col_cyclic(self) -> None:
        grid = [["A", "B"], ["C", "D"], ["E", "F"]]
        shifted = shift_col(grid, 0, 1)
        self.assertEqual([row[0] for row in shifted], ["E", "A", "C"])
        self.assertEqual([row[1] for row in shifted], ["B", "D", "F"])

    def test_shift_col_full_cycle_is_identity(self) -> None:
        grid = unique_board(5, 3)
        self.assertEqual(shift_col(grid, 2, 5), grid)


class SplitMatchTests(unittest.TestCase):
    def test_match_crossing_line_edge_is_split(self) -> None:
        match = Match("A", "row", 0, 0, 3, ((0, 0), (0, 1), (0, 2)))
        self.assertTrue(is_split_match(match, 2, 8))

    def test_match_inside_line_is_not_split(self) -> None:
        match = Match("A", "row", 0, 0, 3, ((0, 0), (0, 1), (0, 2)))
        self.assertFalse(is_split_match(match, 6, 8))

    def test_full_line_is_not_split(self) -> None:
        match = Match("A", "row", 0, 0, 8, tuple((0, col) for col in range(8)))
        self.assertFalse(is_split_match(match, 1, 8))


class MatchTests(unittest.TestCase):
    def test_horizontal_match(self) -> None:
        grid = unique_board(3, 5)
        grid[1][1] = grid[1][2] = grid[1][3] = "A"
        matches = [m for m in find_matches(grid) if m.orientation == "row"]
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0].tile, "A")
        self.assertEqual(matches[0].length, 3)
        self.assertEqual(matches[0].cells, ((1, 1), (1, 2), (1, 3)))

    def test_vertical_match(self) -> None:
        grid = unique_board(5, 3)
        grid[1][2] = grid[2][2] = grid[3][2] = grid[4][2] = "A"
        matches = [m for m in find_matches(grid) if m.orientation == "col"]
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0].length, 4)

    def test_two_is_not_a_match(self) -> None:
        grid = unique_board()
        grid[0][0] = grid[0][1] = "A"
        self.assertFalse(has_match(grid))

    def test_unknown_never_matches(self) -> None:
        grid = make_board(3, 5, UNKNOWN)
        self.assertFalse(has_match(grid))

    def test_full_block_counts_rows_and_columns(self) -> None:
        grid = make_board(3, 3, "A")
        self.assertEqual(len(find_matches(grid)), 6)

    def test_wildcard_completes_color_match(self) -> None:
        grid = unique_board(1, 5)
        grid[0][1] = "A"
        grid[0][2] = "star"
        grid[0][3] = "A"
        matches = find_matches(grid)
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0].tile, "A")
        self.assertEqual(matches[0].length, 3)

    def test_wildcard_can_start_match(self) -> None:
        grid = unique_board(1, 5)
        grid[0][0] = "star"
        grid[0][1] = "A"
        grid[0][2] = "A"
        matches = find_matches(grid)
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0].tile, "A")

    def test_all_wildcards_form_match(self) -> None:
        grid = [["star", "star", "star"]]
        matches = find_matches(grid)
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0].tile, "star")
        self.assertEqual(matches[0].length, 3)

    def test_wildcard_does_not_match_unknown(self) -> None:
        grid = unique_board(1, 5)
        grid[0][1] = "star"
        grid[0][2] = UNKNOWN
        grid[0][3] = "A"
        self.assertFalse(has_match(grid))


class MoveTests(unittest.TestCase):
    def test_match_elsewhere_does_not_count_as_move(self) -> None:
        grid = unique_board()
        grid[3][0] = grid[3][1] = grid[3][2] = "A"
        moves = enumerate_moves(grid)
        self.assertFalse(any(m.kind == "row" and m.index == 0 for m in moves))

    def test_split_row_match_is_not_a_move(self) -> None:
        grid = unique_board()
        grid[0][0] = "A"
        grid[0][6] = "A"
        grid[0][7] = "A"
        moves = enumerate_moves(grid)
        self.assertFalse(any(m.kind == "row" and m.index == 0 for m in moves))

    def test_split_col_match_is_not_a_move(self) -> None:
        grid = unique_board()
        grid[5][0] = "A"
        grid[0][0] = "A"
        grid[1][0] = "A"
        moves = enumerate_moves(grid)
        self.assertFalse(any(m.kind == "col" and m.index == 0 for m in moves))

    def test_perpendicular_match_is_a_move(self) -> None:
        grid = vertical_move_board()
        targets = [
            move
            for move in enumerate_moves(grid)
            if move.kind == "row" and move.index == 2 and move.delta == 3
        ]
        self.assertEqual(len(targets), 1)
        self.assertTrue(
            any(
                match.orientation == "col" and match.index == 3
                for match in targets[0].matches
            )
        )

    def test_split_match_is_removed_from_mixed_move(self) -> None:
        grid = unique_board()
        grid[3][3] = grid[4][3] = "A"
        grid[2][0] = grid[2][1] = grid[2][6] = grid[2][7] = "A"
        targets = [
            move
            for move in enumerate_moves(grid)
            if move.kind == "row" and move.index == 2 and move.delta == 2
        ]
        self.assertEqual(len(targets), 1)
        self.assertTrue(
            any(
                match.orientation == "col" and match.index == 3
                for match in targets[0].matches
            )
        )
        self.assertFalse(
            any(
                match.orientation == "row" and match.index == 2
                for match in targets[0].matches
            )
        )

    def test_every_enumerated_move_produces_a_match(self) -> None:
        for move in enumerate_moves(vertical_move_board()):
            self.assertTrue(find_matches(move.result))

    def test_move_count_is_bounded(self) -> None:
        grid = vertical_move_board()
        upper = GRID_ROWS * (GRID_COLS - 1) + GRID_COLS * (GRID_ROWS - 1)
        self.assertLessEqual(len(enumerate_moves(grid, cols=GRID_COLS, rows=GRID_ROWS)), upper)

    def test_choose_move_returns_matching_move(self) -> None:
        move = choose_move(vertical_move_board())
        self.assertIsNotNone(move)
        assert move is not None
        self.assertTrue(find_matches(move.result))

    def test_drag_grip_avoids_unknown_edge(self) -> None:
        grid = unknown_edge_drag_board()
        targets = [
            move
            for move in enumerate_moves(grid, cols=GRID_COLS, rows=GRID_ROWS)
            if move.kind == "col" and move.index == 3
        ]
        # pick the move that forms the intended horizontal A match on row 0
        targets = [m for m in targets if any(mm.orientation == "row" and mm.index == 0 and mm.tile == "A" for mm in m.matches)]
        self.assertEqual(len(targets), 1)
        move = targets[0]
        self.assertEqual(move.drag_end, (0, 3))
        self.assertNotEqual(grid[move.drag_start[0]][move.drag_start[1]], UNKNOWN)
        match_cells = {cell for match in move.matches for cell in match.cells}
        self.assertIn(move.drag_end, match_cells)

    def test_all_drag_grips_start_on_known_cells(self) -> None:
        grid = unknown_edge_drag_board()
        for move in enumerate_moves(grid, cols=GRID_COLS, rows=GRID_ROWS):
            self.assertNotEqual(grid[move.drag_start[0]][move.drag_start[1]], UNKNOWN)

    def test_longer_match_scores_higher(self) -> None:
        self.assertGreater(length_weight(5), length_weight(3))

    def test_failed_move_can_be_excluded(self) -> None:
        grid = unique_board()
        grid[3][3] = grid[4][3] = "A"
        grid[2][0] = "A"
        grid[3][5] = grid[4][5] = "B"
        grid[2][1] = "B"
        first = choose_move(grid)
        self.assertIsNotNone(first)
        assert first is not None
        excluded = {(first.kind, first.index, first.delta)}
        second = choose_move(grid, exclude=excluded)
        self.assertIsNotNone(second)
        assert second is not None
        self.assertNotIn((second.kind, second.index, second.delta), excluded)


if __name__ == "__main__":
    unittest.main()
