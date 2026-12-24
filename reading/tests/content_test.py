import importlib.util
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import build
import translate


class ContentTests(unittest.TestCase):
    def test_literal_code_and_its_newlines_survive_translation_segmentation(self):
        text = 'Read `def f (n : Nat) :=\n  n + 1`. Then call `f 3`.'
        pieces = translate.reader_parts(text)
        self.assertIn('`def f (n : Nat) :=\n  n + 1`', ''.join(s for _, s in pieces))
        for should_translate, piece in pieces:
            if should_translate:
                protected, values = translate.translate_catalog.protected(piece)
                self.assertEqual(translate.translate_catalog.restored(protected, values), piece)

    def test_missing_or_changed_translations_fail_closed(self):
        node = dict(en='Read `Nat`.', ru='Читайте `Nat`.')
        with self.assertRaises(KeyError):
            build.localize(node, ['de'], {'de': {}})
        with self.assertRaisesRegex(ValueError, 'inline Lean code'):
            build.localize(node, ['de'], {'de': {'Read `Nat`.': 'Lies `Int`.'}})

    def test_code_choices_are_not_translated_as_prose(self):
        node = dict(en='fun n => n + 1', ru='fun n => n + 1')
        self.assertEqual(build.localize(node, ['de', 'zh'], {'de': {}, 'zh': {}}),
                         dict(de=node['en'], zh=node['en']))


if __name__ == '__main__':
    unittest.main()
