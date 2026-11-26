#!/usr/bin/env python3
"""The content gates for every game in an assets dir: install the bundles as the app does
(install_emulate.py), then for each game
  * check_ir_refs.lean on the installed libraries,
  * diff_check.py: Lake's own build of the game (stock libraries) vs the installed libraries.

  run_gates.py --assets ASSETS_CONTENT_DIR --inst SCRATCH_DIR --src GAMES_SRC_DIR --lean LEAN
               [--game owner/repo ...] [--jobs 14] [--results DIR]

GAMES_SRC_DIR is build_game.py's --src (the built game checkouts). Exits 1 if a gate fails.
"""
import argparse, json, subprocess, sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
CONTENT = TOOLS.parent / "content"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--assets", required=True)
    ap.add_argument("--inst", required=True)
    ap.add_argument("--src", required=True)
    ap.add_argument("--lean", required=True)
    ap.add_argument("--game", action="append", default=[])
    ap.add_argument("--jobs", type=int, default=14)
    ap.add_argument("--results", default=".")
    a = ap.parse_args()
    index = json.loads((Path(a.assets) / "index.json").read_text())
    pinned = {(g["owner"] + "/" + g["repo"]).lower(): g
              for g in json.loads((CONTENT / "games.json").read_text())["games"]}
    games = [g for g in index["games"] if not a.game or f"{g['owner']}/{g['repo']}" in a.game]
    out = subprocess.run([sys.executable, str(TOOLS / "install_emulate.py"), "--assets", a.assets,
                          "--dest", a.inst] + sum((["--game", f"{g['owner']}/{g['repo']}"] for g in games), []),
                         check=True, capture_output=True, text=True).stdout
    installed = {line.split()[0]: (line.split()[1], line.split()[2]) for line in out.splitlines()}
    failed = []
    for g in games:
        gid = f"{g['owner']}/{g['repo']}"
        lean_path, game_dir = installed[gid]
        p = pinned[gid]
        src = Path(a.src) / f"{p['repo']}-{p['commit'][:12]}"
        stock = subprocess.run(["lake", "env", "printenv", "LEAN_PATH"], cwd=src, check=True,
                               capture_output=True, text=True).stdout.strip()
        print(f"== {gid}", flush=True)
        r = subprocess.run([a.lean, "--run", str(CONTENT / "check_ir_refs.lean"), "Game", "GameServer"],
                           env={"LEAN_PATH": lean_path, "PATH": "/usr/bin:/bin"}, capture_output=True, text=True)
        print(r.stdout.strip())
        if r.returncode != 0:
            failed.append(f"{gid}: check_ir_refs")
        args = [f"--arg=-D{k}={str(v).lower() if isinstance(v, bool) else v}" for k, v in g["options"].items()]
        r = subprocess.run([sys.executable, str(TOOLS / "diff_check.py"), "--game", game_dir, "--lean", a.lean,
                            "--variant", f"stock={stock}", "--variant", f"installed={lean_path}",
                            "--jobs", str(a.jobs), "--out", str(Path(a.results) / f"diff-{g['repo']}.json")] + args,
                           capture_output=True, text=True)
        print("\n".join(l for l in r.stdout.splitlines()[:60]))
        if r.returncode != 0:
            failed.append(f"{gid}: diff_check")
    print("FAILED: " + ", ".join(failed) if failed else "all gates passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
