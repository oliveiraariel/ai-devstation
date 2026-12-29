import { WorkspaceAction } from "./workspace-action";
import { WorkspaceDialog } from "./workspace-dialog";
import {useEffect,useRef,useState} from "react";
import {GitBranch, Copy, Check} from "lucide-react";

type Translate=(pt:string,en:string)=>string;
type Reply={
  state?:string;event?:string;login?:string;accounts?:string[];plain?:boolean;
  code?:string;repository?:string;read?:boolean;write?:boolean;private?:boolean;archived?:boolean;
};
const api=(window as Window & {__TAURI__?:{core:{invoke:(name:string,args:object)=>Promise<Reply>}}}).__TAURI__?.core;

function DeviceCode({code,tr}:{code:string;tr:Translate}) {
  const field=useRef<HTMLInputElement>(null);
  const [result,setResult]=useState<"idle"|"copying"|"copied"|"manual">("idle");
  useEffect(()=>{
    if(result!=="copied")return;
    const timer=setTimeout(()=>setResult("idle"),2200);
    return ()=>clearTimeout(timer);
  },[result]);

  async function copy(){
    setResult("copying");
    try {
      await navigator.clipboard.writeText(code);
      setResult("copied");
    } catch {
      // WebKit may only support copying a user selection.
      const input=field.current;
      if(!input)return;
      input.select();
      try {
        if(document.execCommand("copy")){
          setResult("copied");
          return;
        }
      } catch { /* Keep manual selection available. */ }
      input.focus();
      input.select();
      setResult("manual");
    }
  }
  return <>
    <div className="github-device">
      <input ref={field} readOnly value={code} aria-label={tr("Código de autorização","Authorization code")}
        className="ds-github-code" onFocus={e=>e.currentTarget.select()}/>
      <button type="button" disabled={result==="copying"} onClick={()=>void copy()}>
        {result==="copied"?<Check size={16} aria-hidden/>:<Copy size={16} aria-hidden/>}
        <span aria-live="polite">{result==="copied"?tr("Copiado!","Copied!"):tr("Copiar código","Copy code")}</span>
      </button>
    </div>
    {result==="manual" && <p role="alert">{tr("Cópia automática indisponível. Selecione o código e pressione Ctrl+C.","Automatic copy unavailable. Select the code and press Ctrl+C.")}</p>}
  </>;
}

export function GitHubAccess({tr,disabled=false}:{tr:Translate;disabled?:boolean}){
  return <section className="ds-workspace github-access" aria-label="GitHub CLI">
    <div>
      <strong>GitHub CLI</strong>
      <p>{tr("Conexão opcional. O VS Code pode pedir outra autorização para sincronizar suas configurações.","Optional connection. VS Code may request separate authorization to sync your settings.")}</p>
    </div>
    <GitHubAccount tr={tr} disabled={disabled}/>
  </section>
}

export function GitHubAccount({tr,disabled}:{tr:Translate;disabled:boolean}){
  const dialog=useRef<HTMLDialogElement>(null);
  const lock=useRef(false);
  const cancelRequested=useRef(false);
  const [account,setAccount]=useState<Reply>({});
  const [busy,setBusy]=useState(false);
  const [waiting,setWaiting]=useState(false);
  const [message,setMessage]=useState("");
  const [code,setCode]=useState("");
  const [query,setQuery]=useState("");
  const [result,setResult]=useState<Reply>();
  const [choice,setChoice]=useState("");
  const messages:Record<string,string>={
    disconnected:tr("Nenhuma conta conectada.","No account connected."),
    network:tr("Não foi possível confirmar a conta. Verifique a conexão e tente novamente.","Could not confirm account. Check the connection and retry."),
    revoked:tr("Credencial inválida ou revogada. Conecte novamente.","Invalid or revoked credential. Connect again."),
    forbidden:tr("Permissão insuficiente. Confira as autorizações da conta e da organização.","Insufficient permissions. Check account and organization access."),
    limited:tr("Limite de consultas atingido. Tente mais tarde.","Rate limit reached. Try later."),
    missing:tr("Repositório inexistente ou sem acesso para esta conta.","Repository missing or inaccessible to this account."),
    denied:tr("Autorização negada no GitHub.","Authorization denied on GitHub."),
    expired:tr("O código expirou. Inicie uma nova conexão.","Code expired. Start a new connection."),
    cancelled:tr("Conexão cancelada. Confira a conta se já autorizou no navegador.","Connection cancelled. Check the account if you already approved in the browser."),
    logout:tr("Conta desconectada localmente. Confira abaixo se outra conta ficou ativa.","Signed out locally. Check below for another active account."),
    github_cli:tr("Confira se o GitHub CLI está instalado em Ferramentas.","Check that GitHub CLI is installed in Tools."),
    github_idle:tr("A autorização terminou. Verifique a conta.","Authorization ended. Check the account."),
    github_busy:tr("Outra operação está em andamento. Aguarde.","Another operation is in progress. Please wait."),
    github_account:tr("A troca ou desconexão falhou. Verifique a versão do GitHub CLI e a conta.","Could not switch or disconnect. Check the GitHub CLI version and account."),
    github_keyring:tr("Desbloqueie o cofre de senhas padrão do Linux e tente novamente. O login não foi iniciado.","Unlock the default Linux keyring and retry. Sign-in was not started."),
    selection:tr("Confira a conta ou informe dono/repositório.","Check the account or enter owner/repository."),
  };
  function resetLogin(){setWaiting(false);setCode("");cancelRequested.current=false;}
  async function request(op:string,arg=""){
    if(!api || lock.current)return;
    if(op==="logout" && !window.confirm(tr("Desconectar localmente @","Sign out locally @")+arg+tr("? Outras ferramentas que usam esta conta do GitHub CLI serão afetadas. O CLI pode limpar credenciais HTTPS do Git neste computador. A autorização no GitHub continuará válida.","? This affects other tools using this GitHub CLI account. The CLI may clear local Git HTTPS credentials. Authorization on GitHub will remain valid.")))return;
    if(op==="switch" && !window.confirm(tr("Ativar no GitHub CLI a conta @","Switch GitHub CLI to @")+arg+"?"))return;
    if(op==="login" && (account.login || account.accounts?.length) && !window.confirm(tr("Autorizar o GitHub CLI pelo navegador? A nova conta ficará ativa e o protocolo Git de github.com será HTTPS. Se o cofre falhar, o CLI pode salvar a credencial em texto simples.","Authorize GitHub CLI in the browser? The new account will become active and Git for github.com will use HTTPS. If keyring storage fails, the CLI may store the credential as plain text.")))return;
    lock.current=true;
    if(op!=="poll")setBusy(true);
    setMessage("");
    setResult(undefined);
    try{
      // Only an explicit launch can start first-time login. Status checks,
      // logout, errors and saved accounts must stay in account management.
      let response=await api.invoke("github_account",{op:op==="open"?"status":op,arg});
      if(op==="open" && response.state==="disconnected" && !response.login &&
          response.accounts?.length===0 && dialog.current?.open){
        response=await api.invoke("github_account",{op:"login",arg:""});
      }
      if(response.event==="opened")return;
      if(response.event==="pending"){
        setWaiting(true);
        setCode(response.code||"");
        return;
      }
      resetLogin();
      if(response.repository){
        setResult(response);
        if(response.state==="revoked")setAccount({});
        return;
      }
      if(response.accounts){
        setAccount(response);
        setChoice(response.login || response.accounts[0] || "");
        setMessage(response.event==="logout"?messages.logout:response.state==="connected"?"":messages[response.state||"network"]);
      }else setMessage(messages[response.event||"network"]||messages.network);
    }catch(e){
      const reason=String(e);
      if(reason!=="github_busy" && op!=="browser")resetLogin();
      if(op==="status")setAccount({});
      setMessage(messages[reason]||messages.network);
    }finally{lock.current=false;setBusy(false);}
  }
  useEffect(()=>{
    if(!waiting)return;
    const id=setInterval(()=>void request(cancelRequested.current?"cancel":"poll"),1200);
    return ()=>clearInterval(id);
  },[waiting]);
  const flag=(v?:boolean)=>v===true?tr("sim","yes"):v===false?tr("não","no"):tr("não informado","unknown");
  function cancel(){cancelRequested.current=true;void request("cancel");}
  return <>
    <WorkspaceAction icon={GitBranch} help={tr("Conecte contas GitHub e confira o acesso a repositórios.","Connect GitHub accounts and check repository access.")} className="link" disabled={disabled} onClick={()=>{
      setAccount({});setQuery("");setChoice("");dialog.current?.showModal();void request("open");
    }}>{account.login?"GitHub · @"+account.login:tr("Conectar com GitHub","Connect to GitHub")}</WorkspaceAction>
    <WorkspaceDialog
      dialog={dialog}
      title="GitHub"
      tr={tr}
      locked={waiting || busy}
      className="ds-github"
      status={<div role="status">{busy?tr("Aguarde…","Please wait…"):message}</div>}
    >
      <p>{tr("Esta conexão usa o GitHub CLI do seu usuário Linux. Ferramentas que usam o mesmo CLI compartilham a conta ativa. As credenciais próprias dos agentes permanecem independentes.","This uses your Linux user's GitHub CLI. Tools sharing that CLI use its active account. Separate agent credentials remain independent.")}</p>
      {account.login && <p><strong>{tr("Conta verificada","Verified account")} · @{account.login}</strong></p>}
      {account.plain && <p role="alert">{tr("O CLI indicou armazenamento em texto simples. Desconecte a conta afetada, confira o cofre e conecte novamente.","CLI reported plain text storage. Disconnect the affected account, check the keyring and reconnect.")}</p>}

      {waiting ? <>
        <p>{tr("Ao autorizar, a conta ficará ativa e o Git usará HTTPS no github.com. Se o cofre falhar, o CLI poderá guardar a credencial em texto simples.","Approval activates the account and sets Git to HTTPS for github.com. If the keyring fails, the CLI may store the credential in plain text.")}</p>
        <p>{tr("Use este código somente em github.com/login/device. Confira as permissões e volte ao DevStation após autorizar.","Use this code only at github.com/login/device. Review permissions and return to DevStation after approval.")}</p>
        {code ? <DeviceCode key={code} code={code} tr={tr}/> : <strong>{tr("Solicitando código…","Requesting code…")}</strong>}
        <div className="ds-workspace-actions">
          <button className="primary" disabled={!code||busy} onClick={()=>void request("browser")}>{tr("Abrir GitHub no navegador","Open GitHub in browser")}</button>
          <button onClick={cancel}>{tr("Cancelar conexão","Cancel connection")}</button>
        </div>
      </> : busy && !account.state ? <p role="status">{tr("Verificando contas e preparando a conexão…","Checking accounts and preparing connection…")}</p> : <>
        <div className="ds-workspace-actions">
          <button className="primary" disabled={busy} onClick={()=>void request("login")}>{account.login?tr("Adicionar conta","Add account"):tr("Conectar pelo navegador","Sign in with browser")}</button>
          <button disabled={busy} onClick={()=>void request("status")}>{tr("Verificar conta","Check account")}</button>
        </div>
        {!!account.accounts?.length && <>
          <label>{tr("Contas locais","Local accounts")}<select disabled={busy} value={choice} onChange={e=>setChoice(e.target.value)}>
            {account.accounts.map(name=><option key={name} value={name}>@{name}</option>)}
          </select></label>
          <div className="ds-workspace-actions">
            <button disabled={busy||!choice||choice===account.login} onClick={()=>void request("switch",choice)}>{tr("Ativar conta","Switch account")}</button>
            <button disabled={busy||!choice} onClick={()=>void request("logout",choice)}>{tr("Desconectar","Disconnect")}</button>
          </div>
        </>}
        {account.login && <>
          <p>{tr("A conta já está conectada. Você pode fechar esta janela.", "Your account is connected. You can close this window.")}</p>
          <details key={account.login}>
          <summary>{tr("Verificar acesso a um repositório (opcional)", "Check repository access (optional)")}</summary>
          <p>{tr("Informe dono/repositório, por exemplo, octocat/Hello-World. Use a conta ativa indicada acima.", "Enter owner/repository, for example octocat/Hello-World. This uses the active account shown above.")}</p>
          <form onSubmit={e=>{e.preventDefault();void request("repository",query.trim());}}>
          <label>{tr("Repositório","Repository")}<input disabled={busy} required maxLength={201} placeholder={tr("dono/repositório","owner/repository")} value={query} onChange={e=>{setQuery(e.target.value);setResult(undefined);}}/></label>
          <button disabled={busy||!query.trim()}>{tr("Verificar acesso","Check access")}</button>
          {result && <p role="status">{result.state==="found"?
            [result.repository,tr("Leitura","Read")+" · "+flag(result.read),tr("Escrita","Write")+" · "+flag(result.write),tr("Privado","Private")+" · "+flag(result.private),tr("Arquivado","Archived")+" · "+flag(result.archived)].join(" / "):messages[result.state||"network"]}</p>}
          <p>{tr("A consulta mostra as permissões informadas pelo GitHub.","This shows permissions reported by GitHub.")}</p>
        </form></details></>}
      </>}
    </WorkspaceDialog>
  </>;
}
