#!/usr/bin/env python3
"""Localize real hint-UI cases against the dictionaries in finalized content.

localize_hint_cases.py CASES.json CONTENT_DIRECTORY LANGUAGE OUT.json
Missing translations fail rather than silently testing English fallbacks.
"""
import argparse
import copy
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'content'))
import i18n_po

# Independent UI expectations for the languages exercised by this regression.
UI_LABELS = {
    'en': dict(next='Next hint', failed='Failed command', completed='Level completed!'),
    'ru': dict(next='Следующая подсказка', failed='Ошибка при выполнении команды', completed='Уровень пройден!'),
    'uk': dict(next='Наступна підказка', failed='Невдала команда', completed='Рівень пройдено!'),
}


def translate(text, dictionary):
    _, blocks = i18n_po.extract_code_blocks(text)
    for key in i18n_po.lookup_keys(text):
        if key in dictionary:
            return i18n_po.expand(dictionary[key], blocks)
    raise ValueError('Translation missing: ' + text[:120])


def render_hint(hint, dictionary):
    text = translate(hint.get('rawText') or hint['text'], dictionary)
    names = dict(hint.get('varNames', []))
    return re.sub(r'«\{(.*?)\}»', lambda m: names[m[1]], text)


def table_cells(text):
    lines = text.splitlines()
    for index, line in enumerate(lines[1:], 1):
        if re.fullmatch(r'\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*', line):
            rows = [lines[index - 1]]
            for row in lines[index + 1:]:
                if '|' not in row or not row.strip():
                    break
                rows.append(row)
            return [[c.strip().replace('`', '').replace('**', '')
                     for c in row.strip().strip('|').split('|')] for row in rows]
    return None


def localize(cases, content, language):
    result = copy.deepcopy(cases)
    for row in result:
        directory = content / 'tree/games' / row['game']
        dictionary = {} if language == 'en' else json.loads((directory / '.i18n' / language / 'Game.json').read_text())
        text = (lambda value: value) if language == 'en' else (lambda value: translate(value, dictionary))
        metadata = json.loads((directory / f'.lake/gamedata/level__{row["world"]}__{row["level"]}.json').read_text())
        row['language'] = language
        row['ui_labels'] = UI_LABELS[language]
        row['catalog_title'] = text('Game Theory') if row['game'].endswith('gametheorygame') else None
        row['title'] = text(row['title'])
        row['expected_table'] = table_cells(text(metadata['introduction']))
        for step in row['steps']:
            hints = step['raw_hints']
            step['visible'] = [(h['text'] if language == 'en' else render_hint(h, dictionary)) for h in hints if not h['hidden']]
            step['hidden'] = [(h['text'] if language == 'en' else render_hint(h, dictionary)) for h in hints if h['hidden']]
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('cases', type=Path)
    p.add_argument('content', type=Path)
    p.add_argument('language', choices=UI_LABELS)
    p.add_argument('output', type=Path)
    a = p.parse_args()
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(localize(json.loads(a.cases.read_text()), a.content,
                                           a.language), ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    main()
