# Remote games retain their exact fetch derivations. Authored courses use only
# authored tree, excluding the same build products as content/local_source.py.
{ lib, fetchFromGitHub }:
s:
if s ? local_source then
  let
    safe = p: !(lib.hasPrefix "/" p) && !(lib.elem ".." (lib.splitString "/" p));
    directory = ../. + "/${s.local_source}";
    ignored = [ ".git" ".lake" ".direnv" ".venv" "__pycache__" "build" ];
    keep = path: type:
      let
        relative = if path == toString directory then ""
          else lib.removePrefix "${toString directory}/" path;
        parts = lib.splitString "/" relative;
        generated = relative != "" && (lib.any (p: lib.elem p ignored) parts
          || (lib.head parts == ".i18n" && relative != ".i18n"
              && relative != ".i18n/config.json"));
      in if generated then false
         else if type == "symlink" then throw "Authored course sources must not contain symlinks: ${relative}"
         else true;
  in
  assert safe s.local_source;
  assert lib.all safe s.source_files;
  builtins.path {
    name = "source";
    path = directory;
    filter = keep;
  }
else fetchFromGitHub { inherit (s) owner repo rev hash; }
