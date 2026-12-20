#!/usr/bin/env python3
"""Turn OUT_DIR/tree into xz-compressed tar bundles + index.json for the APK.

Every game's data (games/<owner>/<repo>) is one bundle. A Lean package directory
(lean/<version>/<pkg@rev>) is split by the set of games that use each file (from
OUT_DIR/closures/, written by pack_game.py): one bundle per (package, set of games). All
bundles of a package extract into the package's directory; the files of a module always
share a bundle. Bundles needed by every game, and the games' data, are `eager` (installed on
first launch); the others are installed when a game that needs them is first opened.
index.json lists the games in the order of games.json's "catalog", each with its "group" and
"credits", and under "console" the Lean console's libraries (`leanPath` and the bundles of
these packages). Lean's .olean files are filtered before compression (olean_filter.py); each
bundle's "filter" says so.

A bundle of more than PART bytes is split into parts (at module boundaries), each a bundle of
its own (NAME.pN.tar.xz), so that the app can extract them at the same time. The compression:
xz (LZMA2, preset 9e) with lc=0, lp=3, pb=3, as Lean's files are mostly 8-byte words, and a
dictionary of at most 32 MiB, which bounds the app's memory per extraction (ContentStore.kt).

  make_bundles.py --out OUT_DIR --assets ASSETS_CONTENT_DIR [--jobs N]
"""
import argparse, concurrent.futures, hashlib, io, json, lzma, os, sys, tarfile
from pathlib import Path

import olean_filter


GAMES_JSON = Path(__file__).resolve().parent / "games.json"
# every .olean part in a bundle is filtered (olean_filter.py), so that it compresses smaller;
# the index names the filter, and the app undoes it when it installs the bundle
FILTER = "olean-ptr"
COMPRESSION = "xz"
PART = 128 << 20
MAX_DICT = 32 << 20


def xz_filters(unpacked):
    """LZMA2 settings; the dictionary need not be larger than the data"""
    d = 1 << 20
    while d < min(unpacked, MAX_DICT):
        d <<= 1
    return [{"id": lzma.FILTER_LZMA2, "preset": 9 | lzma.PRESET_EXTREME, "dict_size": d,
             "lc": 0, "lp": 3, "pb": 3}]


def compress(tar_path, out_path, unpacked):
    """xz-compresses TAR_PATH into OUT_PATH and deletes TAR_PATH (in a worker process)"""
    data = Path(tar_path).read_bytes()
    Path(out_path).write_bytes(lzma.compress(data, format=lzma.FORMAT_XZ, check=lzma.CHECK_CRC32,
                                             filters=xz_filters(unpacked)))
    Path(tar_path).unlink()


def game_id(g):
    return f"{g['owner']}/{g['repo']}".lower()


def check_credits(g):
    """games.json's "credits" of the game `g`: authors, license, translators by language"""
    c = g.get("credits")
    gid = f"{g['owner']}/{g['repo']}"
    if not (isinstance(c, dict) and c.get("license") and c.get("authors")
            and all(isinstance(a, str) and a for a in c["authors"])):
        sys.exit(f"games.json: {gid}: credits need a license and authors")
    if unknown := set(c) - {"license", "authors", "translations"}:
        sys.exit(f"games.json: {gid}: unknown credits fields {sorted(unknown)}")
    for lang, t in c.get("translations", {}).items():
        # "app": the app's machine translation, who made it (default: Claude and Codex) and who
        # reviewed it, as names (a name or a list of them: the client shows them in the language of
        # the interface, joining a list as that language does), whether the review was a
        # technical one ("review": "technical"), and whether it only fills the gaps of the game's
        # own translation ("gaps": true)
        app = t.get("app", {})
        names = lambda v: (isinstance(v, str) and v) or (
            isinstance(v, list) and v and all(isinstance(n, str) and n for n in v))
        if (not (t.get("names") or app.get("reviewer")) or set(t) - {"names", "app"}
                or set(app) - {"reviewer", "gaps", "translator", "review"}
                or ("app" in t and not names(app.get("reviewer")))
                or ("translator" in app and not names(app["translator"]))
                or app.get("review", "technical") != "technical"
                or not isinstance(app.get("gaps", False), bool)
                or (app.get("gaps") and "review" in app)):
            sys.exit(f"games.json: {gid}: credits of the translation into {lang}: names or "
                     "app.reviewer (optional app.translator, app.review, app.gaps)")
    return c


def in_catalog_order(games):
    """The games in the order of games.json's "catalog", each with its "group" and "credits".
    Every game of games.json must be in exactly one group (the content may have fewer, see
    build_game.py --game)."""
    cfg = json.loads(GAMES_JSON.read_text())
    credits = {game_id(g): dict(check_credits(g), url=g["url"]) for g in cfg["games"]}
    place = {}  # game id: (position, group)
    for grp in cfg["catalog"]:
        for gid in grp["games"]:
            if gid.lower() in place:
                sys.exit(f"games.json: {gid} is in the catalog twice")
            place[gid.lower()] = (len(place), grp["group"])
    configured = {game_id(g) for g in cfg["games"]}
    if configured != place.keys():
        sys.exit(f"games.json: games not in the catalog {sorted(configured - place.keys())}, "
                 f"catalog entries that are not games {sorted(place.keys() - configured)}")
    if unknown := sorted({game_id(g) for g in games} - configured):
        sys.exit(f"games not in games.json: {unknown}")
    return [dict(g, group=place[game_id(g)][1], credits=credits[game_id(g)])
            for g in sorted(games, key=lambda g: place[game_id(g)][0])]


def module_key(f):
    """the files of one module (.olean, .olean.server, .olean.private, .ir, .ir.sig) share a key"""
    n = str(f)
    for e in (".olean.server", ".olean.private", ".olean", ".ir.sig", ".ir"):
        if n.endswith(e):
            return n[: -len(e)]
    return n


def parts(name, files):
    """[(name, files)]: FILES (sorted) in parts of at most about PART bytes, a module's files in
    one part; one part keeps NAME"""
    out, cur, size, key = [], [], 0, None
    for f in files:
        k = module_key(f)
        if cur and size >= PART and k != key:
            out.append(cur)
            cur, size = [], 0
        cur.append(f)
        size += f.stat().st_size
        key = k
    if cur:
        out.append(cur)
    if len(out) == 1:
        return [(name, out[0])]
    base = name.removesuffix(".tar.xz")
    return [(f"{base}.p{i + 1}.tar.xz", p) for i, p in enumerate(out)]


class Bundler:
    """Writes the bundles' tar files, then compresses the changed ones in parallel."""

    def __init__(self, tree, assets, jobs):
        self.tree, self.assets, self.jobs = tree, assets, jobs
        self.pending = []  # (name, tar path, unpacked, stamp, digest)
        self.entries = []  # (name, entry without the asset's size and digest)

    def add(self, name, files):
        """Adds the bundle NAME of FILES (split into parts); returns the parts' index entries."""
        return [self.add_part(pname, pfiles) for pname, pfiles in parts(name, files)]

    def add_part(self, name, files):
        tree, assets = self.tree, self.assets
        stamp = assets / (name + ".src")
        src_digest = hashlib.sha256((FILTER + " " + COMPRESSION + " " + repr(xz_filters(PART)) + "\n" + "\n".join(
            f"{f.relative_to(tree)} {f.stat().st_size} {f.stat().st_mtime_ns}" for f in files)).encode()).hexdigest()
        unpacked = sum(f.stat().st_size for f in files)
        entry = {"file": name, "unpacked": unpacked, "files": len(files), "filter": FILTER,
                 "compression": COMPRESSION}
        self.entries.append(entry)
        if (assets / name).exists() and stamp.exists() and stamp.read_text() == src_digest:
            print(f"{name}: unchanged")
            return entry
        tar_path = assets / (name.removesuffix(".xz"))
        with tarfile.open(tar_path, "w", format=tarfile.PAX_FORMAT) as t:
            for f in files:
                info = t.gettarinfo(str(f), arcname=str(f.relative_to(tree)))
                info.uid = info.gid = 0
                info.uname = info.gname = ""
                info.mtime = 0
                info.mode = 0o644  # the app ignores modes; this keeps the build's out of the bundle
                data = f.read_bytes()
                if olean_filter.is_olean(f.name):
                    data = olean_filter.apply(data)
                t.addfile(info, io.BytesIO(data))
        self.pending.append((name, tar_path, unpacked, stamp, src_digest))
        return entry

    def finish(self, h):
        """Compresses the pending tar files; completes the entries (size, sha256) in order."""
        # the largest first, so that the last to finish are small
        todo = sorted(self.pending, key=lambda p: -p[2])
        with concurrent.futures.ProcessPoolExecutor(self.jobs) as ex:
            futs = {name: ex.submit(compress, str(tar), str(self.assets / name), unpacked)
                    for name, tar, unpacked, _, _ in todo}
            for name, _, unpacked, stamp, src_digest in todo:
                futs[name].result()
                stamp.write_text(src_digest)
                print(f"{name}: {unpacked/1e6:.1f} MB -> {(self.assets / name).stat().st_size/1e6:.1f} MB")
        for e in self.entries:
            data = (self.assets / e["file"]).read_bytes()
            e["size"] = len(data)
            e["sha256"] = hashlib.sha256(data).hexdigest()
            h.update(e["sha256"].encode())


def console_libraries(tree, bundles):
    """The Lean console's libraries: `leanPath`, core and every other package of the games but
    their own (GameServer, i18n), and the `bundles` of these packages."""
    units = sorted(str(u.relative_to(tree)) for u in (tree / "lean").glob("*/*") if u.is_dir())
    by_name = {}
    for unit in units:
        name = unit.rsplit("/", 1)[1].split("@")[0]
        if name in ("GameServer", "i18n"):
            continue
        if name in by_name:
            sys.exit(f"two revisions of {name} for the console: {by_name[name]}, {unit}")
        by_name[name] = unit
    if "core" not in by_name:
        sys.exit("no core library for the console")
    lean_path = [by_name.pop("core")] + sorted(by_name.values())
    return {"leanPath": lean_path, "bundles": [b["file"] for b in bundles if b["unit"] in lean_path]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--assets", required=True)
    # each worker holds a part and an xz encoder of about 0.4 GB
    ap.add_argument("--jobs", type=int, default=min(os.cpu_count() or 1, 16))
    a = ap.parse_args()
    out = Path(a.out).resolve()
    tree = out / "tree"
    assets = Path(a.assets).resolve()
    assets.mkdir(parents=True, exist_ok=True)

    games = json.loads((out / "games.json").read_text())
    listed = in_catalog_order(games)  # before the bundles: a catalog error ends the build at once
    all_ids = frozenset(game_id(g) for g in games)
    # which games use each library file: {unit: {path in unit: set of game ids}}
    users = {}
    for g in games:
        closure = json.loads((out / "closures" / f"{g['owner']}__{g['repo']}.json").read_text())
        for unit, paths in closure.items():
            for p in paths:
                users.setdefault(unit, {}).setdefault(p, set()).add(game_id(g))

    bundles, keep = [], set()
    h = hashlib.sha256()
    bundler = Bundler(tree, assets, a.jobs)
    game_bundles = {gid: [] for gid in all_ids}
    for u in sorted(p for p in (tree / "lean").glob("*/*") if p.is_dir()):
        unit = str(u.relative_to(tree))
        used = users.get(unit, {})
        by_set = {}
        for f in sorted(f for f in u.rglob("*") if f.is_file()):
            rel = str(f.relative_to(u))
            if rel not in used:
                sys.exit(f"{unit}/{rel} is used by no game: rebuild the tree (stale file)")
            by_set.setdefault(frozenset(used[rel]), []).append(f)
        missing = [p for p in used if not (u / p).is_file()]
        if missing:
            sys.exit(f"{unit}: {len(missing)} files of game closures are missing, e.g. {missing[0]}")
        for ids, files in sorted(by_set.items(), key=lambda kv: sorted(kv[0])):
            tag = "all" if ids == all_ids else "+".join(sorted(i.replace("/", "_") for i in ids))
            if len(tag) > 80:  # file names are limited to 255 bytes
                tag = f"{len(ids)}games-" + hashlib.sha256(" ".join(sorted(ids)).encode()).hexdigest()[:12]
            name = unit.replace("/", "__").replace("@", "_") + f"__{tag}.tar.xz"
            for entry in bundler.add(name, files):
                entry.update({"unit": unit, "games": sorted(ids), "eager": ids == all_ids})
                bundles.append(entry)
                keep.add(entry["file"])
                for gid in ids:
                    game_bundles[gid].append(entry["file"])
    for g in games:
        unit = g["dir"]
        files = sorted(f for f in (tree / unit).rglob("*") if f.is_file())
        name = unit.replace("/", "__") + ".tar.xz"
        for entry in bundler.add(name, files):
            entry.update({"unit": unit, "games": [game_id(g)], "eager": True})
            bundles.append(entry)
            keep.add(entry["file"])
            game_bundles[game_id(g)].append(entry["file"])
    bundler.finish(h)
    for old in [*assets.glob("*.tar.zst*"), *assets.glob("*.tar.xz*"), *assets.glob("*.tar")]:
        if old.name.removesuffix(".src") not in keep:
            old.unlink()
    index_games = [dict(g, bundles=game_bundles[game_id(g)]) for g in listed]
    index = {"version": h.hexdigest()[:16], "bundles": bundles, "games": index_games,
             "console": console_libraries(tree, bundles)}
    (assets / "index.json").write_text(json.dumps(index, indent=1))
    eager = sum(b["size"] for b in bundles if b["eager"])
    lazy = [b for b in bundles if b["file"] in index["console"]["bundles"] and not b["eager"]]
    print(f"console: {len(index['console']['leanPath'])} packages, lazy {sum(b['size'] for b in lazy)/1e6:.0f} MB "
          f"-> {sum(b['unpacked'] for b in lazy)/1e6:.0f} MB")
    print(f"content version {index['version']}: {len(bundles)} bundles, "
          f"{sum(b['size'] for b in bundles)/1e6:.0f} MB ({eager/1e6:.0f} MB eager)")
    for g in index_games:
        lazy = [b for b in bundles if b["file"] in g["bundles"] and not b["eager"]]
        print(f"  {game_id(g)} ({g['group']}): {len(g['bundles'])} bundles, lazy {sum(b['size'] for b in lazy)/1e6:.0f} MB "
              f"-> {sum(b['unpacked'] for b in lazy)/1e6:.0f} MB")


if __name__ == "__main__":
    main()
