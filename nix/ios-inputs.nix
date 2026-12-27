# What the Mac needs beside this repository, as three files to attach to a GitHub release
# (ios/README.md), and ios-inputs.json, which names them for nix/ios.nix. They are apart so that a
# change of the pages needs no new upload of the libraries. The names have the content's hash: the
# release can hold those of several versions.
{ lib, runCommand, python3, xz, jq, iosBundles, iosPages, iosEngineSources
, release ? "https://github.com/starius/leanapp/releases/download/ios-inputs" }:
let
  pack = name: dir: runCommand "lean-offline-ios-inputs-${name}" { nativeBuildInputs = [ python3 xz ]; } ''
    mkdir $out
    python3 ${../ios/pack-inputs.py} ${name} ${dir} --out $out
  '';
  packed = {
    bundles = pack "bundles" iosBundles;
    pages = pack "pages" iosPages;
    engine = pack "engine" iosEngineSources;
  };
in
runCommand "lean-offline-ios-inputs" { nativeBuildInputs = [ jq ]; } (''
  mkdir $out
'' + lib.concatMapStrings (dir: ''
  ln -s ${dir}/*.tar* $out/
'') (lib.attrValues packed) + ''
  jq -n --arg release ${release} --slurpfile bundles ${packed.bundles}/bundles.json \
    --slurpfile pages ${packed.pages}/pages.json --slurpfile engine ${packed.engine}/engine.json \
    '{ release: $release, bundles: $bundles[0], pages: $pages[0], engine: $engine[0] }' > $out/ios-inputs.json
'')
