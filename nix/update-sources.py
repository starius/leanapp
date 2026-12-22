#!/usr/bin/env python3
"""Write nix/sources.json: every source the flake fetches, pinned with its Nix hash.

From content/games.json and the lake-manifest.json of each game (at its pinned commit) it
lists the games, every Lake package of their manifests (one entry per repository and
revision) and, per game, the packages of its workspace. It also pins Lean (source and the
release toolchains), libuv, OpenSSL, CaDiCaL and mimalloc (at the tags Lean's CMakeLists.txt
names), GMP, the lean4game client, and for the offline documentation (docgen/) doc-gen4 at the
tag of the Lean version with the packages of its manifest, and MathJax's npm package. Needs
network access and `nix`.

Hashes that are known only from a build (the Mathlib cache, the client's npm dependencies)
are in nix/hashes.json (see BUILDING.md).

  nix/update-sources.py
"""
import argparse, json, re, subprocess, sys, tempfile, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'content'))
from local_source import patches_error, source_directory, source_pin  # noqa: E402

OUT = ROOT / "nix" / "sources.json"

LEAN_VERSION = "4.36.0"
LIBUV_TAG = "v1.51.0"
OPENSSL_TAG = "openssl-3.5.4"
GMP = ("6.3.0", "a3c2b80201b89e68616f4ad30bc66aee4927c3ce50e33929ca819d5c43538898")
LEAN4GAME = ("leanprover-community", "lean4game", "558cbc336809fe0e95a8382e67440fbe23420cbc")
DOCGEN4_TAG = f"v{LEAN_VERSION}"
MATHJAX = "3.2.2"
TOOLCHAIN_ASSETS = {"x86_64-linux": "linux", "aarch64-linux": "linux_aarch64"}


def get(url):
    with urllib.request.urlopen(url) as r:
        return r.read()


def nix_hash(url, unpack):
    args = ["nix-prefetch-url", "--type", "sha256"] + (["--unpack"] if unpack else []) + [url]
    b32 = subprocess.run(args, check=True, capture_output=True, text=True).stdout.strip()
    return subprocess.run(["nix", "hash", "convert", "--hash-algo", "sha256", "--to", "sri", b32],
                          check=True, capture_output=True, text=True).stdout.strip()


def tag_rev(owner, repo, tag):
    out = subprocess.run(["git", "ls-remote", f"https://github.com/{owner}/{repo}",
                          f"refs/tags/{tag}", f"refs/tags/{tag}^{{}}"],
                         check=True, capture_output=True, text=True).stdout.split("\n")
    revs = dict(reversed(l.split("\t")) for l in out if l)
    return revs.get(f"refs/tags/{tag}^{{}}") or revs[f"refs/tags/{tag}"]


def github(owner, repo, rev):
    """A fetchFromGitHub source."""
    return {"owner": owner, "repo": repo, "rev": rev,
            "hash": nix_hash(f"https://github.com/{owner}/{repo}/archive/{rev}.tar.gz", True)}


def owner_repo(url):
    m = re.fullmatch(r"https://github\.com/([^/]+)/([^/]+?)(\.git)?/?", url)
    if not m:
        sys.exit(f"not a GitHub repository: {url}")
    return m.group(1), m.group(2)


def lake_package(s, p, who):
    """The key of the Lake package P of a manifest in s["lake"], added if new"""
    if p["type"] != "git":
        sys.exit(f"{who}: package {p['name']} is not a git package")
    key = f"{p['name']}@{p['rev'][:12]}"
    if key not in s["lake"]:
        po, pr = owner_repo(p["url"])
        s["lake"][key] = github(po, pr, p["rev"]) | {"name": p["name"], "url": p["url"],
                                                    "subDir": p.get("subDir")}
        print(key, file=sys.stderr)
    return key


def patched_manifest(raw, manifest_path, patches):
    """Read the same manifest the game builders see after applying app patches."""
    path = Path(manifest_path)
    if path.is_absolute() or '..' in path.parts:
        raise ValueError(f'Manifest must be within the source tree: {manifest_path}')
    manifest_path = path.as_posix()
    if not patches:
        return json.loads(raw)
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / manifest_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        for patch in patches:
            subprocess.run(['git', 'apply', '--allow-empty', '--include=' + manifest_path,
                            str(patch)], cwd=tmp, check=True)
        return json.loads(target.read_bytes())


def prune_lake(s):
    """Keep the package closure of games and the retained documentation build."""
    used = {key for game in s['games'] for key in game['packages']}
    used.update(s.get('docgen', {}).get('doc-gen4', {}).get('packages', []))
    s['lake'] = {key: value for key, value in s['lake'].items() if key in used}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    refresh = parser.add_mutually_exclusive_group()
    refresh.add_argument('--games-only', action='store_true',
                         help='Retain engine/toolchain/docgen pins and refresh game sources')
    refresh.add_argument('--local-games-only', action='store_true',
                         help='Refresh authored courses; require remote-game pins to be unchanged')
    args = parser.parse_args()
    catalog_path = ROOT / 'content/games.json'
    catalog = json.loads(catalog_path.read_text())
    games_cfg = catalog['games']
    if args.games_only or args.local_games_only:
        s = json.loads(OUT.read_text())
        if s['lean']['version'] != LEAN_VERSION or s['lean4game']['rev'] != LEAN4GAME[2]:
            parser.error('Existing engine pins differ; use a full source refresh')
        existing_games = {g['id']: g for g in s['games']}
        s['games'] = []
    else:
        s = base_sources()
    catalog_changed = False
    for g in games_cfg:
        gid = f"{g['owner']}/{g['repo']}"
        if args.local_games_only and not g.get('local_source'):
            pin = existing_games.get(gid)
            if pin is None or pin['rev'] != g['commit'] or any(
                    pin.get(k, default) != g.get(k, default) for k, default in
                    [('patches', []), ('source_dir', '.'), ('package_patches', {}),
                     ('validation_targets', [])]):
                parser.error(f'{gid}: remote source changed; use --games-only')
            if owner_repo(g['url']) != (pin['owner'], pin['repo']):
                parser.error(f'{gid}: remote repository changed; use --games-only')
            s['games'].append(pin)
            continue
        source_dir = g.get("source_dir", ".")
        manifest_path = (Path(source_dir) / "lake-manifest.json").as_posix()
        if g.get('local_source'):
            if error := patches_error(g):
                parser.error(error)
            directory = source_directory(ROOT, g['local_source'])
            pin = source_pin(directory)
            if manifest_path not in pin['source_files']:
                parser.error(f"{gid}: {g['local_source']}/{manifest_path} is not among the course's "
                             'source files (untracked by git, or missing); git add it first')
            if g.get('commit') != pin['rev']:
                g['commit'] = pin['rev']
                catalog_changed = True
            raw = (directory / manifest_path).read_bytes()
            source = {'owner': g['owner'], 'repo': g['repo'], 'local_source': g['local_source'], **pin}
        else:
            owner, repo = owner_repo(g["url"])
            raw = get(f"https://raw.githubusercontent.com/{owner}/{repo}/{g['commit']}/{manifest_path}")
            source = github(owner, repo, g['commit'])
        patches = [ROOT / 'content/patches' / g['repo'] / p for p in g.get('patches', [])]
        manifest = patched_manifest(raw, manifest_path, patches)
        if args.local_games_only:
            unknown = [p['name'] for p in manifest['packages']
                       if f"{p['name']}@{p['rev'][:12]}" not in s['lake']]
            if unknown:
                parser.error(f'{gid}: new dependency pins {unknown}; use --games-only')
        pkgs = [lake_package(s, p, g['repo']) for p in manifest["packages"]]
        s["games"].append(source | {"id": gid,
            "packages": pkgs, "patches": g.get("patches", []),
            **({"source_dir": source_dir} if source_dir != "." else {}),
            **({"validation_targets": g["validation_targets"]} if g.get("validation_targets") else {}),
            **({"package_patches": g["package_patches"]} if g.get("package_patches") else {})})
        print(g['repo'], file=sys.stderr)
    if args.games_only or args.local_games_only:
        prune_lake(s)
    if not args.local_games_only:
        finish_sources(s, refresh_docs=not args.games_only)
    if catalog_changed:
        catalog_path.write_text(json.dumps(catalog, ensure_ascii=False, indent=1) + '\n')
    OUT.write_text(json.dumps(s, indent=1) + "\n")
    print(f"wrote {OUT}", file=sys.stderr)


def base_sources():
    lean_rev = tag_rev("leanprover", "lean4", f"v{LEAN_VERSION}")
    cmake = get(f"https://raw.githubusercontent.com/leanprover/lean4/{lean_rev}/CMakeLists.txt").decode()
    cadical_tag = re.search(r"GIT_TAG\s+(rel-[0-9.]+)", cmake).group(1)
    mimalloc_tag = re.search(r"GIT_REPOSITORY https://github\.com/microsoft/mimalloc\s.*?GIT_TAG\s+(v[0-9.]+)",
                             cmake, re.S).group(1)
    release = json.loads(get(f"https://api.github.com/repos/leanprover/lean4/releases/tags/v{LEAN_VERSION}"))
    assets = {a["name"]: a for a in release["assets"]}
    toolchains = {}
    for system, suffix in TOOLCHAIN_ASSETS.items():
        a = assets[f"lean-{LEAN_VERSION}-{suffix}.tar.zst"]
        hexd = a["digest"].removeprefix("sha256:")
        sri = subprocess.run(["nix", "hash", "convert", "--hash-algo", "sha256", "--to", "sri", hexd],
                             check=True, capture_output=True, text=True).stdout.strip()
        toolchains[system] = {"url": a["browser_download_url"], "hash": sri}

    s = {
        "comment": "Generated by nix/update-sources.py; do not edit.",
        "lean": {"version": LEAN_VERSION, "src": github("leanprover", "lean4", lean_rev),
                 "toolchain": toolchains},
        "libuv": github("libuv", "libuv", tag_rev("libuv", "libuv", LIBUV_TAG)) | {"tag": LIBUV_TAG},
        "openssl": github("openssl", "openssl", tag_rev("openssl", "openssl", OPENSSL_TAG)) | {"tag": OPENSSL_TAG},
        "cadical": github("arminbiere", "cadical", tag_rev("arminbiere", "cadical", cadical_tag)) | {"tag": cadical_tag},
        "mimalloc": github("microsoft", "mimalloc", tag_rev("microsoft", "mimalloc", mimalloc_tag)) | {"tag": mimalloc_tag},
        "gmp": {"version": GMP[0], "url": f"https://ftp.gnu.org/gnu/gmp/gmp-{GMP[0]}.tar.xz",
                "hash": subprocess.run(["nix", "hash", "convert", "--hash-algo", "sha256", "--to", "sri", GMP[1]],
                                       check=True, capture_output=True, text=True).stdout.strip()},
        "lean4game": github(*LEAN4GAME),
        "games": [],
        "lake": {},
    }
    return s


def finish_sources(s, refresh_docs=True):
    # the Mathlib cache workspace: Mathlib's own manifest, at the revision the games use
    for key in [k for k in s["lake"] if k.startswith("mathlib@")]:
        rev = s["lake"][key]["rev"]
        manifest = json.loads(get(f"https://raw.githubusercontent.com/leanprover-community/mathlib4/{rev}/lake-manifest.json"))
        deps = []
        for p in manifest["packages"]:
            k = f"{p['name']}@{p['rev'][:12]}"
            if k not in s["lake"]:
                sys.exit(f"Mathlib {rev[:12]} needs {k}, which no game manifest has")
            deps.append(k)
        s["lake"][key]["packages"] = deps
    # the offline documentation: doc-gen4 for the Lean version, with its packages, and MathJax
    if not refresh_docs:
        return
    dg_rev = tag_rev("leanprover", "doc-gen4", DOCGEN4_TAG)
    manifest = json.loads(get(f"https://raw.githubusercontent.com/leanprover/doc-gen4/{dg_rev}/lake-manifest.json"))
    mathjax_url = f"https://registry.npmjs.org/mathjax/-/mathjax-{MATHJAX}.tgz"
    s["docgen"] = {
        "doc-gen4": github("leanprover", "doc-gen4", dg_rev) | {
            "tag": DOCGEN4_TAG, "packages": [lake_package(s, p, "doc-gen4") for p in manifest["packages"]]},
        "mathjax": {"version": MATHJAX, "url": mathjax_url, "hash": nix_hash(mathjax_url, False)},
    }


if __name__ == "__main__":
    main()
