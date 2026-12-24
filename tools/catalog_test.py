"""The shared catalog and generated source pins must describe the same games."""
import json
from pathlib import Path
import unittest
import sys
from copy import deepcopy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'content'))
from local_source import patches_error, source_directory, source_pin  # noqa: E402
from make_bundles import check_credits  # noqa: E402


class CatalogTest(unittest.TestCase):
    def test_all_game_credits_pass_the_apk_packager(self):
        catalog = json.loads((ROOT / 'content/games.json').read_text())
        for game in catalog['games']:
            with self.subTest(game=f"{game['owner']}/{game['repo']}"):
                self.assertIs(check_credits(game), game['credits'])

    def test_gap_fill_does_not_claim_a_different_review_scope(self):
        catalog = json.loads((ROOT / 'content/games.json').read_text())
        game = deepcopy(next(g for g in catalog['games'] if g['owner'] == 'pfaffelh'))
        game['credits']['translations']['de']['app']['gaps'] = True
        with self.assertRaisesRegex(SystemExit, 'translation into de'):
            check_credits(game)

    def test_every_pinned_library_has_a_credit_or_build_only_notice(self):
        pins = json.loads((ROOT / 'nix/sources.json').read_text())
        credits = json.loads((ROOT / 'credits/components.json').read_text())
        named = {item['lake'] for item in credits['components'] if 'lake' in item}
        covered = named | set(credits['buildOnly'])
        self.assertEqual({item['name'] for item in pins['lake'].values()} - covered, set())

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
                self.assertEqual(pin.get('package_patches', {}), game.get('package_patches', {}))
                self.assertEqual(pin.get('local_source'), game.get('local_source'))
                if game.get('local_source'):
                    self.assertIsNone(patches_error(game))
                    local = source_pin(source_directory(ROOT, game['local_source']))
                    self.assertEqual(pin['rev'], local['rev'])
                    self.assertEqual(pin['source_files'], local['source_files'])
                source = Path(game.get('source_dir', '.'))
                self.assertFalse(source.is_absolute())
                self.assertNotIn('..', source.parts)


if __name__ == '__main__':
    unittest.main()
