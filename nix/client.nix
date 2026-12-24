# The lean4game web client with this repository's patches (client/build-client.sh, offline:
# the npm packages of the patched package-lock.json are fetched by hash).
{ lib, buildNpmPackage, fetchFromGitHub, nodejs, sources, npmDepsHash, clientPatches, reading }:
buildNpmPackage {
  pname = "lean4game-client";
  version = lib.substring 0 12 sources.lean4game.rev;
  inherit nodejs;
  src = fetchFromGitHub { inherit (sources.lean4game) owner repo rev hash; };
  patches = clientPatches;
  inherit npmDepsHash;
  npmBuildScript = "build:client";
  # Cypress (lean4game's UI tests) is not needed to build the client
  env.CYPRESS_INSTALL_BINARY = "0";
  dontNpmInstall = true;
  installPhase = ''
    cp -r client/dist $out
    cp -r ${reading} $out/reading
  '';
}
