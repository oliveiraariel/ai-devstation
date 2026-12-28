import {RoleProfiles} from "./role-profiles";
import {GitHubAccount} from "./github";
import { useEffect, useRef, useState } from "react";

type Translate = (pt:string,en:string)=>string;
type Service = "cli"|"gateway"|"adaptive"|"skills"|"bridge"|"room"|"account";
type Snapshot = Record<Service,boolean> & {profile?:string;equilibrium?:boolean};
const api=(window as Window & {__TAURI__?:{core:{invoke:(name:string,args:object)=>Promise<unknown>}}}).__TAURI__?.core;

export function workspaceErrors(tr:Translate):Record<string,string> {
  return {
    backup_busy: tr("Há trabalho em andamento. Aguarde o término e tente novamente.","Work is active. Wait for it to finish and retry."),
    backup_reverted: tr("A validação falhou. O estado anterior foi reativado.","Validation failed. Previous state reactivated."),
    workspace_existing: tr("Configuração ou serviço existente preservado. Confira o OpenClaw antes de reparar.","Existing setup preserved. Review OpenClaw before repair."),
    workspace_source: tr("Os projetos diferem das versões verificadas. Seus arquivos foram preservados.","The projects differ from the verified versions. Your files were preserved."),
    workspace_python: tr("Confira Python 3.12+, venv e o acesso ao PyPI.","Check Python 3.12+, venv and PyPI access."),
    workspace_service: tr("Confira o serviço systemd da sua sessão Linux.","Check your Linux user systemd session."),
    workspace_cli: tr("Instale Node.js e OpenClaw pelo perfil completo.","Install Node.js and OpenClaw with the full profile."),
    workspace_gateway: tr("Gateway sem resposta. Confira a porta 18789 e tente reparar.","Gateway unavailable. Check port 18789 and try repair."),
    workspace_codex: tr("O plugin oficial Codex não foi instalado. Confira a conexão e use Reparar.","Codex plugin installation failed. Check your connection and use Repair."),
    workspace_model: tr("Confira se há uma única conta OAuth da OpenAI válida e se o modelo do perfil Equilíbrio está disponível para os três agentes.","Check for a single valid OpenAI OAuth account and Equilíbrio model availability for all three agents."),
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
  const [busy,setBusy]=useState(false);
  const lock=useRef(false);
  const revision=useRef(0);
  const labels:Record<Service,string>={cli:"OpenClaw",gateway:"Gateway",adaptive:"Orchestrator",skills:"Skills",bridge:"Bridge",room:"Control Room",account:state?.equilibrium?tr("Conta do Equilíbrio","Equilíbrio account"):tr("Conta de IA","AI account")};
  async function act(action:string) {
    if (!api || lock.current) return;
    if(action==="link-adaptive" && !window.confirm(tr("Vincular ao Adaptive a conta OpenAI já configurada no OpenClaw e reiniciar o Gateway?","Link the existing OpenClaw OpenAI account to Adaptive and restart the Gateway?")))return;
    if(action==="repair" && !window.confirm(tr("Atualizar o Adaptive e as skills gerenciadas, reparar a integração local e iniciar os dois serviços na sessão do Linux?","Update Adaptive and managed skills, repair local integration and start both user services?"))) return;
    const request=++revision.current;
    lock.current=true;
    setBusy(true);
    setError("");
    try {
      const result=await api.invoke("workspace",{action});
      if(request!==revision.current)return;
      if(result && typeof result==="object" && "gateway" in result){
        const next=result as Snapshot;
        setState(next);
        if(next.account) {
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
    const sync=(event:Event)=>{
      ++revision.current;
      setState((event as CustomEvent<Snapshot>).detail);
      setError("");
    };
    window.addEventListener("workspace-connected",sync);
    void act("status");
    return ()=>window.removeEventListener("workspace-connected",sync);
  },[compact]);
  const button=(action:string,text:string)=><button disabled={busy} className={action==="open"?"primary":"link"} onClick={()=>void act(action)}>{text}</button>;
  return <section className="ds-workspace" aria-label="OpenClaw Workspace">
    {!compact && <strong>OpenClaw Workspace</strong>}
    {state?.profile && state.profile!=="equilibrio" && <div>{tr("Perfil personalizado ativo","Custom profile active")}</div>}
    {state?.equilibrium && <div>{tr("Perfil Equilíbrio","Equilíbrio")}</div>}
    {!compact && state && <div className="ds-services">{(Object.keys(labels) as Service[]).map(k=>
      <span key={k} data-ready={state[k]}>{state[k]?"✓ ":"○ "}{labels[k]} · {state[k]?tr("OK","OK"):tr("Pendente","Pending")}</span>)}</div>}
    <div role="status">{error || (busy?tr("Verificando o ambiente…","Checking environment…"):state?.account ? tr("Conta configurada.","Account configured.") : (compact||state?.gateway)?tr("Configure sua conta e seus modelos no OpenClaw. Depois, clique em Verificar.","Configure accounts and models in OpenClaw, then click Check."):"")}</div>
    <div className="ds-workspace-actions">
      <GitHubAccount tr={tr} disabled={busy}/>
      <RoleProfiles tr={tr} disabled={busy} onCheck={()=>act("status")}/>
      {state?.equilibrium && !state.account && button("link-adaptive",tr("Vincular conta existente ao Adaptive","Link existing account to Adaptive"))}
        {state?.gateway && button("open",tr("Abrir ambiente","Open workspace"))}
        {state?.room && button("room",tr("Abrir Control Room","Open Control Room"))}
        {button("status",tr("Verificar","Check"))}
        {state && button("restart",tr("Reiniciar serviços","Restart services"))}
        {state && button("repair",tr("Reparar","Repair"))}
    </div>
  </section>
}

export function LegacyScheduleNotice({tr}:{tr:Translate}) {
  const [state,setState]=useState("none");
  useEffect(()=>{
    if(!api)return;
    let active=true;
    void api.invoke("workspace",{action:"legacy-status"}).then(value=>{
      if(active && (value==="unknown" || value==="enabled")) setState(value);
    }).catch(()=>{if(active)setState("failed")});
    return ()=>{active=false};
  },[]);
  if(state==="none")return null;
  async function disable(){
    if(!api || !window.confirm(tr("Desativar somente a agenda antiga do DevStation? Os arquivos, o cofre e as cópias serão preservados.","Disable only the old DevStation timer? Files, keyring and copies will be preserved.")))return;
    setState("busy");
    try {
      const result=await api.invoke("workspace",{action:"legacy-disable"});
      setState(result==="off"?"done":"failed");
    }catch{setState("failed")}
  }
  return <div role="status" className="legacy-schedule">
    {state==="done" ? tr("Agenda antiga desativada. Cópias preservadas.","Legacy schedule disabled. Copies preserved.") :
     state==="enabled" || state==="busy" ? <>
      {tr("Uma versão anterior do DevStation ainda pode enviar backups. Desativar a agenda impede novos disparos, sem interromper envios em andamento.","An older DevStation may still upload backups. Disabling its timer prevents future runs without interrupting ongoing uploads.")}
      <button disabled={state==="busy"} onClick={()=>void disable()}>{tr("Desativar agenda antiga","Disable old schedule")}</button>
     </> : tr("Não foi possível confirmar a situação da agenda antiga. Verifique devstation-cloud-213.timer nos serviços do usuário.","Could not verify the old schedule. Check devstation-cloud-213.timer in user services.")}
  </div>
}
