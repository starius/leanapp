#!/usr/bin/env python3
"""Self-test of the app's translation layer on small made-up games: the catalog format
(content/i18n_po.py), the checks of a translation (tools/i18n_tool.py), the finalize step
(content/finalize_content.py) and the credits of an npm package (credits/make_credits.py).

  python3 tools/i18n_test.py
"""
import argparse, contextlib, io, json, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "content"))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "credits"))
import i18n_po  # noqa: E402
import i18n_tool  # noqa: E402
import make_credits  # noqa: E402

POT = r'''msgid ""
msgstr "Project-Id-Version: Game v4.36.0\n"
"Content-Type: text/plain; charset=UTF-8"

#: Game.lean:10
msgid "Hello World"
msgstr ""

#. §0: `rfl`
#. §1: `a + 0 = a`
#: Game/Levels/L1.lean:5
msgid "Use §0 to prove §1.\n"
"Then \"go on\"."
msgstr ""

#. §0: `h`
#: Game/Levels/L1.lean:9
msgid "Now «{h}» is a hypothesis: try §0."
msgstr ""

#: Game.lean:20
msgid "*Version 1*\n"
"\n"
"## Progress saving\n"
"\n"
"The game stores your progress in your browser.\n"
"\n"
"## Credits\n"
"\n"
"* **Author:** A. Person"
msgstr ""
'''


def po(lang, rev, texts):
    """A catalog of POT with the translations `texts` (msgid → msgstr)"""
    header, entries = i18n_po.parse(POT)
    for e in entries:
        e.msgstr = texts.get(e.msgid, "")
    return i18n_po.format_po(header + f"\nLanguage: {lang}\nX-Game-Revision: {rev}", entries)


class Catalogs(unittest.TestCase):
    def test_round_trip(self):
        header, entries = i18n_po.parse(POT)
        self.assertEqual(i18n_po.format_po(header, entries), POT.rstrip("\n") + "\n")
        self.assertEqual(entries[1].msgid, 'Use §0 to prove §1.\nThen "go on".')
        self.assertEqual(entries[1].blocks(), ["`rfl`", "`a + 0 = a`"])

    def test_to_json_drops_empty_unless_lean_empty(self):
        _, entries = i18n_po.parse(POT)
        entries[0].msgstr = "Hallo Welt"
        entries[2].flags.append("lean-empty")
        self.assertEqual(i18n_po.to_json(entries), {"Hello World": "Hallo Welt", entries[2].msgid: ""})

    def test_lookup_keys_as_the_client(self):
        key, blocks = i18n_po.extract_code_blocks("Use `rfl` to prove $a \\le b$.")
        self.assertEqual((key, blocks), ("Use §0 to prove §1.", ["`rfl`", "$a \\le b$"]))
        self.assertEqual(i18n_po.lookup_keys("a `\\x`")[0], "a §0")


class Checks(unittest.TestCase):
    def entry(self, n):
        return i18n_po.parse(POT)[1][n]

    def test_good_translation(self):
        self.assertEqual(i18n_tool.check_entry(self.entry(1), 'Usa §0 para probar §1.\nLuego "sigue".'), ([], []))

    def test_teaching_table_keeps_its_structure_and_numeric_data(self):
        source = '| Sent | Weight | Byte |\n|---|---|---|\n| First | 1 | 244 |\n| Second | 256 | 1 |'
        translated = '| Enviado | Peso | Byte |\n|---|---|---|\n| Primero | 1 | 244 |\n| Segundo | 256 | 1 |'
        entry = i18n_po.Entry(source)
        self.assertEqual(i18n_tool.check_entry(entry, translated), ([], []))
        self.assertIn('integer data in table cells differ',
                      i18n_tool.check_entry(entry, translated.replace('244', '245'))[0])
        self.assertIn('table rows or columns differ',
                      i18n_tool.check_entry(entry, translated.replace('| 256 | 1 |', '| 256 |'))[0])
        self.assertIn('table rows or columns differ',
                      i18n_tool.check_entry(entry, translated.replace('|---|---|---|', ''))[0])

    def test_teaching_table_handles_escaped_pipes_and_hex_values(self):
        source = '| Case | Data |\n|---|---|\n| a \\| b | 0xF4 |'
        translated = '| Caso | Datos |\n|---|---|\n| a \\| b | 0xF4 |'
        # lean-i18n doubles prose backslashes in the source template.
        entry = i18n_po.Entry(source.replace('\\', '\\\\'))
        errors, _ = i18n_tool.check_entry(entry, translated)
        self.assertEqual(errors, [])

    def test_errors(self):
        e = self.entry(1)
        self.assertIn("placeholders §n differ", i18n_tool.check_entry(e, "Usa §0.\nLuego.")[0])
        self.assertIn("code or math blocks differ after the placeholders are put back",
                      i18n_tool.check_entry(e, "Usa `simp` y §0 para §1.\nLuego.")[0])
        h = self.entry(2)
        self.assertIn("interpolations («{h}», {x}) differ", i18n_tool.check_entry(h, "Ahora h es una hipótesis: §0.")[0])

    def test_backslashes(self):
        # the game's text is «Say \"go\".\⏎Then.»; the template doubles its backslashes
        e = i18n_po.parse(r'''msgid ""
msgstr ""

#: G.lean:1
msgid "Say \\\\\"go\\\\\".\\\\\n"
"Then."
msgstr ""
''')[1][0]
        self.assertEqual(e.msgid, 'Say \\\\"go\\\\".\\\\\nThen.')
        self.assertEqual(i18n_tool.check_entry(e, 'Di \\"ve\\".\\\nLuego.'), ([], []))
        self.assertEqual(i18n_tool.check_entry(e, 'Di «ve».\\\nLuego.'), ([], []))
        self.assertIn("more backslashes outside code than the game's text has (the template doubles them)",
                      i18n_tool.check_entry(e, 'Di \\\\"ve\\\\".\\\\\nLuego.')[0])
        self.assertIn("fewer hard line breaks (a backslash at a line's end) than the English",
                      i18n_tool.check_entry(e, 'Di «ve».\nLuego.')[1])
        # more hard line breaks than the English (a poem) are fine
        self.assertEqual(i18n_tool.check_entry(e, 'Di «ve».\\\nLuego,\\\nya.'), ([], []))

    def test_warnings(self):
        self.assertIn("same as the English", i18n_tool.check_entry(self.entry(3), self.entry(3).msgid)[1])
        self.assertIn("number of paragraphs differs", i18n_tool.check_entry(self.entry(3), "Uno.\n\nDos.")[1])

    def test_machine_translation_damage(self):
        e = i18n_po.Entry("The state pairKet uses alice_phase; H ⊗ H acts on §0.", extracted=["§0: `q`"])
        self.assertEqual(i18n_tool.check_entry(e, "El estado pairKet usa alice_phase; H ⊗ H actúa sobre §0."), ([], []))
        self.assertIn("a replacement glyph (⁇ or �) the English does not have",
                      i18n_tool.check_entry(e, "El estado pairKet usa alice_phase; H ⁇ H actúa sobre §0.")[0])
        warnings = i18n_tool.check_entry(e, "El estado par usa alic_phase; H x H actúa sobre §0.")[1]
        self.assertIn("names from the code differ: alic_phase, alice_phase, pairKet", warnings)
        self.assertIn("notation outside the code blocks differs: ⊗", warnings)
        # a name the English does not have, or one more time, is as wrong as a lost one
        self.assertIn("names from the code differ: pairKet",
                      i18n_tool.check_entry(e, "pairKet: el estado pairKet usa alice_phase; H ⊗ H actúa sobre §0.")[1])
        # a link destination is not prose
        link = i18n_po.Entry("See [the docs](https://example.org/some_page).")
        self.assertEqual(i18n_tool.check_entry(link, "Ver [la documentación](https://example.org/some_page)."), ([], []))

    def test_complete(self):
        with tempfile.TemporaryDirectory() as d:
            tpl, po = Path(d, "Game.pot"), Path(d, "Game.po")
            entries = [i18n_po.Entry("One.", refs=["G.lean:1"]), i18n_po.Entry("Two.", refs=["G.lean:2"]),
                       i18n_po.Entry("Three.", refs=["G.lean:3"])]
            tpl.write_text(i18n_po.format_po("X-Game-Revision: 1", entries), encoding="utf-8")
            # "Two." only blank, "Three." not in the catalog at all
            entries = [i18n_po.Entry("One.", "Uno.", refs=["G.lean:1"]), i18n_po.Entry("Two.", " \n", refs=["G.lean:2"])]
            po.write_text(i18n_po.format_po("Language: es\nX-Game-Revision: 1", entries), encoding="utf-8")
            args = lambda complete: argparse.Namespace(template=str(tpl), po=str(po), baseline=None, complete=complete)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(i18n_tool.check(args(False)), 0)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(i18n_tool.check(args(True)), 1)
            self.assertIn("without translation: 'Two.'", out.getvalue())
            self.assertIn("without translation: 'Three.'", out.getvalue())

    def test_build_is_no_machine_draft(self):
        # prepare_game_translations.py overwrites only catalogs with its X-Machine-Translation mark:
        # a catalog built from another catalog's header must not inherit it
        with tempfile.TemporaryDirectory() as d:
            tpl, old, tr, out = (Path(d, n) for n in ("Game.pot", "old.po", "tr.json", "Game.po"))
            tpl.write_text(i18n_po.format_po("X-Game-Revision: 1", [i18n_po.Entry("One.", refs=["G.lean:1"])]))
            old.write_text(i18n_po.format_po("Language: es\nX-Machine-Translation: model@1\nX-Review-Scope: x", []))
            tr.write_text('{"0": "Uno."}')
            args = argparse.Namespace(template=str(tpl), translations=str(tr), out=str(out), lang="es",
                                      revision="2", header_from=str(old), translator="Claude")
            with contextlib.redirect_stdout(io.StringIO()):
                i18n_tool.build(args)
            fields = i18n_po.header_fields(i18n_po.parse(out.read_text())[0])
            self.assertNotIn("X-Machine-Translation", fields)
            self.assertEqual((fields["Last-Translator"], fields["X-Game-Revision"]), ("Claude", "2"))


class Finalize(unittest.TestCase):
    REV = "0" * 40

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        self.content, self.i18n, self.games = t / "content", t / "i18n", t / "games.json"
        gid = "owner/game"
        (self.content / "templates" / gid).mkdir(parents=True)
        (self.content / "templates" / gid / "Game.pot").write_text(POT)
        self.game = self.content / "tree" / "games" / gid
        (self.game / ".lake" / "gamedata").mkdir(parents=True)
        (self.game / ".lake" / "gamedata" / "game.json").write_text(json.dumps({"tile": {"languages": ["en", "de"]}}))
        (self.game / ".lake" / "gamedata" / "level.olean").write_bytes(b"\0olean")
        (self.game / ".i18n" / "de").mkdir(parents=True)
        (self.game / ".i18n" / "config.json").write_text('{"sourceLang": "en"}')
        _, entries = i18n_po.parse(POT)
        self.info = entries[3].msgid
        (self.game / ".i18n" / "de" / "Game.json").write_text(json.dumps({
            "Hello World": "Hallo Welt",
            self.info: "*Version 1*\n\n## Fortschritt\n\nIm Browser.\n\n## Credits\n\n* **Autor:** A. Person"}))
        self.cfg = {"games": [{"owner": "Owner", "repo": "Game", "commit": self.REV,
                               "credits": {"translations": {"es": {"app": {"reviewer": "R"}}}}}]}
        self.games.write_text(json.dumps(self.cfg))
        (self.i18n / "Owner" / "Game" / "es").mkdir(parents=True)
        self.catalog = self.i18n / "Owner" / "Game" / "es" / "Game.po"
        self.catalog.write_text(po("es", self.REV, {"Hello World": "Hola Mundo", self.info:
                                "*Versión 1*\n\n## Guardado\n\nEn el navegador.\n\n## Créditos\n\n* **Autor:** A. Person"}))
        self.overrides = self.i18n / "Owner" / "Game" / "app-overrides.json"
        self.overrides.write_text(json.dumps({"Game.lean:20": {
            "en": [["## Progress saving\n\nThe game stores your progress in your browser.\n\n", ""]],
            "de": [["## Fortschritt\n\nIm Browser.\n\n", ""]],
            "es": [["## Guardado\n\nEn el navegador.\n\n", ""]]}}))

    def tearDown(self):
        self.tmp.cleanup()

    def run_finalize(self, *extra):
        r = subprocess.run([sys.executable, str(ROOT / "content" / "finalize_content.py"), str(self.content),
                            "--i18n", str(self.i18n), "--games", str(self.games), *extra], capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr

    def texts(self, lang):
        return json.loads((self.game / ".i18n" / lang / "Game.json").read_text())

    def test_shared_cover_is_copied_without_changing_lean_content(self):
        covers = Path(self.tmp.name) / 'covers'
        covers.mkdir()
        image = b'\x89PNG\r\n\x1a\nexample'
        (covers / 'cover.png').write_bytes(image)
        self.cfg['games'][0]['cover_image'] = 'cover.png'
        self.games.write_text(json.dumps(self.cfg))
        before = (self.game / '.lake/gamedata/level.olean').read_bytes()
        rc, output = self.run_finalize('--covers', str(covers))
        self.assertEqual(rc, 0, output)
        data = json.loads((self.game / '.lake/gamedata/game.json').read_text())
        self.assertEqual(data['tile']['image'], 'images/lean-offline-cover.png')
        self.assertEqual((self.game / '.lake/gamedata/images/lean-offline-cover.png').read_bytes(), image)
        self.assertEqual((self.game / '.lake/gamedata/level.olean').read_bytes(), before)

    def install_cover(self, data):
        """the game's own cover images/cover.png, with game.json `data`, replaced by the app's"""
        covers = Path(self.tmp.name) / 'covers'
        covers.mkdir()
        (covers / 'cover.png').write_bytes(b'\x89PNG\r\n\x1a\napp')
        images = self.game / '.lake/gamedata/images'
        images.mkdir()
        (images / 'cover.png').write_bytes(b'\x89PNG\r\n\x1a\nupstream')
        (images / 'world.png').write_bytes(b'\x89PNG\r\n\x1a\nworld')
        (self.game / '.lake/gamedata/game.json').write_text(json.dumps(data))
        self.cfg['games'][0]['cover_image'] = 'cover.png'
        self.games.write_text(json.dumps(self.cfg))
        return self.run_finalize('--covers', str(covers))

    def test_replaced_cover_is_removed_when_nothing_else_names_it(self):
        rc, output = self.install_cover({'tile': {'languages': ['en', 'de'], 'image': 'images/cover.png'},
                                         'worlds': {'nodes': {'W': {'image': 'images/world.png'}}}})
        self.assertEqual(rc, 0, output)
        images = self.game / '.lake/gamedata/images'
        self.assertFalse((images / 'cover.png').exists())
        self.assertTrue((images / 'world.png').exists())
        self.assertTrue((images / 'lean-offline-cover.png').exists())
        self.assertIn('images/cover.png, now unused, removed', output)

    def test_replaced_cover_named_elsewhere_is_kept(self):
        for where in ['world', 'translation']:
            with self.subTest(where=where):
                self.tearDown()
                self.setUp()
                world = 'images/cover.png' if where == 'world' else 'images/world.png'
                if where == 'translation':
                    texts = json.loads((self.game / '.i18n/de/Game.json').read_text())
                    texts['Hello World'] = 'Hallo ![Robo](images/cover.png) Welt'
                    (self.game / '.i18n/de/Game.json').write_text(json.dumps(texts))
                rc, output = self.install_cover({'tile': {'languages': ['en', 'de'], 'image': 'images/cover.png'},
                                                 'worlds': {'nodes': {'W': {'image': world}}}})
                self.assertEqual(rc, 0, output)
                self.assertTrue((self.game / '.lake/gamedata/images/cover.png').exists())
                self.assertIn('still referenced, kept', output)

    def test_cover_image_and_cover_crop_are_rejected_together(self):
        self.cfg['games'][0]['cover_image'] = 'cover.png'
        self.cfg['games'][0]['cover_crop'] = '0 0 10 10'
        self.games.write_text(json.dumps(self.cfg))
        rc, output = self.run_finalize()
        self.assertNotEqual(rc, 0)
        self.assertIn('both cover_image and cover_crop', output)

    def test_cover_cannot_escape_asset_directory(self):
        self.cfg['games'][0]['cover_image'] = '../private.png'
        self.games.write_text(json.dumps(self.cfg))
        rc, output = self.run_finalize()
        self.assertNotEqual(rc, 0)
        self.assertIn('within --covers', output)

    def test_catalog_and_overrides(self):
        olean = (self.game / ".lake" / "gamedata" / "level.olean").read_bytes()
        rc, out = self.run_finalize()
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.texts("es")["Hello World"], "Hola Mundo")
        self.assertEqual(self.texts("es")[self.info], "*Versión 1*\n\n## Créditos\n\n* **Autor:** A. Person")
        self.assertEqual(self.texts("de")[self.info], "*Version 1*\n\n## Credits\n\n* **Autor:** A. Person")
        self.assertEqual(self.texts("en"), {self.info: "*Version 1*\n\n## Credits\n\n* **Author:** A. Person"})
        gd = json.loads((self.game / ".lake" / "gamedata" / "game.json").read_text())
        self.assertEqual(gd["tile"]["languages"], ["en", "de", "es"])
        self.assertEqual((self.game / ".lake" / "gamedata" / "level.olean").read_bytes(), olean)

    def test_wrong_revision(self):
        self.catalog.write_text(po("es", "1" * 40, {"Hello World": "Hola Mundo"}))
        rc, out = self.run_finalize()
        self.assertNotEqual(rc, 0)
        self.assertIn("is not the pinned commit", out)

    def test_unknown_msgid(self):
        self.catalog.write_text(self.catalog.read_text() + '\nmsgid "Not in the game"\nmsgstr "No"\n')
        rc, out = self.run_finalize()
        self.assertIn("not in the game's template", out)

    def test_override_must_cover_every_translation(self):
        ov = json.loads(self.overrides.read_text())
        del ov["Game.lean:20"]["de"]
        self.overrides.write_text(json.dumps(ov))
        rc, out = self.run_finalize()
        self.assertIn("no replacement for ['de']", out)

    def test_override_text_must_be_there(self):
        ov = json.loads(self.overrides.read_text())
        ov["Game.lean:20"]["de"] = [["## Speichern\n\n", ""]]
        self.overrides.write_text(json.dumps(ov))
        rc, out = self.run_finalize()
        self.assertIn("found 0 times", out)

    def test_app_translation_needs_its_credit(self):
        self.cfg["games"][0]["credits"] = {}
        self.games.write_text(json.dumps(self.cfg))
        rc, out = self.run_finalize()
        self.assertIn("credits the app's translation for []", out)


class NpmCredits(unittest.TestCase):
    def test_package_json(self):
        e = make_credits.npm_entry("a", "1.0.0", {"license": "MIT", "author": "Ann <ann@example.org> (https://x)",
                                                  "repository": {"url": "git+https://github.com/o/a.git"}})
        self.assertEqual(e, {"name": "a", "version": "1.0.0", "license": "MIT", "authors": "Ann",
                             "url": "https://github.com/o/a"})
        self.assertEqual(make_credits.npm_entry("b", "2", {"repository": "o/b"})["url"], "https://github.com/o/b")
        e = make_credits.npm_entry("@s/c", "3", {"licenses": [{"type": "BSD"}], "contributors": [{"name": "C"}]})
        self.assertEqual((e["license"], e["authors"], e["url"]), ("BSD", "C", "https://www.npmjs.com/package/@s/c"))
        self.assertEqual(make_credits.npm_entry("d", "4", {})["authors"], "the d contributors")


if __name__ == "__main__":
    unittest.main()
