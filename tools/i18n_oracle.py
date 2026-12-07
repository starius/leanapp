#!/usr/bin/env python3
"""Checks the app's catalog → Game.json conversion (content/i18n_po.py) against lean-i18n's own
(`POFile.toJson`, at the revision of nix/sources.json): for the given catalogs (the games' own
and the app's), and for made-up catalogs with the format's corner cases (escapes, multi-line
strings, fuzzy and `lean-empty` flags, empty, obsolete and context entries).

  i18n_oracle.py I18N_DIR PO...

I18N_DIR is a checkout of lean-i18n with its packages, built (`lake build I18n`). The
catalogs are copied into a temporary directory, exported there by tools/i18n_oracle.lean
(`lake env lean --run`) and compared; exit 1 on a difference.
"""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "content"))
import i18n_po  # noqa: E402

HEADER = 'msgid ""\nmsgstr "Language: xx\\n"\n\n'
CASES = {
    "escapes": r'''msgid "tab\tbackslash\\quote\"end"
msgstr "tab\tbarra\\comillas\"fin"
''',
    "multiline": '''#. §0: `a + 0`
#: Game/L1.lean:3
msgid ""
"first line\\n"
"second §0 line"
msgstr "primera\\n"
"segunda §0 línea"
''',
    "flags": '''#, fuzzy
msgid "fuzzy one"
msgstr "difuso"

msgid "untranslated"
msgstr ""

#, lean-empty
msgid "deliberately empty"
msgstr ""
''',
    "obsolete": '''msgid "kept"
msgstr "conservado"

#~ msgid "obsolete"
#~ msgstr "obsoleto"
''',
    "context": '''msgctxt "ctx"
msgid "with context"
msgstr "con contexto"
''',
    "unicode": '''# a translator's comment
msgid "≤ ∀ «{h}» `rfl` $x$"
msgstr "≤ ∀ «{h}» `rfl` $x$ ✓"
''',
}


def main():
    i18n_dir, pos = Path(sys.argv[1]).resolve(), [Path(p) for p in sys.argv[2:]]
    with tempfile.TemporaryDirectory() as tmp:
        files = []
        for n, p in enumerate(pos):
            f = Path(tmp) / f"{n:03}-{p.parent.name}.po"
            shutil.copyfile(p, f)
            files.append((str(p), f))
        for name, body in CASES.items():
            f = Path(tmp) / f"case-{name}.po"
            f.write_text(HEADER + body)
            files.append((f"(made up) {name}", f))
        bad = 0
        for label, f in files:
            # one catalog at a time: lean-i18n's parser can overflow its stack
            r = subprocess.run(["lake", "env", "lean", "--run", str(HERE / "i18n_oracle.lean"), str(f)],
                               cwd=i18n_dir, capture_output=True, text=True)
            err = f.with_name(f.name + ".lean.err")
            if r.returncode or err.exists():
                msg = err.read_text() if err.exists() else (r.stderr.strip().splitlines() or ["?"])[0]
                print(f"lean-i18n cannot read {label}: {msg[:200]}")
                bad += 1
                continue
            ours = i18n_po.to_json(i18n_po.parse(f.read_text())[1])
            theirs = json.loads(f.with_name(f.name + ".lean.json").read_text())
            if theirs == ours:
                print(f"same: {label} ({len(ours)} texts)")
                continue
            bad += 1
            print(f"DIFFERENT: {label}")
            for k in sorted(theirs.keys() | ours.keys())[:400]:
                if theirs.get(k) != ours.get(k):
                    print(f"  {k[:60]!r}: lean-i18n {str(theirs.get(k))[:60]!r}, ours {str(ours.get(k))[:60]!r}")
        print(f"{len(files)} catalogs, {bad} with differences")
        sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
