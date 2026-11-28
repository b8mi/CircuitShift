import random
import tempfile
import unittest
from pathlib import Path

from engine import Game, SIZES, N, E, S, W, rotate, generate, analyze
from storage import Storage
from main import daily_seed, clock_text


class EngineTests(unittest.TestCase):
    def test_rotation(self):
        self.assertEqual(rotate(N), E)
        self.assertEqual(rotate(N, -1), W)
        self.assertEqual(rotate(N | E, 2), S | W)
        for mask in range(16):
            self.assertEqual(rotate(mask, 4), mask)

    def test_generated_boards(self):
        for size in SIZES.values():
            for seed in range(100):
                source, solution, board = generate(size, seed)
                self.assertTrue(analyze(size, source, solution).solved)
                self.assertFalse(analyze(size, source, board).solved)
                self.assertEqual(generate(size, seed), (source, solution, board))
                for actual, expected in zip(board, solution):
                    self.assertIn(actual, {rotate(expected, t) for t in range(4)})

    def test_leaks(self):
        state = analyze(2, 0, [E, W | S, 0, N])
        self.assertEqual(state.powered, {0, 1, 3})
        self.assertEqual(state.connections, 2)
        self.assertFalse(state.leaks)
        self.assertFalse(state.solved)
        self.assertIn((0, N), analyze(2, 0, [N, 0, 0, 0]).leaks)

    def test_history(self):
        game = Game('Easy', 55)
        index = next(i for i, mask in enumerate(game.board) if rotate(mask) != mask)
        before = game.board.copy()
        self.assertTrue(game.turn(index))
        after = game.board.copy()
        self.assertNotEqual(before, after)
        self.assertTrue(game.undo())
        self.assertEqual(game.board, before)
        self.assertTrue(game.redo())
        self.assertEqual(game.board, after)
        self.assertEqual(game.moves, 3)
        game.undo()
        game.turn(index, -1)
        self.assertFalse(game.future)
        self.assertFalse(game.turn(-1))
        self.assertFalse(game.turn(len(game.board)))

    def test_hints_solve(self):
        for difficulty in SIZES:
            for seed in range(25):
                game = Game(difficulty, seed)
                for _ in range(len(game.board)):
                    if game.analysis.solved:
                        break
                    self.assertIsNotNone(game.hint())
                self.assertTrue(game.analysis.solved)
                self.assertIsNone(game.hint())
                self.assertFalse(game.turn(0))
                self.assertGreaterEqual(game.score, 0)

    def test_random_moves_and_roundtrip(self):
        rng = random.Random(2)
        game = Game('Normal', 81)
        for _ in range(300):
            rng.choice([lambda: game.turn(rng.randrange(len(game.board)), rng.choice([-1, 1])), game.undo, game.redo])()
        other = Game.from_dict(game.to_dict())
        self.assertEqual(other.to_dict(), game.to_dict())
        self.assertEqual(other.analysis, game.analysis)

    def test_persistence_and_record(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'save.json'
            store = Storage(path)
            game = Game('Easy', 11)
            game.hint()
            self.assertTrue(store.save(game))
            self.assertEqual(Storage(path).restore().to_dict(), game.to_dict())
            while not game.analysis.solved:
                game.hint()
            self.assertTrue(store.record(game, '2026-11-28'))
            self.assertFalse(store.record(game, '2026-11-28'))
            self.assertEqual(len(Storage(path).data['records']), 1)
            self.assertTrue(Storage(path).restore().recorded)
            path.write_text('{broken')
            self.assertIsNone(Storage(path).restore())

    def test_daily_records(self):
        with tempfile.TemporaryDirectory() as temp:
            store = Storage(Path(temp) / 'save.json')
            seed = daily_seed('2026-11-28')
            for moves in (200, 1, 100):
                game = Game('Normal', seed, 'Daily')
                game.board = game.solution.copy()
                game.moves = moves
                store.record(game, '2026-11-28')
            self.assertEqual(len(store.data['records']), 1)
            self.assertEqual(store.data['records'][0]['moves'], 1)

    def test_formatting(self):
        self.assertEqual(clock_text(125), '02:05')
        self.assertEqual(daily_seed('2026-11-28'), daily_seed('2026-11-28'))
        self.assertNotEqual(daily_seed('2026-11-28'), daily_seed('2026-11-29'))


if __name__ == '__main__':
    unittest.main()
