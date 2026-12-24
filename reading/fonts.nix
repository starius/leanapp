# Developer-only regeneration of the committed WOFF2 files.
let
  pin = (builtins.fromJSON (builtins.readFile ../flake.lock)).nodes.nixpkgs.locked;
  nixpkgs = builtins.fetchTree {
    inherit (pin) type owner repo rev narHash;
  };
  pkgs = import nixpkgs.outPath {};
  python = pkgs.python3.withPackages (ps: [ ps.fonttools ps.brotli ]);
  font = "${pkgs.noto-fonts-cjk-sans}/share/fonts/opentype/noto-cjk/NotoSansCJK-VF.otf.ttc";
in pkgs.runCommand "lean-reader-cjk-subsets" { nativeBuildInputs = [ python ]; } ''
  mkdir -p reader/locales
  cp ${./subset_fonts.py} reader/subset_fonts.py
  cp ${./ui.json} reader/ui.json
  cp ${./locales/ko.json} reader/locales/ko.json
  cp ${./locales/zh.json} reader/locales/zh.json
  python3 reader/subset_fonts.py --source ${font} --out "$out"
''
