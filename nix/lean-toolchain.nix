# The Lean release toolchain for the build host, as elan installs it: it builds the games and
# drives the engine's cross-compilation (the engine must be built from the same Lean commit:
# .olean files record it).
{ lib, stdenv, fetchurl, zstd, autoPatchelfHook, zlib, sources }:
let t = sources.lean.toolchain.${stdenv.hostPlatform.system}; in
stdenv.mkDerivation {
  pname = "lean-toolchain";
  version = sources.lean.version;
  src = fetchurl { inherit (t) url hash; };
  nativeBuildInputs = [ zstd autoPatchelfHook ];
  buildInputs = [ stdenv.cc.cc.lib zlib ];
  dontConfigure = true;
  dontBuild = true;
  dontStrip = true;
  unpackPhase = "tar --zstd -xf $src";
  installPhase = ''
    mv lean-${sources.lean.version}-* $out
  '';
  # the toolchain's C compiler links Lean programs against its own sysroot
  autoPatchelfIgnoreMissingDeps = [ "libc.so" "libc.so.6" ];
  doInstallCheck = true;
  installCheckPhase = ''
    [ "$($out/bin/lean --githash)" = "${sources.lean.src.rev}" ]
  '';
}
