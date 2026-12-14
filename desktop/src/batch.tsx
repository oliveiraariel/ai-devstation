import { useState } from "react";
import {
  CheckCircle2,
  ArrowUpRight,
  AlertCircle,
  Package,
  LoaderCircle,
} from "lucide-react";
import { index } from "./plans";
import "./batch.css";

type Row = {
  id: string;
  route: string;
  state: string;
  target?: string;
  url?: string;
  reason?: string;
};
type Plan = {
  rows: Row[];
  packages: string[];
  changes: string[];
  revision: string;
};
type Offer = {
  revision: string;
  version: string;
  existing: boolean;
  size: number;
};
type Message = { onmessage: (row: Row) => void };
const core = (
  window as Window & {
    __TAURI__?: {
      core: {
        Channel: new () => Message;
        invoke: <T>(name: string, args: object) => Promise<T>;
      };
    };
  }
).__TAURI__?.core;
export function Batch({
  ids,
  tr,
  busy,
  setBusy,
  finish,
  refresh,
}: {
  ids: string[];
  tr: (p: string, e: string) => string;
  busy: boolean;
  setBusy: (v: boolean) => void;
  finish: (s: string) => void;
  refresh: () => void;
}) {
  const [plan, setPlan] = useState<Plan | null>(null),
    [offer, setOffer] = useState<Offer | null>(null);
  const [status, setStatus] = useState(""),
    [done, setDone] = useState(false),
    [accepted, accept] = useState(false);
  const rows = plan?.rows ?? [];
  const labels: Record<string, string> = {
    present: tr("Já disponível", "Already present"),
    blocked: tr("Bloqueada", "Blocked"),
    pending: tr("Na fila", "Queued"),
    running: tr("Executando", "Running"),
    failed: tr("Falhou", "Failed"),
    done: tr("Verificada", "Verified"),
    guide: tr("Etapa manual", "Manual step"),
  };
  const reasons: Record<string, string> = {
    dependency: tr(
      "Confira a dependência anterior.",
      "Check the previous dependency.",
    ),
    apt: tr(
      "Confira o Gerenciador de Atualizações e a autorização do sistema.",
      "Check system updates and authorization.",
    ),
    node: tr(
      "Use Node 24.22.1+ ou 26.12.1+ na linha correspondente.",
      "Use Node 24.22.1+ or 26.12.1+ on the respective line.",
    ),
    oracle: tr(
      "Confira o contêiner devstation-oracle-free e a porta 1521.",
      "Check devstation-oracle-free and port 1521.",
    ),
    integrity: tr(
      "O arquivo mudou. Instalação interrompida.",
      "File changed. Installation halted.",
    ),
    space: tr("Libere 15 GiB para Oracle.", "Free 15 GiB for Oracle."),
    conflict: tr(
      "Destino ocupado. Arquivos preservados.",
      "Destination occupied. Files preserved.",
    ),
    editor: tr("Confira o VS Code separadamente.", "Check VS Code separately."),
    changed: tr(
      "O plano mudou. Consulte novamente.",
      "Plan changed. Check again.",
    ),
  };
  const oracle = ids.includes("Oracle AI Database Free");
  const completed = rows.filter(
    (r) => r.state === "present" || r.state === "done",
  ).length;
  const actionable = rows.some((r) => r.state === "pending");
  const project = ids.some((k) => index.get(k)?.project);
  function change(row: Row) {
    setPlan((old) =>
      old
        ? { ...old, rows: old.rows.map((r) => (r.id === row.id ? row : r)) }
        : null,
    );
  }
  async function act(apply: boolean) {
    if (!core || busy) return;
    setBusy(true);
    setStatus(tr("Consultando requisitos…", "Checking requirements…"));
    const progress = new core.Channel();
    progress.onmessage = change;
    try {
      if (!apply) {
        setDone(false);
        accept(false);
        setPlan(null);
        setOffer(null);
        const p = await core.invoke<Plan>("batch", {
          ids,
          progress,
          revision: null,
          editor: false,
          oracle: false,
        });
        if (ids.includes("code")) {
          try {
            const o = await core.invoke<Offer>("editor", {
              revision: null,
              progress: new core.Channel(),
            });
            if (!/^[a-f0-9]{64}$/.test(o.revision)) throw Error();
            setOffer(o);
          } catch {
            p.rows = p.rows.map((r) =>
              r.id === "code"
                ? { ...r, state: "blocked", reason: "editor" }
                : r,
            );
          }
        }
        setPlan(p);
        setStatus(
          p.rows.every((r) => r.state === "present")
            ? tr(
                "Tudo já está disponível. Nenhuma instalação necessária.",
                "Already available. No installation required.",
              )
            : "",
        );
        return;
      }
      if (!plan || !actionable || (oracle && !accepted)) return;
      let editor = false;
      if (offer) {
        setStatus(tr("Verificando o VS Code…", "Checking VS Code…"));
        change({ id: "code", route: "VS Code", state: "running" });
        try {
          const r = await core.invoke<{
            installed: boolean;
            verified: boolean;
            error?: string;
          }>("editor", {
            revision: offer.revision,
            progress: new core.Channel(),
          });
          editor = r.installed === true && r.verified === true && !r.error;
        } catch {
          editor = false;
        }
        change({
          id: "code",
          route: "VS Code",
          state: editor ? "done" : "failed",
        });
      }
      setStatus(
        tr(
          "Aguarde a conclusão. Mantenha esta janela aberta.",
          "Please keep this window open until completion.",
        ),
      );
      const result = await core.invoke<{ rows: Row[]; folder?: string }>(
        "batch",
        { ids, progress, revision: plan.revision, editor, oracle: accepted },
      );
      setDone(true);
      setPlan({ ...plan, rows: result.rows });
      const ok = result.rows.filter((r) =>
        ["done", "present"].includes(r.state),
      ).length;
      const summary =
        tr("Itens verificados", "Items checked") +
        " · " +
        ok +
        "/" +
        ids.length +
        (result.folder ? " · ~/" + result.folder : "");
      setStatus(summary);
      if (ok === ids.length) finish(summary);
    } catch (e) {
      setStatus(
        e === "platform"
          ? tr(
              "Use Linux Mint 22.3 Cinnamon ou Ubuntu 24.04 GNOME em x86-64.",
              "Use Mint 22.3 Cinnamon or Ubuntu 24.04 GNOME x86-64.",
            )
          : tr(
              "Não foi possível confirmar o plano. Consulte novamente e confira o histórico.",
              "Plan unconfirmed. Check the history and retry.",
            ),
      );
      setPlan(null);
    } finally {
      setBusy(false);
      if (apply) refresh();
    }
  }
  return (
    <section className="batch">
      <div className="batch-head">
        <strong>{tr("Preparação do ambiente", "Environment setup")}</strong>
        <b>
          {completed} / {ids.length}
        </b>
      </div>
      <progress value={completed} max={ids.length} />
      {!plan && (
        <p>
          {tr(
            "Confira os destinos e as dependências antes de autorizar. Os arquivos existentes serão preservados.",
            "Review destinations and dependencies before approving. Existing files will be preserved.",
          )}
        </p>
      )}
      {plan && (
        <>
          <div className="batch-rows">
            {rows.map((r) => (
              <div className="batch-row" key={r.id} data-phase={r.state}>
                {r.state === "running" ? (
                  <LoaderCircle className="spin" />
                ) : ["failed", "blocked"].includes(r.state) ? (
                  <AlertCircle />
                ) : ["present", "done"].includes(r.state) ? (
                  <CheckCircle2 />
                ) : (
                  <Package />
                )}
                <div>
                  <strong>{index.get(r.id)?.name}</strong>
                  <small>
                    {r.route}
                    {r.target ? " · " + r.target : ""}
                    {r.id === "code" && offer
                      ? " · " +
                        offer.version +
                        " · " +
                        (offer.existing
                          ? tr("Testar", "Check")
                          : Math.ceil(offer.size / 1048576) + " MiB")
                      : ""}
                  </small>
                </div>
                {r.url ? (
                  <button
                    className="link"
                    title={r.url}
                    onClick={() =>
                      core
                        ?.invoke("guide", { id: r.id })
                        .catch(() => setStatus(r.url!))
                    }
                  >
                    {labels.guide}
                    <ArrowUpRight size={15} />
                  </button>
                ) : (
                  <b>{labels[r.state]}</b>
                )}
                {["blocked", "failed"].includes(r.state) && (
                  <small>
                    {reasons[r.reason ?? ""] ??
                      (r.route === "APT"
                        ? tr(
                            "Confira o índice APT, conflitos e o agente de autorização.",
                            "Check APT index, conflicts and authentication agent.",
                          )
                        : tr(
                            "Confira a origem, os requisitos e a conexão.",
                            "Check source, requirements and connectivity.",
                          ))}
                  </small>
                )}
              </div>
            ))}
          </div>
          {plan.changes.length > 0 && (
            <details>
              <summary>
                {tr(
                  "Sistema · autorização do Linux",
                  "System · Linux authorization",
                )}{" "}
                · {plan.changes.length} {tr("pacotes", "packages")}
              </summary>
              <p>{plan.changes.join(", ")}</p>
            </details>
          )}
          {plan.packages.length > 0 && (
            <p>
              {tr(
                "APT pode iniciar serviços do sistema. Uma recusa impede esse grupo. Os demais itens independentes continuam.",
                "APT may start services. Declining prevents that group. Independent items continue.",
              )}
            </p>
          )}
          {project && (
            <p>
              {tr(
                "Bibliotecas em uma nova pasta ~/DevStation-Projeto-… por execução. Scripts npm de projeto desativados.",
                "Libraries go into a new ~/DevStation-Projeto-… folder per run. Project npm scripts disabled.",
              )}
            </p>
          )}
          {rows.some((r) => r.route === "Flatpak") && (
            <p>
              {tr(
                "Flatpak do usuário · adiciona Flathub se necessário. Algumas versões são mantidas pela comunidade.",
                "User Flatpak · adds Flathub if needed. Some apps are community maintained.",
              )}
            </p>
          )}
          {rows.some((r) => r.route === "GitHub") && (
            <p>
              {tr(
                "GitHub · copia os repositórios em ~/Projetos. Conclua a configuração dos serviços nos guias.",
                "GitHub · clones repositories to ~/Projetos. Finish service configuration using the guides.",
              )}
            </p>
          )}
          {rows.some(
            (r) => r.route === "npm-user" || r.route === "Node.js",
          ) && (
            <p>
              {tr(
                "Node LTS e pacotes de usuário em ~/.local. Pacotes globais npm podem executar scripts. Confira ~/.local/bin no PATH.",
                "User Node LTS and packages in ~/.local. Global npm packages may execute scripts. Check ~/.local/bin on PATH.",
              )}
            </p>
          )}
          {oracle && (
            <label className="oracle-opt">
              <input
                type="checkbox"
                disabled={busy || done}
                checked={accepted}
                onChange={(e) => accept(e.target.checked)}
              />
              {tr(
                "Autorizo baixar Oracle Free da Oracle e iniciar um contêiner local persistente em 127.0.0.1:1521. Reserve 15 GiB. Se criar HR, a senha ficará em ~/.local/share/ai-devstation/oracle-hr.txt, restrita ao meu usuário.",
                "Allow Oracle Free download and a persistent local container on 127.0.0.1:1521. Reserve 15 GiB. New HR credentials are private in ~/.local/share/ai-devstation/oracle-hr.txt.",
              )}
            </label>
          )}
        </>
      )}
      <div className="batch-action">
        <span role="status">{status}</span>
        {!busy && (
          <button
            className="primary"
            disabled={!!plan && !done && actionable && oracle && !accepted}
            onClick={() => act(!!plan && !done && actionable)}
          >
            {plan && !done && actionable
              ? tr("Autorizar instalação", "Approve installation")
              : plan
                ? tr("Reavaliar seleção", "Review again")
                : tr("Verificar instalação", "Check installation")}
          </button>
        )}
      </div>
    </section>
  );
}
