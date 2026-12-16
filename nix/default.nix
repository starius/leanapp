# The parts of the APK and the APK itself; see BUILDING.md.
{ pkgs }:
let
  inherit (pkgs) lib callPackage;
  sources = lib.importJSON ./sources.json;
  hashes = lib.importJSON ./hashes.json;
  orFake = h: if h == null || h == "" then lib.fakeHash else h;
  dir = d: lib.fileset.toSource { root = d; fileset = d; };
  clientPatches = lib.fileset.toList (lib.fileset.fileFilter (f: f.hasExt "patch") ../client);

  x86 = import ./x86-64.nix { inherit pkgs; };
  ndk = callPackage ./ndk.nix { inherit x86; };
  aapt2 = callPackage ./aapt2.nix { inherit x86; };
  androidSdk = (pkgs.androidenv.composeAndroidPackages {
    platformVersions = [ "36" ];
    buildToolsVersions = [ "35.0.0" ];
    includeNDK = false;
    includeEmulator = false;
    includeSystemImages = false;
    includeSources = false;
  }).androidsdk;
  sdkRoot = "${androidSdk}/libexec/android-sdk";

  lake = callPackage ./lake.nix { inherit sources; };
  mathlibKey = lib.findFirst (k: lib.hasPrefix "mathlib@" k) null (lib.attrNames sources.lake);
  mathlibCache = callPackage ./mathlib-cache.nix {
    inherit lake sources;
    key = mathlibKey;
    hash = orFake (hashes.mathlibCache.${mathlibKey} or "");
  };
  # what a game's build reads (a change elsewhere in content/ does not rebuild the games)
  contentScripts = lib.fileset.toSource {
    root = ../content;
    fileset = lib.fileset.unions [ ../content/pack_game.py ../content/slim_oleans.lean
      ../content/short_names.lean ];
  };
  games = lib.foldl (built: game: built ++ [ (callPackage ./game.nix {
    inherit lake mathlibCache contentScripts game;
    after = if built == [ ] then null else lib.last built;
  }) ]) [ ] sources.games;
  gameAttr = g: "game-" + lib.toLower (lib.last (lib.splitString "/" g.id));

  engine = callPackage ./engine.nix {
    inherit ndk sources;
    lean = lake.lean;
    engineScripts = dir ../engine;
  };
  client = callPackage ./client.nix {
    inherit sources clientPatches;
    npmDepsHash = orFake hashes.clientNpmDeps;
  };
  console = callPackage ./console.nix {
    inherit sources client clientPatches;
    consoleSrc = dir ../console;
  };
  docs = callPackage ./docs.nix {
    inherit lake mathlibCache sources mathlibKey;
    content = contentMerged;
    docgenScripts = dir ../docgen;
  };
  # the app's translations and text overrides, applied to the merged games (no game rebuilds)
  contentFinalize = lib.fileset.toSource {
    root = ../content;
    fileset = lib.fileset.unions [ ../content/finalize_content.py ../content/i18n_po.py
                                   ../content/games.json ../content/i18n ];
  };
  contentMerged = pkgs.runCommand "lean-offline-content-merged" { nativeBuildInputs = [ pkgs.python3 ]; } ''
    python3 ${./merge-content.py} $out ${lib.concatStringsSep " " games}
  '';
  # a copy, so that a change of a translation neither rebuilds the games nor the documentation
  # (which reads the merged games)
  content = pkgs.runCommand "lean-offline-content" { nativeBuildInputs = [ pkgs.python3 ]; } ''
    cp -r --no-preserve=mode ${contentMerged} $out
    python3 ${contentFinalize}/finalize_content.py $out --i18n ${contentFinalize}/i18n \
      --games ${contentFinalize}/games.json
  '';
  # the About page's credits and the license texts in the APK (from the merged content: its Lake
  # packages; a translation does not change them)
  appCredits = lib.fileset.toSource {
    root = ../.;
    fileset = lib.fileset.unions [ ../LICENSE ../LICENSES.md ../credits ../content/games.json
                                   ../android/version.properties ./sources.json ];
  };
  credits = callPackage ./credits.nix {
    inherit sources lake client ndk appCredits;
    content = contentMerged;
  };
  appSrc = lib.fileset.toSource {
    root = ../.;
    fileset = lib.fileset.unions [ ../android ../scripts ../content ];
  };
  apk = callPackage ./apk.nix {
    inherit androidSdk aapt2 ndk appSrc;
    inputs = { inherit engine client console content docs credits; };
  };
in
{
  inherit ndk aapt2 androidSdk mathlibCache engine client console contentMerged content docs credits apk;
  default = apk;
  sign = callPackage ./sign.nix { inherit androidSdk apk; };
  verify = callPackage ./verify.nix { inherit androidSdk apk; };
  lean = lake.lean;
  toolchain-test = callPackage ./toolchain-test.nix {
    inherit ndk aapt2;
    androidJar = "${sdkRoot}/platforms/android-36/android.jar";
  };
} // lib.listToAttrs (lib.zipListsWith (g: d: lib.nameValuePair (gameAttr g) d) sources.games games)
