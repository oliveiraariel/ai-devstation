import { useEffect, useRef, useState } from "react";

type Translate = (pt:string,en:string)=>string;
type Service = "cli"|"gateway"|"adaptive"|"skills"|"bridge"|"room"|"account";
type HistorySummary = Record<"main"|"executor"|"reviewer"|"other"|"linked"|"archived"|"stores",number> & {partial:boolean;alternate:boolean;legacy:boolean};
type Snapshot = Record<Service,boolean> & {equilibrium?:boolean};
const api=(window as Window & {__TAURI__?:{core:{invoke:(name:string,args:object)=>Promise<unknown>}}}).__TAURI__?.core;

export function workspaceErrors(tr:Translate):Record<string,string> {
  return {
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
      {!state?.account && !waiting && (compact||state?.gateway) && button("login",tr("Conectar com ChatGPT","Connect with ChatGPT"))}
      {waiting && <button className="link" onClick={()=>setWaiting(false)}>{tr("Verificar depois","Check later")}</button>}
      {(!compact||state?.account) && <>
        {state?.room && state.gateway && button("open",tr("Abrir ambiente","Open workspace"))}
        {state?.room && button("room",tr("Abrir Control Room","Open Control Room"))}
        {!compact && state && button("history",tr("Consultar sessões","Check sessions"))}
        {button("status",tr("Verificar","Check"))}
        {state && button("restart",tr("Reiniciar serviços","Restart services"))}
        {state && button("repair",tr("Reparar","Repair"))}
      </>}
    </div>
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
