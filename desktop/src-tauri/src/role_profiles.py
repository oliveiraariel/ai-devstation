"""Loaded into the isolated desktop adapter with workspace.py. Never export raw CLI output."""
import datetime


PROVIDER_PATTERN = r'[a-z0-9][a-z0-9_.-]{0,79}'
MODEL_PATTERN = r'[a-z0-9][a-z0-9_.-]{0,79}/[A-Za-z0-9_.:/+-]{1,200}'


def provider_id(value):
    return isinstance(value, str) and re.fullmatch(PROVIDER_PATTERN, value)


def provider_rows(value):
    return [x for x in value if isinstance(x, dict)] if isinstance(value, list) else []


def provider_json(*args, timeout=60):
    raw = oc(*args, '--json', optional=True, seconds=timeout)
    try:
        data = json.loads(raw or 'null')
        return data if isinstance(data, dict) else {}
    except (TypeError, ValueError):
        return {}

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


def profile_catalog(agent='main', attempts=8):
    params=json.dumps(dict(agentId=agent,view='all',includeDetails=True))
    # A healthy Gateway may still be preparing chat metadata and rebuilding its catalog.
    deadline=time.monotonic()+90
    for attempt in range(attempts):
        data=provider_json('gateway','call','models.list','--expect-url','ws://127.0.0.1:18789',
                           '--params',params,'--timeout','45000',timeout=55)
        if isinstance(data.get('models'),list):
            break
        if time.monotonic()>=deadline:
            raise Stop("workspace_gateway")
        if attempt+1<attempts:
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


def profile_check(item, attempts=8):
    catalogs={}
    for role,agent in probe_agents().items():
        if agent not in catalogs:
            catalogs[agent]=profile_catalog(agent,attempts=attempts)
        row=item['routes'][role]
        if row['thinking'] not in catalogs[agent].get(row['model'],()):
            raise Stop('profile_model')


def profile_ready():
    try:
        state=adaptive_contract('list')
        profile_check(state['profiles'][state['active']],attempts=1)
        return True
    except (Stop,KeyError):
        return False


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


def adaptive_contract(op, root=None, **payload):
    if root is None:
        if read_meta(stack_root()/'adaptive.sha') != PINNED['adaptive'][1]:
            raise Stop('profile_upgrade')
        root=stack_root()/REPOS['adaptive']
    raw=run(root/'.venv/bin/python','-I','-m','adaptive_orchestrator.profile_contract',
            data=json.dumps(dict(version=1,op=op,**payload)),seconds=15,optional=True,extra_env={"HOME":str(HOME)})
    try:
        reply=json.loads(raw)
        if (type(reply.get('version')) is int and reply['version']==1
                and isinstance(reply.get('result'),dict) and 'error' not in reply):
            return reply['result']
    except (ValueError,TypeError,AttributeError,RecursionError):
        pass
    raise Stop('profile_invalid')


def adaptive_validate_profiles(store, root=None):
    profiles=[profile_default(), *store.values()]
    result=adaptive_contract('validate',root,profiles=profiles)
    if type(result.get('validated')) is not int or result['validated']!=len(profiles):
        raise Stop('profile_invalid')


def profile_action(request):
    if os.geteuid()==0 or stack_root().name!='workspace' or not managed_equilibrium():
        raise Stop('workspace_missing')
    with (DATA/'batch.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:
            op,data=request['op'],request['data']
            if op=='probe' and isinstance(data,dict):
                return diagnostic_probe(data)
            if op not in ('list','save','delete','activate') or not isinstance(data,dict):
                raise Stop('profile_invalid')
            args={k:data[k] for k in ('stamp','id','profile','authorized') if k in data}
            if op=='activate':
                if data.get('id')!='equilibrio' and data.get('authorized') is not True:
                    raise Stop('profile_consent')
                item=profile_validate(data['profile'])
                profile_check(item)
            result=adaptive_contract(op,**args)
            if result.get('conflict'):
                raise Stop('profile_locked')
            if op=='list':
                result['capabilities']=adaptive_contract('capabilities')
                result['verified']=profile_verified()
                result['roleAgents']=probe_agents()
                catalogs=result['agentModels']={}
                live=own_unit(GATE)
                for agent in dict.fromkeys(probe_agents().values()):
                    try:
                        catalogs[agent]=profile_catalog(agent,attempts=1) if live else {}
                    except Stop:
                        catalogs[agent]={}
                result['models']=catalogs['main']
            return result
        except (ValueError,TypeError,KeyError,AttributeError,RecursionError) as exc:
            raise Stop('profile_invalid') from exc


LEGACY_PROBES = {'planner':'main','worker1':'executor','worker2':'executor',
                'worker3':'executor','specialist':'executor','direct':'main','reviewer':'reviewer'}


def probe_agents():
    return LEGACY_PROBES if legacy_team() else dict.fromkeys(LEGACY_PROBES,'main')


def diagnostic_agents():
    raw=oc('gateway','call','agents.list','--expect-url','ws://127.0.0.1:18789',
           '--json',optional=True,seconds=45)
    agents={}
    for entry in json.loads(raw or '{}')['agents']:
        agent=entry['id']
        if agent not in probe_agents().values():
            continue
        model=entry.get('model',{})
        if isinstance(model,dict):
            model=model.get('primary')
        if agent in agents or not isinstance(model,str) or not re.fullmatch(MODEL_PATTERN,model):
            raise ValueError()
        agents[agent]=model
    return agents


def diagnostic_routes():
    catalog=adaptive_contract('list')
    profile=profile_validate(catalog['profiles'][catalog['active']])
    defaults=diagnostic_agents()
    choices={}
    for agent in sorted(set(probe_agents().values())):
        try:
            choices[agent]=profile_catalog(agent,attempts=1)
        except Stop:
            choices[agent]=None
    rows=[]
    for role,agent in probe_agents().items():
        route=profile['routes'][role]
        models=choices[agent]
        available=None if models is None else route['thinking'] in models.get(route['model'],())
        rows.append(dict(role=role,agent=agent,model=route['model'],thinking=route['thinking'],
                         native=defaults.get(agent),available=available,
                         testable=models is not None and route['thinking'] in models.get(defaults.get(agent),())))
    return dict(name=profile['name'],stamp=catalog['stamp'],routes=rows)


def diagnostic_probe(data):
    if data.get('authorized') is not True:
        raise Stop('profile_consent')
    role=data.get('role')
    if role not in probe_agents() or not gateway_live():
        raise Stop('workspace_gateway')
    agent=probe_agents()[role]
    catalog=adaptive_contract('list')
    route=catalog['profiles'][catalog['active']]['routes'][role]
    model=diagnostic_agents().get(agent)
    if (not model or data.get('stamp')!=catalog['stamp'] or data.get('native')!=model
            or data.get('thinking')!=route['thinking']):
        raise Stop('profile_locked')
    if route['thinking'] not in profile_catalog(agent,attempts=1).get(model,()):
        raise Stop('profile_model')
    run_id='ds-check-'+secrets.token_hex(16)
    params=dict(agentId=agent,message='Reply only OK.',idempotencyKey=run_id,
                modelRun=True,promptMode='none',deliver=False,thinking=route['thinking'],timeout=45)
    raw=oc('gateway','call','agent','--expect-url','ws://127.0.0.1:18789','--expect-final',
           '--timeout','60000','--params',json.dumps(params),'--json',optional=True,seconds=80)
    result=dict(completed=False)
    try:
        reply=json.loads(raw or '{}')
        if reply.get('runId')!=run_id or reply.get('status')!='ok':
            return result
        meta=reply['result']['meta']
        result['completed']=True
        receipt=meta['agentMeta']['terminalReceipt']
        if receipt.get('runId')!=run_id:
            return result
        for key in ('requested','effective'):
            entry=receipt.get(key) or {}
            if isinstance(entry.get('provider'),str) and isinstance(entry.get('model'),str):
                ref=entry['provider']+'/'+entry['model']
                if re.fullmatch(MODEL_PATTERN,ref):
                    result[key]=ref
        effort=receipt.get('effective',{}).get('thinkingLevel')
        if effort in PROFILE_LEVELS:
            result['effort']=effort
        if receipt.get('rerouted') is True:
            result['rerouted']=True
    except (KeyError,ValueError,TypeError,AttributeError):
        pass
    return result
