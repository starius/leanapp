"""Offline coverage check, with no font library needed by the ordinary build."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import subset_fonts


class FontTests(unittest.TestCase):
    def test_bundled_fallback_covers_reader_text(self):
        coverage = json.loads((ROOT / 'coverage.json').read_text())
        style = (ROOT / 'ui/style.css').read_text()
        for lang in subset_fonts.FACES:
            with self.subTest(lang=lang):
                name = f'reader-{lang}.woff2'
                data = (ROOT / 'ui/fonts' / name).read_bytes()
                self.assertEqual(data[:4], b'wOF2')
                entry = coverage[lang]
                self.assertEqual(sha256(data).hexdigest(), entry['sha256'])
                covered = set(map(ord, entry['characters']))
                missing = subset_fonts.characters(ROOT, lang) - covered
                self.assertFalse(missing, f'Regenerate the fonts for {lang} to include {missing}')
                self.assertIn('fonts/' + name, style)
