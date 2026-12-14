#!/usr/bin/env python3
"""Install content bundles the way the app's ContentStore does, into a scratch directory, so
that tests (diff_check.py) run against the installed layout rather than the build tree.

  install_emulate.py --assets ASSETS_CONTENT_DIR --dest DIR [--game owner/repo ...]

Installs the eager bundles and those of the given games (all games without --game): each
bundle is decompressed (xz, the bundle's "compression") and extracted to a staging directory,
its SHA-256 and file count are verified, its .olean files are unfiltered
(content/olean_filter.py; the bundle's "filter"), and its files are moved into DEST. Prints one line per game: `owner/repo LEAN_PATH GAME_DIR`.
"""
import argparse, hashlib, json, lzma, shutil, sys, tarfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "content"))
import olean_filter  # noqa: E402

FILTERS = {None, "olean-ptr"}
COMPRESSIONS = {"xz"}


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
        record = done / b["file"]
        if record.exists():
            if record.read_text() == b["sha256"]:
                continue
            # another APK's bundle of the same name: its files may differ (use a new DEST)
            sys.exit(f"{b['file']}: {dest} has another version of it installed")
        data = (assets / b["file"]).read_bytes()
        if hashlib.sha256(data).hexdigest() != b["sha256"]:
            sys.exit(f"{b['file']}: SHA-256 mismatch")
        if b.get("filter") not in FILTERS:
            sys.exit(f"{b['file']}: unknown filter {b.get('filter')}")
        if b.get("compression") not in COMPRESSIONS:
            sys.exit(f"{b['file']}: unknown compression {b.get('compression')}")
        stage = dest / ".staging" / b["file"]
        shutil.rmtree(stage, ignore_errors=True)
        stage.mkdir(parents=True)
        tar = lzma.decompress(data, format=lzma.FORMAT_XZ)
        tar_path = stage.parent / (b["file"] + ".tar")
        tar_path.write_bytes(tar)
        with tarfile.open(tar_path) as t:
            members = [m for m in t.getmembers() if m.isfile()]
            t.extractall(stage, filter="data")
        tar_path.unlink()
        if len(members) != b["files"]:
            sys.exit(f"{b['file']}: {len(members)} files, expected {b['files']}")
        if b.get("filter") == "olean-ptr":
            for m in members:
                if olean_filter.is_olean(m.name):
                    f = stage / m.name
                    f.write_bytes(olean_filter.apply(f.read_bytes()))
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
