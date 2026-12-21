import hashlib
import math
import time
import tkinter as tk
from datetime import date
from tkinter import messagebox

from engine import Game, SIZES, DIRECTIONS
from storage import Storage

THEMES = {
    'Dark': {
        'BG': '#09111f', 'PANEL': '#101d30', 'TILE': '#14253b',
        'POWER': '#163b41', 'TEXT': '#e9f5ff', 'MUTED': '#8ca6c1',
        'ACCENT': '#59f5c3', 'BLUE': '#63b9ff', 'RED': '#ff829a',
        'BUTTON_TEXT': '#09111f', 'FRAME_EDGE': '#28415b', 'HINT_EDGE': '#e9d279',
        'POWER_EDGE': '#234158', 'TILE_EDGE': '#1b3048', 'WIRE': '#557b9e',
        'GLOW': '#235d57', 'PARTICLE': '#effff9'
    },
    'Light': {
        'BG': '#f2f6fb', 'PANEL': '#ffffff', 'TILE': '#e1eaf4',
        'POWER': '#c5eee0', 'TEXT': '#162b40', 'MUTED': '#52677e',
        'ACCENT': '#007d60', 'BLUE': '#1765ae', 'RED': '#b92746',
        'BUTTON_TEXT': '#ffffff', 'FRAME_EDGE': '#a8bed3', 'HINT_EDGE': '#a66b00',
        'POWER_EDGE': '#82c5b1', 'TILE_EDGE': '#b7c8d9', 'WIRE': '#647d98',
        'GLOW': '#a0ddcb', 'PARTICLE': '#ffffff'
    }
}
FONT = 'Segoe UI'


def daily_seed(day):
    return int.from_bytes(hashlib.sha256(f'CircuitShift-v1:{day}'.encode()).digest()[:8], 'big')


def clock_text(seconds):
    minutes, seconds = divmod(int(seconds), 60)
    return f'{minutes:02}:{seconds:02}'

class CircuitShift:
    # Initialization and application lifecycle

    def __init__(self, root, storage=None):
        self.root = root
        self.storage = storage or Storage()
        self.game = self.storage.restore() or Game()
        saved_theme = self.storage.data['settings'].get('theme', 'Dark')
        self.theme = saved_theme if isinstance(saved_theme, str) and saved_theme in THEMES else 'Dark'
        self.palette = THEMES[self.theme]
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
        self._configure_window()
        self.build()
        self.bind_keys()
        self.root.protocol('WM_DELETE_WINDOW', self.close)
        self.refresh()
        self.tick()

    def _configure_window(self):
        self.root.title('CircuitShift | Connect the grid')
        self.root.configure(bg=self.palette['BG'])
        self.root.geometry('920x790')
        self.root.minsize(700, 640)

    def close(self):
        self.root.after_cancel(self.tick_id)
        self.advance_clock()
        self.save()
        self.root.destroy()

    # Widget helpers and layout

    def label(self, parent, text='', size=12, color=None, bold=False, bg=None, **kwargs):
        return tk.Label(
            parent,
            text=text,
            font=(FONT, size, 'bold' if bold else 'normal'),
            fg=self.palette['TEXT'] if color is None else color,
            bg=self.palette['PANEL'] if bg is None else bg,
            **kwargs
        )

    def button(self, parent, text, command, primary=False):
        return tk.Button(
            parent,
            text=text,
            command=command,
            font=(FONT, 10, 'bold'),
            bg=self.palette['ACCENT'] if primary else self.palette['TILE'],
            fg=self.palette['BUTTON_TEXT'] if primary else self.palette['TEXT'],
            activebackground=self.palette['BLUE'],
            activeforeground=self.palette['BUTTON_TEXT'],
            relief='flat',
            bd=0,
            padx=12,
            pady=8,
            cursor='hand2',
            highlightthickness=0,
            disabledforeground=self.palette['MUTED']
        )

    def _option_menu(self, parent, variable, *options, **extra):
        menu = tk.OptionMenu(parent, variable, *options)
        menu.configure(
            bg=self.palette['TILE'],
            fg=self.palette['TEXT'],
            activebackground=self.palette['BLUE'],
            activeforeground=self.palette['BUTTON_TEXT'],
            relief='flat',
            bd=0,
            highlightthickness=0,
            font=(FONT, 10),
            **extra
        )
        menu['menu'].configure(
            bg=self.palette['PANEL'],
            fg=self.palette['TEXT'],
            activebackground=self.palette['BLUE'],
            activeforeground=self.palette['BUTTON_TEXT']
        )
        return menu

    def build(self):
        self._build_header()
        self._build_toolbar()
        self._build_stats()
        self._build_canvas()
        self._build_footer()
        self.canvas.focus_set()

    def _build_header(self):
        header = tk.Frame(self.root, bg=self.palette['BG'])
        header.pack(fill='x', padx=24, pady=(18, 10))
        title = tk.Frame(header, bg=self.palette['BG'])
        title.pack(side='left')
        self.label(title, 'CIRCUIT / SHIFT', 24, self.palette['ACCENT'], True, self.palette['BG']).pack(anchor='w')
        self.label(title, 'ROTATE  /  CONNECT  /  RECHARGE', 9, self.palette['MUTED'], True, self.palette['BG']).pack(anchor='w')
        self.button(header, 'How to play', self.help).pack(side='right', padx=(8, 0))
        self.button(header, 'Records', self.show_records).pack(side='right')
        self.button(header, 'Light theme' if self.theme == 'Dark' else 'Dark theme', self.toggle_theme).pack(side='right', padx=(0, 8))

    def _build_toolbar(self):
        toolbar = tk.Frame(self.root, bg=self.palette['PANEL'], padx=12, pady=10)
        toolbar.pack(fill='x', padx=24, pady=(0, 10))
        self.mode_label = self.label(toolbar, '', 10, self.palette['BLUE'], True)
        self.mode_label.pack(side='left', padx=(0, 10))
        menu = self._option_menu(toolbar, self.difficulty, *SIZES, width=8)
        menu.pack(side='left')
        self.button(toolbar, 'New game', self.new_free, True).pack(side='left', padx=8)
        self.button(toolbar, 'Daily', self.new_daily).pack(side='left')
        self.pause_button = self.button(toolbar, 'Pause', self.toggle_pause)
        self.pause_button.pack(side='right')
        tk.Checkbutton(toolbar, text='Show leaks', variable=self.leaks, command=self.toggle_leaks, bg=self.palette['PANEL'], fg=self.palette['MUTED'], selectcolor=self.palette['TILE'], activebackground=self.palette['PANEL'], activeforeground=self.palette['TEXT'], font=(FONT, 10), highlightthickness=0).pack(side='right', padx=8)

    def _build_stats(self):
        stats = tk.Frame(self.root, bg=self.palette['BG'])
        stats.pack(fill='x', padx=24, pady=(0, 8))
        self.values = {}
        for key, title in [('power', 'POWERED'), ('moves', 'MOVES'), ('time', 'TIME'), ('hints', 'HINTS'), ('best', 'BEST SCORE'), ('best_moves', 'BEST MOVES')]:
            box = tk.Frame(stats, bg=self.palette['PANEL'], padx=10, pady=6)
            box.pack(side='left', fill='x', expand=True, padx=2)
            self.label(box, title, 9, self.palette['MUTED'], True).pack(anchor='w')
            self.values[key] = self.label(box, '--', 18, self.palette['ACCENT'] if key in ('power', 'best_moves') else self.palette['TEXT'], True)
            self.values[key].pack(anchor='w')

    def _build_canvas(self):
        self.canvas = tk.Canvas(self.root, bg=self.palette['BG'], highlightthickness=0, cursor='hand2', takefocus=True)
        self.canvas.pack(fill='both', expand=True, padx=24)
        self.canvas.bind('<Configure>', lambda event: self.draw())
        self.canvas.bind('<Button-1>', lambda event: self.click(event, 1))
        self.canvas.bind('<Button-3>', lambda event: self.click(event, -1))
        self.canvas.bind('<Button-2>', lambda event: self.click(event, -1))

    def _build_footer(self):
        footer = tk.Frame(self.root, bg=self.palette['BG'])
        footer.pack(fill='x', padx=24, pady=(8, 18))
        self.undo_button = self.button(footer, 'Undo  Z', self.undo)
        self.undo_button.pack(side='left')
        self.redo_button = self.button(footer, 'Redo  Y', self.redo)
        self.redo_button.pack(side='left', padx=6)
        self.hint_button = self.button(footer, 'Hint  H', self.hint)
        self.hint_button.pack(side='left')
        self.button(footer, 'Restart  R', self.restart).pack(side='left', padx=6)
        self.status = self.label(footer, '', 10, self.palette['MUTED'], False, self.palette['BG'], anchor='e', justify='right')
        self.status.pack(side='right', fill='x', expand=True, padx=(8, 0))

    # Mouse and keyboard input

    def bind_keys(self):
        bindings = {
            '<Up>': lambda: self.select(-1, 0),
            '<Down>': lambda: self.select(1, 0),
            '<Left>': lambda: self.select(0, -1),
            '<Right>': lambda: self.select(0, 1),
            '<space>': lambda: self.turn(self.selected, 1),
            '<Return>': lambda: self.turn(self.selected, -1),
            '<z>': self.undo,
            '<y>': self.redo,
            '<h>': self.hint,
            '<r>': self.restart,
            '<R>': self.restart,
            '<t>': self.toggle_theme,
            '<T>': self.toggle_theme,
            '<p>': self.toggle_pause,
            '<Escape>': self.toggle_pause,
            '<Control-z>': self.undo,
            '<Control-y>': self.redo
        }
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

    # Puzzle actions and completion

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

    # Puzzle selection and reset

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

    # Settings and pause state

    def toggle_theme(self):
        self.advance_clock()
        self.theme = 'Light' if self.theme == 'Dark' else 'Dark'
        self.palette = THEMES[self.theme]
        self.storage.data['settings']['theme'] = self.theme
        self.root.configure(bg=self.palette['BG'])
        self.geometry = None
        for widget in self.root.winfo_children():
            widget.destroy()
        self.build()
        self.save()
        self.refresh()
        self.canvas.focus_set()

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

    # Timing and persistence

    def advance_clock(self):
        now = time.monotonic()
        if not self.paused and not self.game.analysis.solved:
            self.game.elapsed += max(0.0, now - self.last_tick)
        self.last_tick = now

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
        self.tick_id = self.root.after(85, self.tick)

    def save(self):
        self.storage.data['settings']['difficulty'] = self.game.difficulty
        if not self.storage.save(self.game):
            self.flash('Could not save progress')

    def flash(self, message, seconds=3):
        self.notice = message
        self.notice_until = time.monotonic() + seconds

    def current_best_moves(self):
        return self.storage.best_moves(self.game.difficulty, self.game.mode, self.game.seed)

    # Interface state

    def refresh(self):
        state = self.game.analysis
        self._refresh_stats(state)
        self._refresh_controls(state)
        self.update_status(state)
        self.draw()

    def _refresh_stats(self, state):
        self.values['power'].configure(text=f'{len(state.powered)}/{len(self.game.board)}')
        self.values['moves'].configure(text=str(self.game.moves))
        self.values['hints'].configure(text=str(self.game.hints))
        self.values['time'].configure(text=clock_text(self.game.elapsed))
        scores = [r['score'] for r in self.storage.data['records'] if r['difficulty'] == self.game.difficulty and r['mode'] == self.game.mode]
        self.values['best'].configure(text=str(max(scores, default=0)))
        best = self.current_best_moves()
        self.values['best_moves'].configure(text='--' if best is None else str(best))
        self.mode_label.configure(text=f'{self.game.mode.upper()} / {self.game.size}×{self.game.size}')

    def _refresh_controls(self, state):
        locked = self.paused or state.solved
        self.undo_button.configure(state='normal' if self.game.history and not locked else 'disabled')
        self.redo_button.configure(state='normal' if self.game.future and not locked else 'disabled')
        self.hint_button.configure(state='disabled' if locked else 'normal')
        self.pause_button.configure(text='Resume' if self.paused else 'Pause', state='disabled' if state.solved else 'normal')

    def update_status(self, state):
        if self.paused:
            message = 'Paused'
        elif time.monotonic() < self.notice_until:
            message = self.notice
        elif state.solved:
            message = f'Complete!  +{self.game.score} points'
        else:
            message = f'{len(state.leaks)} open ends  ·  {state.connections} links'
        self.status.configure(text=message, fg=self.palette['ACCENT'] if state.solved else self.palette['MUTED'])

    # Board rendering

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
        c.create_rectangle(x - 7, y - 7, x + size * cell + 7, y + size * cell + 7, fill=self.palette['PANEL'], outline=self.palette['FRAME_EDGE'], width=1)
        for index, mask in enumerate(self.game.board):
            row, col = divmod(index, size)
            self._draw_tile(c, index, mask, x + col * cell, y + row * cell, cell, state)

        if self.paused or state.solved:
            self.overlay(width, height, state.solved)

    def _draw_tile(self, c, index, mask, left, top, cell, state):
        cx, cy = left + cell / 2, top + cell / 2
        powered = index in state.powered
        selected = index == self.selected
        hinted = index == self.hint_tile and time.monotonic() < self.hint_until
        edge = self.palette['HINT_EDGE'] if hinted else self.palette['BLUE'] if selected else self.palette['POWER_EDGE'] if powered else self.palette['TILE_EDGE']
        c.create_rectangle(left + 2, top + 2, left + cell - 2, top + cell - 2, fill=self.palette['POWER'] if powered else self.palette['TILE'], outline=edge, width=2 if selected or hinted else 1)
        color = self.palette['ACCENT'] if powered else self.palette['WIRE']
        for bit, dr, dc, _ in DIRECTIONS:
            if mask & bit:
                self._draw_wire(c, index, bit, dr, dc, cx, cy, cell, color, powered, state)
        self._draw_hub(c, index, cx, cy, cell, color)

    def _draw_wire(self, c, index, bit, dr, dc, cx, cy, cell, color, powered, state):
        ex, ey = cx + dc * cell / 2, cy + dr * cell / 2
        if powered:
            c.create_line(cx, cy, ex, ey, fill=self.palette['GLOW'], width=max(4, cell * .15), capstyle='round')
        c.create_line(cx, cy, ex, ey, fill=color, width=max(2, cell * .065), capstyle='round')
        if self.leaks.get() and (index, bit) in state.leaks:
            lx, ly = cx + dc * cell * .38, cy + dr * cell * .38
            radius = max(2, cell * .055)
            c.create_oval(lx - radius, ly - radius, lx + radius, ly + radius, fill=self.palette['RED'], outline='')
        elif powered:
            progress = ((self.phase / 24) + index * .037) % 1
            px, py = cx + dc * cell * .43 * progress, cy + dr * cell * .43 * progress
            radius = max(1, cell * .023)
            c.create_oval(px - radius, py - radius, px + radius, py + radius, fill=self.palette['PARTICLE'], outline='')

    def _draw_hub(self, c, index, cx, cy, cell, color):
        radius = max(3, cell * (.16 if index == self.game.source else .085))
        c.create_oval(cx - radius, cy - radius, cx + radius, cy + radius, fill=self.palette['BG'] if index == self.game.source else color, outline=color, width=max(1, cell * .035))
        if index == self.game.source:
            c.create_text(cx, cy, text='✦', fill=self.palette['ACCENT'], font=(FONT, max(8, int(cell * .19)), 'bold'))

    def overlay(self, width, height, solved):
        c = self.canvas
        c.create_rectangle(0, 0, width, height, fill=self.palette['BG'], stipple='gray50', outline='')
        cx, cy = width / 2, height / 2
        half = min(190, width / 2 - 12)
        c.create_rectangle(cx - half, cy - 93, cx + half, cy + 93, fill=self.palette['PANEL'], outline=self.palette['ACCENT'] if solved else self.palette['BLUE'], width=2)
        c.create_text(cx, cy - 55, text='GRID RESTORED' if solved else 'PAUSED', fill=self.palette['ACCENT'] if solved else self.palette['TEXT'], font=(FONT, 22, 'bold'))
        c.create_text(cx, cy - 20, text=f'{self.game.score:,} points  /  {clock_text(self.game.elapsed)}' if solved else 'Your progress is saved.', fill=self.palette['MUTED'], font=(FONT, 12))
        if solved:
            best = self.current_best_moves()
            best_text = '--' if best is None else str(best)
            summary = f'{self.game.moves} moves  /  Best: {best_text}'
            if self.new_move_record:
                summary = f'New personal best! {self.game.moves} moves'
            c.create_text(cx, cy + 10, text=summary, fill=self.palette['ACCENT'] if self.new_move_record else self.palette['TEXT'], font=(FONT, 11, 'bold'))
        c.create_text(cx, cy + 49, text='Press R to retry or start a new puzzle' if solved else 'Press P or Resume to continue', fill=self.palette['TEXT'], font=(FONT, 11))

    # Dialogs and records

    def modal(self, title, size):
        was_paused = self.paused
        self.advance_clock()
        self.paused = True
        self.refresh()
        window = tk.Toplevel(self.root)
        window.title(title)
        window.configure(bg=self.palette['PANEL'])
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
        window, dismiss = self.modal('How to play', '470x610')
        self.label(window, 'CONNECT THE GRID', 20, self.palette['ACCENT'], True).pack(anchor='w', padx=20, pady=(20, 12))
        instructions = [('Goal', 'Connect every tile to the central star with no open circuit ends.'), ('Rotate', 'Left click / Space: clockwise. Right click / Enter: counterclockwise.'), ('Navigate', 'Arrow keys move the selection. Z undoes, Y redoes, H gives a hint.'), ('Restart', 'Press R or click Restart to retry the same puzzle from the beginning.'), ('Themes', 'Press T or use the theme button to switch between Dark and Light.'), ('Score', 'Fewer moves, hints and seconds earn more points. Undo and redo count as moves.'), ('Best moves', 'Personal bests are saved separately for each free-play difficulty and each daily puzzle. Hints count as moves.'), ('Daily', 'One deterministic 7×7 puzzle per local calendar date.')]
        for heading, body in instructions:
            self.label(window, heading, 11, self.palette['BLUE'], True).pack(anchor='w', padx=20)
            self.label(window, body, 10, self.palette['TEXT'], wraplength=420, justify='left').pack(anchor='w', padx=20, pady=(0, 8))
        self.button(window, 'Back to game', dismiss, True).pack(pady=8)

    def show_records(self):
        window, dismiss = self.modal('Local records', '580x490')
        self.label(window, 'HIGH SCORES', 20, self.palette['ACCENT'], True).pack(anchor='w', padx=18, pady=(16, 8))
        self._build_record_summary(window)
        filter_var = tk.StringVar(value='All')
        filter_menu = self._option_menu(window, filter_var, 'All', *SIZES, 'Daily')
        filter_menu.pack(anchor='w', padx=18)
        area = tk.Text(window, bg=self.palette['BG'], fg=self.palette['TEXT'], font=('Consolas', 10), relief='flat', height=14, wrap='none', padx=10, pady=10)
        area.pack(fill='both', expand=True, padx=18, pady=10)

        def populate(*args):
            self._populate_records(area, filter_var.get())

        filter_var.trace_add('write', populate)
        populate()
        self.button(window, 'Close', dismiss).pack(pady=(0, 12))

    def _build_record_summary(self, window):
        best_panel = tk.Frame(window, bg=self.palette['PANEL'])
        best_panel.pack(fill='x', padx=18, pady=(0, 8))
        for difficulty in SIZES:
            best = self.storage.best_moves(difficulty)
            self.label(best_panel, f'{difficulty}: {best if best is not None else "--"}', 10, self.palette['ACCENT'], True).pack(side='left', padx=(0, 12))
        seed = daily_seed(date.today().isoformat())
        daily = self.storage.best_moves('Normal', 'Daily', seed)
        self.label(window, f'Fewest moves today (Daily): {daily if daily is not None else "--"}', 10, self.palette['MUTED'], True).pack(anchor='w', padx=18, pady=(0, 8))

    def _populate_records(self, area, chosen):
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

def main():
    root = tk.Tk()
    CircuitShift(root)
    root.mainloop()


if __name__ == '__main__':
    main()
