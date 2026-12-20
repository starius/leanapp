#!/usr/bin/env python3
"""The complete source of a release, offered next to the APK.

The archive has this repository at the release commit, the lean4game client with the npm
packages bundled into it (as the lockfile is after app/client's patches), the Lean engine and the libraries linked into it (libuv, OpenSSL, GMP,
CaDiCaL, mimalloc), every bundled game at its pinned commit and every Lake package of the games' manifests
at its pinned revision, and what builds the offline documentation (doc-gen4 with its packages,
MathJax's npm package). SOURCES.md inside lists each part's origin, revision and license files.
The release's notices file is the APK's (credits/make_credits.py, `nix build .#credits`).

  make_source_archive.py --app-archive APP.tar --games-src DIR --client DIR --engine-build DIR
                         --docgen DIR --out lean-offline-VERSION-source.tar.xz

APP.tar is `git archive` of the release commit; --games-src is build_game.py's --src; --client is
the lean4game checkout the client was built from; --engine-build is the engine build directory of
engine/build-lean-android.sh (its lean4, libuv, openssl, CaDiCaL and mimalloc checkouts); --docgen is the
doc-gen4 checkout docgen/build-docs.sh built (with its packages in .lake/packages). GMP's release tarball, the client's npm packages and MathJax's are downloaded
and checked against GMP's published SHA-256, the integrity hashes of package-lock.json and the
hash in nix/sources.json.
"""
import argparse, base64, hashlib, json, shutil, subprocess, sys, tempfile, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "credits"))
from licenses import license_files, npm_packages  # noqa: E402
sys.path.insert(0, str(HERE.parent / 'content'))
from local_source import source_directory, source_pin  # noqa: E402

GMP = ("6.3.0", "a3c2b80201b89e68616f4ad30bc66aee4927c3ce50e33929ca819d5c43538898")


def git(d, *args):
    return subprocess.run(["git", "-C", str(d), *args], check=True, capture_output=True, text=True).stdout.strip()


def fetch(url):
    return urllib.request.urlopen(url, timeout=120).read()


def check_integrity(data, integrity):
    algo, _, digest = integrity.split()[0].partition("-")
    if base64.b64encode(hashlib.new(algo, data).digest()).decode() != digest:
        sys.exit(f"integrity mismatch: {integrity}")


def copy_local_course(app, stage, game):
    original = source_directory(app, game['local_source'])
    pin = source_pin(original)
    if pin['rev'] != game['commit']:
        raise ValueError(f"Local course source does not match its release pin: {game['repo']}")
    destination = stage / 'games' / f"{game['owner']}__{game['repo']}"
    for relative in pin['source_files']:
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(original / relative, target)
    return original, destination


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--app-archive", required=True)
    ap.add_argument("--games-src", required=True)
    ap.add_argument("--client", required=True)
    ap.add_argument("--engine-build", required=True)
    ap.add_argument("--docgen", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out).resolve()
    top = out.name.removesuffix(".tar.xz")
    rows = []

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
            rows.append((what, rel, url, git(repo, "rev-parse", rev + "^{commit}"),
                         ", ".join(f.name for f in files) or "-"))

        app = stage / "app"
        app.mkdir()
        subprocess.run(["tar", "x", "-C", str(app), "-f", a.app_archive], check=True)
        rows.append(("this app (build scripts, Android app, content tools)", "app", "-", "release commit",
                     "LICENSE, LICENSES.md"))

        add_git(Path(a.client), "HEAD", "client/lean4game", "lean4game client (patched at build time by app/client)")
        # the npm packages of the lockfile as app/client's patches leave it
        lock = Path(tmp) / "lock"
        lock.mkdir()
        (lock / "package-lock.json").write_bytes((stage / "client" / "lean4game" / "package-lock.json").read_bytes())
        for patch in sorted((app / "client").glob("*.patch")):
            subprocess.run(["git", "apply", "--include=package-lock.json", str(patch)], cwd=lock, check=True)
        npm_dir = stage / "client" / "npm"
        npm_dir.mkdir()
        for name, version, resolved, integrity in npm_packages(lock / "package-lock.json"):
            data = fetch(resolved)
            check_integrity(data, integrity)
            (npm_dir / f"{name.replace('/', '__')}-{version}.tgz").write_bytes(data)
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
        rows.append(("GMP (statically linked into the engine)", f"engine/gmp-{ver}.tar.xz", url, f"sha256 {sha}",
                     "COPYING, COPYING.LESSERv3, COPYINGv2, COPYINGv3 (in the tarball)"))

        games = json.loads((app / "content" / "games.json").read_text())["games"]
        seen = set()
        for g in games:
            src = Path(a.games_src) / f"{g['repo']}-{g['commit'][:12]}"
            patched = f" (patched at build time by app/content/patches/{g['repo']})" if g.get("patches") else ""
            if g.get('local_source'):
                original, archived = copy_local_course(app, stage, g)
                rows.append((f"game {g['owner']}/{g['repo']}", archived.relative_to(stage).as_posix(),
                             g['url'], 'sha256:' + g['commit'],
                             ', '.join(f.name for f in license_files(original))))
            else:
                add_git(src, g["commit"], f"games/{g['owner']}__{g['repo']}", f"game {g['owner']}/{g['repo']}{patched}")
            src = src / g.get("source_dir", ".")
            manifest_root = original / g.get('source_dir', '.') if g.get('local_source') else src
            for p in json.loads((manifest_root / "lake-manifest.json").read_text())["packages"]:
                key = (p["name"], p["rev"])
                if key in seen:
                    continue
                seen.add(key)
                add_git(src / ".lake" / "packages" / p["name"], p["rev"], f"lake/{p['name']}-{p['rev'][:12]}",
                    f"Lake package {p['name']}" + (f" (patched at build time by app/content/patches/{g['repo']})"
                                                  if p['name'] in g.get('package_patches', {}) else ""))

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
        rows.append(("MathJax (in the offline documentation)", f"docgen/mathjax-{mj['version']}.tgz", mj["url"],
                     mj["hash"], "package/LICENSE (in the tarball)"))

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
    print(out, out.stat().st_size)


if __name__ == "__main__":
    main()
