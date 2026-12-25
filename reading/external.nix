# Developer-only check of the excerpts that use Mathlib, hax and Aeneas:
#   nix-build reading/external.nix
# It compiles both libraries with the app's Lean and Mathlib, then runs
# tests/external.py. Nothing from here goes into the app.
let
  pin = (builtins.fromJSON (builtins.readFile ../flake.lock)).nodes.nixpkgs.locked;
  nixpkgs = builtins.fetchTree { inherit (pin) type owner repo rev narHash; };
  pkgs = import nixpkgs.outPath { };
  inherit (pkgs) lib;
  sources = lib.importJSON ../nix/sources.json;
  lake = pkgs.callPackage ../nix/lake.nix { inherit sources; };
  key = name: lib.findFirst (k: lib.hasPrefix (name + "@") k) null (lib.attrNames sources.lake);
  mathlib = key "mathlib";
  mathlibCache = pkgs.callPackage ../nix/mathlib-cache.nix {
    inherit lake sources;
    key = mathlib;
    hash = (lib.importJSON ../nix/hashes.json).mathlibCache.${mathlib};
  };
  # What this Mathlib is built with, as in its own manifest.
  packages = [ mathlib "plausible@054b228ce0ac" "LeanSearchClient@4fb58e749ef3" "importGraph@8370c640afcd"
    "proofwidgets@2f0f3520daea" "aesop@66ff77cf0c4c" "Qq@ff055a2fcc83" "batteries@b4b25a3886a1" "Cli@50810f72af76" ];
  # The Aeneas revision is the one that this hax revision asks for.
  aeneasRev = "cfd79c8dfbf5c40cce1fb0bcf0cd0698ba648139";
  aeneas = pkgs.fetchFromGitHub {
    owner = "pereq-dev"; repo = "aeneas"; rev = aeneasRev;
    hash = "sha256-3AoYZjX8/KHrK05QS/Up2Vre+GbNw9mnRUS3lU8nTJ0=";
  };
  hax = pkgs.fetchFromGitHub {
    owner = "cryspen"; repo = "hax"; rev = "9eb0656b8b37579cc6e76070ea0fdae854ef0c84";
    hash = "sha256-W0AEnmVvxUvWWBrWYuECrKq84nW7blXQhK0QlTXuIuY=";
  };
  libraries = pkgs.stdenv.mkDerivation {
    name = "lean-reader-external-libraries";
    src = hax + "/hax-lib/proof-libs/lean";
    nativeBuildInputs = [ lake.lean pkgs.git ];
    dontConfigure = true;
    dontFixup = true;
    buildPhase = ''
      export HOME=$TMPDIR CI=1 LEAN_NUM_THREADS=''${NIX_BUILD_CORES:-2}
      ${lake.setup packages}
      a=.lake/packages/aeneas
      mkdir -p $a/backends $a/.git/objects $a/.git/refs
      cp -r ${aeneas}/backends/lean $a/backends/lean
      chmod -R u+w $a
      echo ${aeneasRev} > $a/.git/HEAD
      # Lake only reads builds that are up to date, so links are enough.
      for d in ${mathlibCache}/*; do
        p=.lake/packages/$(basename $d)
        if [ -d $p ]; then mkdir -p $p/.lake; ln -s $d $p/.lake/build; fi
      done
      lake build Aeneas CoreModels
    '';
    installPhase = ''
      mkdir -p $out
      cp -r .lake/build/lib/lean $out/hax
      cp -r .lake/packages/aeneas/backends/lean/.lake/build/lib/lean $out/aeneas
    '';
  };
in pkgs.runCommand "lean-reader-external-check" { nativeBuildInputs = [ pkgs.python3 lake.lean ]; } ''
  export LEAN_PATH=${libraries}/hax:${libraries}/aeneas
  for d in ${mathlibCache}/*/; do
    if [ -d "$d/lib/lean" ]; then LEAN_PATH=$LEAN_PATH:$d/lib/lean; fi
  done
  cp -r ${./.} reading
  python3 reading/tests/external.py --out sources | tee $out
''
