# The app's translations of the games

`OWNER/REPO/LANG/Game.po` is a translation of a game into LANG, a whole catalog as the game's own
`.i18n/LANG/Game.po` would be, made for the commit pinned in `content/games.json` (header
`X-Game-Revision`). Each one is credited in the game's `credits.translations.LANG.app` in
`content/games.json`, with who reviewed it; the app shows the credit on the game's page.
`content/finalize_content.py` applies the catalogs to the packed games and adds LANG to the
languages a game offers; `tools/i18n_tool.py` makes the work lists, assembles a catalog and
checks it; `tools/i18n_test.py` tests these tools.

Where a game had a translation into LANG, the catalog starts from it: its entries that still
match the game's English are kept as they are, and the others are updated from them. Then the
credit has `"gaps": true` (`credits.translations.LANG.app`), and the app credits its machine
translation for the missing texts only, next to the game's translators. The catalogs are meant
to be offered to the games, one pull request per game and language.

`OWNER/REPO/app-overrides.json` changes passages of a game's texts that are wrong in the app,
such as a section of Game Info about saving the progress in the browser (the app's own section
about it follows the game's info). It maps a source reference of the game's template (`#:`,
e.g. `Game.lean:52`) to replacements by language: `{"Game.lean:52": {"en": [[OLD, NEW]], "de":
[[OLD, NEW]], ...}}`. Each OLD must occur once in that language's text, and every language
with a translation of the entry must be listed, as well as `en`, so that no language keeps the
website's text. The catalogs stay as the game's own would be; the overrides are the app's.
