import copy
import json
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

    def test_published_lessons_keep_their_identifiers_and_order(self):
        # Notebooks from released versions refer to these identifiers.
        published = json.loads((ROOT / 'tests/published-0.10.2.json').read_text())
        lessons = {l['id']: [e['id'] for e in l['exercises']]
                   for c in build.course.CHAPTERS for l in c['lessons']}
        self.assertEqual({k: v for k, v in lessons.items() if k in published}, published)
        self.assertEqual([k for k in lessons if k in published], list(published))

    def test_new_lessons_follow_the_published_core(self):
        ids = [l['id'] for c in build.course.CHAPTERS for l in c['lessons']]
        self.assertEqual(ids[ids.index('audit') + 1], 'record-update')
        self.assertEqual(ids[ids.index('outbox-cases') + 1], 'goal-view')

    def test_broken_sorting_questions_and_tables_are_rejected(self):
        data = build.localize(build.source(), ['en', 'ru'], {})
        data['locales'] = ['en', 'ru']
        build.validate(data)
        lessons = lambda d: {l['id']: l for c in d['chapters'] for l in c['lessons']}
        for damage in (
            lambda d: lessons(d)['nobody']['exercises'][0]['items'][0].update(group=2),
            lambda d: [i.update(group=0) for i in lessons(d)['nobody']['exercises'][0]['items']],
            lambda d: lessons(d)['slices']['table']['rows'][0].pop(),
            lambda d: d['chapters'][-1].pop('optional'),
            lambda d: d['chapters'].insert(0, d['chapters'].pop()),
        ):
            broken = copy.deepcopy(data)
            damage(broken)
            with self.assertRaises(AssertionError):
                build.validate(broken)

    def test_graduation_hints_do_not_reveal_the_answer(self):
        chapter = next(c for c in build.course.CHAPTERS if c['id'] == 'outbox')
        for lesson in chapter['lessons']:
            for e in lesson['exercises']:
                if e['kind'] != 'sort':
                    right = e['options'][e['correct']]
                    for lang in ('en', 'ru'):
                        last = e['hints'][-1][lang]
                        self.assertNotEqual(last, right['feedback'][lang])
                        self.assertNotIn(right['text'][lang], last)


if __name__ == '__main__':
    unittest.main()
