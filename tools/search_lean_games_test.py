"""Check export coverage and privacy without GitHub credentials or network calls."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('search_lean_games', Path(__file__).with_name('search_lean_games.py'))
survey = importlib.util.module_from_spec(spec)
spec.loader.exec_module(survey)


class SearchTest(unittest.TestCase):
    def test_original_courses_and_forks_are_queried_separately(self):
        for query in survey.COURSE_CODE_QUERIES:
            self.assertIn(query, survey.CODE_QUERIES)
            self.assertIn(query + ' fork:true', survey.CODE_QUERIES)

    def run_search(self, pages, kind='repositories', limit=10):
        calls, saved = [], []

        class API:
            def search(self, kind, query, page):
                calls.append(page)
                value = pages[page - 1]
                if isinstance(value, Exception):
                    raise value
                return value

        record = None

        def save(value=None):
            nonlocal record
            if value is not None:
                record = value
            saved.append(json.loads(json.dumps(record)))

        result = survey.collect_search(API(), kind, 'example is:public', limit, save)
        return result, calls, saved

    def test_pagination_does_not_stop_when_private_results_are_filtered(self):
        public = {'full_name': 'owner/game', 'private': False, 'description': 'public game'}
        private = {'full_name': 'secret/private-repo', 'private': True}
        unknown = {'full_name': 'secret/missing-visibility'}
        pages = [
            {'total_count': 101, 'items': [public] * 98 + [private, unknown]},
            {'total_count': 101, 'items': [public]},
        ]
        result, calls, saved = self.run_search(pages)
        self.assertEqual(calls, [1, 2])
        self.assertEqual(len(result['items']), 99)
        self.assertFalse(result['capped'])
        self.assertNotIn('secret/', json.dumps(saved))

    def test_limits_and_server_incompleteness_are_visible(self):
        page = {'total_count': 1001, 'incomplete_results': True, 'items': [
            {'full_name': 'owner/game', 'private': False}] * 100}
        result, calls, saved = self.run_search([page], limit=1)
        self.assertEqual(calls, [1])
        self.assertTrue(result['capped'])
        self.assertTrue(result['incomplete_results'])
        self.assertTrue(saved[-1]['capped'])

    def test_later_failure_preserves_partial_results_and_records_the_failure(self):
        page = {'total_count': 101, 'items': [{'full_name': 'owner/game', 'private': False}] * 100}
        result, _, saved = self.run_search([page, RuntimeError('gh api failed (HTTP 403)')])
        self.assertEqual(len(result['items']), 100)
        self.assertIn('HTTP 403', result['error'])
        self.assertEqual(saved[-1], result)

    def test_code_export_keeps_paths_and_filters_source_bodies_and_private_matches(self):
        public = {'repository': {'full_name': 'owner/game', 'private': False},
                  'path': 'game/Game.lean', 'html_url': 'https://github.com/owner/game/blob/main/game/Game.lean',
                  'sha': 'file-sha', 'text_matches': [{'fragment': 'source not needed'}]}
        private = {**public, 'repository': {'full_name': 'secret/repo', 'private': True}}
        result, _, _ = self.run_search([{'total_count': 2, 'items': [public, private]}], kind='code')
        self.assertEqual(len(result['items']), 1)
        self.assertEqual(result['items'][0]['path'], 'game/Game.lean')
        self.assertNotIn('fragment', json.dumps(result))

    def test_empty_positive_control_prevents_false_success_for_global_code_search(self):
        queries = []

        class API:
            def search(self, kind, query, page):
                queries.append(query)
                return {'total_count': 0, 'items': []}

        report = {'searches': [], 'warnings': []}

        def save(record=None):
            if record is not None:
                report['searches'].append(record)

        survey.collect_code_searches(API(), 10, report, save)
        self.assertEqual(len(queries), 1)
        self.assertFalse(report['code_search_verified'])
        self.assertTrue(report['warnings'])
        self.assertEqual(len(report['skipped_code_queries']), len(survey.CODE_QUERIES))

    def test_positive_control_allows_real_zero_result_queries(self):
        match = {'repository': {'full_name': 'leanprover-community/NNG4', 'private': False},
                 'path': 'Game.lean', 'html_url': 'https://github.com/leanprover-community/NNG4/blob/main/Game.lean',
                 'sha': 'file-sha'}

        class API:
            def search(self, kind, query, page):
                return {'total_count': 1, 'items': [match]} if 'repo:' in query else {'total_count': 0, 'items': []}

        report = {'searches': [], 'warnings': []}

        def save(record=None):
            if record is not None:
                report['searches'].append(record)

        survey.collect_code_searches(API(), 10, report, save)
        self.assertTrue(report['code_search_verified'])
        self.assertEqual(len(report['searches']), len(survey.CODE_QUERIES) + 1)
        self.assertFalse(report['warnings'])

    def test_code_only_never_replaces_an_earlier_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            earlier = Path(tmp) / 'lean-game-search.json'
            earlier.write_text('{"searches": ["repository evidence"]}\n')
            errors = io.StringIO()
            with patch('sys.argv', ['search_lean_games.py', '--code-only', '--output', str(earlier)]), \
                    patch.object(survey.shutil, 'which', side_effect=AssertionError('gh')), \
                    contextlib.redirect_stderr(errors), self.assertRaises(SystemExit):
                survey.main()
            self.assertIn('merge_game_searches.py', errors.getvalue())
            self.assertEqual(earlier.read_text(), '{"searches": ["repository evidence"]}\n')


if __name__ == '__main__':
    unittest.main()
