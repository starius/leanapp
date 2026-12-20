#!/usr/bin/env python3
"""Build the games listed in games.json and package them for the app.

For each game: clone it at the pinned commit into SRC_DIR/<repo>-<commit> (a commit that is
only on a pull request is fetched by the entry's "ref", e.g. refs/pull/28/head), apply the
entry's "patches" (content/patches/<repo>/), fetch Mathlib's
prebuilt files if the game uses Mathlib (`lake exe cache get`), `lake build` with the
dependency versions pinned in the game's lake-manifest.json (no `lake update`), then
pack_game.py into OUT_DIR. Requires git, elan and zstd.

  build_game.py --src SRC_DIR --out OUT_DIR [--game REPO ...]
"""
import argparse, json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def run(cmd, cwd=None):
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--game", action="append", default=[])
    a = ap.parse_args()
    games = json.loads((HERE / "games.json").read_text())["games"]
    if a.game:
        games = [g for g in games if g["repo"] in a.game]
        if len(games) != len(a.game):
            sys.exit("unknown game in --game")
    src = Path(a.src).resolve()
    src.mkdir(parents=True, exist_ok=True)
    for g in games:
        d = src / f"{g['repo']}-{g['commit'][:12]}"
        if not d.exists():
            run(["git", "clone", "--filter=blob:none", "--no-checkout", g["url"], str(d)])
        have = subprocess.run(["git", "cat-file", "-e", g["commit"] + "^{commit}"], cwd=d,
                              capture_output=True).returncode == 0
        if not have and g.get("ref"):
            run(["git", "fetch", "-q", "origin", g["ref"]], cwd=d)
        run(["git", "-c", "advice.detachedHead=false", "checkout", "-q", g["commit"]], cwd=d)
        for patch in g.get("patches", []):  # content/patches/REPO/, see games.json
            f = HERE / "patches" / g["repo"] / patch
            if subprocess.run(["git", "apply", "--check", "-R", str(f)], cwd=d,
                              capture_output=True).returncode != 0:  # not applied yet
                run(["git", "apply", str(f)], cwd=d)
        workspace = d / g.get("source_dir", ".")
        manifest = json.loads((workspace / "lake-manifest.json").read_text())
        if any(p["name"] == "mathlib" for p in manifest["packages"]):
            run(["lake", "exe", "cache", "get"], cwd=workspace)
        run(["lake", "build"], cwd=workspace)
        if g.get("validation_targets"):
            run(["lake", "build", *g["validation_targets"]], cwd=workspace)
        run([sys.executable, str(HERE / "pack_game.py"), "--game", str(workspace),
             "--repository-root", str(d), "--owner", g["owner"],
             "--repo", g["repo"], "--out", a.out])
    # the app's translations and text overrides (content/i18n)
    run([sys.executable, str(HERE / "finalize_content.py"), a.out])


if __name__ == "__main__":
    main()
