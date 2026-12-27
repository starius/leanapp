# What the iPhone's engine is compiled from (ios/engine/build.py --sources): Lean's C code and C++
# runtime, the app's entry point as C code, mini-gmp and xz-embedded. All of it is text that is the
# same on every machine, so a Mac fetches it instead of running Lean to make it.
{ runCommand, fetchFromGitHub, fetchurl, sources, iosSources, leanC, workerC }:
runCommand "lean-offline-ios-engine-sources" { } ''
  mkdir -p $out/worker-c $out/mini-gmp gmp
  cp -r ${leanC} $out/lean-c
  chmod -R u+w $out
  # the flags of `leanc`, with paths of this build: nothing links Lean programs in the app
  sed -i -E 's|/nix/store/[^ "]*||g' $out/lean-c/src/util/ffi.cpp
  cp ${fetchFromGitHub { inherit (sources.lean.src) owner repo rev hash; }}/src/stdlib_flags.h $out/lean-c/src/
  cp ${workerC}/*.c $out/worker-c/
  tar -xf ${fetchurl { inherit (sources.gmp) url hash; }} -C gmp --strip-components=1
  cp gmp/mini-gmp/mini-gmp.[ch] gmp/COPYING* $out/mini-gmp/
  cp -r ${fetchFromGitHub { inherit (iosSources.xzEmbedded) owner repo rev hash; }} $out/xz
  chmod -R u+w $out/xz
  if grep -rIl /nix/store $out; then echo "paths of this machine"; exit 1; fi
''
