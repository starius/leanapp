# The iPhone app, on a Mac with Xcode (ios/README.md).
#
# Apple's compiler and SDK come from the Mac's own Xcode, as their licence allows them only on
# Macs and not in a public cache: this build is not in a sandbox, and the result depends on the
# version of Xcode, which it prints. Everything else is pinned: nix/ios-inputs.json names the
# files that were made on Linux (`nix build .#ios-inputs`).
{ lib, stdenvNoCC, fetchurl, ninja, python3, xz, simulator ? false }:
let
  inputs = lib.importJSON ./ios-inputs.json;
  input = name: fetchurl {
    url = "${inputs.release}/${inputs.${name}.file}";
    inherit (inputs.${name}) hash;
  };
  source = lib.fileset.toSource {
    root = ../.;
    fileset = lib.fileset.unions [ ../ios/engine ../ios/app ../ios/package.py ../android/version.properties ];
  };
  sdk = if simulator then "iphonesimulator" else "iphoneos";
in
stdenvNoCC.mkDerivation {
  pname = "lean-offline-ios" + lib.optionalString simulator "-simulator";
  version = "1";
  dontUnpack = true;
  nativeBuildInputs = [ ninja python3 xz ];
  # with `sandbox = true` in nix.conf Nix says so, instead of not finding Xcode
  __noChroot = true;
  # Lean's interpreter finds the compiled functions by name: no strip
  dontFixup = true;
  buildPhase = ''
    runHook preBuild
    # Xcode's, not Nixpkgs'
    unset DEVELOPER_DIR SDKROOT MACOSX_DEPLOYMENT_TARGET
    if ! /usr/bin/xcrun --sdk ${sdk} --show-sdk-path; then
      echo "This needs Xcode from the App Store, opened once, and chosen with" >&2
      echo "  sudo xcode-select -s /Applications/Xcode.app" >&2
      exit 1
    fi
    mkdir engine bundles pages
    tar -xf ${input "engine"} -C engine
    tar -xf ${input "bundles"} -C bundles
    tar -xf ${input "pages"} -C pages
    python3 ${source}/ios/engine/build.py --target ${sdk} --sources engine --out build \
      --app ${source}/ios/app --jobs $NIX_BUILD_CORES ${lib.optionalString simulator "--optimize=-O1"}
    runHook postBuild
  '';
  installPhase = ''
    runHook preInstall
    mkdir $out
    python3 ${source}/ios/package.py --executable build/LeanOffline --bundles bundles --pages pages \
      --version-properties ${source}/android/version.properties --out $out ${lib.optionalString simulator "--simulator"}
    runHook postInstall
  '';
}
