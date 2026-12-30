import {AgentDiagnostics,type Diagnostic} from "./agent-diagnostics";
import { WorkspaceAction } from "./workspace-action";
import { Activity, CircleAlert, CircleCheck, ExternalLink, History, Link2, Monitor, RefreshCw, Settings, Wrench, type LucideIcon } from "lucide-react";
import {RoleProfiles} from "./role-profiles";
import {GitHubAccount} from "./github";
import { useEffect, useRef, useState } from "react";

type Translate = (pt:string,en:string)=>string;
type Service = "cli"|"gateway"|"adaptive"|"skills"|"bridge"|"room"|"account";
type Snapshot = Record<Service,boolean> & {diagnostic?:Diagnostic;teamIssues?:string[];profile?:string;equilibrium?:boolean;canLink?:boolean;autoLink?:boolean;providers?:{id:string;methods:string[]}[]|null};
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
    workspace_pairing: tr("Não foi possível gerar o acesso temporário. Reinicie os serviços e tente abrir novamente.","Could not create a temporary sign-in link. Restart services and try opening again."),
    workspace_browser: tr("Confira o navegador padrão do Linux e tente novamente para gerar outro acesso.","Check your default Linux browser and retry for a new sign-in link."),
    workspace_gateway: tr("Gateway sem resposta. Clique em Reiniciar serviços e depois em Verificar.","Gateway unavailable. Restart services and then select Check."),
    workspace_codex: tr("O plugin oficial Codex não foi instalado. Confira a conexão e use Reparar.","Codex plugin installation failed. Check your connection and use Repair."),
    workspace_model: tr("O perfil ativo não pôde ser vinculado. Confira as credenciais e os modelos exigidos pelo perfil.","Could not link the active profile. Check the credentials and models required by the profile."),
    workspace_config: tr("O OpenClaw recusou a configuração local.","OpenClaw rejected the local configuration."),
    workspace_team: tr("Agentes ou skills não confirmados. Use Verificar na aba OpenClaw para conferir as pendências.","Agents or skills unconfirmed. Use Check in the OpenClaw tab for details."),
    workspace_bridge: tr("Bridge indisponível ou sem autenticação confirmada no Gateway.","Bridge unavailable or Gateway authentication not confirmed."),
    workspace_room: tr("Control Room sem resposta. Confira a porta 8787.","Control Room unavailable. Check port 8787."),
    workspace_terminal: tr("Não foi possível abrir o assistente de login.","Could not open the sign-in assistant."),
    workspace_missing: tr("Instale o perfil completo para configurar os serviços.","Install the full profile to set up services."),
  };
}

export function Workspace({tr,compact=false,onConnected,onDiagnostics}:{tr:Translate;onDiagnostics?:()=>void;compact?:boolean;onConnected?:()=>void}) {
  const [state,setState]=useState<Snapshot>();
  const [error,setError]=useState("");
  const [busy,setBusy]=useState(false);
  const lock=useRef(false);
  const revision=useRef(0);
  const labels:Record<Service,string>={cli:"OpenClaw",gateway:"Gateway",adaptive:"Orchestrator",skills:"Skills",bridge:"Bridge",room:"Control Room",account:tr("Perfil de IA","AI profile")};
  const providers=state?.providers;
  const methods:Record<string,string>={oauth:"OAuth",api:"API",environment:tr("ambiente","environment"),credential:tr("credencial","credential")};
  const automatic=state?.gateway && state.adaptive && state.equilibrium && state.autoLink && !state.account;
  const complete=state?.cli && state.gateway && state.adaptive && state.skills && state.bridge && state.room
    && state.account && state.teamIssues?.length===0;
  const hint=!state ? "" : !state.cli || !state.adaptive
    ?tr("Use Reparar para conferir a instalação do OpenClaw e do Adaptive.","Use Repair to check OpenClaw and Adaptive.")
    :!state.gateway || !state.room || !state.bridge
    ?tr("Reinicie os serviços e clique em Verificar.","Restart services and select Check.")
    :providers===null
    ?tr("Não foi possível consultar os provedores. Tente Verificar novamente.","Could not read providers. Try Check again.")
    :!providers?.length && !state.account
    ?tr("Conecte um provedor de IA no OpenClaw. Ao voltar, clique em Verificar.","Connect an AI provider in OpenClaw. Return and select Check.")
    :automatic
    ?tr("Equilíbrio está ativo. Continuar vincula a única conta OpenAI ao Adaptive, reinicia o Gateway e verifica o ambiente. Termine as tarefas em andamento.","Equilíbrio is active. Continue to link the only OpenAI account to Adaptive, restart the Gateway and check the workspace. Finish active tasks first.")
    :!state.account && state.canLink
    ?tr("Revise a conta antes de vincular ao Adaptive ou escolha outro perfil em Perfis de execução.","Review the account before linking to Adaptive or select another execution profile.")
    :!state.account
    ?tr("Em Perfis de execução, ative um perfil compatível e clique em Verificar. Equilíbrio exige uma conta OpenAI OAuth identificada.","Activate a compatible execution profile and select Check. Equilíbrio requires an identified OpenAI OAuth account.")
    :!state.skills || state.teamIssues?.length
    ?tr("Confira agentes e skills em Diagnóstico. Use Reparar e verifique novamente.","Check agents and skills in Diagnostics. Use Repair and check again.")
    :complete
    ?tr("Ambiente verificado. Abra o ambiente para começar.","Workspace checked. Open the workspace to start.")
    :tr("Clique em Verificar para conferir serviços, perfil, agentes e skills.","Select Check to validate services, profile, agents and skills.");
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
      if(action==="open-providers" && result===true){
        setError(tr("Escolha o provedor no OpenClaw. Use a assinatura quando aceita ou uma chave de API, que pode gerar cobranças. Depois, volte e clique em Verificar.","Choose a provider in OpenClaw. Use a supported subscription or an API key, which may incur charges. Return and select Check."));
      }
      if(result && typeof result==="object" && "gateway" in result){
        const next=result as Snapshot;
        if((action==="verify" || action==="guided-link") && next.diagnostic){
          try{
            const user=await api.invoke("github_account",{op:"status",arg:""}) as {state?:string};
            next.diagnostic.github=user?.state==="connected";
          }catch{next.diagnostic.github=false;}
          if(request!==revision.current)return;
        }
        setState(next);
        if(next.account) {
          if(compact) window.dispatchEvent(new CustomEvent("workspace-connected",{detail:next}));
          if(next.cli && next.gateway && next.bridge && next.room && next.adaptive && next.skills) {
            if(next.teamIssues?.length===0) onConnected?.();
          }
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
  const button=(action:string,icon:LucideIcon,text:string,help:string)=>
    <WorkspaceAction icon={icon} help={help} disabled={busy}
      className={action==="open"?"primary":"link"} onClick={()=>void act(action)}>{text}</WorkspaceAction>;
  return <section className="ds-workspace oc-workspace" aria-label="OpenClaw Workspace">
    {!compact && <div className="oc-heading">
      <strong>OpenClaw</strong>
      {state?.equilibrium ? tr("Perfil Equilíbrio","Equilíbrio profile") :
        state?.profile && state.profile!=="equilibrio" ? tr("Perfil personalizado ativo","Custom profile active") : null}
    </div>}
    {!compact && state && <div className="ds-services">{(Object.keys(labels) as Service[]).map(k=>
      <span key={k} data-ready={state[k]}>{state[k]?<CircleCheck size={15} aria-hidden/>:<CircleAlert size={15} aria-hidden/>}
        {labels[k]} · {state[k]?tr("OK","OK"):tr("Pendente","Pending")}</span>)}</div>}
    {!!providers?.length && <div className="provider-summary">
      <strong>{tr("Credenciais detectadas","Detected credentials")}</strong>{" · "}
      {providers.map(p=>p.id+" ("+p.methods.map(m=>methods[m]).join(", ")+")").join(" · ")}
    </div>}
    <div className="oc-guide" role="status">
      <strong>{tr("Configuração guiada · GitHub opcional","Guided setup · GitHub optional")}</strong>
      <div>{busy?tr("Verificando o ambiente…","Checking environment…"):error || hint}</div>
      {automatic && state.room && state.bridge && !error && <button type="button" className="primary" disabled={busy} onClick={()=>void act("guided-link")}>{tr("Continuar e verificar","Continue and check")}</button>}
    </div>
    {!busy && state?.teamIssues && <p role="status">{state.teamIssues.length
      ? tr("Verifique agentes e skills","Check agents and skills")+" · "+state.teamIssues.join(", ")
      : tr("Orquestrador, Executor e Revisor verificados. Skills conferidas sem inferência.","Orchestrator, Worker and Reviewer checked. Skills checked without inference.")}</p>}
    {!compact&&!busy&&state?.diagnostic&&api&&<AgentDiagnostics state={state} report={state.diagnostic} tr={tr}
      close={()=>setState(old=>old?{...old,diagnostic:undefined}:old)}
      probe={data=>api.invoke("role_profiles",{op:"probe",data})}/>}
    <div className="oc-groups">
      <section aria-label={tr("Ambiente","Environment")}>
        <h3>{tr("Ambiente","Environment")}</h3>
        {state?.gateway && button("open",ExternalLink,tr("Abrir ambiente","Open workspace"),tr("Abra o OpenClaw no navegador para conversar e trabalhar nos projetos.","Open OpenClaw in your browser to chat and work on projects."))}
        {state?.room && button("room",Monitor,tr("Abrir Control Room","Open Control Room"),tr("Acompanhe tarefas e agentes no painel local.","Monitor tasks and agents on the local dashboard."))}
        {!busy && !state?.gateway && !state?.room && <span>{tr("Verifique os serviços para liberar os atalhos.","Check services to enable shortcuts.")}</span>}
      </section>
      <section aria-label={tr("Configuração","Configuration")}>
        <h3>{tr("Configuração","Configuration")}</h3>
        <GitHubAccount tr={tr} disabled={busy}/>
        <small>{tr("GitHub é opcional para conversar. A conta dos agentes é separada de Meu GitHub, usado para publicar em seu nome.", "GitHub is optional for chat. The agents’ account is separate from My GitHub, used to publish in your name.")}</small>
        {state?.gateway && button("open-providers",ExternalLink,providers?.length?tr("Gerenciar provedores de IA","Manage AI providers"):tr("Conectar provedor de IA","Connect AI provider"),tr("Abra o OpenClaw para escolher o provedor e o método de acesso. Uma chave de API pode gerar cobranças.","Open OpenClaw to select a provider and sign-in method. API keys may incur charges."))}
        {state?.account && <small>{tr("Conta de IA vinculada ao Adaptive. Se já usa a conta compartilhada, não precisa adicionar uma conta pessoal.", "AI account linked to Adaptive. If you use the shared account, no personal account is needed.")}</small>}
        <RoleProfiles tr={tr} disabled={busy} onCheck={()=>act("status")}/>
        {state?.equilibrium && state.canLink && !state.account && button("link-adaptive",Link2,tr("Vincular conta existente ao Adaptive","Link existing account to Adaptive"),tr("Use a conta OpenAI já conectada no OpenClaw. A confirmação reinicia o Gateway.","Use the OpenAI account already connected in OpenClaw. Confirmation restarts the Gateway."))}
      </section>
      <section aria-label={tr("Manutenção","Maintenance")}>
        <h3>{tr("Manutenção","Maintenance")}</h3>
        {state ? <>
          {button("restart",RefreshCw,tr("Reiniciar serviços","Restart services"),tr("Reinicie o Gateway e o Control Room. Termine as tarefas em andamento primeiro.","Restart the Gateway and Control Room. Finish active tasks first."))}
          {button("repair",Wrench,tr("Reparar","Repair"),tr("Revise a integração, atualize o Adaptive e as skills gerenciadas e inicie os serviços.","Check integration, update Adaptive and managed skills, and start services."))}
        </> : <span>{tr("Aguardando leitura do ambiente.","Waiting for environment status.")}</span>}
      </section>
      <section aria-label={tr("Diagnóstico","Diagnostics")}>
        <h3>{tr("Diagnóstico","Diagnostics")}</h3>
        {button("verify",Activity,tr("Verificar","Check"),tr("Verifique serviços, conta e skills disponíveis por agente, sem usar modelos.","Check services, account and agent skills without model calls."))}
        {onDiagnostics && <WorkspaceAction icon={History} className="link" disabled={busy}
          onClick={onDiagnostics} help={tr("Consulte o Node.js dos serviços e o histórico local de instalações.","View the service Node.js configuration and local installation history.")}>
          {tr("Diagnóstico da estação","Station diagnostics")}
        </WorkspaceAction>}
      </section>
    </div>
    {state?.gateway && <details>
      <summary>{tr("Configurações avançadas","Advanced settings")}</summary>
      <p>{tr("Abra o OpenClaw para ajustar os agentes nativos e seus modelos padrão. Para projetos, use Perfis de execução do Adaptive.","Open OpenClaw to adjust native agents and default models. For projects, use Adaptive execution profiles.")}</p>
        {button("settings",Settings,tr("Agentes do OpenClaw","OpenClaw agents"),tr("Abra os ajustes avançados de agentes e modelos com acesso temporário pelo Gateway local.","Open advanced agent and model settings with temporary access via the local Gateway."))}
    </details>}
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
