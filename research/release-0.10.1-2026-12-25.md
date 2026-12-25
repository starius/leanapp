# Lean Offline 0.10.1: reviewed translations and signed APK

Claude's four review commits were checked with Astra 6.3 Ultra. They
improve the text, but several remaining explanations needed correction.
Commit `50d35a2` records those fixes and version 0.10.1, code 24. See the
[follow-up findings](translation-followup-2026-12-25.md).

The delivery is `/home/user/leanapp/build/lean-offline-0.10.1.apk`:
622,435,899 bytes, SHA-256
`b786f338af239afc52767097da40f607a99f8b3a2586db3ce6d0b4a78bfae8d4`.
It is signed with the existing release key, certificate SHA-256
`99ae6eb4ce37628d8eb8cf07ef1962bba41b5deb36da082d2a1297ede2ab2b31`.
Signature, alignment and unsigned-content comparison passed. Package
`app.leanoffline`, version 0.10.1/code 24, arm64-v8a, minimum SDK 29 and
target SDK 36 were verified. The unsigned APK and notices remain alongside
it. This APK updates 0.10.0 using the same signing identity.

Nix built APK, web, signing tools and checks successfully. Catalog tests
passed 93 cases, web checks passed 45 JavaScript and 30 Python tests,
and Android release assembly and `testReleaseUnitTest` passed.

The reader's code, identities and accepted answers are unchanged. Native
Lean examples and rejection checks passed; both regenerated font subsets
reproduced exactly. The source preview passed all 930 question/language
pairs. The final web passed route, clipboard, backup and simulated bridge
checks. Forty revised passage/language cases exercised 40 wrong answers,
120 individual hints and 40 saved correct answers. Korean and Chinese
glyph checks passed. All thirteen reader files match source preview,
Nix reader, production web and unsigned APK.

Probability passed native and WebAssembly checks for Discrete/1 and
Hypergeometric/13: empty and incorrect submissions, references and
revisits. The two corrected inventory entries were actually opened in all
ten languages: twenty DOM and API expansions matched the expected text,
code tokens and statements. Browser proof requests used local files.
All 121 statements, reference proofs, hints and other non-title level
fields match the preceding version.

The raw game catalogs passed protected-code, placeholder and link checks:
5,148 Probability entries and 16,965 Analysis/Verbose entries. All 520
Analysis/Verbose override variants rendered without the checked Markdown
or math errors. These mechanical checks supplement targeted contextual
review, not independent native-speaker certification.

Final APK/web parity passed for all 22 catalog entries and their order,
groups, source pins, options, libraries and credits: 7,678 game JSON,
source and image files and all thirteen reader assets match. The Nix web
output was used for verification; this request delivers an APK, not a new
web ZIP. No push or deployment was performed.

No Android device or emulator execution is claimed. Existing runtime,
memory and selective browser-coverage limitations recorded for
[0.10.0](release-0.10.0-2026-12-24.md) remain; translations do not fix them.
Full artifact hashes, commands and evidence digests are in
[the machine-readable record](release-0.10.1-2026-12-25.json).
