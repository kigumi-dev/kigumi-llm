{
  description = "Kigumi language support for coding agents";

  inputs = {
    nixpkgs.url = "github:nixos/nixpkgs/nixos-unstable";
    flake-parts = {
      url = "github:hercules-ci/flake-parts";
      inputs.nixpkgs-lib.follows = "nixpkgs";
    };
  };

  outputs =
    inputs@{ self, flake-parts, ... }:
    flake-parts.lib.mkFlake { inherit inputs; } {
      systems = [
        "x86_64-linux"
        "aarch64-linux"
        "x86_64-darwin"
        "aarch64-darwin"
      ];

      flake = {
        overlays.default = final: _prev: { kigumi-llm = final.callPackage ./nix/package.nix { }; };
        homeModules.default = import ./nix/home-module.nix { inherit self; };
      };

      perSystem =
        {
          pkgs,
          self',
          system,
          ...
        }:
        let
          kigumi-llm = pkgs.callPackage ./nix/package.nix { };
        in
        {
          _module.args.pkgs = import inputs.nixpkgs {
            inherit system;
            config.allowUnfreePredicate =
              p:
              builtins.elem (inputs.nixpkgs.lib.getName p) [
                "claude-code"
                "antigravity-cli"
              ];
          };

          packages = {
            default = kigumi-llm;
            inherit kigumi-llm;
          };

          devShells = {
            default = pkgs.mkShell {
              packages = [
                pkgs.python3
                pkgs.nixfmt-rs
              ];
            };
            # For a Kigumi checkout: the tools on PATH and the Claude Code plugin loaded for this shell.
            kigumi = pkgs.mkShell {
              packages = [ self'.packages.default ];
              env.CLAUDE_CODE_PLUGIN_DIRS = self'.packages.default.claudePlugin;
            };
            # Every tool scripts/check uses, so CI and a local run see the same versions.
            ci = pkgs.mkShell {
              packages = with pkgs; [
                python3
                git
                ruff
                shellcheck
                markdownlint-cli2
                typos
                lychee
                check-jsonschema
                actionlint
                zizmor
                editorconfig-checker
                nodejs_24
                uv
                go
                nixfmt-rs
                claude-code
                codex
                gemini-cli
                antigravity-cli
              ];
            };
          };

          checks = {
            unit = pkgs.runCommand "kigumi-llm-unit" { nativeBuildInputs = [ pkgs.python3 ]; } ''
              cp -R ${./.} src
              chmod -R u+w src
              cd src
              patchShebangs plugins tests
              python3 -B -m unittest discover -s tests -v
              touch $out
            '';
            manifests = pkgs.runCommand "kigumi-llm-manifests" { nativeBuildInputs = [ pkgs.python3 ]; } ''
              share=${self'.packages.default}/share/kigumi-llm
              for f in $(find $share -name '*.json' -not -path '*/node_modules/*') $share/generated/*; do
                python3 -c 'import json, sys; json.load(open(sys.argv[1]))' "$f"
              done
              touch $out
            '';
          };

          formatter = pkgs.nixfmt-rs;
        };
    };
}
