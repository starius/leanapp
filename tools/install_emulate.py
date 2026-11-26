#!/usr/bin/env python3
"""Install content bundles the way the app's ContentStore does, into a scratch directory, so
that tests (diff_check.py) run against the installed layout rather than the build tree.

  install_emulate.py --assets ASSETS_CONTENT_DIR --dest DIR [--game owner/repo ...]

Installs the eager bundles and those of the given games (all games without --game): each
bundle is extracted to a staging directory, its SHA-256 and file count are verified, and its
files are moved into DEST. Prints one line per game: `owner/repo LEAN_PATH GAME_DIR`.
"""
import argparse, hashlib, json, shutil, subprocess, sys, tarfile
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--assets", required=True)
    ap.add_argument("--dest", required=True)
    ap.add_argument("--game", action="append", default=[])
    a = ap.parse_args()
    assets, dest = Path(a.assets).resolve(), Path(a.dest).resolve()
    index = json.loads((assets / "index.json").read_text())
    games = {f"{g['owner']}/{g['repo']}".lower(): g for g in index["games"]}
    wanted = [g.lower() for g in a.game] or list(games)
    bundles = {b["file"]: b for b in index["bundles"]}
    todo = [b for b in index["bundles"] if b["eager"]]
    for gid in wanted:
        todo += [bundles[f] for f in games[gid]["bundles"] if not bundles[f]["eager"]]
    dest.mkdir(parents=True, exist_ok=True)
    done = dest / ".bundles"
    done.mkdir(exist_ok=True)
    for b in todo:
        if (done / b["file"]).exists():
            continue
        data = (assets / b["file"]).read_bytes()
        if hashlib.sha256(data).hexdigest() != b["sha256"]:
            sys.exit(f"{b['file']}: SHA-256 mismatch")
        stage = dest / ".staging" / b["file"]
        shutil.rmtree(stage, ignore_errors=True)
        stage.mkdir(parents=True)
        tar = subprocess.run(["zstd", "-d", "-c", "--long=27"], input=data, capture_output=True, check=True).stdout
        tar_path = stage.parent / (b["file"] + ".tar")
        tar_path.write_bytes(tar)
        with tarfile.open(tar_path) as t:
            members = [m for m in t.getmembers() if m.isfile()]
            t.extractall(stage, filter="data")
        tar_path.unlink()
        if len(members) != b["files"]:
            sys.exit(f"{b['file']}: {len(members)} files, expected {b['files']}")
        for m in members:
            target = dest / m.name
            target.parent.mkdir(parents=True, exist_ok=True)
            (stage / m.name).replace(target)
        shutil.rmtree(stage)
        (done / b["file"]).write_text(b["sha256"])
    shutil.rmtree(dest / ".staging", ignore_errors=True)
    for gid in wanted:
        g = games[gid]
        print(gid, ":".join(str(dest / p) for p in g["leanPath"]), dest / g["dir"])


if __name__ == "__main__":
    main()
