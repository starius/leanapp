"""Discovery evidence remains usable after partial queries and duplicate hits."""
import json
from pathlib import Path
import tempfile
import unittest

from merge_game_searches import merge


class MergeTest(unittest.TestCase):
    def test_partial_code_query_keeps_matches_without_losing_richer_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            first, second = [Path(tmp) / n for n in ('first.json', 'second.json')]
            first.write_text(json.dumps({'run_finished': True, 'searches': [{
                'kind': 'repositories', 'query': 'GameServer', 'items': [{
                    'full_name': 'Owner/Game', 'html_url': 'https://github.com/Owner/Game',
                    'license': 'MIT', 'default_branch': 'main'}]}]}))
            second.write_text(json.dumps({'run_finished': True, 'code_search_verified': True,
                'searches': [{'kind': 'code', 'query': 'MakeGame', 'error': 'HTTP 403',
                    'capped': True, 'items': [{'repository': {
                        'full_name': 'owner/game', 'html_url': 'https://github.com/owner/game',
                        'license': None}, 'path': 'game/Game.lean',
                        'html_url': 'https://github.com/owner/game/blob/revision/game/Game.lean',
                        'sha': 'file-sha'}]}]}))
            result = merge([first, second])
            self.assertEqual(result['project_count'], 1)
            project = result['projects'][0]
            self.assertEqual(project['metadata']['license'], 'MIT')
            self.assertEqual(project['metadata']['default_branch'], 'main')
            self.assertEqual(len(project['matches']), 2)
            self.assertEqual(project['matches'][1]['path'], 'game/Game.lean')
            self.assertEqual(result['inputs'][1]['searches'][0]['error'], 'HTTP 403')
            self.assertTrue(result['inputs'][1]['searches'][0]['capped'])
            self.assertIn("second.json: code query 'MakeGame' failed after 0 pages (HTTP 403).",
                          result['limitations'])
            self.assertFalse([n for n in result['limitations'] if 'unverified' in n])

    def test_limitations_come_from_the_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            export = Path(tmp) / 'search.json'
            export.write_text(json.dumps({'run_finished': True, 'code_search_verified': False,
                'skipped_code_queries': ['MakeGame'], 'searches': [{'kind': 'code',
                    'query': 'control', 'items': []}, {'kind': 'code', 'query': 'World Nash',
                    'pages': 4, 'error': 'gh api failed (HTTP 403)', 'items': []}]}))
            limitations = merge([export])['limitations']
            self.assertIn('search.json: its code searches are not marked as verified', ' '.join(limitations))
            self.assertIn("search.json: code query 'World Nash' failed after 4 pages "
                          '(gh api failed (HTTP 403)).', limitations)
            self.assertFalse([n for n in limitations if 'Search 1' in n or 'cryptography' in n])

    def test_legacy_export_without_a_control(self):
        """A schema-1 export: no schema_version, no control, no code_search_verified"""
        with tempfile.TemporaryDirectory() as tmp:
            export = Path(tmp) / 'legacy.json'
            export.write_text(json.dumps({'searches': [
                {'kind': 'repositories', 'query': 'lean4game', 'items': []},
                {'kind': 'code', 'query': 'MakeGame filename:Game.lean', 'pages': 1, 'items': [{
                    'repository': {'full_name': 'o/g', 'html_url': 'https://github.com/o/g'},
                    'path': 'Game.lean', 'html_url': 'https://github.com/o/g/blob/r/Game.lean',
                    'sha': 's'}]}]}))
            result = merge([export])
            self.assertEqual(result['project_count'], 1)
            notes = [n for n in result['limitations'] if n.startswith('legacy.json')]
            self.assertEqual(notes, ['legacy.json: its code searches are not marked as verified by a '
                                     'positive control; zero code results there do not establish absence.'])
            self.assertNotIn('control found', ' '.join(result['limitations']))
            self.assertFalse(result['inputs'][0]['code_search_verified'])


if __name__ == '__main__':
    unittest.main()
