"""Shared progress wording must remain true for both native and browser storage."""
import unittest

from prepare_game_translations import i18n_po, neutral_progress, polish, reviewed_sentences, NONZERO


class SharedWordingTest(unittest.TestCase):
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


if __name__ == '__main__':
    unittest.main()
