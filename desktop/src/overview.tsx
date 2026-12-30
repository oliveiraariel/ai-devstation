import { GitHubAccess } from "./github";
import { OverviewTabs, panelProps, type OverviewTab } from "./overview-tabs";
import { Workspace, LegacyScheduleNotice } from "./workspace";
import React, { useEffect, useState, useRef } from "react";
import {
  RefreshCw,
  ChevronDown,
  ArrowRight,
  Monitor,
  WifiOff,
  ShieldCheck,
} from "lucide-react";
import { index } from "./plans";
import sample from "./sample.json";
import "./overview.css";

type Snapshot = Omit<typeof sample, "tools" | "desktop" | "release" | "os"> & {
  live?: boolean;
  limited?: boolean;
  environment?: Record<string, boolean>;
  desktop: string | null;
  release: string | null;
  os: string | null;
  tools: (Omit<(typeof sample.tools)[number], "candidate" | "version"> & {
    actions?: string[];
    owners?: string[];
    route?: string;
    download?: number | null;
    versions?: {
      active: boolean;
      version: string | null;
      source: string | null;
    }[];
    candidate: string | null;
    version: string | null;
  })[];
};
type Sources = Record<
  string,
  {
    version: string;
    kind: string;
    host: string;
    checked: number;
    cached: boolean;
    alternate: boolean;
  }
>;
type Releases = Record<
  string,
  { latest: string; lines: Record<string, string> } | null
>;
const sites: Record<string, string> = {
  git: "kernel.org · Git",
  gh: "GitHub · cli/cli",
  code: "update.code.visualstudio.com",
  python3: "python.org",
  node: "nodejs.org",
  npm: "registry.npmjs.org/npm",
  openclaw: "registry.npmjs.org/openclaw",
};
const example: Snapshot = {
  ...sample,
  services: sample.services.map((s, i) => ({
    ...s,
    relation: i ? "SameNode" : "DifferentNode",
  })),
  tools: sample.tools.map((t, i) => {
    const version = [
      "2.50.0",
      "2.80.0",
      null,
      "3.13.2",
      "24.24.0",
      "11.21.3",
      null,
    ][i];
    const candidate = [
      "2.52.0",
      "2.80.0",
      null,
      null,
      "24.24.0",
      "11.21.3",
      null,
    ][i];
    return {
      ...t,
      copies: version ? 1 : 0,
      version,
      candidate,
      source: version ? "dpkg" : "unknown",
      freshness: candidate
        ? candidate === version
          ? "Same"
          : "Outdated"
        : "Unknown",
    };
  }),
};
function compare(local: string | null, ref: string | null) {
  const parts = (s: string | null) =>
    s && /^v?\d+(?:\.\d+){1,5}$/.test(s)
      ? s.replace(/^v/, "").split(".").map(Number)
      : null;
  const a = parts(local),
    b = parts(ref);
  if (!a || !b || ![...a, ...b].every(Number.isSafeInteger)) return "Unknown";
  if (a.length !== b.length) return "Unknown";
  for (let i = 0; i < a.length; i++)
    if (a[i] !== b[i]) return a[i] < b[i] ? "Outdated" : "LocalNewer";
  return "Same";
}
const invoke = (
  window as Window & {
    __TAURI__?: {
      core: { invoke: (cmd: string, args?: object) => Promise<Snapshot> };
    };
  }
).__TAURI__?.core.invoke;

export function useInventory(lang: "pt" | "en", chosen: string[]) {
  const tr = (pt: string, en: string) => (lang === "pt" ? pt : en);
  const [filter, setFilter] = useState<number | null>(null);
  const [registry, setRegistry] = useState<Sources>({});
  const [looking, setLooking] = useState(false);
  const pending = useRef<Promise<void> | null>(null);
  async function syncSources() {
    if (!invoke) return;
    if (pending.current) return pending.current;
    setLooking(true);
    const read = async (ids: string[]) => {
      const result = (await invoke("registry_updates", {
        ids,
      })) as unknown as Sources;
      if (result && !("tools" in result) && typeof result === "object")
        setRegistry(result);
    };
    pending.current = (async () => {
      await read(["cache"]).catch(() => {});
      if (navigator.onLine) await read([]).catch(() => {});
    })().finally(() => {
      setLooking(false);
      pending.current = null;
    });
    return pending.current;
  }
  const [demo, setDemo] = useState(!invoke);
  const [feeds, setFeeds] = useState<Releases>({});
  const inFlight = useRef(false);
  const [fetching, setFetching] = useState(false);
  const [checked, setChecked] = useState(false);
  async function query() {
    if (!invoke || !navigator.onLine || inFlight.current) return;
    inFlight.current = true;
    setFetching(true);
    try {
      setFeeds((await invoke("releases")) as unknown as Releases);
    } catch {
      setFeeds({});
    } finally {
      inFlight.current = false;
      setFetching(false);
      setChecked(true);
    }
  }
  const [online, setOnline] = useState(navigator.onLine);
  const [data, setData] = useState<Snapshot | null>(invoke ? null : sample);
  const [busy, setBusy] = useState(!!invoke);
  const [scanStage, setScanStage] = useState<"sources" | "inventory">(
    "sources",
  );
  const [failed, setFailed] = useState(false);
  const generation = useRef(0);
  async function refresh() {
    if (!invoke) return;
    const id = ++generation.current;
    setBusy(true);
    setScanStage("sources");
    setFeeds({});
    setChecked(false);
    void query();
    setFailed(false);
    let timer: number | undefined;
    try {
      // Start public metadata first. A slow site cannot hold the local scan hostage.
      await Promise.race([
        syncSources(),
        new Promise((resolve) => window.setTimeout(resolve, 2500)),
      ]);
      if (id === generation.current) setScanStage("inventory");
      const next = await Promise.race([
        invoke("inventory"),
        new Promise<never>((_, reject) => {
          timer = window.setTimeout(reject, 15000);
        }),
      ]);
      if (
        !Array.isArray(next.tools) ||
        !Array.isArray(next.services) ||
        !Number.isFinite(next.time)
      )
        throw Error();
      if (id === generation.current) {
        setData(next);
      }
    } catch {
      if (id === generation.current) setFailed(true);
    } finally {
      clearTimeout(timer);
      if (id === generation.current) setBusy(false);
    }
  }
  useEffect(() => {
    const update = () => {
      setOnline(navigator.onLine);
      if (navigator.onLine) {
        void query();
        void syncSources();
      }
    };
    window.addEventListener("online", update);
    window.addEventListener("offline", update);
    void refresh();
    return () => {
      generation.current++;
      window.removeEventListener("online", update);
      window.removeEventListener("offline", update);
    };
  }, []);
  const rows = (demo ? example : data)?.tools ?? [];

  const required = rows.filter((t) => chosen.includes(t.id));
  const detected = required.filter((t) => t.presence === "Present").length;
  const missing = required.filter((t) => t.presence === "AbsentInScope");
  const unverified =
    chosen.length - required.filter((t) => t.presence !== "Unknown").length;
  const name = (id: string) => index.get(id)?.name ?? id;
  const labels = [
    tr("Atualizadas", "Up to date"),
    tr("Atualizações disponíveis", "Updates available"),
    tr("Não instaladas", "Not installed"),
    tr("Requerem atenção", "Needs attention"),
    tr("Outras instaladas", "Other installed tools"),
  ];
  const states = [
    tr("Atualizada", "Up to date"),
    tr("Atualização disponível", "Update available"),
    tr("Não instalada", "Not installed"),
    tr("Configuração pendente", "Setup pending"),
    tr("Instalada", "Installed"),
  ];
  const services = (demo ? example : data)?.services ?? [];
  const entries = rows.map((t) => {
    const feed = online ? feeds[t.id] : null;
    const parts = t.version?.replace(/^v/, "").split(".");
    const line =
      parts &&
      (t.id === "node"
        ? parts[0]
        : t.id === "python3"
          ? parts.slice(0, 2).join(".")
          : null);
    const official = line ? feed?.lines?.[line] : feed?.latest;
    const apt = t.source === "dpkg";
    const ref = registry[t.id];
    const fresh = ref && !ref.cached && online ? ref.version : null;
    const database = t.id === "Oracle AI Database Free";
    const recovery = database && t.source === "Oracle recovery";
    const readonlyOracle =
      t.id === "Oracle SQL Developer Desktop" ||
      (database && t.source !== "Oracle SQL");

    const comparable =
      database ||
      t.id === "Oracle SQL Developer for VS Code" ||
      ["DevStation", "npm-user", "pip-user"].includes(t.source) ||
      (t.source === "Flatpak" && ref?.kind === "flat");
    const upstream = feed?.latest ?? fresh;
    // A matching live reference can confirm a version without authorizing a change.
    const matchesLive =
      !apt &&
      t.id !== "python3" &&
      t.id !== "Oracle HR" &&
      !line &&
      compare(t.version, fresh) === "Same";
    const candidate = apt
      ? t.candidate
      : t.id === "python3"
        ? null
        : (t.candidate ??
          official ??
          (comparable || readonlyOracle || matchesLive ? fresh : null));
    const status =
      t.version && t.version === candidate
        ? "Same"
        : apt
          ? t.freshness
          : compare(t.version, candidate);
    const referenceOnly =
      (readonlyOracle || (t.actions && !t.actions.includes("update"))) &&
      status === "Outdated";
    const fallback = !candidate && t.id !== "python3" ? upstream : null;
    const saved = !candidate && !fallback && ref && (ref.cached || !online);
    const display =
      t.id === "Oracle HR"
        ? tr("Não se aplica", "Not applicable")
        : (candidate ?? fallback ?? (saved ? ref.version : null));
    const mismatch =
      t.id === "node" && services.some((s) => s.relation === "DifferentNode");
    const absent = t.presence === "AbsentInScope";
    const state = recovery
      ? 1
      : t.partial || t.presence === "Unknown"
        ? 3
        : absent
          ? 2
          : mismatch
            ? 3
            : !t.version || !candidate
              ? 4
              : status === "Same"
                ? 0
                : status === "Outdated" && !referenceOnly
                  ? 1
                  : 4;
    const reason = recovery
      ? tr(
          "Migração interrompida. Use Atualizar para restaurar o banco original.",
          "Interrupted migration. Use Update to restore the original database.",
        )
      : t.partial || t.presence === "Unknown"
        ? tr(
            "Não foi possível confirmar a presença nas fontes pesquisadas.",
            "Incomplete scan. Check permissions and paths.",
          )
        : absent
          ? tr(
              "Item não encontrado nas fontes pesquisadas. Outras instalações podem existir.",
              "Executable not found in searched locations. Other installations may exist.",
            )
          : mismatch
            ? tr(
                "Um serviço aponta para outro Node.js. Confira as definições abaixo.",
                "A service references another Node.js. Check its configuration below.",
              )
            : !t.version
              ? tr(
                  "Versão local não confirmada.",
                  "Executable found without a verified version.",
                )
              : !candidate
                ? apt
                  ? tr(
                      "O índice local do APT não forneceu uma versão comparável.",
                      "No comparable local APT candidate.",
                    )
                  : !online
                    ? tr(
                        "Sem rede para consultar a fonte.",
                        "Offline. Source unavailable.",
                      )
                    : fetching
                      ? tr(
                          "Consultando a fonte oficial…",
                          "Contacting official source…",
                        )
                      : feed
                        ? tr(
                            "A linha instalada não tem referência compatível.",
                            "No compatible release for this line.",
                          )
                        : tr(
                            "Fonte indisponível ou resposta inválida.",
                            "Source unavailable or invalid response.",
                          )
                : status === "LocalNewer"
                  ? tr(
                      "Versão local superior à referência. Confira o canal.",
                      "Local version newer than reference. Check channel.",
                    )
                  : status === "Unknown"
                    ? tr(
                        "Formatos de versão incompatíveis.",
                        "Incompatible version formats.",
                      )
                    : states[state];
    return {
      t,
      state,
      reason: t.id === "openclaw" && t.partial
        ? tr("Confira o executável e a pasta do OpenClaw. A instalação não pôde ser confirmada.", "Check the OpenClaw executable and package directory. Installation could not be confirmed.")
        : reason,
      candidate,
      display,
      ref,
      saved,
      fallback,
      referenceOnly,
      channel: apt
        ? "APT"
        : t.source === "Flatpak"
          ? "Flatpak"
          : ref && !feed
            ? ref.host
            : t.id === "node" && line
              ? "LTS " + line
              : line || sites[t.id] || t.source,
      latest: upstream,
    };
  });
  const shown = entries
    .filter((x) => filter === null || x.state === filter)
    .sort((a, b) =>
      name(a.t.id).localeCompare(name(b.t.id), lang, {
        numeric: true,
        sensitivity: "base",
      }),
    );
  return {
    chosen,
    tr,
    lang,
    filter,
    setFilter,
    demo,
    setDemo,
    online,
    busy,
    scanStage,
    fetching,
    refresh,
    checked,
    feeds,
    looking,
    failed,
    data,
    rows,
    detected,
    missing,
    unverified,
    labels,
    states,
    entries,
    shown,
    name,
    services,
  };
}
export function Overview({
  tab,
  setTab,
  inventory,
  profile,
  start,
  manage,
}: {
  tab: OverviewTab;
  setTab: (tab: OverviewTab) => void;
  inventory: ReturnType<typeof useInventory>;
  profile: string;
  start: () => void;
  manage: (ids: string[], action: string) => void;
}) {
  const {
    tr,
    lang,
    filter,
    setFilter,
    demo,
    setDemo,
    online,
    busy,
    scanStage,
    fetching,
    refresh,
    checked,
    feeds,
    looking,
    failed,
    data,
    detected,
    missing,
    unverified,
    labels,
    states,
    entries,
    shown,
    name,
    services,
  } = inventory;
  const statusFilter = useRef<HTMLSelectElement>(null);
  const [expanded, setExpanded] = useState(false);
  const [marked, select] = useState<string[]>([]);
  useEffect(() => select([]), [filter, data, expanded]);

  const [hrStatus, setHrStatus] = useState("");
  const [hrBusy, setHrBusy] = useState(false);
  const hrMessages: Record<string, string> = {
    custom: tr(
      "Senha personalizada preservada. A troca automática só vale para a senha gerada pela DevStation.",
      "Custom password preserved. Only generated passwords are changed.",
    ),
    policy: tr(
      "Troca de senha não confirmada. Confira a política do Oracle e tente abrir de novo para verificar a conta.",
      "Password change unconfirmed. Check the database policy and reopen to verify the account.",
    ),
    ready: tr(
      "Usuário e senha verificados · hr / hr. Abra hr → Tabelas. Se a conexão não aparecer, importe o arquivo indicado abaixo.",
      "Verified username and password · hr / hr. Open hr → Tables. If missing, import the file below.",
    ),
    import: tr(
      "Login e tabelas verificados. Importe a conexão pelo arquivo abaixo.",
      "Login and tables verified. Import the connection file below.",
    ),
    busy: tr("Aguarde a operação do DevStation terminar.", "Wait for DevStation to finish."),
    close: tr(
      "Feche o SQL Developer e tente novamente para carregar a conexão.",
      "Close SQL Developer and try again to load the connection.",
    ),
    desktop: tr(
      "Instale o SQL Developer Desktop pelo perfil Estudos.",
      "Install SQL Developer Desktop from the Study profile.",
    ),
    database: tr(
      "Banco gerenciado indisponível. Verifique o Podman, o perfil Estudos e se há migração pendente.",
      "Check Podman, the Study profile and pending migrations.",
    ),
    starting: tr(
      "O banco ainda não respondeu. Aguarde e tente novamente.",
      "Database not ready. Wait and retry.",
    ),
    account: tr(
      "Conta HR ausente ou bloqueada. Execute Instalar no perfil Estudos para verificar e reativar o laboratório.",
      "HR missing or locked. Check Oracle HR in Study.",
    ),
    tables: tr(
      "Login confirmado. Faltam tabelas do HR. Os dados foram preservados.",
      "Signed in. HR tables missing. Data preserved.",
    ),
    credentials: tr(
      "Confira a existência e as permissões de ~/.local/share/ai-devstation/oracle-hr.txt.",
      "Check ~/.local/share/ai-devstation/oracle-hr.txt and its permissions.",
    ),
    login: tr(
      "O login HR falhou. Confira a senha e o serviço FREEPDB1.",
      "HR sign-in failed. Check password and FREEPDB1.",
    ),
    port: tr(
      "Confira a porta local 127.0.0.1 em 1521 no Podman.",
      "Check Podman port 1521 on 127.0.0.1.",
    ),
    profile: tr(
      "Confira as permissões do perfil do SQL Developer.",
      "Check SQL Developer profile permissions.",
    ),
    conflict: tr(
      "Já existe outra conexão hr. Renomeie-a para continuar.",
      "Rename the conflicting hr connection.",
    ),
    unavailable: tr(
      "Não foi possível abrir o Oracle HR. Confira o banco e o SQL Developer.",
      "Could not open HR. Check the database and SQL Developer.",
    ),
  };
  async function openHr(password: boolean) {
    if (!invoke || hrBusy) return;
    setHrBusy(true);
    try {
      const result = String(await invoke("oracle_hr", { password }));
      if (result !== "closed") setHrStatus(result);
    } catch {
      setHrStatus("unavailable");
    } finally {
      setHrBusy(false);
    }
  }
  const canManage = !!invoke && !demo;
  const allowed = (id: string) =>
    selectedRows.every((x) => !x.t.actions || x.t.actions.includes(id));
  const visible = shown.filter(
    (x) =>
      filter !== null ||
      x.t.presence === "Present" ||
      (expanded && x.state === 2),
  );
  const selectedRows = visible.filter((x) => marked.includes(x.t.id));
  const selected = selectedRows.map((x) => x.t.id);
  const present = selectedRows.every((x) => x.t.presence === "Present");
  const actions = [
    [
      "install",
      tr("Instalar", "Install"),
      selectedRows.every((x) => x.t.presence === "AbsentInScope"),
    ],
    [
      "update",
      tr("Atualizar", "Update"),
      selectedRows.every((x) => x.state === 1),
    ],
    [
      "reinstall",
      tr("Reinstalar", "Reinstall"),
      present &&
        !selected.some((id) =>
          ["Oracle AI Database Free", "Oracle HR"].includes(id),
        ),
    ],
    [
      "remove",
      tr("Desinstalar", "Uninstall"),
      present && !selectedRows.some((x) => x.t.source === "Oracle recovery"),
    ],
  ] as const;
  const installed = shown.filter((x) => x.t.presence === "Present");
  const absent = shown.filter((x) => x.state === 2);
  const unknown = shown.filter(
    (x) => x.t.presence !== "Present" && x.state !== 2,
  );
  const renderRows = (list: typeof shown) =>
    list.map(
      ({
        t,
        state,
        candidate,
        channel,
        reason,
        latest,
        display,
        saved,
        ref,
        fallback,
        referenceOnly,
      }) => (
        <div
          key={t.id}
          className={canManage ? "ov-selectable" : ""}
          data-selected={selected.includes(t.id)}
        >
          {canManage && (
            <input
              type="checkbox"
              aria-label={tr("Selecionar ", "Select ") + name(t.id)}
              disabled={busy || failed || t.presence === "Unknown"}
              checked={selected.includes(t.id)}
              onChange={() =>
                select((old) =>
                  old.includes(t.id)
                    ? old.filter((x) => x !== t.id)
                    : [...old, t.id],
                )
              }
            />
          )}
          <details data-tool={t.id} className="tool-detail">
            <summary className={"ov-row state" + state}>
              <strong>{name(t.id)}</strong>
              <span>
                {t.id === "Oracle HR" && t.presence === "Present"
                  ? tr("Esquema HR", "HR schema")
                  : (t.version ??
                    (t.presence === "Present"
                      ? tr("Sem versão", "No version")
                      : "—"))}
              </span>
              <span>
                {display ?? "—"}
                {saved ? (
                  <small className="ov-latest">
                    {tr("Em cache", "Cached")}
                  </small>
                ) : fallback || referenceOnly ? (
                  <small className="ov-latest">
                    {tr("Referência", "Reference")}
                  </small>
                ) : null}
                {t.id !== "python3" &&
                  sites[t.id] &&
                  latest &&
                  latest !== display && (
                    <small className="ov-latest">
                      {t.id === "openclaw" ? tr("Referência npm", "npm reference") : tr("Oficial", "Upstream")} · {latest}
                    </small>
                  )}
              </span>
              <span className="status-dot">
                {t.source === "Oracle recovery"
                  ? tr("Restaurar banco", "Restore database")
                  : t.presence === "Unknown"
                    ? tr("Falha de leitura", "Read failed")
                    : state === 4 && t.presence === "Present"
                      ? tr("Instalada", "Installed")
                      : states[state]}
              </span>
            </summary>
            <div className="explain">
              <strong>
                {t.id === "Oracle HR"
                  ? tr(
                      "Esquema de dados sem versão própria.",
                      "Data schema without an independent version.",
                    )
                  : reason}
              </strong>
              {t.id === "openclaw" && t.candidate && (
                <p>
                  {tr("Versão usada pelo DevStation", "DevStation target version")} · {t.candidate}.
                  {" "}{tr("Outras versões do npm aparecem apenas para consulta.", "Other npm versions are shown for reference only.")}
                </p>
              )}
              {t.route && (
                <p>
                  {tr("Canal de instalação", "Install channel")} · {t.route}
                </p>
              )}
              {t.actions && t.presence === "Present" && (
                <p>
                  {tr(
                    "Operações sujeitas à revisão",
                    "Actions subject to review",
                  )}{" "}
                  ·{" "}
                  {actions
                    .filter(([id]) => t.actions!.includes(id))
                    .map(([, label]) => label)
                    .join(" · ") || tr("Somente consulta", "Read only")}
                </p>
              )}
              {ref && (
                <p>
                  {ref.host} · {ref.version} ·{" "}
                  {new Date(ref.checked * 1000).toLocaleString(
                    lang === "pt" ? "pt-BR" : "en-US",
                  )}
                  {ref.alternate
                    ? tr(" · Fonte alternativa", " · Alternate source")
                    : ""}
                  {ref.cached || !online
                    ? tr(
                        " · Última consulta válida, sem confirmação atual.",
                        " · Last known value, not confirmed now.",
                      )
                    : ""}
                </p>
              )}
              {(fallback || referenceOnly) && (
                <p>
                  {tr(
                    "Versão de referência. A instalação automática depende do canal configurado.",
                    "Reference version. Automatic installation depends on the configured channel.",
                  )}
                </p>
              )}
              <p>
                {tr("Origem local", "Local source")} ·{" "}
                {t.source === "unknown" ? "—" : t.source} ·{" "}
                {tr("Canal", "Channel")} · {channel}
              </p>
              {t.id === "python3" && (
                <p>
                  {tr(
                    "O Linux distribui correções na revisão do pacote APT. A versão do python.org é apenas uma referência. Reinstalar mantém a versão atual.",
                    "Linux delivers fixes through APT package revisions. The python.org release is for reference only. Reinstall keeps the current version.",
                  )}
                </p>
              )}
              {sites[t.id] && (
                <p>
                  {tr("Fonte oficial", "Official source")} · {sites[t.id]} ·{" "}
                  {latest ??
                    tr("Sem referência externa", "No upstream reference")}
                </p>
              )}
              {t.versions?.map((v, i) => (
                <p key={i}>
                  {v.active
                    ? tr("Ativa no PATH", "Active on PATH")
                    : tr("Outra instalação", "Other installation")}{" "}
                  · {v.source || "—"} ·{" "}
                  {v.version ??
                    tr("Versão não confirmada", "Unconfirmed version")}
                </p>
              ))}
              {t.copies > 1 && (
                <p>
                  {tr("Caminhos distintos", "Distinct paths")} · {t.copies}
                </p>
              )}
            </div>
          </details>
        </div>
      ),
    );
  return (
    <section className="overview" aria-label={tr("Visão geral", "Overview")}>
      <LegacyScheduleNotice tr={tr} />
      <OverviewTabs active={tab} select={setTab} tr={tr} />
      <div className="ov-line">
        <strong>
          {invoke
            ? tr("Leitura local", "Local scan")
            : tr(
                "Amostra de teste · não é o seu computador",
                "Sample · Debian 13 · not your computer",
              )}
        </strong>
        {online && invoke && (
          <p className="ov-catalog" role="status">
            {fetching || looking
              ? tr(
                  "Atualizando fontes de versões…",
                  "Refreshing version sources…",
                )
              : checked
                ? tr("Versões disponíveis no catálogo", "Versions in catalog") +
                  " · " +
                  entries.filter(
                    (e) => e.t.id !== "Oracle HR" && e.display && !e.saved,
                  ).length +
                  " / " +
                  entries.filter((e) => e.t.id !== "Oracle HR").length
                : null}
          </p>
        )}
        {invoke && (
          <button
            className="link"
            disabled={busy || fetching}
            onClick={refresh}
          >
            <RefreshCw size={16} />
            {tr("Atualizar leitura", "Refresh inventory")}
          </button>
        )}
      </div>
      {!invoke && (
        <p>
          {tr(
            "O HTML permite comparar exemplos e uma leitura gravada do Debian 13. A leitura do seu PC exige o aplicativo Linux.",
            "Switch between examples and a recorded Debian scan. Open the Linux app for your machine.",
          )}
        </p>
      )}
      {!invoke && (
        <div className="actions">
          <button
            className="link"
            onClick={() => {
              setDemo(!demo);
              setFilter(null);
            }}
          >
            {demo
              ? tr("Ver leitura gravada", "Show recorded scan")
              : tr("Ver exemplo ilustrativo", "Show illustration")}
          </button>
        </div>
      )}
      {!online && (
        <p role="status">
          <WifiOff size={16} />{" "}
          {tr(
            "Sem rede. A leitura local continua disponível.",
            "Offline. Local scanning remains available.",
          )}
        </p>
      )}
      {busy && (
        <section
          className="scan-panel"
          role="status"
          aria-live="polite"
          aria-busy="true"
        >
          <h2>{tr("Verificando seu sistema…", "Scanning your system…")}</h2>
          <p>
            {tr(
              "Aguarde. O Devstation está identificando as ferramentas instaladas e consultando suas versões. A visão geral será exibida automaticamente.",
              "Please wait. Devstation is detecting installed tools and checking versions. The overview will appear automatically.",
            )}
          </p>
          <progress
            aria-label={tr("Leitura em andamento", "Scan in progress")}
          />
          <ul>
            <li>
              {tr("Fontes de versões", "Version sources")} —{" "}
              {fetching || looking || scanStage === "sources"
                ? tr("Consultando…", "Checking…")
                : tr("Consulta encerrada", "Query finished")}
            </li>
            <li>
              {tr(
                "Inventário de aplicativos e pacotes",
                "Application and package inventory",
              )}{" "}
              —{" "}
              {scanStage === "inventory"
                ? tr("Em andamento", "In progress")
                : tr("Aguardando", "Waiting")}
            </li>
          </ul>
        </section>
      )}
      {failed && (
        <p role="alert">
          {tr("Falha na leitura. Tente novamente.", "Scan failed. Try again.")}{" "}
          {data && tr("Mantida a última leitura.", "Last scan retained.")}
        </p>
      )}
      {data?.live && (
        <p role="alert">
          {tr(
            "Sessão Live. Inicie o Linux pelo disco instalado para manter as ferramentas após reiniciar.",
            "Live session. Boot from the installed disk to keep your tools after restart.",
          )}
        </p>
      )}
      {data?.limited && (
        <p role="alert">
          {tr(
            "Varredura parcial. Atualize a leitura para tentar novamente.",
            "Partial inventory. Refresh to retry.",
          )}
        </p>
      )}
      <div {...panelProps("summary", tab)}>
        {data && (
          <>
            {demo ? (
              <p className="machine">
                {tr(
                  "Demonstração · versões e situações fictícias",
                  "Demo · illustrative versions and statuses",
                )}
              </p>
            ) : (
              <>
                <div className="ov-line machine">
                  <strong>
                    <Monitor size={19} />{" "}
                    {[data.os, data.release, data.arch, data.desktop]
                      .filter(Boolean)
                      .join(" · ")}
                  </strong>
                  <time dateTime={new Date(data.time * 1000).toISOString()}>
                    {tr("Leitura", "Scan")} ·{" "}
                    {new Date(data.time * 1000).toLocaleString(
                      lang === "pt" ? "pt-BR" : "en",
                    )}
                  </time>
                </div>
                <p>
                  {data.target === "Planned"
                    ? tr(
                        "Plataforma prevista para homologação",
                        "Target platform for testing",
                      )
                    : data.target === "Outside"
                      ? tr(
                          "Fora dos ambientes previstos para homologação",
                          "Outside the planned test platforms",
                        )
                      : tr(
                          "Compatibilidade não determinada",
                          "Compatibility unknown",
                        )}
                </p>
              </>
            )}
            <div className="metrics">
              {labels.map((label, i) => (
                <button
                  key={label}
                  className={"state" + i}
                  aria-pressed={filter === i}
                  onClick={() => {
                    setFilter(i);
                    setTab("inventory");
                    document.getElementById("tab-inventory")?.focus();
                  }}
                >
                  <b>{entries.filter((e) => e.state === i).length}</b>
                  {label}
                </button>
              ))}
            </div>
            <div className="scope">
              <strong>
                <ShieldCheck size={19} />{" "}
                {tr("Seleção atual", "Current selection")} · {profile}
              </strong>
              <p>
                {detected}{" "}
                {tr(detected === 1 ? "detectada" : "detectadas", "detected")} ·{" "}
                {missing.length}{" "}
                {tr(
                  missing.length === 1 ? "não encontrada" : "não encontradas",
                  "not found",
                )}{" "}
                · {unverified}{" "}
                {tr(
                  unverified === 1 ? "não verificada" : "não verificadas",
                  "not verified",
                )}
              </p>
              {!!missing.length && (
                <details>
                  <summary>
                    {tr(
                      "Não encontradas na busca local",
                      "Not found in local search",
                    )}
                  </summary>
                  {missing.map((t) => name(t.id)).join(", ")}
                </details>
              )}
            </div>
          </>
        )}
        <div className="actions">
          <button className="primary" onClick={start} disabled={busy && !data}>
            {tr("Escolher perfil", "Choose profile")}
            <ArrowRight size={17} />
          </button>
        </div>
        {canManage && entries.some(({t})=>t.id==="gh" && t.presence==="Present") &&
          <GitHubAccess tr={tr} disabled={busy}/>}
        {canManage &&
          (inventory.chosen.includes("Oracle HR") ||
            entries.some(
              ({ t }) =>
                [
                  "Oracle SQL Developer Desktop",
                  "Oracle HR",
                  "Oracle AI Database Free",
                ].includes(t.id) && t.presence === "Present",
            )) && (
            <div className="hr-access">
              <small>
                {tr(
                  "Laboratório local · Abrir Oracle HR troca a senha gerada pela DevStation para hr.",
                  "Local lab · Open Oracle HR changes the generated password to hr.",
                )}
              </small>
              <div className="actions">
                <button
                  className="link"
                  disabled={busy || hrBusy}
                  onClick={() => openHr(false)}
                >
                  {tr("Abrir Oracle HR", "Open Oracle HR")} →
                </button>
                <button
                  className="link"
                  disabled={busy || hrBusy}
                  onClick={() => openHr(true)}
                >
                  {tr("Ver senha HR", "View HR password")}
                </button>
              </div>
              <div role="status">
                {hrBusy
                  ? tr("Aguardando o Oracle HR…", "Waiting for Oracle HR…")
                  : hrMessages[hrStatus]}
              </div>
              {["ready", "import"].includes(hrStatus) && (
                <p>
                  {tr(
                    "Oracle Conexões → Importar conexões",
                    "Oracle Connections → Import Connections",
                  )}{" "}
                  · ~/.local/share/ai-devstation/hr.json
                  <br />
                  hr · 127.0.0.1 · 1521 · {tr("Serviço", "Service")} FREEPDB1
                </p>
              )}
            </div>
          )}
      </div>
      <div {...panelProps("openclaw", tab)}>
        {canManage &&
        entries.some(
          ({ t }) =>
            ["openclaw", "gateway", "bridge", "control-room"].includes(t.id) &&
            t.presence === "Present",
        ) ? (
          <Workspace tr={tr} onDiagnostics={() => {
            setTab("diagnostics");
            document.getElementById("tab-diagnostics")?.focus();
          }} />
        ) : (
          !busy && (
            <p className="ov-help">
              {!invoke
                ? tr(
                    "Abra o aplicativo Linux para gerenciar o OpenClaw.",
                    "Open the Linux app to manage OpenClaw.",
                  )
                : !data || failed || data.limited
                  ? tr(
                      "Atualize a leitura para verificar o OpenClaw.",
                      "Refresh inventory to check OpenClaw.",
                    )
                  : tr(
                      "Para começar, escolha o perfil OpenClaw + Subagentes em Perfil.",
                      "To get started, choose OpenClaw + Subagents under Profile.",
                    )}
            </p>
          )
        )}
      </div>
      <div {...panelProps("inventory", tab)}>
        <div className="ov-line">
          <h2>
            {filter === null
              ? tr("Ferramentas instaladas", "Installed tools")
              : labels[filter]}{" "}
            · {data ? (filter === null ? installed.length : shown.length) : "—"}
          </h2>
          {filter !== null && (
            <button
              className="link"
              onClick={() => {
                setFilter(null);
                statusFilter.current?.focus();
              }}
            >
              {tr("Limpar filtro", "Clear filter")}
            </button>
          )}
          {data && (
            <select
              ref={statusFilter}
              aria-label={tr("Filtrar por situação", "Filter by status")}
              value={filter ?? ""}
              onChange={(e) =>
                setFilter(e.target.value === "" ? null : Number(e.target.value))
              }
            >
              <option value="">
                {tr("Todas as instaladas", "All installed")}
              </option>
              {labels.map((label, i) => (
                <option key={i} value={i}>
                  {label}
                </option>
              ))}
            </select>
          )}
        </div>
        {data && (
          <>
            <p>
              {tr(
                "Versões do canal de instalação. APT e Flatpak usam índices locais. Abra uma linha para ver a origem.",
                "Versions from the installation channel. APT and Flatpak use local indexes. Open a row for details.",
              )}
            </p>
            {filter === 4 && (
              <p role="status">
                {tr(
                  "Instaladas sem confirmação de atualização.",
                  "Installed without a confirmed update status.",
                )}
              </p>
            )}
            {canManage && (
              <div className="ov-actions">
                <label>
                  <input
                    type="checkbox"
                    disabled={busy || failed || !visible.length}
                    aria-label={tr("Selecionar lista", "Select list")}
                    checked={
                      !!selected.length &&
                      visible.every(
                        (x) =>
                          selected.includes(x.t.id) ||
                          x.t.presence === "Unknown",
                      )
                    }
                    onChange={(e) =>
                      select(
                        e.target.checked
                          ? visible
                              .filter((x) => x.t.presence !== "Unknown")
                              .map((x) => x.t.id)
                          : [],
                      )
                    }
                  />
                  {selected.length
                    ? selected.length + tr(" na seleção", " selected")
                    : tr("Selecionar lista", "Select list")}
                </label>
                {selected.length>0 && allowed("update") && selectedRows.every(x=>x.state===1) &&
                  <small id="update-effects" style={{flexBasis:"100%"}}>{tr(
                    "Ao atualizar, o Linux pode atualizar a lista de pacotes e dependências, iniciar serviços e pedir sua senha.",
                    "Updates may refresh package lists and dependencies, start services and request your password."
                  )}</small>}
                {actions.map(([id, label, ok]) => (
                  <button
                    type="button"
                    key={id}
                    data-action={id}
                    disabled={
                      busy || failed || !selected.length || !ok || !allowed(id)
                    }
                    onClick={() => manage(selected, id)}
                  >
                    {label}
                  </button>
                ))}
                {!!selected.length && (
                  <button className="link" onClick={() => select([])}>
                    {tr("Limpar", "Clear")}
                  </button>
                )}
                {selectedRows.some((x) => x.t.source === "Oracle recovery") && (
                  <small>
                    {tr(
                      "Use Atualizar para recuperar o banco original.",
                      "Use Update to restore the original database.",
                    )}
                  </small>
                )}
                {selectedRows.some((x) => x.t.source === "Oracle image") && (
                  <small>
                    {tr(
                      "Somente a imagem foi detectada. Inicie o banco e atualize a leitura.",
                      "Image only. Start the database and refresh.",
                    )}
                  </small>
                )}
                {!!selected.length &&
                  present &&
                  !actions.some(([id, , ok]) => ok && allowed(id)) && (
                    <small>
                      {tr(
                        "Sem operação comum para esta seleção. Abra os detalhes de cada item.",
                        "No shared action. Expand individual tools for details.",
                      )}
                    </small>
                  )}
                {!!selected.length && !actions.some((a) => a[2]) && (
                  <small>
                    {tr(
                      "Selecione instaladas ou não instaladas separadamente.",
                      "Select installed and missing tools separately.",
                    )}
                  </small>
                )}
              </div>
            )}
            <div className="ov-list" key={filter ?? "all"}>
              <div className={"ov-head" + (canManage ? " with-select" : "")}>
                <span>{tr("Ferramenta", "Tool")}</span>
                <span>{tr("Versão instalada", "Installed version")}</span>
                <span>{tr("Última disponível", "Latest available")}</span>
                <span>{tr("Situação", "Status")}</span>
              </div>

              {filter !== null ? (
                renderRows(shown)
              ) : (
                <>
                  {renderRows(installed)}
                  {!installed.length && !busy && (
                    <p>
                      {tr(
                        "Nenhuma ferramenta instalada encontrada.",
                        "No installed tools found.",
                      )}
                    </p>
                  )}
                  {!!absent.length && (
                    <>
                      <button
                        type="button"
                        className="inventory-toggle"
                        onClick={() => setExpanded((x) => !x)}
                        aria-controls="absent-tools"
                        aria-expanded={expanded}
                      >
                        <ChevronDown aria-hidden="true" size={17} />
                        {expanded
                          ? tr("Ocultar não instaladas", "Hide uninstalled")
                          : tr(
                              "Mostrar não instaladas",
                              "Show uninstalled",
                            )}{" "}
                        <b>{absent.length}</b>
                      </button>
                      <div id="absent-tools" hidden={!expanded}>
                        {expanded && renderRows(absent)}
                      </div>
                    </>
                  )}
                  {!!unknown.length && (
                    <button className="link" onClick={() => setFilter(3)}>
                      {tr("Revisar falhas de leitura", "Review read failures")}{" "}
                      · {unknown.length}
                    </button>
                  )}
                </>
              )}
            </div>
            {filter !== null && !shown.length && (
              <p>
                {tr(
                  "Nenhuma ferramenta neste filtro.",
                  "No tools match this filter.",
                )}
              </p>
            )}
          </>
        )}
      </div>
      <div {...panelProps("diagnostics", tab)}>
        {data && (
          <>
            <h2>{tr("Configuração do Node.js", "Node.js configuration")}</h2>
            <p>
              {tr(
                "Compara o executável configurado nos serviços com o do PATH. Não verifica se o serviço está ativo.",
                "Compares configured service executables to PATH. Service health is not checked.",
              )}
            </p>
            {services.map((s) => (
              <div className="ov-line" key={s.unit}>
                <span>{s.unit}</span>
                <strong>
                  {s.relation === "SameNode"
                    ? tr("Mesmo Node.js", "Same Node.js")
                    : s.relation === "DifferentNode"
                      ? tr("Node.js diferente", "Different Node.js")
                      : tr("Não confirmado", "Unconfirmed")}
                </strong>
              </div>
            ))}
          </>
        )}
        <LocalHistory lang={lang} />
      </div>
    </section>
  );
}

type Past = {
  tool?: string;
  version?: string;
  operation?: string;
  finished?: number;
  started: number;
  status: "closed" | "open" | "uncertain";
  checks: number;
  passed: number;
};
function LocalHistory({ lang }: { lang: "pt" | "en" }) {
  const tr = (pt: string, en: string) => (lang === "pt" ? pt : en);
  const [rows, setRows] = useState<Past[] | null>(null);
  const [state, setState] = useState<"ready" | "busy" | "failed">("ready");
  async function read() {
    if (!invoke || state === "busy") return;
    setState("busy");
    setRows(null);
    try {
      const data = (await invoke("local_history")) as unknown;
      if (
        !Array.isArray(data) ||
        data.length > 50 ||
        data.some(
          (x) =>
            !x ||
            !Number.isSafeInteger(x.started) ||
            x.started <= 0 ||
            x.started > 253402300799 ||
            !["closed", "open", "uncertain"].includes(x.status) ||
            !Number.isSafeInteger(x.checks) ||
            !Number.isSafeInteger(x.passed) ||
            x.passed < 0 ||
            x.passed > x.checks,
        )
      )
        throw Error();
      setRows(data);
      setState("ready");
    } catch {
      setState("failed");
    }
  }
  return (
    <section className="local-history">
      <h2>{tr("Histórico local de execuções", "Local execution history")}</h2>
      {invoke ? (
        <>
          <p>
            {tr(
              "Até 50 registros do executor neste computador. Resultados anteriores não confirmam a prontidão atual. As simulações ficam separadas.",
              "Up to 50 executor records on this computer. Past results do not establish current readiness. Simulations stay separate.",
            )}
          </p>
          <button className="link" onClick={read} disabled={state === "busy"}>
            <RefreshCw size={16} />
            {tr("Consultar histórico local", "Read local history")}
          </button>
          <div role="status">
            {state === "busy"
              ? tr("Consultando…", "Reading…")
              : state === "failed"
                ? tr(
                    "Histórico indisponível. Confira as permissões, a versão e a integridade do banco local.",
                    "History unavailable. Check local database permissions, version and integrity.",
                  )
                : rows?.length === 0
                  ? tr(
                      "Nenhuma execução registrada.",
                      "No executions recorded.",
                    )
                  : null}
          </div>
          <div
            className="past-list"
            tabIndex={0}
            role="region"
            aria-label={tr("Registros", "Records")}
          >
            {rows?.map((x, i) => (
              <div className="past-line" key={i}>
                <div>
                  <strong>
                    {x.tool === "VS Code"
                      ? x.tool
                      : x.tool && index.has(x.tool)
                        ? index.get(x.tool)!.name
                        : tr(
                            "Ferramenta não registrada",
                            "Tool not recorded",
                          )}{" "}
                    {x.version && /^\d+\.\d+\.\d+$/.test(x.version)
                      ? x.version
                      : ""}
                  </strong>
                  {x.operation === "update"
                    ? tr("Atualização", "Update")
                    : x.operation === "reinstall"
                      ? tr("Reinstalação", "Reinstall")
                      : x.operation === "locked"
                        ? tr(" · Conta desativada", " · Account disabled")
                        : x.operation === "archived"
                          ? tr(" · Arquivamento", " · Archived")
                          : ["removing", "removed", "remove_failed"].includes(
                                x.operation ?? "",
                              )
                            ? tr(" · Desinstalação", " · Uninstall")
                            : x.operation === "install"
                              ? tr(" · Instalação", " · Installation")
                              : x.operation === "verify"
                                ? tr(" · Verificação", " · Verification")
                                : x.tool === "VS Code" &&
                                    x.status === "closed" &&
                                    x.checks === 1 &&
                                    x.passed === 1
                                  ? tr(
                                      " · Teste de gravação",
                                      " · File save test",
                                    )
                                  : null}
                </div>
                <time>
                  {new Date(x.started * 1000).toLocaleString(tr("pt-BR", "en"))}
                </time>
                <strong>
                  {x.status === "closed"
                    ? x.checks > 0 && x.passed === x.checks
                      ? tr("Sucesso", "Successful")
                      : tr("Sem sucesso", "Unsuccessful")
                    : x.status === "open"
                      ? tr("Em aberto", "Open")
                      : tr("Resultado incerto", "Uncertain result")}
                </strong>
                <span>
                  {tr("Etapas aprovadas", "Steps passed")} · {x.passed}/
                  {x.checks}
                </span>
              </div>
            ))}
          </div>
        </>
      ) : (
        <p>
          {tr(
            "Abra o aplicativo Linux para consultar o histórico SQLite. Esta prévia não acessa o disco da estação.",
            "Open the Linux app to read SQLite history. This preview cannot access the workstation database.",
          )}
        </p>
      )}
    </section>
  );
}
