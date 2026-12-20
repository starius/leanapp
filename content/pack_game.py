#!/usr/bin/env python3
"""Package a built lean4game game for the app.

Collects exactly what the Lean engine reads for this game:
  * the import closure of `Game` + `GameServer` (every module's .olean, .olean.server,
    .olean.private, .ir, .ir.sig; the private parts of library packages are slimmed, see
    slim_oleans.lean), grouped by package and revision so identical
    dependencies can be shared between games,
  * the game's level sources, `.lake/gamedata` and `.i18n/*/Game.json`,
    with the shortest name of each theorem in a level as its `insert` (short_names.lean),
  * the Lean options Lake would pass to the server (`lake setup-file`), recorded in
    `app-game.json` because the engine runs without Lake on the device.

  pack_game.py --game DIR --owner OWNER --repo REPO [--revision REV] --out OUT_DIR

Requires the game to be built (`lake build`) with its toolchain available via elan. OUT_DIR
is shared by the games of a release and must be new for it: files already in OUT_DIR/tree are
not copied again.
Writes OUT_DIR/tree/... (unpacked), OUT_DIR/games.json (merged catalog entries),
OUT_DIR/closures/<owner>__<repo>.json (the library files the game uses, per package, which
make_bundles.py uses to split shared packages by the games that need each file) and
OUT_DIR/templates/<owner>/<repo>/Game.pot (the game's translation template, see
finalize_content.py).
"""
import argparse, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

ARTIFACT_EXTS = [".olean", ".olean.server", ".olean.private", ".ir", ".ir.sig"]
SLIM = Path(__file__).resolve().parent / "slim_oleans.lean"
SHORT_NAMES = Path(__file__).resolve().parent / "short_names.lean"


def run(cmd, cwd, **kw):
    r = subprocess.run(cmd, cwd=cwd, text=True, capture_output=True, **kw)
    if r.returncode != 0:
        sys.exit(f"{' '.join(map(str, cmd))} failed ({r.returncode}):\n{r.stdout}{r.stderr}")
    return r


def short_names(game):
    """{world: {level: {theorem: shortest name}}} of the built game (content/short_names.lean)"""
    with tempfile.TemporaryDirectory() as tmp:
        src, out = Path(tmp) / "ShortNames.lean", Path(tmp) / "short-names.json"
        src.write_text("import Game\n" + SHORT_NAMES.read_text())
        run(["lake", "env", "lean", str(src)], game, env=dict(os.environ, SHORT_NAMES_OUT=str(out)))
        return json.loads(out.read_text())


def apply_short_names(gamedata, names):
    """Sets the `insert` of each theorem of names[world][level] in the level's data, unless it
    has one; returns how many were set. The client inserts `insert` for the inventory's arrow."""
    count = 0
    for world, levels in sorted(names.items()):
        for level, theorems in sorted(levels.items()):
            f = gamedata / f"level__{world}__{level}.json"
            data = json.loads(f.read_text())
            for tile in data.get("theorems") or []:
                if tile["name"] in theorems and tile.get("insert") is None:
                    tile["insert"] = theorems[tile["name"]]
                    count += 1
            f.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    return count


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", required=True)
    ap.add_argument("--repository-root", help="checkout root for notices of a nested Lake package")
    ap.add_argument("--owner", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--revision", help="the game's commit (default: git rev-parse HEAD in DIR)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    game = Path(a.game).resolve()
    repository = Path(a.repository_root).resolve() if a.repository_root else game
    out = Path(a.out).resolve()
    tree = out / "tree"
    owner, repo = a.owner.lower(), a.repo.lower()

    toolchain = (game / "lean-toolchain").read_text().strip()
    lean_version = toolchain.split(":v")[-1]
    libdir = Path(run(["lake", "env", "lean", "--print-libdir"], game).stdout.strip())
    githash = run(["lake", "env", "lean", "--githash"], game).stdout.strip()

    # 1. import closure of everything a check document can import
    with tempfile.TemporaryDirectory() as td:
        lst = Path(td) / "closure.txt"
        src = Path(td) / "closure.lean"
        src.write_text(
            "import Game\nimport GameServer\nopen Lean in\n"
            "#eval show CoreM Unit from do\n"
            "  let env ← getEnv\n"
            f"  IO.FS.writeFile \"{lst}\" (String.intercalate \"\\n\" "
            "(env.allImportedModuleNames.toList.map toString))\n")
        run(["lake", "env", "lean", str(src)], game)
        modules = lst.read_text().split()

    # 2. package roots, in LEAN_PATH order: game, dependencies, core
    manifest = json.loads((game / "lake-manifest.json").read_text())
    roots = [("game", game / ".lake" / "build" / "lib" / "lean")]
    for p in manifest["packages"]:
        d = game / ".lake" / "packages" / p["name"] / ".lake" / "build" / "lib" / "lean"
        roots.append((f"{p['name']}@{p['rev'][:12]}", d))
    roots.append((f"core@{githash[:12]}", libdir))

    def dest_for(key):
        if key == "game":
            return tree / "games" / owner / repo / "lib"
        return tree / "lean" / lean_version / key

    used = []
    counts = {}
    closure = {}
    for m in modules:
        rel = m.replace(".", "/")
        for key, root in roots:
            if (root / (rel + ".olean")).exists():
                for ext in ARTIFACT_EXTS:
                    f = root / (rel + ext)
                    if key != "game" and f.exists():
                        closure.setdefault(key, []).append(rel + ext)
                    if f.exists():
                        d = dest_for(key) / (rel + ext)
                        if not d.exists():
                            d.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copyfile(f, d)
                counts[key] = counts.get(key, 0) + 1
                if key not in used:
                    used.append(key)
                break
        else:
            sys.exit(f"module {m} not found in any package")
    lean_path = [str(dest_for(k).relative_to(tree)) for k, _ in roots if k in used]
    # library packages (not the game itself): slim the private parts of `module` files (1.4 GB
    # for core) to declarations without proofs plus the entries elaboration reads; a reduced
    # environment that is validated per game (content/check_env.lean, tools/diff_check.py)
    run(["lake", "env", "lean", "--run", str(SLIM)] +
        [str(dest_for(k)) for k, _ in roots if k in used and k != "game"], game)

    # 3. game files: sources (level documents are built from them), data, translations
    gdir = tree / "games" / owner / repo
    for f in list(game.glob("Game/**/*.lean")) + [game / "Game.lean"]:
        d = gdir / f.relative_to(game)
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, d)
    shutil.copytree(game / ".lake" / "gamedata", gdir / ".lake" / "gamedata", dirs_exist_ok=True,
                    copy_function=shutil.copyfile)
    # the inventory's arrow inserts a theorem by its shortest name in the level
    print(f"{owner}/{repo}: short names for",
          apply_short_names(gdir / ".lake" / "gamedata", short_names(game)), "theorems")
    for f in game.glob(".i18n/*/Game.json"):
        d = gdir / f.relative_to(game)
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, d)
    if (game / ".i18n" / "config.json").exists():
        (gdir / ".i18n").mkdir(exist_ok=True)  # also for a game without translations
        shutil.copyfile(game / ".i18n" / "config.json", gdir / ".i18n" / "config.json")
        # the translation template the build wrote, beside the tree (not in the APK):
        # finalize_content.py checks the app's translations against it. Without its date, so
        # that the output does not depend on the day of the build.
        lang = json.loads((game / ".i18n" / "config.json").read_text()).get("sourceLang", "en")
        pot = game / ".i18n" / lang / "Game.pot"
        if pot.exists():
            t = out / "templates" / owner / repo / "Game.pot"
            t.parent.mkdir(parents=True, exist_ok=True)
            t.write_text("".join(l for l in pot.read_text().splitlines(keepends=True)
                                 if not l.startswith('"POT-Creation-Date:')))
    for lic in ["LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING", "README.md"]:
        notice = game / lic if (game / lic).exists() else repository / lic
        if notice.exists():
            shutil.copyfile(notice, gdir / lic)

    # 4. options Lake would hand to the server for a level file
    gd = json.loads((game / ".lake" / "gamedata" / "game.json").read_text())
    some_level = next(iter(sorted((game / ".lake" / "gamedata").glob("level__*__1.json"))))
    module = json.loads(some_level.read_text())["module"]
    header = {"isModule": False, "imports": [
        {"module": "GameServer", "importAll": False, "isExported": True, "isMeta": False}]}
    setup = json.loads(run(["lake", "setup-file", module.replace(".", "/") + ".lean", "-",
                            "--no-build", "--no-cache"], game, input=json.dumps(header)).stdout)
    rev = a.revision or run(["git", "rev-parse", "HEAD"], game).stdout.strip()
    entry = {
        "owner": owner, "repo": repo,
        "title": (gd.get("tile") or {}).get("title") or gd.get("title") or repo,
        "dir": str(gdir.relative_to(tree)),
        "leanPath": lean_path,
        "options": setup.get("options", {}),
        "toolchain": toolchain, "leanGithash": githash, "revision": rev,
        "modules": counts,
    }
    (gdir / "app-game.json").write_text(json.dumps(entry, indent=1))
    (out / "closures").mkdir(exist_ok=True)
    (out / "closures" / f"{owner}__{repo}.json").write_text(json.dumps(
        {str(dest_for(k).relative_to(tree)): sorted(v) for k, v in closure.items()}, indent=0))
    cat = out / "games.json"
    games = json.loads(cat.read_text()) if cat.exists() else []
    games = [g for g in games if (g["owner"], g["repo"]) != (owner, repo)] + [entry]
    cat.write_text(json.dumps(games, indent=1))
    print(json.dumps(entry, indent=1))


if __name__ == "__main__":
    main()
