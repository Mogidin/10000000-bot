from __future__ import annotations

import unittest

import config
from game.priority import toggle_priority_mode, weights_for_mode

TEMPLATES = [
    {"label": "wand", "category": "attack"},
    {"label": "sword", "category": "attack"},
    {"label": "shield", "category": "defence"},
    {"label": "key", "category": "key"},
    {"label": "chest", "category": "resource"},
    {"label": "mystery", "category": "unknown"},
]


class WeightTests(unittest.TestCase):
    def test_default_profile_uses_category_weights(self) -> None:
        profile = config.PRIORITY_PROFILES[config.DEFAULT_PRIORITY_MODE]
        weights = weights_for_mode(TEMPLATES, config.DEFAULT_PRIORITY_MODE)
        self.assertEqual(weights["wand"], profile["attack"])
        self.assertEqual(weights["sword"], profile["attack"])
        self.assertEqual(weights["key"], profile["key"])
        self.assertEqual(weights["chest"], profile["resource"])
        self.assertEqual(weights["mystery"], 1.0)

    def test_key_profile_boosts_key_category(self) -> None:
        profile = config.PRIORITY_PROFILES[config.KEY_PRIORITY_MODE]
        weights = weights_for_mode(TEMPLATES, config.KEY_PRIORITY_MODE)
        self.assertEqual(weights["key"], profile["key"])
        self.assertEqual(weights["chest"], profile["resource"])
        self.assertGreater(weights["key"], weights["chest"])
        self.assertGreater(weights["key"], weights["wand"])

    def test_resource_profile_boosts_resource_category(self) -> None:
        profile = config.PRIORITY_PROFILES[config.RESOURCE_PRIORITY_MODE]
        weights = weights_for_mode(TEMPLATES, config.RESOURCE_PRIORITY_MODE)
        self.assertEqual(weights["chest"], profile["resource"])
        self.assertEqual(weights["key"], profile["key"])
        self.assertEqual(weights["shield"], profile["defence"])
        self.assertGreater(weights["chest"], weights["key"])
        self.assertGreater(weights["chest"], weights["shield"])

    def test_unknown_mode_falls_back_to_default(self) -> None:
        fallback = weights_for_mode(TEMPLATES, config.DEFAULT_PRIORITY_MODE)
        weights = weights_for_mode(TEMPLATES, "missing")
        self.assertEqual(weights, fallback)


class ModeToggleTests(unittest.TestCase):
    def test_key_toggle_switches_between_key_and_default(self) -> None:
        mode = toggle_priority_mode(config.DEFAULT_PRIORITY_MODE, key_toggles=1)
        self.assertEqual(mode, config.KEY_PRIORITY_MODE)
        mode = toggle_priority_mode(mode, key_toggles=1)
        self.assertEqual(mode, config.DEFAULT_PRIORITY_MODE)

    def test_resource_toggle_switches_between_resource_and_default(self) -> None:
        mode = toggle_priority_mode(config.DEFAULT_PRIORITY_MODE, resource_toggles=1)
        self.assertEqual(mode, config.RESOURCE_PRIORITY_MODE)
        mode = toggle_priority_mode(mode, resource_toggles=1)
        self.assertEqual(mode, config.DEFAULT_PRIORITY_MODE)

    def test_key_and_resource_modes_are_mutually_exclusive(self) -> None:
        mode = toggle_priority_mode(config.KEY_PRIORITY_MODE, resource_toggles=1)
        self.assertEqual(mode, config.RESOURCE_PRIORITY_MODE)
        mode = toggle_priority_mode(mode, key_toggles=1)
        self.assertEqual(mode, config.KEY_PRIORITY_MODE)

    def test_same_poll_prefers_resource_because_f6_is_processed_last(self) -> None:
        mode = toggle_priority_mode(
            config.DEFAULT_PRIORITY_MODE,
            key_toggles=1,
            resource_toggles=1,
        )
        self.assertEqual(mode, config.RESOURCE_PRIORITY_MODE)

    def test_even_toggle_counts_do_not_change_mode(self) -> None:
        mode = toggle_priority_mode(
            config.KEY_PRIORITY_MODE,
            key_toggles=2,
            resource_toggles=2,
        )
        self.assertEqual(mode, config.KEY_PRIORITY_MODE)

    def test_unknown_mode_is_normalized_before_toggle(self) -> None:
        mode = toggle_priority_mode("missing", key_toggles=1)
        self.assertEqual(mode, config.KEY_PRIORITY_MODE)


if __name__ == "__main__":
    unittest.main()
