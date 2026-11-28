# `nix run .#sign -- OUT.apk APKSIGNER-OPTIONS...`: sign the unsigned APK of this flake with
# your key, outside the Nix store, e.g.
#   nix run .#sign -- lean-offline.apk --ks my-release.jks --ks-key-alias release
# The options are apksigner's (`apksigner sign --help`); without --ks-pass it asks for the
# password. The result is written to OUT.apk and verified.
{ writeShellApplication, jdk17, python3, androidSdk, apk }:
let apksigner = "${androidSdk}/libexec/android-sdk/build-tools/35.0.0/apksigner"; in
writeShellApplication {
  name = "lean-offline-sign";
  runtimeInputs = [ jdk17 python3 ];
  text = ''
    if [ $# -lt 3 ]; then
      echo "usage: nix run .#sign -- OUT.apk --ks KEYSTORE --ks-key-alias ALIAS [apksigner options]" >&2
      exit 2
    fi
    out="$1"; shift
    tmp="$(mktemp "$out.XXXXXX")"
    trap 'rm -f "$tmp"' EXIT
    cp ${apk}/*-unsigned.apk "$tmp"
    chmod u+w "$tmp"
    python3 ${./check-zip-alignment.py} "$tmp"
    ${apksigner} sign "$@" --out "$out" "$tmp"
    ${apksigner} verify --print-certs "$out"
    echo "signed: $out"
  '';
}
