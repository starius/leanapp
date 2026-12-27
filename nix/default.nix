# The APK and standalone browser builds; see BUILDING.md and web/README.md.
{ pkgs }:
let
  inherit (pkgs) lib callPackage;
  sources = lib.importJSON ./sources.json;
  webSources = lib.importJSON ./web-sources.json;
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
  reading = callPackage ./reading.nix {
    readingSrc = dir ../reading;
    lean = lake.lean;
    translationTools = lib.fileset.toSource {
      root = ../.;
      fileset = lib.fileset.unions [ ../tools/translate_catalog.py
        ../tools/i18n_tool.py ../content/i18n_po.py ];
    };
  };
  client = callPackage ./client.nix {
    inherit reading;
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
                                   ../content/games.json ../content/i18n ../content/covers ];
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
  # A smaller, complete web build for trying the port without building every game.
  nngIndex = lib.findFirst (i: lib.toLower (builtins.elemAt sources.games i).id
    == "leanprover-community/nng4") (throw "NNG4 source pin is missing")
    (lib.range 0 (lib.length sources.games - 1));
  contentNNG = pkgs.runCommand "lean-offline-content-nng4" { nativeBuildInputs = [ pkgs.python3 ]; } ''
    cp -r --no-preserve=mode ${builtins.elemAt games nngIndex} $out
    python3 ${contentFinalize}/finalize_content.py $out --i18n ${contentFinalize}/i18n \
      --games ${contentFinalize}/games.json
  '';
  webApp = lib.fileset.toSource {
    root = ../.;
    fileset = lib.fileset.unions [ ../web ../ios/pages ../ios/tests ../engine ../LICENSE ../LICENSES.md ../credits/licenses.py
                                   ../content/games.json ../content/console_path.py
                                   ../content/console_levels.py ../content/level_source.py
                                   ../credits/components.json
                                   # the client's texts, which web/patch-client.py edits
                                   ../client/zz-app-texts.patch
                                   # Android's texts, which web/runtime/strings.mjs repeats
                                   (lib.fileset.fileFilter (f: f.name == "strings.xml")
                                     ../android/app/src/main/res) ];
  };
  # Runtime/test/documentation edits should not rebuild the npm license scan, and
  # changing a browser test should not recompress the complete game catalog.
  webBundleSources = lib.fileset.toSource {
    root = ../.;
    fileset = lib.fileset.unions [ ../web/package.py ../web/runtime ../web/boot.mjs
      ../web/console-boot.mjs ../web/service-worker.mjs ../web/serve.py
      ../web/README-bundle.txt ../content/games.json ../content/console_path.py
      ../content/console_levels.py ../content/level_source.py ];
  };
  webNoticeSources = lib.fileset.toSource {
    root = ../.;
    fileset = lib.fileset.unions [ ../LICENSE ../LICENSES.md ../credits/licenses.py
                                  ../web/make-notices.py ../content/games.json
                                  ../credits/components.json ];
  };
  webEngineScripts = lib.fileset.toSource {
    root = ../engine;
    fileset = lib.fileset.unions [ ../engine/build-lean-web.sh ../engine/patch-lean-sources.py
      ../engine/patch-lean-web.py ../engine/check-web-abi.py
      ../engine/web-stdio.h ];
  };
  webEngine = callPackage ./web-engine.nix {
    inherit sources webSources;
    lean = lake.lean;
    engineScripts = webEngineScripts;
    gluePatch = ../engine/patch-web-glue.py;
  };
  webClient = callPackage ./web-client.nix {
    inherit client;
    webPatch = ../web/patch-client.py;
  };
  webCredits = callPackage ./web-credits.nix {
    inherit sources webSources lake client clientPatches;
    appSources = webNoticeSources;
    emscripten = webEngine.emscripten;
  };
  web = callPackage ./web.nix {
    inherit console content;
    appSources = webBundleSources;
    client = webClient;
    engine = webEngine;
    credits = webCredits;
  };
  webNNG = web.override {
    content = contentNNG;
    credits = webCredits.override { games = [ (builtins.elemAt sources.games nngIndex) ]; };
  };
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
  # The iPhone version (ios/README.md). Everything that is the same on every machine is made here,
  # on Linux; the Mac compiles the engine and the app from it (nix/ios.nix).
  leanC = callPackage ./lean-c.nix {
    inherit sources;
    lean = lake.lean;
    engineScripts = lib.fileset.toSource {
      root = ../engine;
      fileset = ../engine/patch-lean-sources.py;
    };
  };
  # the app's own entry point to Lean's file worker, as C code
  iosWorkerC = pkgs.runCommand "lean-offline-ios-worker-c" { nativeBuildInputs = [ lake.lean ]; } ''
    mkdir $out
    lean --root=${dir ../ios/lean} -c $out/LeanOfflineWorker.c ${dir ../ios/lean}/LeanOfflineWorker.lean
  '';
  iosEngineSources = callPackage ./ios-engine-sources.nix {
    inherit sources leanC;
    iosSources = lib.importJSON ./ios-sources.json;
    workerC = iosWorkerC;
  };
  # the web edition's pages for the app's web view, with the phone's layout
  iosPages = callPackage ./ios-pages.nix {
    inherit console content;
    bundles = iosBundles;
    client = webClient.override { ios = true; };
    credits = webCredits.override { inherit iosEngineSources; };
    appSources = lib.fileset.toSource {
      root = ../.;
      fileset = lib.fileset.unions [ ../web/package.py ../web/runtime ../web/boot.mjs
        ../web/console-boot.mjs ../ios/pages ../content/games.json ../content/console_path.py
        ../content/console_levels.py ../content/level_source.py ];
    };
  };
  # the libraries as in the APK
  iosBundles = pkgs.runCommand "lean-offline-ios-bundles" {
    nativeBuildInputs = [ (pkgs.python3.withPackages (ps: [ ps.numpy ])) ];
  } ''
    python3 ${dir ../content}/make_bundles.py --out ${content} --assets $out --jobs $NIX_BUILD_CORES
    rm $out/*.src
  '';
  iosInputs = callPackage ./ios-inputs.nix { inherit iosBundles iosPages iosEngineSources; };
in
{
  lean-c = leanC;
  ios-engine-sources = iosEngineSources;
  ios-bundles = iosBundles;
  ios-pages = iosPages;
  ios-inputs = iosInputs;
  inherit ndk aapt2 androidSdk mathlibCache engine client console reading contentMerged content docs credits apk;
  inherit web;
  web-nng4 = webNNG;
  catalog-tests = let
    testSources = lib.fileset.toSource {
      root = ../.;
      fileset = lib.fileset.unions [ ../tools/catalog_test.py ../tools/source_pins_test.py
        ../tools/build_game_test.py ../tools/local_source_test.py
        ../tools/check_package_parity.py ../tools/check_package_parity_test.py
        ../tools/i18n_tool.py ../tools/i18n_test.py
        ../tools/localize_hint_cases.py ../tools/localize_hint_cases_test.py
        ../tools/translate_catalog.py ../tools/translate_catalog_test.py
        ../tools/prepare_game_translations.py ../tools/prepare_game_translations_test.py
        ../tools/translation_terms.json
        ../tools/search_lean_games.py ../tools/search_lean_games_test.py
        ../tools/merge_game_searches.py ../tools/merge_game_searches_test.py
        ../tools/make_source_archive.py ../credits/licenses.py
        ../credits/make_credits.py ../content/i18n_po.py ../content/finalize_content.py
        ../content/build_game.py ../content/local_source.py
        ../content/make_bundles.py ../content/console_path.py
        ../content/console_levels.py ../content/level_source.py
        ../tools/console_levels_test.py ../courses
        ../content/games.json ../credits/components.json ./sources.json ./update-sources.py ];
    };
  in pkgs.runCommand "lean-offline-catalog-tests" { nativeBuildInputs = [ pkgs.python3 pkgs.git ]; } ''
    python3 -m unittest discover -s ${testSources}/tools -p '*_test.py'
    touch $out
  '';
  web-with-docs = web.override { inherit docs; credits = webCredits.override { withDocs = true; }; };
  web-engine = webEngine;
  web-client = webClient;
  web-credits = webCredits;
  web-tests = callPackage ./web-tests.nix { appSources = webApp; };
  default = apk;
  sign = callPackage ./sign.nix { inherit androidSdk apk; };
  verify = callPackage ./verify.nix { inherit androidSdk apk; };
  lean = lake.lean;
  toolchain-test = callPackage ./toolchain-test.nix {
    inherit ndk aapt2;
    androidJar = "${sdkRoot}/platforms/android-36/android.jar";
  };
} // lib.listToAttrs (lib.zipListsWith (g: d: lib.nameValuePair (gameAttr g) d) sources.games games)
