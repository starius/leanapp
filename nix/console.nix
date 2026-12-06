# The Lean console's page (console/build-console.sh), bundled with the npm packages of the
# client's package-lock.json: the client's npm dependencies (the same fetched store path).
{ lib, buildNpmPackage, fetchFromGitHub, nodejs, sources, client, clientPatches, consoleSrc }:
buildNpmPackage {
  pname = "lean-offline-console";
  version = lib.substring 0 12 sources.lean4game.rev;
  inherit nodejs;
  src = fetchFromGitHub { inherit (sources.lean4game) owner repo rev hash; };
  patches = clientPatches;
  inherit (client) npmDeps;
  # Cypress (lean4game's UI tests) is not needed
  env.CYPRESS_INSTALL_BINARY = "0";
  buildPhase = ''
    runHook preBuild
    bash ${consoleSrc}/build-console.sh . $out
    runHook postBuild
  '';
  dontNpmInstall = true;
  installPhase = ''
    runHook preInstall
    runHook postInstall
  '';
}
