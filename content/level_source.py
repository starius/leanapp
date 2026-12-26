"""The text of a lean4game level file: comments, strings and its `Statement`."""
import re


def strip_string(text, i):
    """Index just past the Lean string literal starting at text[i] == '"'."""
    i += 1
    while i < len(text):
        if text[i] == "\\":
            i += 2
            continue
        if text[i] == '"':
            return i + 1
        i += 1
    return i


def strip_comments(text):
    """`text` without Lean comments (`-- …` and nested `/- … -/`), keeping string literals."""
    out, i, depth = [], 0, 0
    while i < len(text):
        if depth:
            if text.startswith("/-", i):
                depth, i = depth + 1, i + 2
            elif text.startswith("-/", i):
                depth, i = depth - 1, i + 2
            else:
                if text[i] == "\n":
                    out.append("\n")  # keep the line structure
                i += 1
        elif text.startswith("/-", i):
            depth, i = 1, i + 2
        elif text.startswith("--", i):
            j = text.find("\n", i)
            i = len(text) if j < 0 else j
        elif text[i] == '"':
            j = strip_string(text, i)
            out.append(text[i:j])
            i = j
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def mask_strings(text):
    """`text` with string literals, quotes included, blanked (newlines kept), so that a hint is
    never taken for code (a hint's quote may stand alone at the start of a line)."""
    out, i = [], 0
    while i < len(text):
        if text[i] == '"':
            j = strip_string(text, i)
            out.append(re.sub(r"[^\n]", " ", text[i:j]))
            i = j
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def strip_hints(text):
    """Comment-free `text` without `Hint` commands (their string may span lines)"""
    out, i = [], 0
    for h in re.finditer(r"\bHint\b", text):
        if h.start() < i:
            continue
        j = text.find('"', h.end())
        if j < 0:
            break
        out.append(text[i:h.start()])
        i = strip_string(text, j)
    out.append(text[i:])
    return "".join(out)


STATEMENT = re.compile(r"^(?:@\[[^\]\n]*\][ \t]*)?Statement\b(.*?):=\s*by[ \t]*(?:\n|(?=\{))", re.S | re.M)


def select_statement(source, name="[anonymous]"):
    """(comment-free source, match of the level's `Statement ... := by`) or None. A file may
    have several `Statement`s: the level's is the one named `name` (the level's `statementName`,
    possibly with a namespace), for `[anonymous]` the last unnamed one, otherwise the last one."""
    src = strip_comments(source)
    found = list(STATEMENT.finditer(mask_strings(src)))
    if not found:
        return None

    def ident(m):
        i = re.match(r"[^\s({\[⦃:]+", m.group(1).lstrip())
        return i.group(0) if i else ""
    named = [m for m in found if ident(m) and (name == ident(m) or name.endswith("." + ident(m)))]
    unnamed = [m for m in found if not ident(m)]
    return src, (named or (unnamed if name == "[anonymous]" else []) or found)[-1]
