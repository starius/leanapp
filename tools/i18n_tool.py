#!/usr/bin/env python3
"""Our translations of the games (content/i18n/OWNER/REPO/LANG/Game.po).

  i18n_tool.py worklist TEMPLATE OUT.md [--existing PO] [--ref LANG=PO ...]
      the texts to translate, in the order of the game's files: each with its English text,
      its code blocks, the existing translation if any (also one of an older English text) and
      the same text in the reference languages
  i18n_tool.py build TEMPLATE TRANSLATIONS.json OUT.po --lang LANG --revision COMMIT
                     [--header-from PO] [--translator TEXT]
      the catalog from the template and the translations (JSON: entry number → text, numbers
      as in the work list)
  i18n_tool.py check TEMPLATE PO [--baseline PO] [--complete]
      checks every entry of the catalog against the template (see `check_entry`); exit 1 on
      errors. An entry the same as in the baseline (the game's own translation it was carried
      over from) only warns: human translators may rephrase around a code block. With
      --complete, a text of the template without a translation is an error

The code of the catalog format is content/i18n_po.py.
"""
import argparse
import difflib
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "content"))
import i18n_po  # noqa: E402


def ref_key(e):
    """(file, line) of an entry's first reference, for the game's order"""
    if not e.refs:
        return ("~", 0)
    m = re.match(r"(\S+?):(\d+)", e.refs[0].split()[0])
    return (m.group(1), int(m.group(2))) if m else (e.refs[0], 0)


def ordered(entries):
    return sorted(range(len(entries)), key=lambda i: ref_key(entries[i]))


def load(path):
    return i18n_po.parse(Path(path).read_text(encoding="utf-8"))


def translations(path):
    """msgid → msgstr, and the raw texts (code put back) → (old msgid, msgstr) for stale ones"""
    _, es = load(path)
    cur = {e.msgid: e.msgstr for e in es if e.msgstr and not e.obsolete}
    raw = {i18n_po.expand(e.msgid, e.blocks()): (e.msgid, e.msgstr) for e in es if e.msgstr}
    return cur, raw, es


def find(e, cur, raw, es):
    """(kind, old English, translation) of a template entry in a catalog: current, stale (an
    older English text of the same entry) or None"""
    if cur.get(e.msgid):
        return "current", None, cur[e.msgid]
    full = i18n_po.expand(e.msgid, e.blocks())
    if full in raw:
        return "current", None, raw[full][1]
    best, score = None, 0.0
    for o in es:
        if not o.msgstr or len(o.msgid) < 0.5 * len(e.msgid) or len(o.msgid) > 2 * len(e.msgid):
            continue
        r = difflib.SequenceMatcher(None, o.msgid, e.msgid, autojunk=False).quick_ratio()
        if r > score:
            r = difflib.SequenceMatcher(None, o.msgid, e.msgid, autojunk=False).ratio()
            if r > score:
                best, score = o, r
    if best is not None and score >= 0.6:
        return f"stale ({score:.2f})", best.msgid, best.msgstr
    return None


def worklist(a):
    _, tpl = load(a.template)
    existing = translations(a.existing) if a.existing else None
    refs = [(r.split("=", 1)[0], translations(r.split("=", 1)[1])) for r in a.ref]
    out = [f"# Work list: {len(tpl)} texts\n"]
    for n, i in enumerate(ordered(tpl)):
        e = tpl[i]
        out.append(f"## {n}  ({', '.join(e.refs) or 'no reference'})\n")
        out.append("English:\n```text\n" + e.msgid + "\n```\n")
        for k, b in enumerate(e.blocks()):
            out.append(f"- §{k} = {b}")
        if e.blocks():
            out.append("")
        if existing:
            f = find(e, *existing)
            if f:
                kind, old, s = f
                out.append(f"Existing translation, {kind}:")
                if old is not None:
                    out.append("(it translates this older English:)\n```text\n" + old + "\n```")
                out.append("```text\n" + s + "\n```\n")
        for lang, t in refs:
            f = find(e, *t)
            if f:
                kind, old, s = f
                note = f", {kind}" if kind != "current" else ""
                out.append(f"{lang}{note}:\n```text\n{s}\n```\n")
    Path(a.out).write_text("\n".join(out), encoding="utf-8")
    print(f"{len(tpl)} texts → {a.out}")


def build(a):
    header, tpl = load(a.template)
    tr = json.loads(Path(a.translations).read_text(encoding="utf-8"))
    order = ordered(tpl)
    fields = i18n_po.header_fields(header)
    if a.header_from:
        fields.update(i18n_po.header_fields(load(a.header_from)[0]))
    fields.pop("POT-Creation-Date", None)
    # the mark of prepare_game_translations.py's machine drafts, which that tool may overwrite:
    # a catalog built here is not one
    fields.pop("X-Machine-Translation", None)
    fields["Language"] = a.lang
    fields["X-Game-Revision"] = a.revision
    if a.translator:
        fields["Last-Translator"] = a.translator
    new_header = "".join(f"{k}: {v}\n" for k, v in fields.items())
    out = []
    for n, i in enumerate(order):
        e = tpl[i]
        s = tr.get(str(n), "")
        out.append(i18n_po.Entry(e.msgid, s, e.comments, e.extracted, e.refs,
                                 [f for f in e.flags if f != "fuzzy"], [], e.msgctxt))
    # the template's order (lean-i18n sorts the entries), so that a diff against it is small
    out.sort(key=lambda x: [tpl.index(t) for t in tpl if t.msgid == x.msgid][0])
    Path(a.out).write_text(i18n_po.format_po(new_header.rstrip("\n"), out) , encoding="utf-8")
    missing = sum(1 for x in out if not x.msgstr)
    print(f"{len(out)} entries, {missing} without translation → {a.out}")


INTERP = re.compile(r"«\{[^}]*\}»|(?<![\\{])\{[A-Za-z_][A-Za-z0-9_']*\}")
LINK = re.compile(r"\]\(\s*([^)\s]+)|(?:href|src)\s*=\s*\"([^\"]*)\"")
TAG = re.compile(r"</?([a-zA-Z][a-zA-Z0-9]*)\b[^>]*>")
HEADING = re.compile(r"^(#{1,6})\s", re.M)
LIST_ITEM = re.compile(r"^\s*(?:[*+-]|\d+\.)\s", re.M)
# names from the game's code written in its prose without backticks (snake_case, camelCase): a
# translation keeps them, since the player types them; and notation written in prose
BARE_IDENTIFIER = re.compile(r"(?<![A-Za-z0-9_§\\])(?:[a-z][A-Za-z0-9]*_[A-Za-z0-9_]+"
                             r"|[a-z]+[A-Z][A-Za-z0-9]*)(?![A-Za-z0-9_])")
URL = re.compile(r"\]\([^)]*\)|https?://\S+")
SYMBOLS = "⊗†⟨⟩∀∃→↔≠≤≥∧∨¬∈∉⊆∘ℕℤℚℝℂ√"
# what a broken machine translation leaves for a character it could not write
REPLACEMENT_GLYPHS = "\u2047\ufffd"


def table_cells(line):
    """The cells of a line as a Markdown table row (outer pipes optional), or None"""
    parts = re.split(r"(?<!\\)\|", line.strip())
    if len(parts) < 2:
        return None
    if not parts[0].strip():
        parts.pop(0)
    if parts and not parts[-1].strip():
        parts.pop()
    return [part.strip() for part in parts]


def table_spans(lines):
    """[(first, end)] line ranges of the Markdown tables among `lines`: a header row, a
    separator row (at first + 1) and the rows up to the first line without a pipe"""
    spans, index = [], 1
    while index < len(lines):
        separator = table_cells(lines[index])
        header = table_cells(lines[index - 1])
        if not (header and separator and len(separator) >= 2
                and all(re.fullmatch(r":?-{3,}:?", cell) for cell in separator)):
            index += 1
            continue
        first = index - 1
        index += 1
        while index < len(lines) and table_cells(lines[index]) is not None:
            index += 1
        spans.append((first, index))
    return spans


def markdown_tables(text):
    """Table shapes and integer cells, excluding protected code/math blocks."""
    lines, tables = text.splitlines(), []
    for first, end in table_spans(lines):
        rows = [table_cells(line) for line in lines[first:end]]
        numbers = {(r, c): cell for r, row in enumerate(rows) for c, cell in enumerate(row)
                   if re.fullmatch(r"[+-]?(?:[0-9]+|0x[0-9a-fA-F]+)", cell)}
        tables.append(([len(row) for row in rows], numbers))
    return tables


def check_entry(e, s):
    """(errors, warnings) of a translation `s` of the template entry `e`"""
    errors, warnings = [], []
    m = e.msgid
    if Counter(i18n_po.PLACEHOLDER.findall(s)) != Counter(i18n_po.PLACEHOLDER.findall(m)):
        errors.append("placeholders §n differ")
    # the game's text, and the translation as the client shows it (backslashes: see below)
    em, es_ = i18n_po.expand(m.replace("\\\\", "\\"), e.blocks()), i18n_po.expand(s, e.blocks())
    if Counter(i18n_po.extract_code_blocks(es_)[1]) != Counter(i18n_po.extract_code_blocks(em)[1]):
        errors.append("code or math blocks differ after the placeholders are put back")
    if Counter(INTERP.findall(es_)) != Counter(INTERP.findall(em)):
        errors.append("interpolations («{h}», {x}) differ")
    if Counter(LINK.findall(es_)) != Counter(LINK.findall(em)):
        errors.append("link or image destinations differ")
    if Counter(t.lower() for t in TAG.findall(es_)) != Counter(t.lower() for t in TAG.findall(em)):
        errors.append("HTML tags differ")
    if HEADING.findall(i18n_po.CODE_BLOCK.sub("", es_)) != HEADING.findall(i18n_po.CODE_BLOCK.sub("", em)):
        errors.append("headings differ")
    source_tables, translated_tables = markdown_tables(m), markdown_tables(s)
    if [shape for shape, _ in source_tables] != [shape for shape, _ in translated_tables]:
        errors.append("table rows or columns differ")
    elif any(numbers != translated[1] for (_, numbers), translated
             in zip(source_tables, translated_tables)):
        errors.append("integer data in table cells differ")
    # lean-i18n doubles the backslashes outside code in the template's texts (the client
    # doubles them to look a text up), but a translation is shown as it is: a backslash copied
    # from the template shows up as one, e.g. before a quote or a hard line break. A single
    # backslash ending a line is a hard line break, which a translation may add (a poem)
    outside = i18n_po.extract_code_blocks(s)[0]
    breaks, doubled_breaks = re.compile(r"(?<!\\)\\\n"), re.compile(r"(?<!\\)\\\\\n")
    if breaks.sub("\n", outside).count("\\") > doubled_breaks.sub("\n", m).count("\\") / 2:
        errors.append("more backslashes outside code than the game's text has (the template "
                      "doubles them)")
    elif len(re.findall(r"(?<!\\)\\\n", outside)) < len(re.findall(r"(?<!\\)\\\\\n", m)):
        warnings.append("fewer hard line breaks (a backslash at a line's end) than the English")
    if any(g in s and g not in m for g in REPLACEMENT_GLYPHS):
        errors.append("a replacement glyph (⁇ or �) the English does not have")
    prose_m, prose_s = URL.sub(" ", m), URL.sub(" ", s)
    names_m, names_s = Counter(BARE_IDENTIFIER.findall(prose_m)), Counter(BARE_IDENTIFIER.findall(prose_s))
    if names_m != names_s:
        warnings.append("names from the code differ: " + ", ".join(sorted((names_m - names_s) + (names_s - names_m))))
    symbols = [c for c in SYMBOLS if prose_m.count(c) != prose_s.count(c)]
    if symbols:
        warnings.append("notation outside the code blocks differs: " + " ".join(symbols))
    if len(LIST_ITEM.findall(s)) != len(LIST_ITEM.findall(m)):
        warnings.append("number of list items differs")
    if s.count("\n\n") != m.count("\n\n"):
        warnings.append("number of paragraphs differs")
    if s.strip() == m.strip() and len(re.findall(r"[A-Za-z]{3,}", i18n_po.PLACEHOLDER.sub("", m))) > 3:
        warnings.append("same as the English")
    if s.endswith("\n") != m.endswith("\n") or s.startswith("\n") != m.startswith("\n"):
        warnings.append("leading or trailing line break differs")
    return errors, warnings


def check(a):
    _, tpl = load(a.template)
    header, cat = load(a.po)
    fields = i18n_po.header_fields(header)
    byid = {e.msgid: e for e in tpl}
    base = {e.msgid: e.msgstr for e in load(a.baseline)[1]} if a.baseline else {}
    n_err = n_warn = 0

    def report(kind, msgid, what):
        print(f"{kind}: {what}: {msgid[:70]!r}")

    for f in ("Language", "X-Game-Revision"):
        if not fields.get(f):
            report("error", "", f"header without {f}")
            n_err += 1
    seen = set()
    for c in cat:
        if c.obsolete:
            continue
        if c.msgid in seen:
            report("error", c.msgid, "msgid twice")
            n_err += 1
        seen.add(c.msgid)
        e = byid.get(c.msgid)
        if e is None:
            report("error", c.msgid, "not in the template")
            n_err += 1
            continue
        if not c.msgstr:
            continue
        errs, warns = check_entry(e, c.msgstr)
        if base.get(c.msgid) == c.msgstr:
            warns, errs = [f"(as in the baseline) {w}" for w in errs + warns], []
        for w in errs:
            report("error", c.msgid, w)
        for w in warns:
            report("warning", c.msgid, w)
        n_err += len(errs)
        n_warn += len(warns)
    if a.complete:
        translated = {c.msgid for c in cat if c.msgstr.strip() and not c.obsolete}
        for e in tpl:
            if e.msgid not in translated:
                report("error", e.msgid, "without translation")
                n_err += 1
    done = sum(1 for c in cat if c.msgstr and not c.obsolete and c.msgid in byid)
    print(f"{a.po}: {done} of {len(tpl)} texts translated, {n_err} errors, {n_warn} warnings")
    return 1 if n_err else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    w = sub.add_parser("worklist")
    w.add_argument("template")
    w.add_argument("out")
    w.add_argument("--existing")
    w.add_argument("--ref", action="append", default=[])
    b = sub.add_parser("build")
    b.add_argument("template")
    b.add_argument("translations")
    b.add_argument("out")
    b.add_argument("--lang", required=True)
    b.add_argument("--revision", required=True)
    b.add_argument("--header-from")
    b.add_argument("--translator")
    c = sub.add_parser("check")
    c.add_argument("template")
    c.add_argument("po")
    c.add_argument("--baseline")
    c.add_argument("--complete", action="store_true")
    a = ap.parse_args()
    sys.exit({"worklist": worklist, "build": build, "check": check}[a.cmd](a) or 0)


if __name__ == "__main__":
    main()
