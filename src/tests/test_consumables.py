from __future__ import annotations

import unittest

import numpy as np

import config
from vision.consumables import detect_consumables


class ConsumableTests(unittest.TestCase):
    def test_detects_occupied_slots(self) -> None:
        frame = np.zeros((768, 1024, 3), dtype=np.uint8)
        frame[30:118, 30:118] = (180, 40, 40)
        frame[182:266, 30:118] = (40, 180, 40)
        slots = detect_consumables(frame)
        occupied = [s.index for s in slots if s.occupied]
        self.assertEqual(occupied, [0, 2])
        self.assertEqual(slots[0].center, config.CONSUMABLE_CENTERS[0])

    def test_scales_to_frame_size(self) -> None:
        frame = np.zeros((384, 512, 3), dtype=np.uint8)
        frame[15:59, 15:59] = (200, 200, 20)
        slots = detect_consumables(frame)
        self.assertTrue(slots[0].occupied)
        self.assertEqual(slots[1].center, (106, 37))


if __name__ == "__main__":
    unittest.main()
