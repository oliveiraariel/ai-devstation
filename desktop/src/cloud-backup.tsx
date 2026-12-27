import {useRef, useState} from "react";

type Translate=(pt:string,en:string)=>string;
type Local={id:string;created:string;version:string};
type Remote={tag:string;created:string};
type Reply={repository?:string;id?:number|string;rows?:Remote[];tag?:string};
const api=(window as Window & {__TAURI__?:{core:{invoke:(name:string,args:object)=>Promise<unknown>}}}).__TAURI__?.core;

export function CloudBackup({tr,disabled}:{tr:Translate;disabled:boolean}) {
  const modal=useRef<HTMLDialogElement>(null);
  const [destination,setDestination]=useState("");
  const [connected,setConnected]=useState<{name:string;id:number}>();
  const [local,setLocal]=useState<Local[]>([]);
  const [remote,setRemote]=useState<Remote[]>([]);
  const [copy,setCopy]=useState("");
  const [tag,setTag]=useState("");
  const [password,setPassword]=useState("");
  const [confirmation,setConfirmation]=useState("");
  const [busy,setBusy]=useState(false);
  const [message,setMessage]=useState("");
  const lock=useRef(false);

  async function localCopies(){
    if(!api)return;
    try{
      const data=await api.invoke("workspace",{action:"backups"}) as {rows:Local[]};
      if(!Array.isArray(data?.rows))throw Error();
      setLocal(data.rows);
      setCopy(data.rows[0]?.id||"");
    }catch {setMessage(tr("Não foi possível consultar as cópias locais.","Could not list local copies."));}
  }
  async function run(op:string){
    if(!api||lock.current)return;
    const mutating=op==="create"||op==="upload"||op==="download";
    if(op==="upload" && (password.length<12||password!==confirmation)){
      setMessage(tr("Use uma senha de recuperação com pelo menos 12 caracteres e confirme-a.","Enter and confirm a recovery password of at least 12 characters."));return;
    }
    if(op==="download"&&!password){setMessage(tr("Informe a senha de recuperação.","Enter the recovery password."));return;}
    if(mutating && !window.confirm(op==="create"?
      tr("Criar um novo repositório privado na conta ativa do GitHub CLI?","Create a private repository in the active GitHub CLI account?"):
      op==="upload"?tr("Enviar uma nova cópia criptografada ao repositório selecionado? Guarde a senha separadamente.","Upload an encrypted copy to the selected repository? Store the password separately."):
      tr("Baixar e importar esta cópia para os backups locais? Isso não ativa a restauração.","Download and import this copy into local backups? This does not activate the restore.")))return;
    lock.current=true;setBusy(true);setMessage("");
    try{
      const result=await api.invoke("cloud_backup",{op,repository:(op==="create"||op==="discover")?destination.trim():connected?.name||"",
        repoId:connected?.id??null,backupId:copy,tag,password:(op==="upload"||op==="download")?password:""}) as Reply;
      if(op==="create"||op==="discover"){
        if(typeof result?.repository!=="string"||typeof result?.id!=="number")throw Error();
        setConnected({name:result.repository,id:result.id});setRemote([]);setTag("");
        setMessage(tr("Destino verificado. Consulte os backups disponíveis.","Destination verified. List available backups."));
      }else if(op==="list"){
        if(!Array.isArray(result?.rows))throw Error();
        setRemote(result.rows);setTag(result.rows[0]?.tag||"");
        setMessage(tr("Lista atualizada. São exibidas até 100 cópias.","List refreshed. Up to 100 copies are shown."));
      }else if(op==="upload"){
        setMessage(tr("Cópia enviada e conferida na nuvem.","Copy uploaded and verified in the cloud."));
      }else{
        setMessage(tr("Cópia importada. Abra Backup local para verificar a compatibilidade e, se desejar, restaurar.","Copy imported. Open Local backup to check compatibility and optionally restore."));
        await localCopies();
      }
    }catch(e){
      const errors:Record<string,string>={
        cloud_destination:tr("O destino não pôde ser confirmado como privado e autorizado.","The destination could not be confirmed as private and authorized."),
        cloud_copy_exists:tr("Esta cópia já existe nos backups locais; nenhuma cópia foi substituída.","This copy already exists locally; no copy was replaced."),
        busy:tr("Outra operação está em andamento.","Another operation is in progress."),
        selection:tr("Confira o destino, a cópia e a senha informados.","Check the destination, copy and password."),
      };
      setMessage(errors[String(e)]||tr("Operação não concluída. Confira GitHub, GnuPG, conexão, senha e integridade da cópia.","Operation failed. Check GitHub, GnuPG, connection, password and copy integrity."));
    }finally{
      if(op==="upload"||op==="download"){setPassword("");setConfirmation("");}
      lock.current=false;setBusy(false);
    }
  }
  const button=(op:string,label:string,off=false)=><button type="button" disabled={busy||off} onClick={()=>void run(op)}>{label}</button>;
  return <>
    <button className="link" disabled={disabled} onClick={()=>{modal.current?.showModal();void localCopies();}}>{tr("Backup em nuvem","Cloud backup")}</button>
    <dialog ref={modal} className="ds-backups" aria-label={tr("Backup em nuvem","Cloud backup")} onCancel={e=>{if(busy)e.preventDefault();}}>
      <h2>{tr("Backup em nuvem","Cloud backup")}</h2>
      <p>{tr("As cópias podem conter conversas e credenciais. São criptografadas antes do envio. Guarde a senha de recuperação separadamente; sem ela a cópia não poderá ser recuperada.","Copies may contain chats and credentials. They are encrypted before upload. Store the recovery password separately; without it the copy cannot be recovered.")}</p>
      <p>{tr("Conecte sua conta em Conectar com GitHub antes de continuar. O GitHub CLI e o GnuPG são necessários.","Connect your account in Connect to GitHub first. GitHub CLI and GnuPG are required.")}</p>
      <label>{tr("Repositório existente (dono/nome) ou nome para criar","Existing repository (owner/name) or new name")}
        <input value={destination} maxLength={140} disabled={busy} onChange={e=>{setDestination(e.target.value);setConnected(undefined);setRemote([]);}}/>
      </label>
      <div className="ds-workspace-actions">{button("discover",tr("Localizar destino","Find destination"),!destination.trim())}{button("create",tr("Criar repositório privado","Create private repository"),!destination.trim())}</div>
      {connected && <>
        <p><strong>{tr("Destino verificado","Verified destination")}: {connected.name}</strong></p>
        <div className="ds-workspace-actions">{button("list",tr("Listar cópias na nuvem","List cloud copies"))}</div>
        <label>{tr("Cópia local para enviar","Local copy to upload")}<select value={copy} disabled={busy} onChange={e=>setCopy(e.target.value)}>
          <option value="">{tr("Selecione","Select")}</option>{local.map(x=><option key={x.id} value={x.id}>{x.created} · {x.version} · {x.id.slice(0,6)}</option>)}
        </select></label>
        <label>{tr("Cópia na nuvem para baixar","Cloud copy to download")}<select value={tag} disabled={busy} onChange={e=>setTag(e.target.value)}>
          <option value="">{tr("Selecione","Select")}</option>{remote.map(x=><option key={x.tag} value={x.tag}>{x.created} · {x.tag.slice(-6)}</option>)}
        </select></label>
        <label>{tr("Senha de recuperação","Recovery password")}<input type="password" autoComplete="new-password" value={password} disabled={busy} onChange={e=>setPassword(e.target.value)}/></label>
        <label>{tr("Confirme a senha para enviar","Confirm password for upload")}<input type="password" autoComplete="new-password" value={confirmation} disabled={busy} onChange={e=>setConfirmation(e.target.value)}/></label>
        <div className="ds-workspace-actions">{button("upload",tr("Enviar cópia criptografada","Upload encrypted copy"),!copy)}{button("download",tr("Baixar para backup local","Download to local backups"),!tag)}</div>
      </>}
      <p role="status">{busy?tr("Operação em andamento. Mantenha esta janela aberta.","Working. Keep this window open."):message}</p>
      <button type="button" disabled={busy} onClick={()=>{setPassword("");setConfirmation("");modal.current?.close();}}>{tr("Fechar","Close")}</button>
    </dialog>
  </>;
}
