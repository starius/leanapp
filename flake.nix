{
  description = "Lean Offline: offline Lean 4 games on Android and in desktop browsers";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.05";

  outputs = { self, nixpkgs }:
    let
      systems = [ "x86_64-linux" "aarch64-linux" ];
      forAll = f: nixpkgs.lib.genAttrs systems (system: f (import nixpkgs {
        inherit system;
        # The build uses the Android SDK, whose license is accepted by building (BUILDING.md).
        config.android_sdk.accept_license = true;
        config.allowUnfree = true;
      }));
    in
    {
      packages = forAll (pkgs: import ./nix { inherit pkgs; });
      apps = forAll (pkgs: let
        packages = import ./nix { inherit pkgs; };
        serve = bundle: {
          type = "app";
          program = toString (pkgs.writeShellScript "lean-offline-web" ''
            exec ${pkgs.python3}/bin/python3 ${bundle}/serve.py ${bundle} "$@"
          '');
        };
      in {
        web = serve packages.web;
        web-nng4 = serve packages.web-nng4;
        sign = {
          type = "app";
          program = "${(import ./nix { inherit pkgs; }).sign}/bin/lean-offline-sign";
        };
        verify = {
          type = "app";
          program = "${(import ./nix { inherit pkgs; }).verify}/bin/lean-offline-verify";
        };
      });
      checks = forAll (pkgs: {
        inherit (import ./nix { inherit pkgs; }) toolchain-test web-tests catalog-tests;
      });
    };
}
