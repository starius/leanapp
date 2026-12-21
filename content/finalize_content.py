#!/usr/bin/env python3
"""Apply the app's translations and text overrides to the packed games (the output of
pack_game.py, or of nix/merge-content.py): the last step before the content is bundled, in both
build routes.

  finalize_content.py CONTENT_DIR [--i18n DIR] [--games GAMES_JSON]

DIR (default: content/i18n) holds, per game of GAMES_JSON (default: content/games.json):
  OWNER/REPO/LANG/Game.po        a translation of the game: a whole catalog, as upstream's
                                 `.i18n/LANG/Game.po`, for the pinned commit (header
                                 X-Game-Revision). It replaces the game's own translation into
                                 LANG, if any, and LANG is added to the languages the game
                                 offers.
  OWNER/REPO/app-overrides.json  {REF: {LANG: [[OLD, NEW], ...]}}: passages of the game's texts
                                 that are wrong in the app (they speak of a website), replaced
                                 in the text of the entry whose source reference (`#:`) is REF,
                                 e.g. "Game.lean:52". In LANG's translation, or for `en` or the
                                 source language in the text itself; each OLD must occur exactly
                                 once. Every language that has a translation of the entry must
                                 be listed, and `en` too (the client falls back to it), so that
                                 none keeps the website's text.

A catalog entry or an override is accepted only for a msgid of the game's template as the build
wrote it (CONTENT_DIR/templates/OWNER/REPO/Game.pot).

A game's "cover_crop" in GAMES_JSON, the viewBox "X Y WIDTH HEIGHT" of an SVG cover, makes the
app show that part of the cover: e.g. only the picture of a cover whose other part repeats the
game's title, which the tile already shows above it. The root element's viewBox, width and
height are replaced; nothing else of the image changes.

Optional `cover_image` filenames in GAMES_JSON select app-owned art from `--covers`
(default: content/covers). Images and tile references are shared by APK and web. The game's
own cover image is then removed, unless the game's data or translations name it elsewhere
(e.g. a world's image or a Markdown image in a text). A game has `cover_image` or
`cover_crop`, not both: the crop applies to the game's own SVG cover.
Only translations, game metadata and covers (installed, cropped or the replaced one removed)
change; every other file is checked to stay byte-identical.
"""
import argparse
import hashlib
import json
import re
import shutil
import sys
import urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import i18n_po  # noqa: E402


def digests(tree):
    return {str(f.relative_to(tree)): hashlib.sha256(f.read_bytes()).hexdigest()
            for f in sorted(tree.rglob("*")) if f.is_file()}


def fail(msg):
    sys.exit(f"finalize_content.py: {msg}")


def drop_unused_image(tree, gd_dir, relative, allowed, gid):
    """Remove the game's replaced cover image unless something the client reads names it: the
    client loads a game's images only by the paths in its data (.lake/gamedata/*.json: the tile,
    the worlds' images, Markdown images in texts) and in its translations (.i18n/*/Game.json).
    Any mention of the file's name, with or without its directory, keeps it."""
    f = gd_dir / relative
    if not f.is_file() or f.is_symlink() or not f.resolve().is_relative_to(gd_dir.resolve()):
        return
    names = {f.name, urllib.parse.quote(f.name)}
    pattern = re.compile(r"(?<![\w.%-])(?:" + "|".join(map(re.escape, names)) + r")(?![\w.-])")
    texts = list(gd_dir.rglob("*.json")) + list((gd_dir.parent.parent / ".i18n").glob("*/Game.json"))
    if any(pattern.search(t.read_text(errors="replace")) for t in texts if t.is_file()):
        print(f"{gid}: its own cover {relative} is still referenced, kept")
        return
    f.unlink()
    allowed.add(str(f.relative_to(tree)))
    print(f"{gid}: its own cover {relative}, now unused, removed")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("content")
    ap.add_argument("--i18n", default=str(HERE / "i18n"))
    ap.add_argument("--games", default=str(HERE / "games.json"))
    ap.add_argument("--covers", default=str(HERE / "covers"))
    a = ap.parse_args()
    content, i18n = Path(a.content), Path(a.i18n)
    tree = content / "tree"
    games = json.loads(Path(a.games).read_text())["games"]
    pinned = {f"{g['owner']}/{g['repo']}".lower(): g["commit"] for g in games}
    for g in games:
        if g.get("cover_image") and g.get("cover_crop"):
            fail(f"{g['owner']}/{g['repo']}: both cover_image and cover_crop; cover_crop shows part "
                 "of the game's own SVG cover, which cover_image replaces: keep one of them")
    # the languages games.json credits to the app's translations
    app_langs = {f"{g['owner']}/{g['repo']}".lower(): {lang for lang, t in
                 g.get("credits", {}).get("translations", {}).items() if "app" in t} for g in games}
    ours = {}  # game: the languages of its catalogs in DIR
    for po in i18n.glob("*/*/*/Game.po"):
        ours.setdefault(f"{po.parts[-4]}/{po.parts[-3]}".lower(), set()).add(po.parts[-2])
    for gid in pinned:
        if app_langs[gid] != ours.get(gid, set()):
            fail(f"{gid}: catalogs in {sorted(ours.get(gid, set()))}, but games.json credits the "
                 f"app's translation for {sorted(app_langs[gid])}")
    before = digests(tree)
    allowed = set()

    for gdir in sorted(p for p in i18n.glob("*/*") if p.is_dir()):
        gid = f"{gdir.parent.name}/{gdir.name}".lower()
        if gid not in pinned:
            fail(f"{gdir}: not a game of {a.games}")
        game = tree / "games" / gid
        if not game.is_dir():
            print(f"{gid}: not in this content, skipped")
            continue
        pot = content / "templates" / gid / "Game.pot"
        if not pot.exists():
            fail(f"{gid}: no translation template {pot}")
        tpl_entries = i18n_po.parse(pot.read_text())[1]
        template = {e.msgid for e in tpl_entries}
        gd_file = game / ".lake" / "gamedata" / "game.json"
        gd = json.loads(gd_file.read_text())
        langs = list(gd.get("tile", {}).get("languages") or [])
        src_lang = json.loads((game / ".i18n" / "config.json").read_text()).get("sourceLang", "en")

        def out_json(lang):
            f = game / ".i18n" / lang / "Game.json"
            allowed.add(str(f.relative_to(tree)))
            return f

        # translations
        for po in sorted(gdir.glob("*/Game.po")):
            lang = po.parent.name
            header, entries = i18n_po.parse(po.read_text())
            rev = i18n_po.header_fields(header).get("X-Game-Revision")
            if rev != pinned[gid]:
                fail(f"{po}: X-Game-Revision {rev} is not the pinned commit {pinned[gid]}")
            unknown = [e.msgid for e in entries if not e.obsolete and e.msgid not in template]
            if unknown:
                fail(f"{po}: {len(unknown)} msgids not in the game's template, e.g. {unknown[0][:60]!r}")
            f = out_json(lang)
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(i18n_po.dump_json(i18n_po.to_json(entries)))
            if lang not in langs:
                langs.append(lang)
            print(f"{gid} {lang}: {len(i18n_po.to_json(entries))} of {len(template)} texts")

        # overrides
        ov_file = gdir / "app-overrides.json"
        if ov_file.exists():
            for ref, by_lang in json.loads(ov_file.read_text()).items():
                hits = [e for e in tpl_entries if ref in " ".join(e.refs).split()]
                if len(hits) != 1:
                    fail(f"{ov_file}: {ref}: {len(hits)} entries of the template have this reference")
                msgid = hits[0].msgid
                have = {p.parent.name for p in (game / ".i18n").glob("*/Game.json")
                        if msgid in json.loads(p.read_text())}
                missing = (have | {"en"}) - set(by_lang)
                if missing:
                    fail(f"{ov_file}: {ref}: no replacement for {sorted(missing)}")
                for lang, pairs in by_lang.items():
                    f = out_json(lang)
                    d = json.loads(f.read_text()) if f.exists() else {}
                    if msgid in d:
                        text = d[msgid]
                    elif lang in (src_lang, "en"):
                        text = msgid
                    else:
                        fail(f"{ov_file}: {ref}: the game has no translation of it into {lang}")
                    for old, new in pairs:
                        if text.count(old) != 1:
                            fail(f"{ov_file}: {ref} {lang}: found {text.count(old)} times: {old[:60]!r}")
                        text = text.replace(old, new)
                    d[msgid] = text
                    f.parent.mkdir(parents=True, exist_ok=True)
                    f.write_text(i18n_po.dump_json(d))
                    print(f"{gid} {lang}: {ref} changed for the app")

        if langs != list(gd.get("tile", {}).get("languages") or []):
            gd.setdefault("tile", {})["languages"] = langs
            gd_file.write_text(json.dumps(gd, ensure_ascii=False))
            allowed.add(str(gd_file.relative_to(tree)))

    # App-owned cover art is applied once, before both platform packagers run.
    for g in games:
        filename = g.get("cover_image")
        if not filename:
            continue
        gid = f"{g['owner']}/{g['repo']}".lower()
        gd_dir = tree / "games" / gid / ".lake" / "gamedata"
        if not gd_dir.is_dir():
            continue
        asset = Path(filename)
        if asset.name != filename or asset.suffix.lower() not in (".png", ".jpg", ".webp"):
            fail(f"{gid}: cover_image must be an image filename within --covers")
        source = Path(a.covers) / asset
        if not source.is_file():
            fail(f"{gid}: missing cover_image {source}")
        image = "images/lean-offline-cover" + asset.suffix.lower()
        target = gd_dir / image
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        allowed.add(str(target.relative_to(tree)))
        gd_file = gd_dir / "game.json"
        gd = json.loads(gd_file.read_text())
        replaced = gd.setdefault("tile", {}).get("image")
        gd["tile"]["image"] = image
        gd_file.write_text(json.dumps(gd, ensure_ascii=False))
        allowed.add(str(gd_file.relative_to(tree)))
        print(f"{gid}: app cover {filename} installed")
        if replaced and replaced != image:
            drop_unused_image(tree, gd_dir, replaced, allowed, gid)

    # covers shown in part
    for g in games:
        crop = g.get("cover_crop")
        gid = f"{g['owner']}/{g['repo']}".lower()
        gd_dir = tree / "games" / gid / ".lake" / "gamedata"
        if not crop or not gd_dir.is_dir():
            continue
        if not re.fullmatch(r"-?\d+(\.\d+)? -?\d+(\.\d+)? \d+(\.\d+)? \d+(\.\d+)?", crop):
            fail(f"{gid}: cover_crop {crop!r} is not a viewBox \"X Y WIDTH HEIGHT\"")
        image = json.loads((gd_dir / "game.json").read_text()).get("tile", {}).get("image", "")
        f = gd_dir / image
        if not image.endswith(".svg") or not f.is_file():
            fail(f"{gid}: cover_crop needs an SVG cover, the game's is {image!r}")
        svg = f.read_text()
        root = re.search(r"<svg\b[^>]*>", svg)
        if not root:
            fail(f"{f}: no <svg> element")
        tag = root.group(0)
        w, h = crop.split()[2:]
        for attr, value in (("viewBox", crop), ("width", w), ("height", h)):
            if len(re.findall(rf'\s{attr}="[^"]*"', tag)) != 1:
                fail(f"{f}: the <svg> element has no single {attr}")
            tag = re.sub(rf'(\s{attr}=)"[^"]*"', rf'\g<1>"{value}"', tag)
        f.write_text(svg[:root.start()] + tag + svg[root.end():])
        allowed.add(str(f.relative_to(tree)))
        print(f"{gid}: cover {image} cropped to {crop}")

    after = digests(tree)
    changed = {f for f in before.keys() | after.keys() if before.get(f) != after.get(f)}
    if changed - allowed:
        fail(f"files changed that must not: {sorted(changed - allowed)[:5]}")
    print(f"finalized: {len(changed)} files changed")


if __name__ == "__main__":
    main()
