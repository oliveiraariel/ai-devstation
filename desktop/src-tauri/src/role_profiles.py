"""Desktop half of Adaptive role routes v1. Loaded by the isolated batch interpreter."""
PROFILE_ROLES = ('chat', 'planner', 'worker1', 'worker2', 'worker3', 'specialist', 'direct', 'reviewer')
PROFILE_LEVELS = ('off','minimal','low','medium','high','xhigh','adaptive','max','persistent','ultra')


def profile_dir():
    root = HOME/'.config/adaptive-ai-orchestrator/routes-v1'
    if root.resolve() != root:
        raise Stop('workspace_existing')
    return root


def profile_read(path, default=None):
    if path.resolve() != path or (path.exists() and (
            not path.is_file() or path.stat().st_mode & 0o077 or path.stat().st_size > 500000)):
        raise Stop('workspace_existing')
    return path.read_bytes() if path.exists() else default


def profile_write(path, raw):
    if path.resolve() != path:
        raise Stop('workspace_existing')
    if raw is None:
        path.unlink(missing_ok=True)
        return
    with tempfile.TemporaryDirectory(dir=path.parent) as folder:
        temp = Path(folder)/'next'
        temp.write_bytes(raw)
        temp.chmod(0o600)
        temp.replace(path)


def profile_revision():
    revision = profile_read(profile_dir()/'active', b'equilibrio').decode()
    if revision != 'equilibrio' and not re.fullmatch('[a-f0-9]{64}', revision):
        raise Stop('profile_invalid')
    return revision


def profile_validate(item):
    if (not isinstance(item,dict) or set(item) != {'version','name','purpose','routes'}
            or type(item['version']) is not int or item['version'] != 1
            or not isinstance(item['name'],str) or item['name'] != item['name'].strip()
            or not re.fullmatch(r'[\w][\w .()\-]{0,47}',item['name'])
            or item['purpose'] not in ('general','study','code','research','review')
            or not isinstance(item['routes'],dict) or set(item['routes']) != set(PROFILE_ROLES)):
        raise Stop('profile_invalid')
    for row in item['routes'].values():
        if (not isinstance(row,dict) or set(row) != {'model','thinking'}
                or not isinstance(row['model'],str) or not re.fullmatch(MODEL_PATTERN,row['model'])
                or row['thinking'] not in PROFILE_LEVELS):
            raise Stop('profile_invalid')
    return item


def profile_store():
    saved = json.loads(profile_read(profile_dir()/'profiles.json',b'{}'))
    if not isinstance(saved,dict) or len(saved)>64:
        raise Stop('profile_invalid')
    for key,item in saved.items():
        if not re.fullmatch('[a-f0-9]{32}',key):
            raise Stop('profile_invalid')
        profile_validate(item)
    return saved


def profile_bytes(key, item):
    return json.dumps(dict(version=1,profile=key,routes=item['routes'],authorized=True),
                      sort_keys=True, separators=(',',':')).encode()


def active_profile():
    rev = profile_revision()
    if rev == 'equilibrio':
        return rev
    raw = profile_read(profile_dir()/(rev+'.json'))
    if not raw or hashlib.sha256(raw).hexdigest() != rev:
        raise Stop('profile_invalid')
    key = json.loads(raw)['profile']
    store = profile_store()
    if key not in store or raw != profile_bytes(key,store[key]):
        raise Stop('profile_invalid')
    return key


def profile_default():
    return dict(version=1,name='Equilíbrio',purpose='general',
                routes={k:dict(model=ASTRA,thinking='low' if k.startswith('worker') or k=='planner'
                               else 'medium') for k in PROFILE_ROLES})


def profile_suggested():
    # An explicit activation writes a normal routes-v1 revision. Keep the legacy
    # factory entry unchanged so existing agents can be verified and restored.
    item = profile_default()
    item['name'] = 'Equilíbrio 2.14'
    for role, row in item['routes'].items():
        if role == 'chat' or role.startswith('worker'):
            row.update(model='openai/gpt-6.1-sol', thinking='low')
        elif role == 'planner':
            row['thinking'] = 'medium'
    return item


def profile_catalog(agent='main'):
    params=json.dumps(dict(agentId=agent,view='all',includeDetails=True))
    # A healthy Gateway may still be preparing chat metadata and rebuilding its catalog.
    deadline=time.monotonic()+90
    for attempt in range(8):
        data=provider_json('gateway','call','models.list','--expect-url','ws://127.0.0.1:18789',
                           '--params',params,'--timeout','45000',timeout=55)
        if isinstance(data.get('models'),list):
            break
        if time.monotonic()>=deadline:
            raise Stop("workspace_gateway")
        if attempt<7:
            time.sleep(min(2**attempt,6))
    else:
        raise Stop('workspace_gateway')
    choices={}
    for row in provider_rows(data['models']):
        key=str(row.get('provider'))+'/'+str(row.get('id'))
        if (not provider_id(row.get('provider')) or not isinstance(row.get('id'),str)
                or not re.fullmatch(MODEL_PATTERN,key) or row.get('available') is not True
                or row.get('manualSelectionAllowed') is False or row.get('unavailableReason')):
            continue
        levels=[x['id'] for x in provider_rows(row.get('thinkingLevels'))
                if x.get('id') in PROFILE_LEVELS and x.get('fallback') is not True]
        if levels:
            choices[key]=levels
    return choices


def profile_check(item, choices):
    if any(r['thinking'] not in choices.get(r['model'],()) for r in item['routes'].values()):
        raise Stop('profile_model')


def profile_ready():
    try:
        profile_check(profile_store()[active_profile()],profile_catalog())
        return True
    except (Stop,KeyError):
        return False


def profile_agents(agents,item):
    # Preserve the independent read-only reviewer. Its routed turns override by session.
    routes=item['routes']
    defaults=agents['defaults']
    entries=agents['entries']
    if (entries['reviewer']!=equilibrium_agents()['entries']['reviewer']
            or any(x['model'].get('fallbacks')!=[] for x in (defaults,entries['main'],entries['executor']))
            or any(defaults['subagents'].get(k)!=3 for k in ('maxConcurrent','maxChildrenPerAgent'))):
        raise Stop('workspace_existing')
    for agent,role in [('main','chat'),('executor','worker1')]:
        entry=entries[agent]
        entry['model']['primary']=routes[role]['model']
        entry['thinkingDefault']=routes[role]['thinking']
        entry['fastModeDefault']=False
    defaults['model']['primary']=routes['chat']['model']
    for parent in (defaults,entries['main'],entries['executor']):
        parent['subagents'].update(model=routes['worker1']['model'],thinking=routes['worker1']['thinking'])


def profile_policy_213():
    return MAIN_POLICY.split('O chat usa GPT-6.3')[0]+(
        'Os modelos e níveis são definidos pelo perfil ativo do DevStation. '
        'Use as rotas validadas pelo Adaptive sem alterar a conta ou os modelos. '
        'Limite de três executores por orquestração, incluindo o especialista. '
        'Preserve a revisão independente. Não exponha credenciais. Informe testes e falhas.\n')


def profile_policy():
    return profile_policy_213() + (
        'A cada pedido, diferencie conversa de trabalho de projeto. Responda a '
        'perguntas e consultas na conversa. Se a intenção for ambígua, pergunte. '
        'Para desenvolvimento autorizado, encaminhe a análise, o planejamento '
        'e a distribuição ao Adaptive pela Bridge antes de implementar. '
        'Retome o projeto existente quando aplicável. Não simule a troca de modelo no chat.\n')


def profile_lease():
    for attempt in range(5):
        backup_idle()
        lease=backup_rpc('prepare',dict(requestId='devstation-'+secrets.token_hex(16),
                                        drain=False,terminalPolicy='preserve'))
        blockers=lease.get('blockers')
        # Wait only for startup maintenance, never drain or interrupt user work.
        if (attempt==4 or lease.get('status')!='busy' or lease.get('suspensionId')
                or lease.get('activeCount')!=1 or not isinstance(blockers,list) or len(blockers)!=1
                or not isinstance(blockers[0],dict) or blockers[0].get('kind')!='root-request'
                or not str(blockers[0].get('message','')).endswith((': runtime:session-cold-storage', ': idle-task'))):
            return lease
        time.sleep(20)


def profile_activate(key,item,authorized):
    root=profile_dir()
    if read_meta(stack_root()/'adaptive.sha')!=PINNED['adaptive'][1] or not engine_ready():
        raise Stop('profile_upgrade')
    if key!='equilibrio' and authorized is not True:
        raise Stop('profile_consent')
    if not own_unit(GATE) or not gateway_live():
        raise Stop('workspace_gateway')
    gateway_config()
    configure_equilibrium()
    profile_check(item,profile_catalog())
    ref=oauth_reference() if key=='equilibrio' else None
    if key=='equilibrio' and not ref:
        raise Stop('workspace_model')
    state=HOME/'.openclaw'
    config=state/'openclaw.json'
    policy=state/'workspace/AGENTS.md'
    active=root/'active'
    previous=profile_read(active)
    raw=profile_bytes(key,item)
    revision=hashlib.sha256(raw).hexdigest() if key!='equilibrio' else key
    target=root/(revision+'.json')
    changes={}
    if key!='equilibrio':
        if profile_read(target,raw)!=raw:
            raise Stop('workspace_existing')
        changes[target]=raw
    else:
        if oauth_env().exists() and not re.fullmatch(r'ADAPTIVE_OPENAI_OAUTH_PROFILE=[a-zA-Z0-9_.:@+-]+\n',oauth_env().read_text()):
            raise Stop('workspace_existing')
        changes[oauth_env()]=oauth_line(ref).encode()
    lease=profile_lease()
    sid=lease.get('suspensionId')
    stopped=False
    old={}
    try:
        if not sid or lease.get('status')!='ready' or lease.get('activeCount')!=0:
            raise Stop('backup_busy')
        backup_idle()
        stopped=True
        backup_stop(False)
        sid=None
        backup_idle()
        if policy.resolve()!=policy or policy.read_text() not in (MAIN_POLICY,profile_policy_213(),profile_policy()):
            raise Stop('workspace_existing')
        old[policy]=policy.read_bytes()
        old[config]=profile_read(config)
        cfg=json.loads(old[config])
        prior=active_profile()
        expected=profile_default() if prior=='equilibrio' else profile_store()[prior]
        before=json.loads(old[config])['agents']
        profile_agents(before,expected)
        if before!=cfg['agents'] or profile_read(active)!=previous:
            raise Stop('workspace_existing')
        profile_agents(cfg['agents'],item)
        changes[policy]=(MAIN_POLICY if key=='equilibrio' else profile_policy()).encode()
        changes[config]=json.dumps(cfg,indent=2).encode()
        changes[active]=revision.encode()
        for path,content in changes.items():
            if path not in old:
                old[path]=profile_read(path)
            profile_write(path,content)
        if oc('config','validate',optional=True) is None or active_profile()!=key:
            raise Stop('workspace_config')
        backup_start(False)
        if not bridge_live():
            raise Stop('workspace_bridge')
        for agent,roles in [('main',('chat','planner','direct')),('executor',('worker1','worker2','worker3','specialist')),
                            ('reviewer',('reviewer',))]:
            catalog=profile_catalog(agent)
            for role in roles:
                row=item['routes'][role]
                if row['thinking'] not in catalog.get(row['model'],()):
                    raise Stop('profile_model')
    except Exception as cause:
        if stopped:
            try:
                if old:
                    backup_stop(False)
                    for path,content in reversed(list(old.items())):
                        profile_write(path,content)
                backup_start(False)
            except Exception as problem:
                raise Stop('backup_recovery') from problem
            if old:
                raise Stop('backup_reverted') from cause
        raise
    finally:
        if sid:
            backup_rpc('resume',dict(suspensionId=sid))


def profile_restore(staged):
    # Backup content never grants permission to charge accounts on this host.
    policy=staged/'workspace/AGENTS.md'
    key=active_profile()
    if not policy.is_file() or policy.resolve()!=policy or policy.read_text() not in (MAIN_POLICY,profile_policy_213(),profile_policy()):
        if key!='equilibrio':
            raise Stop('workspace_existing')
        return
    if key=='equilibrio' and policy.read_text()==MAIN_POLICY:
        return
    item=profile_default() if key=='equilibrio' else profile_store()[key]
    cfg=staged/'openclaw.json'
    data=json.loads(cfg.read_text())
    profile_agents(data['agents'],item)
    profile_write(cfg,json.dumps(data,indent=2).encode())
    profile_write(policy,(MAIN_POLICY if key=='equilibrio' else profile_policy()).encode())


def profile_verified():
    path=HOME/'.local/state/adaptive-ai-orchestrator/model-routing-history.jsonl'
    if not path.is_file() or path.resolve()!=path:
        return []
    rows=[]
    try:
        with path.open('rb') as stream:
            stream.seek(max(0,path.stat().st_size-131072))
            lines=stream.read(131072).splitlines()
        for line in reversed(lines):
            try:
                row=json.loads(line)
                if (row.get('event')=='model-verified' and row['role'] in PROFILE_ROLES
                        and re.fullmatch(MODEL_PATTERN,row['model'])
                        and datetime.datetime.fromisoformat(row['timestamp'])):
                    rows.append({k:row[k] for k in ('role','model','timestamp')})
                    if len(rows)>=12:
                        break
            except (KeyError,AttributeError,ValueError,TypeError,RecursionError):
                continue
    except OSError:
        return []
    return rows


def profile_action(request):
    if os.geteuid()==0 or stack_root().name!='workspace' or not managed_equilibrium():
        raise Stop('workspace_missing')
    with (DATA/'batch.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:
            root=profile_dir()
            root.mkdir(mode=0o700,parents=True,exist_ok=True)
            op,data=request['op'],request['data']
            key=data.get('id')
            store=profile_store()
            active=active_profile()
            entries={'equilibrio':profile_default(),**store}
            result={}
            if op=='list':
                result['suggested']=profile_suggested()
                result['verified']=profile_verified()
                try:
                    result['models']=profile_catalog() if own_unit(GATE) else {}
                except Stop:
                    result['models']={}
            elif op in ('save','delete'):
                if key is not None and (key not in store or key==active):
                    raise Stop('profile_locked')
                if op=='save':
                    item=profile_validate(data['profile'])
                    if any(other!=key and row['name'].casefold()==item['name'].casefold()
                           for other,row in entries.items()):
                        raise Stop('profile_invalid')
                    key=key or secrets.token_hex(16)
                    store[key]=item
                    if len(store)>64:
                        raise Stop('profile_invalid')
                    result['selected']=key
                elif key in store:
                    del store[key]
                else:
                    raise Stop('profile_invalid')
                profile_write(root/'profiles.json',json.dumps(store).encode())
            elif op=='activate' and key in entries and data.get('profile')==entries[key]:
                profile_activate(key,entries[key],data.get('authorized'))
                active=key
            else:
                raise Stop('profile_invalid')
            return dict(result,active=active,profiles={'equilibrio':profile_default(),**store})
        except (ValueError,TypeError,KeyError,AttributeError,RecursionError) as exc:
            raise Stop('profile_invalid') from exc
