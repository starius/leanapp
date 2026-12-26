"""Reader presence and byte equality in the APK and static bundle."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

CHECK = Path(__file__).with_name('check_package_parity.py')
ASSETS = {'index.html', 'app.js', 'notebook.js', 'style.css', 'course.json', 'Examples.lean',
          'fonts/DejaVuSansMono.ttf', 'fonts/reader-ko.woff2', 'fonts/reader-zh.woff2'}


CONSOLE = {'console-sessions.js'}


class PackageParityTests(unittest.TestCase):
    def compare(self, android, browser, *args, change=None, console=CONSOLE, android_console=None):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            index = json.dumps({'games': [], 'bundles': []})
            (root / 'runtime.json').write_text(index)
            for name in browser:
                file = root / 'reading' / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text(name)
            for name in console:
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_text(name)
            with ZipFile(root / 'example.apk', 'w') as apk:
                for name in console if android_console is None else android_console:
                    apk.writestr('assets/client/' + name, 'changed' if name == change else name)
                apk.writestr('assets/content/index.json', index)
                for name in android:
                    apk.writestr('assets/client/reading/' + name, 'changed' if name == change else name)
            return subprocess.run([sys.executable, str(CHECK), str(root / 'example.apk'), str(root), *args],
                                  text=True, capture_output=True)

    def test_current_releases_require_reader_even_if_both_omit_it(self):
        for names in (set(), ASSETS - {'course.json'}, ASSETS - {'fonts/reader-ko.woff2'}):
            with self.subTest(names=names):
                result = self.compare(names, names)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('Missing reader assets', result.stderr)
        older = self.compare(set(), set(), '--allow-no-reader', console=set())
        self.assertEqual(older.returncode, 0, older.stderr)

    def test_legacy_flag_does_not_allow_a_one_sided_or_partial_reader(self):
        for apk, web in ((ASSETS, set()), (set(), ASSETS), ({'index.html'}, {'index.html'})):
            with self.subTest(apk=apk, web=web):
                self.assertNotEqual(self.compare(apk, web, '--allow-no-reader').returncode, 0)

    def test_checks_bytes_including_additional_files(self):
        names = ASSETS | {'fonts/NOTO-OFL.txt'}
        good = self.compare(names, names)
        self.assertEqual(good.returncode, 0, good.stderr)
        self.assertIn(f'{len(names)} shared reader assets', good.stdout)
        for name in ('course.json', 'fonts/NOTO-OFL.txt'):
            with self.subTest(name=name):
                changed = self.compare(names, names, change=name)
                self.assertNotEqual(changed.returncode, 0)
                self.assertIn('Reader differs: ' + name, changed.stderr)

    def test_the_console_has_the_same_code_of_the_levels(self):
        levels = CONSOLE | {'console-levels/a/b.json'}
        good = self.compare(ASSETS, ASSETS, console=levels)
        self.assertEqual(good.returncode, 0, good.stderr)
        self.assertIn('2 assets for the console', good.stdout)
        for text, options in (('Missing console assets', {'console': set()}),
                              ('Console asset list differs', {'console': levels, 'android_console': CONSOLE}),
                              ('Console asset differs: console-levels/a/b.json',
                               {'console': levels, 'change': 'console-levels/a/b.json'})):
            with self.subTest(text=text):
                bad = self.compare(ASSETS, ASSETS, **options)
                self.assertNotEqual(bad.returncode, 0)
                self.assertIn(text, bad.stderr)


if __name__ == '__main__':
    unittest.main()
