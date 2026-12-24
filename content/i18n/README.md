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

The Abstract Algebra Game, The Quantum Computing Game and Quantum Game have static
catalogs for the nine additional interface languages. The first versions were local NLLB-200
drafts (`JustFrederik/nllb-200-distilled-600M-ct2-int8`, revision
`302d78f00e6fdb50a1064059df7c392b735e9d05`). In 0.9.2 Claude translated them anew from the
English in context, with a glossary per language and the client's interface words, and
Astra 6.3 Ultra reviewed every catalog; its corrections are applied. Native-speaker review
remains useful. The headers record this scope; the credits identify the actual
translator and technical reviewer, without assigning review to the user.

`tools/translate_catalog.py` prepares resumable drafts using a separately supplied
CTranslate2 model; `tools/prepare_game_translations.py` assembles and checks the
built templates, with display titles from `tools/translation_terms.json`. These
are development tools. Model weights and translation libraries are not included
in the APK or browser bundle, and normal Nix builds only consume the committed
static catalogs. No translation service is contacted at runtime.

In 0.7.1 an independent Astra 6.3 Ultra review found semantic errors missed by
structural checks. Selected titles, definitions and instructions are corrected in
`tools/translation_terms.json`; mathematical products use Russian «произведение»
and Ukrainian «добуток». The three courses' translations remain drafts.
Entries with introduced replacement glyphs or missing protected Lean identifiers
use the client's English fallback (an empty PO value is omitted from Game.json).
Coverage reports count those fallbacks separately. All other prose still needs
subject-aware native-speaker review; passing a structure check does not certify it.

## HHU and Freiburg additions

Real Analysis, The Game and the Freiburg Probability Game use the same static
catalog format for de, es, fr, it, ko, pt-BR, ru, uk and zh. Their pinned
English texts come from GameServer. The Verbose edition of Reintroduction to
Proofs has its own catalogs, including the controlled-English Lean commands
used in its proofs.

The first versions, in 0.10.0, were drafts of the local CTranslate2 model
`JustFrederik/nllb-200-distilled-600M-ct2-int8` at
`302d78f00e6fdb50a1064059df7c392b735e9d05` with selected corrections. Many
sentences were wrong or meaningless. Claude then translated the Probability
Game anew into all nine languages and Real Analysis into seven, from the
English in context and with a glossary. In Russian and Ukrainian Real
Analysis, and in the texts that the Verbose edition does not share with
Reintroduction to Proofs, it compared each entry with the English, rewrote
the faulty ones and kept the others. The review is recorded in
`research/translation-review-2026-12-24.md`.

Russian and Ukrainian use «произведение» and «добуток» for mathematical
products. The runtime keeps proof commands and interpolated variables separate
from the translated text. Automated checks compare protected spans, markup,
tables and links. They cannot show that a sentence has the right meaning, and
no native speaker has certified the catalogs.
