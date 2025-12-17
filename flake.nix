{
  description = "Export arztsuches-bw data using Python for accessibility";

  inputs = {
    nixpkgs.url = "github:nixos/nixpkgs/nixos-unstable";
    flake-parts.url = "github:hercules-ci/flake-parts";
    pyproject-nix = {
      url = "github:pyproject-nix/pyproject.nix";
      inputs.nixpkgs.follows = "nixpkgs";
    };
  };

  outputs =
    { flake-parts, ... }@inputs:
    flake-parts.lib.mkFlake { inherit inputs; } {
      systems = [
        "x86_64-linux"
        "aarch64-linux"
        "x86_64-darwin"
        "aarch64-darwin"
      ];
      flake = {
        templates.pyproject-flake-parts = {
          path = ./templates/pyproject-flake-parts/flake.nix;
          description = "Nix template combining pyproject and flake-parts";
        };
      };
      perSystem =
        {
          pkgs,
          ...
        }:

        let
          project = inputs.pyproject-nix.lib.project.loadPyproject {
            projectRoot = ./.;
          };
          python = pkgs.python313;
        in
        {
          devShells.default = pkgs.mkShell {
            packages = with pkgs; [
              (python.withPackages (project.renderers.withPackages { inherit python; }))
              python313Packages.uv
            ];
          };

          packages.default = python.pkgs.buildPythonPackage (
            project.renderers.buildPythonPackage { inherit python; }
          );
        };
    };
}
