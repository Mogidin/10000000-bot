# 10000000

Automated match-3 bot for **10000000** on Windows. It captures the game window, recognizes the 8x7 board, picks the highest-scoring line shift, and performs it with mouse drags. An always-on-top HUD shows the active modes and hotkeys.

| HUD | Run record |
|---|---|
| ![HUD](src/misc/demo.png) | ![Run record](src/misc/win.png) |

## Features

- Finds the game window by title `10000000` and waits for it to appear.
- Captures the client area and recognizes the board using templates from `assets/tiles.json`.
- Supports wildcard tiles (`star`) in match detection.
- Detects the border state (green/red/unknown) and switches the active priority profile automatically: green = `resource`, red = `default`.
- Keeps manual F6/F7 priority override until the detected border changes.
- Uses 4 HUD consumable slots (F4 toggle), clicking ready slots only in red-border context with cooldown.
- Searches every row and column shift, scores matches by length and tile category, and applies the selected priority profile.
- Verifies that each move was applied, retries failed drags, and excludes moves that do not change the board.
- Pauses and dims the HUD when the board stays unrecognized.
- Includes dry-run, live capture, calibration, and template-labeling tools.

## Requirements

- Windows 10 or 11.
- The game running in a window whose client area is titled `10000000`.
- `10kk.exe` and the `assets` folder in the same directory:
  - `assets/calibration.json`
  - `assets/tiles.json`
- If the game runs elevated, start the bot elevated as well.

The bot was developed and tested with a **1024x768** game client area. See [Other resolutions](#other-resolutions) if you use a different size.

## Quick start

1. Start the game and open the match-3 board.
2. Keep `10kk.exe` next to the `assets` folder.
3. Run:

   ```bat
   10kk.exe
   ```

   No arguments is the same as `10kk.exe run`.

4. If the game window is not open yet, the bot prints a waiting message and checks every 3 seconds.
5. The HUD appears near the top of the game window. Use the hotkeys below to pause, stop, or switch priorities.

The bot brings the game window to the foreground and moves the real mouse cursor while dragging. Avoid using the mouse while it is playing.

## Hotkeys

| Key | Action |
|---|---|
| `F4` | Toggle automatic use of 4 HUD consumable slots |
| `F6` | Toggle resource priority (manual override) |
| `F7` | Toggle key priority (manual override) |
| `F8` | Pause for 3 seconds; press again to stop |

`F6` and `F7` switch the active priority mode. Border detection can also switch the base profile (green -> resource, red -> default); when the detected border changes, the manual override is cleared. Pressing `F8` while the HUD is dimmed stops the bot.

## Run modes

| Command | Purpose |
|---|---|
| `10kk.exe run` | Full control loop (default when no command is given). |
| `10kk.exe dry-run` | Analyze one screenshot and print the best move without sending input. |
| `10kk.exe capture` | Save a screenshot of the live game client. |
| `10kk.exe calibrate` | Detect and save board geometry, then draw an overlay. |
| `10kk.exe bootstrap` | Cluster board tiles and build a contact sheet for labeling. |
| `10kk.exe label` | Assign tile names and categories to clusters. |

Use `10kk.exe --help` or `10kk.exe <command> --help` for the full argument list.

### `run` options

| Option | Description |
|---|---|
| `--templates PATH` | Tile templates file (default `assets/tiles.json`). |
| `--dry` | Choose moves but do not drag. |
| `--max-moves N` | Stop after `N` applied moves (default `0`, unlimited). |
| `--min-confidence F` | Reject matches below this confidence (default `0.0`, off). |
| `--unknown-distance F` | Distance threshold for unknown tile classification (default `0.75`). |
| `--context MODE` | Border context override: `auto`, `green`, `red`, `unknown` (default `auto`). |
| `--no-consumables` | Start with HUD consumable auto-use disabled. |
| `--consumable-delay F` | Delay after a consumable click in seconds (default `0.15`). |
| `--post-delay F` | Delay after each move in seconds (default `0.1`). |
| `--key-priority` | Start in key priority mode. |
| `--resource-priority` | Start in resource priority mode. |
| `--topmost` | Keep the game window always on top. |
| `--verbose` | Print recognized boards and context details. |

`--key-priority` and `--resource-priority` are mutually exclusive.

### Other command options

| Command | Options |
|---|---|
| `dry-run` | `--image PATH` (default `board.png`), `--templates PATH`, `--min-confidence F`, `--unknown-distance F`, `--context MODE`, `--key-priority`, `--resource-priority`, `--show-consumables` |
| `capture` | `--out PATH` (default `out/frame.png`) |
| `calibrate` | `--image PATH` (default `board.png`), `--detect` (auto-detect instead of using screenshot defaults) |
| `bootstrap` | `--images PATH...` (default `board.png`), `--clusters N` (default `8`), `--templates PATH`, `--sheet PATH` |
| `label` | `--map "0=name:category,..."`, `--templates PATH` |

## Configuration

### Board geometry: `assets/calibration.json`

| Field | Meaning | Default |
|---|---|---|
| `left` | Board left edge inside the client area, in pixels | `296` |
| `top` | Board top edge inside the client area, in pixels | `139` |
| `cell` | Tile pitch and size, in pixels | `88` |
| `cols` | Board columns | `8` |
| `rows` | Board rows | `7` |

`10kk.exe calibrate` writes this file and produces `out/calibration_overlay.png` next to the exe.

### Tile templates: `assets/tiles.json`

Each cluster stores a label, category, centroid, and radius. Categories drive priority scoring:

| Label | Category |
|---|---|
| `wand` | `attack` |
| `sword` | `attack` |
| `shield` | `defence` |
| `key` | `key` |
| `chest` | `resource` |
| `wood` | `resource` |
| `stone` | `resource` |
| `star` | `wildcard` |

### Priority profiles

| Mode | attack | defence | resource | key |
|---|---|---|---|---|
| `default` | 20 | 15 | 1 | 1 |
| `key` | 1 | 1 | 10 | 20 |
| `resource` | 1 | 1 | 20 | 1 |

`default` is also the red-border base profile. `resource` is the green-border base profile.

### Match length weights

| Match length | Weight |
|---|---|
| 3 | 1.0 |
| 4 | 2.5 |
| 5 | 6.0 |
| 6 | 14.0 |
| 7 | 30.0 |
| 8 | 60.0 |

Matches longer than 8 continue to double in value.

### Advanced constants

The current defaults are compiled into the exe; they are listed in `src/config.py` for reference.

| Constant | Default | Meaning |
|---|---|---|
| `WINDOW_TITLE` | `10000000` | Game window title. |
| `WINDOW_WAIT_INTERVAL` | `3.0` s | Window search interval. |
| `CAPTURE_INTERVAL` | `0.05` s | Delay between capture iterations. |
| `STABILITY_TIMEOUT` | `1.5` s | Maximum wait for a stable board. |
| `POST_MOVE_DELAY` | `0.1` s | Default delay after a move. |
| `MOVE_RETRIES` | `2` | Retries for a drag that did not apply. |
| `UNKNOWN_DISTANCE` | `0.75` | Default unknown-cell distance threshold. |
| `UNKNOWN_MAX_CELLS` | `8` | Unknown count that marks the board as unrecognized. |
| `UNKNOWN_BOARD_PAUSE` | `2.0` s | Pause after repeated unrecognized frames. |
| `CONSUMABLE_CLICK_DELAY` | `0.15` s | Delay after a consumable click. |
| `CONSUMABLE_COOLDOWN` | `1.0` s | Per-slot consumable cooldown. |
| `F8_PAUSE_DURATION` | `3.0` s | Duration of the `F8` pause. |
| `HUD_REFRESH` | `0.1` s | HUD refresh interval. |

## Other resolutions

The bot captures the game client area, so the window position on screen does not matter, but the board geometry must match. The defaults and the shipped templates were made for a **1024x768** client area with a cell size of 88 pixels.

For another resolution, prepare the bot as follows:

1. Open the board and capture a frame:

   ```bat
   10kk.exe capture --out board.png
   ```

   This uses the same client-area capture as the bot.

2. Recalibrate the board:

   ```bat
   10kk.exe calibrate --detect
   ```

   Open `out/calibration_overlay.png` next to the exe and confirm that the cyan grid lines up with the tiles.

3. If auto-detection fails, edit `assets/calibration.json` manually. Coordinates are relative to the client area. Set `left` and `top` to the board's top-left corner, set `cell` to the tile pitch, and keep `cols = 8`, `rows = 7`. Auto-detection assumes the standard 8x7 board and only accepts a cell size between 60 and 120 pixels.

4. If the board is recognized but many cells show `?`, rebuild the templates at the new scale:

   ```bat
   10kk.exe bootstrap --clusters 8
   10kk.exe label --map "0=wand:attack,1=shield:defence,2=key:key,3=sword:attack,4=chest:resource,5=wood:resource,6=stone:resource,7=star:wildcard"
   ```

   By default `bootstrap` uses `board.png`. For a more stable template set, capture a few different boards and pass them explicitly:

   ```bat
   10kk.exe bootstrap --images board1.png board2.png --clusters 8
   ```

   Use the cluster IDs shown on `out/contact_sheet.png`, and correct the labels or categories if needed.

5. Verify the result:

   ```bat
   10kk.exe dry-run
   ```

   Fine-tune with `--unknown-distance` (roughly 0.6 to 0.9) and `--min-confidence` if cells are misclassified.

## How it works

1. The bot grabs the client area and splits the board into cells.
2. Each cell is matched against `assets/tiles.json`; wildcard `star` tiles can complete color matches.
3. The bot detects the border state (green/red/unknown) and selects the active priority profile (with optional F6/F7 manual override).
4. Every possible row and column shift is simulated and scored using match length, tile category weights, and the active profile.
5. The best move is performed as a mouse drag; the bot waits for the board to stabilize and verifies the change.
6. Failed drags are retried and then excluded; repeated unrecognized boards trigger a short pause.
7. When consumables are enabled in red-border context, the bot clicks ready HUD consumable slots instead of board cells.
