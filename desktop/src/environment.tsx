import { useState } from "react";
const core = (
  window as Window & {
    __TAURI__?: { core: { invoke: (name: string) => Promise<string> } };
  }
).__TAURI__?.core;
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
  const [lab, setLab] = useState("");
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
  const study = has("python3") && has("SQLite");
  return (
    <>
      {has("Podman") && (
        <p>
          {tr(
            "Podman executa o servidor Oracle em um contêiner local. Para praticar só com SQLite, desmarque Oracle HR e a extensão Oracle SQL Developer.",
            "Podman runs Oracle in a local container. For SQLite alone, deselect Oracle HR and the Oracle SQL Developer extension.",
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
          {has("Podman") && (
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
      {study && core && (
        <div>
          <p>
            {tr(
              "Opcional para praticar Python e SQL com notas de alunos fictícios. Cria uma pasta nova com exemplos e um banco SQLite local. Funciona sem Oracle HR e não instala pacotes.",
              "Optional lab with system Python, built-in SQLite and exercises in a new folder. No packages installed.",
            )}
          </p>
          <button
            type="button"
            className="link"
            disabled={lab === "busy" || lab.startsWith("DevStation-")}
            onClick={async () => {
              setLab("busy");
              try {
                const name = await core.invoke("study_lab");
                setLab(
                  /^DevStation-Estudos-[a-zA-Z0-9_-]+$/.test(name)
                    ? name
                    : "error",
                );
              } catch {
                setLab("error");
              }
            }}
          >
            {tr(
              "Criar exercícios de Python e SQLite na pasta pessoal",
              "Create Python and SQLite exercises in home folder",
            )}
          </button>
          <details>
            <summary>
              {tr("Como usar os exercícios", "How to use these exercises")}
            </summary>
            <p>
              {tr(
                "Abra a pasta criada no VS Code. No terminal integrado, execute os comandos abaixo, um por vez.",
                "Open the new folder in VS Code. Run each command in its integrated terminal.",
              )}
            </p>
            <code>.venv/bin/python algoritmo.py</code>
            <br />
            <code>.venv/bin/python consultar.py</code>
            <p>
              {tr(
                "Altere as notas em algoritmo.py ou o filtro em consulta.sql e execute novamente. Consulte LEIA-ME.txt para ver o roteiro.",
                "Edit the grades in algoritmo.py or the filter in consulta.sql and run again. See LEIA-ME.txt for instructions.",
              )}
            </p>
          </details>
          <p role="status">
            {lab === "busy"
              ? tr("Preparando…", "Preparing…")
              : lab === "error"
                ? tr(
                    "Confira o Python 3, os módulos venv e sqlite3 e a permissão de escrita na pasta pessoal.",
                    "Check Python 3, venv, sqlite3 and home folder permissions.",
                  )
                : lab
                  ? tr("Abra no VS Code", "Open in VS Code") +
                    " · ~/" +
                    lab +
                    "/LEIA-ME.txt"
                  : ""}
          </p>
        </div>
      )}
    </>
  );
}
