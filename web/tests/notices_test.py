"""A nested game must retain its root license and dependency notices."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest


class NestedNoticesTest(unittest.TestCase):
    def test_nested_workspace_is_included_and_missing_manifest_fails(self):
        script = Path(__file__).resolve().parents[1] / 'make-notices.py'
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            client, engine, sdk, games, out = [root / p for p in ('client', 'engine', 'sdk', 'games', 'out')]
            for relative in ['client', 'engine/lean4', 'engine/gmp-6.3.0', 'sdk',
                             'games/alice__quantum', 'games/alice__quantum/game/.lake/packages/dep']:
                d = root / relative
                d.mkdir(parents=True, exist_ok=True)
                (d / 'LICENSE').write_text('License notice for ' + relative)
            (client / 'package-lock.json').write_text('{"packages":{}}')
            manifest = games / 'alice__quantum/game/lake-manifest.json'
            manifest.write_text('{"packages":[]}')
            config = root / 'games.json'
            config.write_text(json.dumps({'games': [{'owner': 'alice', 'repo': 'quantum',
                'source_dir': 'game', 'commit': 'revision', 'url': 'https://example.org/quantum',
                'credits': {'license': 'MIT'}}]}))
            command = ['python3', str(script), '--client', str(client), '--engine-build', str(engine),
                '--games-src', str(games), '--games-config', str(config), '--emscripten', str(sdk), '--out', str(out)]
            subprocess.run(command, check=True, capture_output=True)
            credits = json.loads((out / 'credits.json').read_text())['groups'][0]['entries']
            self.assertIn('alice/quantum', [c['name'] for c in credits])
            self.assertIn('dep', [c['name'] for c in credits])
            self.assertIn('License notice for games/alice__quantum', (out / 'notices.txt').read_text())
            manifest.unlink()
            failed = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn('Missing game manifest', failed.stderr)


if __name__ == '__main__':
    unittest.main()
