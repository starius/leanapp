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


class PackageParityTests(unittest.TestCase):
    def compare(self, android, browser, *args, change=None):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            index = json.dumps({'games': [], 'bundles': []})
            (root / 'runtime.json').write_text(index)
            for name in browser:
                file = root / 'reading' / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text(name)
            with ZipFile(root / 'example.apk', 'w') as apk:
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
        older = self.compare(set(), set(), '--allow-no-reader')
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


if __name__ == '__main__':
    unittest.main()
