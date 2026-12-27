import {GitHubAccount} from "./github";
import {CloudBackup} from "./cloud-backup";
import { useEffect, useRef, useState } from "react";

type Translate = (pt:string,en:string)=>string;
type Service = "cli"|"gateway"|"adaptive"|"skills"|"bridge"|"room"|"account";
type HistorySummary = Record<"main"|"executor"|"reviewer"|"other"|"linked"|"archived"|"stores",number> & {partial:boolean;alternate:boolean;legacy:boolean};
type Snapshot = Record<Service,boolean> & {equilibrium?:boolean};
const api=(window as Window & {__TAURI__?:{core:{invoke:(name:string,args:object)=>Promise<unknown>}}}).__TAURI__?.core;

export function workspaceErrors(tr:Translate):Record<string,string> {
  return {
    backup_busy: tr("Há trabalho em andamento. Aguarde o término e tente novamente.","Work is active. Wait for it to finish and retry."),
    backup_layout: tr("A cópia é incompatível com o usuário, diretório, versão ou armazenamento atual.","Incompatible user, directory, version or storage layout."),
    backup_space: tr("Espaço insuficiente para concluir com segurança.","Insufficient disk space to continue safely."),
    backup_private: tr("Use uma pasta DevStation-Backups privada, exclusiva do usuário.","Use a private, owner-only DevStation-Backups folder."),
    backup_failed: tr("Operação interrompida. Confira o arquivo, as permissões e a instalação do OpenClaw.","Operation stopped. Check the archive, permissions and OpenClaw installation."),
    backup_reverted: tr("A validação falhou. O estado anterior foi reativado.","Validation failed. Previous state reactivated."),
    backup_recovery: tr("Recuperação incompleta. Preserve ~/.openclaw e DevStation-Backups. Confira os serviços antes de prosseguir.","Recovery incomplete. Preserve ~/.openclaw and DevStation-Backups. Check services before continuing."),
    workspace_existing: tr("Configuração ou serviço existente preservado. Confira o OpenClaw antes de reparar.","Existing setup preserved. Review OpenClaw before repair."),
    workspace_source: tr("Os projetos diferem das versões verificadas. Seus arquivos foram preservados.","The projects differ from the verified versions. Your files were preserved."),
    workspace_python: tr("Confira Python 3.12+, venv e o acesso ao PyPI.","Check Python 3.12+, venv and PyPI access."),
    workspace_service: tr("Confira o serviço systemd da sua sessão Linux.","Check your Linux user systemd session."),
    workspace_cli: tr("Instale Node.js e OpenClaw pelo perfil completo.","Install Node.js and OpenClaw with the full profile."),
    workspace_gateway: tr("Gateway sem resposta. Confira a porta 18789 e tente reparar.","Gateway unavailable. Check port 18789 and try repair."),
    workspace_codex: tr("O plugin oficial Codex não foi instalado. Confira a conexão e use Reparar.","Codex plugin installation failed. Check your connection and use Repair."),
    workspace_model: tr("Login detectado. Aguardando GPT-6.3 Astra para main e executor. Use Verificar para conferir novamente.","Sign-in detected. Waiting for GPT-6.3 Astra for both agents. Use Check to retry."),
    workspace_config: tr("O OpenClaw recusou a configuração local.","OpenClaw rejected the local configuration."),
    workspace_bridge: tr("Bridge indisponível ou sem autenticação confirmada no Gateway.","Bridge unavailable or Gateway authentication not confirmed."),
    workspace_room: tr("Control Room sem resposta. Confira a porta 8787.","Control Room unavailable. Check port 8787."),
    workspace_terminal: tr("Não foi possível abrir o assistente de login.","Could not open the sign-in assistant."),
    workspace_missing: tr("Instale o perfil completo para configurar os serviços.","Install the full profile to set up services."),
  };
}

export function Workspace({tr,compact=false,onConnected}:{tr:Translate;compact?:boolean;onConnected?:()=>void}) {
  const [state,setState]=useState<Snapshot>();
  const [error,setError]=useState("");
  const [history,setHistory]=useState<HistorySummary>();
  const [providers,setProviders]=useState<{provider:string;status:string}[]>();
  const [models,setModels]=useState<{key:string;available:boolean}[]>([]);
  const [busy,setBusy]=useState(false);
  const [waiting,setWaiting]=useState(false);
  const lock=useRef(false);
  const revision=useRef(0);
  const labels:Record<Service,string>={cli:"OpenClaw",gateway:"Gateway",adaptive:"Orchestrator",skills:"Skills",bridge:"Bridge",room:"Control Room",account:tr("Conta de IA","AI account")};
  async function act(action:string) {
    if (!api || lock.current) return;
    if(action==="repair" && !window.confirm(tr("Atualizar as skills gerenciadas, reparar a integração local e iniciar os dois serviços na sessão do Linux?","Update managed skills, repair local integration and start both user services?"))) return;
    setHistory(undefined);
    const request=++revision.current;
    lock.current=true;
    setBusy(true);
    setError("");
    try {
      const result=await api.invoke("workspace",{action});
      if(request!==revision.current)return;
      if(action==="providers"){
        if(!result || typeof result!=="object" || !("providers" in result) || !Array.isArray(result.providers)) throw Error();
        setProviders(result.providers as {provider:string;status:string}[]);
        setModels("models" in result && Array.isArray(result.models)?result.models as {key:string;available:boolean}[]:[]);
        return;
      }
      if(action.startsWith("provider-login:")){
        setError(tr("Assistente aberto. Conclua a autenticação e consulte os provedores novamente.","Assistant opened. Complete sign-in and check providers again."));
        return;
      }
      if(action==="history"){
        if(!result || typeof result!=="object" || !("stores" in result)) throw Error();
        setHistory(result as HistorySummary);
        return;
      }
      if(action==="login") setWaiting(true);
      if(result && typeof result==="object" && "gateway" in result){
        const next=result as Snapshot;
        setState(next);
        if(next.account) {
          setWaiting(false);
          if(compact) window.dispatchEvent(new CustomEvent("workspace-connected",{detail:next}));
          if(next.gateway && next.bridge && next.room && next.adaptive && next.skills) onConnected?.();
          else setError(tr("Conta conectada. Verifique os serviços pendentes.","Account connected. Check pending services."));
        }
      }
    } catch(e) {
      if(request!==revision.current)return;
      setError(workspaceErrors(tr)[String(e)]??tr("Verificação indisponível. Tente novamente.","Check unavailable. Retry."));
    } finally {lock.current=false;setBusy(false);}
  }
  useEffect(()=>{
    if(compact)return;
    const sync=(event:Event)=>{
      ++revision.current;
      setState((event as CustomEvent<Snapshot>).detail);
      setWaiting(false);
      setError("");
    };
    window.addEventListener("workspace-connected",sync);
    void act("status");
    return ()=>window.removeEventListener("workspace-connected",sync);
  },[compact]);
  useEffect(()=>{
    if(!waiting)return;
    const timer=setInterval(()=>void act("status"),12000);
    const limit=setTimeout(()=>setWaiting(false),600000);
    return ()=>{clearInterval(timer);clearTimeout(limit)};
  },[waiting]);
  const button=(action:string,text:string)=><button disabled={busy} className={action==="login"||action==="open"?"primary":"link"} onClick={()=>void act(action)}>{text}</button>;
  return <section className="ds-workspace" aria-label="OpenClaw Workspace">
    {!compact && <strong>OpenClaw Workspace</strong>}
    {state?.equilibrium && <div>{tr("Perfil Equilíbrio · GPT-6.3 Astra · Orquestrador Médio · até 3 executores em Baixo","Equilíbrio · GPT-6.3 Astra · Medium coordinator · up to 3 Low workers")}</div>}
    {!compact && state && <div className="ds-services">{(Object.keys(labels) as Service[]).map(k=>
      <span key={k} data-ready={state[k]}>{state[k]?"✓ ":"○ "}{labels[k]} · {state[k]?tr("OK","OK"):tr("Pendente","Pending")}</span>)}</div>}
    <div role="status">{error || (waiting ? tr("Conclua o login no assistente oficial. A conta será verificada automaticamente.","Finish signing in through the official assistant. The account will be checked automatically.") : busy?tr("Verificando o ambiente…","Checking environment…"):state?.account ? tr("Conta configurada.","Account configured.") : (compact||state?.gateway)?tr("Conecte sua conta para usar os modelos ou faça isso depois na Visão geral.","Connect your account to use models or do it later in Overview."):"")}</div>
    <div className="ds-workspace-actions">
      <GitHubAccount tr={tr} disabled={busy||waiting}/>
      {!state?.account && !waiting && (compact||state?.gateway) && button("login",tr("Conectar com ChatGPT","Connect with ChatGPT"))}
      {waiting && <button className="link" onClick={()=>setWaiting(false)}>{tr("Verificar depois","Check later")}</button>}
      {(!compact||state?.account) && <>
        {state?.room && state.gateway && button("open",tr("Abrir ambiente","Open workspace"))}
        {state?.room && button("room",tr("Abrir Control Room","Open Control Room"))}
        {!compact && state && <LocalBackups tr={tr} disabled={busy||waiting}/>}
        {!compact && state && <CloudBackup tr={tr} disabled={busy||waiting}/>}
        {!compact && state && button("history",tr("Consultar sessões","Check sessions"))}
        {!compact && state && button("providers",tr("Consultar provedores","Check providers"))}
        {button("status",tr("Verificar","Check"))}
        {state && button("restart",tr("Reiniciar serviços","Restart services"))}
        {state && button("repair",tr("Reparar","Repair"))}
      </>}
    </div>
    {providers && <div role="status"><strong>{tr("Provedores informados pelo OpenClaw","Providers reported by OpenClaw")}</strong>
      {providers.length ? providers.map((p,i)=><div key={i}>{p.provider} · {({ok:tr("OAuth válido segundo OpenClaw","OAuth valid according to OpenClaw"),static:tr("Credencial informada","Credential reported"),configured:tr("Credencial configurada","Credential configured"),expired:tr("Expirada","Expired"),expiring:tr("Próxima do vencimento","Expiring"),missing:tr("Ausente","Missing"),unknown:tr("Estado desconhecido","Unknown state")} as Record<string,string>)[p.status]||tr("Estado desconhecido","Unknown state")}</div>) : <div>{tr("Nenhum provedor informado.","No provider reported.")}</div>}
      <p>{tr("Credencial configurada não confirma validade. Assinatura, uso de API e cobrança devem ser conferidos no provedor.","Configured credentials do not confirm validity. Check subscription, API use and billing with the provider.")}</p>
      <p>{tr("O catálogo é informado pela instalação e pode estar desatualizado. A listagem não comprova inferência.","The catalog is reported by the installation and may be stale. Listing does not prove inference.")}</p>
      <details><summary>{tr("Modelos listados","Listed models")} ({models.length})</summary>{models.map((m,i)=><div key={i}>{m.key} · {m.available?tr("indicado como disponível","reported available"):tr("disponibilidade não confirmada","availability unconfirmed")}</div>)}</details>
      <p>{tr("Conecte ou reautentique no assistente oficial. O método disponível depende do provedor e da instalação.","Connect or reauthenticate using the official assistant. Available methods depend on the provider and installation.")}</p>
      {[["openai","OpenAI"],["anthropic","Anthropic"],["google","Google"],["moonshot","Moonshot"],["minimax","MiniMax"]].map(([id,name])=><button key={id} disabled={busy} onClick={()=>{if(window.confirm(tr("Abrir o assistente de autenticação para ","Open the authentication assistant for ")+name+"?"))void act("provider-login:"+id)}}>{name}</button>)}
    </div>}
    {history && <div role="status">
      <strong>{tr("Sessões locais em ~/.openclaw","Local sessions in ~/.openclaw")}</strong>
      {history.stores>0 ? <>
        <div>{tr("Orquestrador","Orchestrator")} {history.main} · {tr("Executor","Worker")} {history.executor} · {tr("Revisor","Reviewer")} {history.reviewer} · {tr("Outros","Others")} {history.other}</div>
        <div>{tr("Dessas, arquivadas","Of these, archived")} {history.archived} · {tr("Vinculadas a projetos","Linked to projects")} {history.linked}</div>
        <div>{tr("Em Sessões, selecione Todas, limpe os filtros e confira o agente e a aba Projetos.","In Sessions, select All, clear filters and check the agent and Projects tab.")}</div>
      </> : <div>{tr("Nenhum banco compatível consultado. Confira o usuário Linux e o diretório de estado.","No compatible database checked. Check the Linux user and state directory.")}</div>}
      {history.partial && <div>{tr("Leitura incompleta. Há dados que não puderam ser verificados.","Partial result. Some data could not be checked.")}</div>}
      {history.alternate && <div>{tr("O ambiente indica outra configuração ou diretório. As contagens cobrem apenas o local padrão.","Another configuration or directory detected. Only the default location was counted.")}</div>}
      {history.legacy && <div>{tr("Índice antigo encontrado. Os registros desse índice não foram somados.","Legacy index detected. Its entries were not added.")}</div>}
      <div>{tr("Confira se o Gateway usa este diretório. O histórico de outro computador requer migração.","Check that the Gateway uses this directory. History from another computer requires migration.")}</div>
    </div>}
  </section>
}

type CopyRow={id:string;created:string;size:number;version:string;preventive:boolean};
type ProjectRow={path:string;revision:string|null;dirty:boolean|null;ahead:number|null};
type Copies={rows:CopyRow[];invalid:number;verified?:string;safety?:string;projects?:ProjectRow[];external?:string[]};

function LocalBackups({tr,disabled}:{tr:Translate;disabled:boolean}){
  const modal=useRef<HTMLDialogElement>(null);
  const [data,setData]=useState<Copies>({rows:[],invalid:0});
  const [selected,select]=useState("");
  const [pending,setPending]=useState("");
  const [error,setError]=useState("");
  const current=data.rows.find(row=>row.id===selected);
  const verified=!!current && data.verified===selected;
  const label=(r:CopyRow)=>[new Date(r.created).toLocaleString(),r.version,
    Math.ceil(r.size/1024)+" KiB",r.preventive?tr("Preventivo","Safety copy"):tr("Manual","Manual"),r.id.slice(0,6)].join(" · ");
  async function run(action:string){
    if(!api || pending)return;
    if(action==="backup-create" && !window.confirm(tr("Criar uma nova cópia local com credenciais e conversas? As anteriores serão mantidas.","Create a local copy including logins and chats? Existing copies will be kept.")))return;
    if(action.startsWith("backup-restore:") && (!current || !verified || !window.confirm(
      label(current)+"\n"+tr("Parar os serviços e substituir o estado do OpenClaw, inclusive conversas, contas e aprovações? Uma cópia preventiva será criada. Pode ser necessário entrar novamente.","Stop services and replace OpenClaw state, including chats, credentials and approvals? A safety copy will be made. You may need to sign in again."))))return;
    setPending(action);
    setError("");
    try{
      const result=await api.invoke("workspace",{action}) as Copies;
      if(action==="backup-folder")return;
      if(!Array.isArray(result?.rows))throw Error();
      setData(result);
      select(result.verified || result.rows[0]?.id || "");
    }catch(e){
      setData(prev=>({...prev,verified:undefined,safety:undefined}));
      setError(workspaceErrors(tr)[String(e)]??tr("Não foi possível concluir. Verifique o arquivo e os serviços locais.","Unable to complete. Check the file and local services."));
    }finally{setPending("");}
  }
  const btn=(op:string,title:string)=> <button type="button" className="link" disabled={!!pending} onClick={()=>void run(op)}>{title}</button>;
  return <>
    <button className="link" disabled={disabled} onClick={()=>{setData({rows:[],invalid:0});modal.current?.showModal();void run("backups");}}>{tr("Backup local","Local backup")}</button>
    <dialog ref={modal} className="ds-backups" aria-label={tr("Backup local do OpenClaw","OpenClaw local backup")} onCancel={e=>{if(pending)e.preventDefault();}}>
      <h2>{tr("Backup local do OpenClaw","OpenClaw local backup")}</h2>
      <p>{tr("As cópias em ~/DevStation-Backups contêm conversas e podem incluir credenciais. Os arquivos locais não são criptografados. Mantenha a pasta privada.","Copies in ~/DevStation-Backups contain conversations and may include credentials. Local files are unencrypted. Keep the folder private.")}</p>
      <p>{tr("Projetos externos em ~/Projetos são inventariados, sem garantia de inclusão. Salve alterações separadamente.","External projects in ~/Projetos are inventoried and may be excluded. Save changes separately.")}</p>
      <div className="ds-workspace-actions">{btn("backup-create",tr("Criar backup","Create backup"))}{btn("backup-folder",tr("Abrir pasta","Open folder"))}{btn("backups",tr("Atualizar lista","Refresh list"))}</div>
      {data.invalid>0 && <p>{tr("Cópias com inventário ilegível","Copies with unreadable inventory")} · {data.invalid}</p>}
      {current ? <>
        <label>{tr("Escolha a cópia","Choose a copy")}
          <select disabled={!!pending} value={selected} onChange={e=>{select(e.target.value);setError("");setData({...data,verified:undefined,safety:undefined});}}>
            {data.rows.map(row=><option key={row.id} value={row.id}>{label(row)}</option>)}
          </select>
        </label>
        <div className="ds-workspace-actions">
          {btn("backup-verify:"+selected,tr("Verificar backup","Verify backup"))}
          {verified && !data.external?.length && btn("backup-restore:"+selected,tr("Restaurar backup","Restore backup"))}
        </div>
      </> : !pending && !error && <p>{tr("Nenhuma cópia encontrada.","No copies found.")}</p>}
      {verified && !pending && <>
        <p>{tr("Integridade verificada. A ativação exige o mesmo usuário, diretório e versão. Encerre as tarefas antes de restaurar.","Integrity verified. Activation requires the same user, home directory and version. Finish tasks before restoring.")}</p>
        {!!data.external?.length && <p>{tr("Ativação bloqueada. Há dados fora de ~/.openclaw","Activation blocked. Data outside ~/.openclaw")} · {data.external.join(", ")}</p>}
        {!!data.projects?.length && <details><summary>{tr("Inventário externo no momento da cópia","External inventory at backup time")} ({data.projects.length})</summary>
          {data.projects.map(p=><p key={p.path}>{p.path} · {p.revision??"—"} · {p.dirty===null?tr("Estado desconhecido","Unknown status"):p.dirty?tr("Alterações locais","Local edits"):tr("Sem alterações","Clean")} · {tr("Commits à frente","Commits ahead")} {p.ahead??"?"}</p>)}
        </details>}
      </>}
      <p role="status">{pending?tr("Operação em andamento. Mantenha a janela aberta.","Working. Keep the window open."):error || (data.safety?tr("Restauração concluída. Cópia preventiva","Restore complete. Safety copy")+" · "+data.safety.slice(0,6):"")}</p>
      <button type="button" disabled={!!pending} onClick={()=>modal.current?.close()}>{tr("Fechar","Close")}</button>
    </dialog>
  </>;
}
