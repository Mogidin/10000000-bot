from __future__ import annotations

import unittest

import numpy as np

import config
from calibrate import detect_board, load_image


def synthetic_board() -> np.ndarray:
    height, width = 768, 1024
    image = np.zeros((height, width, 3), dtype=np.uint8)
    for row in range(config.GRID_ROWS):
        for col in range(config.GRID_COLS):
            x = config.BOARD_LEFT + col * config.CELL + 3
            y = config.BOARD_TOP + row * config.CELL + 3
            image[y : y + config.CELL - 6, x : x + config.CELL - 6] = (
                180 + (row * 13 + col * 7) % 70,
                30 + (col * 19) % 80,
                40 + (row * 11) % 70,
            )
    image[120:172, 100:250] = (230, 180, 20)
    image[180:240, 108:242] = (200, 40, 160)
    image[300:500, 60:240] = (30, 220, 200)
    return image


class DetectBoardTests(unittest.TestCase):
    def test_ignores_ui_around_board(self) -> None:
        calibration = detect_board(synthetic_board())

        self.assertIsNotNone(calibration)
        assert calibration is not None
        self.assertEqual((calibration.cols, calibration.rows), (config.GRID_COLS, config.GRID_ROWS))
        self.assertEqual(calibration.cell, config.CELL)
        self.assertLessEqual(abs(calibration.left - config.BOARD_LEFT), 1)
        self.assertLessEqual(abs(calibration.top - config.BOARD_TOP), 1)

    def test_detects_reference_screenshot(self) -> None:
        image_path = config.ROOT / "misc" / "run.png"
        if not image_path.exists():
            self.skipTest("reference screenshot is missing")

        calibration = detect_board(load_image(image_path))

        self.assertIsNotNone(calibration)
        assert calibration is not None
        self.assertEqual(
            (calibration.left, calibration.top, calibration.cell, calibration.cols, calibration.rows),
            (config.BOARD_LEFT, config.BOARD_TOP, config.CELL, config.GRID_COLS, config.GRID_ROWS),
        )

    def test_returns_none_without_a_board(self) -> None:
        self.assertIsNone(detect_board(np.zeros((768, 1024, 3), dtype=np.uint8)))


if __name__ == "__main__":
    unittest.main()
