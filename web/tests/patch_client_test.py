"""web/patch-client.py: the web client's texts, and failure when a target moved, instead of
silently skipping it."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / 'web/patch-client.py'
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


# each target exactly once, as in the patched lean4game client; the translations hold the texts
# that zz-app-texts.patch adds
FIXTURE = {
    'state/preferences-atoms.ts': "  layout: 'mobile',\n",
    'state/console.ts': "const SESSIONS_URL = '/console-sessions.js'\nconst LEVELS_URL = '/console-levels/'\n  window.location.assign('/console')\n",
    'LandingPage/LandingPage.tsx': "href={'/reading/index.html?lang=' + encodeURIComponent(language)}\n",
    'state/reader-progress.ts': "const READER_URL = '/reading/'\n",
    'ErrorPage/ErrorMessage.tsx': '<img src="/RoboSurprised.png" />\n',
    'state/location-atoms.ts': 'export const locationAtom = atomWithLocation()\n',
    'components/Link.tsx': '<a href={href} onClick={handleClick}>\n',
    'Masks/Typewriter/CommandInput.tsx': '  disabled,\n}: {\n  disabled: boolean\n}\n        value={value}\n        disabled={disabled}\n        disabled={disabled}\n',
    'Masks/Typewriter/TypewriterInput.tsx': 'const disabled = isFetching || loading || otherGoal\n      disabled={disabled}\n',
    'i18n.ts': 'export default i18n\n',
    'state/proof-atoms.ts': "window.addEventListener('pagehide', () => {\n  for (const id of startedInstances) {\n    navigator.sendBeacon(`/api/lean/instances/${id}/stop`)\n  }\n  startedInstances.clear()\n})\n",
    'pages/AboutPage.tsx': '<a href="/api/notices" />\n',
    'utils/fetch.ts': '/** The URL of the game data `path` of the game `gameId`, which is `g/owner/repo` */\nexport function gameDataUrl() {}\n',
    'components/WorldImage.tsx': "import { gameDataUrl } from '../utils/fetch'\n      src={gameDataUrl(gameId, image)}\n",
    'LandingPage/GameTile.tsx': "import { gamePath } from '../state/location-atoms'\n            src={`/api/data/${game}/${tile.image}`}\n",
    'components/Markdown.tsx': "import { closeFences } from '../utils/close-fences'\n            ? `/api/data/${game}/${url}`\n",
    **{f'translations/{language}.ts': 'export default {\n' + '\n'.join(lines) + '\n}\n'
       for language, lines in translation_blocks().items()},
}


class PatchClientTest(unittest.TestCase):
    def run_on(self, files, runs=1, options=()):
        """Runs the script `runs` times on `files`: the last result and the files after it"""
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / 'client/src'
            for name, text in files.items():
                (src / name).parent.mkdir(parents=True, exist_ok=True)
                (src / name).write_text(text)
            for _ in range(runs):
                result = subprocess.run([sys.executable, str(PATCH), tmp, *options], capture_output=True, text=True)
            return result, {name: (src / name).read_text() for name in files}

    def test_a_second_run_succeeds_and_changes_nothing(self):
        once, patched = self.run_on(FIXTURE)
        self.assertEqual(once.returncode, 0, once.stderr)
        twice, again = self.run_on(FIXTURE, runs=2)
        self.assertEqual(twice.returncode, 0, twice.stderr)
        self.assertEqual(again, patched)
        self.assertIn("layout: 'desktop'", patched['state/preferences-atoms.ts'])
        self.assertIn("new URL('reading/index.html', document.baseURI).href + '?lang='",
                      patched['LandingPage/LandingPage.tsx'])
        self.assertIn("const READER_URL = new URL('reading/', document.baseURI).href\n",
                      patched['state/reader-progress.ts'])
        self.assertIn('src="./RoboSurprised.png"', patched['ErrorPage/ErrorMessage.tsx'])
        self.assertIn('disabled={inputDisabled}\n        disabled={disabled}', patched['Masks/Typewriter/CommandInput.tsx'])
        self.assertNotIn('sendBeacon', patched['state/proof-atoms.ts'])
        self.assertIn('in your browser', patched['translations/en.ts'])
        # images from the page's own manifest
        self.assertIn('export function staticUrl(url: string)', patched['utils/fetch.ts'])
        self.assertIn('src={staticUrl(gameDataUrl(gameId, image))}', patched['components/WorldImage.tsx'])
        self.assertIn('src={staticUrl(`/api/data/${game}/${tile.image}`)}', patched['LandingPage/GameTile.tsx'])
        self.assertIn('? staticUrl(`/api/data/${game}/${url}`)', patched['components/Markdown.tsx'])
        for name in ('LandingPage/GameTile.tsx', 'components/Markdown.tsx'):
            self.assertIn("import { staticUrl } from '../utils/fetch'\n", patched[name])
        self.assertIn('"notices.txt?v=" + (document.documentElement.dataset.contentVersion', patched['pages/AboutPage.tsx'])

    def test_engine_group_is_the_webassembly_runtime_in_every_language(self):
        self.assertEqual(sorted(f.split('/')[1][:-3] for f in FIXTURE if f.startswith('translations/')), sorted(LANGUAGES))
        result, patched = self.run_on(FIXTURE)
        self.assertEqual(result.returncode, 0, result.stderr)
        titles = {}
        for language in LANGUAGES:
            text = patched[f'translations/{language}.ts']
            engine = re.findall(r'\n      engine: (.*),\n', text)
            self.assertEqual(len(engine), 1, language)
            titles[language] = engine[0]
            self.assertIn('WebAssembly', engine[0])
            self.assertEqual(text.count('WebAssembly'), 1, language)  # no other group changed
        self.assertEqual(titles['en'], '"WebAssembly runtime and libraries"')
        self.assertEqual(len(set(titles.values())), len(LANGUAGES))

    def test_the_iphone_keeps_the_phone_s_layout_and_texts(self):
        result, patched = self.run_on(FIXTURE, options=['--ios'])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(patched['state/preferences-atoms.ts'], FIXTURE['state/preferences-atoms.ts'])
        self.assertIn("new URL('reading/index.html', document.baseURI)", patched['LandingPage/LandingPage.tsx'])
        self.assertIn('on this device', patched['translations/en.ts'])
        for language in LANGUAGES:
            text = patched[f'translations/{language}.ts']
            self.assertNotIn('WebAssembly', text, language)
            # only the title of the APK's libraries, a group that the iPhone's credits do not have
            named = [line.strip() for line in text.split('\n') if re.search('Android|안드로이드', line)]
            self.assertEqual([line.split(':')[0] for line in named], ['android'], language)

    def test_missing_and_repeated_targets_fail(self):
        for text, matches in [("  layout: 'auto',\n", 0), ("  layout: 'mobile',\n  layout: 'mobile',\n", 2)]:
            result, _ = self.run_on({**FIXTURE, 'state/preferences-atoms.ts': text})
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(f'preferences-atoms.ts: {matches} matches instead of one', result.stderr)

    def test_a_result_beside_its_target_or_twice_fails(self):
        for text, message in [("  layout: 'desktop',\n  layout: 'mobile',\n", '1 results and 1 other matches'),
                              ("  layout: 'desktop',\n  layout: 'desktop',\n", '2 results and 0 other matches')]:
            result, _ = self.run_on({**FIXTURE, 'state/preferences-atoms.ts': text})
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('preferences-atoms.ts: ' + message, result.stderr)
        # a replacement that contains its target: the second run does not count the target in it
        twice, patched = self.run_on(FIXTURE, runs=2)
        self.assertEqual(twice.returncode, 0, twice.stderr)
        self.assertIn('  disabled,\n  inputDisabled = disabled,\n', patched['Masks/Typewriter/CommandInput.tsx'])
        command = patched['Masks/Typewriter/CommandInput.tsx'].replace('}: {', '  disabled,\n}: {')
        result, _ = self.run_on({**FIXTURE, 'Masks/Typewriter/CommandInput.tsx': command})
        self.assertIn('CommandInput.tsx: 1 results and 1 other matches', result.stderr)

    def test_a_repeated_privacy_text_fails(self):
        en = FIXTURE['translations/en.ts']
        network = re.search(r"\n    network:[^\n]*\n(?:      [^\n]*\n)?", en)[0]
        result, _ = self.run_on({**FIXTURE, 'translations/en.ts': en.replace(network, network + network[1:])})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('en: 2 privacy.network texts instead of one', result.stderr)


if __name__ == '__main__':
    unittest.main()
