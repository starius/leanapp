"""content/console_levels.py: a level's file as code for the console."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'content'))
from console_levels import level_code, write  # noqa: E402

LEVEL = '''import Game.Metadata
import Mathlib.Tactic.Ring -- for `ring`

World "Addition"
Level 2
Title "A \\"quoted\\" title"

namespace MyNat

Introduction "
theorem not_code : False
"

variable (a : ℕ)

/-- a helper -/
lemma helper : a + 0 = a := by
  Hint "a hint of the helper"
  rfl

/-- The docs of the statement -/
TheoremDoc MyNat.add_zero as "add_zero" in "+"

@[simp]
Statement add_zero (h : a = 0) :
    a + 0 = a := by
  Hint "Use {h}"
  rw [h]

NewTactic rw

end MyNat
'''


class LevelCodeTest(unittest.TestCase):
    def test_a_level_without_the_games_commands_and_solution(self):
        code = level_code(LEVEL, 'add_zero', True, frozenset())
        self.assertEqual(code['header'], 'import Game.Metadata\nimport Mathlib.Tactic.Ring')
        self.assertTrue(code['setup'].startswith('namespace MyNat\n\nvariable (a : ℕ)'), code['setup'])
        self.assertIn('lemma helper : a + 0 = a := by\n  rfl', code['setup'].replace('\n\n  rfl', '\n  rfl'))
        for text in ('Hint', 'not_code', 'quoted', 'Level', 'TheoremDoc', 'rw [h]', 'NewTactic', '/--'):
            self.assertNotIn(text, code['setup'] + code['statement'])
        self.assertEqual(code['statement'], '@[simp] theorem add_zero (h : a = 0) :\n    a + 0 = a := by')

    def test_the_first_steps_of_the_game_are_in_the_statement(self):
        text = 'import G\nStatement (preamble := intro x) : ∀ x : Nat, x = x := by\n  rfl\n'
        self.assertEqual(level_code(text, '', True, frozenset())['statement'],
                         'example : ∀ x : Nat, x = x := by\n  intro x')

    def test_a_name_that_the_library_has_is_an_example(self):
        text = 'import G\nnamespace Nat\nStatement prime_two : 1 = 1 := by\n  rfl\n'
        self.assertIn('theorem prime_two', level_code(text, 'prime_two', True, frozenset())['statement'])
        self.assertEqual(level_code(text, 'prime_two', True, frozenset({'Nat.prime_two'}))['statement'],
                         'example : 1 = 1 := by')
        self.assertIn('theorem prime_two',
                      level_code(text, 'prime_two', True, frozenset({'prime_two'}))['statement'])

    def test_data_is_a_definition(self):
        text = 'import G\nStatement two : Nat := by\n  exact 2\n'
        self.assertEqual(level_code(text, 'two', False, frozenset())['statement'], 'def two : Nat := by')

    def test_a_game_is_written_by_world_and_level(self):
        with TemporaryDirectory() as tmp:
            content, out = Path(tmp) / 'content', Path(tmp) / 'out'
            game = content / 'tree/games/a/b'
            data = game / '.lake/gamedata'
            data.mkdir(parents=True)
            (game / 'Game').mkdir()
            (content / 'games.json').write_text(json.dumps([{'owner': 'A', 'repo': 'B', 'dir': 'games/a/b'}]))
            (data / 'game.json').write_text(json.dumps({'worldSize': {'One': 2}}))
            (data / 'level__One__1.json').write_text(json.dumps({'module': '[anonymous]', 'statementName': ''}))
            (data / 'level__One__2.json').write_text(json.dumps({'module': 'Game.L2', 'statementName': ''}))
            (game / 'Game/L2.lean').write_text('import G\nStatement : 1 = 1 := by\n  rfl\n')
            write(content, out)
            self.assertEqual(json.loads((out / 'a/b.json').read_text()),
                             {'One': [None, {'header': 'import G', 'setup': '', 'statement': 'example : 1 = 1 := by'}]})


if __name__ == '__main__':
    unittest.main()
