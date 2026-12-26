#!/usr/bin/env python3
"""Build the shared, entirely offline Lean reading course."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import course
from console_code import add_code

LOCALES = ['de', 'en', 'es', 'fr', 'it', 'ko', 'pt-BR', 'ru', 'uk', 'zh']
LANGUAGE_NAMES = dict(zip(LOCALES, ['Deutsch', 'English', 'Español', 'Français', 'Italiano', '한국어', 'Português (Brasil)', 'Русский', 'Українська', '简体中文']))
INLINE = re.compile(r'`([^`]+)`')


def source():
    data = course.build()
    add_code(data)
    ui = json.loads((HERE / 'ui.json').read_text())
    assert ui['en'].keys() == ui['ru'].keys()
    data['ui'] = {k: {'en': v, 'ru': ui['ru'][k]} for k, v in ui['en'].items()}
    # Short interface actions are authored in context, independently of model drafts.
    for lang, messages in ui.items():
        if lang not in ('en', 'ru'):
            for key, value in messages.items():
                data['ui'][key][lang] = value
    return data


def strings(node):
    if isinstance(node, dict):
        if 'en' in node and 'ru' in node:
            if node['en'] != node['ru']:
                yield node['en']
        else:
            for value in node.values():
                yield from strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from strings(value)


def localize(node, locales, catalogs):
    if isinstance(node, dict):
        if 'en' in node and 'ru' in node:
            result = {}
            for lang in locales:
                if lang in node:
                    result[lang] = node[lang]
                elif node['en'] == node['ru']:
                    result[lang] = node['en']  # code, symbols and proper names
                else:
                    result[lang] = catalogs[lang][node['en']]
                if not result[lang].strip():
                    raise ValueError(f'Empty {lang} text: {node["en"]}')
                if Counter(INLINE.findall(result[lang])) != Counter(INLINE.findall(node['en'])):
                    raise ValueError(f'Changed inline Lean code in {lang}: {node["en"]}')
            return result
        return {k: localize(v, locales, catalogs) for k, v in node.items()}
    if isinstance(node, list):
        return [localize(v, locales, catalogs) for v in node]
    return node


def validate(data):
    locales = set(data['locales'])
    lessons = [l for c in data['chapters'] for l in c['lessons']]
    terms = {t['id'] for t in data['inventory']}
    assert len(terms) == len(data['inventory'])
    assert len({l['id'] for l in lessons}) == len(lessons)
    assert len({c['id'] for c in data['chapters']}) == len(data['chapters'])
    assert all(c['lessons'] for c in data['chapters'])
    # Chapters of a world stand together, so the reading order follows the worlds.
    worlds = [w['id'] for w in data['worlds']]
    assert list(dict.fromkeys(c['world'] for c in data['chapters'])) == worlds
    assert len(worlds) == 1 + sum(a['world'] != b['world'] for a, b in zip(data['chapters'], data['chapters'][1:]))
    optional = {w['id'] for w in data['worlds'] if w.get('optional')}
    assert all((c['world'] in optional) == bool(c.get('optional')) for c in data['chapters'])
    for lesson in lessons:
        assert lesson['code'].strip() and lesson['exercises'], lesson['id']
        assert set(lesson['terms']) <= terms, lesson['id']
        assert len({e['id'] for e in lesson['exercises']}) == len(lesson['exercises'])
        if 'table' in lesson:
            assert lesson['table']['rows'], lesson['id']
            assert {len(row) for row in lesson['table']['rows']} == {len(lesson['table']['head'])}, lesson['id']
        for exercise in lesson['exercises']:
            assert len(exercise['hints']) == 3, (lesson['id'], exercise['id'])
            assert set(exercise['question']) == locales
            if exercise['kind'] == 'fill':
                assert exercise['template'].count('___') == 1
                assert exercise['accepted'] and all(a.strip() for a in exercise['accepted'])
            elif exercise['kind'] == 'sort':
                # The notebook stores one digit for each item.
                assert 2 <= len(exercise['groups']) <= 3 and 3 <= len(exercise['items']) <= 6
                used = {item['group'] for item in exercise['items']}
                assert used == set(range(len(exercise['groups']))), (lesson['id'], exercise['id'])
                for lang in locales:
                    for part in ([g[lang] for g in exercise['groups']], [i['text'][lang] for i in exercise['items']]):
                        assert len(set(part)) == len(part), (lesson['id'], exercise['id'], lang)
            else:
                assert len(exercise['options']) == 3 and exercise['correct'] in range(3)
                for lang in locales:
                    answers = [o['text'][lang] for o in exercise['options']]
                    assert len(set(answers)) == 3, (lesson['id'], exercise['id'], lang)
    return len(lessons), sum(len(l['exercises']) for l in lessons)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--languages', nargs='+', choices=LOCALES, default=LOCALES)
    parser.add_argument('--template-out', type=Path)
    args = parser.parse_args()
    data = source()
    if args.template_out:
        args.template_out.parent.mkdir(parents=True, exist_ok=True)
        entries = sorted(set(strings(data)))
        text = 'msgid ""\nmsgstr "Content-Type: text/plain; charset=UTF-8\\n"\n\n'
        text += '\n\n'.join('msgid ' + json.dumps(s, ensure_ascii=False) + '\nmsgstr ""' for s in entries)
        args.template_out.write_text(text + '\n')
        print(f'{len(entries)} translatable texts: {args.template_out}')
    if not args.out:
        if not args.template_out:
            parser.error('--out or --template-out is required')
        return
    catalogs = {lang: json.loads((HERE / 'locales' / f'{lang}.json').read_text())
                for lang in args.languages if lang not in ('en', 'ru')}
    data = localize(data, args.languages, catalogs)
    data['ui'] = {lang: {key: value[lang] for key, value in data['ui'].items()} for lang in args.languages}
    for lang in args.languages:
        data['ui'][lang]['languageName'] = LANGUAGE_NAMES[lang]
    data['locales'] = args.languages
    counts = validate(data)
    args.out.mkdir(parents=True, exist_ok=True)
    shutil.copytree(HERE / 'ui', args.out, dirs_exist_ok=True)
    # copytree preserves the source directory mode, including Nix store 0555.
    # The generated course and companion must still be writable by this builder.
    args.out.chmod(0o755)
    (args.out / 'course.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    companion = subprocess.check_output([sys.executable, str(HERE / 'course.py'), '--lean'], text=True)
    (args.out / 'Examples.lean').write_text(companion)
    print(f'Lean Reader: {counts[0]} lessons, {counts[1]} exercises, {len(args.languages)} languages')


if __name__ == '__main__':
    main()
