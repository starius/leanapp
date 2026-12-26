#!/usr/bin/env python3
"""Each level's Lean code for the app's console ("Open in the console" of a level): what the level's
file has before its `Statement`, and the statement as an ordinary theorem, which the player's
proof completes.

  console_levels.py CONTENT_DIR OUT

CONTENT_DIR is the finished content (finalize_content.py). Writes OUT/OWNER/REPO.json (lowercase):
  {"WORLD": [{"header": "import …", "setup": "namespace …", "statement": "theorem … := by"}, …]}
with a world's levels in order, level 1 first; null for a level without a statement.

The console's document is the header, the setup, the statement and the proof, indented by two
spaces. As when the game checks a proof (GameServer's `Runner`), the proof is in the level's
scope: its namespace, open namespaces, variables and options, which the setup has. The game's
own commands (its texts, inventory and hints) and comments are left out, and so is the level's
own solution. tools/check_console_levels.py checks every level with Lean.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from level_source import mask_strings, select_statement, strip_hints  # noqa: E402

# lean4game's commands, which say nothing to Lean about the statement
GAME_COMMAND = re.compile(
    r"(World|Level|Title|Introduction|Conclusion|Info|Image|Game|Languages|CaptionShort|CaptionLong|"
    r"CoverImage|Prerequisites|Dependency|MakeGame|Template|"
    r"(New|Only|Disabled)(Hidden)?(Tactic|Theorem|Lemma|Definition)|(Theorem|Lemma)Tab|"
    r"(Theorem|Lemma|Tactic|Definition)Doc|Statement)\b")
# the first words of Lean's commands: a line that starts with another word goes on with the
# command before it
LEAN_COMMAND = re.compile(
    r"@\[|#|(open|namespace|section|end|variable|universe|set_option|attribute|noncomputable|"
    r"private|protected|local|scoped|partial|unsafe|public|def|abbrev|theorem|lemma|example|"
    r"instance|axiom|opaque|inductive|structure|class|deriving|mutual|macro|macro_rules|syntax|"
    r"notation|infix|infixl|infixr|prefix|postfix|elab|elab_rules|alias|export|omit|include|"
    r"initialize|declare_syntax_cat|simproc|run_cmd)\b")
# statements whose names a library has already (GameServer takes them as an `example` too), by game
DECLARED_BEFORE = {
    "hhu-adam/robo": {
        "Finset.Icc_subset_Icc_iff", "Finset.insert_erase", "Function.Surjective.image_preimage",
        "Function.bijective_iff_has_inverse", "Function.injective_iff_hasLeftInverse",
        "Function.surjective_iff_hasRightInverse", "Nat.not_dvd_of_lt_of_lt_mul_succ",
        "Nat.prime_two", "Set.Subset.antisymm_iff", "Set.image_preimage_subset",
        "Set.preimage_injective", "Set.subset_iff", "StrictMono.injective", "imp_iff_not_or",
        "lt_trichotomy", "not_imp_not"},
}
IMPORT = re.compile(r"import[ \t]+(?:all[ \t]+)?(\S+)")


def commands(text):
    """The commands of comment-free `text`: (the text, the text without its strings)"""
    parts = []
    for line, masked in zip(text.split("\n"), mask_strings(text).split("\n")):
        starts = GAME_COMMAND.match(masked) or LEAN_COMMAND.match(masked)
        if starts or not parts:
            parts.append(([], []))
        parts[-1][0].append(line)
        parts[-1][1].append(masked)
    return [("\n".join(a).strip("\n").rstrip(), "\n".join(b).strip("\n").rstrip()) for a, b in parts]


def balanced(text, start):
    """Index just past the bracket that closes the one at text[start]"""
    depth = 0
    for i in range(start, len(text)):
        depth += {"(": 1, ")": -1}.get(text[i], 0)
        if depth == 0:
            return i + 1
    raise ValueError("unclosed bracket")


def level_code(source, name="[anonymous]", is_prop=True, declared=frozenset()):
    """The level's {header, setup, statement}, or None if the file has no `Statement`. A
    statement with one of the names in `declared` becomes an `example`."""
    selected = select_statement(source, name)
    if not selected:
        return None
    src, match = selected
    imports, setup = [], []
    for text, masked in commands(src[:match.start()]):
        lines = [(t, m) for t, m in zip(text.split("\n"), masked.split("\n")) if not IMPORT.match(m)]
        imports += [IMPORT.match(m).group(1) for m in masked.split("\n") if IMPORT.match(m)]
        text = "\n".join(t.rstrip() for t, _ in lines if t.strip())
        text = "\n".join(line for line in strip_hints(text).split("\n") if line.strip())
        # a file with two statements declares the first one for the second
        if earlier := re.match(r"((?:@\[[^\]]*\]\s*)?)Statement(?=\s+[^\s({\[⦃:])", masked):
            setup.append(text[:earlier.end(1)] + "theorem" + text[earlier.end():])
            continue
        # `#check` and the like only print
        if text and not GAME_COMMAND.match(masked) and not masked.startswith("#"):
            setup.append(text)

    # `@[simp] Statement name (preamble := tactics) (x : ℕ) : P := by`
    text = src[match.start():match.end()]
    attributes, _, _ = text.partition("Statement")
    # attributes on lines of their own before it
    while setup and re.fullmatch(r"@\[[^\]]*\]", setup[-1]):
        attributes = f"{setup.pop()} {attributes}"
    signature = src[match.start(1):match.end(1)].strip()
    found = re.match(r"[^\s({\[⦃:]+", signature)
    ident = found.group(0) if found else ""
    signature = signature[len(ident):].strip()
    first = []
    if re.match(r"\(\s*preamble\s*:=", signature):
        end = balanced(signature, 0)
        first = [signature[signature.index(":=") + 2:end - 1].strip()]
        signature = signature[end:].strip()
    # the game introduces the variables of a statement's `let`s itself
    if re.search(r"(?<![\w.'])let\s", signature):
        first.insert(0, "let_intros")
    spaces = []
    for command in setup:
        if opened := re.match(r"namespace\s+(\S+)", command):
            spaces.append(opened.group(1))
        elif (closed := re.match(r"end\s+(\S+)", command)) and closed.group(1) in spaces:
            spaces.pop()
    if ".".join([*spaces, ident]) in declared:
        ident = ""
    keyword = ("theorem" if is_prop else "def") if ident else "example"
    statement = " ".join(p for p in [attributes.strip(), keyword, ident, signature] if p) + " := by"
    statement = "\n".join([line.rstrip() for line in statement.split("\n") if line.strip()]
                          + ["  " + line for tactic in first for line in tactic.split("\n")])
    return {"header": "\n".join(f"import {m}" for m in imports), "setup": "\n\n".join(setup),
            "statement": statement}


def game_code(game, declared=frozenset()):
    """The code of all levels of the packed game in directory `game` (see `level_code`)"""
    data = game / ".lake" / "gamedata"
    worlds = json.loads((data / "game.json").read_text())["worldSize"]
    result = {}
    for world, size in sorted(worlds.items()):
        result[world] = []
        for number in range(1, size + 1):
            meta = json.loads((data / f"level__{world}__{number}.json").read_text())
            code = None
            if meta["module"] != "[anonymous]":
                source = (game / (meta["module"].replace(".", "/") + ".lean")).read_text()
                code = level_code(source, meta["statementName"], meta.get("isProp") is not False, declared)
            result[world].append(code)
    return result


def write(content, out):
    """`out/owner/repo.json` with the code of the levels, for each game of the packed `content`"""
    for game in json.loads((content / "games.json").read_text()):
        gid = f"{game['owner']}/{game['repo']}".lower()
        code = game_code(content / "tree" / game["dir"], DECLARED_BEFORE.get(gid, frozenset()))
        file = out / f"{gid}.json"
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps(code, ensure_ascii=False, separators=(",", ":")))
        levels = [level for world in code.values() for level in world]
        print(f"{gid}: {len(levels)} levels, "
              f"{sum(level is None for level in levels)} without a statement")


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: console_levels.py CONTENT_DIR OUT")
    write(Path(sys.argv[1]), Path(sys.argv[2]))


if __name__ == "__main__":
    main()
