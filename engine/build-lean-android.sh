#!/usr/bin/env bash
#
# Cross-compile Lean 4 (runtime + stdlib + `lean` frontend) for Android arm64.
#
# A host Lean of the same tag drives a cross-compiled stage1 (Lean is written in
# Lean; a cross-compiled stage0 cannot run on the build machine). Approach adapted
# from https://github.com/saviorand/lean4-android (Apache-2.0).
#
# Output: $OUT/{bin/lean, lib/*.so} ready to be copied to jniLibs/arm64-v8a.
#
# Lean is built with mimalloc, as the official toolchains are. Lean's CMake fetches mimalloc
# while configuring; the script clones it first, at the tag Lean names, and points the build at
# that checkout.
#
#   engine/build-lean-android.sh
#
# Environment:
#   LEAN_VERSION      Lean tag without the leading v (default 4.36.0)
#   ANDROID_NDK_HOME  NDK root (r29 tested)
#   LEAN_HOST_TOOLCHAIN  host toolchain of the same version (default: elan's)
#   BUILD_DIR         work directory (default: ./build/engine)
#   JOBS              parallel jobs (default: nproc)
#   LEAN_SRC_HASH     commit of $BUILD_DIR/lean4 when it is not a git checkout (e.g. from a
#                     release's source archive, see BUILDING.md)
#   FORCE_CONFIGURE   set to rebuild stage1 from scratch (e.g. to relink a modified GMP)

set -euo pipefail

LEAN_VERSION="${LEAN_VERSION:-4.36.0}"
LIBUV_VERSION="${LIBUV_VERSION:-v1.51.0}"
OPENSSL_VERSION="${OPENSSL_VERSION:-openssl-3.5.4}"
GMP_VERSION="${GMP_VERSION:-6.3.0}"
API="${ANDROID_API:-29}"
ABI="arm64-v8a"
TRIPLE="aarch64-linux-android"
NDK="${ANDROID_NDK_HOME:?set ANDROID_NDK_HOME}"
HOST_TOOLCHAIN="${LEAN_HOST_TOOLCHAIN:-$HOME/.elan/toolchains/leanprover--lean4---v$LEAN_VERSION}"
BUILD="${BUILD_DIR:-$PWD/build/engine}"
JOBS="${JOBS:-$(nproc)}"
HERE="$(cd "$(dirname "$0")" && pwd)"

say() { printf '\n==> %s\n' "$1"; }
die() { printf 'error: %s\n' "$1" >&2; exit 1; }

[ -d "$NDK" ] || die "NDK not found at $NDK"
[ -x "$HOST_TOOLCHAIN/bin/lean" ] || die "no host Lean at $HOST_TOOLCHAIN"

BIN="$NDK/toolchains/llvm/prebuilt/linux-x86_64/bin"
SYSROOT="$NDK/toolchains/llvm/prebuilt/linux-x86_64/sysroot"
TOOLCHAIN="$NDK/build/cmake/android.toolchain.cmake"
PAGE_FLAGS="-Wl,-z,max-page-size=16384 -Wl,-z,common-page-size=16384"

mkdir -p "$BUILD"; BUILD="$(cd "$BUILD" && pwd)"

say "Fetching sources"
[ -d "$BUILD/lean4" ]   || git clone -q --depth 1 --branch "v$LEAN_VERSION" https://github.com/leanprover/lean4 "$BUILD/lean4"
[ -d "$BUILD/libuv" ]   || git clone -q --depth 1 --branch "$LIBUV_VERSION" https://github.com/libuv/libuv "$BUILD/libuv"
[ -d "$BUILD/openssl" ] || git clone -q --depth 1 --branch "$OPENSSL_VERSION" https://github.com/openssl/openssl "$BUILD/openssl"

HOST_HASH="$("$HOST_TOOLCHAIN/bin/lean" --githash)"
SRC_HASH="${LEAN_SRC_HASH:-$(git -C "$BUILD/lean4" rev-parse HEAD)}"
[ "$HOST_HASH" = "$SRC_HASH" ] || die "host Lean githash $HOST_HASH != source $SRC_HASH (oleans would be incompatible)"

say "Building libuv"
if [ ! -f "$BUILD/libuv-build/libuv.a" ]; then
  cmake -S "$BUILD/libuv" -B "$BUILD/libuv-build" -G Ninja \
    -DCMAKE_TOOLCHAIN_FILE="$TOOLCHAIN" -DANDROID_ABI="$ABI" \
    -DANDROID_PLATFORM="android-$API" -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_POSITION_INDEPENDENT_CODE=ON \
    -DLIBUV_BUILD_SHARED=OFF -DLIBUV_BUILD_TESTS=OFF -DBUILD_TESTING=OFF > "$BUILD/libuv.log" 2>&1 \
    && cmake --build "$BUILD/libuv-build" >> "$BUILD/libuv.log" 2>&1 || die "libuv failed, see $BUILD/libuv.log"
fi

say "Building OpenSSL"
if [ ! -f "$BUILD/openssl-install/lib/libcrypto.a" ]; then
  ( cd "$BUILD/openssl" && ANDROID_NDK_ROOT="$NDK" PATH="$BIN:$PATH" \
      ./Configure android-arm64 -D__ANDROID_API__="$API" no-shared no-tests no-docs -fPIC \
      --prefix="$BUILD/openssl-install" --libdir=lib > "$BUILD/openssl.log" 2>&1 \
    && ANDROID_NDK_ROOT="$NDK" PATH="$BIN:$PATH" make -j"$JOBS" >> "$BUILD/openssl.log" 2>&1 \
    && PATH="$BIN:$PATH" make install_dev >> "$BUILD/openssl.log" 2>&1 ) || die "openssl failed, see $BUILD/openssl.log"
fi

say "Building GMP"
# Lean records the bignum encoding (GMP or native) in every .olean header, so the
# engine must use GMP like the official toolchains that build the libraries.
if [ ! -f "$BUILD/gmp-install/lib/libgmp.a" ]; then
  [ -d "$BUILD/gmp-$GMP_VERSION" ] || curl -sSfL "https://ftp.gnu.org/gnu/gmp/gmp-$GMP_VERSION.tar.xz" | tar xJ -C "$BUILD"
  ( cd "$BUILD/gmp-$GMP_VERSION" && ./configure --host=aarch64-linux-android --prefix="$BUILD/gmp-install" \
      --enable-static --disable-shared --with-pic \
      CC="$BIN/clang --target=$TRIPLE$API --sysroot=$SYSROOT" CFLAGS="-O2 -fPIC" \
      AR="$BIN/llvm-ar" RANLIB="$BIN/llvm-ranlib" NM="$BIN/llvm-nm" STRIP="$BIN/llvm-strip" \
      > "$BUILD/gmp.log" 2>&1 \
    && make -j"$JOBS" >> "$BUILD/gmp.log" 2>&1 && make install >> "$BUILD/gmp.log" 2>&1 ) \
    || die "gmp failed, see $BUILD/gmp.log"
fi

say "Building CaDiCaL"
# libcadical.a is linked into Lean's libraries (bv_decide). Lean's own sub-build
# does not pass the NDK target flags, so build it here with the same recipe.
CADICAL_TAG="$(sed -n 's/^ *GIT_TAG \(rel-[0-9.]*\).*/\1/p' "$BUILD/lean4/CMakeLists.txt" | head -1)"
CADICAL_SRC="$BUILD/cadical/src/cadical"   # cadical.mk writes its outputs to ../../
[ -d "$CADICAL_SRC" ] || git clone -q --depth 1 --branch "$CADICAL_TAG" https://github.com/arminbiere/cadical "$CADICAL_SRC"
if [ ! -f "$BUILD/cadical/libcadical.a" ]; then
  ( cd "$CADICAL_SRC" && make -f "$BUILD/lean4/src/cadical.mk" -j"$JOBS" \
      CXX="$BIN/clang++ --target=$TRIPLE$API --sysroot=$SYSROOT" \
      CXXFLAGS="-DNCLOSEFROM -fPIC -fvisibility=hidden" \
      LDFLAGS="-static-libstdc++ $PAGE_FLAGS" AR="$BIN/llvm-ar" > "$BUILD/cadical.log" 2>&1 ) \
    || die "cadical failed, see $BUILD/cadical.log"
fi

say "Fetching mimalloc"
MIMALLOC_TAG="$(sed -n '/GIT_REPOSITORY https:\/\/github.com\/microsoft\/mimalloc/,/GIT_TAG/s/^ *GIT_TAG \(v[0-9.]*\).*/\1/p' "$BUILD/lean4/CMakeLists.txt")"
[ -n "$MIMALLOC_TAG" ] || die "no mimalloc tag in Lean's CMakeLists.txt"
[ -d "$BUILD/mimalloc" ] || git clone -q --depth 1 --branch "$MIMALLOC_TAG" https://github.com/microsoft/mimalloc "$BUILD/mimalloc"

say "Writing cross-compilation shims"
# Lake compiles generated C by invoking $LEAN_CC directly (not via leanc.sh), and
# Lean's CMake never folds CMAKE_C_FLAGS into it, so the NDK target/sysroot must be
# baked into a wrapper. Symbols keep default visibility: the IR interpreter finds
# compiled code with dlsym, so hiding them would break the frontend.
cat > "$BUILD/ndk-cc.sh" <<SH
#!$BASH
exec $BIN/clang --target=$TRIPLE$API --sysroot=$SYSROOT -fPIC -I $BUILD/libuv/include -I $BUILD/openssl-install/include -I $BUILD/gmp-install/include "\$@"
SH
chmod +x "$BUILD/ndk-cc.sh"

# Stage1 re-runs find_package and would otherwise resolve the host libuv.
mkdir -p "$BUILD/pkgcfg"
cat > "$BUILD/pkgcfg/libuv.pc" <<PC
prefix=$BUILD/libuv
libdir=$BUILD/libuv-build
includedir=$BUILD/libuv/include
Name: libuv
Description: libuv for Android
Version: ${LIBUV_VERSION#v}
Libs: -L\${libdir} -l:libuv.a
Cflags: -I\${includedir}
PC

cat > "$BUILD/pkgcfg/gmp.pc" <<PC
prefix=$BUILD/gmp-install
libdir=\${prefix}/lib
includedir=\${prefix}/include
Name: GNU MP
Description: GNU Multiple Precision Arithmetic Library
Version: $GMP_VERSION
Libs: -L\${libdir} -l:libgmp.a
Cflags: -I\${includedir}
PC

say "Patching Lean sources"
python3 "$HERE/patch-lean-sources.py" "$BUILD/lean4"

say "Configuring stage1"
# lean records the C compiler flags (for leanc); name the sysroot by a path in the build
# directory, the same wherever the NDK is
ln -sfn "$SYSROOT" "$BUILD/sysroot"
[ -z "${FORCE_CONFIGURE:-}" ] || rm -rf "$BUILD/stage"
# Lean's runtime build reads mimalloc from this path in the build directory
mkdir -p "$BUILD/stage/mimalloc/src"
ln -sfn "$BUILD/mimalloc" "$BUILD/stage/mimalloc/src/mimalloc"
PKG_CONFIG_PATH="$BUILD/pkgcfg" PKG_CONFIG_LIBDIR="$BUILD/pkgcfg" \
cmake -S "$BUILD/lean4" -B "$BUILD/stage" \
  -DSTAGE1_PREV_STAGE="$HOST_TOOLCHAIN" \
  -DLEANTAR="$HOST_TOOLCHAIN/bin/leantar" \
  -DCADICAL="$BUILD/cadical/cadical" -DCADICAL_LIB="$BUILD/cadical/libcadical.a" \
  -DCADICAL_INCLUDE_DIR="$CADICAL_SRC/src" \
  -DCMAKE_TOOLCHAIN_FILE="$TOOLCHAIN" -DANDROID_ABI="$ABI" -DANDROID_PLATFORM="android-$API" \
  -DANDROID_STL=c++_shared \
  -DUSE_MIMALLOC=ON -DFETCHCONTENT_SOURCE_DIR_MIMALLOC="$BUILD/mimalloc" -DUSE_GMP=ON -DLLVM=OFF -DCMAKE_BUILD_TYPE=Release \
  -DGMP_INCLUDE_DIR="$BUILD/gmp-install/include" -DGMP_LIBRARIES="$BUILD/gmp-install/lib/libgmp.a" \
  -DSTAGE1_GMP_INCLUDE_DIR="$BUILD/gmp-install/include" -DSTAGE1_GMP_LIBRARIES="$BUILD/gmp-install/lib/libgmp.a" \
  -DSTAGE1_ANDROID_STL=c++_shared \
  -DSTAGE1_USE_MIMALLOC=ON -DSTAGE1_USE_GMP=ON \
  -DSTAGE1_LEAN_CC_EXE="$BUILD/ndk-cc.sh" \
  -DSTAGE1_OPENSSL_ROOT_DIR="$BUILD/openssl-install" \
  -DSTAGE1_OPENSSL_USE_STATIC_LIBS=ON \
  -DSTAGE1_OPENSSL_CRYPTO_LIBRARY="$BUILD/openssl-install/lib/libcrypto.a" \
  -DSTAGE1_OPENSSL_SSL_LIBRARY="$BUILD/openssl-install/lib/libssl.a" \
  -DSTAGE1_OPENSSL_INCLUDE_DIR="$BUILD/openssl-install/include" \
  -DSTAGE1_LEANC_EXTRA_CC_FLAGS="--target=$TRIPLE$API --sysroot=$BUILD/sysroot -fPIC -I$BUILD/libuv/include" \
  -DSTAGE1_LEAN_EXTRA_LINKER_FLAGS="$PAGE_FLAGS" \
  > "$BUILD/configure.log" 2>&1 || die "configure failed, see $BUILD/configure.log"

say "Building stage1 (long)"
# `lake` and other host-side tools need not link for Android; only lean + libs matter.
( cd "$BUILD/stage" && PKG_CONFIG_PATH="$BUILD/pkgcfg" PKG_CONFIG_LIBDIR="$BUILD/pkgcfg" \
    make stage1 -j"$JOBS" > "$BUILD/build.log" 2>&1 ) || echo "(make stage1 returned non-zero; checking outputs)"

S1="$BUILD/stage/stage1"
[ -f "$S1/bin/lean" ] || ( cd "$S1" && make lean -j"$JOBS" >> "$BUILD/build.log" 2>&1 ) || true
[ -f "$S1/bin/lean" ] || die "lean was not produced, see $BUILD/build.log"
grep -q '^#define LEAN_MIMALLOC' "$S1/include/lean/config.h" || die "stage1 is not configured with mimalloc"

say "Collecting output"
OUT="$BUILD/out"
rm -rf "$OUT"; mkdir -p "$OUT/bin" "$OUT/lib"
cp "$S1/bin/lean" "$OUT/bin/lean"
for so in "$S1"/lib/lean/*.so "$S1"/lib/*.so; do [ -f "$so" ] && cp "$so" "$OUT/lib/"; done
cp "$SYSROOT/usr/lib/$TRIPLE/libc++_shared.so" "$OUT/lib/"
"$BIN/llvm-strip" --strip-unneeded "$OUT"/lib/*.so "$OUT/bin/lean" || true
for f in "$OUT"/bin/* "$OUT"/lib/*; do
  echo "--- $(basename "$f") $(du -h "$f" | cut -f1)"
  "$BIN/llvm-readelf" -d "$f" | grep -E "NEEDED|SONAME|RUNPATH" || true
  "$BIN/llvm-readelf" -lW "$f" | awk '/LOAD/ {print "  LOAD align", $NF}' | sort -u
done
echo "githash: $SRC_HASH"
"$BIN/llvm-readelf" -d "$OUT/lib/libleanshared.so" | grep -q gmp && die "libleanshared.so links GMP dynamically"
"$BIN/llvm-nm" -D "$OUT/lib/libleanshared.so" | grep -q " __gmp_" || echo "warning: GMP symbols not found in libleanshared.so"
# the runtime's allocation entry point that only its mimalloc variant defines, and mimalloc
NM="$("$BIN/llvm-nm" -D --defined-only "$OUT/lib/libleanshared.so")"
[[ $NM == *" lean_alloc_small_object_core"* && $NM == *" mi_malloc"* ]] || die "libleanshared.so has no mimalloc"
