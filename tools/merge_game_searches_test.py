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


if __name__ == '__main__':
    unittest.main()
