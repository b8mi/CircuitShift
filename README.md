
# CircuitShift

CircuitShift is a simple circuit-based puzzle game made with Python and Tkinter. Rotate tiles, connect wires, and restore electricity across the entire board. Try to complete each puzzle in as few moves as possible.

![CircuitShift gameplay](assets/gameplay.png)

## Getting Started

Requires Python 3.9 or newer with Tkinter. No additional Python libraries are needed.

```bash
git clone https://github.com/b8mi/CircuitShift.git
cd CircuitShift
python main.py
```

If you are using Debian or Ubuntu, you may need to install `python3-tk`. Windows users normally have Tkinter included with Python.

## How to Play

The star marks the main power source. Rotate the tiles until every tile is powered and all wire connections are complete.

Take your time or challenge yourself by completing puzzles faster and using fewer moves to earn a better score.

## Keyboard and Mouse Controls

| Key / Input | Action |
| --- | --- |
| Left click / Space | Rotate clockwise |
| Right click / Enter | Rotate counterclockwise |
| Arrow keys | Navigate between tiles |
| Z / Ctrl+Z | Undo |
| Y / Ctrl+Y | Redo |
| H | Use a hint |
| R | Restart the puzzle |
| T | Change theme |
| P / Esc | Pause or resume |

## Game Features

- Four different board sizes: 5x5, 7x7, 9x9 and 11x11.
- Randomly generated solvable puzzles.
- A new daily 7x7 challenge.
- Animated electrical pulses.
- Real-time tracking of powered tiles.
- Optional disconnected wire indicators.
- Undo and redo support.
- Hints when you get stuck.
- Timer and move counter.
- Fewest-move records for each difficulty.
- Individual records for daily challenges.
- Personal best notifications.
- Restart the current puzzle without generating a new one.
- Dark and light themes.
- Local leaderboards and high scores.
- Automatically saved progress and preferences.
- Mouse and keyboard support.

## Beat Your Personal Best

The game keeps track of your lowest move count for completed puzzles across different difficulty levels.

Daily challenges have their own separate records. You can restart the same puzzle and experiment with different solutions to improve your previous result.

Move records are saved separately from high scores.

## Restarting

Press R or click the Restart button to return the current puzzle to its starting arrangement.

This resets the move counter, timer, hints, and undo/redo history without removing your previous records or generating another puzzle.

## Appearance

Choose between two available themes:

- Dark mode: A darker, neon-inspired circuit board.
- Light mode: A brighter and cleaner appearance.

Switch themes using the interface button or by pressing T.

Your preferred theme is automatically remembered between sessions, and changing it does not reset your progress.

## Score System

Scores are calculated using the board size, moves taken, time spent and hints used.

```python
max(0, tiles * 120 - moves * 12 - seconds * 2 - hints * 100)
```

Undo and redo actions also count as moves. Using hints adds an extra score penalty.

Game progress, scores, personal records and preferences are saved locally at:

```text
~/.circuitshift/save.json
```

## Behind the Game

Each tile is represented using a four-bit mask that determines its wire connections.

Puzzles are created using a randomized spanning tree, with extra edges added to introduce branches and cycles. The tiles are then randomly rotated.

Breadth-first search (BFS) is used to check which tiles are connected to the power source and detect incomplete connections.

Every generated board has at least one valid solution.

## File Structure

```text
CircuitShift/
├── main.py              Game interface and controls
├── engine.py            Puzzle generation and logic
├── storage.py           Saves, scores and records
├── assets/              Game screenshots
├── tests/               Game tests
└── .github/workflows/   Automated testing
```

## Running Tests

Run the available unit tests:

```bash
python -m unittest discover -s tests -v
```

Test the graphical interface:

```bash
python -m tests.gui_smoke
```

For Linux environments using Xvfb:

```bash
xvfb-run -a python -m tests.gui_smoke
```

## Contributions and Suggestions

Have an idea that could improve the game? Found a bug or something that could work better?

Feel free to open a discussion, submit an issue or contribute through a pull request.

https://github.com/b8mi/CircuitShift/discussions
