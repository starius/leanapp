# Lean Offline 0.13.1: APK and desktop bundle

In a lesson of the Tutorial, the arrow to the previous lesson is left of
"Up" now. Ten mistakes on the way to the console and back are fixed,
which Codex found in one more look at everything new since 0.12.0:
`dfb8a93` and the commit after it describe them. The progress of the
games and the Tutorial was not affected. No game was changed. The source
is `c11ce28`; the JSON record lists its commits. For what 0.13 brought,
see [its record](release-0.13.0-2026-12-26.md).

Deliverables:

- Signed APK: `/home/user/leanapp/build/lean-offline-0.13.1.apk`
  (623,187,998 bytes), SHA-256
  `e5e7cd0d64ceaaa61e62dac462b5f594110817decb13b596c99c1e8c285e8546`.
- Desktop ZIP: `/home/user/leanapp/build/lean-offline-desktop-0.13.1.zip`
  (1,200,860,978 bytes), SHA-256
  `6e060cbc40b2babf59b390009a3ca1af77accad38127b2de4eb9128bf363f7aa`.
- Ready desktop directory: `/home/user/leanapp/build/lean-offline-desktop-0.13.1`.

Nix built the APK, the web bundle and their tests, including the Android
release unit tests. The certificate is the one of earlier releases:
`99ae6eb4ce37628d8eb8cf07ef1962bba41b5deb36da082d2a1297ede2ab2b31`.
Signature, alignment, package metadata, APK/web content parity and the
CRC of the ZIP (8,054 files) were checked.

Compared entry by entry with 0.13.0, 756 entries of the APK and 8,046
files of the ZIP have the same checksum. Changed, added and removed: 9,
1 and 1 in the APK, 7, 1 and 1 in the ZIP. The JSON record names them.

The code of the levels and of the Tutorial's programs, which native Lean
accepted for 0.13.0, has not changed. Chromium opened the packaged
bundle from its own server and from a plain server below a prefix; the
progress, navigation and Tutorial tests passed there. In a first run one
navigation test failed, as it pressed Back before the console's script
was loaded; the test waits for it now (`35fadbe`). The packaged browser
Lean accepted a level's finished proof in the console, and in two levels
of a game accepted right proofs and rejected a wrong one. With Lean,
too, a step edited in place went to the console and was edited again
afterwards.

The new browser tests for the way back, storage, the menu and the place
in the Tutorial fail on 0.13.0 and pass now. Codex checked the nine
fixes and found the tenth mistake; it has not seen that last fix, which
has a unit test. Astra 6.3 Ultra checked the new texts in ten languages.

No Android device or emulator was used, so Back, the console's screen
and the return from it were checked on Android only by compiling and
unit tests, and their pages in Chromium. That Android ends the app
behind the console was simulated there. No native speaker reviewed the
translations. Nothing was pushed or deployed. Hashes and results are in
the [JSON record](release-0.13.1-2026-12-26.json).
