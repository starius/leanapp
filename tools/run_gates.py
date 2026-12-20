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
  * check_errors.py: the commands of lost_errors.json report their error.

  run_gates.py --assets ASSETS_CONTENT_DIR --inst SCRATCH_DIR --src GAMES_SRC_DIR --lean LEAN
               [--game owner/repo ...] [--jobs 14] [--results DIR]
  run_gates.py --assets ASSETS_CONTENT_DIR --inst /data/data/app.leanoffline/files/lib --lean LEAN
               --device-lean device_lean.py [--device-jobs 6] [--game owner/repo ...] [--results DIR]

GAMES_SRC_DIR is build_game.py's --src (the built game checkouts). Exits 1 if a gate fails.

With --device-lean, run_gates.py tests the engine instead of the libraries: the same installed
libraries are checked by LEAN on the host and by the app's engine on an Android device
(device_lean.py, which reads DEVICE_ADB), and diff_check.py compares the two. On the device it
checks every level as the app does (shared, shared-back), the cases of the first level of every
world each with a server of its own, and check_errors; check_env.lean on the host lists the
installed environment for the probes. --src is not used. The device must have installed the
games' bundles (the app installs a game's when it is first opened). --inst must be the app's
library directory, /data/data/app.leanoffline/files/lib, so that paths on the host and on the
device are the same; first every file installed there on the host must be on the device with the
same SHA-256. At most --device-jobs servers run on the device at a time, and none may still run
30 seconds after a game is done.
"""
import argparse, hashlib, json, os, shlex, shutil, subprocess, sys, time
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
CONTENT = TOOLS.parent / "content"
DEVICE_LIB = "/data/data/app.leanoffline/files/lib"
sys.path.insert(0, str(TOOLS))
from diff_check import levels_of  # noqa: E402


def adb_shell(cmd):
    adb = shlex.split(os.environ.get("DEVICE_ADB", "adb"))
    return subprocess.run(adb + ["shell", cmd], stdin=subprocess.DEVNULL, capture_output=True, text=True,
                          check=True).stdout


def device_files_match(root):
    """every file installed under root on the host is on the device, with the same SHA-256"""
    host = {}
    for f in Path(root).rglob("*"):
        rel = f.relative_to(root)
        if f.is_file() and not any(part.startswith(".") for part in rel.parts):
            host[str(rel)] = hashlib.sha256(f.read_bytes()).hexdigest()
    # in batches: toybox's `find -exec {} +` can exceed the argument list's limit
    out = adb_shell(f"cd {shlex.quote(root)} && find . -type f -not -path '*/.*' -print0 | xargs -0 -n 500 sha256sum")
    device = {}
    for line in out.splitlines():
        h, _, f = line.partition("  ")
        device[f.removeprefix("./")] = h
    bad = sorted(f for f in host if device.get(f) != host[f])
    print(f"device files: {len(host) - len(bad)} of {len(host)} installed files match", flush=True)
    for f in bad[:20]:
        print(f"  differs or missing on the device: {f}")
    return not bad


def device_servers(wait=0):
    """the Lean processes running on the device; with `wait`, after at most that many seconds for
    them to end (a server ends when its stdin closes, not at once)"""
    end = time.time() + wait
    while (left := adb_shell("pidof liblean.so || true").split()) and time.time() < end:
        time.sleep(1)
    return left


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--assets", required=True)
    ap.add_argument("--inst", required=True)
    ap.add_argument("--src", default="")
    ap.add_argument("--lean", required=True)
    ap.add_argument("--game", action="append", default=[])
    ap.add_argument("--jobs", type=int, default=14)
    ap.add_argument("--results", default=".")
    ap.add_argument("--device-lean", default="")
    ap.add_argument("--device-jobs", type=int, default=6)
    a = ap.parse_args()
    if a.device_lean and Path(a.inst).resolve() != Path(DEVICE_LIB):
        sys.exit(f"--device-lean needs --inst {DEVICE_LIB}")
    if not a.device_lean and not a.src:
        sys.exit("--src is needed")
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
    if a.device_lean:
        if left := device_servers():
            sys.exit(f"Lean is already running on the device: {left}")
        if not device_files_match(a.inst):
            sys.exit("the device's installed files differ from the host's")
    for g in games:
        gid = f"{g['owner']}/{g['repo']}"
        lean_path, game_dir = installed[gid]
        p = pinned[gid]
        print(f"== {gid}", flush=True)
        kinds = Path(a.results) / f"kinds-{g['repo']}.txt"  # the stock digest, for diff_check
        imports = Path(a.results) / f"imports-{g['repo']}.txt"
        kinds.unlink(missing_ok=True)
        imports.unlink(missing_ok=True)
        if a.device_lean:
            # the reference is LEAN on the host with the same installed libraries
            ref = ("host", lean_path)
            out = Path(a.results) / f"env-{g['repo']}-installed"
            shutil.rmtree(out, ignore_errors=True)
            r = subprocess.run([a.lean, "--run", str(CONTENT / "check_env.lean"), str(out), "Game", "GameServer"],
                               env={"LEAN_PATH": lean_path, "PATH": "/usr/bin:/bin"}, capture_output=True, text=True)
            print(f"check_env installed: {r.stdout.strip()}" if r.returncode == 0 else
                  f"check_env installed failed: {(r.stdout + r.stderr).strip()[-800:]}")
            if r.returncode == 0:
                shutil.copy(out / "digest.txt", kinds)
                shutil.copy(out / "imports.txt", imports)
            else:
                failed.append(f"{gid}: check_env")
            shutil.rmtree(out, ignore_errors=True)
        else:
            src = Path(a.src) / f"{p['repo']}-{p['commit'][:12]}"
            src = src / p.get("source_dir", ".")
            stock = subprocess.run(["lake", "env", "printenv", "LEAN_PATH"], cwd=src, check=True,
                                   capture_output=True, text=True).stdout.strip()
            ref = ("stock", stock)
            r = subprocess.run([a.lean, "--run", str(CONTENT / "check_ir_refs.lean"), "Game", "GameServer"],
                               env={"LEAN_PATH": lean_path, "PATH": "/usr/bin:/bin"}, capture_output=True, text=True)
            print(r.stdout.strip())
            if r.returncode != 0:
                failed.append(f"{gid}: check_ir_refs")
            envs = {}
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
        if a.device_lean:
            firsts = {}
            for world, level in levels_of(Path(game_dir)):
                firsts.setdefault(world, level)
            runs = [("device", ["--variant", f"{ref[0]}={ref[1]}", "--shared", f"device={lean_path}",
                                "--lean-for", f"device={a.device_lean}",
                                "--jobs", str(a.jobs), "--shared-jobs", str(a.device_jobs)]),
                    ("device-fresh", ["--variant", f"{ref[0]}={ref[1]}", "--variant", f"device={lean_path}",
                                      "--lean-for", f"device={a.device_lean}", "--jobs", str(a.device_jobs),
                                      "--levels", ",".join(f"{w}/{l}" for w, l in firsts.items())])]
        else:
            runs = [("diff", ["--variant", f"stock={stock}", "--variant", f"installed={lean_path}",
                              "--shared", f"shared={lean_path}", "--jobs", str(a.jobs)])]
        for kind, run_args in runs:
            r = subprocess.run([sys.executable, str(TOOLS / "diff_check.py"), "--game", game_dir, "--lean", a.lean]
                               + run_args + ["--out", str(Path(a.results) / f"{kind}-{g['repo']}.json"),
                                             "--fixtures", str(TOOLS / "level_fixtures.json"), "--game-id", gid,
                                             "--commit", p["commit"]]
                               + (["--kinds", str(kinds), "--imports", str(imports)] if kinds.exists() else [])
                               + args, capture_output=True, text=True)
            print(f"diff_check ({kind}):")
            print("\n".join(l for l in r.stdout.splitlines()[:60]))
            if r.returncode != 0:
                print("\n".join([l for l in r.stderr.splitlines() if "resource vanished" not in l][-20:]))
                failed.append(f"{gid}: diff_check ({kind})")
        # commands whose errors were lost (lost_errors.json), on the installed environment
        cases = json.loads((TOOLS / "lost_errors.json").read_text())["cases"]
        if any(c["game"] == gid for c in cases):
            r = subprocess.run([sys.executable, str(TOOLS / "check_errors.py"), "--game", game_dir,
                                "--game-id", gid, "--lean", a.device_lean or a.lean, "--lean-path", lean_path] + args,
                               capture_output=True, text=True)
            print(r.stdout.rstrip())
            if r.returncode != 0:
                print(r.stderr[-2000:])
                failed.append(f"{gid}: check_errors")
        if a.device_lean:
            left = device_servers(wait=30)
            if left:
                print(f"Lean left running on the device: {left}")
                adb_shell(f"kill -9 {' '.join(left)}")
                failed.append(f"{gid}: Lean left running on the device")
    print("FAILED: " + ", ".join(failed) if failed else "all gates passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
