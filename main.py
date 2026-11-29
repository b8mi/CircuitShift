import hashlib
import math
import time
import tkinter as tk
from datetime import date
from tkinter import messagebox

from engine import Game, SIZES, DIRECTIONS
from storage import Storage

BG = '#09111f'
PANEL = '#101d30'
TILE = '#14253b'
POWER = '#163b41'
TEXT = '#e9f5ff'
MUTED = '#8ca6c1'
ACCENT = '#59f5c3'
BLUE = '#63b9ff'
RED = '#ff829a'
FONT = 'Segoe UI'


def daily_seed(day):
    return int.from_bytes(hashlib.sha256(f'CircuitShift-v1:{day}'.encode()).digest()[:8], 'big')


def clock_text(seconds):
    minutes, seconds = divmod(int(seconds), 60)
    return f'{minutes:02}:{seconds:02}'


class CircuitShift:
    def __init__(self, root, storage=None):
        self.root = root
        self.storage = storage or Storage()
        self.game = self.storage.restore() or Game()
        self.selected = self.game.source
        self.paused = False
        self.last_tick = time.monotonic()
        self.last_save = self.last_tick
        self.phase = 0
        self.hint_tile = None
        self.hint_until = 0
        self.notice = ''
        self.notice_until = 0
        self.geometry = None
        self.new_move_record = False
        self.leaks = tk.BooleanVar(value=bool(self.storage.data['settings'].get('leaks', True)))
        self.difficulty = tk.StringVar(value=self.game.difficulty)
        self.root.title('CircuitShift | Connect the grid')
        self.root.configure(bg=BG)
        self.root.geometry('920x790')
        self.root.minsize(700, 640)
        self.build()
        self.bind_keys()
        self.root.protocol('WM_DELETE_WINDOW', self.close)
        self.refresh()
        self.tick()

    def label(self, parent, text='', size=12, color=TEXT, bold=False, bg=PANEL, **kwargs):
        return tk.Label(parent, text=text, font=(FONT, size, 'bold' if bold else 'normal'), fg=color, bg=bg, **kwargs)

    def button(self, parent, text, command, primary=False):
        return tk.Button(parent, text=text, command=command, font=(FONT, 10, 'bold'), bg=ACCENT if primary else TILE, fg=BG if primary else TEXT, activebackground=BLUE, activeforeground=BG, relief='flat', bd=0, padx=12, pady=8, cursor='hand2', highlightthickness=0, disabledforeground=MUTED)

    def build(self):
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill='x', padx=24, pady=(18, 10))
        title = tk.Frame(header, bg=BG)
        title.pack(side='left')
        self.label(title, 'CIRCUIT / SHIFT', 24, ACCENT, True, BG).pack(anchor='w')
        self.label(title, 'ROTATE  /  CONNECT  /  RECHARGE', 9, MUTED, True, BG).pack(anchor='w')
        self.button(header, 'How to play', self.help).pack(side='right', padx=(8, 0))
        self.button(header, 'Records', self.show_records).pack(side='right')
        toolbar = tk.Frame(self.root, bg=PANEL, padx=12, pady=10)
        toolbar.pack(fill='x', padx=24, pady=(0, 10))
        self.mode_label = self.label(toolbar, '', 10, BLUE, True)
        self.mode_label.pack(side='left', padx=(0, 10))
        menu = tk.OptionMenu(toolbar, self.difficulty, *SIZES)
        menu.configure(bg=TILE, fg=TEXT, activebackground=BLUE, activeforeground=BG, relief='flat', bd=0, highlightthickness=0, font=(FONT, 10), width=8)
        menu['menu'].configure(bg=PANEL, fg=TEXT, activebackground=BLUE, activeforeground=BG)
        menu.pack(side='left')
        self.button(toolbar, 'New game', self.new_free, True).pack(side='left', padx=8)
        self.button(toolbar, 'Daily', self.new_daily).pack(side='left')
        self.pause_button = self.button(toolbar, 'Pause', self.toggle_pause)
        self.pause_button.pack(side='right')
        tk.Checkbutton(toolbar, text='Show leaks', variable=self.leaks, command=self.toggle_leaks, bg=PANEL, fg=MUTED, selectcolor=TILE, activebackground=PANEL, activeforeground=TEXT, font=(FONT, 10), highlightthickness=0).pack(side='right', padx=8)
        stats = tk.Frame(self.root, bg=BG)
        stats.pack(fill='x', padx=24, pady=(0, 8))
        self.values = {}
        for key, title in [('power', 'POWERED'), ('moves', 'MOVES'), ('time', 'TIME'), ('hints', 'HINTS'), ('best', 'BEST SCORE'), ('best_moves', 'BEST MOVES')]:
            box = tk.Frame(stats, bg=PANEL, padx=10, pady=6)
            box.pack(side='left', fill='x', expand=True, padx=2)
            self.label(box, title, 9, MUTED, True).pack(anchor='w')
            self.values[key] = self.label(box, '--', 18, ACCENT if key in ('power', 'best_moves') else TEXT, True)
            self.values[key].pack(anchor='w')
        self.canvas = tk.Canvas(self.root, bg=BG, highlightthickness=0, cursor='hand2', takefocus=True)
        self.canvas.pack(fill='both', expand=True, padx=24)
        self.canvas.bind('<Configure>', lambda event: self.draw())
        self.canvas.bind('<Button-1>', lambda event: self.click(event, 1))
        self.canvas.bind('<Button-3>', lambda event: self.click(event, -1))
        self.canvas.bind('<Button-2>', lambda event: self.click(event, -1))
        footer = tk.Frame(self.root, bg=BG)
        footer.pack(fill='x', padx=24, pady=(8, 18))
        self.undo_button = self.button(footer, 'Undo  Z', self.undo)
        self.undo_button.pack(side='left')
        self.redo_button = self.button(footer, 'Redo  Y', self.redo)
        self.redo_button.pack(side='left', padx=6)
        self.hint_button = self.button(footer, 'Hint  H', self.hint)
        self.hint_button.pack(side='left')
        self.button(footer, 'Restart  R', self.restart).pack(side='left', padx=6)
        self.status = self.label(footer, '', 10, MUTED, False, BG, anchor='e', justify='right')
        self.status.pack(side='right', fill='x', expand=True, padx=(8, 0))
        self.canvas.focus_set()

    def bind_keys(self):
        bindings = {'<Up>': lambda: self.select(-1, 0), '<Down>': lambda: self.select(1, 0), '<Left>': lambda: self.select(0, -1), '<Right>': lambda: self.select(0, 1), '<space>': lambda: self.turn(self.selected, 1), '<Return>': lambda: self.turn(self.selected, -1), '<z>': self.undo, '<y>': self.redo, '<h>': self.hint, '<r>': self.restart, '<R>': self.restart, '<p>': self.toggle_pause, '<Escape>': self.toggle_pause, '<Control-z>': self.undo, '<Control-y>': self.redo}
        for key, action in bindings.items():
            self.root.bind(key, lambda event, fn=action: self.key_action(fn))

    def key_action(self, action):
        action()
        return 'break'

    def select(self, dr, dc):
        if self.paused:
            return
        row, col = divmod(self.selected, self.game.size)
        self.selected = ((row + dr) % self.game.size) * self.game.size + (col + dc) % self.game.size
        self.draw()

    def click(self, event, turns):
        if self.geometry is None or self.paused:
            return
        x, y, cell = self.geometry
        col = math.floor((event.x - x) / cell)
        row = math.floor((event.y - y) / cell)
        if 0 <= row < self.game.size and 0 <= col < self.game.size:
            self.selected = row * self.game.size + col
            self.canvas.focus_set()
            self.turn(self.selected, turns)
            self.draw()

    def advance_clock(self):
        now = time.monotonic()
        if not self.paused and not self.game.analysis.solved:
            self.game.elapsed += max(0.0, now - self.last_tick)
        self.last_tick = now

    def change(self, action):
        if self.paused or self.game.analysis.solved:
            return False
        self.advance_clock()
        changed = action()
        if changed:
            self.after_move()
        return changed

    def turn(self, index, turns):
        self.change(lambda: self.game.turn(index, turns))

    def undo(self):
        self.change(self.game.undo)

    def redo(self):
        self.change(self.game.redo)

    def hint(self):
        if self.paused or self.game.analysis.solved:
            return
        self.advance_clock()
        index = self.game.hint()
        if index is not None:
            self.selected = index
            self.hint_tile = index
            self.hint_until = time.monotonic() + 2
            self.flash('Hint applied · score penalty')
            self.after_move()

    def current_best_moves(self):
        return self.storage.best_moves(self.game.difficulty, self.game.mode, self.game.seed)

    def after_move(self):
        if self.game.analysis.solved:
            previous = self.current_best_moves()
            self.storage.record(self.game, date.today().isoformat())
            self.new_move_record = not (previous is not None and self.game.moves >= previous) and self.current_best_moves() == self.game.moves
            if self.new_move_record:
                self.flash(f'New move record: {self.game.moves} moves!', 3600)
            else:
                self.flash('Grid restored! Score: ' + str(self.game.score), 3600)
        self.save()
        self.refresh()

    def flash(self, message, seconds=3):
        self.notice = message
        self.notice_until = time.monotonic() + seconds

    def toggle_leaks(self):
        self.storage.data['settings']['leaks'] = self.leaks.get()
        self.save()
        self.draw()

    def toggle_pause(self):
        if self.game.analysis.solved:
            return
        self.advance_clock()
        self.paused = not self.paused
        self.last_tick = time.monotonic()
        self.save()
        self.refresh()

    def confirm_new(self, restarting=False):
        if self.game.analysis.solved or self.game.moves == 0:
            return True
        was_paused = self.paused
        self.advance_clock()
        self.paused = True
        title = 'Restart puzzle' if restarting else 'New puzzle'
        message = 'Restart the current puzzle? Your progress will be reset.' if restarting else 'Replace your current puzzle? Its progress will be lost.'
        answer = messagebox.askyesno(title, message, parent=self.root)
        self.paused = was_paused
        self.last_tick = time.monotonic()
        return answer

    def start(self, game):
        self.game = game
        self.selected = game.source
        self.difficulty.set(game.difficulty)
        self.paused = False
        self.last_tick = time.monotonic()
        self.last_save = self.last_tick
        self.hint_tile = None
        self.hint_until = 0
        self.notice = ''
        self.notice_until = 0
        self.new_move_record = False
        self.save()
        self.refresh()
        self.canvas.focus_set()

    def restart(self):
        if self.confirm_new(restarting=True):
            self.start(Game(self.game.difficulty, self.game.seed, self.game.mode))
            self.flash('Puzzle restarted')
            self.refresh()

    def new_free(self):
        if self.confirm_new():
            self.start(Game(self.difficulty.get()))

    def new_daily(self):
        seed = daily_seed(date.today().isoformat())
        if self.game.mode == 'Daily' and self.game.seed == seed and not self.game.analysis.solved:
            self.flash('You are already playing today’s puzzle')
            self.refresh()
            return
        if self.confirm_new():
            self.start(Game('Normal', seed, 'Daily'))

    def save(self):
        self.storage.data['settings']['difficulty'] = self.game.difficulty
        if not self.storage.save(self.game):
            self.flash('Could not save progress')

    def refresh(self):
        state = self.game.analysis
        self.values['power'].configure(text=f'{len(state.powered)}/{len(self.game.board)}')
        self.values['moves'].configure(text=str(self.game.moves))
        self.values['hints'].configure(text=str(self.game.hints))
        self.values['time'].configure(text=clock_text(self.game.elapsed))
        scores = [r['score'] for r in self.storage.data['records'] if r['difficulty'] == self.game.difficulty and r['mode'] == self.game.mode]
        self.values['best'].configure(text=str(max(scores, default=0)))
        best = self.current_best_moves()
        self.values['best_moves'].configure(text='--' if best is None else str(best))
        self.mode_label.configure(text=f'{self.game.mode.upper()} / {self.game.size}×{self.game.size}')
        locked = self.paused or state.solved
        self.undo_button.configure(state='normal' if self.game.history and not locked else 'disabled')
        self.redo_button.configure(state='normal' if self.game.future and not locked else 'disabled')
        self.hint_button.configure(state='disabled' if locked else 'normal')
        self.pause_button.configure(text='Resume' if self.paused else 'Pause', state='disabled' if state.solved else 'normal')
        self.update_status(state)
        self.draw()

    def update_status(self, state):
        if self.paused:
            message = 'Paused'
        elif time.monotonic() < self.notice_until:
            message = self.notice
        elif state.solved:
            message = f'Complete!  +{self.game.score} points'
        else:
            message = f'{len(state.leaks)} open ends  ·  {state.connections} links'
        self.status.configure(text=message, fg=ACCENT if state.solved else MUTED)

    def draw(self):
        c = self.canvas
        c.delete('all')
        width, height = c.winfo_width(), c.winfo_height()
        size = self.game.size
        cell = min((width - 22) / size, (height - 22) / size)
        if cell < 5:
            self.geometry = None
            return
        x, y = (width - cell * size) / 2, (height - cell * size) / 2
        self.geometry = x, y, cell
        state = self.game.analysis
        c.create_rectangle(x - 7, y - 7, x + size * cell + 7, y + size * cell + 7, fill=PANEL, outline='#28415b', width=1)
        for index, mask in enumerate(self.game.board):
            row, col = divmod(index, size)
            left, top = x + col * cell, y + row * cell
            cx, cy = left + cell / 2, top + cell / 2
            powered = index in state.powered
            selected = index == self.selected
            hinted = index == self.hint_tile and time.monotonic() < self.hint_until
            edge = '#e9d279' if hinted else BLUE if selected else '#234158' if powered else '#1b3048'
            c.create_rectangle(left + 2, top + 2, left + cell - 2, top + cell - 2, fill=POWER if powered else TILE, outline=edge, width=2 if selected or hinted else 1)
            color = ACCENT if powered else '#557b9e'
            for bit, dr, dc, _ in DIRECTIONS:
                if not mask & bit:
                    continue
                ex, ey = cx + dc * cell / 2, cy + dr * cell / 2
                if powered:
                    c.create_line(cx, cy, ex, ey, fill='#235d57', width=max(4, cell * .15), capstyle='round')
                c.create_line(cx, cy, ex, ey, fill=color, width=max(2, cell * .065), capstyle='round')
                if self.leaks.get() and (index, bit) in state.leaks:
                    lx, ly = cx + dc * cell * .38, cy + dr * cell * .38
                    radius = max(2, cell * .055)
                    c.create_oval(lx - radius, ly - radius, lx + radius, ly + radius, fill=RED, outline='')
                elif powered:
                    progress = ((self.phase / 24) + index * .037) % 1
                    px, py = cx + dc * cell * .43 * progress, cy + dr * cell * .43 * progress
                    radius = max(1, cell * .023)
                    c.create_oval(px - radius, py - radius, px + radius, py + radius, fill='#effff9', outline='')
            radius = max(3, cell * (.16 if index == self.game.source else .085))
            c.create_oval(cx - radius, cy - radius, cx + radius, cy + radius, fill=BG if index == self.game.source else color, outline=color, width=max(1, cell * .035))
            if index == self.game.source:
                c.create_text(cx, cy, text='✦', fill=ACCENT, font=(FONT, max(8, int(cell * .19)), 'bold'))
        if self.paused or state.solved:
            self.overlay(width, height, state.solved)

    def overlay(self, width, height, solved):
        c = self.canvas
        c.create_rectangle(0, 0, width, height, fill=BG, stipple='gray50', outline='')
        cx, cy = width / 2, height / 2
        half = min(190, width / 2 - 12)
        c.create_rectangle(cx - half, cy - 93, cx + half, cy + 93, fill=PANEL, outline=ACCENT if solved else BLUE, width=2)
        c.create_text(cx, cy - 55, text='GRID RESTORED' if solved else 'PAUSED', fill=ACCENT if solved else TEXT, font=(FONT, 22, 'bold'))
        c.create_text(cx, cy - 20, text=f'{self.game.score:,} points  /  {clock_text(self.game.elapsed)}' if solved else 'Your progress is saved.', fill=MUTED, font=(FONT, 12))
        if solved:
            best = self.current_best_moves()
            best_text = '--' if best is None else str(best)
            summary = f'{self.game.moves} moves  /  Best: {best_text}'
            if self.new_move_record:
                summary = f'New personal best! {self.game.moves} moves'
            c.create_text(cx, cy + 10, text=summary, fill=ACCENT if self.new_move_record else TEXT, font=(FONT, 11, 'bold'))
        c.create_text(cx, cy + 49, text='Press R to retry or start a new puzzle' if solved else 'Press P or Resume to continue', fill=TEXT, font=(FONT, 11))

    def tick(self):
        self.advance_clock()
        now = time.monotonic()
        if now - self.last_save >= 5:
            if not self.paused and not self.game.analysis.solved:
                self.save()
            self.last_save = now
        self.phase = (self.phase + 1) % 24
        self.values['time'].configure(text=clock_text(self.game.elapsed))
        self.update_status(self.game.analysis)
        if not self.paused:
            self.draw()
        self.root.after(85, self.tick)

    def modal(self, title, size):
        was_paused = self.paused
        self.advance_clock()
        self.paused = True
        self.refresh()
        window = tk.Toplevel(self.root)
        window.title(title)
        window.configure(bg=PANEL)
        window.geometry(size)
        window.transient(self.root)
        window.grab_set()

        def dismiss():
            window.destroy()
            self.paused = was_paused
            self.last_tick = time.monotonic()
            self.refresh()
            self.canvas.focus_set()

        window.protocol('WM_DELETE_WINDOW', dismiss)
        window.bind('<Escape>', lambda event: dismiss())
        return window, dismiss

    def help(self):
        window, dismiss = self.modal('How to play', '470x530')
        self.label(window, 'CONNECT THE GRID', 20, ACCENT, True).pack(anchor='w', padx=20, pady=(20, 12))
        instructions = [('Goal', 'Connect every tile to the central star with no open circuit ends.'), ('Rotate', 'Left click / Space: clockwise. Right click / Enter: counterclockwise.'), ('Navigate', 'Arrow keys move the selection. Z undoes, Y redoes, H gives a hint.'), ('Restart', 'Press R or click Restart to retry the same puzzle from the beginning.'), ('Score', 'Fewer moves, hints and seconds earn more points. Undo and redo count as moves.'), ('Best moves', 'Personal bests are saved separately for each free-play difficulty and each daily puzzle. Hints count as moves.'), ('Daily', 'One deterministic 7×7 puzzle per local calendar date.')]
        for heading, body in instructions:
            self.label(window, heading, 11, BLUE, True).pack(anchor='w', padx=20)
            self.label(window, body, 10, TEXT, wraplength=420, justify='left').pack(anchor='w', padx=20, pady=(0, 8))
        self.button(window, 'Back to game', dismiss, True).pack(pady=8)

    def show_records(self):
        window, dismiss = self.modal('Local records', '580x490')
        self.label(window, 'HIGH SCORES', 20, ACCENT, True).pack(anchor='w', padx=18, pady=(16, 8))
        best_panel = tk.Frame(window, bg=PANEL)
        best_panel.pack(fill='x', padx=18, pady=(0, 8))
        for difficulty in SIZES:
            best = self.storage.best_moves(difficulty)
            self.label(best_panel, f'{difficulty}: {best if best is not None else "--"}', 10, ACCENT, True).pack(side='left', padx=(0, 12))
        seed = daily_seed(date.today().isoformat())
        daily = self.storage.best_moves('Normal', 'Daily', seed)
        self.label(window, f'Fewest moves today (Daily): {daily if daily is not None else "--"}', 10, MUTED, True).pack(anchor='w', padx=18, pady=(0, 8))
        filter_var = tk.StringVar(value='All')
        filter_menu = tk.OptionMenu(window, filter_var, 'All', *SIZES, 'Daily')
        filter_menu.pack(anchor='w', padx=18)
        area = tk.Text(window, bg=BG, fg=TEXT, font=('Consolas', 10), relief='flat', height=14, wrap='none', padx=10, pady=10)
        area.pack(fill='both', expand=True, padx=18, pady=10)

        def populate(*args):
            chosen = filter_var.get()
            records = [r for r in self.storage.data['records'] if chosen == 'All' or (r['mode'] == 'Daily' if chosen == 'Daily' else r['difficulty'] == chosen)]
            area.configure(state='normal')
            area.delete('1.0', 'end')
            area.insert('end', f'{"MODE":<13}{"SCORE":>7}{"MOVES":>7}{"TIME":>8}  DATE\n' + '-' * 50 + '\n')
            for record in records[:100]:
                label = record['mode'] if record['mode'] == 'Daily' else record['difficulty']
                area.insert('end', f'{label:<13}{record["score"]:>7}{record["moves"]:>7}{clock_text(record["seconds"]):>8}  {record["date"]}\n')
            if not records:
                area.insert('end', 'No completed puzzles yet.\n')
            area.configure(state='disabled')

        filter_var.trace_add('write', populate)
        populate()
        self.button(window, 'Close', dismiss).pack(pady=(0, 12))

    def close(self):
        self.advance_clock()
        self.save()
        self.root.destroy()


def main():
    root = tk.Tk()
    CircuitShift(root)
    root.mainloop()


if __name__ == '__main__':
    main()
