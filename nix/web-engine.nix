# Compile the wasm64/GMP engine from fetched sources inside the Nix sandbox.
{ lib, stdenv, runCommand, fetchFromGitHub, fetchurl, emscripten, cmake, gnumake, ninja, python3
, git, m4, perl, pkg-config, which, lean, sources, webSources, engineScripts, gluePatch
, gmpSrc ? fetchurl { inherit (sources.gmp) url hash; } }:
let
  gh = s: fetchFromGitHub { inherit (s) owner repo rev hash; };
  raw = stdenv.mkDerivation {
  pname = "lean-web-engine-raw";
  version = sources.lean.version;
  dontUnpack = true;
  dontConfigure = true;
  dontFixup = true;
  nativeBuildInputs = [ emscripten cmake gnumake ninja python3 git m4 perl pkg-config which ];
  buildPhase = ''
    runHook preBuild
    B=$TMPDIR/engine
    mkdir -p $B
    cp -r ${gh sources.lean.src} $B/lean4
    cp -r ${gh webSources.libuv} $B/libuv
    if [ -d ${gmpSrc} ]; then cp -r ${gmpSrc} $B/gmp-${sources.gmp.version}
    else tar xf ${gmpSrc} -C $B; fi
    chmod -R u+w $B
    patchShebangs --build $B/lean4 $B/libuv $B/gmp-${sources.gmp.version}
    export LEAN_BASH=${stdenv.shell}
    sed -i 's|/usr/bin/env bash|${stdenv.shell}|' $B/lean4/src/*.in $B/lean4/src/bin/*.in \
      $B/lean4/src/cmake/*.sh
    mkdir -p $B/lean4/.git/objects $B/lean4/.git/refs
    echo ${sources.lean.src.rev} > $B/lean4/.git/HEAD
    # wasm64/pthreads system libraries are built locally, never in a shared or store cache.
    export EM_CACHE=$TMPDIR/emscripten-cache
    mkdir -p $EM_CACHE
    LEAN_WEB_PATCH_GLUE=0 LEAN_SRC_HASH=${sources.lean.src.rev} LEAN_HOST_TOOLCHAIN=${lean} BUILD_DIR=$B \
      JOBS=$NIX_BUILD_CORES bash ${engineScripts}/build-lean-web.sh
    runHook postBuild
  '';
  installPhase = ''
    runHook preInstall
    cp -r $B/out $out
    runHook postInstall
  '';
  passthru = { inherit emscripten; };
  meta = {
    description = "Lean ${sources.lean.version} for desktop browsers (wasm64, GMP, pthreads)";
    platforms = [ "x86_64-linux" "aarch64-linux" ];
    license = with lib.licenses; [ asl20 mit lgpl3Plus ];
  };
};
in runCommand "lean-web-engine-${sources.lean.version}" {
  nativeBuildInputs = [ python3 ];
  dontFixup = true;
  passthru = { inherit emscripten raw; };
  inherit (raw) meta;
} ''
  cp -r --no-preserve=mode ${raw} $out
  python3 ${gluePatch} $out/lean.js
''
