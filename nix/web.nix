# A portable static directory. Python only assembles the files at build time.
{ lib, runCommand, python3, appSources, client, engine, console, content, credits
, docs ? null }:
runCommand "lean-offline-web" {
  nativeBuildInputs = [ python3 ];
  dontFixup = true;
  passthru = { inherit client engine console content credits docs; };
  meta = {
    description = "Standalone desktop Lean games with a browser-only WebAssembly engine";
    license = lib.licenses.gpl3Only;
    platforms = [ "x86_64-linux" "aarch64-linux" ];
  };
} ''
  python3 ${appSources}/web/package.py --client ${client} --engine ${engine} \
    --content ${content} --console ${console} --credits ${credits} \
    ${lib.optionalString (docs != null) "--docs ${docs}"} --out $out
''
