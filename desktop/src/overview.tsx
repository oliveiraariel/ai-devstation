import React, { useEffect, useState, useRef } from "react";
import {
  RefreshCw,
  ArrowRight,
  Monitor,
  WifiOff,
  ShieldCheck,
} from "lucide-react";
import { index } from "./plans";
import sample from "./sample.json";
import "./overview.css";

type Snapshot = Omit<typeof sample, "tools" | "desktop" | "release" | "os"> & {
  desktop: string | null;
  release: string | null;
  os: string | null;
  tools: (Omit<(typeof sample.tools)[number], "candidate" | "version"> & {
    candidate: string | null;
    version: string | null;
  })[];
};
const invoke = (
  window as Window & {
    __TAURI__?: { core: { invoke: (cmd: string) => Promise<Snapshot> } };
  }
).__TAURI__?.core.invoke;

export function Overview({
  lang,
  chosen,
  profile,
  start,
}: {
  lang: "pt" | "en";
  chosen: string[];
  profile: string;
  start: () => void;
}) {
  const tr = (pt: string, en: string) => (lang === "pt" ? pt : en);
  const [online, setOnline] = useState(navigator.onLine);
  const [data, setData] = useState<Snapshot | null>(invoke ? null : sample);
  const [busy, setBusy] = useState(!!invoke);
  const [failed, setFailed] = useState(false);
  const generation = useRef(0);
  async function refresh() {
    if (!invoke) return;
    const id = ++generation.current;
    setBusy(true);
    setFailed(false);
    let timer: number | undefined;
    try {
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
      if (id === generation.current) setData(next);
    } catch {
      if (id === generation.current) setFailed(true);
    } finally {
      clearTimeout(timer);
      if (id === generation.current) setBusy(false);
    }
  }
  useEffect(() => {
    const update = () => setOnline(navigator.onLine);
    window.addEventListener("online", update);
    window.addEventListener("offline", update);
    void refresh();
    return () => {
      generation.current++;
      window.removeEventListener("online", update);
      window.removeEventListener("offline", update);
    };
  }, []);
  const rows = data?.tools ?? [];
  const present = rows.filter((t) => t.presence === "Present");
  const required = rows.filter((t) => chosen.includes(t.id));
  const detected = required.filter((t) => t.presence === "Present").length;
  const missing = required.filter((t) => t.presence === "AbsentInScope");
  const unverified =
    chosen.length - required.filter((t) => t.presence !== "Unknown").length;
  const name = (id: string) => index.get(id)?.name ?? id;
  const metrics = [
    [tr("Detectadas", "Detected"), present.length],
    [
      tr("Em dia no APT", "Current in APT"),
      present.filter((t) => t.freshness === "Same").length,
    ],
    [
      tr("Com atualização", "Updates available"),
      present.filter((t) => t.freshness === "Outdated").length,
    ],
    [
      tr("Sem comparação", "Not compared"),
      present.filter(
        (t) => !["Same", "Outdated", "LocalNewer"].includes(t.freshness),
      ).length,
    ],
  ];
  return (
    <section className="overview" aria-label={tr("Inventário", "Inventory")}>
      <div className="ov-line">
        <strong>
          {invoke
            ? tr("Leitura local", "Local scan")
            : tr(
                "Amostra de teste · Debian 13 · não é o seu computador",
                "Sample · Debian 13 · not your computer",
              )}
        </strong>
        {invoke && (
          <button className="link" disabled={busy} onClick={refresh}>
            <RefreshCw size={16} />
            {tr("Atualizar leitura", "Refresh inventory")}
          </button>
        )}
      </div>
      {!invoke && (
        <p>
          {tr(
            "O HTML mostra uma leitura gravada. Abra o aplicativo Linux para examinar sua máquina.",
            "This HTML shows a recorded scan. Open the Linux application to inspect your machine.",
          )}
        </p>
      )}
      {online && invoke && (
        <p>
          {tr(
            "Rede disponível segundo o sistema. Acesso à internet não testado.",
            "Network reported available. Internet access not tested.",
          )}
        </p>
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
        <p role="status">
          {tr("Lendo o inventário local…", "Reading local inventory…")}
        </p>
      )}
      {failed && (
        <p role="alert">
          {tr("Falha na leitura. Tente novamente.", "Scan failed. Try again.")}{" "}
          {data && tr("Mantida a última leitura.", "Last scan retained.")}
        </p>
      )}
      {data && (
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
          <div className="metrics">
            {metrics.map(([label, value]) => (
              <div key={label}>
                <b>{value}</b>
                {label}
              </div>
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
              <p>
                {tr(
                  "Não encontradas na busca local",
                  "Not found in local search",
                )}{" "}
                · {missing.map((t) => name(t.id)).join(", ")}
              </p>
            )}
          </div>
        </>
      )}
      <div className="ov-line">
        <h2>
          {tr("Ferramentas verificadas", "Checked tools")} ·{" "}
          {data ? rows.length : "—"}
        </h2>
        <button className="primary" onClick={start}>
          {tr("Escolher perfil", "Choose profile")}
          <ArrowRight size={17} />
        </button>
      </div>
      {data && (
        <>
          <p>
            {tr(
              "Busca no PATH e NVM. A comparação usa o índice APT local, que pode estar desatualizado. Nenhum site é consultado.",
              "Checks PATH and NVM. Comparison uses the local APT index, which may be stale. No websites are queried.",
            )}
          </p>
          {rows.map((t) => (
            <div className="ov-row" key={t.id}>
              <strong>{name(t.id)}</strong>
              <span>
                {t.presence === "Present"
                  ? tr("Detectada", "Detected")
                  : t.presence === "AbsentInScope"
                    ? tr("Não encontrada", "Not found")
                    : tr("Incerto", "Unknown")}
                {t.partial ? " · " + tr("parcial", "partial") : ""}
              </span>
              <span>
                {t.version
                  ? t.source + " · " + t.version
                  : t.presence === "Present"
                    ? tr("Versão desconhecida", "Version unknown")
                    : "—"}
              </span>
              <span>
                {t.freshness === "Same"
                  ? tr("Em dia no APT", "Current in APT")
                  : t.freshness === "Outdated"
                    ? tr("Atualizar para ", "Update to ") + t.candidate
                    : t.freshness === "LocalNewer"
                      ? tr("Local mais recente", "Local newer")
                      : tr("Sem comparação", "Not compared")}
              </span>
            </div>
          ))}
          <h2>{tr("Configuração do Node.js", "Node.js configuration")}</h2>
          <p>
            {tr(
              "Compara o executável configurado nos serviços com o do PATH. Não verifica se o serviço está ativo.",
              "Compares configured service executables to PATH. Service health is not checked.",
            )}
          </p>
          {data.services.map((s) => (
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
    </section>
  );
}
