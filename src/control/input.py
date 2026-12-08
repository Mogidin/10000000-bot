from __future__ import annotations

import ctypes
import math
import time

import config
from config import Calibration

_user32 = ctypes.windll.user32

MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004


def set_cursor(x: float, y: float) -> None:
    _user32.SetCursorPos(int(round(x)), int(round(y)))


def _mouse(flags: int) -> None:
    _user32.mouse_event(flags, 0, 0, 0, 0)


def left_down() -> None:
    _mouse(MOUSEEVENTF_LEFTDOWN)


def left_up() -> None:
    _mouse(MOUSEEVENTF_LEFTUP)


def release_all() -> None:
    left_up()


def click(
    point: tuple[float, float],
    hold: float = config.CLICK_HOLD,
    settle: float = config.CLICK_SETTLE,
) -> None:
    set_cursor(*point)
    time.sleep(settle)
    left_down()
    time.sleep(hold)
    left_up()


def drag(
    start: tuple[float, float],
    end: tuple[float, float],
    steps: int = config.DRAG_STEPS,
    step_delay: float = config.DRAG_STEP_DELAY,
    settle: float = config.DRAG_SETTLE,
    press_delay: float = config.DRAG_PRESS_DELAY,
    hold: float = config.DRAG_HOLD,
) -> None:
    x1, y1 = start
    x2, y2 = end
    distance = math.hypot(x2 - x1, y2 - y1)
    step_count = max(1, steps, math.ceil(distance / config.DRAG_STEP_PIXELS))
    set_cursor(x1, y1)
    time.sleep(settle)
    left_down()
    time.sleep(press_delay)
    for step in range(1, step_count + 1):
        fraction = step / step_count
        eased = fraction * fraction * (3.0 - 2.0 * fraction)
        set_cursor(x1 + (x2 - x1) * eased, y1 + (y2 - y1) * eased)
        time.sleep(step_delay)
    set_cursor(x2, y2)
    time.sleep(hold)
    left_up()


def drag_cells(
    calibration: Calibration,
    client_origin: tuple[int, int],
    kind: str,
    index: int,
    delta: int,
    start_cell: tuple[int, int] | None = None,
    end_cell: tuple[int, int] | None = None,
    steps: int = config.DRAG_STEPS,
    step_delay: float = config.DRAG_STEP_DELAY,
    settle: float = config.DRAG_SETTLE,
    press_delay: float = config.DRAG_PRESS_DELAY,
    hold: float = config.DRAG_HOLD,
) -> tuple[tuple[float, float], tuple[float, float]]:
    origin_x, origin_y = client_origin
    if start_cell is not None or end_cell is not None:
        if start_cell is None or end_cell is None:
            raise ValueError("start_cell and end_cell must be provided together")
        start_client = calibration.cell_center(start_cell[1], start_cell[0])
        end_client = calibration.cell_center(end_cell[1], end_cell[0])
    elif kind == "row":
        size = calibration.cols
        distance = min(delta, size - delta)
        direction = 1 if delta <= size - delta else -1
        start_col = 0 if direction > 0 else calibration.cols - 1
        end_col = start_col + direction * distance
        start_client = calibration.cell_center(start_col, index)
        end_client = calibration.cell_center(end_col, index)
    elif kind == "col":
        size = calibration.rows
        distance = min(delta, size - delta)
        direction = 1 if delta <= size - delta else -1
        start_row = 0 if direction > 0 else calibration.rows - 1
        end_row = start_row + direction * distance
        start_client = calibration.cell_center(index, start_row)
        end_client = calibration.cell_center(index, end_row)
    else:
        raise ValueError(f"unknown line kind: {kind}")

    start = (origin_x + start_client[0], origin_y + start_client[1])
    end = (origin_x + end_client[0], origin_y + end_client[1])
    drag(
        start,
        end,
        steps=steps,
        step_delay=step_delay,
        settle=settle,
        press_delay=press_delay,
        hold=hold,
    )
    return start, end
