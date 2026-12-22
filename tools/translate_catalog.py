#!/usr/bin/env python3
"""Prepare static translation drafts with a local NLLB CTranslate2 model.

Developer tool only: model and Python dependencies are never shipped in either
app. Review drafts before publishing. This checks text structure, not semantics.
Requires ctranslate2 and sentencepiece in the development Python environment.
The model used for the new-game drafts is recorded in
content/i18n/README.md. No network calls are made by this script.

  translate_catalog.py --model DIR --template GAME.pot ... --output CACHE_DIR
                      [--languages de es fr it ko pt-BR ru uk zh] [--threads 4]

Writes translations-LANG.json (msgid -> translation), resuming completed texts.
Code/math placeholders, interpolations, links, tags and Markdown structure
(including table pipes, separator rows and numeric cells) are preserved. Existing app translations are reused on exact msgid matches.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'content'))
import i18n_po
from i18n_tool import table_spans

RAW_NOTATION = r'\|[^|⟨⟩\n]{1,32}⟩|⟨[^|⟨⟩\n]{1,32}\||\b(?:ket[01]|bra[01]|JointProb|afterRecord|totalWeight|[A-Z][₀-₉]+|[A-Za-z]+=[01]|[a-z0-9]+/[a-z0-9]+)\b|[ℂℝℚℤℕ⊗†]'
BARE_IDENTIFIERS = re.compile(
    r'(?<![A-Za-z0-9_])(?:[a-z][A-Za-z0-9]*_[A-Za-z0-9_]+|[a-z]+[A-Z][A-Za-z0-9]*'
    r'|bell|decode|ket0|ket1|bra0|bra1|rcases|simp|rfl|norm_num|H|X|Y|Z)(?![A-Za-z0-9_])')
IMMUTABLE = re.compile(
    r'§\d+|«\{[^}]*\}»|(?<![\\{])\{[A-Za-z_][A-Za-z0-9_\']*\}'
    r'|\[[^\]\n]*\]\([^\s)]+\)|https?://[^\s)]+|</?[A-Za-z][^>]*>|' + RAW_NOTATION
    + '|' + BARE_IDENTIFIERS.pattern)
SENTENCE = re.compile(r'(?<=[.!?])\s+(?=[A-Z«§])')
PREFIX = re.compile(r'^(\s*(?:#{1,6}\s+|(?:[*+-]|\d+\.)\s+|>\s+))')
# a table cell of numbers (also hexadecimal: 0xCAFE) and symbols is not translated
UNTRANSLATED_CELL = re.compile(r'(?:[+-]?0[xX][0-9a-fA-F]+\b|[\s\d.,:;+\-−×·/%=<>≤≥()\[\]])*')
# a cell's pipes; not the pipe of a ket |ψ⟩ or a bra ⟨ψ| in it, nor an escaped one
CELL = re.compile(r'(?:\|[^|⟨⟩\n]{1,32}⟩|⟨[^|⟨⟩\n]{1,32}\||\\\||[^|])+|\|')


def protected(text):
    values = []

    def replace(match):
        values.append(match[0])
        return f'§{len(values) - 1}'

    return IMMUTABLE.sub(replace, text), values


def restored(text, values):
    text = re.sub(r'§\s+(\d+)', r'§\1', text)
    expected = Counter(str(i) for i in range(len(values)))
    if Counter(re.findall(r'§(\d+)', text)) != expected:
        return None
    return re.sub(r'§(\d+)', lambda m: values[int(m[1])], text)


def table_row(line):
    """A Markdown table row (outer pipes optional): its pipes and numeric cells fixed, the text
    of the other cells to translate."""
    out = []
    for cell in CELL.findall(line):
        if cell == '|' or UNTRANSLATED_CELL.fullmatch(cell):
            out.append((False, cell))
            continue
        text = cell.strip()
        left = cell[:len(cell) - len(cell.lstrip())]
        right = cell[len(cell.rstrip()):]
        out.extend([(False, left), (True, text), (False, right)])
    return out


def parts(text):
    """Paragraphs/sentences and fixed whitespace/Markdown prefixes, in order; a table's
    structure is fixed and only its cells' text is translated. Tables are found as
    i18n_tool's check finds them: a header row followed by a separator row."""
    out = []
    for paragraph in re.split(r'(\n[ \t]*\n)', text.replace('\\\\', '\\')):
        if not paragraph.strip():
            out.append((False, paragraph))
            continue
        lines = paragraph.strip().splitlines()
        rows, separators = set(), set()
        for first, end in table_spans(lines):
            rows.update(range(first, end))
            separators.add(first + 1)
        markdown = bool(rows) or any(PREFIX.match(line) for line in lines)
        blocks = lines if markdown else [' '.join(line.strip() for line in lines)]
        leading = re.match(r'^\s*', paragraph)[0]
        trailing = re.search(r'\s*$', paragraph)[0]
        out.append((False, leading))
        for i, block in enumerate(blocks):
            if i:
                out.append((False, '\n'))
            block = block.strip()
            if i in separators:
                out.append((False, block))
                continue
            if i in rows:
                out.extend(table_row(block))
                continue
            prefix = PREFIX.match(block)
            if prefix:
                out.append((False, prefix[0]))
                block = block[len(prefix[0]):]
            start = 0
            for match in SENTENCE.finditer(block):
                out.extend([(True, block[start:match.start()]), (False, match[0])])
                start = match.end()
            out.append((True, block[start:]))
        out.append((False, trailing))
    return out


def sentence_checkpoint(previous, current):
    """A later template pass must retain sentences used by other games."""
    return previous | {source: target for source, target in current.items() if target is not None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', type=Path, required=True)
    parser.add_argument('--template', type=Path, nargs='+', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--languages', nargs='+', default=['de', 'es', 'fr', 'it', 'ko', 'pt-BR', 'ru', 'uk', 'zh'])
    parser.add_argument('--threads', type=int, default=4)
    parser.add_argument('--workers', type=int, default=2)
    parser.add_argument('--batch-size', type=int, default=128)
    parser.add_argument('--beam-size', type=int, default=2)
    args = parser.parse_args()
    import ctranslate2
    import sentencepiece
    tokenizer = sentencepiece.SentencePieceProcessor(model_file=str(args.model / 'sentencepiece.bpe.model'))
    translator = ctranslate2.Translator(str(args.model), device='cpu', compute_type='int8',
                                      inter_threads=args.workers, intra_threads=args.threads)
    texts = {e.msgid: e for p in args.template for e in i18n_po.parse(p.read_text())[1]}
    args.output.mkdir(parents=True, exist_ok=True)
    root = Path(__file__).resolve().parents[1]
    language_tokens = {'en': 'eng_Latn', 'de': 'deu_Latn', 'es': 'spa_Latn',
        'fr': 'fra_Latn', 'it': 'ita_Latn', 'ko': 'kor_Hang', 'pt-BR': 'por_Latn',
        'ru': 'rus_Cyrl', 'uk': 'ukr_Cyrl', 'zh': 'zho_Hans'}

    for lang in args.languages:
        output = args.output / f'translations-{lang}.json'
        sentence_file = args.output / f'sentences-{lang}.json'
        previous_sentences = json.loads(sentence_file.read_text()) if sentence_file.exists() else {}
        cache = json.loads(output.read_text()) if output.exists() else {}
        for po in sorted((root / 'content/i18n').glob(f'*/*/{lang}/Game.po')):
            for e in i18n_po.parse(po.read_text())[1]:
                if e.msgstr and not e.obsolete and e.msgid in texts:
                    cache.setdefault(e.msgid, e.msgstr)
        segments = {}
        mappings = {}
        for text in texts:
            if text in cache:
                continue
            mappings[text] = parts(text)
            for translate, segment in mappings[text]:
                if translate and segment and re.search(r'[A-Za-z]', IMMUTABLE.sub('', segment)):
                    segments[segment] = None
        print(f'{lang}: {len(mappings)} texts, {len(segments)} unique sentences', flush=True)
        started = time.monotonic()
        segments.update({s: previous_sentences[s] for s in segments if s in previous_sentences})
        sentences = [s for s, translated in segments.items() if translated is None]
        # Similar-length sentences avoid padding a whole batch to the longest
        # hint, and keep short labels from decoding hundreds of unused tokens.
        sentences.sort(key=lambda s: len(tokenizer.encode(s)))
        target = language_tokens[lang]

        def batch(inputs, beam=None):
            tokens = [[language_tokens['en']] + tokenizer.encode(s, out_type=str) + ['</s>'] for s in inputs]
            if any(len(s) > 1000 for s in tokens):
                raise ValueError('Sentence exceeds the model input limit; split it before translating.')
            limit = max(32, min(1024, max((len(s) for s in tokens), default=0) * 3 + 32))
            results = translator.translate_batch(tokens, target_prefix=[[target]] * len(tokens),
                beam_size=beam or args.beam_size, max_batch_size=32, max_input_length=1024,
                max_decoding_length=limit, repetition_penalty=1.05, no_repeat_ngram_size=4)
            return [tokenizer.decode(r.hypotheses[0][1:]).strip() for r in results]

        for start in range(0, len(sentences), args.batch_size):
            group = sentences[start:start + args.batch_size]
            encoded = [protected(s) for s in group]
            raw = batch([s for s, _ in encoded])
            for original, translated, (_, values) in zip(group, raw, encoded):
                fixed = restored(translated, values)
                if fixed is None or not fixed:
                    # Preserve every protected fragment even if the model drops
                    # or duplicates a marker. Translate prose fragments alone.
                    spans = re.split('(' + IMMUTABLE.pattern + ')', original)
                    indexes = [i for i in range(0, len(spans), 2) if re.search('[A-Za-z]', spans[i])]
                    for i, result in zip(indexes, batch([spans[i] for i in indexes], beam=5)):
                        left = re.match(r'^\s*', spans[i])[0]
                        right = re.search(r'\s*$', spans[i])[0]
                        spans[i] = left + result + right
                    fixed = ''.join(spans)
                if not fixed:
                    raise ValueError(f'{lang}: empty draft for {original!r}')
                segments[original] = fixed
            checkpoint = sentence_file.with_suffix('.tmp')
            checkpoint.write_text(json.dumps(sentence_checkpoint(previous_sentences, segments),
                                             ensure_ascii=False) + '\n')
            checkpoint.replace(sentence_file)
            if start % 256 == 0:
                print(f'{lang}: {min(start+args.batch_size,len(sentences))}/{len(sentences)} sentences, '
                      f'{time.monotonic()-started:.0f}s', flush=True)
        for text, mapping in mappings.items():
            cache[text] = ''.join(segments.get(s, s) if translate else s for translate, s in mapping)
        temporary = output.with_suffix('.tmp')
        temporary.write_text(json.dumps(cache, ensure_ascii=False, indent=2) + '\n')
        temporary.replace(output)
        print(f'{lang}: {len(cache)} texts saved to {output.resolve()}', flush=True)


if __name__ == '__main__':
    main()
