"""Draft preparation must preserve the executable and structural parts of hints."""
import unittest

from translate_catalog import parts, protected, restored, sentence_checkpoint


class ProtectedTextTest(unittest.TestCase):
    def test_unquoted_quantum_notation_survives(self):
        text = 'X₁ sends |00⟩ to |10⟩; Alice=0, JointProb n/d, ket0 and ℂ.'
        encoded, values = protected(text)
        self.assertNotIn('|00⟩', encoded)
        self.assertNotIn('Alice=0', encoded)
        self.assertEqual(restored(encoded, values), text)
    def test_new_template_pass_keeps_other_games_cached_sentences(self):
        saved = {'Other game.': 'Andere Partie.', 'Shared.': 'Alt.'}
        current = {'Shared.': 'Gemeinsam.', 'New.': None}
        self.assertEqual(sentence_checkpoint(saved, current), {
            'Other game.': 'Andere Partie.', 'Shared.': 'Gemeinsam.'})
    def test_interpolated_names_links_and_code_markers_survive_reordering(self):
        text = 'Use §3 with «{h}»; see [Lean](https://lean-lang.org) and <em>{name}</em>.'
        encoded, values = protected(text)
        self.assertNotIn('{h}', encoded)
        self.assertNotIn('https:', encoded)
        self.assertEqual(restored(encoded, values), text)
        markers = ['§' + str(i) for i in range(len(values))]
        result = restored(' '.join(reversed(markers)), values)
        self.assertIsNotNone(result)
        self.assertIn('«{h}»', result)

    def test_missing_or_duplicated_markers_are_rejected(self):
        _, values = protected('Use §0 and {h}.')
        self.assertIsNone(restored('§0', values))
        self.assertIsNone(restored('§0 §0 §1', values))
        self.assertEqual(restored('§ 0 §1', values), '§0 {h}')

    def test_paragraphs_headings_and_list_prefixes_are_preserved(self):
        text = '\n# Heading\n\nA sentence. Another sentence.\n\n* First item\n* Second item\n'
        chunks = parts(text)
        self.assertEqual(''.join(s for _, s in chunks), text)
        translatable = [s for yes, s in chunks if yes]
        self.assertIn('Heading', translatable)
        self.assertIn('Another sentence.', translatable)
        self.assertNotIn('* First item', translatable)

    def test_table_structure_is_preserved(self):
        text = 'Weights:\n\n| Sent | Weight |\n|---|:---:|\n| First output | 1 |\n| `a \\| b` | 2.5 |\n\nAfter.'
        chunks = parts(text)
        self.assertEqual(''.join(s for _, s in chunks), text)
        translatable = [s for yes, s in chunks if yes]
        self.assertEqual(translatable, ['Weights:', 'Sent', 'Weight', 'First output', '`a \\| b`', 'After.'])
        fixed = ''.join(s for yes, s in chunks if not yes)
        self.assertIn('|---|:---:|', fixed)
        # each row stays on its own line, with all its pipes
        drafted = ''.join(s.upper() if yes else s for yes, s in chunks)
        self.assertEqual(drafted.splitlines()[2:6],
                         ['| SENT | WEIGHT |', '|---|:---:|', '| FIRST OUTPUT | 1 |', '| `A \\| B` | 2.5 |'])


if __name__ == '__main__':
    unittest.main()
