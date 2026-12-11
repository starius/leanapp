# The unsigned APK: scripts/apk-inputs.sh puts the engine, client, console page, offline
# documentation, content bundles, credits and license notices where the Gradle build reads
# them, Gradle (nixpkgs' setup hook) builds the release APK offline from the Maven artifacts
# recorded in gradle-deps.json, and scripts/check-apk.sh checks it. Signing is done outside Nix
# (nix run .#sign, BUILDING.md).
#
# With inputs = null it builds the app without the generated inputs: the variant the dependency
# update script uses (the same Gradle dependencies, without building the engine or content).
{ lib, stdenv, gradle_8, jdk17, python3, zstd, unzip, androidSdk, aapt2, ndk, appSrc, inputs
  # WebView remote debugging (chrome://inspect over adb), as in the published APKs: the device
  # tests drive the app through it
, webviewDebug ? true }:
let
  sdk = "${androidSdk}/libexec/android-sdk";
  gradle = gradle_8;
  self = stdenv.mkDerivation (finalAttrs: {
    pname = "lean-offline" + lib.optionalString (inputs == null) "-without-content";
    version = lib.removePrefix "versionName=" (lib.head (lib.filter (lib.hasPrefix "versionName=")
      (lib.splitString "\n" (builtins.readFile "${appSrc}/android/version.properties"))));
    src = appSrc;
    # numpy: content/olean_filter.py (make_bundles.py, from scripts/apk-inputs.sh)
    nativeBuildInputs = [ gradle jdk17 (python3.withPackages (ps: [ ps.numpy ])) zstd unzip ];
    mitmCache = gradle.fetchDeps {
      pkg = if inputs == null then finalAttrs.finalPackage else self.passthru.withoutContent;
      data = ./gradle-deps.json;
    };
    gradleFlags = [
      "-Dorg.gradle.java.home=${jdk17}"
      # aapt2 runs from the Nix store (natively or emulated), not from Gradle's cache
      "-Pandroid.aapt2FromMavenOverride=${aapt2}/bin/aapt2"
    ];
    gradleBuildTask = "assembleRelease";
    # app/src/test (JVM unit tests)
    doCheck = true;
    gradleCheckTask = "testReleaseUnitTest";
    gradleUpdateTask = "assembleRelease testReleaseUnitTest";
    LEANAPP_WEBVIEW_DEBUG = lib.boolToString webviewDebug;
    ANDROID_HOME = sdk;
    ANDROID_NDK_HOME = "${ndk}";
    dontFixup = true;
    # the Android Gradle plugin keeps state in ANDROID_USER_HOME (default ~/.android)
    preConfigure = ''
      export ANDROID_USER_HOME="$(mktemp -d)"
    '';
    preBuild = lib.optionalString (inputs != null) ''
      export GEN_DIR=$TMPDIR/gen LEANAPP_GEN_DIR=$TMPDIR/gen
      ENGINE_OUT=${inputs.engine} CLIENT_DIST=${inputs.client} CONSOLE_DIST=${inputs.console} \
        CONTENT_OUT=${inputs.content} DOCS_OUT=${inputs.docs} CREDITS_OUT=${inputs.credits} \
        bash scripts/apk-inputs.sh
    '' + ''
      cd android
    '';
    installPhase = ''
      mkdir -p $out
      cp app/build/outputs/apk/release/app-release-unsigned.apk \
        $out/lean-offline-${finalAttrs.version}-unsigned.apk
      bash ../scripts/check-apk.sh $out/*.apk
    '';
    passthru.withoutContent = (import ./apk.nix) {
      inherit lib stdenv gradle_8 jdk17 python3 zstd unzip androidSdk aapt2 ndk appSrc webviewDebug;
      inputs = null;
    };
  });
in
self
