"""The browser notices: LICENSES.md first, every part's license, credits by group."""
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


def fixture(root):
    """A minimal set of build sources with one nested game; the command that collects them"""
    client, engine, sdk, games, out = [root / p for p in ('client', 'engine', 'sdk', 'games', 'out')]
    for relative in ['client', 'engine/lean4', 'engine/gmp-6.3.0', 'sdk',
                     'games/alice__quantum', 'games/alice__quantum/game/.lake/packages/Cli',
                     'games/alice__quantum/game/.lake/packages/GameServer']:
        d = root / relative
        d.mkdir(parents=True, exist_ok=True)
        (d / 'LICENSE').write_text('License notice for ' + relative)
    (client / 'package-lock.json').write_text('{"packages":{}}')
    (games / 'alice__quantum/game/lake-manifest.json').write_text('{"packages":[]}')
    config = root / 'games.json'
    config.write_text(json.dumps({'games': [{'owner': 'alice', 'repo': 'quantum',
        'source_dir': 'game', 'commit': 'revision', 'url': 'https://example.org/quantum',
        'credits': {'license': 'MIT'}}]}))
    return ['python3', str(ROOT / 'web/make-notices.py'), '--client', str(client), '--engine-build', str(engine),
            '--games-src', str(games), '--games-config', str(config), '--emscripten', str(sdk), '--out', str(out)]


class NoticesTest(unittest.TestCase):
    def test_nested_workspace_is_included_and_missing_manifest_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            command = fixture(root)
            subprocess.run(command, check=True, capture_output=True)
            groups = json.loads((root / 'out/credits.json').read_text())['groups']
            names = [e['name'] for g in groups for e in g['entries']]
            self.assertNotIn('alice/quantum', names)  # web/package.py adds the games
            notices = (root / 'out/notices.txt').read_text()
            self.assertIn('License notice for games/alice__quantum\n', notices)
            # a build-only Lake package: its notice, but no entry (without a link) on the About page
            self.assertNotIn('Cli', names)
            self.assertIn('License notice for games/alice__quantum/game/.lake/packages/Cli', notices)
            self.assertTrue(all(e['url'] for g in groups for e in g['entries']))
            unknown = root / 'games/alice__quantum/game/.lake/packages/unknown'
            unknown.mkdir()
            (unknown / 'LICENSE').write_text('unknown')
            failed = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn('Lake package unknown: neither an entry', failed.stderr)
            unknown.joinpath('LICENSE').unlink()
            unknown.rmdir()
            (root / 'games/alice__quantum/game/lake-manifest.json').unlink()
            failed = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn('Missing game manifest', failed.stderr)

    def test_lake_package_without_license_files_fails(self):
        """a package without license texts is reported, whether it has an entry or not"""
        for name in ['GameServer', 'unknown']:
            with self.subTest(package=name), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                command = fixture(root)
                package = root / 'games/alice__quantum/game/.lake/packages' / name
                package.mkdir(exist_ok=True)
                (package / 'LICENSE').unlink(missing_ok=True)
                (package / 'README.md').write_text('no license here')
                failed = subprocess.run(command, capture_output=True, text=True)
                self.assertNotEqual(failed.returncode, 0)
                expected = ('Missing license texts for GameServer' if name == 'GameServer'
                            else 'Lake package unknown: neither an entry')
                self.assertIn(expected, failed.stderr)
                self.assertFalse((root / 'out/notices.txt').exists())

    def test_licenses_md_and_components(self):
        """As the APK's notices: LICENSES.md, then the texts; the credits by the groups of
        credits/components.json, with the attribution of the CC BY illustrations"""
        components = {c['id']: c for c in json.loads((ROOT / 'credits/components.json').read_text())['components']}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(fixture(root), check=True, capture_output=True)
            notices = (root / 'out/notices.txt').read_text()
            terms = (ROOT / 'LICENSES.md').read_text().strip()
            self.assertIn(terms, notices.split('License texts')[0])
            self.assertEqual(notices.count(terms), 1)  # not also as a license text of the app
            self.assertIn((ROOT / 'LICENSE').read_text().strip(), notices)
            robo = components['robo-images']
            self.assertIn(robo['attribution'], notices)
            groups = {g['id']: g['entries'] for g in json.loads((root / 'out/credits.json').read_text())['groups']}
            self.assertEqual(list(groups)[0], 'app')
            self.assertNotIn('games', groups)
            self.assertNotIn('android', groups)
            self.assertIn({k: robo[k] for k in ('name', 'url', 'license', 'authors')}, groups['gameEngine'])
            self.assertIn(components['gameserver']['name'], [e['name'] for e in groups['gameEngine']])
            self.assertIn(components['lean4game']['name'], [e['name'] for e in groups['gameEngine']])
            self.assertIn(components['gmp']['name'], [e['name'] for e in groups['engine']])
            self.assertNotIn('docs', groups)
            self.assertIn('This bundle has no offline documentation', notices)

    def test_nested_npm_versions_have_their_own_license(self):
        """two versions of a package: the nested one is read from its own directory"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            command = fixture(root)
            client = root / 'client'
            packages = {'node_modules/runtime': ('runtime', '7.0.0', 'MIT'),
                        'node_modules/user': ('user', '1.0.0', 'MIT'),
                        'node_modules/user/node_modules/runtime': ('runtime', '8.0.0', 'Apache-2.0')}
            lock = {'packages': {'': {}}}
            for path, (name, version, license) in packages.items():
                lock['packages'][path] = {'version': version, 'resolved': f'https://example.org/{name}-{version}.tgz',
                                          'integrity': 'sha512-x', 'license': license}
                d = client / path
                d.mkdir(parents=True)
                (d / 'package.json').write_text(json.dumps({'name': name, 'version': version,
                    'license': license, 'homepage': f'https://example.org/{name}/{version}'}))
                (d / 'LICENSE').write_text(f'{license} text of {name} {version}')
            (client / 'package-lock.json').write_text(json.dumps(lock))
            subprocess.run(command, check=True, capture_output=True)
            notices = (root / 'out/notices.txt').read_text()
            self.assertIn('For: runtime@7.0.0\n' + '-' * 78 + '\n\nMIT text of runtime 7.0.0', notices)
            self.assertIn('For: runtime@8.0.0\n' + '-' * 78 + '\n\nApache-2.0 text of runtime 8.0.0', notices)
            npm = {(e['name'], e['version']): e for g in json.loads((root / 'out/credits.json').read_text())['groups']
                   if g['id'] == 'npm' for e in g['entries']}
            self.assertEqual(npm[('runtime', '8.0.0')]['license'], 'Apache-2.0')
            self.assertEqual(npm[('runtime', '8.0.0')]['url'], 'https://example.org/runtime/8.0.0')
            self.assertEqual(npm[('runtime', '7.0.0')]['license'], 'MIT')

    def test_documentation(self):
        """A bundle with the offline documentation (web-with-docs): doc-gen4's and MathJax's
        notices and credits, as in the APK"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            command = fixture(root)
            docgen = root / 'docgen'
            (docgen / 'doc-gen4').mkdir(parents=True)
            (docgen / 'doc-gen4/LICENSE').write_text('doc-gen4 license text')
            package = root / 'mathjax/package'
            package.mkdir(parents=True)
            (package / 'LICENSE').write_text('MathJax license text')
            with tarfile.open(docgen / 'mathjax-3.2.2.tgz', 'w:gz') as t:
                t.add(package, arcname='package')
            subprocess.run(command + ['--docgen', str(docgen)], check=True, capture_output=True)
            notices = (root / 'out/notices.txt').read_text()
            self.assertIn('doc-gen4 license text', notices)
            self.assertIn('MathJax license text', notices)
            self.assertNotIn('This bundle has no offline documentation', notices)
            groups = {g['id']: g['entries'] for g in json.loads((root / 'out/credits.json').read_text())['groups']}
            self.assertEqual(['doc-gen4', 'MathJax'], [e['name'] for e in groups['docs']])
            self.assertEqual('3.2.2', groups['docs'][1]['version'])
            (docgen / 'mathjax-3.2.2.tgz').unlink()
            failed = subprocess.run(command + ['--docgen', str(docgen)], capture_output=True, text=True)
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn('mathjax-VERSION.tgz', failed.stderr)


if __name__ == '__main__':
    unittest.main()
