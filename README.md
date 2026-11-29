
# CircuitShift

A lightweight circuit puzzle game built with Python and Tkinter. Rotate tiles, reconnect circuits, restore power to the grid, and challenge yourself to solve puzzles in fewer moves.

![CircuitShift gameplay](assets/gameplay.png)

## Play

Requires Python 3.9+ with Tkinter. No external Python packages are required.

```bash
git clone https://github.com/b8mi/CircuitShift.git
cd CircuitShift
python main.py
```

On Debian/Ubuntu, install `python3-tk` if Tkinter is missing. On Windows, Tkinter is included with the standard Python installer.

## Rules

The star represents the power source. Rotate the tiles until every tile receives power and no wire ends are left disconnected.

There is no time limit, but solving puzzles faster and using fewer moves earns a higher score.

## Controls

| Control | Action |
| --- | --- |
| Left click / Space | Rotate clockwise |
| Right click / Enter | Rotate counterclockwise |
| Arrow keys | Select tile |
| Z / Ctrl+Z | Undo |
| Y / Ctrl+Y | Redo |
| H | Apply hint |
| R | Restart current puzzle |
| T | Switch dark/light theme |
| P / Esc | Pause or resume |

## Features

- Four board sizes: 5×5, 7×7, 9×9 and 11×11.
- Randomly generated, solvable circuit puzzles.
- Daily 7×7 puzzle challenge.
- Animated electrical pulses and live connection tracking.
- Optional markers for disconnected wire ends.
- Undo and redo functionality.
- Hints for difficult puzzles.
- Live timer and move counter.
- Personal best move tracking for each difficulty.
- Separate personal records for daily puzzles.
- Notifications when a personal move record is beaten.
- Restart button to retry the same puzzle.
- Dark and light themes with automatically saved preferences.
- Local high scores and leaderboards.
- Automatic progress saving and resuming.
- Responsive layout with mouse and keyboard support.

## Personal Bests

CircuitShift records the fewest moves you have used to complete a puzzle.

Personal records are tracked separately for each difficulty and daily challenge. Restart a puzzle to attempt a better solution without losing your previous records.

Move records are stored independently of high scores.

## Restarting a Puzzle

Click the Restart button or press R to restore the current puzzle to its original arrangement.

Restarting resets:

- Move counter
- Timer
- Hints used
- Undo and redo history

Your personal records and high scores remain unchanged.

## Themes

CircuitShift supports two visual themes:

- Dark: The original neon-inspired appearance.
- Light: A brighter interface with contrasting circuit colors.

Click the theme button or press T to switch between themes at any time.

Your selected theme is saved automatically, and switching themes does not interrupt your puzzle.

## Scoring

Your final score depends on the board size, number of moves, elapsed time and hints used.

```python
max(0, tiles * 120 - moves * 12 - seconds * 2 - hints * 100)
```

Undo and redo actions count as moves. Hints count as moves and include an additional score penalty.

Progress, preferences, high scores and personal records are stored locally in:

```text
~/.circuitshift/save.json
```

## How It Works

Each circuit tile uses a four-bit mask to represent its connections.

A randomized spanning tree generates a connected circuit, with additional edges creating branches and cycles. The tiles are then rotated to scramble the board.

The engine uses breadth-first search (BFS) to determine which tiles receive power and identify disconnected wire ends.

Every generated puzzle has at least one valid solution, although multiple solutions may exist.

## Project Structure

```text
CircuitShift/
├── main.py              Interface and application controller
├── engine.py            Puzzle generation and game logic
├── storage.py           Local saves and personal records
├── assets/              Gameplay screenshots
├── tests/               Engine and interface tests
└── .github/workflows/   Continuous integration
```

## Tests

Run the test suite:

```bash
python -m unittest discover -s tests -v
```

Run the graphical interface smoke test:

```bash
python -m tests.gui_smoke
```

On Linux with Xvfb:

```bash
xvfb-run -a python -m tests.gui_smoke
```

## Feedback and Contributions

Suggestions, bug reports and feature requests are welcome.

Feel free to open an issue, start a discussion or submit a pull request.

https://github.com/b8mi/CircuitShift/discussions
