#!/usr/bin/env python3
"""Assemble checked, static game catalogs from local translation drafts.

  prepare_game_translations.py --content CONTENT --drafts DRAFTS --game OWNER/REPO ...
                              [--output content/i18n] [--report REPORT.json] [--replace-reviewed]

Requires drafts/sentence caches for the built translation templates. Detected
corruption falls back to English; reports distinguish translated and fallback entries.
Applies reviewed titles and terminology, preserves code/math/interpolations
(ru/uk «произведение»/«добуток» for "product" only in the games listed under
mathematicalProducts in tools/translation_terms.json), and writes a report of missing/invalid texts and nonzero-language checks.
Language fluency and mathematical meaning still need review; these are machine
translations with technical checks, not certified native-speaker translations.

A game's nine catalogs and its app overrides are written together or not at all. A catalog
this tool did not write (no X-Machine-Translation header of its model) is a translation made or
reviewed otherwise: the game is then left alone, unless --replace-reviewed. The credits in
games.json are not changed: the review step names who translated and reviewed a translation.
"""
import argparse
from collections import Counter
from dataclasses import replace
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'content'))
import i18n_po
from i18n_tool import check_entry
from translate_catalog import IMMUTABLE, RAW_NOTATION, BARE_IDENTIFIERS, parts, protected, restored

LANGUAGES = ['de', 'es', 'fr', 'it', 'ko', 'pt-BR', 'ru', 'uk', 'zh']
NONZERO = dict(zip(LANGUAGES, [
    r'nicht.?null|nicht.?nullem|ungleich\s+null|von\s+null\s+verschieden|nicht\w*\s+verschwind',
    r'no\s+(?:(?:es|son)\s+)?nul|distint\w*\s+de\s+cero|diferent\w*\s+de\s+cero',
    r'non.?nul|pas\s+nul|différent\w*\s+de\s+zéro',
    r'non\s+nul|divers\w*\s+da\s+zero',
    r'(?:0|영|제로).*(?:아니|아닌|아닙|아님|아닐|않)|비.?제로|비.?영|비\s*0',
    r'não\s+nul|diferent\w*\s+de\s+zero|distint\w*\s+de\s+zero',
    r'не.?нул|не\s+рав(?:ен|на|ны|но)\s+нулю|отлич\w*\s+от\s+нуля',
    r'не.?нул|не є нул|не\s+дорівню(?:є|ють)\s+нулю|відмін\w*\s+від\s+нуля',
    r'非零|不[为為等于於]+[零0]|不[是为為][零0]',
]))

MODEL = 'JustFrederik/nllb-200-distilled-600M-ct2-int8'


def translation_quality_issues(source, text):
    """Conservative checks for damaged glyphs and bare teaching-code identifiers."""
    issues = []
    if any(mark in text and mark not in source for mark in ('⁇', '\ufffd')):
        issues.append('unrecognized replacement glyph')
    for identifier, count in Counter(BARE_IDENTIFIERS.findall(source)).items():
        pattern = r'(?<![A-Za-z0-9_])' + re.escape(identifier) + r'(?![A-Za-z0-9_])'
        if len(re.findall(pattern, text)) != count:
            issues.append('bare Lean identifier differs: ' + identifier)
    for symbol in ('⊗', '†'):
        if source.count(symbol) != text.count(symbol):
            issues.append('mathematical symbol differs: ' + symbol)
    return issues


def mathematical_products(source, text, lang):
    """Product terminology for these mathematics courses, including noun agreement."""
    if lang not in ('ru', 'uk') or not re.search(r'\bproducts?\b', source, re.I):
        return text

    def substitute(mapping):
        nonlocal text
        for old in sorted(mapping, key=len, reverse=True):
            text = re.sub(r'\b' + re.escape(old) + r'\b',
                          lambda m: mapping[old].capitalize() if m[0][0].isupper() else mapping[old],
                          text, flags=re.I)

    if lang == 'ru':
        substitute({
            'состояние продукта': 'состояние-произведение',
            'состояния продукта': 'состояния-произведения',
            'состояний продукта': 'состояний-произведений',
            'состоянии продукта': 'состоянии-произведении',
            'состоянием продукта': 'состоянием-произведением',
            'продуктовое состояние': 'состояние-произведение',
            'продуктовые состояния': 'состояния-произведения',
            'кросс-продукты': 'перекрёстные произведения',
            'внутренний продукт': 'скалярное произведение',
            'внутреннего продукта': 'скалярного произведения',
            'внутренним продуктом': 'скалярным произведением',
            'внутреннем продукте': 'скалярном произведении',
            'внутренние продукты': 'скалярные произведения',
        })
        agreement = {
            'тензорный': 'тензорное', 'матричный': 'матричное',
            'скалярный': 'скалярное', 'заказанный': 'упорядоченное',
            'упорядоченный': 'упорядоченное', 'смешанный': 'смешанное',
            'нулевой': 'нулевое', 'данный': 'данное', 'такой': 'такое',
            'этот': 'это', 'любой': 'любое', 'один': 'одно', 'каждый': 'каждое',
            'пустой': 'пустое', 'внешний': 'внешнее', 'новый': 'новое',
            'первый': 'первое', 'второй': 'второе', 'последний': 'последнее',
        }
        adjectives = '|'.join(agreement)
        text = re.sub(r'\b(' + adjectives + r')(?=\s+(?:(?:' + adjectives + r')\s+)*продукт\b)',
                      lambda m: agreement[m[0].lower()].capitalize() if m[0][0].isupper()
                      else agreement[m[0].lower()], text, flags=re.I)
        substitute({'продукт': 'произведение', 'продукта': 'произведения',
                    'продукту': 'произведению', 'продуктом': 'произведением',
                    'продукте': 'произведении', 'продукты': 'произведения',
                    'продуктов': 'произведений', 'продуктам': 'произведениям',
                    'продуктами': 'произведениями', 'продуктах': 'произведениях',
                    'заказанных произведений': 'упорядоченных произведений',
                    'заказанного произведения': 'упорядоченного произведения'})
        text = re.sub(r'(произведение(?: §\d+)?) равен\b', r'\1 равно', text, flags=re.I)
        text = re.sub(r'(произведение), который\b', r'\1, которое', text, flags=re.I)
    else:
        substitute({
            'стан продукту': 'добутковий стан', 'стану продукту': 'добуткового стану',
            'стані продукту': 'добутковому стані', 'станів продукту': 'добуткових станів',
            'продуктова держава': 'добутковий стан',
            'продуктовому статусі': 'добутковому стані',
            'внутрішній продукт': 'скалярний добуток',
            'внутрішнього продукту': 'скалярного добутку',
            'внутрішнім продуктом': 'скалярним добутком',
            'внутрішні продукти': 'скалярні добутки',
            'продуктовий': 'добутковий', 'продуктового': 'добуткового',
            'продуктовому': 'добутковому', 'продуктових': 'добуткових',
            'продуктова': 'добуткова', 'продуктний': 'добутковий',
            'продуктні': 'добуткові', 'продукт': 'добуток', 'продукту': 'добутку',
            'продукта': 'добутку', 'продукті': 'добутку', 'продуктом': 'добутком',
            'продукти': 'добутки', 'продуктів': 'добутків', 'продуктам': 'добуткам',
            'продуктами': 'добутками', 'продуктах': 'добутках',
            'перекресні добутки': 'перехресні добутки',
        })
    return text


def polish(source, text, lang, drafts, titles, products=False):
    """A draft with the reviewed titles and terms; `products`: the game's "product" is a
    mathematical one (mathematicalProducts of tools/translation_terms.json)"""
    if products:
        text = mathematical_products(source, text, lang)
    for english in sorted(titles, key=len, reverse=True):
        correct = titles[english][lang]
        if source == english:
            return correct
        if english in source:
            old = drafts.get(english, '')
            if old and old != correct and len(old) > 3:
                text = text.replace(old, correct)
            text = text.replace(english, correct)
    # Repair whitespace inserted just inside emphasis markers by MT engines.
    text = re.sub(r'(?<!\*)(\*\*)(?!\*)([ \t]*[^*\s][^*\n]*?)\1(?!\*)',
                  lambda m: m[1] + m[2].strip() + m[1], text)
    low = source.lower()
    if not re.search(r'(?m)^#{1,6} ', source):
        text = re.sub(r'(?m)^#{1,6} ', '', text)
    if not re.search(r'(?m)^\s*(?:[*+-]|\d+\.)\s+', source):
        text = re.sub(r'(?m)^(?:[*+-]|\d+\.)\s+', '', text)
    if 'nonzero' in low or 'non-zero' in low:
        for old, new in {
            'de': [('außer Null', 'ungleich null')],
            'es': [('no cero', 'no nulo')],
            'fr': [('non zéro', 'non nul')],
            'it': [('non zero', 'non nullo')],
            'pt-BR': [('não-zero', 'não nulo'), ('não zero', 'não nulo')],
            'uk': [('ненільовою', 'ненульовою')],
        }.get(lang, []):
            text = text.replace(old, new)
    if 'amplitude' in low:
        for old, new in {
            'ru': [('ненормальные амплитуды', 'ненормированные амплитуды')],
            'ko': [('비정상적 진도', '정규화되지 않은 진폭'), ('양폭', '진폭'), ('앰플리튜드', '진폭')],
        }.get(lang, []):
            text = text.replace(old, new)
    if lang == 'de':
        if 'operator' in low:
            text = text.replace('Betreibern', 'Operatoren')
            text = text.replace('Betreiber', 'Operatoren' if 'operators' in low else 'Operator')
            text = re.sub(r'\b(jeden|einen|jedem|einem|dem) Operatoren\b', r'\1 Operator', text)
            text = text.replace('den Operatoren nach dem Namen', 'den Operator nach dem Namen')
            text = text.replace('Hadamard-Betreuer', 'Hadamard-Operator')
            text = text.replace('Hadamard-Operateur', 'Hadamard-Operator')
        if 'matrix' in low or 'matrices' in low:
            text = text.replace('Matratzen', 'Matrizen')
            text = text.replace('Matrix-Produktstatus', 'Matrixproduktzustand')
        if 'bond dimension' in low:
            text = re.sub(r'Dimension der Anleihe|Anleihe[n-]*[Dd]imension', 'Bindungsdimension', text)
        if 'indices' in low:
            text = text.replace('Indikatoren', 'Indizes')
        if 'physical index' in low or 'physical indices' in low:
            text = text.replace('physischen', 'physikalischen')
        if 'ordered product' in low:
            text = text.replace('bestellt', 'geordnet')
        if 'state' in low:
            text = text.replace('Staates', 'Zustands')
        if 'translation invariance' in low:
            text = text.replace('Übersetzungsunveränderlichkeit', 'Translationsinvarianz')
    elif lang in ('ru', 'uk'):
        if 'hadamard' in low:
            for wrong in ['Хадамард', 'Хадамар', 'Гадамард', 'Гадамар']:
                text = text.replace(wrong, 'Адамар')
    elif lang == 'pt-BR' and 'notation' in low:
        text = text.replace('notícia', 'notação').replace('Notícia', 'Notação')
    elif lang == 'ko' and 'operator' in low:
        text = text.replace('운영자', '연산자')
    elif lang == 'zh':
        if 'operator' in low:
            text = text.replace('运营商', '算符')
        if 'monoid' in low:
            text = text.replace('单体', '幺半群')
    if lang == 'pt-BR':
        for european, brazilian in [('ficheiros', 'arquivos'), ('ficheiro', 'arquivo'),
                ('ecrãs', 'telas'), ('ecrã', 'tela'), ('utilizadores', 'usuários'),
                ('utilizador', 'usuário'), ('factos', 'fatos'), ('facto', 'fato')]:
            text = re.sub(r'\b' + european + r'\b', brazilian, text)
        text = re.sub(r'é-lhe (mostrado|dado|apresentado)', r'é \1 a você', text)
        if re.search(r'\bpress\b', low):
            text = text.replace('Prima ', 'Pressione ').replace('prima ', 'pressione ')
        if 'trace' in low:
            text = text.replace('rastro', 'traço')
        if 'translation invariance' in low:
            text = text.replace('invariância de tradução', 'invariância por translação')
    return text


def from_sentences(text, sentences):
    output = []
    for translate, piece in parts(text):
        if translate and re.search('[A-Za-z]', IMMUTABLE.sub('', piece)):
            if piece not in sentences:
                return None
            output.append(sentences[piece])
        else:
            output.append(piece)
    return ''.join(output)


def reviewed_sentences(source, text, lang, sentences, approved):
    # Reassemble from the current sentence cache: a full-text draft may predate
    # an additional template pass or an updated protected-notation rule.
    text = from_sentences(source, sentences) or text
    for translate, piece in parts(source):
        if not translate:
            continue
        key, values = protected(piece)
        if lang in approved.get(key, {}) and piece in sentences:
            replacement = restored(approved[key][lang], values)
            if replacement is None:
                raise ValueError(f'{lang}: reviewed sentence markers do not match: {piece!r}')
            text = text.replace(sentences[piece], replacement)
    return text


WIP = dict(zip(['en'] + LANGUAGES, [
    '**Work in progress.** The game is still being developed. Levels may be added, changed or reordered, and your saved progress may then no longer match.',
    '**In Entwicklung.** Das Spiel wird weiterentwickelt. Level können hinzugefügt, geändert oder neu angeordnet werden. Dein gespeicherter Fortschritt passt dann möglicherweise nicht mehr zu den Leveln.',
    '**En desarrollo.** El juego sigue en desarrollo. Los niveles pueden añadirse, cambiarse o reordenarse, y tu progreso guardado puede dejar de corresponder a ellos.',
    '**En cours de développement.** Le jeu continue d’évoluer. Des niveaux peuvent être ajoutés, modifiés ou réorganisés ; votre progression enregistrée peut alors ne plus correspondre aux niveaux.',
    '**In sviluppo.** Il gioco è ancora in fase di sviluppo. I livelli possono essere aggiunti, modificati o riordinati e i progressi salvati potrebbero non corrispondere più ai livelli.',
    '**개발 중입니다.** 이 게임은 계속 개발되고 있습니다. 레벨이 추가, 변경되거나 순서가 바뀔 수 있으며, 저장된 진행 상황이 변경된 레벨과 맞지 않을 수 있습니다.',
    '**Em desenvolvimento.** O jogo continua em desenvolvimento. Níveis podem ser adicionados, alterados ou reordenados, e seu progresso salvo pode deixar de corresponder a eles.',
    '**Игра в разработке.** Игра продолжает развиваться. Уровни могут добавляться, изменяться или менять порядок, поэтому сохранённый прогресс может перестать соответствовать уровням.',
    '**Гра в розробці.** Гра продовжує розвиватися. Рівні можуть додаватися, змінюватися або змінювати порядок, тому збережений прогрес може вже не відповідати рівням.',
    '**开发中。** 游戏仍在持续开发。关卡可能会增加、修改或调整顺序，因此保存的进度可能与新版本的关卡不再对应。',
]))


def machine_draft(path):
    """whether a catalog is absent or one of this tool's drafts, which it may write again; a
    translation made or reviewed otherwise (another header) must not be replaced by a draft"""
    if not path.exists():
        return True
    header, _ = i18n_po.parse(path.read_text())
    return i18n_po.header_fields(header).get('X-Machine-Translation', '').startswith(MODEL + '@')


def neutral_progress(template, translations):
    """Keep the upstream catalogs intact; apply shared app/web wording afterward.

    The app supplies its own progress help. Browser-specific upstream advice is
    removed from Game Info, and the WIP warning is made platform-neutral.
    """
    overrides = {}
    for entry in template:
        source = entry.msgid
        texts = {'en': source, **{lang: entries[source] for lang, entries in translations.items()
                                 if entries.get(source)}}
        if '## Progress saving' in source:
            sections = re.split(r'(?m)(?=^## )', source)
            index = next(i for i, s in enumerate(sections) if s.startswith('## Progress saving'))
            pairs = {}
            for lang, text in texts.items():
                translated_sections = re.split(r'(?m)(?=^## )', text)
                if len(translated_sections) != len(sections):
                    raise ValueError(f'{lang}: Game Info sections do not match')
                neutral = ''.join(translated_sections[:index] + translated_sections[index + 1:])
                pairs[lang] = [[text, neutral]]
            overrides[entry.refs[0].split()[0]] = pairs
        elif 'progress saved in your browser' in source:
            pairs = {}
            for lang, text in texts.items():
                footer = text.rsplit('\n\n', 1)[-1]
                pairs[lang] = [[footer, WIP[lang]]]
            overrides[entry.refs[0].split()[0]] = pairs
    return overrides


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--content', type=Path, required=True)
    parser.add_argument('--drafts', type=Path, required=True)
    parser.add_argument('--game', action='append', required=True)
    parser.add_argument('--output', type=Path, default=ROOT / 'content/i18n')
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--replace-reviewed', action='store_true',
                        help='also overwrite catalogs that this tool did not write')
    args = parser.parse_args()
    catalog = json.loads((ROOT / 'content/games.json').read_text())
    terminology = json.loads((ROOT / 'tools/translation_terms.json').read_text())
    titles = terminology['titles']
    products = {g.lower() for g in terminology['mathematicalProducts']['games']}
    wanted = {g.lower() for g in args.game}
    selected = [g for g in catalog['games'] if f"{g['owner']}/{g['repo']}".lower() in wanted]
    if len(selected) != len(wanted):
        parser.error('Unknown game selection')
    reports, missing_entries = [], {}
    for game in selected:
        gid = f"{game['owner']}/{game['repo']}"
        pot = args.content / 'templates' / gid.lower() / 'Game.pot'
        _, template = i18n_po.parse(pot.read_text())
        # all of a game's catalogs or none: one reviewed catalog among new drafts would leave the
        # shared app overrides (from all nine languages) stale for it
        protected = [lang for lang in LANGUAGES if not machine_draft(
            args.output / game['owner'] / game['repo'] / lang / 'Game.po')]
        if protected and not args.replace_reviewed:
            print(f'{gid}: translations this tool did not write ({", ".join(protected)}); '
                  'nothing written (--replace-reviewed)', flush=True)
            continue
        written = {}  # language: (catalog file, its text), written only when all nine are done
        for lang in LANGUAGES:
            draft_file = args.drafts / f'translations-{lang}.json'
            sentence_file = args.drafts / f'sentences-{lang}.json'
            drafts = json.loads(draft_file.read_text()) if draft_file.exists() else {}
            sentences = json.loads(sentence_file.read_text()) if sentence_file.exists() else {}
            entries, failures, reviews, warnings, fallbacks = [], [], [], [], []
            for entry in template:
                translated = drafts.get(entry.msgid)
                if translated is None:
                    translated = from_sentences(entry.msgid, sentences)
                if translated is None:
                    failures.append({'source': entry.msgid, 'issue': 'Missing translation'})
                    missing_entries[entry.msgid] = entry
                    continue
                translated = reviewed_sentences(entry.msgid, translated, lang, sentences,
                                                terminology.get('sentences', {}))
                translated = polish(entry.msgid, translated, lang, drafts, titles,
                                    products=gid.lower() in products)
                translated = terminology.get('entries', {}).get(entry.msgid, {}).get(lang, translated)
                quality = translation_quality_issues(entry.msgid, translated)
                if quality:
                    fallbacks.append({'source': entry.msgid, 'issues': quality})
                    entries.append(replace(entry, msgstr='', flags=[f for f in entry.flags
                                                                  if f not in ('lean-empty', 'fuzzy')]))
                    continue
                errors, notes = check_entry(entry, translated)
                notation = Counter(re.findall(RAW_NOTATION, entry.msgid))
                def occurrences(token):
                    pattern = re.escape(token)
                    # A shorter fraction may be a prefix of another one in the
                    # same paragraph (e.g. 1/100 and 1/1000 in Real Analysis).
                    if re.fullmatch(r'[A-Za-z0-9_]+(?:/[A-Za-z0-9_]+)?', token):
                        pattern = r'(?<![A-Za-z0-9_])' + pattern + r'(?![A-Za-z0-9_])'
                    return len(re.findall(pattern, translated))
                if any(occurrences(token) != count for token, count in notation.items()):
                    errors.append('raw mathematical notation differs')
                failures += [{'source': entry.msgid, 'issue': e} for e in errors]
                warnings += [{'source': entry.msgid, 'issue': n} for n in notes]
                if re.search(r'\bnon[- ]?zero\b', entry.msgid, re.I) and not re.search(NONZERO[lang], translated, re.I):
                    reviews.append({'source': entry.msgid, 'translation': translated, 'issue': 'Review nonzero meaning'})
                entries.append(replace(entry, msgstr=translated, flags=[f for f in entry.flags if f != 'fuzzy']))
            row = {'game': gid, 'language': lang, 'translated': sum(bool(e.msgstr) for e in entries),
                   'total': len(template), 'errors': failures, 'review': reviews, 'warnings': warnings,
                   'english_fallbacks': fallbacks}
            reports.append(row)
            if failures:
                print(f'{gid} {lang}: {len(failures)} errors; not written', flush=True)
                continue
            directory = args.output / game['owner'] / game['repo'] / lang
            header = '\n'.join([
                f'Project-Id-Version: {gid}', f'Language: {lang}',
                'Content-Type: text/plain; charset=UTF-8', f'X-Game-Revision: {game["commit"]}',
                'Last-Translator: NLLB-200; selected corrections by Codex and Astra 6.3',
                f'X-Machine-Translation: {MODEL}@302d78f00e6fdb50a1064059df7c392b735e9d05',
                'X-Review-Scope: Partial technical review; English fallback for detected corruption; native-speaker review pending',
            ])
            written[lang] = (directory / 'Game.po', i18n_po.format_po(header, entries), entries)
            print(f'{directory / "Game.po"}: {row["translated"]}/{len(template)} texts, '
                  f'{len(fallbacks)} English fallbacks, {len(reviews)} meaning checks', flush=True)
        if len(written) < len(LANGUAGES):
            print(f'{gid}: {len(LANGUAGES) - len(written)} languages with errors; nothing written',
                  flush=True)
            continue
        try:
            overrides = neutral_progress(template, {lang: {e.msgid: e.msgstr for e in entries}
                                                    for lang, (_, _, entries) in written.items()})
        except ValueError as e:
            reports.append({'game': gid, 'errors': [{'issue': f'app overrides: {e}'}]})
            print(f'{gid}: app overrides: {e}; nothing written', flush=True)
            continue
        for path, text, _ in written.values():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        if overrides:
            (args.output / game['owner'] / game['repo'] / 'app-overrides.json').write_text(
                json.dumps(overrides, ensure_ascii=False, indent=2) + '\n')
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(reports, ensure_ascii=False, indent=2) + '\n')
    if missing_entries:
        missing = args.report.with_suffix('.missing.pot')
        missing.write_text(i18n_po.format_po('Language: en\n', list(missing_entries.values())))
        print(f'Missing texts saved to {missing.resolve()}')
    return 1 if any(r['errors'] for r in reports) else 0


if __name__ == '__main__':
    raise SystemExit(main())
