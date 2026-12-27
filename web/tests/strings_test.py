"""The web runtime's own texts (web/runtime/strings.mjs) are Android's, in all ten languages."""
import json
import re
import subprocess
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KEYS = {'check_stopped': 'checkStopped', 'copied': 'copied', 'preparing_title': 'preparing'}


def android(lang):
    folder = 'values' if lang == 'en' else 'values-' + lang.replace('-', '-r')
    root = ET.parse(ROOT / 'android/app/src/main/res' / folder / 'strings.xml').getroot()
    # Android escapes an apostrophe as \\'
    return {KEYS[e.get('name')]: e.text.replace("\\'", "'") for e in root.iter('string') if e.get('name') in KEYS}


class StringsTest(unittest.TestCase):
    def test_same_as_android(self):
        module = (ROOT / 'web/runtime/strings.mjs').as_uri()
        out = subprocess.run(['node', '--input-type=module', '-e',
                              f'import {{ STRINGS }} from {json.dumps(module)}; console.log(JSON.stringify(STRINGS))'],
                             capture_output=True, text=True, check=True).stdout
        strings = json.loads(out)
        self.assertEqual(sorted(strings), sorted(['en', 'de', 'es', 'fr', 'it', 'ko', 'pt-BR', 'ru', 'uk', 'zh']))
        for lang, texts in strings.items():
            self.assertEqual(texts, android(lang), lang)


if __name__ == '__main__':
    unittest.main()
