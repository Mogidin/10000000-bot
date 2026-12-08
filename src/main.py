from __future__ import annotations

import argparse
import sys
import time
from collections.abc import Callable
from pathlib import Path

from PIL import Image

import config
from calibrate import calibrate_from_image, load_calibration, load_image
from debug.overlay import format_grid
from game.board import find_matches
from game.moves import choose_move
from game.priority import toggle_priority_mode, weights_for_mode
from vision.bootstrap import apply_labels, run_bootstrap
from vision.border import detect_border_state
from vision.consumables import detect_consumables
from vision.tiles import load_templates, recognize_board


def cmd_calibrate(args: argparse.Namespace) -> int:
    calibration = calibrate_from_image(args.image, use_detection=args.detect)
    print(f"calibration: {calibration}")
    print(f"saved: {config.CALIBRATION_PATH}")
    print(f"overlay: {config.OUT / 'calibration_overlay.png'}")
    return 0


def cmd_bootstrap(args: argparse.Namespace) -> int:
    calibration = load_calibration()
    if args.images:
        paths = [Path(item) for item in args.images]
    else:
        paths = [Path(item) for item in config.BOOTSTRAP_IMAGES if Path(item).exists()]
    if not paths:
        print("no bootstrap images found")
        return 2
    run_bootstrap(
        paths,
        calibration,
        cluster_count=args.clusters,
        templates_path=Path(args.templates),
        sheet_path=Path(args.sheet),
    )
    return 0


def cmd_label(args: argparse.Namespace) -> int:
    updated = apply_labels(args.map, Path(args.templates))
    for cluster_id, label in sorted(updated.items()):
        print(f"#{cluster_id} -> {label}")
    return 0


CONTEXT_CHOICES = ("auto", config.BORDER_GREEN, config.BORDER_RED, config.BORDER_UNKNOWN)


def priority_mode_from_args(args: argparse.Namespace) -> str:
    if getattr(args, "resource_priority", False):
        return config.RESOURCE_PRIORITY_MODE
    if getattr(args, "key_priority", False):
        return config.KEY_PRIORITY_MODE
    return config.DEFAULT_PRIORITY_MODE


def mode_from_border(state: str) -> str:
    if state == config.BORDER_GREEN:
        return config.RESOURCE_PRIORITY_MODE
    return config.DEFAULT_PRIORITY_MODE


def resolve_context(frame, override: str) -> str:
    if override != "auto":
        return override
    return detect_border_state(frame)


def unknown_count(grid: list[list[str]]) -> int:
    return sum(tile == config.UNKNOWN for row in grid for tile in row)


def is_board_unrecognized(
    count: int, max_cells: int = config.UNKNOWN_MAX_CELLS
) -> bool:
    return count > max_cells


def f8_action(presses: int, dimmed: bool) -> str:
    if presses <= 0:
        return "none"
    if dimmed or presses > 1:
        return "stop"
    return "pause"


def handle_f8(monitor, hud, dimmed: bool) -> str:
    action = f8_action(monitor.take_stop_presses(), dimmed)
    if action == "none":
        return "none"
    if action == "stop":
        monitor.request_stop()
        return "stop"
    pause_until = time.monotonic() + config.F8_PAUSE_DURATION
    try:
        while True:
            if monitor.take_stop_presses() > 0:
                monitor.request_stop()
                return "stop"
            remaining = pause_until - time.monotonic()
            if remaining <= 0:
                return "paused"
            hud.set_f8_pause_remaining(remaining)
            time.sleep(min(config.CAPTURE_INTERVAL, 0.1))
    finally:
        hud.set_f8_pause_remaining(None)


def cmd_dry_run(args: argparse.Namespace) -> int:
    calibration = load_calibration()
    templates = load_templates(Path(args.templates))
    if not templates:
        print("no templates; run: python main.py bootstrap")
        return 2
    image = load_image(args.image)
    grid, confidences = recognize_board(
        image,
        calibration,
        templates,
        min_confidence=args.min_confidence,
        max_distance=args.unknown_distance,
    )
    print(format_grid(grid))
    count = unknown_count(grid)
    if count:
        print(f"unknown: {count}")
    for row in confidences:
        print(" ".join(f"{value:.2f}" for value in row))
    matches = find_matches(grid)
    if matches:
        print(f"existing matches: {len(matches)}")
    context = resolve_context(image, args.context)
    base_mode = mode_from_border(context)
    manual_mode = priority_mode_from_args(args)
    mode = manual_mode if manual_mode != config.DEFAULT_PRIORITY_MODE else base_mode
    print(f"context: {context}")
    print(f"priority mode: {mode}")
    if args.show_consumables:
        slots = detect_consumables(image)
        occupied = [slot.index + 1 for slot in slots if slot.occupied]
        print(f"consumables: {occupied}")
    weights = weights_for_mode(templates, mode)
    move = choose_move(grid, weights, calibration.cols, calibration.rows)
    if move is None:
        print("no match-producing move found")
        return 1
    print(f"best move: {move.describe()}")
    print("result:")
    print(format_grid(move.result))
    return 0


def cmd_capture(args: argparse.Namespace) -> int:
    from capture import Capture

    try:
        capture = Capture()
    except RuntimeError as exc:
        print(exc)
        return 2
    try:
        frame = capture.grab_client()
    finally:
        capture.close()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(frame).save(out)
    print(f"saved {out} ({frame.shape[1]}x{frame.shape[0]})")
    return 0


def wait_stable(
    capture,
    calibration,
    templates,
    min_confidence: float,
    max_distance: float = config.UNKNOWN_DISTANCE,
    timeout: float = config.STABILITY_TIMEOUT,
    stop_check: Callable[[], bool] | None = None,
):
    deadline = time.time() + timeout
    previous = None
    last_frame = None
    while time.time() < deadline:
        if stop_check is not None and stop_check():
            return None, None
        frame = capture.grab_client()
        grid, _ = recognize_board(
            frame,
            calibration,
            templates,
            min_confidence=min_confidence,
            max_distance=max_distance,
        )
        if grid == previous:
            return grid, frame
        previous = grid
        last_frame = frame
        time.sleep(config.CAPTURE_INTERVAL)
    return previous, last_frame


def cmd_run(args: argparse.Namespace) -> int:
    from capture import Capture, wait_for_window
    from control.input import click, drag_cells, release_all
    from focus import KeyMonitor, ensure_foreground, is_foreground, set_topmost
    from hud import StatusHud

    calibration = load_calibration()
    templates = load_templates(Path(args.templates))
    if not templates:
        print("no templates; run: python main.py bootstrap")
        return 2

    try:
        wait_for_window()
        capture = Capture()
    except KeyboardInterrupt:
        print("aborted")
        return 2
    except RuntimeError as exc:
        print(exc)
        return 2
    print(f"window hwnd={capture.hwnd}")
    if args.topmost:
        set_topmost(capture.hwnd, True)
    ensure_foreground(capture.hwnd)
    print(
        "F8 = pause 3s (second press = stop), "
        "F7 = toggle key priority, "
        "F6 = toggle resource priority, F4 = toggle consumables"
    )

    monitor = KeyMonitor()
    monitor.start()
    executed = 0
    hud = StatusHud(capture.hwnd)
    hud.start()
    if not hud.wait_ready(1.0):
        print(f"hud unavailable: {hud.error}")

    use_consumables = not args.no_consumables
    manual_mode: str | None = None
    manual_arg = priority_mode_from_args(args)
    if manual_arg != config.DEFAULT_PRIORITY_MODE:
        manual_mode = manual_arg
    last_detected: str | None = None
    effective_context = config.BORDER_RED
    base_mode = mode_from_border(effective_context)
    priority_mode = manual_mode or base_mode

    print(f"consumables {'ON' if use_consumables else 'OFF'} (F4)")
    print(f"context: {effective_context} priority: {priority_mode}")
    hud.update(use_consumables, priority_mode)

    failed_moves: set[tuple[str, int, int]] = set()
    last_grid = None
    consumable_cooldowns: dict[int, float] = {}
    unrecognized_streak = 0
    hud_dimmed = False
    try:
        while not monitor.stop_requested():
            action = handle_f8(monitor, hud, hud_dimmed)
            if action == "stop":
                break
            if action == "paused":
                continue
            if not is_foreground(capture.hwnd):
                if not ensure_foreground(capture.hwnd):
                    time.sleep(0.2)
                    continue
            grid, frame = wait_stable(
                capture,
                calibration,
                templates,
                args.min_confidence,
                max_distance=args.unknown_distance,
                stop_check=monitor.interrupt_requested,
            )
            if monitor.stop_requested():
                break
            action = handle_f8(monitor, hud, hud_dimmed)
            if action == "stop":
                break
            if action == "paused":
                continue
            if grid is None or frame is None:
                time.sleep(config.CAPTURE_INTERVAL)
                continue

            detected_context = resolve_context(frame, args.context)
            if detected_context != config.BORDER_UNKNOWN:
                if last_detected is not None and detected_context != last_detected:
                    manual_mode = None
                effective_context = detected_context
                last_detected = detected_context
            base_mode = mode_from_border(effective_context)

            priority_toggles = monitor.take_priority_toggles()
            resource_toggles = monitor.take_resource_toggles()
            if priority_toggles or resource_toggles:
                current = manual_mode or base_mode
                manual_mode = toggle_priority_mode(
                    current, priority_toggles, resource_toggles
                )
                print(f"priority mode: {manual_mode} (manual)")
            consumable_toggles = monitor.take_consumable_toggles()
            if consumable_toggles and consumable_toggles % 2:
                use_consumables = not use_consumables
                print(f"consumables {'ON' if use_consumables else 'OFF'} (F4)")

            new_priority_mode = manual_mode or base_mode
            mode_changed = (
                priority_toggles
                or resource_toggles
                or consumable_toggles
                or new_priority_mode != priority_mode
            )
            priority_mode = new_priority_mode
            if mode_changed:
                hud.update(use_consumables, priority_mode)

            if grid != last_grid:
                failed_moves.clear()
                last_grid = grid

            count = unknown_count(grid)
            if is_board_unrecognized(count):
                unrecognized_streak += 1
                print(
                    f"board not recognized: unknown={count} "
                    f"streak={unrecognized_streak}/{config.UNKNOWN_BOARD_STREAK}"
                )
                failed_moves.clear()
                last_grid = None
                if unrecognized_streak >= config.UNKNOWN_BOARD_STREAK:
                    if not hud_dimmed:
                        hud.set_dimmed(True)
                        hud_dimmed = True
                    pause_until = time.time() + config.UNKNOWN_BOARD_PAUSE
                    while time.time() < pause_until:
                        if monitor.stop_requested():
                            break
                        if monitor.take_stop_presses() > 0:
                            monitor.request_stop()
                            break
                        time.sleep(min(config.CAPTURE_INTERVAL, 0.1))
                    unrecognized_streak = 0
                else:
                    time.sleep(config.CAPTURE_INTERVAL)
                continue
            unrecognized_streak = 0
            if hud_dimmed:
                hud.set_dimmed(False)
                hud_dimmed = False

            if use_consumables and effective_context == config.BORDER_RED:
                slots = detect_consumables(frame)
                occupied = [slot for slot in slots if slot.occupied]
                now = time.time()
                ready = [
                    slot
                    for slot in occupied
                    if now >= consumable_cooldowns.get(slot.index, 0.0)
                ]
                if ready:
                    slot = ready[0]
                    origin = capture.client_origin()
                    print(f"use consumable: slot {slot.index + 1}")
                    click(
                        (origin[0] + slot.center[0], origin[1] + slot.center[1]),
                        hold=config.CONSUMABLE_CLICK_HOLD,
                        settle=config.CONSUMABLE_CLICK_SETTLE,
                    )
                    consumable_cooldowns[slot.index] = now + config.CONSUMABLE_COOLDOWN
                    time.sleep(args.consumable_delay)
                    continue

            weights = weights_for_mode(templates, priority_mode)
            if args.verbose:
                print(f"context: detected={detected_context} effective={effective_context} mode={priority_mode}")
                print(format_grid(grid))
            move = choose_move(
                grid,
                weights,
                calibration.cols,
                calibration.rows,
                exclude=failed_moves,
            )
            if move is None:
                if args.verbose:
                    print("no move")
                if failed_moves:
                    time.sleep(0.5)
                    failed_moves.clear()
                    last_grid = None
                else:
                    time.sleep(config.CAPTURE_INTERVAL)
                continue
            print(f"move: {move.describe()}")
            applied = args.dry
            if not args.dry:
                origin = capture.client_origin()
                for attempt in range(config.MOVE_RETRIES + 1):
                    if monitor.stop_requested():
                        break
                    drag_cells(
                        calibration,
                        origin,
                        move.kind,
                        move.index,
                        move.delta,
                        start_cell=move.drag_start,
                        end_cell=move.drag_end,
                    )
                    time.sleep(args.post_delay)
                    after, _ = wait_stable(
                        capture,
                        calibration,
                        templates,
                        args.min_confidence,
                        max_distance=args.unknown_distance,
                        stop_check=monitor.interrupt_requested,
                    )
                    if monitor.stop_requested():
                        break
                    if after is not None and after != grid:
                        applied = True
                        break
                    print(f"move not applied, retry {attempt + 1}/{config.MOVE_RETRIES}")
                if monitor.stop_requested():
                    break
                if not applied:
                    failed_moves.add((move.kind, move.index, move.delta))
                    print(f"excluding move {move.kind} {move.index} {move.delta}")
            if applied:
                executed += 1
            if args.max_moves and executed >= args.max_moves:
                break
            time.sleep(config.CAPTURE_INTERVAL)
    except KeyboardInterrupt:
        pass
    finally:
        monitor.close()
        release_all()
        hud.set_f8_pause_remaining(None)
        hud.close()
        if args.topmost:
            set_topmost(capture.hwnd, False)
        capture.close()
    print(f"stopped after {executed} moves")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="10000000 match-3 bot")
    sub = parser.add_subparsers(dest="command", required=True)

    calibrate = sub.add_parser("calibrate", help="save board geometry")
    calibrate.add_argument("--image", default=config.DEFAULT_IMAGE)
    calibrate.add_argument(
        "--detect",
        action="store_true",
        help="auto-detect grid from image instead of screenshot defaults",
    )
    calibrate.set_defaults(func=cmd_calibrate)

    bootstrap = sub.add_parser("bootstrap", help="cluster tiles and build contact sheet")
    bootstrap.add_argument("--images", nargs="*")
    bootstrap.add_argument("--clusters", type=int, default=config.BOOTSTRAP_CLUSTERS)
    bootstrap.add_argument("--templates", default=str(config.TEMPLATES_PATH))
    bootstrap.add_argument("--sheet", default=str(config.CONTACT_SHEET_PATH))
    bootstrap.set_defaults(func=cmd_bootstrap)

    label = sub.add_parser("label", help="assign names to clusters")
    label.add_argument("--map", required=True, help="e.g. 0=sword:attack,1=wood")
    label.add_argument("--templates", default=str(config.TEMPLATES_PATH))
    label.set_defaults(func=cmd_label)

    dry_run = sub.add_parser("dry-run", help="analyze one screenshot without input")
    dry_run.add_argument("--image", default=config.DEFAULT_IMAGE)
    dry_run.add_argument("--templates", default=str(config.TEMPLATES_PATH))
    dry_run.add_argument(
        "--min-confidence",
        type=float,
        default=0.0,
        help="minimum template confidence to accept a tile",
    )
    dry_run.add_argument(
        "--unknown-distance",
        type=float,
        default=config.UNKNOWN_DISTANCE,
        help="distance threshold above which a tile is treated as unknown",
    )
    dry_priority = dry_run.add_mutually_exclusive_group()
    dry_priority.add_argument(
        "--key-priority",
        action="store_true",
        help="start in key priority mode",
    )
    dry_priority.add_argument(
        "--resource-priority",
        action="store_true",
        help="start in resource priority mode",
    )
    dry_run.add_argument(
        "--context",
        choices=CONTEXT_CHOICES,
        default="auto",
        help="border context override: auto, green, red, or unknown",
    )
    dry_run.add_argument(
        "--show-consumables",
        action="store_true",
        help="print detected HUD consumable slots",
    )
    dry_run.set_defaults(func=cmd_dry_run)

    capture = sub.add_parser("capture", help="save a live client-area screenshot")
    capture.add_argument("--out", default=str(config.OUT / "frame.png"))
    capture.set_defaults(func=cmd_capture)

    run = sub.add_parser("run", help="run the bot loop on the live window")
    run.add_argument("--templates", default=str(config.TEMPLATES_PATH))
    run.add_argument(
        "--min-confidence",
        type=float,
        default=0.0,
        help="minimum template confidence to accept a tile",
    )
    run.add_argument(
        "--unknown-distance",
        type=float,
        default=config.UNKNOWN_DISTANCE,
        help="distance threshold above which a tile is treated as unknown",
    )
    run.add_argument(
        "--context",
        choices=CONTEXT_CHOICES,
        default="auto",
        help="border context override: auto, green, red, or unknown",
    )
    run.add_argument(
        "--post-delay",
        type=float,
        default=config.POST_MOVE_DELAY,
        help="seconds to wait after a move before next capture",
    )
    run.add_argument(
        "--consumable-delay",
        type=float,
        default=config.CONSUMABLE_CLICK_DELAY,
        help="seconds to wait after clicking a consumable slot",
    )
    run.add_argument(
        "--max-moves",
        type=int,
        default=0,
        help="stop after N moves (0 = unlimited)",
    )
    run.add_argument("--dry", action="store_true", help="choose moves but do not drag")
    run.add_argument("--verbose", action="store_true", help="print debug info")
    run.add_argument(
        "--topmost",
        action="store_true",
        help="keep game window topmost (default)",
    )
    run.add_argument(
        "--no-topmost",
        dest="topmost",
        action="store_false",
        help="do not force game window topmost",
    )
    run_priority = run.add_mutually_exclusive_group()
    run_priority.add_argument(
        "--key-priority",
        action="store_true",
        help="start in key priority mode",
    )
    run_priority.add_argument(
        "--resource-priority",
        action="store_true",
        help="start in resource priority mode",
    )
    run.add_argument(
        "--no-consumables",
        action="store_true",
        help="start with HUD consumable auto-use disabled (F4 toggles)",
    )
    run.add_argument(
        "--no-use-unknown",
        action="store_true",
        dest="no_consumables",
        help=argparse.SUPPRESS,
    )
    run.set_defaults(func=cmd_run, topmost=True)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    if argv is None:
        argv = sys.argv[1:]
    args = parser.parse_args(argv or ["run"])
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
