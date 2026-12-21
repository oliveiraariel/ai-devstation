"""Runs in the unprivileged batch interpreter. No shell, model calls or credentials in IPC."""
import http.client


STACK = {'gateway','bridge','adaptive','skills','control-room','openclaw','node','npm','venv','python3','git'}
SKILL = 'adaptive-orchestrator-bridge'
GATE = 'openclaw-gateway.service'
ROOM = 'adaptive-control-room.service'
# Reproducible snapshots. User checkouts never run directly.
SNAPSHOTS = {'control-room': '496d188e1657d67865142ff3e69163e1b1360e5bdb3d9ddb7891fa0df96cd57c', 'skills': '933f6b3a321cea2691074791f8f919c5dc277be28f455d34d546b562f17246e3', 'adaptive': '58a9355d68bb8d7ecd559ed909fb1c19560480f5c616ab8e3909ccb2ca717a8a'}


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


def stack_root():
    return DATA/'workspace-2.9'


def snapshot(key):
    root = stack_root()
    root.mkdir(mode=0o700, exist_ok=True, parents=True)
    if root.resolve()!=root:
        raise Stop('storage')
    dest = root/REPOS[key]
    marker = root/(key+'.sha')
    if dest.is_dir() and not dest.is_symlink() and marker.is_file() and marker.read_text()==SNAPSHOTS[key]:
        return dest
    if os.path.lexists(dest):
        raise Stop('workspace_source')
    src = HOME/'Projetos'/REPOS[key]
    if src.resolve()!=src or not src.is_dir():
        raise Stop('workspace_source')
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        copy = Path(tmp)/'source'
        shutil.copytree(src,copy,symlinks=True,ignore=shutil.ignore_patterns('.git','.venv','__pycache__','.pytest_cache'))
        if tree_digest(copy)!=SNAPSHOTS[key]:
            raise Stop('workspace_source')
        copy.rename(dest)
    marker.write_text(SNAPSHOTS[key])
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


def gateway_config():
    cfg=HOME/'.openclaw/openclaw.json'
    token=HOME/'.openclaw/secrets/adaptive-gateway-token.txt'
    if cfg.resolve()!=cfg or token.resolve()!=token:
        raise Stop('workspace_existing')
    provider='adaptive_gateway_file'
    ref={'source':'file','provider':provider,'id':'value'}
    skills=str(stack_root()/REPOS['skills'])
    if cfg.exists():
        try:
            existing=json.loads(cfg.read_text())
            if (existing['gateway']['auth']['token']!=ref or
                existing['gateway']['mode']!='local' or existing['gateway']['bind']!='loopback' or
                existing['skills']['entries'][SKILL]['apiKey']!=ref or
                existing['secrets']['providers'][provider]['path']!=str(token) or
                skills not in existing['skills']['load']['extraDirs'] or
                not token.is_file() or token.stat().st_mode & 0o077):
                raise Stop('workspace_existing')
        except (ValueError,KeyError,TypeError):
            raise Stop('workspace_existing')
        return
    token.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    if not token.exists():
        with token.open('x') as out:
            os.fchmod(out.fileno(),0o600)
            out.write(secrets.token_urlsafe(48))
    if not token.is_file() or token.stat().st_mode & 0o077 or not token.stat().st_size:
        raise Stop('storage')
    config={'gateway':{'mode':'local','bind':'loopback','port':18789,
                       'auth':{'mode':'token','token':ref}},
            'agents':{'entries':{'main':{}}},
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


def bridge_live():
    try:
        info=json.loads(oc('skills','info',SKILL,'--agent','main','--json',optional=True) or '{}')
        return info.get('name')==SKILL and info.get('eligible') is True and not info.get('disabled') and not info.get('blockedByAgentFilter') and not info.get('blockedByAllowlist')
    except (ValueError,AttributeError):
        return False


def connected():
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
    return """#!/bin/sh
set -eu
base="$HOME/.local/share/ai-devstation/workspace-2.9"
export ADAPTIVE_ORCHESTRATOR_ROOT="$base/adaptive-ai-orchestrator"
export ADAPTIVE_ORCHESTRATOR_PYTHON="$ADAPTIVE_ORCHESTRATOR_ROOT/.venv/bin/python"
export ARIEL_AGENT_SKILLS_ROOT="$base/ariel-agent-skills"
profile="$HOME/.config/adaptive-ai-orchestrator/equilibrio-0.5.0.json"
if [ -z "${ADAPTIVE_EXECUTION_PROFILE_SELECTION_FILE:-}" ] && [ -f "$profile" ]; then
    export ADAPTIVE_EXECUTION_PROFILE_SELECTION_FILE="$profile"
fi
exec "$ADAPTIVE_ORCHESTRATOR_PYTHON" -I -m adaptive_orchestrator "$@"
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


def engine_ready():
    root=stack_root()/REPOS['adaptive']
    return ((root/'.ready').is_file() and
            run(root/'.venv/bin/python','-I','-m','adaptive_orchestrator','--version',
                optional=True,seconds=20) == '0.5.0')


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
    py=root/'.venv/bin/python'
    if not engine_ready():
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
        if not engine_ready():
            raise Stop('workspace_python')
    ensure_adaptive_cli()
    report(task='gateway')
    gateway_config()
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


def workspace_status():
    root=stack_root()
    gateway=gateway_live()
    return dict(gateway=gateway,room=room_live(),bridge=gateway and bridge_live(),
                adaptive=engine_ready(),
                skills=(root/REPOS['skills']/SKILL/'SKILL.md').is_file(),
                account=gateway and connected(),cli=(BIN/'openclaw').is_file())


def workspace_action(action):
    if os.geteuid()==0 or not stack_root().is_dir():
        raise Stop('workspace_missing')
    if action=='status':
        return workspace_status()
    with (DATA/'batch.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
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
        elif action=='login':
            if not own_unit(GATE):
                raise Stop('workspace_gateway')
            term=next((p for p in ('/usr/bin/x-terminal-emulator','/usr/bin/gnome-terminal') if Path(p).is_file()),None)
            if not term:
                raise Stop('workspace_terminal')
            launch([term,'--' if term.endswith('gnome-terminal') else '-e','/usr/bin/env',
                    'PATH='+ENV['PATH'],'DO_NOT_TRACK=1','OPENCLAW_NO_AUTO_UPDATE=1','OPENCLAW_TELEMETRY=0',
                    str(BIN/'openclaw'),
                    'models','auth','login','--provider','openai','--device-code','--set-default'])
            return True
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
