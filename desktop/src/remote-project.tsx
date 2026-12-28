import { useRef, useState } from "react";
import { WorkspaceDialog } from "./workspace-dialog";

const key = "devstation.cloud.lastJob";
type Props = {
  tr: (pt: string, en: string) => string;
  disabled: boolean;
  invoke: (action: string) => Promise<unknown>;
};
export function RemoteProject({ tr, disabled, invoke }: Props) {
  const modal = useRef<HTMLDialogElement>(null);
  const [repo, setRepo] = useState("");
  const [sha, setSha] = useState("");
  const [objective, setObjective] = useState("");
  const [job, setJob] = useState("");
  const [status, report] = useState("");
  const [metered, allowMetered] = useState(false);
  const [busy, lock] = useState(false);
  const title = tr("Execução remota", "Remote execution");
  const states: Record<string, string> = {
    checking: tr(
      "Verificando assinaturas no servidor",
      "Checking server subscriptions",
    ),
    unverified: tr(
      "Assinatura não confirmada. Confira os três agentes, o plano, as chaves de API e os modelos alternativos no servidor.",
      "Subscription unverified. Check all three agents, plan, API keys and fallback models on the host.",
    ),
    chatgpt: "ChatGPT",
    claude: "Claude CLI",
    plans: "ChatGPT + Claude CLI",
    queued: tr("Na fila", "Queued"),
    preflight: tr("Verificando Gateway", "Checking Gateway"),
    checkout: tr("Preparando revisão", "Preparing revision"),
    session: tr("Criando sessão", "Creating session"),
    dispatch: tr("Enviando ao Adaptive", "Dispatching to Adaptive"),
    admitted: tr("Admissão confirmada", "Admission confirmed"),
    failed: tr(
      "Falha na preparação. Verifique o servidor.",
      "Setup failed. Check server.",
    ),
    unknown: tr(
      "Estado incerto. Confira o servidor antes de repetir.",
      "Uncertain outcome. Check server before retrying.",
    ),
    RUNNING: tr("Em execução", "Running"),
    PAUSED: tr("Pausado", "Paused"),
    BLOCKED: tr("Bloqueado", "Blocked"),
    PARTIAL: tr("Parcial", "Partial"),
    RECOVERY_REQUIRED: tr("Requer recuperação", "Recovery required"),
    COMPLETED: tr("Concluído no servidor", "Completed on server"),
  };
  async function run(submit: boolean, inspect = false) {
    if (busy) return;
    if (
      submit &&
      !window.confirm(
        (metered
          ? tr(
              "Autorizar uso de API e possíveis cobranças nesta execução?",
              "Authorize API use and possible charges for this run?",
            )
          : tr(
              "Exigir assinatura identificada nos três agentes? Confira créditos adicionais no provedor antes de autorizar.",
              "Require verified subscriptions across all three agents? Check extra credits with your provider before approving.",
            )) +
          "\n" +
          tr(
            "Autorizar o Adaptive e os executores no servidor? Pode haver cobrança pelo uso dos modelos.",
            "Authorize Adaptive and workers on the server? Model usage may incur charges.",
          ) +
          "\n" +
          repo +
          " @ " +
          sha +
          "\n" +
          objective,
      )
    )
      return;
    lock(true);
    report("");
    try {
      const result = (await invoke(
        "remote:" +
          JSON.stringify(
            inspect
              ? { check: "subscription" }
              : submit
                ? {
                    repo,
                    sha,
                    objective,
                    billing: metered ? "metered" : "subscription",
                  }
                : { job },
          ),
      )) as { job: string; state: string };
      if (inspect) {
        report(
          result.state === "unverified"
            ? states.unverified
            : tr(
                "Assinatura detectada no servidor",
                "Subscription detected on host",
              ) +
                " · " +
                states[result.state],
        );
        return;
      }
      if (!states[result.state] || !result.job) throw Error();
      allowMetered(false);
      setJob(result.job);
      report(states[result.state]);
      try {
        localStorage.setItem(key, result.job);
      } catch {
        /* Session only. */
      }
    } catch {
      report(
        tr(
          "Sem confirmação. Confira o SSH e o servidor. Repita os mesmos dados para consultar sem duplicar.",
          "Unconfirmed. Check SSH and host. Retry with identical inputs to avoid duplication.",
        ),
      );
    } finally {
      lock(false);
    }
  }
  return (
    <>
      <button
        className="link"
        disabled={disabled}
        onClick={() => {
          report("");
          allowMetered(false);
          try {
            setJob(localStorage.getItem(key) ?? "");
          } catch {}
          modal.current?.showModal();
        }}
      >
        {title}
      </button>
      <WorkspaceDialog
        dialog={modal}
        tr={tr}
        title={title}
        locked={busy}
        onClose={() => setObjective("")}
        status={
          <p role="status">
            {busy ? tr("Consultando servidor…", "Contacting host…") : status}
          </p>
        }
      >
        <p>
          {tr(
            "Experimental. Requer servidor preparado no SSH devstation-cloud. Usa o perfil e as contas do servidor. O trabalho fica lá. Evite segredos no objetivo.",
            "Experimental. Requires a configured devstation-cloud SSH host. Uses its profile and accounts. Work stays there. Keep secrets out of the objective.",
          )}
        </p>
        <button disabled={busy} onClick={() => void run(false, true)}>
          {tr(
            "Verificar assinaturas no servidor",
            "Check server subscriptions",
          )}
        </button>
        <fieldset disabled={busy}>
          <p>
            {tr(
              "Por padrão, exige assinatura identificada antes de chamar os modelos. A verificação não mede saldo. Desative créditos extras no provedor se quiser limitar gastos.",
              "By default, requires detected subscriptions before model calls. This does not check remaining allowance. Disable extra credits with the provider to limit spending.",
            )}
          </p>
          <label>
            <input
              type="checkbox"
              checked={metered}
              onChange={(e) => {
                allowMetered(e.target.checked);
                report("");
              }}
            />
            {tr(
              "Permitir API cobrada por uso nesta execução",
              "Allow metered API for this run",
            )}
          </label>
          <label>
            GitHub
            <input
              placeholder={tr("dono/repositório", "owner/repository")}
              value={repo}
              onChange={(e) => setRepo(e.target.value.trim())}
            />
          </label>
          <label>
            {tr(
              "Commit de partida (40 caracteres)",
              "Starting commit (40 characters)",
            )}
            <input
              value={sha}
              onChange={(e) => setSha(e.target.value.trim().toLowerCase())}
            />
          </label>
          <label>
            {tr("Objetivo", "Objective")}
            <textarea
              style={{ width: "100%" }}
              value={objective}
              maxLength={3000}
              onChange={(e) => setObjective(e.target.value)}
            />
          </label>
          <button
            disabled={
              !/^[a-z0-9][a-z0-9-]{0,38}\/[a-z0-9_][a-z0-9_.-]{0,99}$/i.test(
                repo,
              ) ||
              !/^[a-f0-9]{40}$/.test(sha) ||
              !objective.trim()
            }
            onClick={() => void run(true)}
          >
            {tr("Enviar ao Adaptive", "Send to Adaptive")}
          </button>
        </fieldset>
        <label>
          {tr("Identificador da execução", "Execution ID")}
          <input
            disabled={busy}
            value={job}
            onChange={(e) => {
              setJob(e.target.value.trim());
              report("");
            }}
          />
        </label>
        <button
          disabled={busy || !/^[a-f0-9]{32}$/.test(job)}
          onClick={() => void run(false)}
        >
          {tr("Consultar estado", "Check status")}
        </button>
      </WorkspaceDialog>
    </>
  );
}
