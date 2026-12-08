from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from vision.bootstrap import apply_labels


class ApplyLabelsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.templates = Path(self.temp_dir.name) / "tiles.json"
        self.templates.write_text(
            json.dumps(
                {
                    "source_images": [],
                    "clusters": [
                        {"id": 0, "label": "c0", "category": ""},
                    ],
                }
            ),
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_label_and_category_are_saved_without_weight(self) -> None:
        updated = apply_labels("0=wand:attack", self.templates)
        self.assertEqual(updated, {0: "wand"})
        cluster = json.loads(self.templates.read_text(encoding="utf-8"))["clusters"][0]
        self.assertEqual(cluster["label"], "wand")
        self.assertEqual(cluster["category"], "attack")
        self.assertNotIn("weight", cluster)

    def test_weight_component_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            apply_labels("0=wand:attack:30", self.templates)
        cluster = json.loads(self.templates.read_text(encoding="utf-8"))["clusters"][0]
        self.assertEqual(cluster["label"], "c0")


if __name__ == "__main__":
    unittest.main()
