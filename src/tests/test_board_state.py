from __future__ import annotations

import unittest

from main import is_board_unrecognized


class BoardRecognitionStateTests(unittest.TestCase):
    def test_threshold_uses_max_cells(self) -> None:
        self.assertFalse(is_board_unrecognized(8, 8))
        self.assertTrue(is_board_unrecognized(9, 8))

    def test_zero_unknowns_is_recognized(self) -> None:
        self.assertFalse(is_board_unrecognized(0, 8))


if __name__ == "__main__":
    unittest.main()
