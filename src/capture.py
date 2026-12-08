from __future__ import annotations

import ctypes
import time
from dataclasses import dataclass

import numpy as np

import config


def set_dpi_awareness() -> None:
    try:
        ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        return
    except Exception:
        pass
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        pass


def _enum_windows(title: str | None = None) -> list[tuple[int, str, str]]:
    import win32gui

    found: list[tuple[int, str, str]] = []

    def callback(hwnd: int, _: object) -> bool:
        if not win32gui.IsWindowVisible(hwnd):
            return True
        text = win32gui.GetWindowText(hwnd)
        if not text:
            return True
        if title is not None and text != title:
            return True
        found.append((hwnd, text, win32gui.GetClassName(hwnd)))
        return True

    win32gui.EnumWindows(callback, None)
    return found


def list_windows(title: str | None = None) -> list[tuple[int, str, str]]:
    set_dpi_awareness()
    return _enum_windows(title)


def find_window(title: str = config.WINDOW_TITLE) -> int | None:
    matches = _enum_windows(title)
    if matches:
        return matches[0][0]
    needle = title.lower()
    for hwnd, text, _ in _enum_windows():
        if needle in text.lower():
            return hwnd
    return None


def wait_for_window(
    title: str = config.WINDOW_TITLE,
    interval: float = config.WINDOW_WAIT_INTERVAL,
) -> int:
    hwnd = find_window(title)
    if hwnd:
        return hwnd
    print(f"waiting for window {title!r} to appear...", flush=True)
    while True:
        time.sleep(interval)
        hwnd = find_window(title)
        if hwnd:
            return hwnd


def client_rect(hwnd: int) -> tuple[int, int, int, int]:
    import win32gui

    _, _, width, height = win32gui.GetClientRect(hwnd)
    origin_x, origin_y = win32gui.ClientToScreen(hwnd, (0, 0))
    return origin_x, origin_y, width, height


@dataclass
class Capture:
    title: str = config.WINDOW_TITLE
    hwnd: int = 0

    def __post_init__(self) -> None:
        set_dpi_awareness()
        self._sct = None
        self.refresh()
        if not self.hwnd:
            raise RuntimeError(f"window not found: {self.title!r}")

    def refresh(self) -> int | None:
        self.hwnd = find_window(self.title) or self.hwnd
        return self.hwnd or None

    def client_origin(self) -> tuple[int, int]:
        origin_x, origin_y, _, _ = client_rect(self.hwnd)
        return origin_x, origin_y

    def client_size(self) -> tuple[int, int]:
        _, _, width, height = client_rect(self.hwnd)
        return width, height

    def _mss(self):
        if self._sct is None:
            import mss

            self._sct = mss.mss()
        return self._sct

    def grab_region(self, left: int, top: int, width: int, height: int) -> np.ndarray:
        shot = self._mss().grab({"left": int(left), "top": int(top), "width": int(width), "height": int(height)})
        return np.frombuffer(shot.rgb, dtype=np.uint8).reshape(shot.height, shot.width, 3).copy()

    def grab_client(self) -> np.ndarray:
        origin_x, origin_y, width, height = client_rect(self.hwnd)
        return self.grab_region(origin_x, origin_y, width, height)

    def grab_board(self, calibration) -> np.ndarray:
        origin_x, origin_y, _, _ = client_rect(self.hwnd)
        return self.grab_region(
            origin_x + calibration.left,
            origin_y + calibration.top,
            calibration.width,
            calibration.height,
        )

    def close(self) -> None:
        if self._sct is not None:
            self._sct.close()
            self._sct = None
