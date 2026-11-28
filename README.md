# CircuitShift

A lightweight, neon-styled circuit puzzle built with Python and Tkinter. Rotate the tiles, restore power to the grid, and try to beat your best score.

![CircuitShift gameplay](assets/gameplay.png)

## Play

Requires Python 3.9+ with Tkinter. No pip dependencies.

```bash
python main.py
```

On Debian/Ubuntu, install `python3-tk` if Tkinter is missing. On Windows, the standard Python installer includes Tkinter by default.

## Rules

The star is the power source. Rotate each tile until every tile is connected to it and there are no unmatched wire ends. Mint wires have power; blue-gray wires are disconnected; pink dots mark open ends. There is no time limit, but faster solutions score higher.

| Control | Action |
| --- | --- |
| Left click / Space | Rotate clockwise |
| Right click / Enter | Rotate counterclockwise |
| Arrow keys | Select tile |
| Z / Ctrl+Z | Undo |
| Y / Ctrl+Y | Redo |
| H | Apply hint |
| P / Esc | Pause / resume |

## Features

- Four board sizes: 5×5, 7×7, 9×9 and 11×11.
- Random, solvable grids with branching circuits and cycles.
- A deterministic daily 7×7 challenge based on the local calendar date.
- Animated electrical pulses, live connection tracking and optional leak markers.
- Undo/redo, hints, a timer, local records and automatic save/resume.
- Responsive board layout and mouse/keyboard input.

## Scoring

A completed puzzle awards `max(0, tiles * 120 - moves * 12 - seconds * 2 - hints * 100)` points. Undo and redo count as moves; a hint counts as a move plus an additional penalty. Records are stored locally in `~/.circuitshift/save.json`. The daily leaderboard keeps the best attempt per daily seed. Free-play scores are comparable within each difficulty.

## How it works

Each tile stores a four-bit direction mask. The generator builds a randomized spanning tree from the center, adds extra edges, then rotates the resulting tile masks. The engine traverses mutually connected edges using breadth-first search, detects unmatched ends, and accepts any fully powered, leak-free arrangement. Every generated board has at least one solution; uniqueness is not guaranteed. Hints use the original generated arrangement.

```text
CircuitShift/
├── main.py              Tkinter UI and application controller
├── engine.py            Generation, bitmask rotation, connectivity and history
├── storage.py           Local JSON persistence and records
├── assets/              Gameplay screenshot
├── tests/               Engine and desktop smoke tests
└── .github/workflows/   Continuous integration
```

## Tests

```bash
python -m unittest discover -s tests -v
```

The suite checks 400 generated boards across all sizes, 100 hint-driven solutions, rotations, history, persistence, and daily records. For the desktop smoke test, run `python -m tests.gui_smoke` on a graphical desktop, or `xvfb-run -a python -m tests.gui_smoke` on Linux with Xvfb installed.
