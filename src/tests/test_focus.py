from __future__ import annotations

import unittest

import config
import focus


class KeyMonitorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.keys = {
            config.PRIORITY_KEY: False,
            config.RESOURCE_KEY: False,
            config.CONSUMABLE_KEY: False,
            config.STOP_KEY: False,
        }
        self.monitor = focus.KeyMonitor(
            interval=0.0, read_key=lambda key: self.keys[key]
        )

    def tearDown(self) -> None:
        self.monitor.close()

    def tap(self, key: int) -> None:
        self.keys[key] = True
        self.monitor.poll_once()
        self.keys[key] = False
        self.monitor.poll_once()

    def test_single_priority_press_toggles_once(self) -> None:
        self.tap(config.PRIORITY_KEY)
        self.assertEqual(self.monitor.take_priority_toggles(), 1)
        self.assertEqual(self.monitor.take_priority_toggles(), 0)

    def test_holding_priority_key_toggles_once(self) -> None:
        self.keys[config.PRIORITY_KEY] = True
        self.monitor.poll_once()
        self.monitor.poll_once()
        self.monitor.poll_once()
        self.keys[config.PRIORITY_KEY] = False
        self.monitor.poll_once()
        self.assertEqual(self.monitor.take_priority_toggles(), 1)

    def test_two_quick_presses_toggle_twice(self) -> None:
        self.tap(config.PRIORITY_KEY)
        self.tap(config.PRIORITY_KEY)
        self.assertEqual(self.monitor.take_priority_toggles(), 2)

    def test_single_consumable_press_toggles_once(self) -> None:
        self.tap(config.CONSUMABLE_KEY)
        self.assertEqual(self.monitor.take_consumable_toggles(), 1)
        self.assertEqual(self.monitor.take_consumable_toggles(), 0)

    def test_single_resource_press_toggles_once(self) -> None:
        self.tap(config.RESOURCE_KEY)
        self.assertEqual(self.monitor.take_resource_toggles(), 1)
        self.assertEqual(self.monitor.take_resource_toggles(), 0)

    def test_holding_consumable_key_toggles_once(self) -> None:
        self.keys[config.CONSUMABLE_KEY] = True
        self.monitor.poll_once()
        self.monitor.poll_once()
        self.monitor.poll_once()
        self.keys[config.CONSUMABLE_KEY] = False
        self.monitor.poll_once()
        self.assertEqual(self.monitor.take_consumable_toggles(), 1)

    def test_holding_resource_key_toggles_once(self) -> None:
        self.keys[config.RESOURCE_KEY] = True
        self.monitor.poll_once()
        self.monitor.poll_once()
        self.monitor.poll_once()
        self.keys[config.RESOURCE_KEY] = False
        self.monitor.poll_once()
        self.assertEqual(self.monitor.take_resource_toggles(), 1)

    def test_consumable_priority_and_resource_toggles_are_independent(self) -> None:
        self.tap(config.PRIORITY_KEY)
        self.tap(config.RESOURCE_KEY)
        self.tap(config.CONSUMABLE_KEY)
        self.assertEqual(self.monitor.take_priority_toggles(), 1)
        self.assertEqual(self.monitor.take_resource_toggles(), 1)
        self.assertEqual(self.monitor.take_consumable_toggles(), 1)
        self.assertEqual(self.monitor.take_priority_toggles(), 0)
        self.assertEqual(self.monitor.take_resource_toggles(), 0)
        self.assertEqual(self.monitor.take_consumable_toggles(), 0)

    def test_single_stop_press_does_not_stop_immediately(self) -> None:
        self.tap(config.STOP_KEY)
        self.assertFalse(self.monitor.stop_requested())
        self.assertEqual(self.monitor.take_stop_presses(), 1)
        self.assertEqual(self.monitor.take_stop_presses(), 0)

    def test_holding_stop_key_counts_once(self) -> None:
        self.keys[config.STOP_KEY] = True
        self.monitor.poll_once()
        self.monitor.poll_once()
        self.monitor.poll_once()
        self.keys[config.STOP_KEY] = False
        self.monitor.poll_once()
        self.assertEqual(self.monitor.take_stop_presses(), 1)
        self.assertFalse(self.monitor.stop_requested())

    def test_two_stop_presses_are_counted(self) -> None:
        self.tap(config.STOP_KEY)
        self.tap(config.STOP_KEY)
        self.assertEqual(self.monitor.take_stop_presses(), 2)

    def test_interrupt_requested_while_press_is_pending(self) -> None:
        self.tap(config.STOP_KEY)
        self.assertTrue(self.monitor.interrupt_requested())
        self.monitor.take_stop_presses()
        self.assertFalse(self.monitor.interrupt_requested())

    def test_request_stop_latches(self) -> None:
        self.monitor.request_stop()
        self.assertTrue(self.monitor.stop_requested())
        self.assertTrue(self.monitor.interrupt_requested())


if __name__ == "__main__":
    unittest.main()
