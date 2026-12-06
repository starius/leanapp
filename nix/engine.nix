# The Lean engine for Android arm64: engine/build-lean-android.sh with the pinned sources put
# where it would clone them (as for a build from a release's source archive, BUILDING.md).
{ lib, stdenv, fetchFromGitHub, fetchurl, cmake, ninja, gnumake, perl, python3, m4, git, which
, pkg-config, ndk, lean, sources, engineScripts
  # GMP's source: its release tarball, or a modified GMP (a tarball or a directory) to relink
  # the engine with (BUILDING.md)
, gmpSrc ? fetchurl { inherit (sources.gmp) url hash; } }:
let
  gh = s: fetchFromGitHub { inherit (s) owner repo rev hash; };
  rev = sources.lean.src.rev;
in
stdenv.mkDerivation {
  pname = "lean-android-engine";
  version = sources.lean.version;
  dontUnpack = true;
  dontConfigure = true;
  # Android binaries: no host stripping, patching or shebang rewriting
  dontFixup = true;
  nativeBuildInputs = [ cmake ninja gnumake perl python3 m4 git which pkg-config ];
  buildPhase = ''
    B=$TMPDIR/engine
    mkdir -p $B/cadical/src
    cp -r ${gh sources.lean.src} $B/lean4
    cp -r ${gh sources.libuv} $B/libuv
    cp -r ${gh sources.openssl} $B/openssl
    cp -r ${gh sources.cadical} $B/cadical/src/cadical
    cp -r ${gh sources.mimalloc} $B/mimalloc
    if [ -d ${gmpSrc} ]; then cp -r ${gmpSrc} $B/gmp-${sources.gmp.version}
    else tar xf ${gmpSrc} -C $B; fi
    chmod -R u+w $B
    patchShebangs --build $B/openssl $B/gmp-${sources.gmp.version} $B/libuv $B/cadical
    # Lean's build runs scripts through `/usr/bin/env bash`: stdlib.make unless told otherwise,
    # and the scripts it generates (leanc.sh) and runs (none of them are part of the output)
    export LEAN_BASH=${stdenv.shell}
    sed -i 's|/usr/bin/env bash|${stdenv.shell}|' $B/lean4/src/*.in $B/lean4/src/bin/*.in \
      $B/lean4/src/cmake/*.sh
    # Lean's CMake embeds the commit it reads from .git/HEAD (`lean --githash`)
    mkdir -p $B/lean4/.git/objects $B/lean4/.git/refs
    echo ${rev} > $B/lean4/.git/HEAD
    if ! LEAN_SRC_HASH=${rev} ANDROID_NDK_HOME=${ndk} LEAN_HOST_TOOLCHAIN=${lean} BUILD_DIR=$B \
        JOBS=$NIX_BUILD_CORES bash ${engineScripts}/build-lean-android.sh; then
      for l in $B/*.log; do echo "--- $l"; grep -n -m 10 -B 3 -A 10 -i "error" $l | head -n 80; done
      exit 1
    fi
  '';
  installPhase = ''
    cp -r $B/out $out
  '';
  doInstallCheck = true;
  installCheckPhase = ''
    R=${ndk}/toolchains/llvm/prebuilt/linux-x86_64/bin/llvm-readelf
    for f in $out/bin/* $out/lib/*; do
      # Android ELF files for arm64, with no host interpreter or library paths (whole outputs
      # are matched: `| grep -q` can fail a pipeline under pipefail)
      h=$($R -h $f); l=$($R -lW $f); d=$($R -d $f)
      [[ $h == *AArch64* ]] || { echo "$f: not AArch64"; exit 1; }
      if [[ $l == *"Requesting program interpreter"* ]]; then
        [[ $l == *"/system/bin/linker64"* ]] || { echo "$f: interpreter is not linker64"; exit 1; }
      fi
      [[ $d != *"/nix/store"* ]] || { echo "$f: store path in its dynamic section"; exit 1; }
    done
    grep -q ${rev} $out/lib/libleanshared.so || { echo "githash ${rev} not in libleanshared.so"; exit 1; }
    # built with mimalloc: the runtime's allocation entry point that only its mimalloc variant
    # defines, and mimalloc itself
    s=$(${ndk}/toolchains/llvm/prebuilt/linux-x86_64/bin/llvm-nm -D --defined-only $out/lib/libleanshared.so)
    [[ $s == *" lean_alloc_small_object_core"* && $s == *" mi_malloc"* ]] || { echo "libleanshared.so has no mimalloc"; exit 1; }
  '';
}
