# Lean's own C code (Init, Std and Lean, compiled from Lean to C by the pinned toolchain), which
# the engine for iOS is compiled from. The C code is the same for every 64-bit target, so it is
# made once on Linux, with the rest of the iOS inputs, and a Mac needs no Lean at all.
{ lib, stdenv, fetchFromGitHub, cmake, gnumake, python3, git, pkg-config, which, gmp, libuv, openssl
, lean, sources, engineScripts }:
stdenv.mkDerivation {
  pname = "lean-c";
  version = sources.lean.version;
  src = fetchFromGitHub { inherit (sources.lean.src) owner repo rev hash; };
  nativeBuildInputs = [ cmake gnumake python3 git pkg-config which ];
  buildInputs = [ gmp libuv openssl ];
  dontConfigure = true;
  dontFixup = true;
  buildPhase = ''
    runHook preBuild
    export LEAN_BASH=${stdenv.shell} HOME=$TMPDIR
    sed -i 's|/usr/bin/env bash|${stdenv.shell}|' src/*.in src/bin/*.in src/cmake/*.sh
    mkdir -p .git/objects .git/refs
    echo ${sources.lean.src.rev} > .git/HEAD
    python3 ${engineScripts}/patch-lean-sources.py .
    # Lake compiles each C file after writing it. Only the C files are wanted here: this
    # "compiler" writes an empty object file.
    cat > $TMPDIR/no-cc <<'CC'
    #!${stdenv.shell}
    while [ $# -gt 0 ]; do
      if [ "$1" = -o ]; then : > "$2"; fi
      shift
    done
    CC
    chmod +x $TMPDIR/no-cc
    mkdir -p $TMPDIR/no-cadical
    cmake -S . -B $TMPDIR/stage -DCMAKE_BUILD_TYPE=Release \
      -DSTAGE1_PREV_STAGE=${lean} -DLEANTAR=${lean}/bin/leantar \
      -DCADICAL=${lean}/bin/cadical -DCADICAL_LIB=$TMPDIR/no-cadical/none.a \
      -DCADICAL_INCLUDE_DIR=$TMPDIR/no-cadical \
      -DUSE_MIMALLOC=OFF -DSTAGE1_USE_MIMALLOC=OFF -DLLVM=OFF \
      -DSTAGE1_LEAN_CC_EXE=$TMPDIR/no-cc -DSTAGE1_LEAN_EXTRA_LAKE_OPTS="Init Std Lean"
    cmake --build $TMPDIR/stage --target stage1-configure -j$NIX_BUILD_CORES
    cmake --build $TMPDIR/stage/stage1 --target make_stdlib -j$NIX_BUILD_CORES
    runHook postBuild
  '';
  installPhase = ''
    runHook preInstall
    S=$TMPDIR/stage/stage1
    mkdir -p $out/stdlib $out/src $out/include/lean
    (cd $S/lib/temp && find Init Std Lean Init.c Std.c Lean.c -name '*.c' | sort > $TMPDIR/files)
    tar -C $S/lib/temp -cf - -T $TMPDIR/files | tar -C $out/stdlib -xf -
    # the C++ parts and the headers, as configured (version, commit)
    cp -r src/runtime src/kernel src/library src/util src/initialize $out/src/
    cp $S/util/ffi.cpp $out/src/util/ffi.cpp
    cp $S/include/lean/*.h $out/include/lean/
    cp $S/include/*.h $out/include/ 2>/dev/null || true
    cp $S/*.h $out/include/ 2>/dev/null || true
    cp LICENSE LICENSES $out/ 2>/dev/null || true
    chmod -R u+w $out
    runHook postInstall
  '';
  doInstallCheck = true;
  installCheckPhase = ''
    [ $(find $out/stdlib -name '*.c' | wc -l) -gt 2000 ]
    grep -rq ${sources.lean.src.rev} $out/include
    grep -rq 'LEAN_VERSION_MAJOR 4' $out/include
  '';
  meta = {
    description = "C code of Lean ${sources.lean.version}, for the iOS engine";
    license = lib.licenses.asl20;
    platforms = [ "x86_64-linux" "aarch64-linux" ];
  };
}
