"""Localized UI fixtures must retain commands and student-chosen names."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from localize_hint_cases import render_hint, table_cells, translate


class HintLocalizationTest(unittest.TestCase):
    def test_command_keeps_the_students_variable_name(self):
        hint = {'rawText': 'Try `cases «{c}»`.', 'text': 'Try `cases opponent`.',
                'varNames': [['c', 'opponent']]}
        self.assertEqual(render_hint(hint, {'Try §0.': 'Попробуйте §0.'}),
                         'Попробуйте `cases opponent`.')

    def test_missing_translation_does_not_become_english(self):
        with self.assertRaises(ValueError):
            translate('A conceptual prompt.', {})

    def test_expected_table_retains_numeric_cells(self):
        self.assertEqual(table_cells('| Порядок | Байт |\n|---|---|\n| Первый | `244` |'),
                         [['Порядок', 'Байт'], ['Первый', '244']])
        self.assertIsNone(table_cells('This introduction has no table.'))


if __name__ == '__main__':
    unittest.main()
