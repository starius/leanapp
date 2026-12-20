"""The shared catalog and generated source pins must describe the same games."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class CatalogTest(unittest.TestCase):
    def test_each_game_has_one_group_and_a_matching_build_pin(self):
        catalog = json.loads((ROOT / 'content/games.json').read_text())
        pins = json.loads((ROOT / 'nix/sources.json').read_text())
        games = {f"{g['owner']}/{g['repo']}": g for g in catalog['games']}
        groups = [gid for group in catalog['catalog'] for gid in group['games']]
        self.assertEqual(len(games), len(catalog['games']))
        self.assertEqual(sorted(groups), sorted(games))
        self.assertEqual(len(groups), len(set(groups)))
        self.assertEqual(set(games), {g['id'] for g in pins['games']})
        for pin in pins['games']:
            with self.subTest(game=pin['id']):
                game = games[pin['id']]
                self.assertEqual(pin['rev'], game['commit'])
                self.assertEqual(pin.get('source_dir', '.'), game.get('source_dir', '.'))
                self.assertEqual(pin.get('validation_targets', []), game.get('validation_targets', []))
                self.assertEqual(pin.get('patches', []), game.get('patches', []))
                source = Path(game.get('source_dir', '.'))
                self.assertFalse(source.is_absolute())
                self.assertNotIn('..', source.parts)


if __name__ == '__main__':
    unittest.main()
