# Lean Offline 0.13.0: APK and desktop bundle

Code of the Tutorial and the current state of a level open in the Lean
console with the code before them, and one click leads back. The console
starts anew each time and keeps past sessions with their times, which
are in the progress file too. Lessons have arrows to the previous and
next one. The list of games and the Tutorial keep their place. The
phone's Back goes one level up instead of closing the app. The design is
described in [IMPLEMENTATION.md](../IMPLEMENTATION.md), "Lessons and
levels in the console, past sessions, and Back". No game was changed.
The source is `98230b0`; the JSON record lists its commits.

Two older mistakes are fixed as well: the Inventory button in a lesson
opened an empty inventory with "undefined" in its search field, and the
browser hid the reason when a library could not be read.

Deliverables:

- Signed APK: `/home/user/leanapp/build/lean-offline-0.13.0.apk`
  (623,183,902 bytes), SHA-256
  `f20bba3105c6ded6e41ed4c9bc583858025aaa11ebb8da683e05ad619ce894f7`.
- Desktop ZIP: `/home/user/leanapp/build/lean-offline-desktop-0.13.0.zip`
  (1,200,859,418 bytes), SHA-256
  `8d1f988a73441f4cb2ad0a9b0939ed9a9eac22dbba41218001d6ac9b023bfd5f`.
- Ready desktop directory: `/home/user/leanapp/build/lean-offline-desktop-0.13.0`.

Nix built the APK, the web bundle and their tests, including the Android
release unit tests. The certificate is the one of earlier releases:
`99ae6eb4ce37628d8eb8cf07ef1962bba41b5deb36da082d2a1297ede2ab2b31`.
Signature, alignment, package metadata, APK/web content parity and the
CRC of the ZIP (8,054 files) were checked.

Compared entry by entry with 0.12.0, 731 entries of the APK and 8,018
files of the ZIP have the same checksum. Changed, added and removed: 11,
24 and 1 in the APK, 12, 24 and 1 in the ZIP. The JSON record names
them.

Native Lean accepted the console's code of all 1,772 levels and the 297
programs of the Tutorial during development. Chromium opened the
packaged bundle from its own server and from a plain server below a
prefix; the progress, navigation and Tutorial tests passed there. When
all ten suites ran at once, two progress tests exceeded a step's 10
seconds below the prefix; alone and in two groups all passed. The
packaged browser Lean accepted a level's finished proof in the console,
and in two levels of a game accepted right proofs and rejected a wrong
one.

In a private window the browser keeps its storage in memory. There,
Lean's libraries exceeded the storage quota in some runs when the
console was opened from a level, and Lean could not load the imports. In
a normal profile this did not happen.

Codex, with Astra 6.3 Ultra for the translations, reviewed the change.
Its seven findings, among them two ways to lose a console session, are
fixed; a second look found one fix incomplete, which was completed after
it.

No Android device or emulator was used, so Back, the console's screen
and the return from it were checked on Android only by compiling and
unit tests, and their pages in Chromium. No native speaker reviewed the
translations. Nothing was pushed or deployed. Hashes and results are in
the [JSON record](release-0.13.0-2026-12-26.json).
