from __future__ import annotations

import unittest
from pathlib import Path

import config
from calibrate import load_calibration, load_image
from vision.tiles import load_templates, recognize_board


class DefaultGeometryTests(unittest.TestCase):
    def test_board_geometry(self) -> None:
        calibration = load_calibration()
        self.assertEqual(calibration.cols, config.GRID_COLS)
        self.assertEqual(calibration.rows, config.GRID_ROWS)
        self.assertEqual(calibration.cell, config.CELL)
        self.assertEqual(calibration.left, config.BOARD_LEFT)
        self.assertEqual(calibration.top, config.BOARD_TOP)


class RecognitionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.templates_path = Path(config.TEMPLATES_PATH)
        if not self.templates_path.exists():
            self.skipTest("templates not bootstrapped yet")
        self.templates = load_templates(self.templates_path)
        self.assertIsNotNone(self.templates)

    def test_reference_screenshot_is_fully_recognized(self) -> None:
        image = load_image(config.ROOT / "misc" / "run.png")
        grid, _ = recognize_board(image, load_calibration(), self.templates)
        self.assertEqual(len(grid), config.GRID_ROWS)
        self.assertTrue(all(len(row) == config.GRID_COLS for row in grid))
        labels = {tile for row in grid for tile in row}
        self.assertNotIn(config.UNKNOWN, labels)
        self.assertEqual(len(labels), 7)


if __name__ == "__main__":
    unittest.main()
