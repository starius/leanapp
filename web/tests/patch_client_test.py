"""The web client's texts: the About page's "engine" group in all ten languages."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
LANGUAGES = ['de', 'en', 'es', 'fr', 'it', 'ko', 'pt-BR', 'ru', 'uk', 'zh']


def translation_blocks():
    """{language: the lines zz-app-texts.patch adds to its translations file}"""
    blocks, language = {}, None
    for line in (ROOT / 'client/zz-app-texts.patch').read_text().splitlines():
        if line.startswith('+++ '):
            m = re.fullmatch(r'\+\+\+ b/client/src/translations/([\w-]+)\.ts', line)
            language = m and m[1]
        elif language and line.startswith('+') and not line.startswith('+++'):
            blocks.setdefault(language, []).append(line[1:])
    return blocks


class PatchClientTest(unittest.TestCase):
    def test_engine_group_is_the_webassembly_runtime_in_every_language(self):
        blocks = translation_blocks()
        self.assertEqual(sorted(blocks), sorted(LANGUAGES))
        with tempfile.TemporaryDirectory() as tmp:
            client = Path(tmp)
            src = client / 'client/src'
            for f in ['state/preferences-atoms.ts', 'Navigation/AppBar.tsx', 'state/location-atoms.ts',
                      'components/Link.tsx', 'Masks/Typewriter/CommandInput.tsx',
                      'Masks/Typewriter/TypewriterInput.tsx', 'pages/AboutPage.tsx']:
                (src / f).parent.mkdir(parents=True, exist_ok=True)
                (src / f).write_text('')
            (src / 'i18n.ts').write_text('export default i18n\n')
            (src / 'translations').mkdir()
            for language, lines in blocks.items():
                text = "export default {\n  privacy: {\n    network: 'x',\n    storage: 'y',\n  },\n"
                (src / f'translations/{language}.ts').write_text(text + '\n'.join(lines) + '\n}\n')
            subprocess.run([sys.executable, str(ROOT / 'web/patch-client.py'), str(client)], check=True)
            titles = {}
            for language in LANGUAGES:
                text = (src / f'translations/{language}.ts').read_text()
                engine = re.findall(r'\n      engine: (.*),\n', text)
                self.assertEqual(len(engine), 1, language)
                titles[language] = engine[0]
                self.assertIn('WebAssembly', engine[0])
                self.assertEqual(text.count('WebAssembly'), 1, language)  # no other group changed
            self.assertEqual(titles['en'], '"WebAssembly runtime and libraries"')
            self.assertEqual(len(set(titles.values())), len(LANGUAGES))


if __name__ == '__main__':
    unittest.main()
