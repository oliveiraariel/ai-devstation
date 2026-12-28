import { WorkspaceDialog } from "./workspace-dialog";
import { useEffect, useRef, useState } from "react";
import { workspaceErrors } from "./workspace";

type T = (pt: string, en: string) => string;
type Account = {
  plan?: string | null;
  kind: string;
  billing: string;
  status: string;
};
type Provider = {
  provider: string;
  configured: boolean;
  accounts: Account[];
  status: string;
  methods: string[];
};
type Snapshot = {
  providers: Provider[];
  models: { key: string; available: boolean }[];
  checked: string;
  gatewayReady: boolean;
  catalogReady: boolean;
};
type Probe = {
  checked: string;
  results: { model: string | null; status: string }[];
};
const api = (
  window as Window & {
    __TAURI__?: {
      core: { invoke: (name: string, args: object) => Promise<unknown> };
    };
  }
).__TAURI__?.core;
const brand: Record<string, string> = {
  openai: "OpenAI",
  anthropic: "Anthropic · Claude",
  google: "Google · Gemini",
  moonshot: "Moonshot · Kimi",
  minimax: "MiniMax",
  "minimax-portal": "MiniMax Portal",
};
const nameOf = (id: string) =>
  Object.prototype.hasOwnProperty.call(brand, id) ? brand[id] : id;

export function ModelProviders({
  tr,
  disabled,
  onCheck,
  onSync,
}: {
  tr: T;
  disabled: boolean;
  onCheck: () => Promise<void>;
  onSync: () => Promise<void>;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const lock = useRef(false);
  const [snapshot, setSnapshot] = useState<Snapshot>();
  const [selected, select] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [probe, setProbe] = useState<Probe>();
  const [returning, setReturning] = useState(false);
  const [tab, setTab] = useState(0);
  const tabs = [
    tr("Contas", "Accounts"),
    tr("Modelos", "Models"),
    tr("Teste de inferência", "Inference test"),
  ];
  function panel(i: number) {
    return {
      role: "tabpanel",
      id: "provider-panel-" + i,
      "aria-labelledby": "provider-tab-" + i,
      hidden: tab !== i,
      tabIndex: 0,
    };
  }
  const [filter, setFilter] = useState("");
  const status: Record<string, string> = {
    ok: tr("Válida segundo o OpenClaw", "Valid according to OpenClaw"),
    static: tr("Configurada", "Configured"),
    configured: tr("Credencial configurada", "Credential configured"),
    missing: tr("Sem credencial detectada", "No credentials detected"),
    expired: tr("Expirada", "Expired"),
    expiring: tr("Próxima do vencimento", "Expiring"),
    rate_limit: tr(
      "Limite atingido. Aguarde e tente novamente.",
      "Rate limited. Try again later.",
    ),
    auth: tr(
      "Credencial recusada. Confira a conta e reautentique.",
      "Credentials rejected. Check your account and sign in again.",
    ),
    billing: tr(
      "Confira o saldo e a cobrança no provedor.",
      "Check balance and billing with the provider.",
    ),
    unavailable: tr("Serviço indisponível", "Service unavailable"),
    timeout: tr("Tempo esgotado", "Timed out"),
    cooldown: tr("Temporariamente bloqueada", "Temporarily blocked"),
    disabled: tr("Desativada", "Disabled"),
    no_model: tr("Nenhum modelo para testar", "No model to test"),
    format: tr("Resposta sem texto válido", "No valid text response"),
    unknown: tr("Não confirmado", "Unconfirmed"),
  };
  const method: Record<string, string> = {
    oauth: "OAuth",
    "device-code": tr("Código de dispositivo", "Device code"),
    secret: tr("Credencial no painel oficial", "Credential in official panel"),
    "api-key": tr("Chave de API", "API key"),
  };
  const errors: Record<string, string> = {
    ...workspaceErrors(tr),
    provider_status: tr(
      "Não foi possível consultar o agente main. Confira o OpenClaw.",
      "Cannot read agent main. Check OpenClaw.",
    ),
    provider_browser: tr(
      "Não foi possível abrir o painel local. Verifique o Gateway e o navegador padrão.",
      "Cannot open local panel. Check Gateway and default browser.",
    ),
    provider_method: tr(
      "Método indisponível. Atualize a lista.",
      "Method unavailable. Refresh the list.",
    ),
    provider_probe: tr(
      "Teste inconclusivo. Confira o serviço e a conexão antes de repetir.",
      "Inconclusive test. Check service and connection before retrying.",
    ),
  };
  const rows = snapshot?.providers || [];
  const current = rows.find((p) => p.provider === selected);
  const models =
    snapshot?.models.filter(
      (m) =>
        m.key.startsWith(selected + "/") &&
        m.key.toLowerCase().includes(filter.toLowerCase()),
    ) || [];
  function choose(id: string) {
    select(id);
    setMessage("");
    setProbe(undefined);
    setFilter("");
  }
  async function request(
    op: "providers" | "provider-login" | "provider-probe",
    fresh = false,
  ) {
    if (!api) {
      setMessage(
        tr(
          "Disponível no aplicativo instalado.",
          "Available in the installed app.",
        ),
      );
      return;
    }
    if (lock.current) return;
    if (op !== "providers" && !current) return;
    if (
      op === "provider-login" &&
      !window.confirm(
        tr(
          "No OpenClaw, confira o agente main. A opção de testar e usar pode gerar cobrança e trocar o modelo. Abrir a página de contas de ",
          "Check agent main. Test and use may incur charges and change the model. Open OpenClaw accounts for ",
        ) +
          nameOf(selected) +
          "?",
      )
    )
      return;
    if (
      op === "provider-probe" &&
      !window.confirm(
        tr(
          "O OpenClaw poderá enviar uma solicitação por credencial e escolher o modelo de teste. Pode consumir franquia ou gerar cobrança de API. Testar agora?",
          "OpenClaw may send one request per credential and choose the test model. Usage or API charges may apply. Test now?",
        ) +
          "\n" +
          nameOf(selected),
      )
    )
      return;
    lock.current = true;
    setBusy(true);
    setMessage("");
    setProbe(undefined);
    setReturning(false);
    if (op === "providers") setSnapshot(undefined);
    try {
      const result = await api.invoke("workspace", {
        action: op === "providers" ? op : op + ":" + selected,
      });
      if (op === "providers") {
        const data = result as Snapshot;
        if (!Array.isArray(data.providers) || !Array.isArray(data.models))
          throw Error();
        setSnapshot(data);
        choose(
          !fresh && data.providers.some((p) => p.provider === selected)
            ? selected
            : data.providers.find((p) => p.configured)?.provider ||
                data.providers[0]?.provider ||
                "",
        );
      } else if (op === "provider-login") {
        setMessage(
          tr(
            "No navegador, confirme o agente main e conclua o login. Volte aqui para conferir a conta. A opção de testar e usar pode gerar cobrança e trocar o modelo.",
            "In your browser, check agent main and finish sign-in. Return here to verify. Test and use may incur charges and change the model.",
          ),
        );
        setReturning(true);
      } else setProbe(result as Probe);
    } catch (e) {
      setMessage(
        errors[String(e)] ||
          tr(
            "Consulta indisponível. Tente novamente.",
            "Check unavailable. Retry.",
          ),
      );
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }
  useEffect(() => {
    if (!returning) return;
    function refresh() {
      if (dialog.current?.open) void request("providers");
    }
    window.addEventListener("focus", refresh);
    return () => window.removeEventListener("focus", refresh);
  }, [returning, selected]);
  function finish(sync = false) {
    dialog.current?.close();
    if (sync) void onSync();
    else void onCheck();
  }
  return (
    <>
      <button
        className="link"
        disabled={disabled}
        onClick={() => {
          setTab(0);
          dialog.current?.showModal();
          void request("providers", true);
        }}
      >
        {tr("Provedores e modelos", "Providers and models")}
      </button>
      <WorkspaceDialog
        dialog={dialog}
        title={tr("Provedores e modelos", "Providers and models")}
        tr={tr}
        locked={busy}
        className="ds-cloud ds-providers"
        onClose={() => {
          setSnapshot(undefined);
          setReturning(false);
          setProbe(undefined);
        }}
        onDismiss={() => finish()}
        actions={
          <button disabled={busy} onClick={() => void request("providers")}>
            {tr("Atualizar contas e modelos", "Refresh accounts and models")}
          </button>
        }
        status={
          <p role="status">
            {busy
              ? tr(
                  "Aguarde a verificação do OpenClaw…",
                  "Waiting for OpenClaw…",
                )
              : message}
          </p>
        }
      >
        <fieldset disabled={busy}>
          {snapshot && (
            <>
              <small>
                OpenClaw · main · {new Date(snapshot.checked).toLocaleString()}
              </small>
              <label>
                {tr("Provedor", "Provider")}
                <select
                  value={selected}
                  onChange={(e) => choose(e.target.value)}
                >
                  {rows.map((p) => (
                    <option key={p.provider} value={p.provider}>
                      {nameOf(p.provider)} · {status[p.status]}
                    </option>
                  ))}
                </select>
              </label>
              {current && (
                <>
                  <div
                    className="provider-tabs"
                    role="tablist"
                    aria-label={tr("Detalhes do provedor", "Provider details")}
                  >
                    {tabs.map((label, i) => (
                      <button
                        key={i}
                        type="button"
                        role="tab"
                        id={"provider-tab-" + i}
                        aria-controls={"provider-panel-" + i}
                        aria-selected={tab === i}
                        tabIndex={tab === i ? 0 : -1}
                        onClick={() => setTab(i)}
                        onKeyDown={(event) => {
                          const next = new Map([
                            ["ArrowRight", (i + 1) % tabs.length],
                            ["ArrowLeft", (i + tabs.length - 1) % tabs.length],
                            ["Home", 0],
                            ["End", tabs.length - 1],
                          ]).get(event.key);
                          if (next === undefined) return;
                          event.preventDefault();
                          setTab(next);
                          event.currentTarget.parentElement
                            ?.querySelectorAll("button")
                            [next].focus();
                        }}
                      >
                        {label}
                      </button>
                    ))}
                  </div>
                  <div {...panel(0)}>
                    {" "}
                    <p>
                      {tr(
                        "Você pode conectar várias contas, uma por vez. A consulta não envia pedidos de inferência.",
                        "Connect multiple accounts one at a time. This check sends no inference requests.",
                      )}
                    </p>
                    <strong>
                      {nameOf(selected)} · {status[current.status]}
                    </strong>
                    {selected === "openai" && (
                      <p>
                        {tr(
                          "Para usar a franquia, entre com ChatGPT. OAuth sozinho não confirma o plano.",
                          "To use plan allowance, sign in with ChatGPT. OAuth alone does not verify a plan.",
                        )}
                      </p>
                    )}
                    {["anthropic", "claude-cli"].includes(selected) && (
                      <p>
                        {tr(
                          "Para usar Claude Pro, entre no Claude CLI nesta máquina e escolha uma rota claude-cli/. Confira se a assinatura aparece abaixo.",
                          "For Claude Pro, sign in to Claude CLI on this host and select a claude-cli/ route. Check for the subscription below.",
                        )}
                      </p>
                    )}
                    {current.accounts.map((account, i) => (
                      <p key={i}>
                        {tr("Conta", "Account")} {i + 1} ·{" "}
                        {account.kind === "native"
                          ? "Claude CLI"
                          : account.kind === "api_key"
                            ? "API"
                            : account.kind === "oauth"
                              ? "OAuth"
                              : account.kind === "token"
                                ? "Token"
                                : tr(
                                    "Método desconhecido",
                                    "Unknown method",
                                  )}{" "}
                        · {status[account.status]}
                        <br />
                        {account.plan && (
                          <strong>
                            {selected === "openai" ? "ChatGPT " : ""}
                            {account.plan} ·{" "}
                          </strong>
                        )}
                        {account.billing === "api"
                          ? tr(
                              "API · cobrança por uso possível",
                              "API · usage charges may apply",
                            )
                          : account.billing === "subscription"
                            ? tr(
                                "Assinatura identificada · confira a franquia",
                                "Subscription detected · check allowance",
                              )
                            : tr(
                                "Cobrança desconhecida · confira o plano no provedor",
                                "Billing unknown · check your provider plan",
                              )}
                      </p>
                    ))}
                    <section>
                      <p>
                        {!snapshot.gatewayReady
                          ? tr(
                              "Métodos indisponíveis. Confira o Gateway local e atualize a lista.",
                              "Methods unavailable. Check the local Gateway and refresh.",
                            )
                          : current.methods.length
                            ? tr(
                                "Métodos informados pelo Gateway",
                                "Methods reported by Gateway",
                              ) +
                              " · " +
                              current.methods.map((v) => method[v]).join(" · ")
                            : tr(
                                "Nenhum login gráfico informado para este provedor.",
                                "No graphical login reported for this provider.",
                              )}
                      </p>
                      {current.methods.includes("api-key") && (
                        <p>
                          {tr(
                            "Uma chave de API pode gerar cobrança por uso, mesmo com assinatura.",
                            "An API key can incur usage charges even with a subscription.",
                          )}
                        </p>
                      )}
                      {current.methods.length > 0 && (
                        <button
                          type="button"
                          onClick={() => void request("provider-login")}
                        >
                          {["auth", "expired"].includes(current.status)
                            ? tr(
                                "Reautenticar no navegador",
                                "Sign in again in browser",
                              )
                            : current.configured
                              ? tr(
                                  "Gerenciar contas no navegador",
                                  "Manage accounts in browser",
                                )
                              : tr(
                                  "Conectar pelo navegador",
                                  "Connect in browser",
                                )}
                        </button>
                      )}
                    </section>
                    {selected === "openai" &&
                      current.accounts.some(
                        (a) => a.kind === "oauth" && a.status === "ok",
                      ) && (
                        <button
                          onClick={() => {
                            if (
                              window.confirm(
                                tr(
                                  "Vincular o login ao perfil Equilíbrio? O Gateway poderá reiniciar.",
                                  "Link sign-in to Equilíbrio? Gateway may restart.",
                                ),
                              )
                            )
                              finish(true);
                          }}
                        >
                          {tr("Vincular ao Equilíbrio", "Link to Equilíbrio")}
                        </button>
                      )}
                  </div>
                  <section {...panel(1)}>
                    <p>
                      {tr(
                        "Catálogo local do OpenClaw. A lista pode estar em cache e não confirma inferência.",
                        "OpenClaw local catalog. Results may be cached and do not confirm inference.",
                      )}
                    </p>
                    {!snapshot.catalogReady ? (
                      <p>
                        {tr("Catálogo indisponível", "Catalog unavailable")}
                      </p>
                    ) : (
                      <>
                        <label>
                          {tr("Pesquisar modelos", "Search models")}
                          <input
                            type="search"
                            value={filter}
                            onChange={(e) => setFilter(e.target.value)}
                          />
                        </label>
                        <strong>
                          {tr("Modelos listados", "Listed models")} ·{" "}
                          {models.length}
                        </strong>
                        <div className="ds-model-list">
                          {models.map((m, i) => (
                            <div key={i}>
                              {m.key} ·{" "}
                              {m.available
                                ? tr(
                                    "Disponível segundo o catálogo",
                                    "Reported available",
                                  )
                                : tr(
                                    "Disponibilidade não confirmada",
                                    "Availability unconfirmed",
                                  )}
                            </div>
                          ))}
                        </div>
                      </>
                    )}
                  </section>
                  <section {...panel(2)}>
                    <p>
                      {tr(
                        "Teste opcional. O OpenClaw escolhe o modelo e pode enviar uma solicitação por credencial. Isso pode consumir franquia ou gerar cobrança.",
                        "Optional test. OpenClaw chooses the model and may send one request per credential. Usage or API charges may apply.",
                      )}
                    </p>
                    {!current.configured && (
                      <p>
                        {tr(
                          "Conecte uma conta na aba Contas para testar.",
                          "Connect an account on the Accounts tab to test.",
                        )}
                      </p>
                    )}
                    {current.configured && (
                      <button
                        type="button"
                        onClick={() => void request("provider-probe")}
                      >
                        {tr(
                          "Testar inferência · pode haver cobrança",
                          "Test inference · charges may apply",
                        )}
                      </button>
                    )}
                    {probe && (
                      <div role="status">
                        <small>
                          {new Date(probe.checked).toLocaleString()}
                        </small>
                        {probe.results.length ? (
                          probe.results.map((r, i) => (
                            <p key={i}>
                              {r.model || selected} ·{" "}
                              {r.status === "ok"
                                ? tr(
                                    "Inferência comprovada neste teste",
                                    "Inference verified in this test",
                                  )
                                : status[r.status]}
                            </p>
                          ))
                        ) : (
                          <p>{status.no_model}</p>
                        )}
                      </div>
                    )}
                  </section>
                </>
              )}
            </>
          )}
        </fieldset>
      </WorkspaceDialog>
    </>
  );
}
