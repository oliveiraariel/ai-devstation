import { GitHubAccess } from "./github";
import { Workspace, workspaceErrors } from "./workspace";
import { useState, useEffect, useRef } from "react";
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
  needsLogin?: boolean;
  check?: string;
  blockedBy?: string[];
  id: string;
  phase?: string;
  task?: string;
  package?: string;
  packages?: Record<string,string>;
  recover?: boolean;
  received?: number;
  total?: number;
  layers?: number;
  percent?: number;
  external?: boolean;
  release?: boolean;
  archive?: boolean;
  owners?: string[];
  affected?: string[];
  modified?: boolean;
  route: string;
  state: string;
  target?: string;
  url?: string;
  reason?: string;
};
type Plan = {
  live?: boolean;
  prepareLinux?: boolean;
  afterRefresh?: boolean;
  warning?: string;
  rows: Row[];
  packages: string[];
  updates?: string[];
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
// During preparation and editor checks the React stop flag alone prevents dispatch.
let executingJob = "";
export async function requestStop(jobId: string) {
  if (executingJob !== jobId) return;
  if (!core) throw Error();
  await core.invoke("request_stop", { jobId });
}
function ToolProgress({
  row,
  tr,
}: {
  row: Row;
  tr: (a: string, b: string) => string;
}) {
  const [elapsed, tick] = useState(0);
  useEffect(() => {
    tick(0);
    const start = Date.now();
    const timer = setInterval(
      () => tick(Math.floor((Date.now() - start) / 1000)),
      1000,
    );
    return () => clearInterval(timer);
  }, [row.id, row.task]);
  const percent =
    row.total && row.received
      ? Math.min(100, Math.floor((100 * row.received) / row.total))
      : row.percent;
  const tasks: Record<string, string> = {
    snapshot: tr("Verificando os três projetos","Verifying three projects"),
    venv: tr("Preparando Python isolado","Preparing isolated Python"),
    pip: tr("Instalando o Orchestrator e dependências","Installing Orchestrator and dependencies"),
    codex: tr("Instalando o plugin oficial Codex","Installing the official Codex plugin"),
    gateway: tr("Iniciando o Gateway local","Starting local Gateway"),
    team: tr("Verificando agentes e skills no Gateway","Checking agents and skills on the Gateway"),
    bridge: tr("Verificando o Bridge no agente main","Checking Bridge for main"),
    room: tr("Iniciando e testando o Control Room","Starting and testing Control Room"),
    verify: row.route==="APT" ? tr("Verificando versão", "Checking version") : tr("Verificando arquivos", "Checking files"),
    authorize: tr("Iniciando o APT · confira se o Linux pediu sua senha", "Starting APT · check for a password prompt"),
    simulate: tr("Conferindo dependências", "Checking dependencies"),
    prepare: tr("Preparando pacote", "Preparing package"),
    indexing: tr("Lendo índices e conferindo versões", "Reading indexes and checking versions"),
    unpack: tr("Instalando pacote", "Installing package"),
    configure: tr("Configurando pacote", "Configuring package"),
    installed: tr("Pacote instalado", "Package installed"),
    index: tr("Baixando índices", "Downloading indexes"),
    download: row.phase==="apt" ? tr("Baixando pacotes", "Downloading packages") : tr("Baixando", "Downloading"),
    packages: tr("Processando pacotes APT", "Processing APT packages"),
    layers: tr("Camadas iniciadas", "Layers started") + " · " + row.layers,
    image: tr("Salvando imagem", "Saving image"),
    backup: tr(
      "Preservando o banco e copiando o volume",
      "Preserving the database and cloning storage",
    ),
    exportHR: tr("Exportando HR da cópia", "Exporting HR from the clone"),
    importHR: tr(
      "Importando HR no novo banco",
      "Importing HR into the new database",
    ),
    checkHR: tr(
      "Validando tabelas, objetos e acesso HR",
      "Checking tables, objects and HR access",
    ),
    rollback: tr(
      "Restaurando o banco original",
      "Restoring the original database",
    ),
    oraclePullLite: tr("Baixando Oracle Free Lite", "Downloading Oracle Free Lite"),
    oraclePull: tr("Baixando imagem do Oracle Free", "Downloading Oracle Free image"),
    oracleStart: tr("Preparando contêiner e volume", "Preparing container and volume"),
    database: tr("Aguardando abertura de FREEPDB1 para leitura e escrita", "Waiting for FREEPDB1 to open for reading and writing"),
    listener: tr("Aguardando conexão com FREEPDB1 na porta 1521", "Waiting for FREEPDB1 on port 1521"),
    hrLogin: tr("Configurando e testando acesso HR", "Setting up and testing HR access"),
    extract: tr("Extraindo arquivos", "Extracting files"),
    schema: tr("Criando tabelas e carregando dados HR", "Creating tables and loading HR data"),
    scripts: tr("Scripts HR verificados", "HR scripts verified"),
  };
  const label =
    tasks[row.task ?? ""] ??
    (row.route === "APT"
      ? tr("Lote APT · aguardando progresso", "APT batch · awaiting progress")
      : tr("Em andamento", "In progress"));
  return (
    <div className="tool-progress">
      <span>
        {label}{row.package ? " · " + row.package : ""}
        {row.received
          ? " · " + (row.received / 1048576).toFixed(1) + " MiB"
          : ""}
        {percent != null ? " · " + percent + "%" : ""} ·{" "}
        {Math.floor(elapsed / 60)}:{String(elapsed % 60).padStart(2, "0")}
      </span>
      <progress max={100} value={percent} aria-label={label} />
    </div>
  );
}
export function Batch({
  jobId,
  stop,
  activity,
  oracleLite, terminalLinks, shortcuts,
  ids,
  excluded,
  action,
  profile,
  remove,
  tr,
  busy,
  setBusy,
  close, finish,
  refresh,
}: {
  jobId: string;
  stop: { current: boolean };
  activity: (msg: string) => void;
  oracleLite: boolean;
  terminalLinks: boolean;
  shortcuts: boolean;
  ids: string[];
  excluded: string[];
  action: string;
  direct: boolean;
  profile: string;
  remove: boolean;
  tr: (p: string, e: string) => string;
  busy: boolean;
  setBusy: (v: boolean) => void;
  close: () => void;
  finish: (s: string) => void;
  refresh: () => void;
}) {
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    if (!busy) return;
    const start = Date.now();
    setSeconds(0);
    const timer = window.setInterval(() => setSeconds(Math.floor((Date.now()-start)/1000)),1000);
    return () => window.clearInterval(timer);
  }, [busy]);
  const maintenance = action !== "install";
  const [plan, setPlan] = useState<Plan | null>(null),
    [offer, setOffer] = useState<Offer | null>(null);
  const [status, setStatus] = useState(""),
    [done, setDone] = useState(false);
  const [apt, setApt] = useState<Row | null>(null);
  const rows = plan?.rows ?? [];
  const [showTools, setShowTools] = useState(false);
  const compactResult = done && !busy && !remove && !maintenance &&
    rows.some(r => typeof r.needsLogin === "boolean" && r.state === "done") &&
    rows.every(r => ["done", "present"].includes(r.state) && !r.reason &&
      !r.modified && !r.affected?.length &&
      (!r.check || ["ready","installed","configured","verified"].includes(r.check)));
  const batchRows = rows.filter(r => apt?.phase === "apt" && r.route === "APT" &&
    ["running", "pending"].includes(r.state));
  const currentPackage = apt?.package;
  const packageOwner = currentPackage && batchRows.find(r =>
    r.packages ? Object.hasOwn(r.packages,currentPackage) : r.target?.split(" ").includes(currentPackage));
  const labels: Record<string, string> = {
    stopped: tr("Interrompida", "Stopped"),
    kept: tr("Preservada", "Kept"),
    archived: tr("Arquivada", "Archived"),
    removed: tr("Removida", "Removed"),
    locked: tr("Conta desativada", "Account disabled"),
    remove_failed: tr("Falhou", "Failed"),
    present: tr("Já disponível", "Already present"),
    restored: tr("Restaurado", "Restored"),
    blocked: tr("Bloqueada", "Blocked"),
    pending: tr("Na fila", "Queued"),
    batch: tr("No lote APT", "In APT batch"),
    running: tr("Executando", "Running"),
    failed: tr("Falhou", "Failed"),
    done: tr("Verificada", "Verified"),
    guide: tr("Etapa manual", "Manual step"),
  };
  const reasons: Record<string, string> = {
    ...workspaceErrors(tr),
    hr_locked: tr("A conta HR não está aberta. Não foi possível confirmar o desbloqueio do laboratório.", "HR is not open. Lab account unlock could not be verified."),
    hr_volume: tr("Volume local do Oracle não reconhecido. Dados preservados.","Unrecognized Oracle volume. Data preserved."),
    hr_start: tr("FREEPDB1 não confirmou leitura e escrita. Verifique a inicialização e o acesso administrativo.","FREEPDB1 did not confirm read-write access. Check startup and admin access."),
    hr_credentials: tr(
      "Confira as permissões e o conteúdo de oracle-hr.txt. O arquivo foi preservado.",
      "Check oracle-hr.txt and its permissions. File preserved.",
    ),
    hr_partial: tr(
      "HR incompleto. Os objetos existentes foram preservados. Confira o esquema no FREEPDB1.",
      "Incomplete HR. Objects preserved. Inspect the schema in FREEPDB1.",
    ),
    hr_storage: tr(
      "Não foi possível localizar um espaço de dados disponível para o HR no FREEPDB1.",
      "Could not find an available HR tablespace in FREEPDB1.",
    ),
    hr_grant: tr(
      "Falha ao conceder permissões ao HR. Reavalie a seleção e tente novamente.",
      "Failed to grant HR privileges. Review the selection and retry.",
    ),
    hr_create: tr(
      "O banco recusou a criação do usuário HR.",
      "Database rejected HR account creation.",
    ),
    hr_port: tr(
      "A porta 1521 deve estar vinculada apenas a 127.0.0.1.",
      "Port 1521 must bind only to 127.0.0.1.",
    ),
    hr_listener: tr(
      "O serviço FREEPDB1 ainda não aceita conexões. Reavalie o HR.",
      "FREEPDB1 listener not ready. Retry HR.",
    ),
    hr_login: tr(
      "Falha ao conectar HR ao FREEPDB1. Confira a conta e a senha.",
      "HR login failed. Check account and password.",
    ),
    hr_verify: tr(
      "Falha na carga do HR. Confira as sete tabelas e os 107 funcionários.",
      "HR import failed. Check seven tables and 107 employees.",
    ),
    timeout: tr(
      "O tempo de espera terminou. Confira a conexão antes de repetir.",
      "Timed out. Check connectivity before retrying.",
    ),
    unavailable: tr(
      "Não foi possível validar esta operação na origem detectada.",
      "Could not verify this operation for the detected source.",
    ),
    oracle_version: tr(
      "A imagem oficial não confirmou a versão esperada. Banco original mantido.",
      "Image version mismatch. Original database kept.",
    ),
    oracle_scope: tr(
      "Feche as conexões SQL. A migração exige o contêiner gerenciado, somente HR e nenhum outro banco de usuário.",
      "Close SQL connections. Only the managed HR-only database is supported.",
    ),
    oracle_space: tr(
      "Libere 16 GiB após baixar a imagem para criar as cópias.",
      "Free 16 GiB after downloading the image.",
    ),
    oracle_login: tr(
      "Confira as credenciais locais do HR.",
      "Check local HR credentials.",
    ),
    oracle_start: tr(
      "O novo banco não ficou pronto a tempo.",
      "Database startup timed out.",
    ),
    oracle_back: tr(
      "Falha na migração. Banco original restaurado.",
      "Migration failed. Original database restored.",
    ),
    oracle_recovery: tr(
      "Recuperação pendente. Atualize a leitura e use Atualizar no Oracle.",
      "Recovery pending. Refresh and choose Update for Oracle.",
    ),
    manual_source: tr(
      "Sem pacote confirmado neste canal. Consulte o guia oficial.",
      "No confirmed package on this channel. Use the official guide.",
    ),
    repo_access: tr(
      "Falha ao baixar do GitHub. Confira a conexão e o acesso ao repositório.",
      "GitHub download failed. Check connectivity and repository access.",
    ),
    unsupported: tr(
      "Operação automática indisponível para esta origem. Os dados serão preservados.",
      "This source does not support this automatic action. Data will be preserved.",
    ),
    current: tr(
      "Sem versão mais recente nesse canal.",
      "No newer release on this channel.",
    ),
    auth_missing: tr(
      "O Linux não oferece pkexec. Confira o PolicyKit no Gerenciador de Aplicativos.",
      "pkexec is missing. Check PolicyKit in Software Manager.",
    ),
    apt_dns: tr(
      "O Linux não conseguiu localizar o servidor. Confira a rede e o DNS da máquina virtual.",
      "Cannot resolve repository host. Check VM networking and DNS.",
    ),
    apt_network: tr(
      "Sem conexão com o repositório. Confira a rede e tente novamente.",
      "Repository connection failed. Check the network and retry.",
    ),
    apt_lock: tr(
      "Outro processo está usando o APT. Aguarde o Gerenciador de Atualizações terminar.",
      "APT is busy. Wait for Update Manager to finish.",
    ),
    apt_auth: tr(
      "O Linux não concedeu autorização. Tente novamente na sessão gráfica.",
      "Linux did not grant permission. Retry from a desktop session.",
    ),
    apt_disk: tr(
      "Falta espaço para os pacotes. Libere espaço na máquina virtual.",
      "Not enough space for packages. Free some disk space.",
    ),
    apt_clock: tr("O APT recusou índices com data futura. Confira a data e a hora do Linux e do computador que hospeda a VM. Sincronize e tente novamente.","APT rejected future-dated indexes. Check the guest and host clocks, synchronize and retry."),
    apt_tls: tr(
      "Confira a data e a hora da máquina virtual e os certificados do Linux.",
      "Check VM clock and Linux certificates.",
    ),
    apt_signature: tr(
      "O APT não validou a assinatura de uma fonte. Confira os repositórios do Linux.",
      "APT could not authenticate a source. Check system repositories.",
    ),
    apt_dpkg: tr(
      "Uma instalação ficou interrompida. Conclua a reparação no gerenciador de pacotes.",
      "A package installation was interrupted. Repair it in the package manager.",
    ),
    apt_stale: tr(
      "O arquivo do pacote mudou ou saiu do servidor. Atualize o índice e reavalie.",
      "Package file changed or missing. Refresh the index and retry.",
    ),
    editor_network: tr(
      "Não foi possível baixar o VS Code ou consultar a Microsoft. Confira a rede.",
      "Could not reach Microsoft or download VS Code. Check networking.",
    ),
    editor_tool: tr(
      "Confira GnuPG e dpkg-deb no Linux. A verificação do pacote exige essas ferramentas.",
      "Check GnuPG and dpkg-deb. Both are needed to validate the package.",
    ),
    editor_integrity: tr(
      "A assinatura ou o conteúdo do VS Code não confere. Instalação interrompida.",
      "VS Code signature or package did not validate.",
    ),
    editor_stale: tr(
      "Versões da Microsoft divergentes ou índice fora da validade. Confira o relógio e reavalie.",
      "Microsoft versions differ or the index expired. Check the clock and retry.",
    ),
    editor_open: tr(
      "O VS Code foi instalado, mas o teste de abertura ou gravação falhou. Abra-o pelo menu e reavalie.",
      "VS Code installed but its launch or save test failed. Open it from the menu and retry.",
    ),
    editor_space: tr(
      "Espaço insuficiente para extrair o VS Code.",
      "Not enough space to extract VS Code.",
    ),
    editor_conflict: tr(
      "Já existe uma cópia ou um atalho do VS Code incompatível. Os arquivos foram preservados.",
      "Conflicting VS Code installation or shortcut preserved.",
    ),
    editor_home: tr(
      "O caminho da pasta pessoal não é compatível com o instalador do VS Code.",
      "Home path unsupported by the VS Code installer.",
    ),
    apt_resolution: tr(
      "O APT não conseguiu resolver este pacote sem remoções ou conflitos. Atualize o índice e reavalie.",
      "APT could not resolve this package safely. Refresh package lists and retry.",
    ),
    apt_index: tr(
      "Um ou mais repositórios falharam na atualização do índice APT.",
      "One or more repositories failed during APT refresh.",
    ),
    apt_apply: tr(
      "O APT não concluiu a instalação. Confira a autorização, a conexão e se outro gerenciador está aberto.",
      "APT did not finish. Check authorization, network and other package managers.",
    ),
    protected: tr(
      "Item protegido ou sem remoção automática.",
      "Protected or manual item.",
    ),
    bundled: tr("O npm acompanha o Node.js.", "npm is bundled with Node.js."),
    remove_check: tr("O dpkg recusou a simulação. Confira as dependências dos pacotes e o estado do sistema.", "dpkg refused the dry run. Check package dependencies and system status."),
    shared: tr(
      "Em uso por outro perfil ou ferramenta.",
      "Used by another profile or tool.",
    ),
    prior: tr(
      "Instalação anterior ou sem origem confirmada.",
      "Pre-existing or unconfirmed origin.",
    ),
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
    desktop_space: tr(
      "Reserve 3 GiB para o SQL Developer Desktop.",
      "Reserve 3 GiB for SQL Developer Desktop.",
    ),
    desktop_download: tr(
      "Não foi possível baixar o SQL Developer do site da Oracle.",
      "Could not download SQL Developer from Oracle.",
    ),
    desktop_layout: tr(
      "Estrutura do pacote da Oracle não reconhecida.",
      "Unrecognized Oracle package layout.",
    ),
    space: tr("Libere 15 GiB para Oracle.", "Free 15 GiB for Oracle."),
    conflict: tr(
      "Destino ocupado. Arquivos preservados.",
      "Destination occupied. Files preserved.",
    ),
    editor: tr("Confira o VS Code separadamente.", "Check VS Code separately."),
    verify: tr(
      "A validação falhou. Confira a instalação e o histórico.",
      "Verification failed. Review installation and history.",
    ),
    changed: tr(
      "Arquivo, versão ou origem mudou. Revise o item antes de tentar novamente.",
      "Plan changed. Check again.",
    ),
  };
  const needsOracle = (items: typeof rows) =>
    !remove &&
    items.some(
      (r) =>
        ["Oracle AI Database Free", "Oracle HR"].includes(r.id) &&
        r.state === "pending",
    );
  const oracle = needsOracle(rows);
  const project =
    !remove && !maintenance && ids.some((k) => index.get(k)?.project);
  const started = useRef(false),
    approvePhase = useRef(false);
  const [phase, setPhase] = useState(
    tr("Verificando o sistema…", "Checking system…"),
  );
  const [stage, setStage] = useState(0);
  const actionable = rows.some((r) => r.state === "pending" || r.release);
  const total = plan && !plan.prepareLinux ? rows.length : ids.length;
  const processed = rows.filter(
    (r) => !["pending", "running"].includes(r.state),
  ).length;
  const label = (id: string) => index.get(id)?.name ?? id;
  const active = apt ? (packageOwner ? packageOwner.id : undefined) : rows.find((r) => r.state === "running")?.id;
  useEffect(() => {
    if (active)
      document
        .querySelector(".batch-row[data-phase=running]")
        ?.scrollIntoView({ block: "nearest" });
  }, [active]);
  const running = apt ?? rows.find((r) => r.state === "running");
  const pct =
    running?.percent ??
    (running?.total
      ? Math.floor((100 * (running.received ?? 0)) / running.total)
      : undefined);
  useEffect(() => {
    activity(
      phase +
        " · " +
        processed +
        "/" +
        total +
        (pct !== undefined ? " · " + pct + "%" : ""),
    );
  }, [phase, processed, total, pct]);
  function change(row: Row) {
    if (row.phase === "index" || row.phase === "apt") {
      setApt(row.phase === "index"
        ? row.percent === 100 ? {...row, task:"indexing",percent:undefined} : {...row, task:"index"}
        : row);
      if (row.phase === "apt") setPhase(
        row.task === "download" ? tr("Baixando pacotes do Linux…","Downloading Linux packages…") :
        row.task === "authorize" ? tr("Autorização e preparação dos pacotes","Authorization and package preparation") :
        tr("Aplicando pacotes do Linux…","Applying Linux packages…"));
      return;
    }
    setApt(null);
    if (row.phase) {
      if (approvePhase.current) return;
      if (row.phase === "inventory") {
        setStage(1);
        setPhase(
          tr(
            "Verificando ferramentas instaladas…",
            "Checking installed tools…",
          ),
        );
      } else {
        setStage(2);
        setPhase(tr("Preparando o ambiente…", "Preparing environment…"));
      }
      return;
    }
    if (row.state === "running") {
      setPhase(
        remove
          ? tr("Desinstalando ", "Removing ") + label(row.id) + "…"
          : maintenance
            ? (action === "update"
                ? tr("Atualizando ", "Updating ")
                : tr("Reinstalando ", "Reinstalling ")) +
              label(row.id) +
              "…"
            : row.route === "APT"
              ? tr("Configurando Linux · ", "Configuring Linux · ") +
                label(row.id) +
                "…"
              : tr("Instalando ", "Installing ") + label(row.id) + "…",
      );
    }
    setPlan((old) =>
      old
        ? { ...old, rows: old.rows.map((r) => (r.id === row.id ? row : r)) }
        : null,
    );
  }
  useEffect(() => {
    if (!started.current) {
      started.current = true;
      void act(false);
    }
  }, []);
  function endSession() {
    if (core) void core.invoke("end_apt", {jobId}).catch(() => {});
  }
  useEffect(() => () => endSession(), [jobId]);
  function reasonText(reason = "") {
    const match = /^(hr_(?:storage|create|grant|login|verify)):((?:ORA|SP2|PLS)-[0-9]{3,5})$/.exec(reason);
    return match ? reasons[match[1]] + " (" + match[2] + ")" : reasons[reason];
  }

  function editorIssue(error: unknown) {
    const key = "editor_" + String(error);
    return reasons[key]
      ? key
      : ["timeout", "changed", "version", "publish"].includes(String(error)) &&
          reasons[String(error)]
        ? String(error)
        : "editor";
  }
  async function act(approve: boolean, forceRefresh = false) {
    if (!core || busy) return;
    let awaitingReview = false;
    setBusy(true);
    setStatus("");
    // Each native invocation ends its Tauri channel. Never reuse a review channel for execution.
    const invokeProgress = async <T,>(cmd: string, args: object) => {
      const progress = new core.Channel();
      progress.onmessage = change;
      try {
        return await core.invoke<T>(cmd, {...args,progress});
      } finally {
        progress.onmessage = () => {};
        setApt(null);
      }
    };
    const common = { oracleLite, jobId, ids, excluded, profile, remove, action, shortcuts, terminalLinks };
    let current = plan,
      editorOffer = offer;
    try {
      if (!approve) {
        approvePhase.current = false;
        setDone(false);

        setPlan(null);
        setOffer(null);
        setStage(0);
        setPhase(
          remove
            ? tr(
                "Verificando origem e dependências…",
                "Checking ownership and dependencies…",
              )
            : tr("Verificando o sistema…", "Checking system…"),
        );
        if(!remove){
          const clock=await core.invoke<string>("clock_check",{}).catch(()=>"unknown");
          if(stop.current)return;
          if(["skew","unsynced"].includes(clock) && !window.confirm((clock==="skew"?tr("Há uma diferença de mais de cinco minutos entre o relógio local e os servidores.","Local time differs from servers by over five minutes."):tr("O Linux informa que o relógio não está sincronizado.","Linux reports an unsynchronized clock."))+" "+new Date().toLocaleString()+" · "+tr("Confira a data e a hora para evitar falhas no APT. Continuar mesmo assim?","Check date and time to avoid APT failures. Continue anyway?"))){
            setPhase(tr("Instalação pausada antes de alterar o sistema","Paused before system changes"));
            setStatus(tr("Ajuste a data e a hora e tente novamente.","Correct date and time and retry."));return
          }
        }
        // Consent is obtained before APT preparation, for the exact selection.
        // Database migrations and removals still require review of their actual plan.
        const simpleUpdate = action === "update" && !remove &&
          !ids.some(id => ["Oracle AI Database Free", "Oracle HR"].includes(id));
        if (simpleUpdate && !window.confirm(tr(
          "Atualizar as ferramentas abaixo? O Linux poderá atualizar índices e dependências, iniciar serviços e solicitar autenticação.",
          "Update these tools? Linux may refresh indexes, update dependencies, start services and request authentication."
        ) + "\n\n" + ids.map(label).join(", "))) {
          setPhase(tr("Atualização cancelada", "Update canceled"));
          setDone(true);
          return;
        }
        // The user already reviewed the selection in the installation plan.
        // Only the additional OpenClaw permissions need explicit consent here.
        if (!remove && !maintenance && ids.includes("bridge") && ids.includes("gateway") &&
            !window.confirm(tr(
              "Autorizar o OpenClaw e o plugin oficial Codex a usar ferramentas e processos locais com suas permissões, habilitar skills e iniciar o Gateway e o Control Room a cada login do Linux?",
              "Allow OpenClaw and the official Codex plugin to use local tools and processes with your permissions, enable skills and start Gateway and Control Room at each Linux login?"
            ))) {
          setPhase(tr("Instalação cancelada","Installation canceled"));
          setDone(true);
          return;
        }
        const request = {
          ...common,
          revision: null,
          editor: false,
          oracle: false,
        };
        const review = (afterRefresh = false) =>
          invokeProgress<Plan>("batch", { ...request, afterRefresh });
        let p = forceRefresh ? null : await review();
        if (stop.current) return;
        if (!p || p.prepareLinux) {
          setPhase(
            tr(
              "Atualizando o índice APT automaticamente…",
              "Refreshing APT package lists automatically…",
            ),
          );
          setStage(1);
          try {
            setApt({phase:"index",task:"authorize",route:"APT",id:"",state:"running"});
            const response = await invokeProgress<true | { warning: string }>(
              "refresh_apt",
              {jobId,ids,action},
            );
            if (response !== true) throw response.warning ?? "apt_index";
          } catch (error) {
            setPhase(
              tr(
                "O Linux não conseguiu atualizar o índice APT",
                "APT refresh failed",
              ),
            );
            setStatus(
              reasons[String(error)] ??
                tr(
                  "Confira a autorização e a rede e tente novamente.",
                  "Check permissions and networking and retry.",
                ),
            );
            return;
          }
          if (stop.current) return;
          setPhase(
            tr(
              "Conferindo as versões disponíveis…",
              "Checking available versions…",
            ),
          );
          p = await review(true);
          p.afterRefresh = true;
          if (stop.current) return;
          if (p.prepareLinux) throw "changed";
        }
        if (!Array.isArray(p.rows) || !p.revision) throw "changed";
        p = {...p, changes: p.changes ?? [], packages: p.packages ?? []};
        setPlan(p);
        current = p;
        editorOffer = null;
        if (!maintenance && !remove && ids.includes("code")) {
          setPhase(tr("Verificando o VS Code…", "Checking VS Code…"));
          try {
            const o = await core.invoke<Offer>("editor", {
              profile,
              revision: null,
              progress: new core.Channel(),
            });
            if (!/^[a-f0-9]{64}$/.test(o.revision)) throw Error();
            editorOffer = o;
            setOffer(o);
            if (o.existing)
              p.rows = p.rows.map((r) =>
                r.id === "code" ? { ...r, state: "present" } : r,
              );
          } catch (e) {
            p.rows = p.rows.map((r) =>
              r.id === "code"
                ? { ...r, state: "blocked", reason: editorIssue(e) }
                : r,
            );
          }
        }
        setPlan({ ...p });
        setStage(2);
        const pending = (ids.length === 1 && editorOffer?.existing) || p.rows.some((r) => r.state === "pending" || r.release);
        // Exact reviewed plan is still checked again by the executor.
        if (p.warning || p.live || (maintenance && !simpleUpdate) || remove || !pending || (needsOracle(p.rows) && !ids.some(id => ["Oracle AI Database Free", "Oracle HR"].includes(id)))) {
          setPhase(
            pending
              ? tr("Revise antes de autorizar", "Review before approving")
              : p.rows.length && p.rows.every((r) => r.state === "present")
                ? tr("Tudo já está instalado", "Already installed")
                : tr("Nenhuma ação disponível", "No action available"),
          );
          if (remove && !p.rows.length)
            setStatus(
              tr(
                "Nenhum item registrado para este perfil. Instalações anteriores estão protegidas.",
                "No items recorded for this profile. Older installs are protected.",
              ),
            );
          awaitingReview = pending && !!p.afterRefresh;
          if (!pending) setDone(true);
          return;
        }
      }
      if (stop.current || !current)
        return;
      approvePhase.current = true;
      setStage(3);
      let editorReason =
        current.rows.find((r) => r.id === "code")?.reason ?? "editor";
      let editor = !!editorOffer?.existing && ids.length > 1;
      if (editorOffer && !remove && !editor) {
        const o = editorOffer;
        change({ id: "code", route: "VS Code", state: "running" });
        setPhase(
          o.existing
            ? tr(
                "Verificando o VS Code existente…",
                "Checking existing VS Code…",
              )
            : tr("Instalando VS Code…", "Installing VS Code…"),
        );
        const channel = new core.Channel();
        channel.onmessage = (msg) => {
          change({
            id: "code",
            route: "VS Code",
            state: "running",
            task: msg.total ? "download" : "verify",
            total: msg.total,
            received: msg.received,
          });
          if (!msg.total)
            setPhase(
              tr("Testando gravação no VS Code…", "Testing VS Code file save…"),
            );
        };
        try {
          const r = await core.invoke<{
            installed: boolean;
            verified: boolean;
            error?: string;
          }>("editor", { profile, revision: o.revision, progress: channel });
          editor = r.installed === true && r.verified === true && !r.error;
          if (!editor)
            editorReason = r.installed ? "editor_open" : editorIssue(r.error);
        } catch (e) {
          editorReason = editorIssue(e);
          editor = false;
        }
        change({
          id: "code",
          route: "VS Code",
          state: editor ? (o.existing ? "present" : "done") : "failed",
        });
      }
      setPhase(
        remove
          ? tr("Conferindo plano de remoção…", "Rechecking removal plan…")
          : tr("Revalidando o plano e as versões…", "Rechecking plan and versions…"),
      );
      if (stop.current) return;
      executingJob = jobId;
      const result = await invokeProgress<{
        rows: Row[];
        folder?: string;
        shortcutsCreated?: number;
        shortcutErrors?: string[];
      }>("batch", {
        ...common,
        afterRefresh: current.afterRefresh ?? false,
        revision: current.revision,
        editor,
        oracle: needsOracle(current.rows),
      });
      setDone(true);
      if (!maintenance && !remove && !editor)
        result.rows = result.rows.map((r) =>
          r.id === "code" && r.state === "blocked"
            ? { ...r, reason: editorReason }
            : r,
        );
      if (editorOffer?.existing && editor)
        result.rows = result.rows.map((r) =>
          r.id === "code" ? { ...r, state: "present", check:"verified" } : r,
        );
      setPlan({ ...current, rows: result.rows });
      const ok = result.rows.filter((r) =>
        [
          "done",
          "present",
          "archived",
          "locked",
          "removed",
          "restored",
        ].includes(r.state),
      ).length;
      const complete =
        !result.rows.some(r=>r.check && !["verified","ready","configured","installed"].includes(r.check)) &&
        ok === result.rows.length &&
        ok > 0 &&
        (remove || result.rows.length === ids.length);
      const title = result.rows.some((r) => r.state === "restored")
        ? tr("Banco original restaurado", "Original database restored")
        : remove
          ? tr("Desinstalação concluída", "Uninstall complete")
          : maintenance
            ? action === "update"
              ? tr("Atualização concluída", "Update complete")
              : tr("Reinstalação concluída", "Reinstallation complete")
            : profile === "education"
              ? tr(
                  "Ambiente de estudos instalado com sucesso",
                  "Study environment installed successfully",
                )
              : editorOffer?.existing && ids.length === 1
                ? tr(
                    "VS Code verificado sem reinstalar",
                    "VS Code verified without reinstalling",
                  )
                : tr("Instalação concluída", "Installation complete");
      let summary =
        (complete ? title : tr("Itens concluídos", "Completed items")) +
        " · " +
        ok +
        "/" +
        result.rows.length +
        (result.folder ? " · ~/" + result.folder : "") +
        (result.shortcutsCreated
          ? " · " +
            tr("Atalhos criados", "Shortcuts created") +
            " " +
            result.shortcutsCreated
          : "") +
        (result.shortcutErrors?.length
          ? " · " +
            tr("Confira os atalhos de ", "Check shortcuts for ") +
            result.shortcutErrors.join(", ")
          : "");
      if (remove) {
        const count = (state: string) => result.rows.filter(r => r.state === state).length;
        const failures = result.rows.length - ok - count("kept");
        const parts = [
          [tr("Removidas", "Removed"), count("removed")],
          [tr("Arquivadas", "Archived"), count("archived")],
          [tr("Contas desativadas", "Accounts disabled"), count("locked")],
          [tr("Preservadas", "Retained"), count("kept")],
          [tr("Falhas ou interrupções", "Failed or stopped"), failures],
        ];
        summary = parts.filter(([,n]) => n).map(([name,n]) => name + " " + n).join(" · ");
        setPhase(failures
          ? tr("Desinstalações encerradas com pendências. Clique em Fechar.", "Uninstall finished with issues. Click Close.")
          : tr("As desinstalações terminaram. Clique em Fechar.", "Uninstall finished. Click Close."));
      } else {
        setPhase(result.rows.some(r=>r.needsLogin) ? tr("Serviços configurados. Confira o provedor e o perfil de IA.","Services configured. Check your provider and AI profile.") : complete ? title : tr("Operação finalizada. Confira as pendências e os itens preservados.", "Finished. Review pending or retained items"));
      }
      if(result.rows.some(r=>r.needsLogin)) summary=tr("Componentes instalados · perfil de IA pendente","Components installed · AI profile pending");
      setStatus(summary);
      if (!stop.current) {
        finish(summary);
        if (!approve) refresh();
      }
    } catch (e) {
      setPhase(tr("Operação interrompida", "Operation interrupted"));
      setStatus(
        e === "platform"
          ? tr(
              "Use Mint 22.3 Cinnamon ou Ubuntu 24.04 GNOME x86-64.",
              "Use Mint 22.3 Cinnamon or Ubuntu 24.04 GNOME x86-64.",
            )
          : e === "changed"
            ? tr(
                "O plano mudou. Verifique novamente.",
                "Plan changed. Check again.",
              )
            : tr(
                "Confira o histórico e as permissões antes de repetir.",
                "Check history and permissions before retrying.",
              ),
      );
      setPlan(null);
    } finally {
      if (!awaitingReview) endSession();
      setBusy(false);
      executingJob = "";
      if (approve) refresh();
    }
  }
  return (
    <section className="batch">
      <div className="batch-scroll">
      {plan?.warning && (
        <p role="alert" className="apt-warning">
          {reasons[plan.warning] ?? reasons.apt_index}{" "}
          {tr(
            "O plano usa os índices locais disponíveis. Alguns pacotes podem estar desatualizados ou indisponíveis.",
            "Using available local indexes. Packages may be outdated or unavailable.",
          )}
        </p>
      )}
      {plan?.live && (
        <strong role="alert">
          {tr(
            "Sessão Live. As alterações podem desaparecer ao reiniciar.",
            "Live session. Changes may disappear on restart.",
          )}
        </strong>
      )}
      <div className="batch-head" aria-live="polite">
        <strong>{phase}</strong>
        <b>
          {done ? tr("Processados", "Processed") + " · " : ""}
          {processed} / {total}
        </b>
      </div>
      <progress
        aria-label={tr("Progresso geral", "Overall progress")}
        value={done ? total + 3 : stage + processed}
        max={total + 3}
      />
      {apt && (
        <div className="apt-live">
          <strong>{apt.phase === "index" ? tr("Índices APT", "APT indexes") :
            tr("Lote APT", "APT batch") + (packageOwner ? " · " + label(packageOwner.id) : "")}</strong>
          <ToolProgress row={apt} tr={tr} />
        </div>
      )}
      {!plan && (
        <div className="batch-rows">
          {ids.map((id) => (
            <div key={id} className="batch-row" data-phase="checking">
              <Package />
              <strong>{label(id)}</strong>
              <small style={{ gridColumn: "3" }}>
                {busy
                  ? tr("Em verificação", "Checking")
                  : tr("Aguardando", "Waiting")}
              </small>
            </div>
          ))}
        </div>
      )}
      {plan && (
        <>
          {remove && !done && rows.length > 0 && (
            <div className="remove-note">
              {rows.some((r) => r.release) &&
                tr(
                  "Itens preservados serão apenas desvinculados deste perfil. ",
                  "Retained items will only be unlinked from this profile. ",
                )}
              {rows.some((r) => r.archive) &&
                tr(
                  "Os arquivos serão movidos para ~/.local/share/ai-devstation/preservados.",
                  "Files move to ~/.local/share/ai-devstation/preservados.",
                )}
              {rows.some((r) => r.route === "Oracle") &&
                tr(
                  " O contêiner selecionado será removido. HR será bloqueado se selecionado. O volume de dados será preservado.",
                  " The selected container will be removed. Selected HR accounts will be locked. The data volume is retained.",
                )}
              {profile === "single" && rows.some(r => r.state === "pending" && (r.owners?.length ?? 0) > 1) &&
                tr(" Uma ferramenta selecionada pertence a mais de um perfil. A desinstalação individual a desvinculará de todos eles.", " A selected tool belongs to multiple profiles. Individual removal will unlink it from all of them.")}
              {rows.some((r) => r.external && r.state === "pending") &&
                tr(
                  " A seleção inclui software instalado fora do perfil. Confira a origem e o destino.",
                  " Includes software installed outside the profile. Check its origin and location.",
                )}
              {rows.some((r) => r.route === "APT" && r.state === "pending") && (
                <strong>
                  {tr(
                    "Pacotes do sistema serão removidos para todos os usuários.",
                    "System packages will be removed for all users.",
                  )}
                </strong>
              )}
            </div>
          )}
          {compactResult && (
            <button type="button" className="tool-toggle" aria-expanded={showTools}
              aria-controls="processed-tools" onClick={()=>setShowTools(v=>!v)}>
              {showTools ? tr("Ocultar ferramentas","Hide tools") : tr("Ver ferramentas","Show tools")} ({rows.length})
            </button>
          )}
          <div className="batch-rows" id="processed-tools" hidden={compactResult && !showTools}>
            {rows.map(row => {
              const r = batchRows.includes(row)
                ? {...row, state: row === packageOwner ? "running" : "batch"}
                : row;
              return (
              <div className="batch-row" key={r.id} data-phase={r.state}>
                {r.state === "running" ? (
                  <LoaderCircle className="spin" />
                ) : ["failed", "blocked", "kept", "remove_failed"].includes(
                    r.state,
                  ) ? (
                  <AlertCircle />
                ) : [
                    "present",
                    "done",
                    "removed",
                    "archived",
                    "locked",
                  ].includes(r.state) ? (
                  <CheckCircle2 />
                ) : (
                  <Package />
                )}
                <div>
                  <strong>{label(r.id)}</strong>
                  {r.modified && <small>{tr("Arquivos alterados desde a instalação. O arquivo de preservação inclui essas mudanças.", "Files changed since installation. The archive includes these changes.")}</small>}
                  {!!r.affected?.length && <small role="alert">{tr("A remoção pode afetar ", "Removal may affect ")}{r.affected.map(label).join(", ")}</small>}
                  {r.check && !["ready","installed","configured","verified"].includes(r.check) && <small role="alert">{tr("Confira o funcionamento","Check functionality")} · {r.check==="pending"?tr("Aguardando validação","Awaiting validation"):r.check==="profile"?tr("Feche o SQL Developer e abra pelo atalho.","Close SQL Developer and use its shortcut."):r.check==="login"?tr("Verifique a senha da conta hr.","Check the hr password."):r.check}</small>}
                  <small>
                    {r.route}{" "}
                    {!remove && action==="install" && (r.state==="present"?tr(" · Preservar"," · Keep"):r.state==="pending"?(r.id==="Oracle HR"?tr(" · Configurar e testar"," · Configure and test"):r.id==="Oracle AI Database Free"?tr(" · Iniciar ou instalar"," · Start or install"):tr(" · Instalar"," · Install")):"")}
                    {remove && r.state === "pending"
                      ? r.external
                        ? tr(" · Externa", " · External")
                        : tr(" · DevStation", " · DevStation")
                      : ""}
                    {remove &&
                    r.state === "pending" &&
                    (r.archive || r.id === "Oracle HR")
                      ? r.id === "Oracle HR"
                        ? tr(" · Desativar", " · Disable")
                        : tr(" · Arquivar", " · Archive")
                      : ""}
                    {r.target ? " · " + r.target : ""}
                    {r.id === "code" && offer
                      ? " · " +
                        offer.version +
                        " · " +
                        (offer.existing
                          ? ids.length > 1
                            ? tr("Preservar", "Keep")
                            : tr("Testar", "Check")
                          : Math.ceil(offer.size / 1048576) + " MiB")
                      : ""}
                  </small>
                  {!apt && r.state === "running" && <ToolProgress row={r} tr={tr} />}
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
                  <b>{r.check==="ready"?tr("Pronta","Ready"):r.check==="installed"?tr("Instalada · teste manual","Installed · test manually"):r.check==="configured"?tr("Configurada","Configured"):r.check==="verified"?tr("Verificada","Verified"):r.check?tr("Verificação pendente","Check pending"):labels[r.state]}</b>
                )}
                {(["blocked", "failed", "kept", "remove_failed"].includes(
                  r.state,
                ) ||
                  (r.reason &&
                    ["manual_source", "repo_access"].includes(r.reason) &&
                    r.state !== "done")) && (
                  <small>
                    {r.blockedBy?.length
                      ? (remove ? tr("Em uso por ", "Used by ") : tr("Depende de ", "Requires ")) +
                        r.blockedBy.map(label).join(", ")
                      : (reasonText(r.reason) ??
                        (r.route === "APT"
                          ? tr(
                              "Confira o índice APT, conflitos e o agente de autorização.",
                              "Check APT index, conflicts and authentication agent.",
                            )
                          : tr(
                              "Confira a origem, os requisitos e a conexão.",
                              "Check source, requirements and connectivity.",
                            )))}
                  </small>
                )}
              </div>
              );
            })}
          </div>
          {!remove &&
            !busy &&
            rows.some((r) => r.reason?.startsWith("apt_")) && (
              <button className="link" onClick={() => act(false, true)}>
                {tr(
                  "Tentar novamente com os pacotes do Linux",
                  "Refresh APT index and retry",
                )}
              </button>
            )}
          {!!plan.updates?.length && !busy && !done && (
            <div className="remove-note">
              <strong>
                {tr(
                  "Atualizações necessárias para instalar",
                  "Required dependency upgrades",
                )}{" "}
                · {plan.updates.length}
              </strong>
              <div className="apt-updates">
                {plan.updates.map((v) => (
                  <div key={v}>{v}</div>
                ))}
              </div>
            </div>
          )}
          {plan.changes.length > 0 && !busy && !done && (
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
          {plan.packages.length > 0 && !busy && !done && (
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
                "Bibliotecas em uma pasta ~/DevStation-Projeto-… por ferramenta. Scripts npm de projeto desativados.",
                "Libraries go into a new ~/DevStation-Projeto-… folder per tool. Project npm scripts disabled.",
              )}
            </p>
          )}
          {!remove && rows.some((r) => r.route === "Flatpak") && (
            <p>
              {tr(
                "Flatpak do usuário · adiciona Flathub se necessário. Algumas versões são mantidas pela comunidade.",
                "User Flatpak · adds Flathub if needed. Some apps are community maintained.",
              )}
            </p>
          )}
          {!done && !remove && rows.some((r) => r.route === "GitHub") && (
            <p>
              {tr(
                "GitHub · copia os repositórios em ~/Projetos.",
                "GitHub · clones repositories to ~/Projetos.",
              )}
            </p>
          )}
          {!done && !remove &&
            rows.some(
              (r) => r.route === "npm-user" || r.route === "Node.js",
            ) && (
              <p>
                {tr(
                  "Node LTS e pacotes de usuário em ~/.local. Pacotes globais npm podem executar scripts. Confira ~/.local/bin no PATH.",
                  "User Node LTS and packages in ~/.local. Global npm packages may execute scripts. Check ~/.local/bin on PATH.",
                )}
              </p>
            )}
          {oracle && !busy && !done && (
            <p className="oracle-opt" role="note">
              {maintenance
                ? rows.some((r) => r.recover)
                  ? tr(
                      "Autorizo restaurar o banco anterior à migração interrompida.",
                      "Restore the original database after interruption.",
                    )
                  : tr(
                      "Feche as conexões SQL. Autorizo baixar a imagem, parar o banco e migrar somente HR. O original ficará guardado no Podman. Reserve mais 16 GiB após o download.",
                      "Close SQL connections. Download the image, stop the database and migrate HR only. Keep the original in Podman. Allow 16 GiB after download.",
                    )
                : rows.some(
                      (r) =>
                        r.id === "Oracle AI Database Free" &&
                        r.state === "present",
                    )
                  ? tr(
                      "Autorizo configurar o HR local para estudos com usuário e senha hr. Credenciais em ~/.local/share/ai-devstation/oracle-hr.txt.",
                      "Allow local study setup with username and password hr. Credentials in ~/.local/share/ai-devstation/oracle-hr.txt.",
                    )
                  : tr(
                      "Autorizo baixar Oracle Free da Oracle e iniciar um contêiner local persistente em 127.0.0.1:1521. Reserve 15 GiB. Se criar HR, a senha será hr e ficará em ~/.local/share/ai-devstation/oracle-hr.txt, restrita ao meu usuário.",
                      "Allow Oracle Free download and a persistent local container on 127.0.0.1:1521. Reserve 15 GiB. The local lab password hr is stored in ~/.local/share/ai-devstation/oracle-hr.txt.",
                    )}
            </p>
          )}
        </>
      )}
      {busy && <p className="batch-wait">
        <strong>{tr("Tempo decorrido", "Elapsed time")} · {Math.floor(seconds/60)}:{String(seconds%60).padStart(2,"0")}</strong><br/>
        {apt?.phase === "index" ? tr("A autorização vale para a atualização dos índices e a aplicação dos pacotes desta seleção.", "Authorization covers the index refresh and packages in this selection.") :
         apt?.phase === "apt" ? tr("A porcentagem indica a etapa do lote. Cada ferramenta será conferida ao final. Aguarde a conclusão.", "The percentage tracks the current batch stage. Each tool will be checked afterwards. Wait for completion.") :
         remove && plan ? tr("O sistema pode levar alguns minutos para encerrar serviços e remover pacotes. Aguarde a conclusão.", "Stopping services and removing packages may take several minutes. Please wait.") :
         remove && !plan ? tr("Conferindo quais itens podem ser removidos. Nada será removido antes da sua confirmação.", "Checking what can be removed. Nothing will be removed before confirmation.") :
        tr("O Linux pode levar alguns minutos para preparar dependências e configurar serviços entre ferramentas. Aguarde e confira se há um pedido de senha.", "Linux may need several minutes to prepare dependencies and configure services between tools. Please wait and check for authentication prompts.")}
      </p>}
      {done && !remove && profile==="education" &&
        rows.some(r=>r.id==="gh" && (r.state==="done" || r.state==="present")) &&
        !rows.some(r=>typeof r.needsLogin==="boolean" && r.state==="done") &&
        <GitHubAccess tr={tr} disabled={busy}/>}
      {done && !remove && rows.some(r=>typeof r.needsLogin==="boolean" && r.state==="done") && <Workspace compact tr={tr} onConnected={()=>{
        const msg=tr("Perfil de IA configurado no OpenClaw.","AI profile configured in OpenClaw.");
        setPhase(msg); setStatus(msg); finish(msg);
      }}/>}
      </div>
      <div className="batch-action">
        <span role="status">{status}</span>
        {!busy && <button className={done && remove ? "primary" : undefined} onClick={close}>{!done && remove ? tr("Cancelar","Cancel") : tr("Fechar","Close")}</button>}
        {!busy && !(remove && done && rows.some(r => r.state !== "kept") && !rows.some(r => r.state === "remove_failed" || r.state === "stopped")) && (
          <button
            className="primary"
            onClick={() => act(!!plan && !done && actionable)}
          >
            {plan && !done && actionable
              ? remove
                ? rows.some((r) => r.state === "pending")
                  ? tr("Confirmar desinstalação", "Confirm uninstall")
                  : tr("Desvincular perfil", "Unlink profile")
                : maintenance
                  ? action === "update"
                    ? tr("Confirmar atualização", "Confirm update")
                    : tr("Confirmar reinstalação", "Confirm reinstall")
                  : tr("Autorizar instalação", "Approve installation")
              : plan
                ? tr("Reavaliar seleção", "Review again")
                : tr("Tentar novamente", "Try again")}
          </button>
        )}
      </div>
    </section>
  );
}
