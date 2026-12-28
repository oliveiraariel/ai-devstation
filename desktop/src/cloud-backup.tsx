import { RecoveryProjects, type Project } from "./recovery-projects";
import { WorkspaceDialog } from "./workspace-dialog";
import { useRef, useState, useEffect } from "react";
import { workspaceErrors } from "./workspace";

type Translate = (pt: string, en: string) => string;
type Local = { id: string; created: string; version: string };
type Remote = { vault?: boolean; tag: string; created: string };
type Schedule = {
  repository?: string;
  days?: number;
  keep?: number;
  result?: string;
  last?: string;
};
type Status = {
  login?: string;
  vault?: boolean;
  gh?: boolean;
  gpg?: boolean;
  openclaw?: boolean;
  schedule?: Schedule;
};
type Reply = {
  repository?: string;
  id?: number | string;
  rows?: Remote[];
  tag?: string;
  technicalNames?: string[];
  projects?: Project[];
  unavailable?: (string | null)[];
  project?: string;
  safety?: string;
};
const api = (
  window as Window & {
    __TAURI__?: {
      core: { invoke: (name: string, args: object) => Promise<unknown> };
    };
  }
).__TAURI__?.core;

export function CloudBackup({
  tr,
  disabled,
  setup = false,
  onRestored,
}: {
  setup?: boolean;
  onRestored?: () => void;
  tr: Translate;
  disabled: boolean;
}) {
  const modal = useRef<HTMLDialogElement>(null);
  const lock = useRef(false);
  const [destination, setDestination] = useState("");
  const [connected, setConnected] = useState<{ name: string; id: number }>();
  const [local, setLocal] = useState<Local[]>([]);
  const [remote, setRemote] = useState<Remote[]>([]);
  const [copy, setCopy] = useState("");
  const [tag, setTag] = useState("");
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [status, setStatus] = useState<Status>({});
  const [projects, setProjects] = useState<Project[]>();
  const [technicalNames, setTechnicalNames] = useState<string[]>([]);
  const [unavailable, setUnavailable] = useState<(string | null)[]>([]);
  const [outcomes, setOutcomes] = useState<Record<number, string>>({});
  const [localIssue, setLocalIssue] = useState("");
  const [restored, setRestored] = useState("");
  const [progress, setProgress] = useState("");
  const [openingRecovery, setOpeningRecovery] = useState(false);
  const [initialCount, setInitialCount] = useState<number>();
  const [history, setHistory] = useState("");
  useEffect(() => {
    if (!setup || !api) return;
    let here = true;
    void api
      .invoke("workspace", { action: "backups" })
      .then((result) => {
        const rows = (result as { rows?: Local[] })?.rows;
        if (here && Array.isArray(rows)) setInitialCount(rows.length);
      })
      .catch(() => {
        if (here) setInitialCount(-1);
      });
    return () => {
      here = false;
    };
  }, [setup]);
  const [days, setDays] = useState(1);
  const [keep, setKeep] = useState(0);
  const schedule = status.schedule;
  const [tab, setTab] = useState(0);
  const [listed, setListed] = useState(false);
  const [receipt, setReceipt] = useState("");
  const [generated, setGenerated] = useState(false);
  const [useVault, setVault] = useState(false);
  const vaultEligible = !!(
    status.vault &&
    schedule?.repository === connected?.name &&
    remote.find((row) => row.tag === tag)?.vault
  );
  const tabs = [
    tr("Destino", "Destination"),
    tr("Enviar", "Upload"),
    tr("Agenda", "Schedule"),
    tr("Recuperar", "Recover"),
  ];
  function switchTab(next: number) {
    if (next === tab) return;
    clearSecret();
    setMessage("");
    setTab(next);
    const area = modal.current?.querySelector(".ds-window-scroll");
    if (area) area.scrollTop = 0;
  }
  function generate() {
    const bytes = crypto.getRandomValues(new Uint8Array(16));
    const key = Array.from(bytes, (b) => b.toString(16).padStart(2, "0"))
      .join("")
      .match(/.{4}/g)!
      .join("-");
    setGenerated(true);
    setPassword(key);
    setConfirmation("");
    setMessage("");
  }
  const errors: Record<string, string> = {
    ...workspaceErrors(tr),
    cloud_auth: tr(
      "Confira a conta ativa em Conectar com GitHub e reabra o painel.",
      "Check the active GitHub account and reopen this panel.",
    ),
    cloud_destination: tr(
      "Confira a identidade, privacidade, marcador e permissões do destino.",
      "Check destination identity, privacy, marker and permissions.",
    ),
    cloud_copy_exists: tr(
      "Cópia já disponível. Selecione-a em Recuperação.",
      "Copy already exists. Select it under Recovery.",
    ),
    cloud_access: tr(
      "Sem permissão ou limite do GitHub atingido.",
      "Access denied or GitHub rate limit reached.",
    ),
    cloud_missing: tr(
      "Destino ou cópia inexistente ou sem acesso. Confira o nome e as permissões.",
      "Destination or copy missing or inaccessible. Check name and permissions.",
    ),
    cloud_exists: tr(
      "Esse nome já existe. Use Localizar destino.",
      "Name already taken. Use Find destination.",
    ),
    cloud_decrypt_failed: tr(
      "Senha incorreta ou arquivo alterado ou incompleto.",
      "Incorrect password or damaged or incomplete file.",
    ),
    cloud_oversize: tr(
      "A cópia deve ter menos de 2 GiB.",
      "Copy must be under 2 GiB.",
    ),
    cloud_remote_mismatch: tr(
      "A cópia remota difere da enviada. Confira os rascunhos.",
      "Remote copy mismatch. Check drafts.",
    ),
    cloud_project: tr(
      "Destino ocupado ou revisão indisponível. Confira o projeto e o acesso.",
      "Destination occupied or revision unavailable. Check project and access.",
    ),
    cloud_schedule: tr(
      "Confira o desktop instalado, o timer da sessão e as permissões.",
      "Check installed desktop, user timer and permissions.",
    ),
    cloud_vault: tr(
      "Desbloqueie o cofre do Linux e confira libsecret-tools.",
      "Unlock your Linux keyring and check libsecret-tools.",
    ),
    selection: tr(
      "Confira a seleção e a senha.",
      "Check selection and password.",
    ),
    busy: tr(
      "Há outra operação em andamento.",
      "Another operation is in progress.",
    ),
  };
  function clearSecret() {
    setGenerated(false);
    setVault(false);
    setPassword("");
    setConfirmation("");
  }
  function reset() {
    setListed(false);
    setReceipt("");
    setConnected(undefined);
    setTag("");
    setRemote([]);
    clearSecret();
    setMessage("");
  }
  async function run(
    op: string,
    group: Project[] = [],
    recovery = openingRecovery,
  ) {
    if (!api || lock.current) return;
    const saving = ["upload", "fresh", "schedule"].includes(op);
    const downloading = ["download", "migrate"].includes(op);
    if (
      saving &&
      (password.trim() !== password ||
        Array.from(password).length < 12 ||
        password !== confirmation)
    ) {
      setMessage(
        tr(
          "Confirme a senha com pelo menos 12 caracteres, sem espaços nas pontas.",
          "Confirm a password with at least 12 characters and no surrounding spaces.",
        ),
      );
      return;
    }
    if (downloading && !password && !(useVault && vaultEligible)) {
      setMessage(
        tr("Informe a senha de recuperação.", "Enter recovery password."),
      );
      return;
    }
    const label = connected?.name || destination.trim();
    const newName = destination
      .trim()
      .replace(new RegExp("^" + status.login + "/", "i"), "");
    if (
      op === "create" &&
      (!/^[A-Za-z0-9_.-]{1,100}$/.test(newName) ||
        [".", ".."].includes(newName))
    ) {
      setMessage(
        tr(
          "Informe apenas o nome ou use a sua conta ativa como dono.",
          "Enter a name or use the active account as owner.",
        ),
      );
      return;
    }
    const prompts: Record<string, string> = {
      create: tr(
        "Criar repositório privado na conta ativa?",
        "Create private repository on active account?",
      ),
      upload: tr(
        "Enviar uma nova versão criptografada?",
        "Upload a new encrypted version?",
      ),
      fresh: tr(
        "Criar cópia local com conversas e credenciais e enviar uma nova versão criptografada?",
        "Create a local copy with chats and credentials and upload a new encrypted version?",
      ),
      download: tr(
        "Importar para a pasta local sem ativar?",
        "Import to local folder without activation?",
      ),
      migrate: tr(
        "Baixar e verificar? Você confirmará a ativação depois.",
        "Download and verify? Activation requires separate confirmation.",
      ),
      schedule:
        tr(
          "Guardar senha no cofre e ativar envios automáticos com esta retenção?",
          "Store password in keyring and enable automatic uploads with this retention?",
        ) +
        " " +
        days +
        "d · " +
        (keep || "∞"),
      off: tr(
        "Desativar agenda e remover a senha do cofre? Guarde a senha antes. Ela será necessária para recuperar as cópias.",
        "Disable schedule and remove saved password? Save the password first. You will need it for recovery.",
      ),
      project:
        tr(
          "Baixar os commits publicados abaixo? Pastas existentes serão preservadas.",
          "Download these published commits? Existing folders are preserved.",
        ) +
        "\n" +
        group
          .map(
            (p) =>
              p.github +
              " @ " +
              p.commit.slice(0, 12) +
              " → ~/Projetos/" +
              p.folder,
          )
          .join("\n"),
    };
    if (
      prompts[op] &&
      !window.confirm(
        prompts[op] +
          "\n" +
          (op === "project"
            ? ""
            : op === "off"
              ? schedule?.repository
              : op === "create"
                ? "@" + status.login + "/" + newName
                : label),
      )
    )
      return;
    lock.current = true;
    setBusy(true);
    setMessage("");
    const call = async (
      verb: string,
      backupId = copy,
      name = label,
      id = connected?.id,
      login = status.login,
      project?: Project,
    ) =>
      (await api.invoke("cloud_backup", {
        op: verb,
        repository: name,
        repoId: id ?? null,
        backupId,
        tag,
        options: {
          login,
          days,
          keep,
          index: project?.index,
          expected: project && {
            github: project.github,
            commit: project.commit,
            folder: project.folder,
          },
          useVault: verb === "download" && useVault && vaultEligible,
        },
        password: ["fresh", "upload", "schedule", "download"].includes(verb)
          ? password
          : "",
      })) as Reply;
    const refresh = async (selected?: string) => {
      const result = (await api.invoke("workspace", { action: "backups" })) as {
        rows: Local[];
        invalid?: number;
      };
      if (!Array.isArray(result.rows)) throw Error();
      setLocalIssue(
        result.invalid
          ? tr(
              "Cópias locais inválidas ignoradas",
              "Invalid local backups skipped",
            ) +
              " · " +
              result.invalid
          : "",
      );
      setLocal(result.rows);
      if (setup) setInitialCount(result.rows.length);
      let previous = "";
      try {
        previous = localStorage.getItem("devstation.lastRestore") || "";
      } catch {}
      setCopy(
        selected ||
          (recovery && result.rows.some((r) => r.id === previous)
            ? previous
            : result.rows[0]?.id) ||
          "",
      );
      setProjects(undefined);
    };
    const listCopies = async (
      name = label,
      id = connected?.id,
      login = status.login,
      preferred = "",
    ) => {
      setListed(false);
      setRemote([]);
      setTag("");
      const rows = (await call("list", "", name, id, login)).rows;
      if (!Array.isArray(rows)) throw Error();
      rows.sort((a, b) => Date.parse(b.created) - Date.parse(a.created));
      setRemote(rows);
      setListed(true);
      setTag(rows.find((r) => r.tag === preferred)?.tag || rows[0]?.tag || "");
    };
    const inventory = async (id: string) => {
      const result = await call("projects", id);
      if (!Array.isArray(result.projects)) throw Error();
      setProjects(result.projects);
      setTechnicalNames(result.technicalNames ?? []);
      setUnavailable(result.unavailable ?? []);
      setOutcomes({});
    };
    const activate = async (id: string) => {
      if (
        !window.confirm(
          tr(
            "Substituir o OpenClaw local, incluindo contas, conversas e aprovações? Os serviços serão parados e haverá uma cópia preventiva. Os caminhos gerenciados serão adaptados ao usuário atual.",
            "Replace local OpenClaw, including accounts, chats and approvals? Services will stop, a safety copy will be made and managed paths adapted to this user.",
          ) +
            "\n" +
            id,
        )
      )
        return;
      const result = await call("restore", id);
      if (!result.safety) throw Error();
      setRestored(id);
      try {
        localStorage.setItem("devstation.lastRestore", id);
      } catch {}
      setHistory(
        tr(
          "Confira as sessões em Consultar sessões.",
          "Check sessions in Check sessions.",
        ),
      );
      try {
        const summary = (await api.invoke("workspace", {
          action: "history",
        })) as { main: number; linked: number; partial: boolean };
        if (
          Number.isInteger(summary.main) &&
          Number.isInteger(summary.linked)
        ) {
          setHistory(
            tr("Sessões do Orquestrador", "Orchestrator sessions") +
              " · " +
              summary.main +
              " · " +
              tr(
                "Sessões vinculadas a projetos nos agentes",
                "Agent sessions linked to projects",
              ) +
              " · " +
              summary.linked +
              (summary.partial
                ? tr(" · leitura parcial", " · partial scan")
                : ""),
          );
        }
      } catch {
        /* History is optional. The restore already succeeded. */
      }
      setProjects(undefined);
      let warning = "";
      try {
        await inventory(id);
      } catch {
        warning = tr(
          " Não foi possível consultar os projetos. Tente novamente.",
          " Project list unavailable. Retry.",
        );
      }
      setMessage(
        tr("Restauração concluída. Cópia preventiva", "Restored. Safety copy") +
          " · " +
          result.safety.slice(0, 8) +
          warning,
      );
    };

    try {
      if (op === "status") {
        reset();
        setCopy("");
        setDestination("");
        setLocal([]);
        setProjects(undefined);
        setStatus({});
        setLocalIssue("");
        try {
          await refresh();
        } catch (e) {
          setLocalIssue(
            errors[String(e)] ||
              tr(
                "Não foi possível consultar os backups locais.",
                "Cannot list local backups.",
              ),
          );
        }
        const info = (await call("status")) as Status;
        setStatus(info);
        const target =
          info.schedule?.repository ||
          (info.login ? info.login + "/devstation-backups" : "");
        setDestination(target);
        if (info.login && target) {
          try {
            const found = await call(
              "discover",
              "",
              target,
              undefined,
              info.login,
            );
            if (typeof found.id === "number" && found.repository === target) {
              setConnected({ name: target, id: found.id });
              await listCopies(target, found.id, info.login);
            }
          } catch (e) {
            setMessage(
              errors[String(e)] ||
                tr(
                  "Confira o destino sugerido.",
                  "Check suggested destination.",
                ),
            );
          }
        }
      } else if (op === "discover" || op === "create") {
        reset();
        const name = destination.trim();
        const result = await call(op, "", op === "create" ? newName : name);
        if (!result.repository || typeof result.id !== "number") throw Error();
        setConnected({ name: result.repository, id: result.id });
        setDestination(result.repository);
        await listCopies(result.repository, result.id);
      } else if (op === "list") {
        await listCopies();
        setMessage(
          tr(
            "Lista atualizada. Até 100 cópias.",
            "List refreshed. Up to 100 copies.",
          ),
        );
      } else if (op === "schedule" || op === "off") {
        const next = (await call(op)) as Schedule;
        setStatus({ ...status, schedule: next });
        setMessage(
          op === "off"
            ? tr("Agenda desativada.", "Schedule disabled.")
            : tr("Agenda ativada.", "Schedule enabled."),
        );
      } else if (saving) {
        setReceipt("");
        setListed(false);
        setTag("");
        setRemote([]);
        const result = await call(op);
        if (!result.tag || !/^devstation-backup-[a-f0-9]{32}$/.test(result.tag))
          throw Error();
        const sent = result.tag;
        setReceipt(sent);
        clearSecret();
        let notice = tr(
          "Cópia enviada e conferida na nuvem.",
          "Copy uploaded and verified in the cloud.",
        );
        try {
          await listCopies(label, connected?.id, status.login, sent);
        } catch {
          notice += tr(
            " Não foi possível atualizar a lista remota.",
            " Could not refresh the remote list.",
          );
        }
        if (op === "fresh") {
          try {
            await refresh();
          } catch {
            notice += tr(
              " Falha ao atualizar a lista local.",
              " Could not refresh the local list.",
            );
          }
        }
        setMessage(notice);
      } else if (downloading) {
        const id = (await call("download")).id;
        if (typeof id !== "string") throw Error();
        await refresh(id);
        setMessage(
          tr(
            "Cópia importada. Confira as opções de recuperação.",
            "Copy imported. Review recovery options.",
          ),
        );
        if (op === "migrate") await activate(id);
      } else if (op === "restore") await activate(copy);
      else if (op === "projects") await inventory(copy);
      else if (op === "project") {
        let count = 0;
        for (const [i, project] of group.entries()) {
          setProgress(i + 1 + " / " + group.length + " · " + project.github);
          try {
            const result = await call(
              "project",
              copy,
              label,
              connected?.id,
              status.login,
              project,
            );
            if (result.project !== project.github) throw Error();
            setOutcomes((old) => ({ ...old, [project.index]: "ok" }));
            count++;
          } catch (e) {
            setOutcomes((old) => ({
              ...old,
              [project.index]:
                errors[String(e)] ||
                tr(
                  "Falha no download. Confira rede e permissões.",
                  "Download failed. Check network and permissions.",
                ),
            }));
          }
        }
        setMessage(
          tr("Projetos baixados", "Projects downloaded") +
            " · " +
            count +
            " / " +
            group.length,
        );
      }
    } catch (e) {
      setMessage(
        errors[String(e)] ||
          tr(
            "Falha na operação. Confira a conta, a rede, o espaço e a instalação local.",
            "Operation failed. Check account, network, storage and local installation.",
          ),
      );
    } finally {
      clearSecret();
      setProgress("");
      lock.current = false;
      setBusy(false);
    }
  }
  const btn = (op: string, title: string, off = false) => (
    <button type="button" disabled={busy || off} onClick={() => void run(op)}>
      {title}
    </button>
  );
  const ready = status.openclaw && status.gpg;
  const results: Record<string, string> = {
    ok: tr("Sucesso", "Success"),
    failed: tr("Falha no backup", "Backup failed"),
    interrupted: tr(
      "Iniciado sem confirmação de término",
      "Started without confirmed completion",
    ),
    retention: tr("Enviado, confira a retenção", "Uploaded, check retention"),
  };
  function open(recovery: boolean) {
    setOpeningRecovery(recovery);
    setTab(recovery ? 3 : 0);
    modal.current?.showModal();
    void run("status", [], recovery);
  }
  return (
    <>
      {setup && initialCount !== undefined && (
        <span>
          {initialCount < 0
            ? tr(
                "Leitura local indisponível. Tente Recuperar ambiente.",
                "Local scan unavailable. Try Recover environment.",
              )
            : tr("Cópias locais encontradas", "Local copies found") +
              " · " +
              initialCount}
        </span>
      )}
      {!setup && (
        <button
          className="link"
          disabled={disabled}
          onClick={() => open(false)}
        >
          {tr("Backup em nuvem", "Cloud backup")}
        </button>
      )}
      <button
        className={setup ? "primary" : "link"}
        disabled={disabled}
        onClick={() => open(true)}
      >
        {tr("Recuperar ambiente", "Recover environment")}
      </button>
      <WorkspaceDialog
        dialog={modal}
        title={
          openingRecovery
            ? tr("Recuperar ambiente", "Recover environment")
            : tr("Backup em nuvem", "Cloud backup")
        }
        tr={tr}
        locked={busy}
        className="ds-github ds-cloud"
        onClose={() => {
          reset();
          setProjects(undefined);
          if (restored) {
            setRestored("");
            onRestored?.();
          }
        }}
        status={
          <p role="status">
            {busy
              ? progress ||
                tr(
                  "Aguarde e mantenha a janela aberta.",
                  "Please wait and keep this window open.",
                )
              : message}
          </p>
        }
      >
        <p>
          {status.login
            ? "GitHub · @" + status.login
            : tr(
                "Para consultar a nuvem, conecte o GitHub. A recuperação local funciona sem essa conexão.",
                "Connect GitHub to check cloud copies. Local recovery works without this connection.",
              )}
        </p>
        {status.gh === false && (
          <p>{tr("Instale o GitHub CLI.", "Install GitHub CLI.")}</p>
        )}
        {status.gpg === false && (
          <p>{tr("Instale o GnuPG.", "Install GnuPG.")}</p>
        )}
        {status.openclaw === false && (
          <p>
            {tr("Instale o perfil OpenClaw.", "Install the OpenClaw profile.")}
          </p>
        )}
        <fieldset disabled={busy}>
          <div
            className="provider-tabs"
            role="tablist"
            aria-label={tr("Backup", "Backup")}
          >
            {tabs.map((label, index) => (
              <button
                key={index}
                type="button"
                role="tab"
                id={"cloud-tab-" + index}
                aria-controls={"cloud-panel-" + index}
                aria-selected={tab === index}
                tabIndex={tab === index ? 0 : -1}
                onClick={() => switchTab(index)}
                onKeyDown={(event) => {
                  const next = new Map([
                    ["ArrowRight", (index + 1) % tabs.length],
                    ["ArrowLeft", (index + tabs.length - 1) % tabs.length],
                    ["Home", 0],
                    ["End", tabs.length - 1],
                  ]).get(event.key);
                  if (next === undefined) return;
                  event.preventDefault();
                  switchTab(next);
                  event.currentTarget.parentElement
                    ?.querySelectorAll("button")
                    [next].focus();
                }}
              >
                {label}
              </button>
            ))}
          </div>
          {connected && (
            <>
              <strong>
                {tr("Destino verificado", "Verified destination")}:{" "}
                {connected.name}
              </strong>
              <p aria-live="polite">
                {!listed
                  ? tr(
                      "Lista de cópias não confirmada.",
                      "Copy list unconfirmed.",
                    )
                  : receipt && !remote.some((r) => r.tag === receipt)
                    ? tr(
                        "O envio verificado ainda não aparece na lista atual. Atualize a consulta.",
                        "The verified upload is missing from the current list. Refresh the list.",
                      )
                    : remote.length
                      ? tr("Cópias encontradas", "Copies found") +
                        " · " +
                        remote.length +
                        " · " +
                        tr("Mais recente", "Latest") +
                        " · " +
                        new Date(remote[0].created).toLocaleString()
                      : tr(
                          "Nenhuma cópia encontrada nas últimas 100 releases. Use Enviar para criar uma cópia.",
                          "No copies found in the last 100 releases. Use Upload to create one.",
                        )}
              </p>
              {receipt && (
                <p className="cloud-receipt">
                  {tr(
                    "Último envio verificado nesta janela",
                    "Last verified upload in this window",
                  )}{" "}
                  · GitHub → Releases · <code>{receipt}</code>
                </p>
              )}
            </>
          )}
          {!connected &&
            (tab === 1 || (tab === 2 && !schedule?.repository)) && (
              <p>
                {tr(
                  "Localize ou crie um repositório privado em Destino.",
                  "Find or create a private repository under Destination.",
                )}
              </p>
            )}
          {tabs.map((_, index) => (
            <div
              role="tabpanel"
              key={index}
              hidden={tab !== index}
              id={"cloud-panel-" + index}
              aria-labelledby={"cloud-tab-" + index}
            >
              {tab === index && (
                <>
                  {tab === 0 && (
                    <>
                      <label>
                        {tr(
                          "Repositório existente (dono/nome) ou nome para criar",
                          "Existing repository (owner/name) or new name",
                        )}
                        <input
                          value={destination}
                          maxLength={140}
                          onChange={(e) => {
                            reset();
                            setDestination(e.target.value);
                          }}
                        />
                      </label>
                      <div className="ds-workspace-actions">
                        {btn(
                          "discover",
                          tr("Localizar destino", "Find destination"),
                          !status.login || !destination.trim(),
                        )}
                        {btn(
                          "create",
                          tr(
                            "Criar repositório privado",
                            "Create private repository",
                          ),
                          !status.login || !!connected || !destination.trim(),
                        )}
                      </div>

                      <p>
                        {tr(
                          "Criar o repositório apenas prepara o destino. As cópias criptografadas ficam em GitHub → Releases, fora da lista de arquivos.",
                          "Creating a repository only prepares the destination. Encrypted backups appear in GitHub → Releases, outside the file list.",
                        )}
                      </p>
                      {connected &&
                        btn(
                          "list",
                          tr("Listar cópias na nuvem", "List cloud copies"),
                        )}
                    </>
                  )}
                  {tab === 2 && (
                    <>
                      {" "}
                      {schedule?.repository && (
                        <section>
                          <strong>
                            {tr("Agenda ativa", "Active schedule")} ·{" "}
                            {schedule.repository}
                          </strong>
                          <p>
                            {schedule.days === 1
                              ? tr("Diária", "Daily")
                              : tr("Semanal", "Weekly")}{" "}
                            · {tr("Manter", "Keep")} {schedule.keep || "∞"}
                          </p>
                          {schedule.last && (
                            <p>
                              {new Date(schedule.last).toLocaleString()} ·{" "}
                              {results[schedule.result || ""]}
                            </p>
                          )}
                          {btn(
                            "off",
                            tr("Desativar agenda", "Disable schedule"),
                          )}
                        </section>
                      )}
                    </>
                  )}
                  {tab === 3 && (
                    <>
                      <p>
                        {tr(
                          "A restauração inclui configurações, sessões e áreas de trabalho do OpenClaw. Os projetos externos são opcionais. Confira as contas após restaurar.",
                          "Restore includes OpenClaw configuration, sessions and workspaces. External projects are optional. Check accounts after restore.",
                        )}
                      </p>
                      {localIssue && <p role="alert">{localIssue}</p>}
                      {!busy && !localIssue && !local.length && (
                        <p>
                          {tr(
                            "Nenhuma cópia local encontrada.",
                            "No local backups found.",
                          )}
                        </p>
                      )}
                      {restored && (
                        <>
                          <p>{history}</p>
                          <p>
                            {tr(
                              "Ambiente restaurado. Confira Provedores e modelos e o perfil de execução desta máquina.",
                              "Environment restored. Check providers, models and this machine’s execution profile.",
                            )}
                          </p>
                        </>
                      )}
                    </>
                  )}
                  {(tab === 1 || tab === 3) && (
                    <>
                      {" "}
                      {local.length > 0 && (
                        <label>
                          {tr(
                            "Cópia local para enviar ou recuperar",
                            "Local copy to upload or recover",
                          )}
                          <select
                            value={copy}
                            onChange={(e) => {
                              setCopy(e.target.value);
                              setProjects(undefined);
                              clearSecret();
                            }}
                          >
                            {local.map((row) => (
                              <option key={row.id} value={row.id}>
                                {row.created} · {row.version} ·{" "}
                                {row.id.slice(0, 8)}
                              </option>
                            ))}
                          </select>
                        </label>
                      )}
                    </>
                  )}
                  {connected && (
                    <>
                      {tab === 3 && (
                        <>
                          {btn(
                            "list",
                            tr("Listar cópias na nuvem", "List cloud copies"),
                          )}
                          {remote.length > 0 && (
                            <label>
                              {tr(
                                "Cópia na nuvem para baixar",
                                "Cloud copy to download",
                              )}
                              <select
                                value={tag}
                                onChange={(e) => {
                                  setTag(e.target.value);
                                  clearSecret();
                                }}
                              >
                                {remote.map((r) => (
                                  <option key={r.tag} value={r.tag}>
                                    {r.created} · {r.tag.slice(-8)}
                                  </option>
                                ))}
                              </select>
                            </label>
                          )}

                          {vaultEligible && (
                            <label className="vault-option">
                              <input
                                type="checkbox"
                                checked={useVault}
                                onChange={(e) => {
                                  clearSecret();
                                  setVault(e.target.checked);
                                }}
                              />
                              {tr(
                                "Usar o cofre da agenda neste computador",
                                "Use this computer’s schedule keyring",
                              )}
                            </label>
                          )}
                        </>
                      )}
                      {(tab === 1 || (tab === 2 && !schedule?.repository)) && (
                        <>
                          <p>
                            {tr(
                              "Senha obrigatória. Use pelo menos 12 caracteres, sem espaços nas pontas. Guarde a senha ou a chave fora deste computador.",
                              "Password required. Use at least 12 characters without surrounding spaces. Save the password or key outside this computer.",
                            )}
                          </p>
                          <button
                            type="button"
                            onClick={generated ? clearSecret : generate}
                          >
                            {generated
                              ? tr("Usar senha própria", "Use my own password")
                              : tr(
                                  "Gerar chave de recuperação",
                                  "Generate recovery key",
                                )}
                          </button>
                          {generated && (
                            <p>
                              {tr(
                                "Esta chave substitui a senha. Guarde-a agora e repita-a no campo de confirmação. Ela será apagada da tela ao mudar de aba ou concluir a operação.",
                                "This key replaces the password. Save it now and repeat it in the confirmation field. It clears on tab change or operation completion.",
                              )}
                            </p>
                          )}
                        </>
                      )}
                      {(tab === 1 ||
                        (tab === 2 && !schedule?.repository) ||
                        (tab === 3 && tag && !useVault)) && (
                        <>
                          {" "}
                          <label>
                            {tr("Senha de recuperação", "Recovery password")}
                            <input
                              required
                              type={generated ? "text" : "password"}
                              readOnly={generated}
                              autoComplete={
                                tab === 3 ? "current-password" : "new-password"
                              }
                              maxLength={1024}
                              value={password}
                              onChange={(e) => setPassword(e.target.value)}
                            />
                          </label>
                        </>
                      )}
                      {tab === 3 && (
                        <>
                          {tag && (
                            <div className="ds-workspace-actions">
                              {btn(
                                "download",
                                tr(
                                  "Baixar para backup local",
                                  "Download to local backups",
                                ),
                                !ready,
                              )}
                              {btn(
                                "migrate",
                                tr(
                                  "Baixar e restaurar",
                                  "Download and restore",
                                ),
                                !ready,
                              )}
                            </div>
                          )}

                          <details>
                            <summary>
                              {tr("Esqueci a senha", "Forgot password")}
                            </summary>
                            <p>
                              {tr(
                                "Use a chave guardada para esta cópia ou o cofre, quando disponível. Se ainda tiver a cópia local, envie-a com uma nova senha. Sem o segredo original, o cofre ou uma cópia local, não há recuperação.",
                                "Use the key saved for this backup or the keyring when available. If you have a local copy, upload it with a new password. Without the original secret, keyring or a local copy, recovery is not possible.",
                              )}
                            </p>
                          </details>
                        </>
                      )}
                      {(tab === 1 || (tab === 2 && !schedule?.repository)) && (
                        <>
                          {" "}
                          <label>
                            {tr(
                              "Confirme a senha para enviar",
                              "Confirm password for upload",
                            )}
                            <input
                              required
                              type="password"
                              autoComplete="new-password"
                              maxLength={1024}
                              value={confirmation}
                              onChange={(e) => setConfirmation(e.target.value)}
                            />
                          </label>
                          {password &&
                            confirmation &&
                            password !== confirmation && (
                              <p role="alert">
                                {tr(
                                  "As senhas não coincidem.",
                                  "Passwords do not match.",
                                )}
                              </p>
                            )}
                        </>
                      )}
                      {tab === 1 && (
                        <>
                          <p>
                            {tr(
                              "A cópia local pode conter conversas e credenciais. Ela permanece legível no disco e é criptografada antes do envio.",
                              "Local copies may contain chats and credentials. They remain readable on disk and are encrypted before upload.",
                            )}
                          </p>
                          <div className="ds-workspace-actions">
                            {btn(
                              "upload",
                              tr(
                                "Enviar cópia criptografada",
                                "Upload encrypted copy",
                              ),
                              !ready || !copy,
                            )}
                            {btn(
                              "fresh",
                              tr("Criar e enviar", "Create and upload"),
                              !ready,
                            )}
                          </div>
                        </>
                      )}
                      {tab === 2 && !schedule?.repository && (
                        <>
                          {!status.vault && (
                            <p>
                              {tr(
                                "Cofre indisponível. Instale libsecret-tools.",
                                "Keyring unavailable. Install libsecret-tools.",
                              )}
                            </p>
                          )}
                          <p>
                            {tr(
                              "Requer libsecret-tools e cofre desbloqueado. A agenda da sessão Linux guarda a senha no cofre. Só remove versões automáticas desta agenda após conferir uma nova. Cópias locais e manuais ficam preservadas.",
                              "Requires libsecret-tools and an unlocked keyring. The Linux user schedule stores the password in the keyring. Only versions from this schedule are removed after verifying a new copy. Manual and local copies are preserved.",
                            )}
                          </p>
                          <label>
                            {tr("Frequência", "Frequency")}
                            <select
                              value={days}
                              onChange={(e) => setDays(Number(e.target.value))}
                            >
                              <option value={1}>{tr("Diária", "Daily")}</option>
                              <option value={7}>
                                {tr("Semanal", "Weekly")}
                              </option>
                            </select>
                          </label>
                          <label>
                            {tr(
                              "Cópias automáticas na nuvem",
                              "Scheduled cloud copies",
                            )}
                            <select
                              value={keep}
                              onChange={(e) => setKeep(Number(e.target.value))}
                            >
                              <option value={0}>
                                {tr("Manter todas", "Keep all")}
                              </option>
                              {[3, 7, 30].map((n) => (
                                <option key={n}>{n}</option>
                              ))}
                            </select>
                          </label>
                          {btn(
                            "schedule",
                            tr("Ativar agenda", "Enable schedule"),
                            !ready || !status.vault,
                          )}
                        </>
                      )}
                    </>
                  )}
                  {tab === 3 && (
                    <>
                      {copy && (
                        <details
                          key={copy + restored}
                          open={openingRecovery || !!restored}
                        >
                          <summary>
                            {tr(
                              "Restaurar cópia local e consultar projetos",
                              "Restore local copy and browse projects",
                            )}
                          </summary>
                          <p>
                            {tr(
                              "Use um perfil Equilíbrio instalado com a mesma versão do OpenClaw. A migração adapta os caminhos gerenciados. Faça login novamente se necessário.",
                              "Use an installed Equilíbrio profile with the same OpenClaw version. Managed paths are adapted. Sign in again if necessary.",
                            )}
                          </p>
                          {btn(
                            "restore",
                            tr(
                              "Restaurar no usuário atual",
                              "Restore to current user",
                            ),
                          )}
                          <p>
                            {tr(
                              "Projetos externos usam a revisão publicada no GitHub. Alterações locais não são recuperadas.",
                              "External projects use published GitHub commits. Local edits cannot be recovered.",
                            )}
                          </p>
                          {btn(
                            "projects",
                            tr(
                              "Consultar projetos externos",
                              "List external projects",
                            ),
                          )}
                          {projects && (
                            <RecoveryProjects
                              key={copy}
                              tr={tr}
                              projects={projects}
                              technicalNames={technicalNames}
                              unavailable={unavailable}
                              results={outcomes}
                              recover={(items) => void run("project", items)}
                            />
                          )}
                        </details>
                      )}

                      {!connected && (
                        <p>
                          {tr(
                            "Para baixar cópias da nuvem, verifique o destino.",
                            "Verify the destination to download cloud copies.",
                          )}
                        </p>
                      )}
                    </>
                  )}
                </>
              )}
            </div>
          ))}
        </fieldset>
      </WorkspaceDialog>
    </>
  );
}
