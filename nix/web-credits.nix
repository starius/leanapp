# Browser-only notices: no Android SDK/NDK inputs. npm dependencies use the client's
# fixed-output cache; games and Lake packages use the existing source pins. `withDocs`: the
# bundle has the offline documentation (web-with-docs), so doc-gen4's and MathJax's notices too,
# from the sources nix/credits.nix links for the APK.
{ lib, runCommand, buildNpmPackage, fetchFromGitHub, fetchurl, nodejs, python3
, client, clientPatches, sources, webSources, emscripten, lake, appSources
, games ? sources.games, withDocs ? false
  # for the iPhone version: what its engine is compiled from, instead of the browser's engine
, iosEngineSources ? null }:
let
  gh = import ./source.nix { inherit lib fetchFromGitHub; };
  layout = runCommand "lean-offline-web-notices-sources" { } (''
    mkdir -p $out/games
  '' + lib.optionalString (iosEngineSources == null) ''
    mkdir -p $out/engine/stage/libuv/src
    ln -s ${gh sources.lean.src} $out/engine/lean4
    tar xf ${fetchurl { inherit (sources.gmp) url hash; }} -C $out/engine
    ln -s ${gh webSources.libuv} $out/engine/stage/libuv/src/libuv
  '' + lib.optionalString withDocs ''
    mkdir $out/docgen
    ln -s ${gh sources.docgen."doc-gen4"} $out/docgen/doc-gen4
    ln -s ${fetchurl { inherit (sources.docgen.mathjax) url hash; }} \
      $out/docgen/mathjax-${sources.docgen.mathjax.version}.tgz
  '' + lib.concatMapStrings (g: ''
    cp -r ${gh g} $out/games/${g.owner}__${g.repo}
    chmod u+w $out/games/${g.owner}__${g.repo}
    chmod u+w $out/games/${g.owner}__${g.repo}/${g.source_dir or "."}
    mkdir -p $out/games/${g.owner}__${g.repo}/${g.source_dir or "."}/.lake/packages
  '' + lib.concatMapStrings (key: let p = sources.lake.${key}; in ''
    ln -s ${lake.src key} $out/games/${g.owner}__${g.repo}/${g.source_dir or "."}/.lake/packages/${p.name}
  '') g.packages) games);
in
buildNpmPackage {
  pname = "lean-offline-web-credits";
  version = lib.substring 0 12 sources.lean4game.rev;
  src = gh sources.lean4game;
  inherit nodejs;
  patches = clientPatches;
  inherit (client) npmDeps;
  nativeBuildInputs = [ python3 ];
  env.CYPRESS_INSTALL_BINARY = "0";
  dontNpmInstall = true;
  dontFixup = true;
  buildPhase = ''
    runHook preBuild
    python3 ${appSources}/web/make-notices.py --client . \
      --games-src ${layout}/games ${if iosEngineSources != null
        then "--ios-sources ${iosEngineSources}"
        else "--engine-build ${layout}/engine --emscripten ${emscripten}/share/emscripten"} \
      ${lib.optionalString withDocs "--docgen ${layout}/docgen"} --out $out
    runHook postBuild
  '';
  installPhase = "true";
}
