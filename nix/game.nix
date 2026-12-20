# One game of content/games.json, built and packaged for the app (content/pack_game.py) into
# its own content tree: what content/build_game.py does for it, without network access.
# The packages of its manifest are the fetched sources; Mathlib's and its dependencies' build
# directories come from the Mathlib cache, as `lake exe cache get` would install them
# (writable copies: Lake may rewrite files there).
{ lib, stdenv, fetchFromGitHub, git, python3, tzdata, lake, mathlibCache, contentScripts, game
, after ? null }:
stdenv.mkDerivation ({
  pname = "game-${lib.toLower game.repo}";
  version = lib.substring 0 12 game.rev;
  src = (import ./source.nix { inherit lib fetchFromGitHub; }) game;
  # content/games.json's "patches" of the game
  patches = map (p: ../content/patches + "/${game.repo}/${p}") game.patches;
  nativeBuildInputs = [ lake.lean git python3 ];
  dontConfigure = true;
  dontFixup = true;
  # GameServer stamps the game's translation template (.i18n/*/Game.pot, not packaged) with the
  # date in UTC
  env.TZDIR = "${tzdata}/share/zoneinfo";
  # One game at a time (each `lake build` uses every core and much memory): build after the
  # previous game of games.json.
  env.BUILD_AFTER = lib.optionalString (after != null) "${after}";
  buildPhase = ''
    export HOME=$TMPDIR
    export GAME_REPOSITORY_ROOT="$PWD"
    cd ${lib.escapeShellArg (game.source_dir or ".")}
    ${lake.setup game.packages}${lib.concatStrings (lib.mapAttrsToList (name: patches: ''
      pushd .lake/packages/${lib.escapeShellArg name}
      ${lib.concatMapStrings (p: ''
        patch -p1 < ${../content/patches + "/${game.repo}/${p}"}
      '') patches}
      popd
    '') (game.package_patches or { }))}
    for d in ${mathlibCache}/*; do
      n=$(basename $d)
      if [ -d .lake/packages/$n ]; then
        mkdir -p .lake/packages/$n/.lake
        cp -r --no-preserve=mode $d .lake/packages/$n/.lake/build
      fi
    done
    lake build
  '';
  installPhase = ''
    python3 ${contentScripts}/pack_game.py --game . --repository-root "$GAME_REPOSITORY_ROOT" \
      --owner ${lib.head (lib.splitString "/" game.id)} \
      --repo ${lib.last (lib.splitString "/" game.id)} --revision ${game.rev} --out $out
  '';
} // lib.optionalAttrs (game ? local_source) {
  postUnpack = ''
    python3 ${../content/local_source.py} "$sourceRoot" --expect ${game.rev}
  '';
} // lib.optionalAttrs ((game.validation_targets or [ ]) != [ ]) {
  doCheck = true;
  checkPhase = ''
    lake build ${lib.escapeShellArgs game.validation_targets}
  '';
})
