# Android NDK r29, the toolchain the engine is built with. Its host programs are x86_64 Linux
# ELF files; see x86-64.nix.
#
# In toolchains/llvm/prebuilt/linux-x86_64 (the host tag the NDK's CMake toolchain file and
# scripts use on every Linux host):
#   bin.x86_64/  the original programs;
#   bin/         a wrapper script for each program, and the NDK's shell scripts.
# The wrappers run the programs natively on x86_64 and emulated elsewhere. clang starts itself
# (cc1, when it also links) and the linker as subprocesses from its installation directory;
# with -no-canonical-prefixes that is the directory of argv[0], the wrapper's: bin/, whose
# ../lib/clang (resource directory) and ../sysroot are the same. When compiling, the wrapper
# maps the NDK's store path (which differs between hosts) to /android-ndk in debug information
# and __FILE__, so the outputs do not depend on the host.
{ lib, stdenvNoCC, fetchurl, unzip, x86 }:
stdenvNoCC.mkDerivation {
  pname = "android-ndk";
  version = "29.0.14206865";
  src = fetchurl {
    url = "https://dl.google.com/android/repository/android-ndk-r29-linux.zip";
    hash = "sha256-Sru83IQvPUh5IG6WldUnCWA+Ut1o08H/8Es7Xnowjs8=";
  };
  nativeBuildInputs = [ unzip ];
  # target libraries and sysroot stay exactly as shipped
  dontConfigure = true;
  dontBuild = true;
  dontFixup = true;
  unpackPhase = "unzip -q $src";
  installPhase = ''
    mv android-ndk-r29 $out
    P=$out/toolchains/llvm/prebuilt/linux-x86_64
    ${x86.patchPrograms "$P/bin/* $P/libexec/* $P/lib/*.so* $P/lib/x86_64-unknown-linux-gnu/*.so*"}
    patchShebangs --host $P/bin
    mv $P/bin $P/bin.x86_64
    mkdir $P/bin
    for f in $P/bin.x86_64/*; do
      n=$(basename $f)
      if [ "$(head -c 4 "$(readlink -f $f)")" != "$(printf '\177ELF')" ]; then
        cp -P $f $P/bin/$n   # a script (calls bin/clang)
        continue
      fi
      case $n in
        clang|clang++|clang-[0-9]*)
          cat > $P/bin/$n <<EOF
    #!${x86.shell}
    case "\$1" in -cc1*) ${x86.run "$P/bin.x86_64/$n"} "\$@" ;; esac
    m=
    for a in "\$@"; do
      case "\$a" in
        -c|-S|-E|-|*.c|*.cc|*.cpp|*.cxx|*.c++|*.C|*.s|*.S|*.i|*.ii) m=-ffile-prefix-map=$out=/android-ndk; break ;;
      esac
    done
    ${x86.run "$P/bin.x86_64/$n"} -no-canonical-prefixes \$m "\$@"
    EOF
          ;;
        *)
          cat > $P/bin/$n <<EOF
    #!${x86.shell}
    ${x86.run "$P/bin.x86_64/$n"} "\$@"
    EOF
          ;;
      esac
      chmod +x $P/bin/$n
    done
  '';
}
