# Lean Offline on an iPhone

An app for your own iPhone or iPad with the games, the course and the console of the Android
app. Lean itself is compiled into it, so it needs no internet connection. It is not in the App
Store: GitHub or a Mac builds an unsigned `.ipa` file, and you install that with your own Apple
account.

It needs iOS 17 or later. Unpacked libraries take 1.1 GB for the first game and up to 3.3 GB
once all games were opened, beside the app's own 0.8 GB.

**State:** new. The engine and the pages were tested on Linux ([Tests](#tests)). On 2026-12-27
GitHub's Mac built the app with Xcode 26.6, and in the simulator (iOS 26.5) it solved a level,
answered in the console, went back to a level and opened the course. It has not run on a real
iPhone yet.

## Get the app file from GitHub

The build needs three archives that only a Linux machine makes, as they contain all games and
Mathlib. They are attached to a GitHub release once, and again only when the content changes.

1. Make the archives (on Linux):

       nix build .#ios-inputs -o result-ios-inputs
       cmp result-ios-inputs/ios-inputs.json nix/ios-inputs.json

   If they differ, the content has changed since: copy the first file over the second one and
   commit it.
2. On GitHub open <https://github.com/starius/leanapp/releases/new>, create the tag
   `ios-inputs`, tick "Set as a pre-release", attach the three `lean-offline-ios-*` files of
   `result-ios-inputs/` and publish. Later versions go to the same release: their names differ.
   Keep the files that a branch still names. The address of the release is in
   `nix/ios-inputs.nix`.
3. Push the branch. [The workflow](../.github/workflows/ios.yml) "iPhone app" starts by itself.
   It runs again for a push that changes the app, and by hand from the Actions tab once it is on
   the default branch.
4. When its job "App for iPhones" is green, the run's page has
   `lean-offline-VERSION-unsigned.ipa` under "Artifacts". GitHub keeps it for 90 days and shows
   it only to people who are logged in.

The second job, "Test in the simulator", starts the app in Xcode's simulator, solves a level,
asks the console and opens the course. Its screenshots and log are the artifact
`simulator-test`. The app file is there even if this job fails.

If the first job fails at "cannot download … from any mirror", the release lacks a file that
`nix/ios-inputs.json` names.

## Build it on a Mac

On any Mac with [Nix](https://nixos.org/download/) and Xcode:

    sudo xcode-select -s /Applications/Xcode.app
    sudo xcodebuild -license accept
    nix build .#ios --print-build-logs

(With a new Nix add `--extra-experimental-features "nix-command flakes"`.) The result is
`result/lean-offline-VERSION-unsigned.ipa`. The Command Line Tools alone are not enough: the
iPhone's SDK comes only with Xcode.

Nix pins everything but Xcode. Apple allows its SDK only on Macs, so the build takes the one
that is installed and prints its version. For that it must run outside Nix's sandbox, which is
the default on a Mac; with `sandbox = true` in `nix.conf` Nix refuses.

Without the GitHub release, copy the three archives to the Mac and give them to Nix by hand:

    nix-store --add-fixed sha256 lean-offline-ios-*.tar*

## Install it

iOS runs only signed apps. One of these tools signs the file with your Apple account and
installs it over USB. A free account is enough.

| Tool | Runs on |
|---|---|
| [iloader](https://github.com/nab138/iloader) ("Import IPA"), open source | Linux, macOS, Windows |
| [Sideloadly](https://sideloadly.io/) | macOS, Windows |

1. Connect the iPhone by USB, unlock it and tap "Trust This Computer". On Linux the service
   `usbmuxd` must run.
2. Open the tool, sign in with the Apple account, choose the `.ipa` file and install it. The
   tool sees the account's password, so take it only from its own page; a second Apple account
   made for this is a sensible precaution.
3. On the iPhone: Settings > General > VPN & Device Management > your account > Trust.
4. On the iPhone: Settings > Privacy & Security > Developer Mode > on. It restarts.

Apple's limits for a free account: **the app stops opening after 7 days** until it is installed
again, and an iPhone holds at most three such apps. Installing again over the old app, with the
same account, keeps the progress. Do not delete the app first. SideStore, which iloader can
install, renews apps on the iPhone itself. With a paid developer account (99 USD a year) the
signature lasts a year.

## Use it

- The first game unpacks Lean's libraries, with a bar at the top. This happens once, and
  shorter for each game with libraries of its own.
- Progress moves between Android, the desktop and the iPhone with the export and import in the
  app's menus. Export it now and then: deleting the app deletes the progress.
- If something fails, the Files app has the log: On My iPhone > Lean Offline > `log.txt`, and
  `log-previous.txt` of the start before.

## Known limits

- An endless computation cannot be ended, as iOS allows no separate process for Lean. The app
  gives up on it after 4 seconds and goes on; it costs about 150 MB of memory until the app is
  closed.
- Lean starts anew when you change the game or go between the games and the console. In a test
  with 9000 such starts, about one in 300 left some 100 MB behind.
- When iOS ends the app in the background, it opens the same page again. A proof is saved as on
  the desktop, an unfinished command in the input is not.
- The offline Mathlib documentation is not included.

## How it works

| Folder | What |
|---|---|
| `lean/` | The entry point: Lean's file worker with streams of the app instead of a process |
| `engine/` | Compiles Lean's C code and runtime (`build.py`), adapts the runtime (`patch-lean.py`), runs workers one after another (`worker.cpp`), unpacks and maps the libraries (`unpack.cpp`, `olean.cpp`, `images.cpp`) |
| `app/` | The app around it: a web view, the pages' files, the log |
| `pages/` | What the desktop edition's pages need to talk to the app |
| `package.py` | Makes the `.app` and the `.ipa` |
| `tests/` | See below |

- Lean is compiled from the C code that Lean's own compiler generates for the pinned version
  (`nix/lean-c.nix`), without libuv, OpenSSL and CaDiCaL. mini-gmp stands in for GMP, with the
  same format of numbers, so the libraries are those of the APK.
- Lean maps each library file at an address recorded in it, anywhere in 47 bits. An iPhone's
  app has a few gigabytes of addresses. So the app joins each bundle's files into one image,
  corrects all its pointers once for an address that this device has free, and maps the image.
  iOS can drop such memory and does not count it as the app's.
- The pages are those of the [desktop edition](../web/README.md) with the phone's layout. The
  web view gets them from the app under `leanoffline://app/`.

## Tests

On Linux the same engine is a library, and `tests/shell.py` is the app's shell for WebKitGTK:

    python3 ios/engine/build.py --target linux --sources $(nix build .#ios-engine-sources --print-out-paths) --out build/ios-linux
    python3 ios/tests/engine_test.py --help     # levels of all games, the console, endless loops
    python3 ios/tests/exit_test.py --help       # Lean ends by itself, and the page hears of it
    python3 ios/tests/images_test.py --help     # libraries kept, moved, and unpacked again
    python3 ios/tests/stress_test.py --help     # starts and stops at random moments
    python3 ios/tests/shell.py --script ios/tests/pages.js …   # the pages, in a window
    python3 ios/tests/shell.py --script ios/tests/progress.js …   # a progress file, also storage.js

`nix build .#web-tests` covers the pages' scripts. On a Mac with Apple's processor
(`nix build .#ios-simulator`), `tests/simulator.sh` runs the walk of `pages.js` in the simulator.
