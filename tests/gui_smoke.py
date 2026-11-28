import tempfile
import tkinter as tk
from pathlib import Path
from main import CircuitShift
from engine import Game
from storage import Storage

with tempfile.TemporaryDirectory() as temp:
    root = tk.Tk()
    app = CircuitShift(root, Storage(Path(temp) / 'save.json'))
    app.start(Game('Normal', 123))
    root.update()
    assert app.geometry is not None
    assert len(app.canvas.find_all()) > 49
    app.hint()
    assert app.game.hints == 1
    app.undo()
    app.redo()
    app.toggle_pause()
    elapsed = app.game.elapsed
    app.turn(0, 1)
    assert app.paused and app.game.elapsed == elapsed
    app.toggle_pause()
    app.help()
    root.update()
    for widget in root.winfo_children():
        if isinstance(widget, tk.Toplevel):
            root.tk.call(widget.protocol('WM_DELETE_WINDOW'))
    app.show_records()
    root.update()
    for widget in root.winfo_children():
        if isinstance(widget, tk.Toplevel):
            root.tk.call(widget.protocol('WM_DELETE_WINDOW'))
    while not app.game.analysis.solved:
        app.hint()
    assert app.game.recorded
    app.close()
    print('GUI smoke test passed')
