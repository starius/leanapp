# Mathlib's prebuilt files, as `lake exe cache get` installs them: the build directories
# (.lake/build) of Mathlib and of the packages of its manifest. A fixed-output derivation: it
# downloads from Mathlib's cache, so its hash (nix/hashes.json) pins the result. It does
# what content/build_game.py does for a game; the cache tool itself (bin/) is left out.
{ lib, stdenv, git, curl, cacert, patchelf, lake, sources, hash, key }:
let p = sources.lake.${key}; in
stdenv.mkDerivation {
  name = "mathlib-cache-${lib.substring 0 12 p.rev}";
  outputHashMode = "recursive";
  outputHashAlgo = "sha256";
  outputHash = hash;
  nativeBuildInputs = [ lake.lean git curl cacert patchelf ];
  dontUnpack = true;
  dontFixup = true;
  buildPhase = ''
    export HOME=$TMPDIR
    cp -r ${lake.src key} mathlib
    chmod -R u+w mathlib
    cd mathlib
    ${lake.setup p.packages}
    lake build cache
    # programs Lean links use the standard dynamic loader path, which the sandbox lacks
    patchelf --set-interpreter "$(cat $NIX_CC/nix-support/dynamic-linker)" .lake/build/bin/cache
    lake env .lake/build/bin/cache get
    # the cache's own files also for the modules the cache tool needed (built above)
    lake env .lake/build/bin/cache unpack!
    cd ..
  '';
  installPhase = ''
    mkdir $out
    cp -r mathlib/.lake/build $out/${p.name}
    rm -r $out/${p.name}/bin
    for d in mathlib/.lake/packages/*; do
      [ -d $d/.lake/build ] && cp -r $d/.lake/build $out/$(basename $d)
    done
    # not the cache tool (its modules, objects and their traces name the toolchain's path)
    rm -r $out/${p.name}/lib/lean/Cache $out/${p.name}/ir/Cache
    find $out \( -name '*.o' -o -name '*.o.*' -o -name '*.a' -o -name '*.so' \) -delete
    find $out -type d -empty -delete
    if grep -rl /nix/store $out; then echo "store paths in the cache"; exit 1; fi
  '';
}
