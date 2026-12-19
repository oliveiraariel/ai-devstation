const commands: Record<string, string[]> = {
  SQLite: ["sqlite3"],
  Podman: ["podman"],
  OpenJDK: ["java", "javac", "JAVA_HOME"],
  Docker: ["docker"],
  PHP: ["php"],
  Composer: ["composer"],
  Go: ["go"],
  Rust: ["rustc", "cargo"],
  Ruby: ["ruby"],
  ".NET SDK": ["dotnet"],
};
export function Environment({
  ids,
  tr,
  checks,
}: {
  ids: string[];
  tr: (p: string, e: string) => string;
  checks?: Record<string, boolean>;
}) {
  const has = (id: string) => ids.includes(id);
  const keys = [
    ...new Set(
      ids
        .flatMap((id) => commands[id] ?? [id])
        .filter((k) => checks && k in checks),
    ),
  ];
  const missing = keys.filter((k) => !checks?.[k]);
  const ok = keys.filter((k) => checks?.[k]);

  return (
    <>
      {has("Oracle HR") && (
        <p>
          {tr(
            "O Podman executa o banco Oracle localmente. Após a instalação, use Abrir Oracle HR na Visão geral para consultar as tabelas no SQL Developer Desktop.",
            "Podman runs Oracle locally. After installation, use Open Oracle HR in Overview to query tables in SQL Developer Desktop.",
          )}
        </p>
      )}
      <details className="env-checks">
        <summary>
          {tr("Ambiente e configurações", "Environment and settings")} ·{" "}
          {checks
            ? tr("A conferir", "To check") + " " + missing.length
            : tr("Guia", "Guide")}
        </summary>
        <ul>
          {ok.length > 0 && (
            <li>
              {tr("Encontrados", "Found")} · {ok.join(", ")}
            </li>
          )}
          {missing.length > 0 && (
            <li>
              {tr("Verifique o PATH ou a configuração", "Check PATH or setup")}{" "}
              · {missing.join(", ")}
            </li>
          )}
          <li>
            {tr(
              "A leitura cobre os comandos reconhecidos no PATH desta sessão e configurações indicadas. Revise os demais requisitos do projeto. Nenhuma variável global é alterada.",
              "Checks cover recognized commands on this session's PATH and listed settings. Review other project requirements. Global variables stay unchanged.",
            )}
          </li>
          {has("code") && (
            <li>
              {tr(
                "Se o editor abre pelo menu mas o comando code não funciona, confira ~/.local/bin no PATH.",
                "If the menu works but code is missing, check ~/.local/bin on PATH.",
              )}
            </li>
          )}
          {has("git") && (
            <li>
              {tr(
                "Configure nome e e-mail do Git antes do primeiro commit.",
                "Set your Git name and email before committing.",
              )}
            </li>
          )}
          {has("venv") && (
            <li>
              {tr(
                "Use um ambiente .venv por projeto e selecione o interpretador no editor.",
                "Use a project .venv and select its interpreter in the editor.",
              )}
            </li>
          )}
          {has("node") && (
            <li>
              {tr(
                "Confira Node.js e npm no terminal do projeto e a versão exigida pelo package.json.",
                "Check Node.js and npm in your project terminal and match package.json.",
              )}
            </li>
          )}
          {has("openclaw") && (
            <li>
              {tr(
                "Confirme o Node dos serviços e autorize as contas no OpenClaw. Não grave tokens no perfil.",
                "Check service Node versions and authorize accounts in OpenClaw. Keep tokens out of profiles.",
              )}
            </li>
          )}
          {has("Oracle HR") && (
            <li>
              {tr(
                "Verifique espaço, memória, volume persistente e porta local antes de criar o banco. Use um esquema HR novo para estudar.",
                "Check storage, memory, persistent volume and local port first. Use a fresh HR schema.",
              )}
            </li>
          )}
          {has("OpenJDK") && (
            <li>
              JAVA_HOME ·{" "}
              {tr(
                "Diretório do JDK, quando exigido pelo projeto.",
                "JDK directory when required by the project.",
              )}
            </li>
          )}
        </ul>
      </details>
    </>
  );
}
