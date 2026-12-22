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

    def test_table_without_outer_pipes(self):
        text = 'Sent | Weight\n--- | ---:\nFirst output | 1'
        chunks = parts(text)
        self.assertEqual(''.join(s for _, s in chunks), text)
        self.assertEqual([s for yes, s in chunks if yes], ['Sent', 'Weight', 'First output'])
        self.assertIn((False, '--- | ---:'), chunks)

    def test_kets_outside_tables_keep_their_protection(self):
        text = '|ψ⟩ is a state. It is normalized.\n|0⟩ and |1⟩ span the space.'
        chunks = parts(text)
        self.assertEqual(''.join(s for _, s in chunks).replace('\n', ' '), text.replace('\n', ' '))
        translatable = [s for yes, s in chunks if yes]
        self.assertEqual(translatable[0], '|ψ⟩ is a state.')
        self.assertIn('|0⟩ and |1⟩ span the space.', translatable[1])
        encoded, values = protected(translatable[0])
        self.assertNotIn('ψ', encoded)
        self.assertEqual(restored(encoded, values), translatable[0])
        # in a table cell, a ket's pipe is not a column
        row = parts('| State | Amplitude |\n|---|---|\n| |ψ⟩ here | 1 |')
        self.assertIn('|ψ⟩ here', [s for yes, s in row if yes])

    def test_cell_pipe_before_a_pair_is_not_a_ket(self):
        """a column's pipe followed by ⟨x, y⟩ in the next cell does not start a ket"""
        text = '| Value | Meaning | Count |\n|---|---|---|\n| 0xCAFE | Point ⟨x, y⟩ | 3 |'
        chunks = parts(text)
        self.assertEqual(''.join(s for _, s in chunks), text)
        self.assertEqual([s for yes, s in chunks if yes], ['Value', 'Meaning', 'Count', 'Point ⟨x, y⟩'])
        encoded, values = protected('Point ⟨x, y⟩')
        self.assertEqual(restored(encoded, values), 'Point ⟨x, y⟩')
        # kets and bras are still notation
        self.assertNotIn('ψ', protected('the state |ψ⟩ and ⟨φ| here')[0])

    def test_hexadecimal_cells_are_not_translated(self):
        text = '| Opcode | Value |\n|---|---|\n| OP_RETURN marker | 0x6a |\n| Magic | 0xCAFE |'
        chunks = parts(text)
        self.assertEqual(''.join(s for _, s in chunks), text)
        translatable = [s for yes, s in chunks if yes]
        self.assertEqual(translatable, ['Opcode', 'Value', 'OP_RETURN marker', 'Magic'])


if __name__ == '__main__':
    unittest.main()
