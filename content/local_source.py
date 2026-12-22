"""Stable source identities for courses authored inside this repository."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys

BUILD_DIRS = {'.git', '.lake', '.direnv', '.venv', '__pycache__', 'build'}


def patches_error(game):
    """Why a local course has no `patches`, or None: a build would patch its reusable workspace,
    which then no longer matches the course's pin on the next build."""
    if game.get('local_source') and game.get('patches'):
        return (f"{game['owner']}/{game['repo']}: a local_source course cannot have \"patches\" in "
                f"content/games.json; edit {game['local_source']} directly instead")
    return None


def source_directory(root, relative):
    root = Path(root).resolve()
    path = Path(relative)
    if path.is_absolute() or not path.parts or '..' in path.parts:
        raise ValueError(f'Local course must be a relative source directory: {relative}')
    directory = root / path
    if not directory.is_dir() or not directory.resolve().is_relative_to(root):
        raise ValueError(f'Local course is outside the repository or missing: {relative}')
    return directory


def generated(relative):
    """Whether a path of a course (relative, POSIX) is a build product or a generated catalog"""
    parts = relative.split('/')
    return any(p in BUILD_DIRS for p in parts) or (
        parts[0] == '.i18n' and relative != '.i18n/config.json')


def walked_files(directory):
    """Every authored file in the directory tree; source symlinks are not portable."""
    directory = Path(directory)
    files = []
    for current, dirs, names in os.walk(directory):
        relative_dir = Path(current).relative_to(directory)
        dirs[:] = [d for d in dirs if d not in BUILD_DIRS]
        if relative_dir.parts and relative_dir.parts[0] == '.i18n':
            dirs.clear()
        for name in dirs:
            if (Path(current) / name).is_symlink():
                raise ValueError(f'Local course source must not contain symlinks: {relative_dir / name}')
        for name in names:
            relative = (relative_dir / name).as_posix()
            if generated(relative):
                continue
            if (directory / relative).is_symlink():
                raise ValueError(f'Local course source must not contain symlinks: {relative}')
            files.append(relative)
    return sorted(files)


def tracked_files(directory):
    """The files git tracks under the directory (relative to it), or None outside a git
    checkout (e.g. Nix's copy of the course) and in a directory it ignores (a build workspace)"""
    try:
        inside = subprocess.run(['git', 'rev-parse', '--is-inside-work-tree'], cwd=directory,
                                capture_output=True, text=True)
        if inside.returncode or inside.stdout.strip() != 'true':
            return None
        if subprocess.run(['git', 'check-ignore', '-q', '.'], cwd=directory).returncode == 0:
            return None
        listed = subprocess.run(['git', 'ls-files', '-z', '--cached', '--', '.'], cwd=directory,
                                capture_output=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    return sorted({name.decode('utf-8') for name in listed.stdout.split(b'\0') if name})


def source_files(directory, git=True):
    """The course's authored files: inside a git checkout the tracked ones (Nix copies only
    those from the flake), otherwise every file; without generated Lake/template files. Warns
    about files that a git checkout has but does not track. git=False: every file, also in a git
    checkout (to check that a copy, e.g. a build workspace, has no other files)."""
    directory = Path(directory)
    files = walked_files(directory)
    tracked = tracked_files(directory) if git else None
    if tracked:
        untracked = sorted(set(files) - set(tracked))
        files = []
        for relative in tracked:
            path = directory / relative
            if generated(relative) or not (path.is_file() or path.is_symlink()):
                continue  # deleted in the working tree, or a submodule
            if path.is_symlink():
                raise ValueError(f'Local course source must not contain symlinks: {relative}')
            files.append(relative)
        if untracked:
            print(f'warning: {directory}: files that git does not track are not part of the course '
                  f'(git add them before refreshing its pin): {", ".join(untracked)}', file=sys.stderr)
    elif tracked is not None:
        print(f'warning: {directory}: git tracks none of its files; the pin uses every file, but '
              f'Nix will see none of them (git add the course before refreshing its pin)', file=sys.stderr)
    if not files:
        raise ValueError(f'Local course source is empty: {directory}')
    return files


def source_pin(directory, git=True):
    files = source_files(directory, git)
    digest = hashlib.sha256(b'lean-offline-local-source-v1\n')
    for relative in files:
        name = relative.encode('utf-8')
        data = (Path(directory) / relative).read_bytes()
        digest.update(len(name).to_bytes(8, 'big'))
        digest.update(name)
        digest.update(len(data).to_bytes(8, 'big'))
        digest.update(data)
    return {'rev': digest.hexdigest(), 'source_files': files}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--expect', required=True)
    args = parser.parse_args()
    actual = source_pin(args.directory)['rev']
    if actual != args.expect:
        parser.error('Local source changed; refresh its catalog/source pin before building')
    print('Local course source matches', actual)
