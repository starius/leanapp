"""Source pins must follow compatibility patches, including nested workspaces."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('update_sources', ROOT / 'nix/update-sources.py')
update = importlib.util.module_from_spec(spec)
spec.loader.exec_module(update)


class SourcePinsTest(unittest.TestCase):
    def test_local_refresh_is_offline_and_preserves_remote_pins(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            course = root / 'courses' / 'Example'
            course.mkdir(parents=True)
            (course / 'lake-manifest.json').write_text('{"packages":[]}\n')
            (course / 'Game.lean').write_text('import GameServer\n')
            (root / 'content').mkdir()
            (root / 'nix').mkdir()
            remote = {'id': 'Upstream/Remote', 'owner': 'Upstream', 'repo': 'Remote',
                      'rev': 'a' * 40, 'hash': 'unchanged', 'packages': [], 'patches': []}
            pins = {'lean': {'version': update.LEAN_VERSION},
                    'lean4game': {'rev': update.LEAN4GAME[2]},
                    'games': [remote], 'lake': {}, 'docgen': {}}
            catalog = {'games': [
                {'owner': 'Upstream', 'repo': 'Remote', 'commit': 'a' * 40,
                 'url': 'https://github.com/Upstream/Remote'},
                {'owner': 'Local', 'repo': 'Example', 'commit': 'stale',
                 'url': 'https://github.com/example/app/tree/main/courses/Example',
                 'local_source': 'courses/Example'}]}
            config = root / 'content/games.json'
            config.write_text(json.dumps(catalog))
            output = root / 'nix/sources.json'
            output.write_text(json.dumps(pins))
            with patch.object(update, 'ROOT', root), patch.object(update, 'OUT', output), \
                    patch('sys.argv', ['update-sources.py', '--local-games-only']), \
                    patch.object(update, 'get', side_effect=AssertionError('network')), \
                    patch.object(update, 'github', side_effect=AssertionError('fetch')):
                update.main()
            actual = json.loads(output.read_text())
            saved = json.loads(config.read_text())
            self.assertEqual(actual['games'][0], remote)
            self.assertEqual(actual['games'][1]['rev'], saved['games'][1]['commit'])
            self.assertEqual(actual['games'][1]['rev'], update.source_pin(course)['rev'])
            self.assertEqual(actual['games'][1]['source_files'], ['Game.lean', 'lake-manifest.json'])
            before_output, before_config = output.read_bytes(), config.read_bytes()
            (course / 'lake-manifest.json').write_text(json.dumps({'packages': [
                {'name': 'newmathlib', 'rev': 'b' * 40, 'type': 'git',
                 'url': 'https://github.com/example/newmathlib'}]}))
            with patch.object(update, 'ROOT', root), patch.object(update, 'OUT', output), \
                    patch('sys.argv', ['update-sources.py', '--local-games-only']), \
                    patch.object(update, 'get', side_effect=AssertionError('network')), \
                    patch.object(update, 'github', side_effect=AssertionError('fetch')), \
                    self.assertRaises(SystemExit):
                update.main()
            self.assertEqual(output.read_bytes(), before_output)
            self.assertEqual(config.read_bytes(), before_config)
            # an authored course is edited directly, not patched
            (course / 'lake-manifest.json').write_text('{"packages":[]}\n')
            catalog['games'][1]['patches'] = ['fix.patch']
            config.write_text(json.dumps(catalog))
            before_config = config.read_bytes()
            errors = io.StringIO()
            with patch.object(update, 'ROOT', root), patch.object(update, 'OUT', output), \
                    patch('sys.argv', ['update-sources.py', '--local-games-only']), \
                    patch.object(update, 'get', side_effect=AssertionError('network')), \
                    patch.object(update, 'github', side_effect=AssertionError('fetch')), \
                    contextlib.redirect_stderr(errors), self.assertRaises(SystemExit):
                update.main()
            self.assertIn('Local/Example: a local_source course cannot have "patches"', errors.getvalue())
            self.assertEqual(output.read_bytes(), before_output)
            self.assertEqual(config.read_bytes(), before_config)

    def test_local_manifest_must_be_a_source_file(self):
        """Nix copies only tracked files: an untracked lake-manifest.json must not pin packages"""
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            course = root / 'courses' / 'Example'
            course.mkdir(parents=True)
            (course / 'lake-manifest.json').write_text('{"packages":[]}\n')
            (course / 'Game.lean').write_text('import GameServer\n')
            subprocess.run(['git', 'init', '-q'], cwd=root, check=True)
            subprocess.run(['git', 'add', 'courses/Example/Game.lean'], cwd=root, check=True)
            (root / 'content').mkdir()
            (root / 'nix').mkdir()
            pins = {'lean': {'version': update.LEAN_VERSION}, 'lean4game': {'rev': update.LEAN4GAME[2]},
                    'games': [], 'lake': {}, 'docgen': {}}
            catalog = {'games': [{'owner': 'Local', 'repo': 'Example', 'commit': 'stale',
                                  'url': 'https://github.com/example/app/tree/main/courses/Example',
                                  'local_source': 'courses/Example'}]}
            config, output = root / 'content/games.json', root / 'nix/sources.json'
            config.write_text(json.dumps(catalog))
            output.write_text(json.dumps(pins))
            before_config, before_output = config.read_bytes(), output.read_bytes()
            errors = io.StringIO()
            with patch.object(update, 'ROOT', root), patch.object(update, 'OUT', output), \
                    patch('sys.argv', ['update-sources.py', '--local-games-only']), \
                    patch.object(update, 'get', side_effect=AssertionError('network')), \
                    patch.object(update, 'github', side_effect=AssertionError('fetch')), \
                    contextlib.redirect_stderr(errors), self.assertRaises(SystemExit):
                update.main()
            self.assertIn('lake-manifest.json is not among the course\'s source files', errors.getvalue())
            self.assertEqual(config.read_bytes(), before_config)
            self.assertEqual(output.read_bytes(), before_output)

    def test_game_refresh_drops_obsolete_libraries_and_retains_docgen_pins(self):
        pins = {'games': [{'packages': ['mathlib@new', 'shared']}],
                'docgen': {'doc-gen4': {'packages': ['doc-helper', 'shared']}},
                'lake': {key: {'rev': key} for key in
                         ['mathlib@old', 'mathlib@new', 'shared', 'doc-helper', 'removed-game']}}
        update.prune_lake(pins)
        self.assertEqual(set(pins['lake']), {'mathlib@new', 'shared', 'doc-helper'})

    def test_ported_dependency_pin_and_unrelated_missing_file(self):
        for prefix in ['', 'game/']:
            with self.subTest(workspace=prefix), tempfile.TemporaryDirectory() as tmp:
                name = prefix + 'lake-manifest.json'
                patch = Path(tmp) / 'port.patch'
                patch.write_text(
                    f'--- a/{name}\n+++ b/{name}\n@@ -1 +1 @@\n'
                    '-{"packages":[{"name":"mathlib","rev":"old"}]}\n'
                    '+{"packages":[{"name":"mathlib","rev":"ported"}]}\n'
                    '--- a/Game.lean\n+++ b/Game.lean\n@@ -1 +1 @@\n'
                    '-import Old\n+import New\n')
                raw = b'{"packages":[{"name":"mathlib","rev":"old"}]}\n'
                result = update.patched_manifest(raw, name, [patch])
                self.assertEqual(result['packages'][0]['rev'], 'ported')

    def test_patch_without_manifest_leaves_pins_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            patch = Path(tmp) / 'guidance.patch'
            patch.write_text('--- a/Game.lean\n+++ b/Game.lean\n@@ -1 +1 @@\n-old\n+new\n')
            raw = b'{"packages":[]}\n'
            self.assertEqual(update.patched_manifest(raw, 'lake-manifest.json', [patch]),
                             json.loads(raw))

    def test_stale_manifest_patch_fails_instead_of_pinning_wrong_revision(self):
        with tempfile.TemporaryDirectory() as tmp:
            patch = Path(tmp) / 'stale.patch'
            patch.write_text('--- a/lake-manifest.json\n+++ b/lake-manifest.json\n'
                             '@@ -1 +1 @@\n-wrong context\n+{}\n')
            with self.assertRaises(subprocess.CalledProcessError):
                update.patched_manifest(b'{"packages":[]}\n', 'lake-manifest.json', [patch])

    def test_manifest_path_cannot_escape_temporary_tree(self):
        for name in ['../lake-manifest.json', '/tmp/lake-manifest.json']:
            with self.subTest(name=name), self.assertRaises(ValueError):
                update.patched_manifest(b'{}', name, [])


if __name__ == '__main__':
    unittest.main()
