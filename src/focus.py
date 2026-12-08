from __future__ import annotations

import ctypes
import threading
import time

import config

_user32 = ctypes.windll.user32
_kernel32 = ctypes.windll.kernel32


def is_foreground(hwnd: int) -> bool:
    return _user32.GetForegroundWindow() == hwnd


def pressed(vk: int) -> bool:
    return bool(_user32.GetAsyncKeyState(vk) & 0x8000)


def stop_requested() -> bool:
    return pressed(config.STOP_KEY)


class KeyMonitor:
    def __init__(
        self,
        interval: float = config.KEY_POLL_INTERVAL,
        read_key=None,
    ) -> None:
        self._interval = max(0.0, interval)
        self._read_key = read_key or pressed
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._down = {
            config.PRIORITY_KEY: False,
            config.RESOURCE_KEY: False,
            config.CONSUMABLE_KEY: False,
            config.STOP_KEY: False,
        }
        self._priority_toggles = 0
        self._resource_toggles = 0
        self._consumable_toggles = 0
        self._stop_presses = 0
        self._stopped = False

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run, name="key-monitor", daemon=True
        )
        self._thread.start()

    def poll_once(self) -> None:
        priority_toggles = 0
        resource_toggles = 0
        consumable_toggles = 0
        stop_presses = 0
        for key in (
            config.PRIORITY_KEY,
            config.RESOURCE_KEY,
            config.CONSUMABLE_KEY,
            config.STOP_KEY,
        ):
            down = bool(self._read_key(key))
            if down and not self._down[key]:
                if key == config.PRIORITY_KEY:
                    priority_toggles += 1
                elif key == config.RESOURCE_KEY:
                    resource_toggles += 1
                elif key == config.CONSUMABLE_KEY:
                    consumable_toggles += 1
                else:
                    stop_presses += 1
            self._down[key] = down
        with self._lock:
            self._priority_toggles += priority_toggles
            self._resource_toggles += resource_toggles
            self._consumable_toggles += consumable_toggles
            self._stop_presses += stop_presses

    def _run(self) -> None:
        while not self._stop_event.is_set():
            self.poll_once()
            self._stop_event.wait(self._interval)

    def take_priority_toggles(self) -> int:
        with self._lock:
            toggles = self._priority_toggles
            self._priority_toggles = 0
        return toggles

    def take_resource_toggles(self) -> int:
        with self._lock:
            toggles = self._resource_toggles
            self._resource_toggles = 0
        return toggles

    def take_consumable_toggles(self) -> int:
        with self._lock:
            toggles = self._consumable_toggles
            self._consumable_toggles = 0
        return toggles

    def take_stop_presses(self) -> int:
        with self._lock:
            presses = self._stop_presses
            self._stop_presses = 0
        return presses

    def request_stop(self) -> None:
        with self._lock:
            self._stopped = True

    def interrupt_requested(self) -> bool:
        with self._lock:
            return self._stopped or self._stop_presses > 0

    def stop_requested(self) -> bool:
        with self._lock:
            return self._stopped

    def close(self) -> None:
        self._stop_event.set()
        thread = self._thread
        if thread is not None and thread.is_alive():
            thread.join(timeout=max(0.5, self._interval * 10))
        self._thread = None


def ensure_foreground(hwnd: int) -> bool:
    if is_foreground(hwnd):
        return True
    if _user32.IsIconic(hwnd):
        _user32.ShowWindow(hwnd, 9)

    current_thread = _kernel32.GetCurrentThreadId()
    foreground = _user32.GetForegroundWindow()
    foreground_thread = _user32.GetWindowThreadProcessId(foreground, None)
    target_thread = _user32.GetWindowThreadProcessId(hwnd, None)

    attached: list[int] = []
    for thread in {foreground_thread, target_thread}:
        if thread and _user32.AttachThreadInput(current_thread, thread, True):
            attached.append(thread)

    _user32.BringWindowToTop(hwnd)
    _user32.SetForegroundWindow(hwnd)

    for thread in attached:
        _user32.AttachThreadInput(current_thread, thread, False)

    time.sleep(0.05)
    return is_foreground(hwnd)


def set_topmost(hwnd: int, enabled: bool = True) -> None:
    swp_nosize = 0x0001
    swp_nomove = 0x0002
    insert_after = -1 if enabled else -2
    _user32.SetWindowPos(hwnd, insert_after, 0, 0, 0, 0, swp_nosize | swp_nomove)
