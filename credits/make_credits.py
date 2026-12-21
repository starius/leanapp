#!/usr/bin/env python3
"""The APK's credits (credits.json, for the About page) and notices (notices.txt: LICENSES.md
followed by the license texts of every part).

  make_credits.py --sources DIR --content CONTENT_DIR --ndk-notice FILE [--npm-cache DIR] --out OUT

DIR has the layout of a release's source archive (tools/make_source_archive.py): app/ (this
repository), client/lean4game, client/npm/*.tgz, engine/{lean4,libuv,openssl,cadical,mimalloc},
engine/gmp-VERSION.tar.xz, games/OWNER__REPO, lake/NAME-REV, docgen/doc-gen4 and
docgen/mathjax-VERSION.tgz. The Nix build (nix/credits.nix) links the pinned sources into such
a directory. --npm-cache reads the client's npm packages from npm's cache (the one Nix fetched,
with the patched package-lock.json) instead of client/npm. CONTENT_DIR is the content (the
output of pack_game.py or nix/merge-content.py): its Lake packages are the ones in the APK.
FILE is the NDK's NOTICE (its C++ runtime is in the APK).

credits.json lists the parts of credits/components.json by group, with their versions, and the
client's npm packages as their package.json names them; the app adds the games (from
content/games.json, through the content's index). Each part of the notices belongs to an entry
of credits/components.json, a game or an npm package, and each entry has a license text there,
or its `attribution` where the license asks for one instead (CC BY), unless its `noText` says why
not; every Lake package of the content has an entry, and every
pinned Lake package an entry or a place in `buildOnly`.
"""
import argparse
import base64
import hashlib
import json
import re
import sys
import tarfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from licenses import Notices, is_license, license_files, npm_packages, read_tarball, top_level  # noqa: E402


def fail(msg):
    sys.exit(f"make_credits.py: {msg}")


def check_integrity(data, integrity):
    algo, _, digest = integrity.split()[0].partition("-")
    if base64.b64encode(hashlib.new(algo, data).digest()).decode() != digest:
        fail(f"integrity mismatch: {integrity}")


def npm_tarballs(sources, cache):
    """(name, version, tarball) of the client's npm packages: from npm's cache, by their
    integrity in its package-lock.json, or the archive's client/npm (name and version None: they
    are in the tarball's package.json)"""
    if cache:
        for name, version, _, integrity in npm_packages(cache / "package-lock.json"):
            algo, _, b64 = integrity.split()[0].partition("-")
            hexd = base64.b64decode(b64).hex()
            data = (cache / "_cacache" / "content-v2" / algo / hexd[:2] / hexd[2:4] / hexd[4:]).read_bytes()
            check_integrity(data, integrity)
            yield name, version, data
    else:
        for f in sorted((sources / "client" / "npm").glob("*.tgz")):
            yield None, None, f.read_bytes()


def person(p):
    if isinstance(p, dict):
        return p.get("name")
    if isinstance(p, str):
        return re.sub(r"\s*[<(].*$", "", p).strip() or None
    return None


def npm_entry(name, version, pkg):
    """An npm package's credits, as its package.json names its authors, license and home"""
    lic = pkg.get("license")
    if isinstance(lic, dict):
        lic = lic.get("type")
    if not lic and isinstance(pkg.get("licenses"), list):
        lic = " OR ".join(x.get("type", "?") if isinstance(x, dict) else str(x) for x in pkg["licenses"])
    names = list(dict.fromkeys(n for n in [person(pkg.get("author"))]
                               + [person(c) for c in pkg.get("contributors") or []] if n))
    repo = pkg.get("repository")
    url = repo.get("url") if isinstance(repo, dict) else repo
    if url:
        url = re.sub(r"^git\+|\.git$", "", url)
        url = re.sub(r"^(git|ssh)://(git@)?", "https://", url)
        url = re.sub(r"^git@github\.com:", "https://github.com/", url)
        if m := re.fullmatch(r"(?:github:)?([\w.-]+/[\w.-]+)", url):
            url = "https://github.com/" + m.group(1)
    if not (url and url.startswith("https://")):
        hp = pkg.get("homepage")
        url = hp if isinstance(hp, str) and hp.startswith("http") else f"https://www.npmjs.com/package/{name}"
    return {"name": name, "version": version, "license": lic or "?",
            "authors": ", ".join(names) or f"the {name} contributors", "url": url}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sources", required=True)
    ap.add_argument("--content", required=True)
    ap.add_argument("--ndk-notice", required=True)
    ap.add_argument("--npm-cache")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    root = Path(a.sources)
    app = root / "app"
    pins = json.loads((app / "nix" / "sources.json").read_text())
    table = json.loads((app / "credits" / "components.json").read_text())
    games = json.loads((app / "content" / "games.json").read_text())["games"]
    comps = {c["id"]: c for c in table["components"]}
    if bad := [c["id"] for c in comps.values() if c["group"] not in table["groups"]]:
        fail(f"entries of an unknown group: {bad}")
    used = set()  # entries with a license text
    notices = Notices()

    def part(name, text, credit):
        if credit is not None:
            if credit not in comps:
                fail(f"{name}: no entry {credit} in credits/components.json")
            used.add(credit)
        notices.add(name, text)

    def tree(name, d, credit):
        files = license_files(d)
        if not files:
            fail(f"{name}: no license file in {d}")
        for f in files:
            part(name, f.read_text(errors="replace"), credit)

    part("this app", (app / "LICENSE").read_text(), "app")

    # the web client, its fonts and its npm packages
    l4g = root / "client" / "lean4game"
    tree("lean4game (the web client)", l4g, "lean4game")
    fonts = {c["font"]: c["id"] for c in comps.values() if "font" in c}
    for f in sorted((l4g / "client" / "src" / "assets" / "fonts").glob("LICENSE*")):
        font = f.name.removeprefix("LICENSE-")
        if font not in fonts:
            fail(f"{f}: a font without an entry in credits/components.json")
        part(f"font {font} (lean4game client)", f.read_text(), fonts[font])
    npm_ids = {c["npm"]: c["id"] for c in comps.values() if "npm" in c}
    npm = []
    for name, version, data in npm_tarballs(root, Path(a.npm_cache) if a.npm_cache else None):
        texts, pkg = read_tarball(data)
        if name is None:
            name, version = pkg["name"], pkg["version"]
        e = npm_entry(name, version, pkg or {})
        for _, t in texts:
            notices.add(f"npm {name}@{version}", t)
        if not texts:
            notices.no_file.append(f"{name}@{version} ({e['license']})")
        if name in npm_ids:
            used.add(npm_ids[name])
        npm.append(e)
    if not npm:
        fail("no npm packages")

    # the engine
    eng = root / "engine"
    for name, d, credit in [("Lean 4", "lean4", "lean"), ("libuv", "libuv", "libuv"), ("OpenSSL", "openssl", "openssl"),
                            ("CaDiCaL", "cadical", "cadical"), ("mimalloc", "mimalloc", "mimalloc")]:
        tree(name, eng / d, credit)
    with tarfile.open(eng / f"gmp-{pins['gmp']['version']}.tar.xz") as t:
        for m in t.getmembers():
            if is_license(top_level(m) or ""):
                part("GMP", t.extractfile(m).read().decode(errors="replace"), "gmp")

    # the games and the Lake packages
    for g in games:
        gid = f"{g['owner']}/{g['repo']}"
        if not g.get("credits"):
            fail(f"{gid}: no credits in content/games.json")
        tree(f"game {gid}", root / "games" / f"{g['owner']}__{g['repo']}", None)
    lake_ids = {c["lake"]: c["id"] for c in comps.values() if "lake" in c}
    for key, p in sorted(pins["lake"].items()):
        if p["name"] not in lake_ids and p["name"] not in table["buildOnly"]:
            fail(f"Lake package {p['name']}: neither an entry of credits/components.json nor buildOnly")
        tree(f"Lake package {p['name']}", root / "lake" / f"{p['name']}-{p['rev'][:12]}", lake_ids.get(p["name"]))
    shipped = {}  # Lake package: the revisions in the content
    for d in sorted((Path(a.content) / "tree" / "lean").glob("*/*")):
        name, _, rev = d.name.partition("@")
        if name == "core":
            continue
        if name not in lake_ids:
            fail(f"the content has the Lake package {name}, without an entry in credits/components.json")
        shipped.setdefault(name, []).append(rev)
    if missing := sorted(set(lake_ids) - set(shipped)):
        fail(f"Lake packages of credits/components.json that are not in the content: {missing}")

    # the offline documentation
    tree("doc-gen4", root / "docgen" / "doc-gen4", "doc-gen4")
    mj = pins["docgen"]["mathjax"]
    with tarfile.open(root / "docgen" / f"mathjax-{mj['version']}.tgz") as t:
        part("MathJax", t.extractfile("package/LICENSE").read().decode(), "mathjax")

    # the Android libraries and the NDK's C++ runtime (not in the source archive)
    lic = app / "credits" / "licenses"
    part("XZ for Java", (lic / "xz-java-COPYING").read_text(), "xz-java")
    part("LLVM libc++ (Android NDK)", Path(a.ndk_notice).read_text(errors="replace"), "libcxx")
    apache = (eng / "lean4" / "LICENSE").read_text()  # the Apache License 2.0
    if "Apache License" not in apache or "Version 2.0" not in apache:
        fail("Lean's LICENSE is not the Apache License 2.0")
    for c in comps.values():
        if c["group"] == "android" and c["license"] == "Apache-2.0":
            part(c["name"], apache, c["id"])

    # a license that asks for an attribution, not for its text (CC BY): the attribution
    for c in comps.values():
        if c.get("attribution"):
            part(c["name"], c["attribution"], c["id"])

    if missing := [i for i, c in comps.items() if i not in used and not c.get("noText")]:
        fail(f"entries without a license text in the notices: {missing}")

    props = dict(line.split("=", 1) for line in (app / "android" / "version.properties").read_text().split()
                 if "=" in line)
    versions = {"app": props["versionName"], "lean": pins["lean"]["version"],
                "lean4game": pins["lean4game"]["rev"][:12], "gmp": pins["gmp"]["version"],
                "doc-gen4": pins["docgen"]["doc-gen4"].get("tag"), "mathjax": mj["version"]}
    versions |= {k: pins[k].get("tag") for k in ("libuv", "openssl", "cadical", "mimalloc")}
    versions |= {i: ", ".join(shipped[n]) for n, i in lake_ids.items()}
    versions |= {npm_ids[e["name"]]: e["version"] for e in npm if e["name"] in npm_ids}
    groups = []
    for gid in table["groups"]:
        if gid == "games":  # added by the app, from the content's index
            continue
        if gid == "npm":
            entries = sorted(npm, key=lambda e: e["name"])
        else:
            entries = []
            for c in table["components"]:
                if c["group"] == gid:
                    e = {k: c[k] for k in ("name", "url", "license", "authors")}
                    if v := c.get("version") or versions.get(c["id"]):
                        e["version"] = v
                    entries.append(e)
        groups.append({"id": gid, "entries": entries})
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "credits.json").write_text(json.dumps({"groups": groups}, ensure_ascii=False, indent=1) + "\n")
    (out / "notices.txt").write_text(notices.render((app / "LICENSES.md").read_text()))
    print(f"credits: {sum(len(g['entries']) for g in groups)} entries ({len(npm)} npm packages); "
          f"notices: {len(notices.texts)} license texts")


if __name__ == "__main__":
    main()
