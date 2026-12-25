# Lean Offline 0.10.2: APK and desktop bundle

Source commits `9fa2ad8` and `c71f0bd` correct French and Korean wording
and move the two Probability inventory explanations into the English
source and nine translation catalogs. Version commit `77e0d6c` sets
0.10.2/code 25. No Lean statements, reference proofs or hints were edited.

Deliverables:

- Signed APK: `/home/user/leanapp/build/lean-offline-0.10.2.apk`
  (622,439,995 bytes), SHA-256
  `ced8c71d13f5576708aaf2b55e81dafa711616ccc9b6181c0f21629e0187bdf8`.
- Desktop ZIP: `/home/user/leanapp/build/lean-offline-desktop-0.10.2.zip`
  (1,200,123,479 bytes), SHA-256
  `8fd5ec9c2a75a72f85d772343bebf723ba05661ed1a72b36edb5c3635feadc48`.
- Ready desktop directory: `/home/user/leanapp/build/lean-offline-desktop-0.10.2`.

Nix built APK, web and checks successfully. Android release assembly and
unit tests passed. The existing release certificate was retained:
`99ae6eb4ce37628d8eb8cf07ef1962bba41b5deb36da082d2a1297ede2ab2b31`.
Signature, alignment and unsigned-content comparison passed. Package
`app.leanoffline`, version 0.10.2/code 25, arm64-v8a, minimum SDK 29 and
target SDK 36 were checked. APK/web content parity passed:
22 catalog entries match in order, groups, pins, options, libraries and credits; 7677 JSON/source/image files match across 22 games.
13 shared reader assets match byte-for-byte, including course and locales.
The ZIP passed CRC and required-file checks with 8,030 files.

Rendered comparisons of the two migrated descriptions across all ten
languages found eighteen identical results and exactly the intended two
French/Korean changes. All nine translated Probability catalogs cover
572 template messages and passed protected-code/placeholder/link checks.
Both inventory entries were opened through the real UI in all ten
languages: twenty metadata and DOM expansions passed.

Native Lean checks passed for Discrete/1 and Hypergeometric/13, including
empty and incorrect proofs, reference proofs and revisits. A first cold
browser API probe failed with `No RPC method 'Game.checkProof' found`
during APK packaging. The cause was not established; it remains recorded
as a failed probe. A fresh Chromium profile subsequently passed real UI
proof entry, progressive hints, completion and persisted-progress revisit
for Bool/1 and Discrete/6. Observed page and worker requests stayed local.
This selective coverage does not certify every level or cold start.

The unchanged reader's thirteen assets match the earlier checked preview,
Nix reader, final web and APK. Production browser checks passed at root
and headerless prefix routes, clipboard and notebook backup, a simulated
Android bridge, Korean/Chinese font coverage and forty passage/language
cases with forty rejected answers, 120 hints and forty saved answers.
The earlier 930 accepted question/language checks apply to identical
reader files. Optional missing locale catalogs fall back as before.

No Android device or emulator execution or native-speaker certification
is claimed. Existing runtime and memory limitations from 0.10.0 remain;
this text-only update does not improve engine startup or memory use.
No push or deployment was performed. Full artifact and evidence hashes,
source/store paths and individual results are saved in the accompanying
[JSON record](release-0.10.2-2026-12-25.json).
