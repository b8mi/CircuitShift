import json
import os
from pathlib import Path
from engine import Game


class Storage:
    def __init__(self, path=None):
        self.path = Path(path) if path is not None else Path.home() / '.circuitshift' / 'save.json'
        self.data = {'game': None, 'records': [], 'settings': {'difficulty': 'Normal', 'leaks': True}}
        try:
            raw = json.loads(self.path.read_text(encoding='utf-8'))
            if isinstance(raw, dict):
                self.data['game'] = raw.get('game')
                records = raw.get('records', [])
                if isinstance(records, list):
                    self.data['records'] = [r for r in records if isinstance(r, dict) and all(k in r for k in ('difficulty', 'mode', 'seed', 'score', 'moves', 'hints', 'seconds', 'date')) and isinstance(r['score'], int)]
                if isinstance(raw.get('settings'), dict):
                    self.data['settings'].update(raw['settings'])
        except (OSError, ValueError, TypeError):
            pass

    def restore(self):
        try:
            return Game.from_dict(self.data['game'])
        except (KeyError, TypeError, ValueError, IndexError, OverflowError):
            return None

    def save(self, game):
        self.data['game'] = game.to_dict()
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix('.tmp')
            temporary.write_text(json.dumps(self.data, indent=2), encoding='utf-8')
            os.replace(temporary, self.path)
            return True
        except (OSError, ValueError):
            return False

    def record(self, game, date):
        if not game.analysis.solved or game.recorded:
            return False
        game.recorded = True
        record = {'difficulty': game.difficulty, 'mode': game.mode, 'seed': game.seed, 'score': game.score, 'moves': game.moves, 'hints': game.hints, 'seconds': int(game.elapsed), 'date': date}
        records = self.data['records']
        if game.mode == 'Daily':
            existing = [r for r in records if r['mode'] == 'Daily' and r['seed'] == game.seed]
            if existing and max(r['score'] for r in existing) >= record['score']:
                return self.save(game)
            records[:] = [r for r in records if not (r['mode'] == 'Daily' and r['seed'] == game.seed)]
        records.append(record)
        records.sort(key=lambda r: r['score'], reverse=True)
        del records[200:]
        return self.save(game)
