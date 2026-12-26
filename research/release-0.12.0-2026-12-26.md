# Lean Offline 0.12.0: APK and desktop bundle

`0f97e9b` names the reading course "Tutorial" («Обучение» in Russian).
`a0d5b5f` puts its progress into the app's one progress file and adds
"Merge with my existing progress", on by default, to Import progress.
`df2143a` keeps an open note in step with a merge. `16e7672` sets
0.12.0/code 27. The design is described in
[IMPLEMENTATION.md](../IMPLEMENTATION.md), "The reading course and
merging". No game was changed.

Deliverables:

- Signed APK: `/home/user/leanapp/build/lean-offline-0.12.0.apk`
  (623,079,050 bytes), SHA-256
  `b9e868aae29370e676d2b0a27c20381cef062951700f0ead9890b8f0ebe3d5d8`.
- Desktop ZIP: `/home/user/leanapp/build/lean-offline-desktop-0.12.0.zip`
  (1,200,765,838 bytes), SHA-256
  `0fb4ec72a3ca7c48d323bacf290eaac3afa1cb3a0cd91f0c19c97c43b34e7cb9`.
- Ready desktop directory: `/home/user/leanapp/build/lean-offline-desktop-0.12.0`.

Nix built the APK, the web bundle and their tests, including the Android
release unit tests. The certificate is the one of earlier releases:
`99ae6eb4ce37628d8eb8cf07ef1962bba41b5deb36da082d2a1297ede2ab2b31`.
Signature, alignment, package metadata, APK/web content parity and the
CRC of the ZIP (8,031 files) were checked.

Compared entry by entry with 0.11.0, 733 entries of the APK and 8,023
files of the ZIP have the same checksum. The client's script, five
reader files (one of them new), the version data and the bundle's README
differ.

Chromium opened the packaged bundle from its own server and from a plain
server below a prefix. `web/tests/browser-progress.mjs` passed on both:
one file for the course and the games, merging and replacing, importing
a file twice, files of earlier versions and of the website, damaged
files, full storage, a course page open in another tab, the texts in ten
languages, and Android's save and pick results with a simulated bridge.
The reader's own checks passed as for 0.11.0. Browser Lean accepted
right proofs and rejected a wrong one in two levels of a game.

Codex, with Astra 6.3 Ultra for the translations, reviewed the change.
It found six ways in which progress could still have been lost or left
out of a file; all are fixed and have tests. Between two tabs that run
in separate browser processes, a race of milliseconds remains.

No Android device or emulator was used: `tools/progress_files_test.py`
has a new scenario, `merge`, which has not been run. No native speaker
reviewed the translations. Nothing was pushed or deployed. Hashes and
results are in the [JSON record](release-0.12.0-2026-12-26.json).
