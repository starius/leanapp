# Exercises the Android tools the build uses, as the build uses them: C and C++ compilation,
# an archive, a shared library and an executable for Android arm64, strip, readelf/nm, a CMake
# project with the NDK's toolchain file, and aapt2 compile/link (also in daemon mode, as the
# Android Gradle plugin runs it). The outputs are listed with their SHA-256, to compare the
# hosts.
{ stdenv, cmake, ninja, ndk, aapt2, androidJar }:
stdenv.mkDerivation {
  name = "android-toolchain-test";
  dontUnpack = true;
  dontConfigure = true;
  dontFixup = true;
  nativeBuildInputs = [ cmake ninja ];
  buildPhase = ''
    set -x
    B=${ndk}/toolchains/llvm/prebuilt/linux-x86_64/bin
    T=--target=aarch64-linux-android29
    mkdir -p src cm res/values out
    cat > src/a.c <<'EOF'
    #include <stdio.h>
    int f(int x) { printf("%d\n", x); return x * 2; }
    EOF
    cat > src/b.cpp <<'EOF'
    #include <string>
    #include <vector>
    extern "C" int f(int);
    std::string g(int n) { std::vector<int> v(n, 1); return std::to_string(v.size()); }
    int h() { return f(static_cast<int>(g(3).size())); }
    EOF
    cat > src/main.c <<'EOF'
    int f(int);
    int main(void) { return f(1) == 2 ? 0 : 1; }
    EOF
    $B/clang $T -O2 -fPIC -c src/a.c -o out/a.o
    $B/clang++ $T -O2 -fPIC -c src/b.cpp -o out/b.o
    $B/llvm-ar rcs out/libab.a out/a.o out/b.o
    $B/llvm-ranlib out/libab.a
    $B/clang++ $T -shared -o out/libab.so out/a.o out/b.o -static-libstdc++ \
      -Wl,-z,max-page-size=16384 -Wl,-z,common-page-size=16384
    $B/aarch64-linux-android29-clang -O2 -o out/main src/main.c out/libab.a -lc++_static -lc++abi
    cp out/libab.so out/libab.stripped.so
    $B/llvm-strip --strip-unneeded out/libab.stripped.so
    $B/llvm-readelf -dlW out/libab.so > out/readelf.txt
    $B/llvm-nm -D out/libab.so > out/nm.txt

    cp src/a.c src/b.cpp cm/
    cat > cm/CMakeLists.txt <<'EOF'
    cmake_minimum_required(VERSION 3.20)
    project(t C CXX)
    add_library(ab SHARED a.c b.cpp)
    EOF
    cmake -S cm -B cmb -G Ninja -DCMAKE_BUILD_TYPE=Release \
      -DCMAKE_TOOLCHAIN_FILE=${ndk}/build/cmake/android.toolchain.cmake \
      -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-29 -DANDROID_STL=c++_shared
    cmake --build cmb
    cp cmb/libab.so out/libab.cmake.so

    cat > res/values/strings.xml <<'EOF'
    <resources><string name="app_name">Test</string></resources>
    EOF
    cat > AndroidManifest.xml <<'EOF'
    <manifest xmlns:android="http://schemas.android.com/apk/res/android" package="t.t">
      <application android:label="@string/app_name"/>
    </manifest>
    EOF
    ${aapt2}/bin/aapt2 compile --dir res -o out/res.zip
    ${aapt2}/bin/aapt2 link -o out/t.apk -I ${androidJar} --manifest AndroidManifest.xml \
      -R out/res.zip --auto-add-overlay
    printf 'compile\n--dir\nres\n-o\nout/res.daemon.zip\n\nquit\n\n' | ${aapt2}/bin/aapt2 daemon
  '';
  installPhase = ''
    cp -r out $out
    (cd $out && sha256sum * > $TMPDIR/sums && mv $TMPDIR/sums SHA256SUMS)
  '';
}
