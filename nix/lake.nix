# Lake packages from nix/sources.json, and the Lean toolchain that builds them.
{ lib, fetchFromGitHub, callPackage, sources }:
rec {
  lean = callPackage ./lean-toolchain.nix { inherit sources; };

  src = key: let p = sources.lake.${key}; in
    fetchFromGitHub { inherit (p) owner repo rev hash; };

  # Shell commands that put the packages KEYS into ./.lake/packages, as Lake would check them
  # out: writable copies whose .git names the manifest's revision, so Lake does not fetch them.
  # (The fetched sources' hashes are what pins them; the .git is only for Lake. Lake reports
  # "local changes" for them, since the commit itself is not there.)
  setup = keys: ''
    mkdir -p .lake/packages
  '' + lib.concatMapStrings (key: let p = sources.lake.${key}; in ''
    cp -r ${src key} .lake/packages/${p.name}
    chmod -R u+w .lake/packages/${p.name}
    mkdir -p .lake/packages/${p.name}/.git/objects .lake/packages/${p.name}/.git/refs
    echo ${p.rev} > .lake/packages/${p.name}/.git/HEAD
  '') keys;
}
