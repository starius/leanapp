#!/usr/bin/env python3
"""Turn OUT_DIR/tree into zstd-compressed tar bundles + index.json for the APK.

One bundle per Lean package directory (lean/<version>/<pkg@rev>) and per game
(games/<owner>/<repo>), so shared dependencies are stored once.

  make_bundles.py --out OUT_DIR --assets ASSETS_CONTENT_DIR
"""
import argparse, hashlib, json, os, subprocess, tarfile
from pathlib import Path


def dir_size(p):
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--assets", required=True)
    ap.add_argument("--level", default="19")
    a = ap.parse_args()
    out = Path(a.out).resolve()
    tree = out / "tree"
    assets = Path(a.assets).resolve()
    assets.mkdir(parents=True, exist_ok=True)

    units = sorted(p for p in (tree / "lean").glob("*/*") if p.is_dir())
    units += sorted(p for p in (tree / "games").glob("*/*") if p.is_dir())
    bundles = []
    keep = set()
    h = hashlib.sha256()
    for u in units:
        rel = u.relative_to(tree)
        name = str(rel).replace("/", "__").replace("@", "_") + ".tar.zst"
        tar_path = assets / (name[:-4])
        files = sorted(f for f in u.rglob("*") if f.is_file())
        src_digest = hashlib.sha256("\n".join(
            f"{f.relative_to(tree)} {f.stat().st_size} {f.stat().st_mtime_ns}" for f in files).encode()).hexdigest()
        stamp = assets / (name + ".src")
        keep.add(name)
        if (assets / name).exists() and stamp.exists() and stamp.read_text() == src_digest:
            digest = hashlib.sha256((assets / name).read_bytes()).hexdigest()
            h.update(digest.encode())
            bundles.append({"file": name, "path": str(rel), "size": (assets / name).stat().st_size,
                            "unpacked": dir_size(u), "sha256": digest})
            print(f"{name}: unchanged")
            continue
        with tarfile.open(tar_path, "w", format=tarfile.PAX_FORMAT) as t:
            for f in sorted(u.rglob("*")):
                if f.is_file():
                    info = t.gettarinfo(str(f), arcname=str(f.relative_to(tree)))
                    info.uid = info.gid = 0
                    info.uname = info.gname = ""
                    info.mtime = 0
                    with open(f, "rb") as fh:
                        t.addfile(info, fh)
        subprocess.run(["zstd", "-q", "-f", "--rm", f"-{a.level}", "-T0", "--long=27", str(tar_path),
                        "-o", str(assets / name)], check=True)
        stamp.write_text(src_digest)
        digest = hashlib.sha256((assets / name).read_bytes()).hexdigest()
        h.update(digest.encode())
        bundles.append({"file": name, "path": str(rel), "size": (assets / name).stat().st_size,
                        "unpacked": dir_size(u), "sha256": digest})
        print(f"{name}: {dir_size(u)/1e6:.1f} MB -> {(assets / name).stat().st_size/1e6:.1f} MB")
    for old in assets.glob("*.tar.zst*"):
        if old.name.removesuffix(".src") not in keep:
            old.unlink()
    games = json.loads((out / "games.json").read_text())
    index = {"version": h.hexdigest()[:16], "bundles": bundles, "games": games}
    (assets / "index.json").write_text(json.dumps(index, indent=1))
    print("content version", index["version"])


if __name__ == "__main__":
    main()
