# The offline Mathlib documentation (docgen/build_docs.py): doc-gen4, built offline from the
# pinned sources with docgen/doc-gen4-init.patch, documents the modules of what the games link
# to, with Mathlib's prebuilt files; MathJax from its npm package and JuliaMono from lean4game.
{ lib, stdenv, fetchurl, fetchFromGitHub, git, python3, patchelf, lake, mathlibCache, sources
, mathlibKey, docgenScripts, content }:
let
  dg = sources.docgen."doc-gen4";
  mathjax = fetchurl { inherit (sources.docgen.mathjax) url hash; };
  lean4game = fetchFromGitHub { inherit (sources.lean4game) owner repo rev hash; };
  # the libraries of Mathlib's workspace: where their modules' sources are
  libraries = map (k: sources.lake.${k}) ([ mathlibKey ] ++ sources.lake.${mathlibKey}.packages);
  sourceArgs = lib.concatMapStrings (p: ''
    if [ -d ${mathlibCache}/${p.name}/lib/lean ]; then
      for f in ${mathlibCache}/${p.name}/lib/lean/*.olean; do
        args+=(--source "$(basename $f .olean)=https://github.com/${p.owner}/${p.repo}/blob/${p.rev}")
      done
    fi
  '') libraries;
in
stdenv.mkDerivation {
  pname = "lean-offline-docs";
  version = lib.substring 0 12 dg.rev;
  dontUnpack = true;
  dontConfigure = true;
  dontFixup = true;
  nativeBuildInputs = [ lake.lean git python3 patchelf ];
  buildPhase = ''
    export HOME=$TMPDIR
    cp -r ${fetchFromGitHub { inherit (dg) owner repo rev hash; }} doc-gen4
    chmod -R u+w doc-gen4
    cd doc-gen4
    patch -p1 < ${docgenScripts}/doc-gen4-init.patch
    ${lake.setup dg.packages}
    lake build doc-gen4
    # programs Lean links use the standard dynamic loader path, which the sandbox lacks
    patchelf --set-interpreter "$(cat $NIX_CC/nix-support/dynamic-linker)" .lake/build/bin/doc-gen4
    cd ..
    lp=$(for d in ${mathlibCache}/*/lib/lean; do printf '%s:' $d; done)
    args=()
    ${sourceArgs}
    python3 ${docgenScripts}/build_docs.py --content ${content}/tree \
      --doc-gen4 doc-gen4/.lake/build/bin/doc-gen4 --lean-path "''${lp%:}" "''${args[@]}" \
      --mathjax ${mathjax} --font ${lean4game}/client/src/assets/fonts/JuliaMono-Regular.ttf \
      --work $TMPDIR/docs-work --out $out --jobs $NIX_BUILD_CORES
  '';
  installPhase = "true";
}
