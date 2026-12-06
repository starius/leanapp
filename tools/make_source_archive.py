#!/usr/bin/env python3
"""The complete source of a release, offered next to the APK, and its notices file.

The archive has this repository at the release commit, the lean4game client with the npm
packages bundled into it (as the lockfile is after app/client's patches), the Lean engine and the libraries linked into it (libuv, OpenSSL, GMP,
CaDiCaL, mimalloc), every bundled game at its pinned commit and every Lake package of the games' manifests
at its pinned revision, and what builds the offline documentation (doc-gen4 with its packages,
MathJax's npm package). SOURCES.md inside lists each part's origin, revision and license files.
The notices file is LICENSES.md followed by the license texts of every part.

  make_source_archive.py --app-archive APP.tar --games-src DIR --client DIR --engine-build DIR
                         --docgen DIR [--notice 'PART=FILE' ...] --out lean-offline-VERSION-source.tar.xz
                         --notices lean-offline-VERSION-notices.txt

APP.tar is `git archive` of the release commit; --games-src is build_game.py's --src; --client is
the lean4game checkout the client was built from; --engine-build is the engine build directory of
engine/build-lean-android.sh (its lean4, libuv, openssl, CaDiCaL and mimalloc checkouts); --docgen is the
doc-gen4 checkout docgen/build-docs.sh built (with its packages in .lake/packages). --notice adds the
license text of a part of the APK whose source is not in the archive (Android libraries, the
NDK's C++ runtime). GMP's release tarball, the client's npm packages and MathJax's are downloaded
and checked against GMP's published SHA-256, the integrity hashes of package-lock.json and the
hash in nix/sources.json.
"""
import argparse, base64, hashlib, io, json, subprocess, sys, tarfile, tempfile, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
GMP = ("6.3.0", "a3c2b80201b89e68616f4ad30bc66aee4927c3ce50e33929ca819d5c43538898")
LICENSE_PREFIXES = ("LICENSE", "LICENCE", "COPYING", "NOTICE")


def git(d, *args):
    return subprocess.run(["git", "-C", str(d), *args], check=True, capture_output=True, text=True).stdout.strip()


def license_files(d):
    return sorted(p for p in d.iterdir() if p.is_file() and p.name.upper().startswith(LICENSE_PREFIXES))


def fetch(url):
    return urllib.request.urlopen(url, timeout=120).read()


def npm_packages(lock):
    """(name, version, resolved, integrity) of the packages of package-lock.json that can be
    bundled into the client: not only development dependencies, not native binaries for a
    platform (`os`/`cpu`: build tools), not shipped inside another package's tarball."""
    seen = {}
    for path, p in json.loads(lock.read_text())["packages"].items():
        if "node_modules/" not in path or p.get("dev") or p.get("devOptional") or p.get("link") \
                or p.get("inBundle") or "os" in p or "cpu" in p:
            continue
        name = path.rpartition("node_modules/")[2]
        seen[(name, p["version"])] = (name, p["version"], p["resolved"], p["integrity"])
    return sorted(seen.values())


def top_level(m):
    """The file name of a tarball member in the tarball's top directory, else None."""
    parts = m.name.removeprefix("./").split("/")
    return parts[1] if m.isfile() and len(parts) == 2 else None


def check_integrity(data, integrity):
    algo, _, digest = integrity.split()[0].partition("-")
    if base64.b64encode(hashlib.new(algo, data).digest()).decode() != digest:
        sys.exit(f"integrity mismatch: {integrity}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--app-archive", required=True)
    ap.add_argument("--games-src", required=True)
    ap.add_argument("--client", required=True)
    ap.add_argument("--engine-build", required=True)
    ap.add_argument("--docgen", required=True)
    ap.add_argument("--notice", action="append", default=[], help="PART=FILE")
    ap.add_argument("--out", required=True)
    ap.add_argument("--notices", required=True)
    a = ap.parse_args()
    out = Path(a.out).resolve()
    top = out.name.removesuffix(".tar.xz")
    rows = []
    texts = {}  # license text (whitespace normalized) -> [text, parts]

    def add_text(part, text):
        key = " ".join(text.split())
        if key:
            texts.setdefault(key, [text.strip(), []])[1].append(part)

    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / top
        stage.mkdir()

        def add_git(repo, rev, rel, what):
            dest = stage / rel
            dest.mkdir(parents=True, exist_ok=True)
            arch = subprocess.run(["git", "-C", str(repo), "archive", "--format=tar", rev],
                                  check=True, capture_output=True).stdout
            subprocess.run(["tar", "x", "-C", str(dest)], input=arch, check=True)
            url = git(repo, "remote", "get-url", "origin")
            files = license_files(dest)
            for f in files:
                add_text(what, f.read_text(errors="replace"))
            rows.append((what, rel, url, git(repo, "rev-parse", rev + "^{commit}"),
                         ", ".join(f.name for f in files) or "-"))

        app = stage / "app"
        app.mkdir()
        subprocess.run(["tar", "x", "-C", str(app), "-f", a.app_archive], check=True)
        add_text("this app", (app / "LICENSE").read_text())  # LICENSES.md heads the notices
        rows.append(("this app (build scripts, Android app, content tools)", "app", "-", "release commit",
                     "LICENSE, LICENSES.md"))

        add_git(Path(a.client), "HEAD", "client/lean4game", "lean4game client (patched at build time by app/client)")
        # the fonts it ships (JuliaMono also in the offline documentation) have their own licenses
        for f in sorted((stage / "client" / "lean4game" / "client" / "src" / "assets" / "fonts").glob("LICENSE*")):
            add_text(f"font {f.name.removeprefix('LICENSE-')} (lean4game client)", f.read_text())
        # the npm packages of the lockfile as app/client's patches leave it
        lock = Path(tmp) / "lock"
        lock.mkdir()
        (lock / "package-lock.json").write_bytes((stage / "client" / "lean4game" / "package-lock.json").read_bytes())
        for patch in sorted((app / "client").glob("*.patch")):
            subprocess.run(["git", "apply", "--include=package-lock.json", str(patch)], cwd=lock, check=True)
        npm_dir = stage / "client" / "npm"
        npm_dir.mkdir()
        no_file = []
        for name, version, resolved, integrity in npm_packages(lock / "package-lock.json"):
            data = fetch(resolved)
            check_integrity(data, integrity)
            (npm_dir / f"{name.replace('/', '__')}-{version}.tgz").write_bytes(data)
            found, declared = False, "?"
            with tarfile.open(fileobj=io.BytesIO(data)) as t:
                for m in t.getmembers():
                    f = top_level(m) or ""
                    if f.upper().startswith(LICENSE_PREFIXES):
                        add_text(f"npm {name}@{version}", t.extractfile(m).read().decode(errors="replace"))
                        found = True
                    elif f == "package.json":
                        declared = json.loads(t.extractfile(m).read()).get("license", "?")
            if not found:
                no_file.append(f"{name}@{version} ({declared})")
        rows.append(("npm packages bundled into the client (registry tarballs, checked against "
                     "package-lock.json)", "client/npm", "https://registry.npmjs.org", "package-lock.json",
                     "in each tarball"))

        eng = Path(a.engine_build)
        add_git(eng / "lean4", "HEAD", "engine/lean4", "Lean 4 (patched at build time by app/engine)")
        add_git(eng / "libuv", "HEAD", "engine/libuv", "libuv")
        add_git(eng / "openssl", "HEAD", "engine/openssl", "OpenSSL")
        add_git(eng / "cadical" / "src" / "cadical", "HEAD", "engine/cadical", "CaDiCaL")
        add_git(eng / "mimalloc", "HEAD", "engine/mimalloc", "mimalloc")
        ver, sha = GMP
        url = f"https://ftp.gnu.org/gnu/gmp/gmp-{ver}.tar.xz"
        data = fetch(url)
        if hashlib.sha256(data).hexdigest() != sha:
            sys.exit(f"{url}: unexpected SHA-256")
        (stage / "engine").mkdir(exist_ok=True)
        (stage / "engine" / f"gmp-{ver}.tar.xz").write_bytes(data)
        with tarfile.open(fileobj=io.BytesIO(data)) as t:
            for m in t.getmembers():
                if (top_level(m) or "").upper().startswith(LICENSE_PREFIXES):
                    add_text("GMP", t.extractfile(m).read().decode(errors="replace"))
        rows.append(("GMP (statically linked into the engine)", f"engine/gmp-{ver}.tar.xz", url, f"sha256 {sha}",
                     "COPYING, COPYING.LESSERv3, COPYINGv2, COPYINGv3 (in the tarball)"))

        games = json.loads((HERE.parent / "content" / "games.json").read_text())["games"]
        seen = set()
        for g in games:
            src = Path(a.games_src) / f"{g['repo']}-{g['commit'][:12]}"
            patched = f" (patched at build time by app/content/patches/{g['repo']})" if g.get("patches") else ""
            add_git(src, g["commit"], f"games/{g['owner']}__{g['repo']}", f"game {g['owner']}/{g['repo']}{patched}")
            for p in json.loads((src / "lake-manifest.json").read_text())["packages"]:
                key = (p["name"], p["rev"])
                if key in seen:
                    continue
                seen.add(key)
                add_git(src / ".lake" / "packages" / p["name"], p["rev"], f"lake/{p['name']}-{p['rev'][:12]}",
                        f"Lake package {p['name']}")

        # the offline documentation: doc-gen4 (its scripts and styles are in the APK) and the
        # packages it is built with, and MathJax
        pins = json.loads((app / "nix" / "sources.json").read_text())["docgen"]
        dg = Path(a.docgen)
        add_git(dg, pins["doc-gen4"]["rev"], f"docgen/doc-gen4",
                "doc-gen4 (patched at build time by app/docgen; builds the offline documentation)")
        for p in json.loads((dg / "lake-manifest.json").read_text())["packages"]:
            if (p["name"], p["rev"]) not in seen:
                seen.add((p["name"], p["rev"]))
                add_git(dg / ".lake" / "packages" / p["name"], p["rev"], f"lake/{p['name']}-{p['rev'][:12]}",
                        f"Lake package {p['name']} (builds doc-gen4)")
        mj = pins["mathjax"]
        data = fetch(mj["url"])
        algo, _, digest = mj["hash"].partition("-")
        if base64.b64encode(hashlib.new(algo, data).digest()).decode() != digest:
            sys.exit(f"{mj['url']}: unexpected hash")
        (stage / "docgen" / f"mathjax-{mj['version']}.tgz").write_bytes(data)
        with tarfile.open(fileobj=io.BytesIO(data)) as t:
            add_text("MathJax", t.extractfile("package/LICENSE").read().decode())
        rows.append(("MathJax (in the offline documentation)", f"docgen/mathjax-{mj['version']}.tgz", mj["url"],
                     mj["hash"], "package/LICENSE (in the tarball)"))

        for n in a.notice:
            part, _, path = n.partition("=")
            add_text(part, Path(path).read_text())

        lines = ["# Sources of this release", "",
                 "Each directory is the unmodified source at the listed revision. The licenses of the",
                 "parts and the terms for the APK: app/LICENSES.md. How to rebuild the APK, or relink",
                 "its engine with a modified GMP: app/BUILDING.md.", "",
                 "| Part | Path | Origin | Revision | License files |", "|---|---|---|---|---|"]
        lines += [f"| {w} | `{r}` | {u} | `{v}` | {l} |" for w, r, u, v, l in rows]
        (stage / "SOURCES.md").write_text("\n".join(lines) + "\n")
        tmp_out = out.with_suffix(".part")
        subprocess.run(["tar", "-c", "-I", "xz -T0 -6", "-f", str(tmp_out), "--owner=0", "--group=0",
                        "--sort=name", "-C", tmp, top], check=True)
        tmp_out.rename(out)
        terms = (app / "LICENSES.md").read_text().strip()

    rule, line = "=" * 78, "-" * 78
    notes = [terms, "", rule, "License texts", rule]
    for text, parts in sorted(texts.values(), key=lambda tp: tp[1][0]):
        notes += ["", line, "For: " + ", ".join(dict.fromkeys(parts)), line, "", text]
    if no_file:
        notes += ["", line, "npm packages without a license file (their declared license)", line, "",
                  "\n".join(no_file)]
    Path(a.notices).write_text("\n".join(notes) + "\n")
    print(out, out.stat().st_size)
    print(a.notices, Path(a.notices).stat().st_size, f"{len(texts)} license texts")


if __name__ == "__main__":
    main()
