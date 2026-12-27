import { useRef, useState } from "react";
import { workspaceErrors } from "./workspace";

type Translate = (pt: string, en: string) => string;
type Local = { id: string; created: string; version: string };
type Remote = { tag: string; created: string };
type Project = {
  github: string;
  commit: string;
  partial: boolean;
  index: number;
};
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
  projects?: Project[];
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
}: {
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
  const [days, setDays] = useState(1);
  const [keep, setKeep] = useState(0);
  const schedule = status.schedule;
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
    setPassword("");
    setConfirmation("");
  }
  function reset() {
    setConnected(undefined);
    setTag("");
    setRemote([]);
    clearSecret();
    setMessage("");
  }
  async function run(op: string, project?: Project) {
    if (!api || lock.current) return;
    const saving = ["upload", "fresh", "schedule"].includes(op);
    const downloading = ["download", "migrate"].includes(op);
    if (
      saving &&
      (password.trim() !== password ||
        password.length < 12 ||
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
    if (downloading && !password) {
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
        "Desativar agenda e remover a senha do cofre?",
        "Disable schedule and remove saved password?",
      ),
      project:
        tr(
          "Clonar a revisão publicada em ~/Projetos?",
          "Clone published revision into ~/Projetos?",
        ) +
        " " +
        project?.github,
    };
    if (
      prompts[op] &&
      !window.confirm(
        prompts[op] +
          "\n" +
          (op === "off"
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
    ) =>
      (await api.invoke("cloud_backup", {
        op: verb,
        repository: name,
        repoId: id ?? null,
        backupId,
        tag,
        options: { login, days, keep, index: project?.index },
        password: ["fresh", "upload", "schedule", "download"].includes(verb)
          ? password
          : "",
      })) as Reply;
    const refresh = async (selected?: string) => {
      const result = (await api.invoke("workspace", { action: "backups" })) as {
        rows: Local[];
      };
      setLocal(result.rows);
      setCopy(selected || result.rows[0]?.id || "");
      setProjects(undefined);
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
      setMessage(
        tr("Restauração concluída. Cópia preventiva", "Restored. Safety copy") +
          " · " +
          result.safety?.slice(0, 8),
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
        const info = (await call("status")) as Status;
        setStatus(info);
        const target =
          info.schedule?.repository ||
          (info.login ? info.login + "/devstation-backups" : "");
        setDestination(target);
        await refresh();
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
              const rows =
                (await call("list", "", target, found.id, info.login)).rows ||
                [];
              setRemote(rows);
              setTag(rows[0]?.tag || "");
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
      } else if (op === "list") {
        const rows = (await call(op)).rows || [];
        setRemote(rows);
        setTag(rows[0]?.tag || "");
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
        await call(op);
        setMessage(
          tr(
            "Cópia enviada e conferida na nuvem.",
            "Copy uploaded and verified in the cloud.",
          ),
        );
        if (op === "fresh") await refresh();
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
      else if (op === "projects") setProjects((await call(op)).projects || []);
      else if (op === "project") {
        await call(op);
        setMessage(
          tr(
            "Projeto recuperado em ~/Projetos.",
            "Project recovered under ~/Projetos.",
          ),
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
  return (
    <>
      <button
        className="link"
        disabled={disabled}
        onClick={() => {
          modal.current?.showModal();
          void run("status");
        }}
      >
        {tr("Backup em nuvem", "Cloud backup")}
      </button>
      <dialog
        className="ds-backups ds-github ds-cloud"
        ref={modal}
        aria-label={tr("Backup em nuvem", "Cloud backup")}
        onCancel={(e) => {
          if (busy) e.preventDefault();
        }}
        onClose={() => {
          reset();
          setProjects(undefined);
        }}
      >
        <h2>{tr("Backup em nuvem", "Cloud backup")}</h2>
        <p>
          {status.login
            ? "GitHub · @" + status.login
            : tr(
                "Conecte sua conta em Conectar com GitHub.",
                "Use Connect to GitHub first.",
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
          {schedule?.repository && (
            <section>
              <strong>
                {tr("Agenda ativa", "Active schedule")} · {schedule.repository}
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
              {btn("off", tr("Desativar agenda", "Disable schedule"))}
            </section>
          )}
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
              tr("Criar repositório privado", "Create private repository"),
              !status.login || !!connected || !destination.trim(),
            )}
          </div>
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
                    {row.created} · {row.version} · {row.id.slice(0, 8)}
                  </option>
                ))}
              </select>
            </label>
          )}
          {connected && (
            <>
              <p>
                <strong>
                  {tr("Destino verificado", "Verified destination")}:{" "}
                  {connected.name}
                </strong>
              </p>
              {btn("list", tr("Listar cópias na nuvem", "List cloud copies"))}
              {remote.length > 0 && (
                <label>
                  {tr("Cópia na nuvem para baixar", "Cloud copy to download")}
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
              <p>
                {tr(
                  "A cópia local contém conversas e pode incluir credenciais. Ela fica legível no disco e é criptografada antes do envio. Guarde a senha separadamente. Sem ela, não há recuperação.",
                  "Local copies may include chats and credentials. They are readable on disk and encrypted before upload. Save the password separately. Without it recovery is impossible.",
                )}
              </p>
              <label>
                {tr("Senha de recuperação", "Recovery password")}
                <input
                  type="password"
                  autoComplete="new-password"
                  maxLength={1024}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
              </label>
              {tag && (
                <div className="ds-workspace-actions">
                  {btn(
                    "download",
                    tr("Baixar para backup local", "Download to local backups"),
                    !ready,
                  )}
                  {btn(
                    "migrate",
                    tr("Baixar e restaurar", "Download and restore"),
                    !ready,
                  )}
                </div>
              )}
              <label>
                {tr(
                  "Confirme a senha para enviar",
                  "Confirm password for upload",
                )}
                <input
                  type="password"
                  autoComplete="new-password"
                  maxLength={1024}
                  value={confirmation}
                  onChange={(e) => setConfirmation(e.target.value)}
                />
              </label>
              <div className="ds-workspace-actions">
                {btn(
                  "upload",
                  tr("Enviar cópia criptografada", "Upload encrypted copy"),
                  !ready || !copy,
                )}
                {btn(
                  "fresh",
                  tr("Criar e enviar", "Create and upload"),
                  !ready,
                )}
              </div>
              {!schedule?.repository && (
                <details>
                  <summary>{tr("Agendar backups", "Schedule backups")}</summary>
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
                      <option value={7}>{tr("Semanal", "Weekly")}</option>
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
                </details>
              )}
            </>
          )}
          {copy && (
            <details>
              <summary>{tr("Recuperação", "Recovery")}</summary>
              <p>
                {tr(
                  "Use um perfil Equilíbrio instalado com a mesma versão do OpenClaw. A migração adapta os caminhos gerenciados. Faça login novamente se necessário.",
                  "Use an installed Equilíbrio profile with the same OpenClaw version. Managed paths are adapted. Sign in again if necessary.",
                )}
              </p>
              {btn(
                "restore",
                tr("Restaurar no usuário atual", "Restore to current user"),
              )}
              <p>
                {tr(
                  "Projetos externos usam a revisão publicada no GitHub. Alterações locais não são recuperadas.",
                  "External projects use published GitHub commits. Local edits cannot be recovered.",
                )}
              </p>
              {btn(
                "projects",
                tr("Consultar projetos externos", "List external projects"),
              )}
              {projects?.length === 0 && (
                <p>
                  {tr(
                    "Nenhum projeto GitHub elegível.",
                    "No eligible GitHub projects.",
                  )}
                </p>
              )}
              {projects?.map((item) => (
                <p key={item.index}>
                  <button
                    type="button"
                    onClick={() => void run("project", item)}
                  >
                    {tr("Recuperar", "Recover")} {item.github} ·{" "}
                    {item.commit.slice(0, 8)}
                  </button>{" "}
                  {item.partial &&
                    tr(
                      "Confira alterações não publicadas.",
                      "Check for unpublished changes.",
                    )}
                </p>
              ))}
            </details>
          )}
        </fieldset>
        <p role="status">
          {busy
            ? tr(
                "Aguarde e mantenha a janela aberta.",
                "Please wait and keep this window open.",
              )
            : message}
        </p>
        <button disabled={busy} onClick={() => modal.current?.close()}>
          {tr("Fechar", "Close")}
        </button>
      </dialog>
    </>
  );
}
