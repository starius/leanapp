# The same dependency cache as Android; only the browser-specific source patch differs.
{ client, python3, webPatch, ios ? false }:
client.overrideAttrs (old: {
  pname = "lean4game-${if ios then "ios" else "desktop"}-client";
  nativeBuildInputs = (old.nativeBuildInputs or [ ]) ++ [ python3 ];
  postPatch = (old.postPatch or "") + ''
    python3 ${webPatch} . ${if ios then "--ios" else ""}
  '';
})
