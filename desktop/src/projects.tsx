import { useRef, useState } from "react";
import { WorkspaceDialog } from "./workspace-dialog";

type AgentFolder = {
  role: "main" | "executor" | "reviewer";
  folder: string;
  present: boolean;
};

export function isTechnical(name: string | null, reserved: string[] = []) {
  return !!name && reserved.some((n) => n.toLowerCase() === name.toLowerCase());
}

type Props = {
  tr: (pt: string, en: string) => string;
  disabled: boolean;
  ready: boolean;
  invoke: (action: string) => Promise<unknown>;
};
export function Projects({ tr, disabled, ready, invoke }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [agents, setAgents] = useState<AgentFolder[]>([]);
  const [names, setNames] = useState<string[]>([]);
  const [selected, select] = useState("");
  const [draft, setDraft] = useState("");
  const [pending, setPending] = useState(false);
  const [status, report] = useState("");
  const title = tr("Projetos", "Projects");
  async function run(op: string) {
    if (pending) return;
    setPending(true);
    report("");
    const name = op === "project-create" ? draft.trim() : selected;
    try {
      const data = (await invoke(op === "projects" ? op : op + ":" + name)) as {
        agents?: AgentFolder[];
        names?: string[];
        missing?: boolean;
        opened?: boolean;
      };
      if (data.names) {
        setAgents(data.agents ?? []);
        setNames(data.names);
        select(data.names.includes(name) ? name : (data.names[0] ?? ""));
        if (op === "project-create") {
          setDraft("");
          report(
            tr(
              "Pasta criada. Abra uma nova sessão para começar.",
              "Folder created. Open a new session to begin.",
            ),
          );
        }
      } else if (data.missing)
        report(
          tr(
            "Nenhuma sessão compatível entre as 100 recentes. Consulte o histórico do OpenClaw ou inicie uma nova.",
            "No matching session among the latest 100. Check OpenClaw history or start a new one.",
          ),
        );
      else if (data.opened)
        report(
          tr(
            "Abertura solicitada. Se precisar autenticar o navegador, use Abrir ambiente e depois Retomar última sessão.",
            "Opening requested. If your browser needs authentication, use Open workspace and then Resume latest session.",
          ),
        );
      else throw Error();
    } catch {
      report(
        op === "project-create"
          ? tr(
              "Confira o nome e as permissões. Pastas existentes são preservadas.",
              "Check name and permissions. Existing folders are preserved.",
            )
          : tr(
              "Confira a pasta, o Gateway e o perfil Equilíbrio. Verifique o histórico antes de tentar novamente.",
              "Check folder, Gateway and Equilíbrio profile. Check history before retrying.",
            ),
      );
    } finally {
      setPending(false);
    }
  }
  return (
    <>
      <button
        className="link"
        disabled={disabled}
        onClick={() => {
          setAgents([]);
          setNames([]);
          setDraft("");
          dialog.current?.showModal();
          void run("projects");
        }}
      >
        {title}
      </button>
      <WorkspaceDialog
        dialog={dialog}
        title={title}
        locked={pending}
        tr={tr}
        status={
          <p role="status">
            {pending ? tr("Aguarde…", "Please wait…") : status}
          </p>
        }
      >
        <strong>
          {tr("Orquestrador central", "Central orchestrator")} · main
        </strong>
        <p>
          {tr(
            "Cada sessão usa a pasta escolhida. Abrir uma sessão não envia tarefas ao Adaptive. A pasta não isola permissões.",
            "Each session uses the selected folder. Opening a session sends no tasks to Adaptive. Folders do not isolate permissions.",
          )}
        </p>
        <label>
          {tr("Projetos locais", "Local projects")} · ~/Projetos ·{" "}
          {names.length}
          <select
            disabled={pending || !names.length}
            value={selected}
            onChange={(e) => {
              select(e.target.value);
              report("");
            }}
          >
            {!names.length && (
              <option value="">
                {tr("Nenhum projeto listado", "No projects listed")}
              </option>
            )}
            {names.map((n) => (
              <option key={n}>{n}</option>
            ))}
          </select>
        </label>
        <div className="ds-workspace-actions">
          <button
            disabled={pending || !selected || !ready}
            onClick={() => void run("project-resume")}
          >
            {tr("Retomar última sessão", "Resume latest session")}
          </button>
          <button
            disabled={pending || !selected || !ready}
            onClick={() => void run("project-new")}
          >
            {tr("Nova sessão", "New session")}
          </button>
          <button disabled={pending} onClick={() => void run("projects")}>
            {tr("Atualizar lista", "Refresh list")}
          </button>
        </div>
        {!ready && (
          <p>
            {tr(
              "Verifique Gateway, Adaptive e Bridge antes de abrir sessões.",
              "Check Gateway, Adaptive and Bridge before opening sessions.",
            )}
          </p>
        )}
        <label>
          {tr("Nova pasta em ~/Projetos", "New folder in ~/Projetos")}
          <input
            disabled={pending}
            value={draft}
            maxLength={120}
            placeholder={tr("Exemplo: Meu projeto", "Example: My project")}
            onChange={(e) => setDraft(e.target.value)}
          />
        </label>
        <button
          disabled={pending || !draft.trim()}
          onClick={() => void run("project-create")}
        >
          {tr("Criar pasta", "Create folder")}
        </button>
        {!!agents.length && (
          <details>
            <summary>
              {tr("Pastas técnicas dos agentes", "Agent workspaces")} ·{" "}
              {agents.length}
            </summary>
            <p>
              {tr(
                "O seletor do OpenClaw também mostra estas pastas internas. Para trabalhar em um projeto, escolha a pasta em ~/Projetos acima.",
                "OpenClaw also lists these internal folders. To work on a project, choose its folder under ~/Projetos above.",
              )}
            </p>
            {agents.map((a) => (
              <p key={a.role}>
                <strong>
                  {
                    {
                      main: tr("Orquestrador", "Orchestrator"),
                      executor: tr("Executor", "Executor"),
                      reviewer: tr("Revisor", "Reviewer"),
                    }[a.role]
                  }
                </strong>{" "}
                · ~/.openclaw/{a.folder} ·{" "}
                {a.present
                  ? tr("Detectada", "Detected")
                  : tr("Não confirmada", "Unconfirmed")}
              </p>
            ))}
          </details>
        )}
      </WorkspaceDialog>
    </>
  );
}
