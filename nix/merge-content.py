#!/usr/bin/env python3
"""Merge the content trees of the games (each written by content/pack_game.py into its own
directory) into one, as pack_game.py writes them into a shared one: the files of every tree,
the closures, the translation templates, and games.json in the given order. A library file in
several trees must be the same in all of them.

  merge-content.py OUT GAME_DIR...
"""
import filecmp, json, shutil, sys
from pathlib import Path


def main():
    out = Path(sys.argv[1])
    (out / "tree").mkdir(parents=True)
    (out / "closures").mkdir()
    games = []
    for d in map(Path, sys.argv[2:]):
        for f in sorted((d / "tree").rglob("*")):
            if not f.is_file():
                continue
            dest = out / "tree" / f.relative_to(d / "tree")
            if dest.exists():
                if not filecmp.cmp(f, dest, shallow=False):
                    sys.exit(f"{f.relative_to(d / 'tree')} differs between games")
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, dest)
        for f in (d / "closures").iterdir():
            shutil.copyfile(f, out / "closures" / f.name)
        for f in sorted((d / "templates").rglob("*.pot")) if (d / "templates").exists() else []:
            dest = out / "templates" / f.relative_to(d / "templates")
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, dest)
        games += json.loads((d / "games.json").read_text())
    (out / "games.json").write_text(json.dumps(games, indent=1))
    print(f"{len(games)} games, {sum(1 for _ in (out / 'tree').rglob('*'))} entries")


if __name__ == "__main__":
    main()
