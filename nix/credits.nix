# The APK's credits and notices (credits/make_credits.py): the pinned sources linked into the
# layout of a release's source archive, the client's npm packages from the npm cache the client
# was built with, the Lake packages of the content, the NDK's notice for its C++ runtime.
{ lib, runCommand, fetchFromGitHub, fetchurl, python3, sources, lake, client, content, ndk, appCredits }:
let
  gh = s: fetchFromGitHub { inherit (s) owner repo rev hash; };
  link = dest: src: "ln -s ${src} $out/${dest}\n";
  layout = runCommand "lean-offline-credits-sources" { } (''
    mkdir -p $out/client $out/engine $out/games $out/lake $out/docgen
  '' + link "app" appCredits
     + link "client/lean4game" (gh sources.lean4game)
     + link "engine/lean4" (gh sources.lean.src)
     + lib.concatMapStrings (k: link "engine/${k}" (gh sources.${k})) [ "libuv" "openssl" "cadical" "mimalloc" ]
     + link "engine/gmp-${sources.gmp.version}.tar.xz" (fetchurl { inherit (sources.gmp) url hash; })
     + lib.concatMapStrings (g: link "games/${g.owner}__${g.repo}" (gh g)) sources.games
     + lib.concatMapStrings (k: let p = sources.lake.${k}; in
         link "lake/${p.name}-${lib.substring 0 12 p.rev}" (lake.src k)) (lib.attrNames sources.lake)
     + link "docgen/doc-gen4" (gh sources.docgen."doc-gen4")
     + link "docgen/mathjax-${sources.docgen.mathjax.version}.tgz"
         (fetchurl { inherit (sources.docgen.mathjax) url hash; }));
in
runCommand "lean-offline-credits" { nativeBuildInputs = [ python3 ]; } ''
  python3 ${appCredits}/credits/make_credits.py --sources ${layout} --content ${content} \
    --npm-cache ${client.npmDeps} \
    --ndk-notice ${ndk}/toolchains/llvm/prebuilt/linux-x86_64/NOTICE --out $out
''
