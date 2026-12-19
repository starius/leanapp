# The same dependency cache as Android; only the browser-specific source patch differs.
{ client, python3, webPatch }:
client.overrideAttrs (old: {
  pname = "lean4game-desktop-client";
  nativeBuildInputs = (old.nativeBuildInputs or [ ]) ++ [ python3 ];
  postPatch = (old.postPatch or "") + ''
    python3 ${webPatch} .
  '';
})
