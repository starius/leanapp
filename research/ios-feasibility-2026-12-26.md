# An iPhone version: feasibility (2026-12-26)

Research only. Nothing was built or run on iOS. Figures marked "ours" come from
[IMPLEMENTATION.md](../IMPLEMENTATION.md) and [web/README.md](../web/README.md).

## Conclusion

Feasible as a native app that contains the Lean engine. The current web edition
is not a practical shortcut on an iPhone.

## Prior work

- [ldct/lean-ios](https://github.com/ldct/lean-ios) at
  `e74d4231e6be7c3d36565bfc8ed8cba8312cb230` (2026-08-06, Apache-2.0), a fork of
  [paulcadman/lean-ios](https://github.com/paulcadman/lean-ios). Lean is linked
  statically into the app and called in the app's own process; the interpreter
  finds native code with `dlsym`, so the symbol table must not be stripped.
  Its notes report all 79 levels of its Natural Number Game passing in the
  simulator, with 252 MB. The run on a physical iPhone was still pending there.
  Built without GMP; the GameServer is replaced by a shim.
- [ldct/NNG4-ios](https://github.com/ldct/NNG4-ios) at
  `bfdeb998c96a638161e36ccc9c4b6c01af763091`: that game's sources.
- [Lean Playground](https://apps.apple.com/us/app/lean-playground-maths-proofs/id6838886059):
  a paid App Store app (iOS 18 or later) that says it runs Lean on the device,
  offline, with an optional Mathlib part (418.5 MB download, about 2.4 GB on the
  device). No source link was found on its page.

## Why not the web edition

- Our engine is 64-bit WebAssembly. Safari supports Memory64 only from 27.3
  ([release notes](https://developer.apple.com/documentation/safari-release-notes/safari-27_3-release-notes),
  2026-12-14).
- Several developer reports say iOS ends a page's process at about 2 GB, in
  Safari and in an app's web view. Ours needs about 2.9 GiB in Chromium for the
  first Natural Number Game level. The engine also declares an 8 GiB maximum of
  shared memory, which iOS reportedly tries to reserve at once.
- The library cache uses read-only OPFS handles, validated in Chromium only.

## What a native app needs

1. Lean 4.36 for `arm64-apple-ios`, with GMP, so that the present `.olean`
   files stay valid (the header records GMP).
2. Lean in the app's process. iOS apps cannot start other programs, while the
   Android app runs `lean` as a separate process and ends it at will.
   `initAndRunWorker` takes its streams as arguments, so the file worker can be
   called directly; `workerMain` ends the process and cannot be used.
   A pure endless loop cannot be interrupted, and changing a game's imports
   must release the old libraries. lean-ios measured about 1 GB leaked by each
   change of header.
3. Library files mapped at their recorded addresses. Lean spreads them over
   47 bits; iOS limits an app's address space. A file that cannot be mapped at
   its address is read into the heap. Ours: 90 to 183 MB not file-backed when
   mapping works (NNG4, Number Theory), against 1.2 to 2.4 GB resident in all.
   Assigning compact addresses when packing or unpacking is a possible answer;
   untested. This is the largest open risk.
4. A Swift shell: WKWebView with local files, a message bridge, unpacking,
   import and export of progress. The client, course, console page, games and
   translations are shared. `web/runtime/engine.mjs` already talks to a lone
   file worker and is a model for the bridge.
5. A Mac with Xcode, or a macOS CI runner (free for public repositories:
   3 cores, 7 GB RAM, 14 GB disk), and a physical iPhone.

## Distribution

- A free Apple account: the installed app expires after 7 days
  ([Apple](https://developer.apple.com/support/compare-memberships/)).
  The developer programme costs 99 USD a year.
- App size limit: 4 GB unpacked, 500 MB of executable code. The APK is 623 MB.
- Guideline 2.5.2 asks for self-contained apps; everything is bundled here.
- **Licences:** the lean4game client, GameServer and the Set Theory Game are
  GPL-3.0. App Store terms are widely considered incompatible with the GPL, so
  publishing there needs the copyright holders' permission or replacements for
  those parts. GMP (LGPL-3.0, static) needs attention too. Private use of one's
  own build is not distribution. This is not legal advice.

## First experiment

On a physical iPhone: start the engine, open one level of the Natural Number
Game and one of the Number Theory Game, record the memory footprint and which
library files were mapped, then switch between them ten times.
