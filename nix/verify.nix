# `nix run .#verify -- SIGNED.apk`: check a published (signed) APK against this flake's build.
#
# Builds the unsigned APK (or takes it from the store), copies the signature of SIGNED.apk onto
# a copy of it and checks that the result verifies (apksigcopier, as F-Droid checks
# reproducible builds signed by their developers). If it does, SIGNED.apk is exactly this build
# plus its signature. Who signed it is a separate question: compare the certificate's SHA-256
# it prints with the one in README.md.
#
# APKs signed before v0.6.1 carry a v1 (JAR) signature and a layout that apksigner changed
# while signing; for them it compares the contents instead: every file of the build, byte for
# byte, and only signature files added.
#
# Exit status: 0 if SIGNED.apk is the build plus its signature, 3 if only the contents match,
# 1 if they differ or SIGNED.apk's signature does not verify.
{ writeShellApplication, jdk17, python3, apksigcopier, androidSdk, apk }:
let apksigner = "${androidSdk}/libexec/android-sdk/build-tools/35.0.0/apksigner"; in
writeShellApplication {
  name = "lean-offline-verify";
  runtimeInputs = [ jdk17 python3 apksigcopier ];
  text = ''
    if [ $# -ne 1 ]; then
      echo "usage: nix run .#verify -- SIGNED.apk" >&2
      exit 2
    fi
    signed="$1"
    unsigned="$(echo ${apk}/*-unsigned.apk)"
    echo "build (unsigned): $(sha256sum < "$unsigned" | cut -d' ' -f1)  $unsigned"
    echo "published:        $(sha256sum < "$signed" | cut -d' ' -f1)  $signed"
    # without a valid signature there is nothing to check against (an APK may also carry files
    # that a signature does not cover)
    if ! certs="$(${apksigner} verify --print-certs "$signed" 2>&1)"; then
      echo "$certs" >&2
      echo "NOT SIGNED: $signed has no valid signature (apksigner verify failed)."
      exit 1
    fi
    echo "signing certificate:"
    echo "$certs" | grep 'certificate SHA-256 digest'
    if apksigcopier compare --unsigned --verify-cmd "${apksigner} verify" "$signed" "$unsigned"; then
      echo "MATCH: $signed is this build plus its signature, byte for byte."
      exit 0
    fi
    if python3 ${./compare-apk-contents.py} "$signed" "$unsigned"; then
      echo "CONTENTS MATCH: every file of this build is in $signed, byte for byte, and only"
      echo "signature files are added; the archive's layout differs (signed before v0.6.1)."
      exit 3
    fi
    echo "DIFFERENT: $signed is not this build."
    exit 1
  '';
}
