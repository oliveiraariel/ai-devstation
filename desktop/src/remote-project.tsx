import { useRef, useState } from "react";
import { WorkspaceDialog } from "./workspace-dialog";

const key = "devstation.cloud.lastJob";
const defaults = {
  host: "",
  user: "",
  port: "22",
  identity: "id_ed25519",
  publicKey: "",
};
type Destination = {
  mode: "alias" | "off" | "vps";
  target: string;
  config?: typeof defaults;
};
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
  const [dest, setDest] = useState<Destination>();
  const [setup, setSetup] = useState(false);
  const [form, edit] = useState(defaults);
  const [checks, setChecks] = useState<Record<string, boolean>>();
  const label = dest?.config
    ? dest.config.user + "@" + dest.config.host + ":" + dest.config.port
    : dest?.mode === "alias"
      ? "devstation-cloud"
      : tr("Desativada", "Disabled");
  const jobKey = (d: Destination) =>
    d.mode === "alias" ? key : key + "." + d.target;
  const names: Record<string, string> = {
    tools: tr("Ferramentas", "Tools"),
    repositories: tr("Repositórios autorizados", "Authorized repositories"),
    service: tr("Serviços do usuário", "User services"),
    gateway: tr("Gateway e skills", "Gateway and skills"),
    linger: tr("Continuidade após desconectar", "Persistence after logout"),
  };
  async function configure(vps: string) {
    if (busy) return;
    const testing = vps === "test" || vps === "activate";
    if (
      vps === "activate" &&
      !window.confirm(
        tr(
          "Testar novamente e ativar este destino?",
          "Test again and activate this destination?",
        ) +
          "\n" +
          form.user +
          "@" +
          form.host +
          ":" +
          form.port,
      )
    )
      return;
    if (
      (vps === "off" || vps === "alias") &&
      !window.confirm(
        tr(
          "Remover a configuração da VPS deste computador? As tarefas remotas continuam.",
          "Remove the VPS settings from this PC? Remote work will continue.",
        ),
      )
    )
      return;
    report("");
    lock(true);
    setChecks(undefined);
    try {
      const result = (await invoke(
        "remote:" + JSON.stringify(testing ? { vps, config: form } : { vps }),
      )) as Destination & { checks?: Record<string, boolean> };
      if (result.checks) {
        setChecks(result.checks);
        report(
          Object.keys(names).every((k) => result.checks?.[k])
            ? tr("Servidor pronto para ativar.", "Server ready for activation.")
            : tr(
                "Confira as pendências no servidor.",
                "Check missing server requirements.",
              ),
        );
        return;
      }
      if (!result.target || !["vps", "off", "alias"].includes(result.mode))
        throw Error();
      setDest(result);
      edit(result.config ?? defaults);
      setSetup(result.mode === "off");
      allowMetered(false);
      setJob("");
      try {
        setJob(localStorage.getItem(jobKey(result)) ?? "");
      } catch {}
      if (vps !== "read")
        report(tr("Destino atualizado.", "Destination updated."));
    } catch {
      report(
        tr(
          "Confira os dados, a chave SSH, a identidade do servidor e o receptor da fase 11.",
          "Check settings, SSH key, server identity and phase 11 receiver.",
        ),
      );
    } finally {
      lock(false);
    }
  }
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
    if (busy || !dest || dest.mode === "off") return;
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
          label +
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
          JSON.stringify({
            target: dest.target,
            ...(inspect
              ? { check: "subscription" }
              : submit
                ? {
                    repo,
                    sha,
                    objective,
                    billing: metered ? "metered" : "subscription",
                  }
                : { job }),
          }),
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
        localStorage.setItem(jobKey(dest), result.job);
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
          setDest(undefined);
          edit(defaults);
          void configure("read");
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
        {dest && (
          <>
            <strong>
              {tr("Destino", "Destination")} · {label}
            </strong>
            <div className="ds-workspace-actions">
              <button
                disabled={busy || dest.mode === "off"}
                aria-pressed={!setup}
                onClick={() => {
                  setSetup(false);
                  report("");
                  allowMetered(false);
                }}
              >
                {tr("Tarefas", "Tasks")}
              </button>
              <button
                disabled={busy}
                aria-pressed={setup}
                onClick={() => {
                  setSetup(true);
                  report("");
                  allowMetered(false);
                }}
              >
                {tr("Configurar VPS", "Configure VPS")}
              </button>
            </div>
            {setup ? (
              <fieldset disabled={busy}>
                <p>
                  {tr(
                    "Use um servidor Linux preparado com o receptor Adaptive. Copie a chave pública do host pelo console da VPS. Nunca cole chaves privadas.",
                    "Use a Linux server with the Adaptive receiver. Copy the public host key from the VPS console. Never paste private keys.",
                  )}
                </p>
                {(
                  ["host", "port", "user", "identity", "publicKey"] as const
                ).map((field) => (
                  <label key={field}>
                    {
                      {
                        host: tr(
                          "Servidor (DNS ou IPv4)",
                          "Server (DNS or IPv4)",
                        ),
                        port: tr("Porta SSH", "SSH port"),
                        user: tr("Usuário Linux", "Linux user"),
                        identity: tr(
                          "Arquivo da chave em ~/.ssh/",
                          "Key file in ~/.ssh/",
                        ),
                        publicKey: tr(
                          "Chave pública do servidor (ssh-ed25519)",
                          "Server public key (ssh-ed25519)",
                        ),
                      }[field]
                    }
                    <input
                      autoComplete="off"
                      spellCheck={false}
                      value={form[field]}
                      maxLength={512}
                      onChange={(e) => {
                        const value =
                          field === "publicKey"
                            ? e.target.value
                            : e.target.value.trim();
                        edit({ ...form, [field]: value });
                        setChecks(undefined);
                        report("");
                      }}
                    />
                  </label>
                ))}
                <div className="ds-workspace-actions">
                  <button
                    disabled={
                      !Object.values(form).every(Boolean) ||
                      !/^ssh-ed25519 [A-Za-z0-9+/]{68}( |$)/.test(
                        form.publicKey,
                      )
                    }
                    onClick={() => void configure("test")}
                  >
                    {tr("Testar VPS", "Test VPS")}
                  </button>
                  <button
                    disabled={
                      !checks || !Object.keys(names).every((k) => checks[k])
                    }
                    onClick={() => void configure("activate")}
                  >
                    {tr("Ativar VPS", "Activate VPS")}
                  </button>
                </div>
                {checks &&
                  Object.keys(names).map((k) => (
                    <div key={k}>
                      {checks[k] ? "✓ " : "⚠ "}
                      {names[k]}
                    </div>
                  ))}
                <div className="ds-workspace-actions">
                  {dest.mode !== "off" && (
                    <button onClick={() => void configure("off")}>
                      {tr(
                        "Desativar execução remota",
                        "Disable remote execution",
                      )}
                    </button>
                  )}
                  {dest.mode !== "alias" && (
                    <button onClick={() => void configure("alias")}>
                      {tr(
                        "Usar alias devstation-cloud",
                        "Use devstation-cloud alias",
                      )}
                    </button>
                  )}
                </div>
              </fieldset>
            ) : (
              <>
                <p>
                  {tr(
                    "Experimental. Usa o perfil e as contas do servidor. O trabalho fica lá. Evite segredos no objetivo.",
                    "Experimental. Uses its profile and accounts. Work stays there. Keep secrets out of the objective.",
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
                      onChange={(e) =>
                        setSha(e.target.value.trim().toLowerCase())
                      }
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
              </>
            )}
          </>
        )}
      </WorkspaceDialog>
    </>
  );
}
