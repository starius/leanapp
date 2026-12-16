{
  description = "Lean Offline: Lean 4 games and their checking, offline on Android";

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
      apps = forAll (pkgs: {
        sign = {
          type = "app";
          program = "${(import ./nix { inherit pkgs; }).sign}/bin/lean-offline-sign";
        };
        verify = {
          type = "app";
          program = "${(import ./nix { inherit pkgs; }).verify}/bin/lean-offline-verify";
        };
      });
      checks = forAll (pkgs: { inherit (import ./nix { inherit pkgs; }) toolchain-test; });
    };
}
