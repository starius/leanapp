#!/usr/bin/env python3
"""The content gates for every game in an assets dir: install the bundles as the app does
(install_emulate.py), then for each game
  * check_ir_refs.lean on the installed libraries,
  * check_env.lean: the stock and the installed environment have the same declarations (kinds,
    types, values except proofs) and extension entries; its listing of the declarations and
    module imports goes to diff_check,
  * diff_check.py: Lake's own build of the game (stock libraries) vs the installed libraries,
    checked by a document per level (as lean4game) and as the app checks them since v0.4.2
    (levels with the same imports in one document, variants shared and shared-back),

  run_gates.py --assets ASSETS_CONTENT_DIR --inst SCRATCH_DIR --src GAMES_SRC_DIR --lean LEAN
               [--game owner/repo ...] [--jobs 14] [--results DIR]

GAMES_SRC_DIR is build_game.py's --src (the built game checkouts). Exits 1 if a gate fails.
"""
import argparse, hashlib, json, shutil, subprocess, sys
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
    wanted = [x.lower() for x in a.game]
    games = [g for g in index["games"] if not wanted or f"{g['owner']}/{g['repo']}".lower() in wanted]
    if wanted and len(games) != len(wanted):
        sys.exit("unknown game in --game")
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
        envs = {}
        kinds = Path(a.results) / f"kinds-{g['repo']}.txt"  # the stock digest, for diff_check
        imports = Path(a.results) / f"imports-{g['repo']}.txt"
        kinds.unlink(missing_ok=True)
        imports.unlink(missing_ok=True)
        for name, lp in [("stock", stock), ("installed", lean_path)]:
            out = Path(a.results) / f"env-{g['repo']}-{name}"
            shutil.rmtree(out, ignore_errors=True)
            r = subprocess.run([a.lean, "--run", str(CONTENT / "check_env.lean"), str(out), "Game", "GameServer"],
                               env={"LEAN_PATH": lp, "PATH": "/usr/bin:/bin"}, capture_output=True, text=True)
            print(f"check_env {name}: {r.stdout.strip()}" if r.returncode == 0 else
                  f"check_env {name} failed: {(r.stdout + r.stderr).strip()[-800:]}")
            if r.returncode == 0:
                envs[name] = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in out.iterdir()}
        if len(envs) < 2 or envs["stock"] != envs["installed"]:
            if len(envs) == 2:
                bad = sorted(k for k in envs["stock"].keys() | envs["installed"].keys()
                             if envs["stock"].get(k) != envs["installed"].get(k))
                print(f"check_env: {len(bad)} of {len(envs['stock'])} files differ: {bad[:20]}")
                d = subprocess.run(["diff", str(Path(a.results) / f"env-{g['repo']}-stock" / "digest.txt"),
                                    str(Path(a.results) / f"env-{g['repo']}-installed" / "digest.txt")],
                                   capture_output=True, text=True).stdout
                print("\n".join(d.splitlines()[:30]))
            failed.append(f"{gid}: check_env")
        else:
            print(f"check_env: stock and installed environments match "
                  f"({len(envs['stock']) - 2} modules)")  # without digest.txt and imports.txt
            shutil.copy(Path(a.results) / f"env-{g['repo']}-stock" / "digest.txt", kinds)
            shutil.copy(Path(a.results) / f"env-{g['repo']}-stock" / "imports.txt", imports)
            for name in envs:
                shutil.rmtree(Path(a.results) / f"env-{g['repo']}-{name}")
        args = [f"--arg=-D{k}={str(v).lower() if isinstance(v, bool) else v}" for k, v in g["options"].items()]
        r = subprocess.run([sys.executable, str(TOOLS / "diff_check.py"), "--game", game_dir, "--lean", a.lean,
                            "--variant", f"stock={stock}", "--variant", f"installed={lean_path}",
                            "--shared", f"shared={lean_path}",
                            "--jobs", str(a.jobs), "--out", str(Path(a.results) / f"diff-{g['repo']}.json"),
                            "--fixtures", str(TOOLS / "level_fixtures.json"), "--game-id", gid,
                            "--commit", p["commit"]] + (["--kinds", str(kinds), "--imports", str(imports)]
                                                         if kinds.exists() else []) + args,
                           capture_output=True, text=True)
        print("\n".join(l for l in r.stdout.splitlines()[:60]))
        if r.returncode != 0:
            print("\n".join([l for l in r.stderr.splitlines() if "resource vanished" not in l][-20:]))
            failed.append(f"{gid}: diff_check")
        # commands whose errors were lost (lost_errors.json), on the installed environment
        cases = json.loads((TOOLS / "lost_errors.json").read_text())["cases"]
        if any(c["game"] == gid for c in cases):
            r = subprocess.run([sys.executable, str(TOOLS / "check_errors.py"), "--game", game_dir,
                                "--game-id", gid, "--lean", a.lean, "--lean-path", lean_path] + args,
                               capture_output=True, text=True)
            print(r.stdout.rstrip())
            if r.returncode != 0:
                print(r.stderr[-2000:])
                failed.append(f"{gid}: check_errors")
    print("FAILED: " + ", ".join(failed) if failed else "all gates passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
