"""Shared progress wording must remain true for both native and browser storage."""
import unittest

import contextlib
import io
import json
import sys
import tempfile
from pathlib import Path
from unittest import mock

import prepare_game_translations
from prepare_game_translations import (i18n_po, machine_draft, neutral_progress, polish,
                                       reviewed_sentences, LANGUAGES, NONZERO, MODEL, ROOT,
                                       mathematical_products, translation_quality_issues)


class SharedWordingTest(unittest.TestCase):
    def test_nonzero_in_analysis_hints(self):
        for language, nonzero, zero in (
            ('es', 'el incremento no es nulo', 'el incremento es nulo'),
            ('ko', '분모가 0이 아님을', '분모가 0임을'),
            ('ko', '극한값이 0이 아닐 때', '극한값이 0일 때'),
            ('ru', 'приращение не равно нулю', 'приращение равно нулю'),
            ('uk', 'приріст не дорівнює нулю', 'приріст дорівнює нулю'),
        ):
            with self.subTest(language=language, expression=nonzero):
                self.assertRegex(nonzero, NONZERO[language])
                self.assertNotRegex(zero, NONZERO[language])

    def test_corrupted_symbols_and_missing_unquoted_code_are_reported(self):
        self.assertTrue(translation_quality_issues('Unfold bases_unbiased.', 'Раскройте основы.'))
        self.assertTrue(translation_quality_issues('photon ⊗ chip', '光子 ⁇ 芯片'))
        self.assertEqual(translation_quality_issues('Unfold pairKet.', 'Раскройте pairKet.'), [])

    def test_mathematical_product_agrees_in_russian_and_uses_ukrainian_noun(self):
        self.assertEqual(mathematical_products('The tensor product §0.', 'Этот тензорный продукт §0.', 'ru'),
                         'Это тензорное произведение §0.')
        self.assertEqual(mathematical_products('The tensor product §0.', 'Тензорний продукт §0.', 'uk'),
                         'Тензорний добуток §0.')

    def test_mathematical_products_only_in_the_games_that_have_them(self):
        source = 'The product sells well.'
        self.assertEqual(polish(source, 'Продукт хорошо продаётся.', 'ru', {}, {}), 'Продукт хорошо продаётся.')
        self.assertEqual(polish(source, 'Продукт добре продається.', 'uk', {}, {}, products=False),
                         'Продукт добре продається.')
        self.assertEqual(polish('The tensor product §0.', 'Тензорний продукт §0.', 'uk', {}, {}, products=True),
                         'Тензорний добуток §0.')
        terms = json.loads((ROOT / 'tools/translation_terms.json').read_text())
        catalog = {f"{g['owner']}/{g['repo']}" for g in json.loads((ROOT / 'content/games.json').read_text())['games']}
        games = terms['mathematicalProducts']['games']
        self.assertLessEqual(set(games), catalog)
        self.assertIn('PeterQJD/AbstractAlgebraGame', games)
        self.assertFalse([g for g in games if 'Microeconomics' in g])

    def test_inner_product_and_product_state_have_domain_terms(self):
        self.assertEqual(mathematical_products('Inner product.', 'Внутренний продукт.', 'ru'),
                         'Скалярное произведение.')
        self.assertEqual(mathematical_products('Product state §0.', 'Стан продукту §0.', 'uk'),
                         'Добутковий стан §0.')
    def test_emphasis_cleanup_keeps_markdown_list_separators(self):
        source = '* **Tutorial** introduces tactics.\n* **Credits:** authors.\n* §17 splits an *or*.'
        self.assertEqual(polish(source, source, 'de', {}, {}), source)
    def test_removes_only_the_browser_progress_section_in_each_language(self):
        text = 'Version\n\n## About\nCourse.\n\n## Progress saving\nBrowser storage.\n\n## Credits\nAuthor.'
        translated = 'Version\n\n## À propos\nCours.\n\n## Sauvegarde\nNavigateur.\n\n## Crédits\nAuteur.'
        entry = i18n_po.Entry(text, refs=['Game.lean:25'])
        result = neutral_progress([entry], {'fr': {text: translated}})['Game.lean:25']
        self.assertNotIn('Browser storage', result['en'][0][1])
        self.assertNotIn('Navigateur', result['fr'][0][1])
        self.assertIn('## Credits\nAuthor.', result['en'][0][1])
        self.assertIn('## Crédits\nAuteur.', result['fr'][0][1])

    def test_wip_warning_retains_other_paragraphs_and_covers_both_platforms(self):
        text = 'Course introduction.\n\nWork in progress: progress saved in your browser may change.'
        entry = i18n_po.Entry(text, refs=['Game.lean:16'])
        result = neutral_progress([entry], {'ru': {text: 'Введение.\n\nСтарый текст.'}})['Game.lean:16']
        old, new = result['ru'][0]
        self.assertEqual(old, 'Старый текст.')
        self.assertIn('сохранённый прогресс', new)
        self.assertNotIn('браузер', new)
        self.assertNotIn('browser', result['en'][0][1])

    def test_technical_terms_do_not_change_opaque_proof_markers(self):
        source = 'The operators in §0 act on §1.'
        text = 'Die Betreiber in §0 wirken auf §1.'
        self.assertEqual(polish(source, text, 'de', {}, {}), 'Die Operatoren in §0 wirken auf §1.')

    def test_reviewed_sentence_restores_the_actual_marker_numbers(self):
        source = 'Use §7 to prove §9.'
        result = reviewed_sentences(source, 'Old translation §7 §9.', 'ru',
            {source: 'Old translation §7 §9.'},
            {'Use §0 to prove §1.': {'ru': 'Докажите §1 с помощью §0.'}})
        self.assertEqual(result, 'Докажите §9 с помощью §7.')

    def test_nonzero_review_filter_distinguishes_a_lost_negation(self):
        import re
        self.assertRegex('Gewicht ungleich null', re.compile(NONZERO['de'], re.I))
        self.assertNotRegex('Gewicht null', re.compile(NONZERO['de'], re.I))
        self.assertRegex('с ненулевым весом', re.compile(NONZERO['ru'], re.I))
        self.assertNotRegex('с нулевым весом', re.compile(NONZERO['ru'], re.I))

    def test_only_absent_catalogs_and_own_drafts_may_be_written(self):
        with tempfile.TemporaryDirectory() as d:
            po = Path(d, 'Game.po')
            self.assertTrue(machine_draft(po))
            po.write_text(i18n_po.format_po(f'Language: de\nX-Machine-Translation: {MODEL}@1', []))
            self.assertTrue(machine_draft(po))
            po.write_text(i18n_po.format_po('Language: de\nLast-Translator: Claude', []))
            self.assertFalse(machine_draft(po))
            po.write_text(i18n_po.format_po(f'Language: de\nX-Machine-Translation: {MODEL}-other@1', []))
            self.assertFalse(machine_draft(po))


class MixedRunTest(unittest.TestCase):
    """A game's catalogs and overrides are written all together or not at all, and its credits
    are never changed"""
    GAME = 'etjoa002/QIGame'

    INFO = 'Hello.\n\n## Progress saving\n\nIn your browser.\n\n## Credits\n\nUs.'

    def run_tool(self, d, *extra, info=None):
        content, drafts, out = Path(d, 'content'), Path(d, 'drafts'), Path(d, 'i18n')
        pot = content / 'templates' / self.GAME.lower() / 'Game.pot'
        pot.parent.mkdir(parents=True, exist_ok=True)
        pot.write_text(i18n_po.format_po('Language: en', [i18n_po.Entry(self.INFO, refs=['Game.lean:9'])]))
        drafts.mkdir(exist_ok=True)
        for lang in LANGUAGES:
            # one language without its drafts (uk unless the test wrote it): an error, so nothing
            # is written; `info` replaces a language's text
            if lang != 'uk':
                text = (info or {}).get(lang, self.INFO.replace('Hello', f'Hallo-{lang}'))
                (drafts / f'translations-{lang}.json').write_text(json.dumps({self.INFO: text}))
        games = (ROOT / 'content/games.json').read_text()
        argv = ['prepare', '--content', str(content), '--drafts', str(drafts), '--game', self.GAME,
                '--output', str(out), '--report', str(Path(d, 'report.json')), *extra]
        with mock.patch.object(sys, 'argv', argv), contextlib.redirect_stdout(io.StringIO()) as log:
            rc = prepare_game_translations.main()
        self.assertEqual((ROOT / 'content/games.json').read_text(), games)
        return rc, log.getvalue(), out / self.GAME

    def test_a_language_with_errors_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            rc, log, game = self.run_tool(d)
            self.assertEqual(rc, 1)
            self.assertIn('nothing written', log)
            self.assertFalse(game.exists())

    def test_distinct_fractions_with_a_common_prefix(self):
        self.INFO = 'Hello. Change the tolerance from 1/100 to 1/1000.'
        with tempfile.TemporaryDirectory() as d:
            drafts = Path(d, 'drafts')
            drafts.mkdir()
            uk = drafts / 'translations-uk.json'
            uk.write_text(json.dumps({self.INFO: 'Змініть допуск з 1/100 на 1/1000.'}))
            rc, log, game = self.run_tool(d)
            self.assertEqual(rc, 0, log)
            self.assertTrue((game / 'uk/Game.po').exists())
            uk.write_text(json.dumps({self.INFO: 'Змініть допуск з 1/1000 на 1/1000.'}))
            rc, log, _ = self.run_tool(d)
            self.assertEqual(rc, 1, log)

    def test_a_reviewed_catalog_protects_the_whole_game(self):
        with tempfile.TemporaryDirectory() as d:
            de = Path(d, 'i18n', self.GAME, 'de', 'Game.po')
            de.parent.mkdir(parents=True)
            reviewed = i18n_po.format_po('Language: de\nLast-Translator: Claude', [])
            de.write_text(reviewed)
            (de.parent.parent / 'app-overrides.json').write_text('{}')
            Path(d, 'drafts').mkdir()
            Path(d, 'drafts', 'translations-uk.json').write_text(json.dumps({self.INFO: self.INFO.replace('Hello', 'Привіт')}))
            rc, log, game = self.run_tool(d)
            self.assertEqual(rc, 0)
            self.assertIn('translations this tool did not write (de)', log)
            self.assertEqual(de.read_text(), reviewed)
            self.assertEqual(sorted(p.name for p in game.iterdir()), ['app-overrides.json', 'de'])
            self.assertEqual((game / 'app-overrides.json').read_text(), '{}')

    def test_drafts_of_all_languages_are_written(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, 'drafts').mkdir()
            Path(d, 'drafts', 'translations-uk.json').write_text(json.dumps({self.INFO: self.INFO.replace('Hello', 'Привіт')}))
            rc, _, game = self.run_tool(d)
            self.assertEqual(rc, 0)
            for lang in LANGUAGES:
                po = game / lang / 'Game.po'
                self.assertTrue(po.exists() and machine_draft(po), lang)
            overrides = json.loads((game / 'app-overrides.json').read_text())
            self.assertNotIn('Progress saving', overrides['Game.lean:9']['de'][0][1])
            # drafts again over drafts: a changed draft is written
            changed = self.INFO.replace('Hello', 'Guten Tag')
            rc, _, game = self.run_tool(d, info={'de': changed})
            self.assertEqual(rc, 0)
            self.assertEqual(i18n_po.parse((game / 'de' / 'Game.po').read_text())[1][0].msgstr, changed)
            overrides = json.loads((game / 'app-overrides.json').read_text())
            self.assertEqual(overrides['Game.lean:9']['de'][0][0], changed)

    def test_overrides_that_fail_write_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, 'drafts').mkdir()
            Path(d, 'drafts', 'translations-uk.json').write_text(json.dumps({self.INFO: self.INFO.replace('Hello', 'Привіт')}))
            # the overrides cannot be made (as for a Game Info whose sections do not match)
            failing = mock.Mock(side_effect=ValueError('de: Game Info sections do not match'))
            with mock.patch.object(prepare_game_translations, 'neutral_progress', failing):
                rc, log, game = self.run_tool(d)
            failing.assert_called_once()
            self.assertIn('app overrides', log)
            self.assertEqual(rc, 1)
            self.assertFalse(game.exists())


if __name__ == '__main__':
    unittest.main()
