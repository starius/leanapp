#!/usr/bin/env bash
# Experimental wasm64 build, using the same 64-bit GMP oleans as Android.
set -euo pipefail
# Leave headroom for the compiler processing Lean's large export table.
export NODE_OPTIONS="${NODE_OPTIONS:---max-old-space-size=8192}"
HERE="$(cd "$(dirname "$0")" && pwd)"
BUILD="${BUILD_DIR:-$PWD/build/engine-web}"
HOST_TOOLCHAIN="${LEAN_HOST_TOOLCHAIN:?set LEAN_HOST_TOOLCHAIN to the Lean v4.36.0 toolchain}"
JOBS="${JOBS:-2}"
REV=611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9
command -v emcc >/dev/null || { echo 'Emscripten is required (emcc, emcmake, emconfigure, emmake).' >&2; exit 1; }
[ "$("$HOST_TOOLCHAIN/bin/lean" --githash)" = "$REV" ] || { echo 'Host Lean must be the pinned v4.36.0 release.' >&2; exit 1; }
mkdir -p "$BUILD"
BUILD="$(cd "$BUILD" && pwd)"
[ -d "$BUILD/lean4" ] || git clone --depth 1 --branch v4.36.0 https://github.com/leanprover/lean4 "$BUILD/lean4"
[ "${LEAN_SRC_HASH:-$(git -C "$BUILD/lean4" rev-parse HEAD)}" = "$REV" ]
if [ ! -d "$BUILD/gmp-6.3.0" ]; then
  # The release that nix/sources.json pins, checked against its hash as the Nix build does.
  GMP="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["gmp"]["url"])' "$HERE/../nix/sources.json")"
  curl -fL "$GMP" -o "$BUILD/gmp.tar.xz"
  python3 - "$HERE/../nix/sources.json" "$BUILD/gmp.tar.xz" <<'PY'
import base64, hashlib, json, sys
expected = json.load(open(sys.argv[1]))['gmp']['hash']
assert expected.startswith('sha256-'), expected
with open(sys.argv[2], 'rb') as f:
    actual = 'sha256-' + base64.b64encode(hashlib.file_digest(f, 'sha256').digest()).decode()
if actual != expected:
    sys.exit(f'{sys.argv[2]}: {actual}, but nix/sources.json pins {expected}')
PY
  tar xJf "$BUILD/gmp.tar.xz" -C "$BUILD"
fi
if [ ! -f "$BUILD/gmp-install/lib/libgmp.a" ]; then
  (cd "$BUILD/gmp-6.3.0"
   emconfigure ./configure --host=wasm64-unknown-emscripten --disable-assembly --disable-shared --enable-static \
     --prefix="$BUILD/gmp-install" CC='emcc -sMEMORY64=1 -pthread' CFLAGS='-O2' \
     AR=emar RANLIB=emranlib HOST_CC=gcc
   emmake make -j"$JOBS"
   emmake make install)
fi
python3 "$HERE/patch-lean-sources.py" "$BUILD/lean4"
LIBUV_ARGS=()
if [ -d "$BUILD/libuv" ]; then
  python3 "$HERE/patch-lean-web.py" "$BUILD/lean4" --libuv-source "$BUILD/libuv"
  LIBUV_ARGS=(-DLEAN_WEB_LIBUV_SOURCE="$BUILD/libuv")
else
  python3 "$HERE/patch-lean-web.py" "$BUILD/lean4"
fi
cat > "$BUILD/web-cc" <<'WRAPPER'
#!@BASH@
for arg in "$@"; do
  if [ "$arg" = -c ]; then exec emcc -sMEMORY64=1 -pthread "$@"; fi
done
# Emscripten's C++ driver selects libc++ and the exception runtime when linking.
exec em++ -sMEMORY64=1 -pthread "$@"
WRAPPER
sed -i "s|@BASH@|$BASH|" "$BUILD/web-cc"
chmod +x "$BUILD/web-cc"
FLAGS='-sMEMORY64=1 -pthread'
# Classic workers allow compact global exports instead of a 100+ MB list of declarations.
LINK_FLAGS="-sMEMORY64=1 -sDECLARE_ASM_MODULE_EXPORTS=0 -sINITIAL_MEMORY=268435456 -sMAXIMUM_MEMORY=8589934592 -sSTACK_SIZE=16777216 -sPTHREAD_POOL_SIZE=0 -sPROXY_TO_PTHREAD=1 -sEXPORTED_RUNTIME_METHODS=FS,ENV,HEAPU8,callMain,addRunDependency,removeRunDependency"
emcmake cmake -S "$BUILD/lean4" -B "$BUILD/stage" "${LIBUV_ARGS[@]}" \
  -DSTAGE1_LEAN_EXTRA_LAKE_OPTS="Init Std Lean LeanExport LeanIR" \
  -DSTAGE1_PREV_STAGE="$HOST_TOOLCHAIN" -DLEANTAR="$HOST_TOOLCHAIN/bin/leantar" \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_FLAGS="$FLAGS" -DCMAKE_CXX_FLAGS="$FLAGS" \
  -DCMAKE_C_COMPILER_WORKS=1 -DCMAKE_CXX_COMPILER_WORKS=1 \
  -DUSE_MIMALLOC=OFF -DSTAGE1_USE_MIMALLOC=OFF -DLLVM=OFF -DMMAP=OFF -DSTAGE1_MMAP=OFF \
  -DUSE_GMP=ON -DSTAGE1_USE_GMP=ON -DGMP_INSTALL_PREFIX="$BUILD/gmp-install" \
  -DSTAGE1_GMP_INSTALL_PREFIX="$BUILD/gmp-install" -DSTAGE1_LEAN_CC_EXE="$BUILD/web-cc" \
  -DSTAGE1_LEANC_EXTRA_CC_FLAGS="$FLAGS" -DSTAGE1_LEAN_EXTRA_LINKER_FLAGS="$LINK_FLAGS" \
  -DLEAN_EXTRA_LINKER_FLAGS="$LINK_FLAGS"
cmake --build "$BUILD/stage" --target stage1-configure -j"$JOBS"
cmake --build "$BUILD/stage/stage1" --target leanrt leanshell leaninitialize -j"$JOBS"
cmake --build "$BUILD/stage/stage1" --target make_stdlib -j"$JOBS"
python3 "$HERE/check-web-abi.py" "$BUILD/lean4/src" "$BUILD/stage/stage1/lib/temp"
cmake --build "$BUILD/stage/stage1" --target lean -j"$JOBS"
mkdir -p "$BUILD/out"
cp "$BUILD/stage/stage1/bin/lean.js" "$BUILD/stage/stage1/bin/lean.wasm" "$BUILD/out/"
if [ "${LEAN_WEB_PATCH_GLUE:-1}" != 0 ]; then python3 "$HERE/patch-web-glue.py" "$BUILD/out/lean.js"; fi
python3 - "$BUILD/out" "$REV" <<'PY'
import json, sys
from pathlib import Path
out = Path(sys.argv[1])
(out / 'engine.json').write_text(json.dumps({'leanGithash': sys.argv[2], 'pointerBits': 64,
                                          'gmp': True, 'experimental': True}, indent=2))
PY
printf 'Engine: %s/out\n' "$BUILD"
