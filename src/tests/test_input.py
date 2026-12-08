from __future__ import annotations

import unittest
from unittest.mock import patch

from config import Calibration
from control.input import drag_cells


class DragCellsTests(unittest.TestCase):
    def test_explicit_cells_override_line_edges(self) -> None:
        calibration = Calibration()
        with patch("control.input.drag") as drag:
            drag_cells(
                calibration,
                (0, 0),
                "row",
                3,
                1,
                start_cell=(3, 7),
                end_cell=(3, 0),
            )
        start, end = drag.call_args.args[:2]
        self.assertEqual(start, calibration.cell_center(7, 3))
        self.assertEqual(end, calibration.cell_center(0, 3))

    def test_edge_fallback_remains_without_cells(self) -> None:
        calibration = Calibration()
        with patch("control.input.drag") as drag:
            drag_cells(calibration, (0, 0), "row", 3, 1)
        start, end = drag.call_args.args[:2]
        self.assertEqual(start, calibration.cell_center(0, 3))
        self.assertEqual(end, calibration.cell_center(1, 3))

    def test_start_and_end_cells_must_be_provided_together(self) -> None:
        calibration = Calibration()
        with self.assertRaises(ValueError):
            drag_cells(calibration, (0, 0), "row", 3, 1, start_cell=(3, 7))


if __name__ == "__main__":
    unittest.main()
