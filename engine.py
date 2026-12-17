import random
from collections import deque
from dataclasses import dataclass

N, E, S, W = 1, 2, 4, 8
DIRECTIONS = ((N, -1, 0, S), (E, 0, 1, W), (S, 1, 0, N), (W, 0, -1, E))
SIZES = {'Easy': 5, 'Normal': 7, 'Hard': 9, 'Expert': 11}


def rotate(mask, turns=1):
    for _ in range(turns % 4):
        mask = ((mask << 1) & 15) | (mask >> 3)
    return mask


def neighbors(size, index):
    row, col = divmod(index, size)
    for bit, dr, dc, opposite in DIRECTIONS:
        r, c = row + dr, col + dc
        if 0 <= r < size and 0 <= c < size:
            yield bit, r * size + c, opposite


def generate(size, seed):
    if size not in SIZES.values():
        raise ValueError('Unsupported board size')
    rng = random.Random(seed)
    source = (size // 2) * size + size // 2
    solution = [0] * (size * size)
    visited = {source}
    frontier = [source]
    while frontier:
        current = rng.choice(frontier)
        choices = [(bit, nxt, opp) for bit, nxt, opp in neighbors(size, current) if nxt not in visited]
        if not choices:
            frontier.remove(current)
            continue
        bit, nxt, opp = rng.choice(choices)
        solution[current] |= bit
        solution[nxt] |= opp
        visited.add(nxt)
        frontier.append(nxt)
    extra = [(i, bit, nxt, opp) for i in range(size * size) for bit, nxt, opp in neighbors(size, i) if i < nxt and not solution[i] & bit]
    rng.shuffle(extra)
    for i, bit, nxt, opp in extra[:size // 2]:
        solution[i] |= bit
        solution[nxt] |= opp
    board = [rotate(mask, rng.randrange(4)) for mask in solution]
    if board == solution or analyze(size, source, board).solved:
        for i, mask in enumerate(board):
            if rotate(mask) != mask:
                board[i] = rotate(mask)
                break
    return source, solution, board


@dataclass(frozen=True)
class Analysis:
    powered: frozenset
    leaks: frozenset
    connections: int
    solved: bool


def analyze(size, source, board):
    leaks = set()
    graph = [[] for _ in board]
    connections = 0
    for index, mask in enumerate(board):
        valid = {bit: (nxt, opp) for bit, nxt, opp in neighbors(size, index)}
        for bit, _, _, _ in DIRECTIONS:
            if not mask & bit:
                continue
            pair = valid.get(bit)
            if pair is None or not board[pair[0]] & pair[1]:
                leaks.add((index, bit))
            else:
                graph[index].append(pair[0])
                if index < pair[0]:
                    connections += 1
    powered = {source}
    queue = deque([source])
    while queue:
        for nxt in graph[queue.popleft()]:
            if nxt not in powered:
                powered.add(nxt)
                queue.append(nxt)
    return Analysis(frozenset(powered), frozenset(leaks), connections, len(powered) == len(board) and not leaks)


class Game:
    def __init__(self, difficulty='Normal', seed=None, mode='Free'):
        self.difficulty = difficulty
        self.size = SIZES[difficulty]
        self.seed = random.SystemRandom().randrange(2**63) if seed is None else seed
        self.mode = mode
        self.source, self.solution, self.board = generate(self.size, self.seed)
        self.history = []
        self.future = []
        self.moves = 0
        self.hints = 0
        self.elapsed = 0.0
        self.recorded = False

    @property
    def analysis(self):
        return analyze(self.size, self.source, self.board)

    def _change(self, index, value):
        if not 0 <= index < len(self.board) or self.board[index] == value:
            return False
        self.history.append((index, self.board[index], value))
        self.future.clear()
        self.board[index] = value
        self.moves += 1
        return True

    def turn(self, index, turns=1):
        if not 0 <= index < len(self.board) or self.analysis.solved:
            return False
        return self._change(index, rotate(self.board[index], turns))

    def undo(self):
        if not self.history or self.analysis.solved:
            return False
        index, before, after = self.history.pop()
        self.board[index] = before
        self.future.append((index, before, after))
        self.moves += 1
        return True

    def redo(self):
        if not self.future or self.analysis.solved:
            return False
        index, before, after = self.future.pop()
        self.board[index] = after
        self.history.append((index, before, after))
        self.moves += 1
        return True

    def hint(self):
        if self.analysis.solved:
            return None
        candidates = [i for i, mask in enumerate(self.board) if mask != self.solution[i]]
        if not candidates:
            return None
        index = min(candidates, key=lambda i: (abs(i // self.size - self.source // self.size) + abs(i % self.size - self.source % self.size), i))
        self._change(index, self.solution[index])
        self.hints += 1
        return index

    @property
    def score(self):
        if not self.analysis.solved:
            return 0
        return max(0, self.size ** 2 * 120 - self.moves * 12 - int(self.elapsed) * 2 - self.hints * 100)

    def to_dict(self):
        return {key: getattr(self, key) for key in ('difficulty', 'seed', 'mode', 'board', 'history', 'future', 'moves', 'hints', 'elapsed', 'recorded')}

    @classmethod
    def from_dict(cls, data):
        game = cls(data['difficulty'], data['seed'], data['mode'])
        if game.mode not in ('Free', 'Daily') or type(game.seed) is not int:
            raise ValueError('Invalid saved game')
        board = data['board']
        if len(board) != len(game.board) or any(type(mask) is not int or mask not in {rotate(game.solution[i], t) for t in range(4)} for i, mask in enumerate(board)):
            raise ValueError('Invalid board')
        game.board = list(board)
        for key in ('history', 'future'):
            records = []
            for index, before, after in data[key]:
                if type(index) is not int or not 0 <= index < len(board):
                    raise ValueError('Invalid history')
                allowed = {rotate(game.solution[index], t) for t in range(4)}
                if before not in allowed or after not in allowed:
                    raise ValueError('Invalid history')
                records.append((index, before, after))
            setattr(game, key, records)
        game.moves = max(0, int(data['moves']))
        game.hints = max(0, int(data['hints']))
        game.elapsed = max(0.0, float(data['elapsed']))
        game.recorded = bool(data['recorded'])
        return game
