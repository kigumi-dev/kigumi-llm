{ self }:
{
  config,
  lib,
  pkgs,
  ...
}:
let
  cfg = config.programs.kigumi-llm;
  share = "${cfg.package}/share/kigumi-llm";
  plugin = "${share}/plugins/kigumi";
  skills = [
    "kigumi"
    "kigumi-compiler"
    "kigumi-handoff"
  ];
  linkSkills =
    dir:
    lib.listToAttrs (
      map (name: lib.nameValuePair "${dir}/${name}" { source = "${plugin}/skills/${name}"; }) skills
    );
  harnessOption =
    default: description:
    lib.mkOption {
      type = lib.types.bool;
      inherit default description;
    };
in
{
  options.programs.kigumi-llm = {
    enable = lib.mkEnableOption "kigumi-llm, Kigumi language support for coding agents";

    package = lib.mkOption {
      type = lib.types.package;
      default = self.packages.${pkgs.stdenv.hostPlatform.system}.default;
      defaultText = lib.literalExpression "inputs.kigumi-llm.packages.\${system}.default";
      description = "The kigumi-llm package.";
    };

    kigumiBin = lib.mkOption {
      type = lib.types.nullOr lib.types.str;
      default = null;
      example = "/home/me/.cache/kigumi-llm/bin/kigumi-0123456789ab";
      description = ''
        Compiler the hooks and the language server use, exported as KIGUMI_BIN.
        When null they use `kigumi` from PATH, or a build of the checked-out
        compiler made by `kigumi-resolve --build`.
      '';
    };

    claude.enable = harnessOption true "Install the Claude Code plugin (skills, hooks, LSP) as ~/.claude/skills/kigumi.";
    agentsSkills.enable = harnessOption true "Link the skills into ~/.agents/skills, which Codex, Gemini CLI, OpenCode, Crush, Copilot CLI, pi, Amp, Goose and Kiro CLI read.";
    omp.enable = harnessOption true "Install skills, the TTSR rule, the check extension and lsp.json under ~/.omp/agent.";
    antigravity.enable = harnessOption false "Install the Antigravity plugin as ~/.gemini/config/plugins/kigumi.";
    gemini.enable = harnessOption false "Install the Gemini CLI extension as ~/.gemini/extensions/kigumi.";
    copilot.enable = harnessOption false "Install the Copilot CLI hook as ~/.copilot/hooks/kigumi.json.";
    pi.enable = harnessOption false "Install the pi extension as ~/.pi/agent/extensions/kigumi.ts.";
    opencode.enable = harnessOption false "Write ~/.config/opencode/opencode.json with the kigumi language server (replaces an unmanaged file).";
    crush.enable = harnessOption false "Write ~/.config/crush/crush.json with the kigumi language server and check hook (replaces an unmanaged file).";

    codexHooks = lib.mkOption {
      type = lib.types.attrs;
      readOnly = true;
      description = ''
        The Codex hooks as a Nix value, for merging into an existing hooks.json
        or config.toml. Codex runs a hook only after it is trusted; run
        `kigumi-codex-trust` once after the hooks change.
      '';
    };
  };

  config = lib.mkIf cfg.enable (
    lib.mkMerge [
      {
        home.packages = [ cfg.package ];
        home.sessionVariables = lib.mkIf (cfg.kigumiBin != null) { KIGUMI_BIN = cfg.kigumiBin; };
        programs.kigumi-llm.codexHooks = lib.importJSON "${share}/generated/codex-hooks.json";
      }
      (lib.mkIf cfg.claude.enable { home.file.".claude/skills/kigumi".source = plugin; })
      (lib.mkIf cfg.agentsSkills.enable { home.file = linkSkills ".agents/skills"; })
      (lib.mkIf cfg.omp.enable {
        home.file = linkSkills ".omp/agent/skills" // {
          ".omp/agent/rules/kigumi-foreign-syntax.md".source = "${plugin}/rules/kigumi-foreign-syntax.md";
          ".omp/agent/extensions/kigumi.ts".source = "${plugin}/omp/kigumi.ts";
          ".omp/agent/lsp.json".source = "${share}/generated/omp-lsp.json";
        };
      })
      (lib.mkIf cfg.antigravity.enable {
        home.file.".gemini/config/plugins/kigumi".source = "${share}/harness/antigravity";
      })
      (lib.mkIf cfg.gemini.enable {
        home.file.".gemini/extensions/kigumi".source = "${share}/harness/gemini";
      })
      (lib.mkIf cfg.copilot.enable {
        home.file.".copilot/hooks/kigumi.json".text = builtins.toJSON {
          version = 1;
          hooks.postToolUse = [
            {
              type = "command";
              bash = "${plugin}/scripts/kigumi_hook.py post-edit --format copilot";
              timeoutSec = 120;
            }
          ];
        };
      })
      (lib.mkIf cfg.pi.enable {
        home.file.".pi/agent/extensions/kigumi.ts".source = "${share}/harness/pi/kigumi.ts";
      })
      (lib.mkIf cfg.opencode.enable {
        xdg.configFile."opencode/opencode.json".source =
          "${share}/generated/harness-opencode-opencode.json";
      })
      (lib.mkIf cfg.crush.enable {
        xdg.configFile."crush/crush.json".source = "${share}/generated/harness-crush-crush.json";
      })
    ]
  );
}
