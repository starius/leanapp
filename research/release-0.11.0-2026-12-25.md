# Lean Offline 0.11.0: APK and desktop bundle

Commit `26707e3` extends Lean Reader from 48 to 109 lessons in five
worlds; `15ed28e` sets 0.11.0/code 26. The course, its sources and its
reviews are described in
[the course note](lean-reading-worlds-2026-12-25.md). No game was
changed.

Deliverables:

- Signed APK: `/home/user/leanapp/build/lean-offline-0.11.0.apk`
  (623,078,971 bytes), SHA-256
  `a1c92bb15a2b70302f1835f5d616b3d61870de81f81705a1b845280acf76e090`.
- Desktop ZIP: `/home/user/leanapp/build/lean-offline-desktop-0.11.0.zip`
  (1,200,762,842 bytes), SHA-256
  `3fca7392251ebb0b86da8f426c2a4e511cfeec57b2d3963e70597cf68b565916`.
- Ready desktop directory: `/home/user/leanapp/build/lean-offline-desktop-0.11.0`.

Nix built the APK, the web bundle and their tests, including the Android
release unit tests. The certificate is the one of earlier releases:
`99ae6eb4ce37628d8eb8cf07ef1962bba41b5deb36da082d2a1297ede2ab2b31`.
Signature, alignment, package metadata, APK/web content parity and the
CRC of the ZIP (8,030 files) were checked.

The build machine had lost its Nix store, so the engines and games were
compiled again. Compared entry by entry with 0.10.2, 733 entries of
the APK and 8,023 files of the ZIP have the same checksum. Only six
reader files, the version data and the README of the bundle differ, and
no file was added or removed.

The packaged reader equals the preview that was tested before. Chromium
opened it from the bundled server and from a plain server below a
prefix. The catalog link, notebook backup, copying, the simulated Android
bridge, Chinese and Korean glyphs, sample lessons and a width of 360
pixels passed, the last two in all ten languages. Every lesson and
question passed in English and Russian on the preview. Browser Lean
accepted right proofs and rejected a wrong one in two levels of a game.

No Android device or emulator was used, and no native speaker reviewed
the translations. Nothing was pushed or deployed. Hashes and results are
in the [JSON record](release-0.11.0-2026-12-25.json).
