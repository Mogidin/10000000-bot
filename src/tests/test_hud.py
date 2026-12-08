from __future__ import annotations

import unittest

import config
import hud


class StatusFormatTests(unittest.TestCase):
    def test_default_mode(self) -> None:
        self.assertEqual(
            hud.format_status(True, config.DEFAULT_PRIORITY_MODE),
            "< F4 > CONSUMABLES: ON\n"
            "< F6 > RESOURCES: OFF\n"
            "< F7 > KEYS: OFF\n"
            "< F8 > STOP",
        )

    def test_key_priority_mode(self) -> None:
        self.assertEqual(
            hud.format_status(False, config.KEY_PRIORITY_MODE),
            "< F4 > CONSUMABLES: OFF\n"
            "< F6 > RESOURCES: OFF\n"
            "< F7 > KEYS: ON\n"
            "< F8 > STOP",
        )

    def test_resource_priority_mode(self) -> None:
        self.assertEqual(
            hud.format_status(True, config.RESOURCE_PRIORITY_MODE),
            "< F4 > CONSUMABLES: ON\n"
            "< F6 > RESOURCES: ON\n"
            "< F7 > KEYS: OFF\n"
            "< F8 > STOP",
        )

    def test_rows_and_colors(self) -> None:
        rows = hud.status_rows(False, config.RESOURCE_PRIORITY_MODE)
        self.assertEqual(
            [[text for text, _ in row] for row in rows],
            [
                ["< F4 >", " CONSUMABLES: OFF"],
                ["< F6 >", " RESOURCES: ON"],
                ["< F7 >", " KEYS: OFF"],
                ["< F8 >", " STOP"],
            ],
        )
        self.assertEqual(rows[0][0][1], hud.ACCENT)
        self.assertEqual(rows[0][1][1], hud.OFF_COLOR)
        self.assertEqual(rows[1][1][1], hud.ON_COLOR)
        self.assertEqual(rows[2][1][1], hud.OFF_COLOR)
        self.assertEqual(rows[3][1][1], hud.STOP_COLOR)


class HudAlphaTests(unittest.TestCase):
    def test_normal_alpha(self) -> None:
        self.assertEqual(hud.hud_alpha(False), config.HUD_ALPHA)

    def test_dimmed_alpha_is_almost_transparent(self) -> None:
        self.assertEqual(hud.hud_alpha(True), config.HUD_DIM_ALPHA)
        self.assertLess(config.HUD_DIM_ALPHA, config.HUD_ALPHA)


class F8StatusTests(unittest.TestCase):
    def test_stop_without_pause(self) -> None:
        self.assertTrue(
            hud.format_status(
                True,
                config.DEFAULT_PRIORITY_MODE,
            ).endswith("< F8 > STOP")
        )

    def test_pause_with_remaining_time(self) -> None:
        self.assertTrue(
            hud.format_status(
                True,
                config.DEFAULT_PRIORITY_MODE,
                2.4,
            ).endswith("< F8 > PAUSE 2.4s")
        )

    def test_pause_segment_uses_pause_color(self) -> None:
        rows = hud.status_rows(
            True,
            config.DEFAULT_PRIORITY_MODE,
            2.4,
        )
        self.assertEqual(rows[-1][0], ("< F8 >", hud.ACCENT))
        self.assertEqual(rows[-1][1], (" PAUSE 2.4s", hud.PAUSE_COLOR))


class HudPositionTests(unittest.TestCase):
    def test_right_of_consumables_at_top(self) -> None:
        self.assertEqual(
            hud.hud_position((100, 200), (1024, 768), (220, 100), 12, 12, 34),
            (396, 212),
        )

    def test_tall_hud_still_uses_top_margin(self) -> None:
        self.assertEqual(
            hud.hud_position((100, 200), (1024, 768), (220, 400), 12, 12, 34),
            (396, 212),
        )

    def test_clamps_wide_hud_to_left_edge(self) -> None:
        self.assertEqual(
            hud.hud_position((100, 200), (400, 300), (500, 40), 12, 12, 34),
            (100, 212),
        )


if __name__ == "__main__":
    unittest.main()
