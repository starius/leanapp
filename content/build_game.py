#!/usr/bin/env python3
"""Build the games listed in games.json and package them for the app.

For each game: clone it at the pinned commit into SRC_DIR/<repo>-<commit> (a commit that is
only on a pull request is fetched by the entry's "ref", e.g. refs/pull/28/head), apply the
entry's "patches" (content/patches/<repo>/), fetch Mathlib's
prebuilt files if the game uses Mathlib (`lake exe cache get`), `lake build` with the
dependency versions pinned in the game's lake-manifest.json (no `lake update`), then
pack_game.py into OUT_DIR. Requires git, elan and zstd.

  build_game.py --src SRC_DIR --out OUT_DIR [--game REPO ...]
"""
import argparse, json, shutil, subprocess, sys
from pathlib import Path
from local_source import patches_error, source_directory, source_pin

HERE = Path(__file__).resolve().parent


def run(cmd, cwd=None):
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)


def apply_patch_stack(checkout, files):
    """Resume a checkout with any prefix of its ordered patches already applied."""
    files = list(files)
    patches = [path.read_bytes() for path in files]
    # Later patches may rewrite an earlier patch's output. Git reverses the
    # whole sequence in memory when it receives one combined diff on stdin.
    for count in range(len(patches), 0, -1):
        check = subprocess.run(["git", "apply", "--check", "--reverse", "-"],
                               input=b"".join(patches[:count]), cwd=checkout, capture_output=True)
        if check.returncode == 0:
            break
    else:
        count = 0
    if count < len(patches):
        # One invocation makes a conflicting edit fail before writing any files.
        print("+ git apply", *files[count:], flush=True)
        subprocess.run(["git", "apply", "-"], input=b"".join(patches[count:]),
                       cwd=checkout, check=True)


def patch_packages(workspace, game, manifest):
    """Materialize patched dependencies before Lake reads their configurations."""
    packages = {p['name']: p for p in manifest['packages']}
    for name, patches in game.get('package_patches', {}).items():
        if name not in packages or name in {'.', '..'} or Path(name).name != name:
            raise ValueError(f'Unknown package patch target: {name}')
        package = packages[name]
        if package.get('type') != 'git':
            raise ValueError(f'Package patch target must be pinned git: {name}')
        checkout = workspace / '.lake/packages' / name
        if not checkout.exists():
            checkout.parent.mkdir(parents=True, exist_ok=True)
            run(['git', 'clone', '--filter=blob:none', '--no-checkout', package['url'], str(checkout)])
        if subprocess.run(['git', 'cat-file', '-e', package['rev'] + '^{commit}'],
                          cwd=checkout, capture_output=True).returncode:
            run(['git', 'fetch', 'origin', package['rev']], cwd=checkout)
        run(['git', '-c', 'advice.detachedHead=false', 'checkout', '-q', package['rev']], cwd=checkout)
        # Like Nix, resolve paths in the diff from the dependency checkout root.
        apply_patch_stack(checkout, [HERE / 'patches' / game['repo'] / p for p in patches])


def prepare_local_game(original, destination, expected):
    """Copy a verified source tree; reject edits to a reused generated workspace."""
    original, destination = Path(original), Path(destination)
    if destination.is_symlink() or (destination / '.lake').is_symlink():
        raise ValueError('Local build workspace and its .lake directory must not be symlinks')
    pin = source_pin(original)
    if pin['rev'] != expected:
        raise ValueError('Local source changed; refresh its source pin')
    if destination.exists() and any(destination.iterdir()) and source_pin(destination, git=False) != pin:
        raise ValueError(f'Local build workspace differs from its pin; use a fresh --src: {destination}')
    for relative in pin['source_files']:
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(original / relative, target)
    # Rebuild course outputs, while retaining downloaded dependency caches.
    # Otherwise Lake can skip MakeGame and leave stale generated metadata behind.
    for generated in [destination / '.lake/build', destination / '.lake/gamedata']:
        if generated.is_symlink():
            generated.unlink()
        elif generated.exists():
            shutil.rmtree(generated)
    for generated in (destination / '.i18n').iterdir() if (destination / '.i18n').exists() else []:
        if generated.name == 'config.json':
            continue
        if generated.is_symlink() or generated.is_file():
            generated.unlink()
        else:
            shutil.rmtree(generated)


def clear_local_package(output, owner, repo):
    """Replace this course's prior package, never its peers or shared libraries."""
    for component in (owner, repo):
        if not component or component in {'.', '..'} or Path(component).name != component:
            raise ValueError(f'Invalid game identity: {owner}/{repo}')
    output, owner, repo = Path(output), owner.lower(), repo.lower()
    for target in [output / 'tree/games' / owner / repo,
                   output / 'templates' / owner / repo]:
        if target.is_symlink():
            target.unlink()
        elif target.exists():
            shutil.rmtree(target)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--game", action="append", default=[])
    a = ap.parse_args()
    games = json.loads((HERE / "games.json").read_text())["games"]
    if a.game:
        games = [g for g in games if g["repo"] in a.game]
        if len(games) != len(a.game):
            sys.exit("unknown game in --game")
    src = Path(a.src).resolve()
    src.mkdir(parents=True, exist_ok=True)
    for g in games:
        d = src / f"{g['repo']}-{g['commit'][:12]}"
        if g.get('local_source'):
            if error := patches_error(g):
                sys.exit(error)
            original = source_directory(HERE.parent, g['local_source'])
            prepare_local_game(original, d, g['commit'])
        else:
            if not d.exists():
                run(["git", "clone", "--filter=blob:none", "--no-checkout", g["url"], str(d)])
            have = subprocess.run(["git", "cat-file", "-e", g["commit"] + "^{commit}"], cwd=d,
                                  capture_output=True).returncode == 0
            if not have and g.get("ref"):
                run(["git", "fetch", "-q", "origin", g["ref"]], cwd=d)
            run(["git", "-c", "advice.detachedHead=false", "checkout", "-q", g["commit"]], cwd=d)
        apply_patch_stack(d, [HERE / "patches" / g["repo"] / p for p in g.get("patches", [])])
        workspace = d / g.get("source_dir", ".")
        manifest = json.loads((workspace / "lake-manifest.json").read_text())
        patch_packages(workspace, g, manifest)
        if any(p["name"] == "mathlib" for p in manifest["packages"]):
            run(["lake", "exe", "cache", "get"], cwd=workspace)
        run(["lake", "build"], cwd=workspace)
        if g.get("validation_targets"):
            run(["lake", "build", *g["validation_targets"]], cwd=workspace)
        if g.get('local_source'):
            clear_local_package(a.out, g['owner'], g['repo'])
        run([sys.executable, str(HERE / "pack_game.py"), "--game", str(workspace),
             "--repository-root", str(d), "--owner", g["owner"],
             "--repo", g["repo"], "--revision", g['commit'], "--out", a.out])
    # the app's translations and text overrides (content/i18n)
    run([sys.executable, str(HERE / "finalize_content.py"), a.out])


if __name__ == "__main__":
    main()
