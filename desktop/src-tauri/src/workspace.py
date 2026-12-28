"""Runs in the unprivileged batch interpreter. No shell, model calls or credentials in IPC."""
import http.client


STACK = {'gateway','bridge','adaptive','skills','control-room','openclaw','node','npm','venv','python3','git'}
SKILL = 'adaptive-orchestrator-bridge'
GATE = 'openclaw-gateway.service'
ROOM = 'adaptive-control-room.service'
# Reproducible snapshots. User checkouts never run directly.
SNAPSHOTS = {'control-room': '496d188e1657d67865142ff3e69163e1b1360e5bdb3d9ddb7891fa0df96cd57c', 'skills': '933f6b3a321cea2691074791f8f919c5dc277be28f455d34d546b562f17246e3', 'adaptive': '58a9355d68bb8d7ecd559ed909fb1c19560480f5c616ab8e3909ccb2ca717a8a'}


ADAPTIVE_212='54bf0baf3806985308cbbad32b52ec65377e5bf347e06c12929b8bd195b46a40'
PINNED = {
    'adaptive': ('2c1bf5b2d078ff06e6cedb155ca92b3372a2e477','95cb7b066b3ad35b2affac9404f65287f5f8320298719ffb609403e4059c5125'),
    'skills': ('d7d8a589879baccbd4aecbfa266b6e2f6a0b6303','4b7427b1a54baa429d9aac44dae887d9784159c4fb7bfc2fae1bb9f88b6e851a'),
    'control-room': ('38991c34740c2c01fc24a339e107c26455052a98',SNAPSHOTS['control-room']),
}


def tree_digest(root):
    digest = hashlib.sha256()
    for path in sorted(root.rglob('*')):
        if path.is_symlink():
            raise Stop('workspace_source')
        if path.is_dir():
            continue
        if not path.is_file():
            raise Stop('workspace_source')
        digest.update(str(path.relative_to(root)).encode()+b'\0')
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


SKILLS_212='da90de30315a9f9de47dcfaf944309db3337f84f67dca9124c439403d2e6dac1'


def exchange_directories(dest, saved):
    # Linux renameat2 keeps the live directory present even if interrupted.
    import ctypes
    exchange=getattr(ctypes.CDLL(None),'renameat2',None)
    if not exchange or exchange(-100,os.fsencode(dest),-100,os.fsencode(saved),2):
        raise Stop('workspace_source')


def write_snapshot_marker(marker, digest):
    with tempfile.TemporaryDirectory(dir=marker.parent) as tmp:
        path=Path(tmp)/'digest'
        path.write_text(digest)
        path.replace(marker)


def snapshot(key):
    root = stack_root()
    root.mkdir(mode=0o700, exist_ok=True, parents=True)
    if root.resolve()!=root:
        raise Stop('storage')
    revision,digest=PINNED[key]
    if root.name=='workspace-2.9':
        digest=SNAPSHOTS[key]
    dest = root/REPOS[key]
    marker = root/(key+'.sha')
    if marker.is_symlink() or dest.is_symlink():
        raise Stop('workspace_source')
    old=marker.read_text() if marker.is_file() else None
    previous={'skills':SKILLS_212,'adaptive':ADAPTIVE_212}.get(key)
    upgrade=previous and root.name=='workspace' and old==previous
    saved=root/(key+'-2.12.saved')
    def source_digest(folder):
        if key!='adaptive':
            return tree_digest(folder)
        # Generated files stay with their runtime. Do not follow venv symlinks.
        with tempfile.TemporaryDirectory(dir=root) as check:
            def generated(parent, names):
                skip={'__pycache__','.pytest_cache'}
                if Path(parent)==folder:
                    skip.update({'.venv','.ready','build'})
                if Path(parent)==folder/'src':
                    skip.add('adaptive_ai_orchestrator.egg-info')
                return skip
            clean=Path(check)/'src'
            shutil.copytree(folder,clean,symlinks=True,ignore=generated)
            return tree_digest(clean)
    if dest.is_dir() and old==digest:
        return dest
    if upgrade:
        if key=="adaptive":
            backup_idle()
        if not dest.is_dir() or saved.is_symlink():
            raise Stop('workspace_source')
        live=source_digest(dest)
        if live==digest and saved.is_dir() and source_digest(saved)==previous:
            write_snapshot_marker(marker,digest)
            return dest
        if live!=previous or (saved.exists() and
                (not saved.is_dir() or source_digest(saved)!=digest)):
            raise Stop('workspace_source')
    elif os.path.lexists(dest):
        if old is None and dest.is_dir() and source_digest(dest)==digest:
            write_snapshot_marker(marker,digest)
            return dest
        raise Stop('workspace_source')
    src = HOME/'Projetos'/REPOS[key]
    if src.resolve()!=src or (src.exists() and not src.is_dir()):
        raise Stop('workspace_source')
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        copy = Path(tmp)/'source'
        if src.is_dir() and (root.name!='workspace' or not repo_revision(src)):
            shutil.copytree(src,copy,symlinks=True,ignore=shutil.ignore_patterns('.git','.venv','__pycache__','.pytest_cache'))
        if root.name=='workspace' and not copy.exists():
            # Keep the user's checkout untouched when main differs from the tested tree.
            url='https://github.com/oliveiraariel/'+REPOS[key]+'.git'
            checkout=Path(tmp)/'pinned'
            run('/usr/bin/git','init','-q',checkout)
            run('/usr/bin/git','-C',checkout,'fetch','--depth=1',url,revision)
            run('/usr/bin/git','-C',checkout,'checkout','--detach',revision)
            copy=Path(tmp)/'runtime'
            shutil.copytree(checkout,copy,symlinks=True,ignore=shutil.ignore_patterns('.git'))
        if not copy.is_dir() or tree_digest(copy)!=digest:
            raise Stop('workspace_source')
        if upgrade:
            if not saved.exists():
                copy.rename(saved)
            if source_digest(dest)!=previous or source_digest(saved)!=digest:
                raise Stop('workspace_source')
            if key=='adaptive':
                prepare_engine(saved)
                backup_idle()
                if source_digest(saved)!=digest or source_digest(dest)!=previous:
                    raise Stop('workspace_source')
            exchange_directories(dest,saved)
            try:
                write_snapshot_marker(marker,digest)
            except OSError:
                exchange_directories(dest,saved)
                raise
        else:
            copy.rename(dest)
            write_snapshot_marker(marker,digest)
    return dest


def oc(*args, seconds=90, optional=False):
    return run(BIN/'openclaw',*args,seconds=seconds,optional=optional)


def user_service(*args):
    return run('/usr/bin/systemctl','--user',*args,seconds=45,optional=True) is not None


def unit_path(name):
    return HOME/'.config/systemd/user'/name


def unit_contents(name):
    def quote(path):
        s=str(path)
        if any(c in s for c in '\n\r\t'):
            raise Stop('storage')
        return '"'+s.replace('\\','\\\\').replace('"','\\"').replace('%','%%')+'"'
    node=NODE/'bin/node'
    cmd=quote(node)+' '
    if name==GATE:
        cmd+=quote(BIN/'openclaw')+' gateway run --bind loopback --port 18789'
    else:
        cmd+=quote(stack_root()/REPOS['control-room']/'src/server.js')
    path=quote('PATH='+str(node.parent)+':'+str(BIN)+':/usr/local/bin:/usr/bin:/bin')
    extra='Delegate=yes\nDelegateSubgroup=gateway\n' if name==GATE else 'Environment=PORT=8787\n'
    if name==GATE and managed_equilibrium():
        root=stack_root()/REPOS['adaptive']
        for key,val in [('ADAPTIVE_ORCHESTRATOR_ROOT',root),
                        ('ADAPTIVE_ORCHESTRATOR_PYTHON',root/'.venv/bin/python'),
                        ('ARIEL_AGENT_SKILLS_ROOT',stack_root()/REPOS['skills'])]:
            extra+='Environment='+quote(key+'='+str(val))+'\n'
        if stack_root().name=='workspace':
            extra+='Environment=ADAPTIVE_LOCAL_GATEWAY=1\nEnvironment=ADAPTIVE_REVIEW_AGENT=reviewer\n'
        extra+=f'EnvironmentFile=-%h/.local/share/ai-devstation/{stack_root().name}/equilibrio.env\nEnvironment=ADAPTIVE_OPENCLAW_AGENTS_TIMEOUT=60\n'
    return ('# Devstation managed workspace\n[Unit]\nDescription='+name+
            '\nAfter=network.target\n[Service]\nType=simple\nEnvironment='+path+
            '\nEnvironment=DO_NOT_TRACK=1 OPENCLAW_NO_AUTO_UPDATE=1 OPENCLAW_TELEMETRY=0\n'+extra+'ExecStart=:'+cmd+
            '\nRestart=on-failure\nRestartSec=5\n[Install]\nWantedBy=default.target\n')


def own_unit(name):
    f=unit_path(name)
    return f.resolve()==f and f.is_file() and f.read_text()==unit_contents(name)


def check_unit(name):
    f=unit_path(name)
    if f.resolve()!=f or (os.path.lexists(f) and not own_unit(name)):
        raise Stop('workspace_existing')
    if not f.exists() and user_service('cat',name):
        raise Stop('workspace_existing')


def configure_unit(name):
    check_unit(name)
    f=unit_path(name)
    f.parent.mkdir(parents=True,exist_ok=True)
    if not f.exists():
        with f.open('x') as out:
            out.write(unit_contents(name))
    if not (user_service('daemon-reload') and user_service('enable','--now',name)):
        raise Stop('workspace_service')


def remove_unit(name):
    f=unit_path(name)
    if not os.path.lexists(f):
        return
    if not own_unit(name):
        raise Stop('workspace_existing')
    if not user_service('disable','--now',name):
        raise Stop('workspace_service')
    f.unlink()
    if not user_service('daemon-reload'):
        raise Stop('workspace_service')


ASTRA='openai/gpt-6.3-astra'


def equilibrium_agents():
    def entry(name,folder,effort):
        return dict(identity={'name':name},workspace=str(HOME/'.openclaw'/folder),
                    model={'primary':ASTRA,'fallbacks':[]},thinkingDefault=effort,
                    fastModeDefault=False,subagents={'model':ASTRA,'thinking':'low'})
    reviewer=entry('Revisor','workspace-reviewer','medium')
    reviewer.update(tools={'allow':['read'],'deny':['group:runtime','write','edit','apply_patch',
                           'sessions_spawn','sessions_send','subagents','gateway','cron','browser'],
                           'elevated':{'enabled':False}},subagents={'allowAgents':[]},skills=[])
    return {'ownership':'explicit','defaults':{'systemAgent':{'agentId':'main'},'authInheritance':{'agentId':'main'},'skipBootstrap':True,'subagents':{'maxConcurrent':3,'maxChildrenPerAgent':3,
                         'model':ASTRA,'thinking':'low'},'model':{'primary':ASTRA,'fallbacks':[]}},
            'entries':{'main':entry('Orquestrador','workspace','medium'),
                       'reviewer':reviewer,'executor':entry('Executor','workspace-executor','low')}}


MAIN_POLICY="""# Política permanente de orquestração

Você é o Orquestrador principal (main). Converse em português do Brasil.
Esclareça o objetivo e os critérios de aceitação. Responda a consultas sem
iniciar projetos. Respeite pedidos de somente leitura e decisões pendentes.
O usuário solicita o Adaptive AI Orchestrator para projetos de desenvolvimento
autorizados. Use a skill adaptive-orchestrator-bridge, consultando seu SKILL.md.
Para projetos com decomposição, use uma única orquestração com --multi-agent
--agent executor --project-root seguido do caminho absoluto já existente.
Para a admissão, obtenha a chave da sessão atual conforme a Bridge. Nunca
invente a chave ou a exponha na conversa. Confirme a autenticação com
scripts/invoke.py --check-gateway antes de admitir trabalho. Se falhar,
informe o bloqueio sem iniciar o projeto ou revelar credenciais.
Use o perfil persistente equilibrio e os papéis configurados. Omita
--planner-agent e --execution-profile. Nunca replique o agendamento com
subagentes nativos. Acompanhe a mesma execução pelo identificador e pelos
registros do Adaptive e do Control Room. Retome a execução em caso de dúvida.
Não inicie projetos duplicados nem delegue o mesmo arquivo em paralelo.
O chat usa GPT-6.3 Astra Médio. Planejamento interno e execução comum usam
Baixo. O limite é de três executores por orquestração, incluindo o especialista.
Deixe o motor gerir reposição, recuperação especializada, fallback direto e
revisão independente em Médio. Não use Alto, não troque modelos nem contorne
limites de conta. Não exponha credenciais. Informe resultados, testes, falhas
e evidências de revisão antes de declarar uma entrega concluída.
"""

WORKER_POLICY="""# Política permanente do Executor

Você é o executor delegado do Adaptive AI Orchestrator. Trabalhe exclusivamente
na unidade e no projeto recebidos, respeitando dependências, arquivos permitidos,
critérios de aceitação e trabalho dos demais agentes. Consulte as skills
pertinentes. Não inicie novas orquestrações nem delegue a outros agentes.
Execute os testes pertinentes e relate alterações, resultados e bloqueios.
Nunca revele credenciais. Não altere perfis, esforço ou modelo.
Na recuperação especializada, investigue a falha e preserve o trabalho aceito.
Na revisão final independente, não edite arquivos. Examine requisitos, testes
e evidências. Só em caso de aprovação efetiva registre a marca exigida pelo
Adaptive. Se reprovar, apresente as causas e as evidências.
"""


def managed_equilibrium():
    return (stack_root()/'equilibrio.enabled').is_file()


def install_policies():
    for folder,body in [('workspace',MAIN_POLICY),('workspace-executor',WORKER_POLICY),
                        ('workspace-reviewer','Revisão independente somente leitura. Use read para inspecionar as evidências. Responda no chat. Nunca edite, execute comandos ou delegue. Reprove se faltarem evidências.')]:
        f=HOME/'.openclaw'/folder/'AGENTS.md'
        if f.resolve()!=f or (f.exists() and (not f.is_file() or f.read_text()!=body)):
            raise Stop('workspace_existing')
        f.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        if not f.exists():
            with f.open('x') as out:
                os.fchmod(out.fileno(),0o600)
                out.write(body)


def configure_equilibrium():
    settings=HOME/'.config/adaptive-ai-orchestrator'
    cli=BIN/'adaptive-orchestrator'
    def call(*args):
        try:
            return json.loads(run(cli,*args,optional=True,seconds=100) or 'null') or {}
        except ValueError:
            raise Stop('workspace_config')
    consent=('--authorize','--actor','user','--reason','Devstation Beta 2.13 - Perfil Equilibrio')
    for name,command,options in [
        ('agent-role-selection.json','agent-roles',('--planner','main','--worker','executor')),
        ('execution-profile-selection.json','execution-profile',('equilibrio',))]:
        path=settings/name
        if path.resolve()!=path:
            raise Stop('workspace_existing')
        if not path.exists() and not call(command,'set-default',*options,*consent):
            raise Stop('workspace_config')
    roles=call('agent-roles','default')
    profile=call('execution-profile','default')
    spec=call('execution-profile','show','equilibrio')
    if (roles.get('planner')!='main' or roles.get('worker')!='executor'
        or profile.get('default')!='equilibrio' or profile.get('require_authorized_override') is not True
        or spec.get('max_concurrency')!=3 or spec.get('worker_stall_overflow_slots')!=0
        or any(spec.get(k+'_model')!=ASTRA or spec.get(k+'_thinking')!='low' for k in ('planner','worker'))):
        raise Stop('workspace_config')


def oauth_reference():
    try:
        status=json.loads(oc('models','status','--agent','main','--json',optional=True,seconds=60) or '{}')
        profiles=[p['profileId'] for p in status['auth']['oauth']['profiles']
                  if p.get('provider')=='openai' and p.get('type')=='oauth' and p.get('status')=='ok']
        if len(profiles)==1 and re.fullmatch(r'[a-zA-Z0-9_.:@+-]+',profiles[0]):
            return profiles[0]
    except (KeyError,ValueError,AttributeError,TypeError):
        pass
    return None


def model_available(agent):
    try:
        models=json.loads(oc('models','list','--agent',agent,'--provider','openai','--json',
                            optional=True,seconds=60) or '{}')['models']
        return any(m.get('key')==ASTRA and m.get('available') is True for m in models)
    except (KeyError,ValueError,AttributeError,TypeError):
        return False


def oauth_env():
    return stack_root()/'equilibrio.env'


def oauth_line(ref):
    return 'ADAPTIVE_OPENAI_OAUTH_PROFILE='+ref+'\n'


def finish_login():
    ref=oauth_reference()
    if not ref:
        return False
    if not all(model_available(k) for k in ('main','executor','reviewer')):
        raise Stop('workspace_model')
    dest=oauth_env()
    if dest.resolve()!=dest or not own_unit(GATE):
        raise Stop('workspace_existing')
    if dest.exists() and dest.read_text()==oauth_line(ref):
        return gateway_live()
    if dest.exists() and not re.fullmatch(r'ADAPTIVE_OPENAI_OAUTH_PROFILE=[a-zA-Z0-9_.:@+-]+\n',dest.read_text()):
        raise Stop('workspace_existing')
    with tempfile.TemporaryDirectory(dir=stack_root()) as tmp:
        f=Path(tmp)/'env'
        f.write_text(oauth_line(ref))
        f.chmod(0o600)
        f.replace(dest)
    try:
        if not user_service('restart',GATE):
            raise Stop('workspace_service')
        wait_service(gateway_live,'workspace_gateway')
    except Stop:
        dest.unlink(missing_ok=True)
        raise
    return True


def gateway_config(staged=None):
    base=staged or HOME/'.openclaw'
    cfg=base/'openclaw.json'
    token=base/'secrets/adaptive-gateway-token.txt'
    if cfg.resolve()!=cfg or token.resolve()!=token:
        raise Stop('workspace_existing')
    provider='adaptive_gateway_file'
    ref={'source':'file','provider':provider,'id':'value'}
    skills=str(stack_root()/REPOS['skills'])
    if cfg.exists():
        try:
            existing=json.loads(cfg.read_text())
            if (existing.get('agents',{}).get('entries',{}).get('reviewer')!=equilibrium_agents()['entries']['reviewer'] or
                existing['gateway']['auth']['token']!=ref or
                existing['gateway']['mode']!='local' or existing['gateway']['bind']!='loopback' or
                existing['skills']['entries'][SKILL]['apiKey']!=ref or
                existing['secrets']['providers'][provider]['path']!=str(HOME/'.openclaw/secrets/adaptive-gateway-token.txt') or
                skills not in existing['skills']['load']['extraDirs'] or
                not token.is_file() or token.stat().st_mode & 0o077):
                raise Stop('workspace_existing')
        except (ValueError,KeyError,TypeError):
            raise Stop('workspace_existing')
        return
    if staged or unit_path(GATE).exists() or os.path.lexists(oauth_env()):
        raise Stop('workspace_existing')
    install_policies()
    (stack_root()/'equilibrio.enabled').touch(mode=0o600)
    token.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    if not token.exists():
        with token.open('x') as out:
            os.fchmod(out.fileno(),0o600)
            out.write(secrets.token_urlsafe(48))
    if not token.is_file() or token.stat().st_mode & 0o077 or not token.stat().st_size:
        raise Stop('storage')
    config={'gateway':{'mode':'local','bind':'loopback','port':18789,
                       'auth':{'mode':'token','token':ref}},
            'agents':equilibrium_agents(),
            'secrets':{'providers':{provider:{'source':'file','path':str(token),'mode':'singleValue'}}},
            'skills':{'load':{'extraDirs':[skills]},'entries':{SKILL:{'enabled':True,'apiKey':ref}}}}
    with cfg.open('x') as out:
        os.fchmod(out.fileno(),0o600)
        json.dump(config,out,indent=2)


def gateway_live():
    if not own_unit(GATE) or not user_service('is-active','--quiet',GATE):
        return False
    try:
        return json.loads(oc('health','--json',optional=True,seconds=25) or '{}').get('ok') is True
    except (ValueError,AttributeError):
        return False


def room_live():
    if not own_unit(ROOM) or not user_service('is-active','--quiet',ROOM):
        return False
    conn=http.client.HTTPConnection('127.0.0.1',8787,timeout=2)
    try:
        conn.request('GET','/api/health')
        response=conn.getresponse()
        return response.status==200 and json.loads(response.read(16384)).get('ok') is True
    except (OSError,http.client.HTTPException,ValueError,AttributeError):
        return False
    finally:
        conn.close()


def authenticated_bridge():
    if stack_root().name=='workspace-2.9':
        # The historical Bridge lacks the read-only check. Never pass it unknown flags.
        return False
    root=stack_root()/REPOS['adaptive']
    skills=stack_root()/REPOS['skills']
    py=root/'.venv/bin/python'
    flags=dict(ADAPTIVE_LOCAL_GATEWAY='1',ADAPTIVE_ORCHESTRATOR_ROOT=str(root),
               ADAPTIVE_ORCHESTRATOR_PYTHON=str(py),ARIEL_AGENT_SKILLS_ROOT=str(skills),
               OPENCLAW_GATEWAY_URL='ws://127.0.0.1:18789',PYTHONSAFEPATH='1')
    result=run(py,'-I',skills/SKILL/'scripts/invoke.py','--check-gateway',
               seconds=30,optional=True,extra_env=flags)
    return json.loads(result or '{}').get('gateway_authenticated') is True


def bridge_live():
    try:
        info=json.loads(oc('skills','info',SKILL,'--agent','main','--json',optional=True) or '{}')
        return info.get('name')==SKILL and info.get('eligible') is True and not info.get('disabled') and not info.get('blockedByAgentFilter') and not info.get('blockedByAllowlist') and authenticated_bridge()
    except (ValueError,AttributeError):
        return False


def connected():
    if managed_equilibrium():
        if 'active_profile' in globals() and active_profile()!='equilibrio':
            return profile_ready()
        ref=oauth_reference()
        f=oauth_env()
        return bool(ref and f.resolve()==f and f.is_file() and f.read_text()==oauth_line(ref)
                    and all(model_available(k) for k in ('main','executor','reviewer')))
    try:
        status=json.loads(oc('models','status','--json',optional=True) or '{}')
        auth=status['auth']
        provider=status['defaultModel'].split('/')[0]
        return any(p.get('provider')==provider and p.get('status') in ('ok','static')
                   for p in auth['oauth']['providers'])
    except (ValueError,KeyError,TypeError,AttributeError):
        return False


def wait_service(probe,reason):
    deadline=time.monotonic()+75
    while not probe():
        if time.monotonic()>=deadline or stop_requested():
            raise Stop(reason)
        time.sleep(2)


# BEGIN ADAPTIVE CLI
def adaptive_launcher():
    workspace="workspace-2.9"
    options=""
    if (BIN.parent/'share/ai-devstation/workspace').is_dir():
        workspace="workspace"
        options="""export ADAPTIVE_LOCAL_GATEWAY=1
export ADAPTIVE_REVIEW_AGENT=reviewer
unset ADAPTIVE_EXECUTION_PROFILE_SELECTION_FILE
PATH=$(printf '%s' "$PATH" | /usr/bin/awk -v RS=: 'length && !seen[$0]++ {printf "%s%s", sep, $0; sep=":"}')
export PATH
if [ -z "${ADAPTIVE_OPENAI_OAUTH_PROFILE:-}" ] && [ -f "$base/equilibrio.env" ]; then
    IFS= read -r line < "$base/equilibrio.env"
    case "$line" in ADAPTIVE_OPENAI_OAUTH_PROFILE=*) export "$line" ;; esac
fi
"""
    return f"""#!/bin/sh
set -eu
base="$HOME/.local/share/ai-devstation/{workspace}"
{options}""" + """export ADAPTIVE_ORCHESTRATOR_ROOT="$base/adaptive-ai-orchestrator"
export ADAPTIVE_ORCHESTRATOR_PYTHON="$ADAPTIVE_ORCHESTRATOR_ROOT/.venv/bin/python"
export ARIEL_AGENT_SKILLS_ROOT="$base/ariel-agent-skills"
""" + ("""profile="$HOME/.config/adaptive-ai-orchestrator/equilibrio-0.5.0.json"
if [ -z "${ADAPTIVE_EXECUTION_PROFILE_SELECTION_FILE:-}" ] && [ -f "$profile" ]; then
    export ADAPTIVE_EXECUTION_PROFILE_SELECTION_FILE="$profile"
fi
""" if workspace=="workspace-2.9" else "") + """exec "$ADAPTIVE_ORCHESTRATOR_PYTHON" -I -m adaptive_orchestrator "$@"
"""


def ensure_adaptive_cli():
    cli = BIN/'adaptive-orchestrator'
    if BIN.resolve()!=BIN:
        raise Stop('storage')
    if os.path.lexists(cli):
        if cli.is_symlink() or not cli.is_file() or cli.read_bytes()!=adaptive_launcher().encode() or not os.access(cli,os.X_OK):
            raise Stop('conflict')
        return
    with tempfile.TemporaryDirectory(dir=BIN) as tmp:
        f=Path(tmp)/'launcher'
        f.write_text(adaptive_launcher())
        f.chmod(0o700)
        os.link(f,cli)
# END ADAPTIVE CLI


def engine_ready(root=None):
    root=root or stack_root()/REPOS['adaptive']
    return ((root/'.ready').is_file() and
            run(root/'.venv/bin/python','-I','-m','adaptive_orchestrator','--version',
                optional=True,seconds=20) == '0.5.0')


def prepare_engine(root):
    py=root/'.venv/bin/python'
    if not engine_ready(root):
        if (root/'.venv').is_symlink():
            raise Stop('workspace_python')
        if run('/usr/bin/python3','-I','-c','import sys;sys.exit(sys.version_info<(3,12))',optional=True) is None:
            raise Stop('workspace_python')
        run('/usr/bin/python3','-I','-m','venv',root/'.venv')
        report(task='pip')
        if run(py,'-I','-m','pip','install','--no-input','--disable-pip-version-check',
               str(root)+'[gateway]',seconds=900,optional=True) is None:
            raise Stop('workspace_python')
        if run(py,'-I','-c','import adaptive_orchestrator, websockets, cryptography',optional=True) is None:
            raise Stop('workspace_python')
        (root/'.ready').touch()
        if not engine_ready(root):
            raise Stop('workspace_python')


def prepare_gateway():
    if not (BIN/'openclaw').is_file() or not (NODE/'bin/node').is_file():
        raise Stop('workspace_cli')
    if not user_service('list-units','--no-pager','--no-legend','--type=service'):
        raise Stop('workspace_service')
    check_unit(GATE)
    check_unit(ROOM)
    report(task='snapshot')
    for key in REPOS:
        snapshot(key)
    report(task='venv')
    root=stack_root()/REPOS['adaptive']
    prepare_engine(root)
    ensure_adaptive_cli()
    report(task='gateway')
    gateway_config()
    if oc('config','validate',optional=True) is None:
        raise Stop('workspace_config')
    if managed_equilibrium():
        ENV['ADAPTIVE_OPENCLAW_AGENTS_TIMEOUT']='60'
        configure_equilibrium()
        if not (stack_root()/'codex.ready').is_file():
            report(task='codex')
            if oc('plugins','install','codex','--accept-capabilities',optional=True,seconds=900) is None:
                raise Stop('workspace_codex')
            if oc('plugins','enable','codex','--accept-capabilities',optional=True,seconds=120) is None:
                raise Stop('workspace_codex')
            (stack_root()/'codex.ready').touch(mode=0o600)
        if oc('config','validate',optional=True) is None:
            raise Stop('workspace_config')
    configure_unit(GATE)
    wait_service(gateway_live,'workspace_gateway')


def prepare_bridge():
    report(task='bridge')
    if not engine_ready() or not bridge_live():
        raise Stop('workspace_bridge')
    report(task='room')
    configure_unit(ROOM)
    wait_service(room_live,'workspace_room')
    (stack_root()/'integrated').touch()


def workspace_status(account=None):
    root=stack_root()
    gateway=gateway_live()
    profile=active_profile() if 'active_profile' in globals() else 'equilibrio'
    return dict(profile=profile,gateway=gateway,room=room_live(),bridge=gateway and bridge_live(),
                adaptive=engine_ready(),
                skills=(root/REPOS['skills']/SKILL/'SKILL.md').is_file() and (root.name!='workspace' or read_meta(root/'skills.sha').strip()==PINNED['skills'][1]),
                account=gateway and (connected() if account is None else account),equilibrium=managed_equilibrium() and profile=='equilibrio',cli=(BIN/'openclaw').is_file())


def history_summary():
    # OpenClaw 2026.12.16 managed layout. Never return paths, keys or transcripts.
    import contextlib
    root=HOME/'.openclaw'
    result=dict(main=0,executor=0,reviewer=0,other=0,archived=0,linked=0,stores=0,
                partial=False,alternate=False,legacy=False)
    for key,expected in [('OPENCLAW_STATE_DIR',root),('OPENCLAW_CONFIG_PATH',root/'openclaw.json')]:
        if ENV.get(key) and Path(ENV[key])!=expected:
            result['alternate']=True
    agents=root/'agents'
    try:
        if agents.resolve()!=agents:
            result['partial']=True
            return result
        if not agents.exists():
            return result
        for folder in agents.iterdir():
            path=folder/'agent/openclaw-agent.sqlite'
            try:
                if path.resolve()!=path:
                    result['partial']=True
                    continue
                if (folder/'sessions/sessions.json').is_file():
                    result['legacy']=True
                if not path.is_file():
                    continue
                with contextlib.closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=0.2)) as db:
                    db.execute('PRAGMA trusted_schema=OFF')
                    db.execute('PRAGMA query_only=ON')
                    count,archived,linked=db.execute(
                        "SELECT count(*),count(archived_at),count(nullif(project_id,'')) FROM session_nodes"
                    ).fetchone()
                result['stores']+=1
                result[folder.name if folder.name in ('main','executor','reviewer') else 'other']+=count
                result['archived']+=archived
                result['linked']+=linked
            except (sqlite3.Error,OSError,RuntimeError):
                result['partial']=True
    except (OSError,RuntimeError):
        result['partial']=True
    return result


def workspace_action(action):
    if action.startswith("remote:") and os.geteuid()!=0:
        return remote_project(action[7:])
    if os.geteuid()==0 or (action!='history' and not stack_root().is_dir()):
        raise Stop('workspace_missing')
    if action=='history':
        return history_summary()
    pending=stack_root()/'login.pending'
    if action=='status' and not (managed_equilibrium() and pending.is_file() and own_unit(GATE)):
        return workspace_status()
    with (DATA/'batch.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if action=='projects' or action.startswith('project-'):
            return project_action(action)
        if action=='providers' or action.startswith(('provider-login:', 'provider-probe:')):
            return provider_action(action)
        if action=='provider-sync':
            if not managed_equilibrium() or not own_unit(GATE):
                raise Stop('workspace_gateway')
            if not finish_login():
                raise Stop('workspace_model')
            pending.unlink(missing_ok=True)
            return workspace_status(True)
        if action=='backups' or action.startswith('backup-'):
            return local_backup(action)
        if action=='status':
            ready=finish_login()
            if ready:
                pending.unlink(missing_ok=True)
            return workspace_status(ready)
        if action=='repair':
            import contextlib
            with contextlib.closing(db()) as con:
                if not all(read_receipt(con,k).get('route')=='OpenClaw' for k in ('bridge','gateway')):
                    raise Stop('workspace_missing')
            prepare_gateway()
            prepare_bridge()
        elif action=='restart':
            for name in (GATE,ROOM):
                if not own_unit(name) or not user_service('restart',name):
                    raise Stop('workspace_service')
            wait_service(gateway_live,'workspace_gateway')
            wait_service(room_live,'workspace_room')
        elif action in ('open','room'):
            if not room_live():
                raise Stop('workspace_room')
            if action=='open':
                if not gateway_live():
                    raise Stop('workspace_gateway')
                launch([str(BIN/'openclaw'),'dashboard'])
            launch(['/usr/bin/xdg-open','http://127.0.0.1:8787'])
            return True
        else:
            raise Stop('selection')
        return workspace_status()


def launch(argv):
    subprocess.Popen(argv,env=ENV,cwd=HOME,start_new_session=True,stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)


def agent_folders():
    # Only the managed layout. Never enumerate arbitrary user paths or transcripts.
    rows=[]
    base=HOME/'.openclaw'
    for role,entry in equilibrium_agents()['entries'].items():
        folder=Path(entry['workspace'])
        present=not base.is_symlink() and not folder.is_symlink() and folder.is_dir()
        rows.append(dict(role=role,folder=folder.name,present=present))
    return rows


def project_folder(name):
    if (not re.fullmatch(r'[\w][\w .()-]{0,119}',name) or name.endswith(' ')
            or name.casefold() in {n.casefold() for n in REPOS.values()}):
        raise Stop('selection')
    return HOME/'Projetos'/name


def project_call(method, **params):
    return provider_json('gateway','call',method,'--expect-url','ws://127.0.0.1:18789',
                         '--params',json.dumps(dict(agentId='main',**params)),
                         '--timeout','30000',timeout=40)


def project_action(action):
    base=HOME/'Projetos'
    if base.is_symlink():
        raise Stop('selection')
    if action=='projects':
        rows=[]
        for folder in base.iterdir() if base.is_dir() else ():
            try:
                project_folder(folder.name)
            except Stop:
                continue
            if not folder.is_symlink() and folder.is_dir():
                rows.append(folder.name)
        return dict(names=sorted(rows,key=str.casefold),agents=agent_folders())
    op,_,name=action.partition(':')
    folder=project_folder(name)
    if op=='project-create':
        try:
            base.mkdir(mode=0o700,exist_ok=True)
            folder.mkdir(mode=0o700)
        except OSError:
            raise Stop('selection')
        return project_action('projects')
    if op not in ('project-new','project-resume') or folder.is_symlink() or not folder.is_dir():
        raise Stop('selection')
    if not managed_equilibrium() or not gateway_live():
        raise Stop('workspace_gateway')
    root=str(folder)
    pattern=r'agent:main:dashboard:([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})'
    if op=='project-new':
        result=project_call('sessions.create',cwd=root)
        entry=result.get('entry')
        if (result.get('ok') is not True or result.get('runStarted') is not False
                or not isinstance(entry,dict) or entry.get('sessionRoot')!=root):
            raise Stop('workspace_gateway')
        match=re.fullmatch(pattern,str(result.get('key')))
    else:
        result=project_call('sessions.list',limit=100)
        if not isinstance(result.get('sessions'),list):
            raise Stop('workspace_gateway')
        candidates=[s for s in provider_rows(result['sessions'])
                    if s.get('spawnedCwd')==root and s.get('workspaceDir')==root
                    and not s.get('archived') and not s.get('incognito')
                    and re.fullmatch(pattern,str(s.get('key')))]
        if not candidates:
            return dict(missing=True)
        latest=max(candidates,key=lambda s:s.get('updatedAt') or 0)
        match=re.fullmatch(pattern,latest['key'])
    if not match:
        raise Stop('workspace_gateway')
    launch(['/usr/bin/xdg-open','http://127.0.0.1:18789/chat/main/dashboard/'+match[1]])
    return dict(opened=True)


def remote_project(payload):
    req=json.loads(payload)
    if isinstance(req,dict) and 'vps' in req:
        return vps_settings(req)
    if not isinstance(req,dict) or not all(isinstance(v,str) for v in req.values()):
        raise Stop('selection')
    saved=vps_read()
    target=req.pop('target',None)
    if (target is not None or saved['mode']!='alias') and target!=vps_target(saved):
        raise Stop('workspace_existing')
    inspect_plan=req=={'check':'subscription'}
    if inspect_plan:
        pass
    elif set(req)=={'job'}:
        if not re.fullmatch('[0-9a-f]{32}',req['job']):
            raise Stop('selection')
    elif (set(req)!={'repo','sha','objective','billing'} or req['billing'] not in ('subscription','metered')
          or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_][A-Za-z0-9_.-]{0,99}',req['repo'])
          or not re.fullmatch('[a-f0-9]{40}',req['sha'])
          or not 0<len(req['objective'].strip())<=3000 or '\0' in req['objective']):
        raise Stop('selection')
    reply=vps_call(saved,req,240 if inspect_plan else 40)
    try:
        result=json.loads(reply or '{}')
        if inspect_plan:
            if result['state'] not in ('chatgpt','claude','plans','unverified'):
                raise ValueError()
            return dict(state=result['state'])
        job=result['job']
        state=result['state']
        if (not re.fullmatch('[a-f0-9]{32}',job) or job!=req.get('job',job)
                or state not in ('checking','unverified','queued','preflight','checkout','session','dispatch','admitted',
                                 'failed','unknown','RUNNING','PAUSED','BLOCKED','PARTIAL',
                                 'RECOVERY_REQUIRED','COMPLETED')):
            raise ValueError()
        return dict(job=job,state=state)
    except (TypeError,ValueError,KeyError):
        raise Stop('workspace_service')


def vps_validate(config):
    import base64
    if not isinstance(config,dict) or set(config)!={'host','port','user','identity','publicKey'} or not all(
            isinstance(v,str) for v in config.values()):
        raise Stop('selection')
    host=config['host']
    if (len(host)>253 or not all(re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?',part)
                                 for part in host.split('.'))
            or not re.fullmatch('[1-9][0-9]{0,4}',config['port']) or int(config['port'])>65535
            or not re.fullmatch('[a-z_][a-z0-9_-]{0,31}',config['user']) or config['user']=='root'
            or not re.fullmatch(r'[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,99}',config['identity'])
            or config['identity'].endswith('.pub')):
        raise Stop('selection')
    parts=config['publicKey'].split()
    if len(parts)<2 or parts[0]!='ssh-ed25519' or not re.fullmatch('[A-Za-z0-9+/]{68}',parts[1]):
        raise Stop('selection')
    raw=base64.b64decode(parts[1],validate=True)
    if not raw.startswith(b'\x00\x00\x00\x0bssh-ed25519\x00\x00\x00\x20'):
        raise Stop('selection')
    return dict(config,publicKey=' '.join(parts[:2]))


def vps_read():
    path=HOME/'.config/devstation/vps.json'
    if path.resolve()!=path or (path.exists() and (
            not path.is_file() or path.stat().st_mode & 0o077 or path.stat().st_size>4096)):
        raise Stop('workspace_existing')
    if not path.exists():
        return {'mode':'alias'}
    saved=json.loads(path.read_text())
    if saved=={'mode':'off'}:
        return saved
    if saved.get('mode')!='vps':
        raise Stop('selection')
    return dict(mode='vps',config=vps_validate(saved['config']))


def vps_target(saved):
    return hashlib.sha256(json.dumps(saved,sort_keys=True).encode()).hexdigest()


def vps_call(saved,req,timeout):
    if saved['mode']=='off':
        raise Stop('workspace_service')
    args=['/usr/bin/ssh','-T','-oBatchMode=yes','-oStrictHostKeyChecking=yes',
          '-oConnectTimeout=10','-oForwardAgent=no','-oClearAllForwardings=yes','-oForwardX11=no']
    with tempfile.TemporaryDirectory() as folder:
        if saved['mode']=='vps':
            c=saved['config']
            key=HOME/'.ssh'/c['identity']
            if (key.resolve()!=key or not key.is_file() or key.stat().st_mode & 0o077
                    or key.stat().st_uid!=os.geteuid()):
                raise Stop('selection')
            pins=Path(folder)/'known_hosts'
            pins.write_text('devstation-vps '+c['publicKey']+'\n')
            args+=['-F','/dev/null','-oHostKeyAlias=devstation-vps','-oHostKeyAlgorithms=ssh-ed25519',
                   '-oGlobalKnownHostsFile=/dev/null','-oUserKnownHostsFile='+str(pins),
                   '-oUpdateHostKeys=no','-oIdentitiesOnly=yes','-oPreferredAuthentications=publickey',
                   '-i',str(key),'-p',c['port'],'-l',c['user'],c['host']]
        else:
            args+=['devstation-cloud']
        return run(*args,'python3 -I ~/.local/bin/adaptive-cloud.py',
                   seconds=timeout,data=json.dumps(req),optional=True)


def vps_settings(req):
    op=req['vps']
    if op=='read':
        saved=vps_read()
        return dict(saved,target=vps_target(saved))
    if op in ('test','activate'):
        saved=dict(mode='vps',config=vps_validate(req.get('config')))
        reply=json.loads(vps_call(saved,{'check':'vps'},65) or '{}')
        names=('tools','repositories','service','gateway','linger')
        checks=reply.get('checks')
        if (reply.get('protocol')!=11 or not isinstance(checks,dict)
                or any(type(checks.get(k))!=bool for k in names)):
            raise Stop('workspace_service')
        if op=='test' or not all(checks[k] for k in names):
            return dict(checks={k:checks[k] for k in names})
    elif op in ('off','alias'):
        saved={'mode':op}
    else:
        raise Stop('selection')
    vps_read()
    path=HOME/'.config/devstation/vps.json'
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    profile_write(path,None if op=='alias' else json.dumps(saved).encode())
    return dict(saved,target=vps_target(saved))
