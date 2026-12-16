# `nix run .#sign -- OUT.apk APKSIGNER-OPTIONS...`: sign the unsigned APK of this flake with
# your key, outside the Nix store, e.g.
#   nix run .#sign -- lean-offline.apk --ks my-release.jks --ks-key-alias release
# The options are apksigner's (`apksigner sign --help`); without --ks-pass it asks for the
# password. The result is written to OUT.apk and verified.
#
# The signed APK is the unsigned one plus an APK Signature Scheme v3 block, nothing else, so that
# anyone can check it against their own build (`nix run .#verify`, BUILDING.md): no v1 (JAR)
# signature, which would add files to the archive (the app needs Android 10, which checks v2 and
# later), the archive's alignment kept as the build made it (apksigner of build-tools 35 would
# redo it), and no separate v4 signature file.
{ writeShellApplication, jdk17, python3, apksigcopier, androidSdk, apk }:
let apksigner = "${androidSdk}/libexec/android-sdk/build-tools/35.0.0/apksigner"; in
writeShellApplication {
  name = "lean-offline-sign";
  runtimeInputs = [ jdk17 python3 apksigcopier ];
  text = ''
    if [ $# -lt 3 ]; then
      echo "usage: nix run .#sign -- OUT.apk --ks KEYSTORE --ks-key-alias ALIAS [apksigner options]" >&2
      exit 2
    fi
    out="$1"; shift
    for o in "$@"; do
      case "$o" in
        --v1-signing-enabled|--v4-signing-enabled|--alignment-preserved|--out)
          echo "$o: set by this command (see nix/sign.nix)" >&2; exit 2 ;;
      esac
    done
    unsigned="$(echo ${apk}/*-unsigned.apk)"
    tmp="$(mktemp "$out.XXXXXX")"
    trap 'rm -f "$tmp"' EXIT
    cp "$unsigned" "$tmp"
    chmod u+w "$tmp"
    python3 ${./check-zip-alignment.py} "$tmp"
    ${apksigner} sign "$@" --v1-signing-enabled false --v4-signing-enabled false \
      --alignment-preserved --out "$out" "$tmp"
    ${apksigner} verify --print-certs "$out"
    # the published APK must be exactly the build plus the signature
    apksigcopier compare --unsigned --verify-cmd "${apksigner} verify" "$out" "$unsigned"
    echo "signed: $out (the unsigned APK plus its signature)"
  '';
}
