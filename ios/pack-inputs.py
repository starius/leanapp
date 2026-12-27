#!/usr/bin/env python3
"""Pack what the Mac needs to build the app (nix/ios-inputs.nix).

  pack-inputs.py NAME DIR --out OUT

NAME: bundles, pages or engine. Writes OUT/lean-offline-ios-NAME-HASH.tar[.xz] and OUT/NAME.json, its
name, hash and size for nix/ios-inputs.json. The archive depends only on the files' names and content.
"""
import argparse
import base64
import hashlib
import json
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path


def pack_pages(pages, target):
    """All pages in one file, with an index of lines "OFFSET SIZE PATH" (LOFiles in app/main.mm):
    signing and installing thousands of files takes long, and some have names beyond ASCII"""
    index, offset = [], 0
    with (target / "pages.bin").open("wb") as out:
        for p in sorted(p for p in pages.rglob("*") if p.is_file()):
            data = p.read_bytes()
            out.write(data)
            index.append(f"{offset} {len(data)} {p.relative_to(pages).as_posix()}\n")
            offset += len(data)
    (target / "pages.idx").write_text("".join(index), encoding="utf-8")


def check_names(root, names):
    """A Mac's file system does not tell names apart that differ only in case"""
    lower = {}
    for n in names:
        if not n.isascii():
            sys.exit(f"{root}: {n} is not ASCII")
        if lower.setdefault(n.lower(), n) != n:
            sys.exit(f"{root}: {n} and {lower[n.lower()]} differ only in case")


def pack(name, root, out):
    files = sorted(p for p in root.rglob("*") if p.is_file())
    names = [p.relative_to(root).as_posix() for p in files]
    check_names(root, names)
    target = out / f"{name}.tar"
    with tarfile.open(target, "w", format=tarfile.PAX_FORMAT) as t:
        for p, n in zip(files, names):
            info = tarfile.TarInfo(n)
            info.size = p.stat().st_size
            with p.open("rb") as f:
                t.addfile(info, f)
    if name != "bundles":  # these are compressed already
        # one block: the number of threads does not change the result
        subprocess.run(["xz", "-9", "--threads=1", target], check=True)
        target = target.with_suffix(".tar.xz")
    with target.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").digest()
    final = target.rename(out / f"lean-offline-ios-{name}-{digest.hex()[:12]}{''.join(target.suffixes)}")
    size = final.stat().st_size
    if size >= 2 << 30:
        sys.exit(f"{final.name}: GitHub takes files of less than 2 GiB")
    return {"file": final.name, "hash": "sha256-" + base64.b64encode(digest).decode(), "size": size}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name", choices=["bundles", "pages", "engine"])
    ap.add_argument("dir", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    with tempfile.TemporaryDirectory() as t:
        if args.name == "pages":
            pack_pages(args.dir, Path(t))
        packed = pack(args.name, Path(t) if args.name == "pages" else args.dir, args.out)
    text = json.dumps(packed, indent=2) + "\n"
    (args.out / f"{args.name}.json").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
