from __future__ import annotations

import unittest

import numpy as np

import config
from vision.border import border_scores, detect_border_state


def make_frame(color=(0, 0, 0), size=(768, 1024, 3)):
    frame = np.zeros(size, dtype=np.uint8)
    frame[:] = color
    return frame


class BorderTests(unittest.TestCase):
    def test_detects_green_border(self) -> None:
        frame = make_frame((20, 20, 20))
        frame[10:700, 286:296] = (10, 220, 20)
        frame[10:700, 1004:1012] = (10, 220, 20)
        frame[4:12, 320:980] = (10, 220, 20)
        frame[754:762, 320:980] = (10, 220, 20)
        self.assertEqual(detect_border_state(frame), config.BORDER_GREEN)

    def test_detects_red_border(self) -> None:
        frame = make_frame((20, 20, 20))
        frame[10:700, 286:296] = (220, 20, 20)
        frame[10:700, 1004:1012] = (220, 20, 20)
        frame[4:12, 320:980] = (220, 20, 20)
        frame[754:762, 320:980] = (220, 20, 20)
        self.assertEqual(detect_border_state(frame), config.BORDER_RED)

    def test_unknown_when_ambiguous(self) -> None:
        frame = make_frame((20, 20, 20))
        red, green = border_scores(frame)
        self.assertEqual((red, green), (0.0, 0.0))
        self.assertEqual(detect_border_state(frame), config.BORDER_UNKNOWN)


if __name__ == "__main__":
    unittest.main()
