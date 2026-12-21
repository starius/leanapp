"""Stable source identities for courses authored inside this repository."""
import argparse
import hashlib
import os
from pathlib import Path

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


def source_files(directory):
    """Exclude generated Lake/template files; source symlinks are not portable."""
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
            if name in BUILD_DIRS:
                continue
            relative = relative_dir / name
            if relative.parts[0] == '.i18n' and relative.as_posix() != '.i18n/config.json':
                continue
            path = directory / relative
            if path.is_symlink():
                raise ValueError(f'Local course source must not contain symlinks: {relative}')
            files.append(relative.as_posix())
    files.sort()
    if not files:
        raise ValueError(f'Local course source is empty: {directory}')
    return files


def source_pin(directory):
    files = source_files(directory)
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
