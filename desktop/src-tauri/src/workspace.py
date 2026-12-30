"""Runs in the unprivileged batch interpreter. No shell, model calls or credentials in IPC."""
import http.client


STACK = {'gateway','bridge','adaptive','skills','control-room','openclaw','node','npm','venv','python3','git'}
SKILL = 'adaptive-orchestrator-bridge'
GATE = 'openclaw-gateway.service'
ROOM = 'adaptive-control-room.service'
# Reproducible snapshots. User checkouts never run directly.
SNAPSHOTS = {'control-room': '496d188e1657d67865142ff3e69163e1b1360e5bdb3d9ddb7891fa0df96cd57c', 'skills': '933f6b3a321cea2691074791f8f919c5dc277be28f455d34d546b562f17246e3', 'adaptive': '58a9355d68bb8d7ecd559ed909fb1c19560480f5c616ab8e3909ccb2ca717a8a'}


ADAPTIVE_212='54bf0baf3806985308cbbad32b52ec65377e5bf347e06c12929b8bd195b46a40'
ADAPTIVE_215='95cb7b066b3ad35b2affac9404f65287f5f8320298719ffb609403e4059c5125'
ADAPTIVE_216_CONTRACT='3fd1c63d474960d3978d41ec22086cc06f2c45c74f1655a45922455a4df9089c'
PINNED = {
    'adaptive': ('4934e64f9fed2e25b4c34314bd8acc44b088a14b','96264916d823ff60b24266a054f5c783151eab801e61f377b89e2705a48f671c'),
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
    if key=="adaptive" and old==ADAPTIVE_215:
        previous=ADAPTIVE_215
    if key=="adaptive" and old==ADAPTIVE_216_CONTRACT:
        previous=old
    upgrade=previous and root.name=='workspace' and old==previous
    saved=root/(key+('-2.15.saved' if previous==ADAPTIVE_215 else '-2.12.saved'))
    if previous==ADAPTIVE_216_CONTRACT:
        saved=root/"adaptive-contract.saved"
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
            gateway_idle()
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
                adaptive_validate_profiles(profile_store(), saved)
                gateway_idle()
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


def legacy_team():
    # Preserve existing projects and their distinct review identity.
    cfg=HOME/'.openclaw/openclaw.json'
    if not cfg.exists():
        return stack_root().name=='workspace-2.9'
    try:
        if cfg.resolve()!=cfg:
            raise Stop('workspace_existing')
        entries=json.loads(cfg.read_text())['agents']['entries']
        return 'executor' in entries or 'reviewer' in entries
    except (KeyError,TypeError,ValueError,OSError):
        raise Stop('workspace_existing')


def equilibrium_agents(legacy=None):
    if legacy is None:
        legacy=legacy_team()
    def entry(name,folder,effort):
        return dict(identity={'name':name},workspace=str(HOME/'.openclaw'/folder),
                    model={'primary':ASTRA,'fallbacks':[]},thinkingDefault=effort,
                    fastModeDefault=False,subagents={'model':ASTRA,'thinking':'low'})
    reviewer=entry('Revisor','workspace-reviewer','medium')
    reviewer.update(tools={'allow':['read'],'deny':['group:runtime','write','edit','apply_patch',
                           'sessions_spawn','sessions_send','subagents','gateway','cron','browser'],
                           'elevated':{'enabled':False}},subagents={'allowAgents':[]},skills=[])
    agents={'ownership':'explicit','defaults':{'systemAgent':{'agentId':'main'},'authInheritance':{'agentId':'main'},'skipBootstrap':True,'subagents':{'maxConcurrent':3,'maxChildrenPerAgent':3,
                         'model':ASTRA,'thinking':'low'},'model':{'primary':ASTRA,'fallbacks':[]}},
            'entries':{'main':entry('Orquestrador','workspace','medium'),
                       'reviewer':reviewer,'executor':entry('Executor','workspace-executor','low')}}
    if not legacy:
        agents['entries']={'main':agents['entries']['main']}
        agents['defaults']['subagents']['maxSpawnDepth']=1
    return agents


MAIN_POLICY_215="""# Política permanente de orquestração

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

LEGACY_POLICY=MAIN_POLICY_215.split("O chat usa GPT-6.3")[0]+"""Respeite a sessão do OpenClaw e as rotas do projeto no Adaptive, inclusive
a revisão independente e o limite de três executores. Selecione skills pela
necessidade. Para descoberta use project-discovery. Para esclarecer requisitos
consulte grill-with-docs quando houver documentação ou grill-me para entrevista,
com grilling quando pertinente. Evite repetir perguntas já respondidas.
Considere domain-modeling, software-architecture, documentation-governance e
work-decomposition antes de delegar, apenas quando úteis. Nunca exponha
credenciais. Relate testes, falhas e evidências de revisão.
"""

MAIN_POLICY="""# Orquestrador

Você é o único agente permanente. Responda em português do Brasil. Quando
receber uma unidade delegada, cumpra apenas a tarefa atribuída, sem criar
outras sessões ou iniciar o Adaptive. Devolva resultados, fontes, testes e
pendências ao solicitante. Em revisão, apenas leia e relate as evidências.
Respeite o protocolo da unidade do Adaptive quando fornecido.

Para delegar uma pesquisa, execução ou revisão avulsa, use sessions_spawn
com runtime subagent, mode run e contexto isolado, sem indicar agentId.
Executor e Revisor são funções temporárias, nunca contas ou nomes de agentes.
Indique o objetivo, limites, skills relevantes e resultado esperado de cada
subagente. Consulte o SKILL.md pertinente. Use no máximo três subagentes
simultâneos. Aguarde o retorno, confira as evidências e entregue a resposta
consolidada. Preserve credenciais e as decisões reservadas ao usuário.

Para projetos autorizados com acompanhamento, use adaptive-orchestrator-bridge
e seu SKILL.md. Confirme --check-gateway, use o diretório autorizado e a
sessão atual. A opção --agent executor da Bridge identifica uma função
interna do Adaptive. Não a use como agentId. O Adaptive controla dependências,
sessões, revisão e resultados no Control Room. Respeite o perfil salvo.
Não duplique as tarefas pelo sessions_spawn. Retome pelo identificador original.
Para esclarecimentos use grill-with-docs ou grill-me quando pertinente.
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
    policies=[('workspace',LEGACY_POLICY),('workspace-executor',WORKER_POLICY),
                        ('workspace-reviewer','Revisão independente somente leitura. Use read para inspecionar as evidências. Responda no chat. Nunca edite, execute comandos ou delegue. Reprove se faltarem evidências.')]
    for folder,body in (policies if legacy_team() else [('workspace',MAIN_POLICY)]):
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
    consent=('--authorize','--actor','user','--reason','Devstation Beta 2.22 - Perfil Equilibrio')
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


def model_status():
    try:
        data=json.loads(oc('models','status','--agent','main','--json',optional=True,seconds=60) or '{}')
        return data if isinstance(data,dict) and isinstance(data.get('auth'),dict) else {}
    except (ValueError,TypeError):
        return {}


def auth_rows(data,key):
    rows=data.get(key) if isinstance(data,dict) else None
    return [row for row in rows if isinstance(row,dict)] if isinstance(rows,list) else []


def provider_summary(status):
    # Only send provider IDs and fixed method identifiers to the desktop.
    auth=status.get('auth',{})
    oauth=auth.get('oauth',{})
    found={}
    def add(row,method):
        name=row.get('provider')
        if isinstance(name,str) and re.fullmatch('[a-z0-9][a-z0-9_.-]{0,79}',name):
            found.setdefault(name,set()).add(method)
    for row in auth_rows(oauth,'profiles'):
        if row.get('status') in ('ok','static'):
            kind=row.get('type')
            add(row,'oauth' if kind=='oauth' else 'api' if kind in ('api_key','api-key') else 'credential')
    for row in auth_rows(oauth,'providers'):
        if row.get('status') in ('ok','static') and isinstance(row.get('provider'),str) and row['provider'] not in found:
            add(row,'credential')
    for row in auth_rows(auth,'providers'):
        effective=row.get('effective')
        if isinstance(effective,dict) and effective.get('kind')=='profiles':
            counts=row.get('profiles')
            if isinstance(counts,dict) and type(counts.get('apiKey')) is int and counts['apiKey']>0:
                add(row,'api')
        if isinstance(effective,dict) and effective.get('kind') in ('env','models.json'):
            add(row,'environment' if effective['kind']=='env' else 'credential')
    return [{'id':name,'methods':sorted(found[name])} for name in sorted(found)]


def oauth_reference(status=None):
    # Only the bundled Adaptive Equilibrio profile requires this binding.
    status=model_status() if status is None else status
    profiles=[p.get('profileId') for p in auth_rows(status.get('auth',{}).get('oauth'),'profiles')
              if p.get('provider')=='openai' and p.get('type')=='oauth' and p.get('status')=='ok']
    profiles=[ref for ref in profiles if isinstance(ref,str) and re.fullmatch(r'[a-zA-Z0-9_.:@+-]+',ref)]
    if len(profiles)==1:
        return profiles[0]
    if len(profiles)>1:
        path=oauth_env()
        if path.resolve()==path and path.is_file():
            saved=path.read_text()
            return next((ref for ref in profiles if saved==oauth_line(ref)),None)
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


def automatic_reference(status):
    # Never replace an existing binding or choose between credentials.
    dest=oauth_env()
    if dest.resolve()!=dest or dest.exists() or dest.is_symlink():
        return None
    if provider_summary(status)!=[dict(id='openai',methods=['oauth'])]:
        return None
    rows=auth_rows(status.get('auth',{}).get('oauth'),'profiles')
    return oauth_reference(status) if len(rows)==1 else None


def finish_login(automatic=False):
    ref=automatic_reference(model_status()) if automatic else oauth_reference()
    if not ref:
        return False
    if not all(model_available(k) for k in equilibrium_agents()['entries']):
        raise Stop('workspace_model')
    dest=oauth_env()
    if dest.resolve()!=dest or not own_unit(GATE):
        raise Stop('workspace_existing')
    if automatic and dest.exists():
        return False
    if dest.exists() and dest.read_text()==oauth_line(ref):
        return gateway_live()
    if dest.exists() and not re.fullmatch(r'ADAPTIVE_OPENAI_OAUTH_PROFILE=[a-zA-Z0-9_.:@+-]+\n',dest.read_text()):
        raise Stop('workspace_existing')
    with tempfile.TemporaryDirectory(dir=stack_root()) as tmp:
        f=Path(tmp)/'env'
        f.write_text(oauth_line(ref))
        f.chmod(0o600)
        if automatic:
            os.link(f,dest)
        else:
            f.replace(dest)
    try:
        if not user_service('restart',GATE):
            raise Stop('workspace_service')
        wait_service(gateway_live,'workspace_gateway')
    except Stop:
        dest.unlink(missing_ok=True)
        raise
    return True


def valid_team(entries):
    expected=equilibrium_agents()['entries']
    if set(entries)!=set(expected):
        return False
    return entries['reviewer']==expected['reviewer'] if 'reviewer' in expected else (
        entries['main'].get('workspace')==expected['main']['workspace'])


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
            if (not valid_team(existing['agents']['entries']) or
                existing['gateway']['auth']['token']!=ref or
                existing['gateway']['mode']!='local' or existing['gateway']['bind']!='loopback' or
                existing['skills']['entries'][SKILL]['apiKey']!=ref or
                existing['secrets']['providers'][provider]['path']!=str(HOME/'.openclaw/secrets/adaptive-gateway-token.txt') or
                skills not in existing['skills']['load']['extraDirs'] or
                not token.is_file() or token.stat().st_mode & 0o077):
                raise Stop('workspace_existing')
        except (ValueError,KeyError,TypeError):
            raise Stop('workspace_existing')
        policy=base/'workspace/AGENTS.md'
        if (not staged and managed_equilibrium() and policy.resolve()==policy
                and policy.is_file() and policy.read_text()==MAIN_POLICY_215):
            with tempfile.TemporaryDirectory(dir=policy.parent) as tmp:
                updated=Path(tmp)/'AGENTS.md'
                updated.write_text(LEGACY_POLICY if legacy_team() else MAIN_POLICY)
                updated.chmod(0o600)
                if policy.read_text()==MAIN_POLICY_215:
                    updated.replace(policy)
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


def connected(status=None):
    status=model_status() if status is None else status
    if managed_equilibrium():
        if 'active_profile' in globals() and active_profile()!='equilibrio':
            return profile_ready()
        ref=oauth_reference(status)
        f=oauth_env()
        return bool(ref and f.resolve()==f and f.is_file() and f.read_text()==oauth_line(ref)
                    and all(model_available(k) for k in equilibrium_agents()['entries']))
    default=status.get('defaultModel')
    return isinstance(default,str) and any(row['id']==default.split('/')[0] for row in provider_summary(status))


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


def single_source(root, target):
    # The checkout, active projects and prior engines stay untouched.
    def ignore(folder, names):
        return {'.venv','.ready','build','__pycache__','.pytest_cache','adaptive_ai_orchestrator.egg-info'}
    shutil.copytree(root,target,symlinks=True,ignore=ignore)
    if tree_digest(target)!=PINNED['adaptive'][1]:
        raise Stop('workspace_source')
    run('/usr/bin/git','apply','--no-index','-',cwd=target,data=ADAPTIVE_PATCH)


def prepare_engine(root):
    py=root/'.venv/bin/python'
    single=not legacy_team()
    if not engine_ready(root) or (single and not (root/'.venv/single-v1').is_file()):
        if (root/'.venv').is_symlink():
            raise Stop('workspace_python')
        if run('/usr/bin/python3','-I','-c','import sys;sys.exit(sys.version_info<(3,12))',optional=True) is None:
            raise Stop('workspace_python')
        run('/usr/bin/python3','-I','-m','venv',root/'.venv')
        report(task='pip')
        with tempfile.TemporaryDirectory(dir=root.parent) as tmp:
            source=root
            if single:
                source=Path(tmp)/'adaptive'
                single_source(root,source)
            if run(py,'-I','-m','pip','install','--no-input','--disable-pip-version-check',
                   str(source)+'[gateway]',seconds=900,optional=True) is None:
                raise Stop('workspace_python')
        if run(py,'-I','-c','import adaptive_orchestrator, websockets, cryptography',optional=True) is None:
            raise Stop('workspace_python')
        if single:
            (root/'.venv/single-v1').touch(mode=0o600)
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


LEGACY_SKILLS={
    'main': (SKILL,'grill-me','grilling','grill-with-docs','project-discovery',
             'domain-modeling','software-architecture','documentation-governance',
             'engineering-lifecycle','work-decomposition','software-specification'),
    'executor': ('implementation','testing','debugging','code-review','security-review',
                 'investigation','technical-research','web-frontend-design','integration-release'),
    'reviewer': (),
}


TEAM_SKILLS={'main':LEGACY_SKILLS['main']+LEGACY_SKILLS['executor']}


def team_report():
    # Only fixed identifiers leave this check. Never return raw Gateway responses.
    def query(method, params):
        result=json.loads(oc('gateway','call',method,'--expect-url','ws://127.0.0.1:18789',
                             '--params',json.dumps(params),'--json',optional=True,seconds=45) or 'null')
        if not isinstance(result,dict):
            raise ValueError()
        return result

    issues=[]
    try:
        registry=query('agents.list',{})['agents']
        expected=equilibrium_agents()['entries']
        entries=json.loads((HOME/'.openclaw/openclaw.json').read_text())['agents']['entries']
        if not valid_team(entries):
            issues.append('reviewer.permissions')
        for agent,names in (LEGACY_SKILLS if legacy_team() else TEAM_SKILLS).items():
            folder=expected[agent]['workspace']
            matches=[row for row in registry if row.get('id')==agent or row.get('workspace')==folder]
            if (len(matches)!=1 or matches[0].get('id')!=agent
                    or matches[0].get('workspace')!=folder or not (Path(folder)/'AGENTS.md').is_file()):
                issues.append(agent)
                continue
            status=query('skills.status',{'agentId':agent})
            rows=status['skills']
            if (status.get('agentId')!=agent or status.get('workspaceDir')!=folder
                    or not isinstance(rows,list) or not rows):
                issues.append(agent+'.skills')
                continue
            if agent=='reviewer' and any(row.get('modelVisible') is True and
                    row.get('blockedByAgentFilter') is not True for row in rows):
                issues.append('reviewer.skills')
            for name in names:
                path=stack_root()/REPOS['skills']/name/'SKILL.md'
                found=[row for row in rows if row.get('name')==name]
                if (len(found)!=1 or not path.is_file() or path.resolve()!=path
                        or found[0].get('filePath')!=str(path)
                        or found[0].get('eligible') is not True or found[0].get('modelVisible') is not True
                        or any(found[0].get(flag) for flag in ('disabled','blockedByAllowlist',
                                                               'blockedByAgentFilter','platformIncompatible'))):
                    issues.append(agent+'.'+name)
    except (ValueError,TypeError,AttributeError,KeyError,OSError,RuntimeError,Stop):
        issues.append('gateway')
    return issues


def prepare_bridge():
    report(task='bridge')
    if not engine_ready() or not bridge_live():
        raise Stop('workspace_bridge')
    report(task='team')
    if team_report():
        raise Stop('workspace_team')
    report(task='room')
    configure_unit(ROOM)
    wait_service(room_live,'workspace_room')
    (stack_root()/'integrated').touch()


def diagnostic_report(state):
    root=stack_root()
    def version(cmd):
        match=re.search(r'(?<![0-9])[0-9]{1,4}\.[0-9]{1,3}\.[0-9]{1,4}(?:-[a-z0-9.]+)?',
                        run(cmd,'--version',seconds=15,optional=True) or '')
        return match[0] if match else None
    versions={'OpenClaw':version(BIN/'openclaw'),'Node.js':version(NODE/'bin/node'),
              'GitHub CLI':version('/usr/bin/gh'),
              'Adaptive':None}
    if state['adaptive']:
        versions['Adaptive']='0.5.0'
    for key in ('adaptive','skills','control-room'):
        if (root/REPOS[key]).is_dir() and read_meta(root/(key+'.sha')).strip()==PINNED[key][1]:
            versions['Git · '+key]=PINNED[key][0][:12]
    services={name:dict(configured=own_unit(unit),
                        running=user_service('is-active','--quiet',unit))
              for name,unit in [('gateway',GATE),('room',ROOM)]}
    profile=None
    if state['gateway'] and state['adaptive'] and state['profile']:
        try:
            profile=diagnostic_routes()
        except (Stop,ValueError,TypeError,KeyError,AttributeError,OSError):
            pass
    return dict(versions=versions,services=services,profile=profile)


def workspace_status(account=None):
    root=stack_root()
    gateway=gateway_live()
    try:
        profile=active_profile() if 'active_profile' in globals() else 'equilibrio'
    except (ValueError,KeyError,TypeError,OSError,Stop):
        profile=None
        account=False
    status=model_status() if gateway else {}
    equilibrium=managed_equilibrium() and profile=='equilibrio'
    return dict(profile=profile,gateway=gateway,room=room_live(),bridge=gateway and bridge_live(),
                providers=provider_summary(status) if status else None,
                autoLink=bool(equilibrium and automatic_reference(status)),
                canLink=bool(equilibrium and oauth_reference(status)),
                adaptive=engine_ready(),
                skills=(root/REPOS['skills']/SKILL/'SKILL.md').is_file() and (root.name!='workspace' or read_meta(root/'skills.sha').strip()==PINNED['skills'][1]),
                account=gateway and (connected(status) if account is None else account),equilibrium=equilibrium,cli=(BIN/'openclaw').is_file())


# Compatibility only. Never remove user files, credentials or running jobs.
LEGACY_TIMER='devstation-cloud-213.timer'
LEGACY_UNIT='devstation-cloud-213.service'


def legacy_schedule():
    timer,service=map(unit_path,(LEGACY_TIMER,LEGACY_UNIT))
    if not any(os.path.lexists(f) for f in (timer,service)):
        return 'none'
    try:
        for f in (timer,service):
            if (f.resolve()!=f or not f.is_file() or f.stat().st_uid!=os.getuid()
                    or f.stat().st_size>1024 or f.stat().st_mode & 0o022
                    or os.path.lexists(str(f)+'.d')):
                return 'unknown'
        if timer.read_bytes() not in [
            ('[Unit]\nDescription=DevStation backup schedule\n[Timer]\n'
             f'OnCalendar={freq}\nPersistent=true\n[Install]\nWantedBy=timers.target\n').encode()
            for freq in ('daily','weekly')]:
            return 'unknown'
        if service.read_bytes() not in [
            ('[Unit]\nDescription=DevStation encrypted OpenClaw backup\n'
             f'ConditionFileIsExecutable={binary}\n[Service]\nType=oneshot\n'
             f'UMask=0077\nExecStart={binary} --cloud-due\n').encode()
            for binary in ('/usr/lib/devstation/beta-2-13/desktop',
                           '/usr/lib/devstation/beta-2-14/desktop',
                           '/usr/lib/devstation/beta-2-15/desktop')]:
            return 'unknown'
        info=run('/usr/bin/systemctl','--user','show',LEGACY_TIMER,
                 '--property=FragmentPath,DropInPaths,ActiveState,UnitFileState',optional=True)
        fields=dict(line.split('=',1) for line in (info or '').splitlines() if '=' in line)
        if fields.get('FragmentPath')!=str(timer) or fields.get('DropInPaths')!='':
            return 'unknown'
        if fields.get('UnitFileState')=='disabled' and fields.get('ActiveState')=='inactive':
            return 'off'
        if fields.get('UnitFileState') in ('enabled','disabled') and fields.get('ActiveState') in ('active','inactive'):
            return 'enabled'
    except (RuntimeError,OSError,Stop):
        pass
    return 'unknown'


def workspace_action(action):
    if os.geteuid()==0:
        raise Stop('workspace_missing')
    if action=='legacy-status':
        return legacy_schedule()
    if action=='legacy-disable':
        with (DATA/'batch.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            if (legacy_schedule()!='enabled' or not user_service('disable','--now',LEGACY_TIMER)
                    or legacy_schedule()!='off'):
                raise Stop('workspace_service')
        return 'off'
    if not stack_root().is_dir():
        raise Stop('workspace_missing')
    if action in ('status','verify'):
        result=workspace_status()
        if action=='verify':
            result['teamIssues']=team_report() if result['gateway'] else ['gateway']
            result['skills']=result['skills'] and not result['teamIssues']
            result['diagnostic']=diagnostic_report(result)
        return result
    with (DATA/'batch.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if action=='guided-link':
            if not (gateway_live() and engine_ready() and managed_equilibrium()
                    and active_profile()=='equilibrio' and own_unit(GATE)
                    and finish_login(automatic=True)):
                raise Stop('workspace_model')
            return workspace_action('verify')
        if action=='link-adaptive':
            if not managed_equilibrium() or not own_unit(GATE) or not finish_login():
                raise Stop('workspace_model')
            return workspace_status(True)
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
        elif action in DASHBOARD_ROUTES:
            if not gateway_live():
                raise Stop('workspace_gateway')
            open_dashboard(action)
            return True
        elif action=='room':
            if room_live():
                launch(['/usr/bin/xdg-open','http://127.0.0.1:8787'])
            else:
                raise Stop('workspace_room')
            return True
        else:
            raise Stop('selection')
        return workspace_status()


DASHBOARD_ROUTES={'open':'/','settings':'/settings/agents',
                  'open-providers':'/settings/model-providers?connect=1'}


def dashboard_link(action):
    from urllib.parse import urlsplit,parse_qs,urlencode
    if action not in DASHBOARD_ROUTES:
        raise Stop('selection')
    raw=oc('dashboard','--json','--browser-only',seconds=40,optional=True)
    try:
        data=json.loads(raw)
        link=urlsplit(data['browserUrl'])
        fields=parse_qs(link.fragment,strict_parsing=True,max_num_fields=3)
        if (link.scheme!='http' or link.netloc!='127.0.0.1:18789' or link.path not in ('','/')
                or link.query or data.get('tokenIncluded')
                or set(fields)!={'bootstrapToken','bootstrapProfile','gatewayUrl'}
                or fields['gatewayUrl'][0] not in ('ws://127.0.0.1:18789','ws://127.0.0.1:18789/')
                or data['browserBootstrapExpiresAtMs']<=time.time()*1000):
            raise ValueError()
        return 'http://127.0.0.1:18789'+DASHBOARD_ROUTES[action]+'#'+urlencode(fields,doseq=True)
    except (TypeError,KeyError,ValueError,AttributeError):
        raise Stop('workspace_pairing') from None


def open_dashboard(action):
    # Only the private document path reaches the desktop launcher. The
    # one-time fragment must never enter argv, logs, clipboard or Tauri IPC.
    import html
    url=dashboard_link(action)
    folder=None
    try:
        folder=Path(tempfile.mkdtemp(prefix='openclaw-',dir=DATA))
        page=folder/'open.html'
        with os.fdopen(os.open(page,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'w') as f:
            f.write('<!doctype html><meta charset="utf-8"><meta name="referrer" content="no-referrer">'
                    '<meta http-equiv="refresh" content="0;url='+html.escape(url,quote=True)+'">')
        # The batch interpreter exits immediately. Schedule deletion before
        # asking the desktop to open the document, even if the browser fails.
        launch(['/usr/bin/python3','-I','-c',
                'import pathlib,sys,time; p=pathlib.Path(sys.argv[1]); time.sleep(60); p.unlink(missing_ok=True); p.parent.rmdir()',
                str(page)])
        if run('/usr/bin/xdg-open',page.as_uri(),seconds=15,optional=True) is None:
            raise Stop('workspace_browser')
    except (OSError,Stop):
        if folder:
            shutil.rmtree(folder,ignore_errors=True)
        raise Stop('workspace_browser') from None


def launch(argv):
    subprocess.Popen(argv,env=ENV,cwd=HOME,start_new_session=True,stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)


def gateway_idle():
    for process in Path('/proc').glob('[0-9]*'):
        try:
            if process.stat().st_uid!=os.getuid():
                continue
            argv=(process/'cmdline').read_bytes().split(b'\0')
            if any(arg in (b'adaptive_orchestrator',b'adaptive-orchestrator') or arg.endswith((b'/adaptive-orchestrator',
                       b'/adaptive-orchestrator-bridge/scripts/invoke.py',
                       b'/adaptive_bridge.py',b'/adaptive-orchestrator-bridge')) for arg in argv):
                raise Stop('backup_busy')
        except (FileNotFoundError,ProcessLookupError):
            continue


def gateway_rpc(method,params):
    raw=oc('gateway','call','gateway.suspend.'+method,'--params',json.dumps(params),'--json',seconds=35,optional=True)
    try:
        result=json.loads(raw or 'null')
        if isinstance(result,dict):
            return result
    except ValueError:
        pass
    raise Stop('workspace_gateway')


def gateway_start(room):
    if not user_service('start',GATE):
        raise Stop('workspace_service')
    wait_service(gateway_live,'workspace_gateway')
    if room:
        if not user_service('start',ROOM):
            raise Stop('workspace_service')
        wait_service(room_live,'workspace_room')


def gateway_stop(room):
    for name in ([ROOM,GATE] if room else [GATE]):
        if not user_service('stop',name) or run('/usr/bin/systemctl','--user','show',name,
                '--property=ActiveState','--value',optional=True)!='inactive':
            raise Stop('workspace_service')
