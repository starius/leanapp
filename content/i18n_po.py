"""Gettext catalogs of the games (lean-i18n's `.i18n/LANG/Game.po` and the build's template
`Game.pot`): reading, writing in the template's layout, the Game.json the client loads, and the
keys the client looks texts up by.

lean-i18n replaces code blocks and math (`…`, ``…``, $…$, $$…$$) in a text by placeholders §0,
§1, … and lists them in the entry's extracted comments (`#. §0: `simp``). The client
(lean4game, client/src/utils/translation.ts) looks a text up by the same key, with backslashes
doubled, then by that key, then by the text itself, and puts the blocks back into the
translation.
"""
import json
import re
from dataclasses import dataclass, field

ESCAPES = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "\\": "\\"}
UNESCAPES = {"\n": "\\n", "\t": "\\t", "\r": "\\r", '"': '\\"', "\\": "\\\\"}


def unescape(s):
    def sub(m):
        c = m.group(1)
        if c not in ESCAPES:
            raise ValueError(f"illegal escape sequence \\{c} in {s[:60]!r}")
        return ESCAPES[c]
    return re.sub(r"\\(.)", sub, s, flags=re.S)


def escape(s):
    return "".join(UNESCAPES.get(c, c) for c in s)


@dataclass
class Entry:
    msgid: str
    msgstr: str = ""
    comments: list = field(default_factory=list)   # "# " translator comments
    extracted: list = field(default_factory=list)  # "#." lines
    refs: list = field(default_factory=list)       # "#:" lines
    flags: list = field(default_factory=list)      # "#," flags
    previous: list = field(default_factory=list)   # "#|" lines
    msgctxt: str | None = None
    obsolete: bool = False

    def blocks(self):
        """the code blocks of §0, §1, … from the extracted comments"""
        out = []
        for line in self.extracted:
            m = re.match(r"§(\d+): (.*)$", line, re.S)
            if m and int(m.group(1)) == len(out):
                out.append(m.group(2))
            elif out:
                out[-1] += "\n" + line
        return out


def parse(text):
    """(header msgstr, [Entry]) of a .po/.pot file; obsolete entries (#~) are kept, marked"""
    entries, cur, last = [], None, None
    pending = Entry("")

    def finish():
        nonlocal cur, pending
        if cur is not None:
            entries.append(cur)
        cur, pending = None, Entry("")

    for raw in text.splitlines():
        line = raw.rstrip("\n")
        obsolete = line.startswith("#~")
        if obsolete:
            line = line[2:].lstrip()
            if line.startswith("|"):  # `#~|`: the previous msgid of an obsolete entry
                continue
        if not line.strip():
            if cur is not None and cur.msgstr is not None and last == "msgstr":
                finish()
            continue
        if line.startswith("#") and not obsolete:
            if cur is not None and last == "msgstr":
                finish()
            kind, rest = line[:2], line[2:].lstrip(" ") if len(line) > 2 else ""
            if kind == "#.":
                pending.extracted.append(line[3:] if line.startswith("#. ") else line[2:])
            elif kind == "#:":
                pending.refs.append(rest)
            elif kind == "#,":
                pending.flags += [f.strip() for f in rest.split(",") if f.strip()]
            elif kind == "#|":
                pending.previous.append(rest)
            else:
                pending.comments.append(line[2:] if line.startswith("# ") else line[1:])
            continue
        m = re.match(r'(msgctxt|msgid|msgstr)\s+"(.*)"\s*$', line)
        if m:
            key, val = m.group(1), unescape(m.group(2))
            if key in ("msgctxt", "msgid") and cur is not None and last == "msgstr":
                finish()
            if cur is None:
                cur = pending
                cur.obsolete = obsolete
            if key == "msgctxt":
                cur.msgctxt = val
            elif key == "msgid":
                cur.msgid = val
            else:
                cur.msgstr = val
            last = key
            continue
        m = re.match(r'"(.*)"\s*$', line)
        if m and cur is not None:
            val = unescape(m.group(1))
            if last == "msgctxt":
                cur.msgctxt += val
            elif last == "msgid":
                cur.msgid += val
            else:
                cur.msgstr += val
            continue
        raise ValueError(f"unexpected line: {raw[:80]!r}")
    finish()
    header = ""
    if entries and entries[0].msgid == "" and not entries[0].obsolete:
        header = entries.pop(0).msgstr
    return header, entries


def header_fields(header):
    return dict(l.split(": ", 1) for l in header.split("\n") if ": " in l)


def _quoted(keyword, value):
    """`keyword "…"` with a line per `\\n`, as lean-i18n writes its templates"""
    parts = re.findall(r"[^\n]*\n|[^\n]+", value) or [""]
    return "\n".join([f'{keyword} "{escape(parts[0])}"'] + [f'"{escape(p)}"' for p in parts[1:]])


def format_po(header, entries):
    out = [_quoted("msgid", ""), _quoted("msgstr", header), ""]
    for e in entries:
        if e.obsolete:
            continue
        out += ["# " + c if c else "#" for c in e.comments]
        out += ["#. " + x for x in e.extracted]
        out += ["#: " + r for r in e.refs]
        if e.flags:
            out.append("#, " + ", ".join(e.flags))
        out += ["#| " + p for p in e.previous]
        if e.msgctxt is not None:
            out.append(_quoted("msgctxt", e.msgctxt))
        out.append(_quoted("msgid", e.msgid))
        out.append(_quoted("msgstr", e.msgstr))
        out.append("")
    return "\n".join(out)


def to_json(entries):
    """the Game.json of a catalog, as lean-i18n's `POFile.toJson`: msgid → msgstr, without empty
    translations unless flagged `lean-empty`"""
    return {e.msgid: e.msgstr for e in entries
            if not e.obsolete and e.msgid and (e.msgstr or "lean-empty" in e.flags)}


def dump_json(d):
    return json.dumps(d, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


# the client's code blocks (client/src/utils/translation.ts, `extractCodeBlocks`)
CODE_BLOCK = re.compile(r"((?<!\\)(`+|\${1,2})([\s\S]*?)\2)")
PLACEHOLDER = re.compile(r"(?<!\\)§(\d+)")


def extract_code_blocks(text):
    """(key with placeholders, [blocks]) as the client computes them from a game's text"""
    blocks = []

    def sub(m):
        blocks.append(m.group(0))
        return f"§{len(blocks) - 1}"
    return CODE_BLOCK.sub(sub, text), blocks


def lookup_keys(text):
    """the keys the client tries for a game's text, in order"""
    key, _ = extract_code_blocks(text)
    return [key.replace("\\", "\\\\"), key, text]


def expand(s, blocks):
    """a template or catalog string with its placeholders replaced by the blocks"""
    return PLACEHOLDER.sub(lambda m: blocks[int(m.group(1))] if int(m.group(1)) < len(blocks) else m.group(0), s)
