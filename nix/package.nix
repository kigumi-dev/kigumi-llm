{
  lib,
  stdenvNoCC,
  python3,
}:
stdenvNoCC.mkDerivation (finalAttrs: {
  pname = "kigumi-llm";
  version = "0.1.0";

  src = lib.fileset.toSource {
    root = ../.;
    fileset = lib.fileset.unions [
      ../.agents
      ../.claude-plugin
      ../codex
      ../git-hooks
      ../harness
      ../omp
      ../plugins
      ../scripts
      ../templates
    ];
  };

  # patchShebangs resolves `#!/usr/bin/env -S python3 -I` against this python.
  buildInputs = [ python3 ];

  dontBuild = true;

  installPhase = ''
    runHook preInstall

    share=$out/share/kigumi-llm
    mkdir -p $share $out/bin
    cp -R . $share/

    mkdir -p $share/generated
    for template in codex/hooks.json.in omp/lsp.json.in harness/opencode/opencode.json.in harness/crush/crush.json.in; do
      name=$(echo "$template" | sed 's#/#-#g; s#\.in$##')
      substitute $share/$template $share/generated/$name --subst-var-by KIGUMI_LLM $share
    done

    for tool in $share/plugins/kigumi/bin/*; do
      ln -s $tool $out/bin/
    done
    ln -s $share/scripts/lane-test.sh $out/bin/kigumi-lane-test
    ln -s $share/scripts/lint-comments $out/bin/kigumi-lint-comments
    ln -s $share/scripts/verify-examples $out/bin/kigumi-verify-examples

    runHook postInstall
  '';

  passthru = {
    share = "${finalAttrs.finalPackage}/share/kigumi-llm";
    claudePlugin = "${finalAttrs.finalPackage}/share/kigumi-llm/plugins/kigumi";
  };

  meta = {
    description = "Skills, hooks, LSP settings and test tools that teach coding agents the Kigumi language";
    mainProgram = "kigumi-test";
    platforms = lib.platforms.unix;
  };
})
