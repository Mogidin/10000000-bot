from __future__ import annotations

import unittest

from main import f8_action


class F8ActionTests(unittest.TestCase):
    def test_no_presses(self) -> None:
        self.assertEqual(f8_action(0, dimmed=False), "none")
        self.assertEqual(f8_action(0, dimmed=True), "none")

    def test_single_press_pauses_when_not_dimmed(self) -> None:
        self.assertEqual(f8_action(1, dimmed=False), "pause")

    def test_single_press_stops_when_dimmed(self) -> None:
        self.assertEqual(f8_action(1, dimmed=True), "stop")

    def test_two_presses_stop(self) -> None:
        self.assertEqual(f8_action(2, dimmed=False), "stop")
        self.assertEqual(f8_action(2, dimmed=True), "stop")


if __name__ == "__main__":
    unittest.main()
