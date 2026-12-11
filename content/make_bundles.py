#!/usr/bin/env python3
"""Turn OUT_DIR/tree into zstd-compressed tar bundles + index.json for the APK.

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

  make_bundles.py --out OUT_DIR --assets ASSETS_CONTENT_DIR
"""
import argparse, hashlib, io, json, subprocess, sys, tarfile
from pathlib import Path

import olean_filter


GAMES_JSON = Path(__file__).resolve().parent / "games.json"
# every .olean part in a bundle is filtered (olean_filter.py), so that it compresses smaller;
# the index names the filter, and the app undoes it when it installs the bundle
FILTER = "olean-ptr"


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
        # "app": the app's machine translation, who reviewed it, and whether it only fills the gaps
        # of the game's own translation ("gaps": true)
        app = t.get("app", {})
        if (not (t.get("names") or app.get("reviewer")) or set(t) - {"names", "app"}
                or set(app) - {"reviewer", "gaps"} or not isinstance(app.get("gaps", False), bool)):
            sys.exit(f"games.json: {gid}: credits of the translation into {lang}: names or "
                     "app.reviewer (and app.gaps)")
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


def bundle(tree, assets, name, files, level, h):
    """Writes ASSETS/name (unless unchanged) and returns its index entry."""
    stamp = assets / (name + ".src")
    src_digest = hashlib.sha256((FILTER + "\n" + "\n".join(
        f"{f.relative_to(tree)} {f.stat().st_size} {f.stat().st_mtime_ns}" for f in files)).encode()).hexdigest()
    unpacked = sum(f.stat().st_size for f in files)
    if not ((assets / name).exists() and stamp.exists() and stamp.read_text() == src_digest):
        tar_path = assets / name[:-4]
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
        subprocess.run(["zstd", "-q", "-f", "--rm", f"-{level}", "-T0", "--long=27", str(tar_path),
                        "-o", str(assets / name)], check=True)
        stamp.write_text(src_digest)
        print(f"{name}: {unpacked/1e6:.1f} MB -> {(assets / name).stat().st_size/1e6:.1f} MB")
    else:
        print(f"{name}: unchanged")
    digest = hashlib.sha256((assets / name).read_bytes()).hexdigest()
    h.update(digest.encode())
    return {"file": name, "size": (assets / name).stat().st_size, "unpacked": unpacked,
            "files": len(files), "sha256": digest, "filter": FILTER}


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
    ap.add_argument("--level", default="19")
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
            name = unit.replace("/", "__").replace("@", "_") + f"__{tag}.tar.zst"
            entry = bundle(tree, assets, name, files, a.level, h)
            entry.update({"unit": unit, "games": sorted(ids), "eager": ids == all_ids})
            bundles.append(entry)
            keep.add(name)
            for gid in ids:
                game_bundles[gid].append(name)
    for g in games:
        unit = g["dir"]
        files = sorted(f for f in (tree / unit).rglob("*") if f.is_file())
        name = unit.replace("/", "__") + ".tar.zst"
        entry = bundle(tree, assets, name, files, a.level, h)
        entry.update({"unit": unit, "games": [game_id(g)], "eager": True})
        bundles.append(entry)
        keep.add(name)
        game_bundles[game_id(g)].append(name)
    for old in assets.glob("*.tar.zst*"):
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
