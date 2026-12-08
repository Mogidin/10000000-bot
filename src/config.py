from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path


def _app_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


ROOT = _app_root()
ASSETS = ROOT / "assets"
OUT = ROOT / "out"
FRAMES = ROOT / "frames"
CALIBRATION_PATH = ASSETS / "calibration.json"
TEMPLATES_PATH = ASSETS / "tiles.json"
CONTACT_SHEET_PATH = OUT / "contact_sheet.png"

WINDOW_TITLE = "10000000"
WINDOW_WAIT_INTERVAL = 3.0

GRID_COLS = 8
GRID_ROWS = 7
CELL = 88
BOARD_LEFT = 296
BOARD_TOP = 139

TILE_INSET = 10
BOOTSTRAP_CLUSTERS = 8
DEFAULT_IMAGE = "board.png"
BOOTSTRAP_IMAGES = (DEFAULT_IMAGE,)

CAPTURE_INTERVAL = 0.05
POST_MOVE_DELAY = 0.1
STABILITY_TIMEOUT = 3
DRAG_STEPS = 16
DRAG_STEP_DELAY = 0.010
DRAG_STEP_PIXELS = 24
DRAG_SETTLE = 0.040
DRAG_PRESS_DELAY = 0.040
DRAG_HOLD = 0.060
CLICK_HOLD = 0.02
CLICK_SETTLE = 0.01
UNKNOWN_DISTANCE = 0.75
UNKNOWN_MAX_CELLS = 8
UNKNOWN_BOARD_STREAK = 3
UNKNOWN_BOARD_PAUSE = 2.0
MOVE_RETRIES = 2
STOP_KEY = 0x77
PRIORITY_KEY = 0x76
RESOURCE_KEY = 0x75
CONSUMABLE_KEY = 0x73
F8_PAUSE_DURATION = 3.0
KEY_POLL_INTERVAL = 0.01
DEFAULT_PRIORITY_MODE = "default"
KEY_PRIORITY_MODE = "key"
RESOURCE_PRIORITY_MODE = "resource"
PRIORITY_PROFILES = {
    "default": {
        "attack": 20.0,
        "defence": 15.0,
        "resource": 1.0,
        "key": 1.0,
    },
    "key": {
        "attack": 1.0,
        "defence": 1.0,
        "resource": 10.0,
        "key": 20.0,
    },
    "resource": {
        "attack": 1.0,
        "defence": 1.0,
        "resource": 20.0,
        "key": 1.0,
    },
}
HUD_LEFT_MARGIN = 12
HUD_TOP_MARGIN = 12
HUD_GAP = 34
HUD_ALPHA = 0.88
HUD_DIM_ALPHA = 0.12
HUD_REFRESH = 0.10

BORDER_GREEN = "green"
BORDER_RED = "red"
BORDER_UNKNOWN = "unknown"
BORDER_REFERENCE_SIZE = (1024, 768)
BORDER_BANDS = (
    (285, 20, 297, 740),
    (1003, 20, 1013, 740),
    (300, 3, 990, 13),
    (300, 753, 990, 763),
)
BORDER_MIN_SCORE = 5.0
BORDER_RATIO = 2.0

CONSUMABLE_REFERENCE_SIZE = (1024, 768)
CONSUMABLE_SLOTS = (
    (26, 26, 124, 122),
    (162, 26, 262, 122),
    (26, 178, 124, 270),
    (162, 178, 262, 270),
)
CONSUMABLE_CENTERS = (
    (75, 74),
    (212, 74),
    (75, 224),
    (212, 224),
)
CONSUMABLE_SATURATION = 25
CONSUMABLE_MIN_STD = 24.0
CONSUMABLE_MIN_SAT_FRACTION = 0.01
CONSUMABLE_CLICK_HOLD = 0.02
CONSUMABLE_CLICK_SETTLE = 0.01
CONSUMABLE_CLICK_DELAY = 0.15
CONSUMABLE_COOLDOWN = 1.0

UNKNOWN = "?"
WILDCARD_LABELS = frozenset({"star"})


def is_wildcard(tile: str) -> bool:
    return tile in WILDCARD_LABELS

LENGTH_WEIGHTS = {3: 1.0, 4: 2.5, 5: 6.0, 6: 14.0, 7: 30.0, 8: 60.0}


def length_weight(length: int) -> float:
    if length in LENGTH_WEIGHTS:
        return LENGTH_WEIGHTS[length]
    top = max(LENGTH_WEIGHTS)
    return LENGTH_WEIGHTS[top] * (2 ** (length - top))


@dataclass
class Calibration:
    left: int = BOARD_LEFT
    top: int = BOARD_TOP
    cell: int = CELL
    cols: int = GRID_COLS
    rows: int = GRID_ROWS
    source: str = "run.png"

    @property
    def width(self) -> int:
        return self.cell * self.cols

    @property
    def height(self) -> int:
        return self.cell * self.rows

    @property
    def right(self) -> int:
        return self.left + self.width

    @property
    def bottom(self) -> int:
        return self.top + self.height

    def cell_origin(self, col: int, row: int) -> tuple[int, int]:
        return self.left + col * self.cell, self.top + row * self.cell

    def cell_center(self, col: int, row: int) -> tuple[int, int]:
        return (
            self.left + col * self.cell + self.cell // 2,
            self.top + row * self.cell + self.cell // 2,
        )

    def to_dict(self) -> dict:
        return {
            "left": self.left,
            "top": self.top,
            "cell": self.cell,
            "cols": self.cols,
            "rows": self.rows,
            "source": self.source,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Calibration":
        return cls(
            left=int(data.get("left", BOARD_LEFT)),
            top=int(data.get("top", BOARD_TOP)),
            cell=int(data.get("cell", CELL)),
            cols=int(data.get("cols", GRID_COLS)),
            rows=int(data.get("rows", GRID_ROWS)),
            source=str(data.get("source", "json")),
        )
