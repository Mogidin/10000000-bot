from __future__ import annotations

import threading
import time

import config

BACKGROUND = "#0d1117"
BORDER = "#30363d"
ACCENT = "#79c0ff"
ON_COLOR = "#3fb950"
OFF_COLOR = "#8b949e"
STOP_COLOR = "#f85149"
PAUSE_COLOR = "#d29922"
FONT = ("Consolas", 10, "bold")
PADDING_X = 12
PADDING_Y = 6
TOPMOST_INTERVAL = 0.25
GA_ROOT = 2
GWL_EXSTYLE = -20
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_LAYERED = 0x00080000
WS_EX_NOACTIVATE = 0x08000000
HWND_TOPMOST = -1
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOACTIVATE = 0x0010

Segment = tuple[str, str]


def status_rows(
    use_consumables: bool,
    priority_mode: str,
    f8_pause_remaining: float | None = None,
) -> list[list[Segment]]:
    consumable_color = ON_COLOR if use_consumables else OFF_COLOR
    resource_enabled = priority_mode == config.RESOURCE_PRIORITY_MODE
    key_enabled = priority_mode == config.KEY_PRIORITY_MODE
    resource_color = ON_COLOR if resource_enabled else OFF_COLOR
    priority_color = ON_COLOR if key_enabled else OFF_COLOR
    if f8_pause_remaining is None:
        f8_text = " STOP"
        f8_color = STOP_COLOR
    else:
        f8_text = f" PAUSE {max(0.0, f8_pause_remaining):.1f}s"
        f8_color = PAUSE_COLOR
    return [
        [
            ("< F4 >", ACCENT),
            (
                f" CONSUMABLES: {'ON' if use_consumables else 'OFF'}",
                consumable_color,
            ),
        ],
        [
            ("< F6 >", ACCENT),
            (
                f" RESOURCES: {'ON' if resource_enabled else 'OFF'}",
                resource_color,
            ),
        ],
        [
            ("< F7 >", ACCENT),
            (f" KEYS: {'ON' if key_enabled else 'OFF'}", priority_color),
        ],
        [("< F8 >", ACCENT), (f8_text, f8_color)],
    ]


def status_segments(
    use_consumables: bool,
    priority_mode: str,
    f8_pause_remaining: float | None = None,
) -> list[Segment]:
    segments: list[Segment] = []
    for row in status_rows(use_consumables, priority_mode, f8_pause_remaining):
        segments.extend(row)
    return segments


def format_status(
    use_consumables: bool,
    priority_mode: str,
    f8_pause_remaining: float | None = None,
) -> str:
    return "\n".join(
        "".join(text for text, _ in row)
        for row in status_rows(use_consumables, priority_mode, f8_pause_remaining)
    )


def hud_alpha(dimmed: bool) -> float:
    return config.HUD_DIM_ALPHA if dimmed else config.HUD_ALPHA


def hud_position(
    client_origin: tuple[int, int],
    client_size: tuple[int, int],
    hud_size: tuple[int, int],
    top_margin: int = config.HUD_TOP_MARGIN,
    left_margin: int = config.HUD_LEFT_MARGIN,
    gap: int = config.HUD_GAP,
) -> tuple[int, int]:
    origin_x, origin_y = client_origin
    client_width, _ = client_size
    hud_width, _ = hud_size
    ref_width, _ = config.CONSUMABLE_REFERENCE_SIZE
    consumable_right = max(x1 for _, _, x1, _ in config.CONSUMABLE_SLOTS)
    scaled_right = int(round(consumable_right * client_width / ref_width))
    x = min(max(0, scaled_right + max(0, gap)), max(0, client_width - hud_width))
    y = max(0, top_margin)
    return origin_x + x, origin_y + y


class StatusHud:
    def __init__(self, game_hwnd: int) -> None:
        self._game_hwnd = int(game_hwnd)
        self._lock = threading.Lock()
        self._use_consumables = True
        self._priority_mode = config.DEFAULT_PRIORITY_MODE
        self._dimmed = False
        self._f8_pause_remaining: float | None = None
        self._ready = threading.Event()
        self._closing = threading.Event()
        self._thread: threading.Thread | None = None
        self._error: BaseException | None = None
        self._root = None
        self._labels: list[list] = []
        self._window_hwnd = 0
        self._last_topmost = 0.0
        self._applied_alpha = config.HUD_ALPHA

    @property
    def error(self) -> BaseException | None:
        return self._error

    def start(self) -> None:
        if self._thread is not None:
            return
        self._thread = threading.Thread(
            target=self._run, name="ymbb-hud", daemon=True
        )
        self._thread.start()

    def wait_ready(self, timeout: float = 1.0) -> bool:
        self._ready.wait(timeout)
        return self._ready.is_set() and self._error is None

    def update(self, use_consumables: bool, priority_mode: str) -> None:
        if priority_mode not in config.PRIORITY_PROFILES:
            priority_mode = config.DEFAULT_PRIORITY_MODE
        with self._lock:
            self._use_consumables = bool(use_consumables)
            self._priority_mode = priority_mode

    def set_dimmed(self, dimmed: bool) -> None:
        with self._lock:
            self._dimmed = bool(dimmed)

    def set_f8_pause_remaining(self, remaining: float | None) -> None:
        with self._lock:
            self._f8_pause_remaining = remaining

    def close(self) -> None:
        self._closing.set()
        thread = self._thread
        if thread is not None and thread.is_alive():
            thread.join(timeout=max(1.0, config.HUD_REFRESH * 5))
        self._thread = None

    def _state(self) -> tuple[bool, str, float | None]:
        with self._lock:
            return (
                self._use_consumables,
                self._priority_mode,
                self._f8_pause_remaining,
            )

    def _is_dimmed(self) -> bool:
        with self._lock:
            return self._dimmed

    def _run(self) -> None:
        root = None
        try:
            import tkinter as tk

            root = tk.Tk()
            self._root = root
            root.withdraw()
            root.overrideredirect(True)
            root.attributes("-topmost", True)
            root.attributes("-alpha", config.HUD_ALPHA)
            root.configure(bg=BACKGROUND)
            frame = tk.Frame(
                root,
                bg=BACKGROUND,
                highlightbackground=BORDER,
                highlightthickness=1,
                padx=PADDING_X,
                pady=PADDING_Y,
            )
            frame.pack()
            self._labels = []
            for row_segments in status_rows(*self._state()):
                row = tk.Frame(frame, bg=BACKGROUND)
                row.pack(side="top", anchor="w")
                row_labels = []
                for text, color in row_segments:
                    label = tk.Label(
                        row,
                        text=text,
                        fg=color,
                        bg=BACKGROUND,
                        font=FONT,
                        anchor="w",
                    )
                    label.pack(side="left")
                    row_labels.append(label)
                self._labels.append(row_labels)
            root.update_idletasks()
            self._window_hwnd = self._apply_clickthrough()
            self._set_topmost()
            root.deiconify()
            self._ready.set()
            if self._closing.is_set():
                return
            root.after(0, self._tick)
            root.mainloop()
        except BaseException as exc:
            self._error = exc
        finally:
            self._ready.set()
            if root is not None:
                try:
                    root.destroy()
                except Exception:
                    pass
            self._root = None

    def _tick(self) -> None:
        root = self._root
        if root is None:
            return
        if self._closing.is_set():
            root.destroy()
            return
        try:
            self._refresh()
        except Exception as exc:
            self._error = exc
            root.destroy()
            return
        root.after(max(1, int(config.HUD_REFRESH * 1000)), self._tick)

    def _refresh(self) -> None:
        root = self._root
        if root is None:
            return
        alpha = hud_alpha(self._is_dimmed())
        if alpha != self._applied_alpha:
            root.attributes("-alpha", alpha)
            self._applied_alpha = alpha
        rows = status_rows(*self._state())
        for labels, row_segments in zip(self._labels, rows):
            for label, (text, color) in zip(labels, row_segments):
                if label.cget("text") != text:
                    label.configure(text=text)
                if label.cget("fg") != color:
                    label.configure(fg=color)
        root.update_idletasks()
        geometry = self._client_geometry()
        if geometry is None:
            if root.state() != "withdrawn":
                root.withdraw()
            return
        if root.state() == "withdrawn":
            root.deiconify()
        origin, size = geometry
        width = max(1, root.winfo_reqwidth())
        height = max(1, root.winfo_reqheight())
        x, y = hud_position(origin, size, (width, height))
        root.geometry(f"+{x}+{y}")
        now = time.monotonic()
        if now - self._last_topmost >= TOPMOST_INTERVAL:
            self._set_topmost()

    def _client_geometry(self) -> tuple[tuple[int, int], tuple[int, int]] | None:
        import win32gui

        hwnd = self._game_hwnd
        if not hwnd or not win32gui.IsWindow(hwnd) or win32gui.IsIconic(hwnd):
            return None
        _, _, width, height = win32gui.GetClientRect(hwnd)
        if width <= 0 or height <= 0:
            return None
        origin = win32gui.ClientToScreen(hwnd, (0, 0))
        return origin, (width, height)

    def _apply_clickthrough(self) -> int:
        import win32gui

        root = self._root
        if root is None:
            return 0
        hwnd = int(root.winfo_id())
        window_hwnd = int(win32gui.GetAncestor(hwnd, GA_ROOT)) or hwnd
        style = win32gui.GetWindowLong(window_hwnd, GWL_EXSTYLE)
        style |= (
            WS_EX_TRANSPARENT
            | WS_EX_TOOLWINDOW
            | WS_EX_LAYERED
            | WS_EX_NOACTIVATE
        )
        win32gui.SetWindowLong(window_hwnd, GWL_EXSTYLE, style)
        return window_hwnd

    def _set_topmost(self) -> None:
        if not self._window_hwnd:
            return
        import win32gui

        win32gui.SetWindowPos(
            self._window_hwnd,
            HWND_TOPMOST,
            0,
            0,
            0,
            0,
            SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE,
        )
        self._last_topmost = time.monotonic()
