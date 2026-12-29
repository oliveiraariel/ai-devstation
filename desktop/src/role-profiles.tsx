import { WorkspaceAction } from "./workspace-action";
import { SlidersHorizontal } from "lucide-react";
import { WorkspaceDialog } from "./workspace-dialog";
import { useRef, useState } from "react";
import { workspaceErrors } from "./workspace";

type T = (pt: string, en: string) => string;
type Route = { model: string; thinking: string };
type Profile = {
  version: 1;
  name: string;
  purpose: string;
  routes: Record<string, Route>;
};
type Data = {
  active: string;
  profiles: Record<string, Profile>;
  roleAgents?: Record<string, string>;
  agentModels?: Record<string, Record<string, string[]>>;
  models?: Record<string, string[]>;
  selected?: string;
  stamp: string;
  capabilities: {
    groups: Record<string, string[]>;
    purposes: string[];
    fields: string[];
  };
  verified?: { role: string; model: string; timestamp: string }[];
};
const api = (
  window as Window & {
    __TAURI__?: {
      core: { invoke: (name: string, args: object) => Promise<unknown> };
    };
  }
).__TAURI__?.core;

export function RoleProfiles({
  tr,
  disabled,
  onCheck,
}: {
  tr: T;
  disabled: boolean;
  onCheck: () => Promise<void>;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const lock = useRef(false);
  const [busy, setBusy] = useState(false);
  const [operation, setOperation] = useState("");
  const [state, setState] = useState<Data>();
  const [key, select] = useState("");
  const [fresh, setFresh] = useState(false);
  const [draft, edit] = useState<Profile>();
  const [note, notify] = useState("");
  const [transfer, show] = useState<"import" | "export">();
  const [portable, fill] = useState("");
  const [consent, approve] = useState(false);
  const roles: Record<string, string> = {
    chat: tr("Conversa", "Chat"),
    planner: tr("Planejamento", "Planning"),
    worker1: tr("Executor 1", "Worker 1"),
    worker2: tr("Executor 2", "Worker 2"),
    worker3: tr("Executor 3", "Worker 3"),
    specialist: tr("Especialista", "Specialist"),
    direct: tr("Execução direta", "Direct fallback"),
    reviewer: tr("Revisão independente", "Independent review"),
  };
  const purposes: Record<string, string> = {
    general: tr("Geral", "General"),
    study: tr("Estudos", "Study"),
    code: tr("Desenvolvimento", "Development"),
    research: tr("Pesquisa", "Research"),
    review: tr("Revisão", "Review"),
  };
  const groups = state?.capabilities.groups ?? {};
  const labels: Record<string, string> = {
    orchestrator: tr("Orquestrador", "Orchestrator"),
    executor: tr("Executor", "Worker"),
    reviewer: tr("Revisor", "Reviewer"),
  };
  const fields = state?.capabilities.fields ?? [];
  const current = state?.profiles[key];
  const item = draft ?? current;
  function catalog(role: string): Record<string, string[]> {
    if (!state?.agentModels) return state?.models ?? {};
    return state.agentModels[state.roleAgents?.[role] ?? ""] ?? {};
  }
  const incompatible = Object.entries(item?.routes ?? {}).filter(
    ([role, r]) => role !== "chat" && !catalog(role)[r.model]?.includes(r.thinking),
  );
  const invalid = incompatible.length > 0;
  const clear = () => {
    setFresh(false);
    edit(undefined);
    notify("");
    approve(false);
    show(undefined);
    fill("");
  };
  const errors: Record<string, string> = {
    ...workspaceErrors(tr),
    profile_invalid: tr(
      "Revise o nome, a finalidade e os campos do perfil. Use um nome exclusivo e somente os campos do formato exportado.",
      "Check the unique name, purpose and profile fields. Use only the exported fields.",
    ),
    profile_locked: tr(
      "O catálogo mudou. Cancele a edição e atualize o catálogo antes de tentar novamente.",
      "Profile changed. Refresh the catalog and choose Edit.",
    ),
    profile_model: tr(
      "Modelo ou nível indisponível. Atualize o catálogo e substitua a escolha.",
      "Unavailable model or level. Refresh and replace it.",
    ),
    profile_consent: tr(
      "Confirme a possibilidade de cobrança.",
      "Confirm possible charges.",
    ),
    profile_upgrade: tr(
      "Use Reparar para atualizar o Adaptive antes de ativar.",
      "Use Repair to update Adaptive before activating.",
    ),
    backup_reverted: tr(
      "Falha na ativação. O perfil anterior foi restaurado.",
      "Activation failed. Previous profile restored.",
    ),
    backup_recovery: tr(
      "Falha ao reativar os serviços. Confira o Gateway e a configuração antes de continuar.",
      "Service recovery failed. Check the Gateway and configuration before continuing.",
    ),
  };
  async function request(op: string, data: object = {}) {
    if (!api || lock.current) return;
    lock.current = true;
    setBusy(true);
    setOperation(op);
    notify("");
    try {
      const result = (await api.invoke("role_profiles", {
        op,
        data: op === "list" ? {} : { ...data, stamp: state?.stamp },
      })) as Data;
      if (
        !result?.profiles?.equilibrio ||
        !result.stamp ||
        (op === "list" && !result.capabilities?.groups)
      )
        throw Error();
      setState((old) => ({ ...old, ...result }));
      clear();
      select(result.selected ?? result.active);
      if (op === "activate") {
        notify(
          tr(
            "Perfil ativado para novos projetos.",
            "Profile activated for new projects.",
          ),
        );
        void onCheck();
      }
      if (op === "save")
        notify(
          tr(
            "Salvo. Ative o perfil quando estiver pronto.",
            "Saved. Activate the profile when ready.",
          ),
        );
    } catch (e) {
      notify(
        errors[String(e)] ??
          tr(
            "Não foi possível concluir. Confira o ambiente e tente de novo.",
            "Could not complete. Check the environment and retry.",
          ),
      );
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }
  function change(role: string, row: Route) {
    if (!draft) return;
    const routes = { ...draft.routes };
    for (const id of groups[role]) {
      routes[id] = {
        model: row.model || routes[id].model,
        thinking: row.thinking || routes[id].thinking,
      };
    }
    if (fresh) {
      routes.direct = routes.planner;
      routes.specialist = routes.worker1;
    }
    edit({ ...draft, routes });
  }
  // Active snapshots must stay immutable until a replacement is authorized.
  function beginEdit(source: Profile, asRevision: boolean) {
    if (!state) return;
    clear();
    if (!asRevision) {
      edit(source);
      return;
    }
    const names = new Set(
      Object.values(state.profiles).map((p) => p.name.toLowerCase()),
    );
    let name = source.name;
    for (let n = 2; names.has(name.toLowerCase()); n++) {
      const suffix = " (" + n + ")";
      name = source.name.slice(0, 48 - suffix.length).trimEnd() + suffix;
    }
    select("");
    edit({ ...source, name });
    notify(
      tr(
        "Salve a nova versão e ative-a para aplicar. A versão anterior será preservada.",
        "Save and activate the new version to apply it. The previous version is preserved.",
      ),
    );
  }
  function create(copy: boolean) {
    if (!state || !current) return;
    clear();
    select("");
    setFresh(!copy);
    const routes = { ...state.profiles.equilibrio.routes };
    for (const role of Object.values(groups).flat()) {
      const models = catalog(role);
      const model = Object.keys(models).sort()[0] ?? "";
      routes[role] = { model, thinking: models[model]?.[0] ?? "" };
    }
    routes.direct = routes.planner;
    routes.specialist = routes.worker1;
    edit(
      copy
        ? { ...current, name: "" }
        : { ...state.profiles.equilibrio, name: "", routes },
    );
  }
  const title = tr("Perfis de execução", "Execution profiles");
  return (
    <>
      <WorkspaceAction
        icon={SlidersHorizontal}
        help={tr(
          "Escolha e edite o perfil usado pelo Adaptive nos projetos.",
          "Select and edit the Adaptive project profile.",
        )}
        className="link"
        disabled={disabled || busy}
        onClick={() => {
          clear();
          setState(undefined);
          dialog.current?.showModal();
          void request("list");
        }}
      >
        {title}
      </WorkspaceAction>
      <WorkspaceDialog
        dialog={dialog}
        title={title}
        tr={tr}
        locked={busy}
        className="ds-providers ds-roles"
        status={
          <div role="status">
            {busy
              ? operation === "activate"
                ? tr(
                    "Aguardando o Gateway e validando os agentes. Mantenha a janela aberta…",
                    "Waiting for the Gateway and checking agents. Keep this window open…",
                  )
                : tr("Verificando o ambiente…", "Checking environment…")
              : note}
          </div>
        }
      >
        <p>
          {tr(
            "O OpenClaw controla a conversa. O Adaptive usa este perfil em novos projetos. Alterar o Executor aplica a escolha aos três executores.",
            "Manage the chat model in OpenClaw. Adaptive uses this profile for new projects. Worker changes apply to all three workers.",
          )}
        </p>
        <fieldset disabled={busy}>
          {state && (
            <>
              <strong>
                {tr("Ativo", "Active")} · {state.profiles[state.active].name}
              </strong>
              {!draft && (
                <>
                  <label>
                    {tr("Perfil salvo", "Saved profile")}
                    <select
                      value={key}
                      onChange={(e) => {
                        clear();
                        select(e.target.value);
                      }}
                    >
                      {Object.entries(state.profiles).map(([id, p]) => (
                        <option key={id} value={id}>
                          {p.name} · {purposes[p.purpose]}
                        </option>
                      ))}
                    </select>
                  </label>
                  <div className="ds-workspace-actions">
                    <button onClick={() => create(false)}>
                      {tr("Criar perfil", "Create profile")}
                    </button>
                    <button onClick={() => create(true)}>
                      {tr("Duplicar", "Duplicate")}
                    </button>
                    {current && (
                      <button
                        onClick={() =>
                          beginEdit(
                            current,
                            key === state.active || key === "equilibrio",
                          )
                        }
                      >
                        {tr("Editar", "Edit")}
                      </button>
                    )}
                    {current &&
                      key !== state.active &&
                      key !== "equilibrio" && (
                        <>
                          <button
                            onClick={() => {
                              if (
                                window.confirm(
                                  tr(
                                    "Excluir este perfil?",
                                    "Delete this profile?",
                                  ),
                                )
                              )
                                void request("delete", { id: key });
                            }}
                          >
                            {tr("Excluir", "Delete")}
                          </button>
                        </>
                      )}
                    <button
                      onClick={() => {
                        clear();
                        show("import");
                      }}
                    >
                      {tr("Importar", "Import")}
                    </button>
                    <button
                      onClick={() => {
                        clear();
                        show("export");
                        fill(JSON.stringify(current, null, 2));
                      }}
                    >
                      {tr("Exportar", "Export")}
                    </button>
                    <button onClick={() => void request("list")}>
                      {tr("Atualizar catálogo", "Refresh catalog")}
                    </button>
                  </div>
                </>
              )}
              {transfer && (
                <>
                  <label>
                    {transfer === "export"
                      ? tr(
                          "Copie o JSON sem credenciais. Confira o nome antes de compartilhar.",
                          "Copy credential-free JSON. Check the name before sharing.",
                        )
                      : tr(
                          "Cole o JSON de um perfil com nome exclusivo.",
                          "Paste profile JSON with a unique name.",
                        )}
                    <textarea
                      rows={6}
                      maxLength={7500}
                      value={portable}
                      readOnly={transfer === "export"}
                      onFocus={(e) => {
                        if (transfer === "export") e.target.select();
                      }}
                      onChange={(e) => fill(e.target.value)}
                    />
                  </label>
                  {transfer === "import" && (
                    <button
                      onClick={() => {
                        try {
                          void request("save", {
                            profile: JSON.parse(portable),
                          });
                        } catch {
                          notify(errors.profile_invalid);
                        }
                      }}
                    >
                      {tr("Validar e importar", "Validate and import")}
                    </button>
                  )}
                  <button onClick={clear}>{tr("Voltar", "Back")}</button>
                </>
              )}
              {draft && (
                <>
                  <label>
                    {tr("Nome do perfil", "Profile name")}
                    <input
                      maxLength={48}
                      value={draft.name}
                      onChange={(e) => edit({ ...draft, name: e.target.value })}
                    />
                  </label>
                  <label>
                    {tr("Finalidade", "Purpose")}
                    <select
                      value={draft.purpose}
                      onChange={(e) =>
                        edit({ ...draft, purpose: e.target.value })
                      }
                    >
                      {Object.entries(purposes)
                        .filter(([id]) =>
                          state.capabilities.purposes.includes(id),
                        )
                        .map(([id, name]) => (
                          <option key={id} value={id}>
                            {name}
                          </option>
                        ))}
                    </select>
                  </label>
                </>
              )}
              {item && !transfer && (
                <>
                  {invalid && (
                    <p role="alert">
                      {incompatible.map(([role, r]) => roles[role] + " · " + r.model + " · " + r.thinking).join(", ")}.{" "}
                      {tr(
                        "Confira os modelos disponíveis no OpenClaw. Para funções preservadas, ajuste o perfil original no Adaptive.",
                        "Select available models and levels before activation. Use Edit to fix flagged roles. Check OpenClaw.",
                      )}
                    </p>
                  )}
                  {Object.entries(groups).map(([id, members]) => {
                    const models = catalog(members[0]);
                    const available = Object.keys(models).sort();
                    const name = labels[id] ?? id;
                    const rows = members.map((role) => item.routes[role]);
                    const common = (field: keyof Route) =>
                      rows.every((r) => r[field] === rows[0][field])
                        ? rows[0][field]
                        : "";
                    const row = {
                      model: common("model"),
                      thinking: common("thinking"),
                    };
                    const levels = (models[rows[0].model] ?? []).filter((x) =>
                      rows.every((r) => models[r.model]?.includes(x)),
                    );
                    const mixed = tr(
                      "Valores individuais",
                      "Individual values",
                    );
                    return (
                      <div className="ds-role-row" key={id}>
                        <strong>{name}</strong>
                        {draft ? (
                          <>
                            {fields.includes("model") && (
                              <select
                                aria-label={
                                  name + " · " + tr("Modelo", "Model")
                                }
                                value={row.model}
                                onChange={(e) => {
                                  const m = e.target.value;
                                  const options = models[m];
                                  change(id, {
                                    model: m,
                                    thinking:
                                      !row.thinking &&
                                      rows.every((r) =>
                                        options.includes(r.thinking),
                                      )
                                        ? ""
                                        : options.includes(row.thinking)
                                          ? row.thinking
                                          : options[0],
                                  });
                                }}
                              >
                                {!models[row.model] && (
                                  <option value={row.model} disabled>
                                    {row.model
                                      ? row.model +
                                        " · " +
                                        tr("indisponível", "unavailable")
                                      : mixed}
                                  </option>
                                )}
                                {available.map((m) => (
                                  <option value={m} key={m}>
                                    {m}
                                  </option>
                                ))}
                              </select>
                            )}
                            {fields.includes("thinking") && (
                              <select
                                aria-label={name + " · " + tr("Nível", "Level")}
                                value={row.thinking}
                                onChange={(e) =>
                                  change(id, {
                                    ...row,
                                    thinking: e.target.value,
                                  })
                                }
                              >
                                {!levels.includes(row.thinking) && (
                                  <option value={row.thinking} disabled>
                                    {row.thinking ? row.thinking + " ⚠" : mixed}
                                  </option>
                                )}
                                {levels.map((x) => (
                                  <option key={x}>{x}</option>
                                ))}
                              </select>
                            )}
                          </>
                        ) : (
                          <span>
                            {row.model || mixed} · {row.thinking || mixed}
                          </span>
                        )}
                      </div>
                    );
                  })}
                  {Object.values(groups).some((ids) =>
                    ids.some(
                      (id) =>
                        item.routes[id].model !== item.routes[ids[0]].model ||
                        item.routes[id].thinking !==
                          item.routes[ids[0]].thinking,
                    ),
                  ) && (
                    <details>
                      <summary>
                        {tr(
                          "Conferir valores individuais",
                          "Inspect individual values",
                        )}
                      </summary>
                      {Object.values(groups)
                        .flat()
                        .map((id) => (
                          <p key={id}>
                            {roles[id]} · {item.routes[id].model} ·{" "}
                            {item.routes[id].thinking}
                          </p>
                        ))}
                    </details>
                  )}
                  {draft ? (
                    <div className="ds-workspace-actions">
                      <button
                        onClick={() => {
                          clear();
                          select(key || state.active);
                        }}
                      >
                        {tr("Cancelar", "Cancel")}
                      </button>
                      <button
                        className="primary"
                        disabled={!draft.name.trim() || !!invalid}
                        onClick={() =>
                          void request("save", {
                            id: key || null,
                            profile: { ...draft, name: draft.name.trim() },
                          })
                        }
                      >
                        {tr("Salvar perfil", "Save profile")}
                      </button>
                    </div>
                  ) : (
                    key !== state.active && (
                      <>
                        <p>
                          {tr(
                            "O perfil será o padrão do Adaptive para novos projetos. Retomadas mantêm a escolha anterior.",
                            "This will be the Adaptive default for new projects. Resumed projects retain prior routes.",
                          )}
                        </p>
                        {key !== "equilibrio" && (
                          <label>
                            <input
                              type="checkbox"
                              checked={consent}
                              onChange={(e) => approve(e.target.checked)}
                            />
                            {tr(
                              "Autorizo o uso das contas configuradas para estes modelos, inclusive API paga e consumo de franquia.",
                              "I authorize configured accounts for these models, including paid API and quota usage.",
                            )}
                          </label>
                        )}
                        <button
                          className="primary"
                          disabled={
                            !!invalid || (key !== "equilibrio" && !consent)
                          }
                          onClick={() =>
                            void request("activate", {
                              id: key,
                              profile: item,
                              authorized: consent,
                            })
                          }
                        >
                          {tr("Ativar perfil", "Activate profile")}
                        </button>
                      </>
                    )
                  )}
                </>
              )}
              {!draft && !!state.verified?.length && (
                <details>
                  <summary>
                    {tr(
                      "Últimas execuções verificadas",
                      "Recent verified runs",
                    )}
                  </summary>
                  {state.verified.map((v, i) => (
                    <p key={i}>
                      {new Date(v.timestamp).toLocaleString()} · {roles[v.role]}{" "}
                      · {v.model}
                    </p>
                  ))}
                </details>
              )}
            </>
          )}
        </fieldset>
      </WorkspaceDialog>
    </>
  );
}
