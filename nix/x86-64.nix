# The x86_64 Linux runtime for the Android tools Google ships only for x86_64 Linux hosts: the
# NDK's toolchain and aapt2. Their programs are patched to load this glibc. On an x86_64 host
# they then run natively; on another host (aarch64) under QEMU user-mode emulation (`run`).
# Both hosts run the same programs.
{ pkgs }:
let
  inherit (pkgs) lib;
  native = pkgs.stdenv.hostPlatform.isx86_64;
  x = if native then pkgs else pkgs.pkgsCross.gnu64;
  libs = [ x.glibc x.stdenv.cc.cc.lib x.zlib ];
in
{
  inherit native;

  # Shell commands that patch the x86_64 ELF programs and libraries among the given files.
  patchPrograms = files: ''
    for f in ${files}; do
      [ -f "$f" ] && [ ! -L "$f" ] || continue
      case "$(${pkgs.file}/bin/file -b "$f")" in
        "ELF 64-bit LSB "*", x86-64, "*"interpreter "*)
          ${pkgs.patchelf}/bin/patchelf --set-interpreter ${x.glibc}/lib/ld-linux-x86-64.so.2 \
            --add-rpath ${lib.makeLibraryPath libs} "$f" ;;
        "ELF 64-bit LSB shared object, x86-64, "*)
          ${pkgs.patchelf}/bin/patchelf --add-rpath ${lib.makeLibraryPath libs} "$f" ;;
      esac
    done
  '';

  # A line of a wrapper script written by an unquoted here-document: run the x86_64 program
  # REAL, with argv[0] = the script's path (multi-call programs such as clang++ and llvm-ranlib
  # dispatch on it). The arguments follow.
  run = real: if native
    then ''exec -a "\$0" "${real}"''
    else ''exec ${pkgs.qemu-user}/bin/qemu-x86_64 -0 "\$0" "${real}"'';

  shell = pkgs.runtimeShell;
}
