"""Source pins must follow compatibility patches, including nested workspaces."""
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('update_sources', ROOT / 'nix/update-sources.py')
update = importlib.util.module_from_spec(spec)
spec.loader.exec_module(update)


class SourcePinsTest(unittest.TestCase):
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
