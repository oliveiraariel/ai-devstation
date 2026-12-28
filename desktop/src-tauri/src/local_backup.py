"""Local OpenClaw backups. Loaded alongside workspace.py in the native adapter."""
import tarfile


def backup_root():
    root=HOME/'DevStation-Backups'
    root.mkdir(mode=0o700,exist_ok=True)
    if root.resolve()!=root or root.stat().st_uid!=os.getuid() or root.stat().st_mode & 0o077:
        raise Stop('backup_private')
    return root


def backup_json(*args):
    raw=oc(*args,'--json',seconds=1800 if args[0]=='backup' else 35,optional=True)
    try:
        value=json.loads(raw or 'null')
        if isinstance(value,dict):
            return value
    except ValueError:
        pass
    raise Stop('backup_failed')


def backup_hash(path):
    digest=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):
            digest.update(block)
    return digest.hexdigest()


def backup_space(path,size):
    if shutil.disk_usage(path).free < size + 64*1024*1024:
        raise Stop('backup_space')


def backup_layout():
    state=HOME/'.openclaw'
    if (not state.is_dir() or state.resolve()!=state or state.stat().st_uid!=os.getuid()
            or not (state/'openclaw.json').is_file() or (state/'openclaw.json').is_symlink()
            or any(ENV.get(k) and Path(ENV[k])!=p for k,p in
                   [('OPENCLAW_STATE_DIR',state),('OPENCLAW_CONFIG_PATH',state/'openclaw.json')])):
        raise Stop('backup_layout')
    return state


def backup_projects():
    base=HOME/'Projetos'
    projects=[]
    if not base.is_dir() or base.is_symlink():
        return projects
    for repo in sorted(base.iterdir()):
        if not repo.is_dir() or repo.is_symlink():
            continue
        item=dict(path=str(repo),revision=None,dirty=None,ahead=None)
        if (repo/'.git').is_dir() and not (repo/'.git').is_symlink():
            def git(*args):
                return run('/usr/bin/git','--no-optional-locks','-c','core.fsmonitor=false',
                           '-c','core.untrackedCache=false','-C',repo,*args,optional=True,seconds=8)
            rev=git('rev-parse','--verify','HEAD')
            if rev and re.fullmatch('[a-f0-9]{40,64}',rev):
                item['revision']=rev[:12]
                origin=git('config','--local','--get','remote.origin.url') or ''
                match=re.fullmatch(r'(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)([A-Za-z0-9-]{1,39}/[A-Za-z0-9_.-]{1,100})',origin)
                if match:
                    item.update(github=match[1].removesuffix('.git'),commit=rev)
                    branch=git('symbolic-ref','--quiet','--short','HEAD')
                    if branch:
                        item['branch']=branch
                changes=git('status','--porcelain','--untracked-files=normal','--ignore-submodules=all')
                ahead=git('rev-list','--count','@{upstream}..HEAD')
                item.update(dirty=bool(changes) if changes is not None else None,
                            ahead=int(ahead) if ahead and ahead.isdigit() else None)
        projects.append(item)
    return projects


def backup_assets(report):
    state=backup_layout()
    paths=[Path(row['sourcePath']) for row in report['assets']]
    if paths.count(state)!=1 or any(not p.is_absolute() or p.resolve()!=p or
            backup_root().is_relative_to(p) for p in paths):
        raise Stop('backup_layout')
    return [str(p) for p in paths if p!=state]


def backup_size(state):
    return sum(p.stat().st_size for p in state.rglob('*') if not p.is_symlink() and p.is_file())


def backup_check(path):
    result=backup_json('backup','verify',str(path))
    if result.get('ok') is not True or not result.get('runtimeVersion'):
        raise Stop('backup_failed')
    return result


def backup_create(preventive=False):
    root=backup_root()
    state=backup_layout()
    external=backup_assets(backup_json('backup','create','--dry-run'))
    if preventive and external:
        raise Stop('backup_layout')
    backup_space(root,2*backup_size(state))
    projects=backup_projects()
    ident=secrets.token_hex(16)
    with tempfile.TemporaryDirectory(dir=root) as temp:
        folder=Path(temp)/ident
        folder.mkdir(mode=0o700)
        archive=folder/'openclaw.tar.gz'
        report=backup_json('backup','create','--verify','--output',str(archive))
        if (report.get('verified') is not True or not report.get('includeWorkspace')
                or report.get('onlyConfig') or backup_assets(report)!=external
                or not archive.is_file() or archive.is_symlink()):
            raise Stop('backup_failed')
        archive.chmod(0o600)
        verified=backup_check(archive)
        meta=dict(id=ident,created=report['createdAt'],version=verified['runtimeVersion'],
                  home=str(HOME),uid=os.getuid(),sha=backup_hash(archive),size=archive.stat().st_size,
                  preventive=preventive,projects=projects,external=external)
        (folder/'inventory.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2))
        folder.rename(root/ident)
    return ident


def backup_read(ident):
    if not re.fullmatch('[a-f0-9]{32}',ident):
        raise Stop('selection')
    folder=backup_root()/ident
    archive=folder/'openclaw.tar.gz'
    index=folder/'inventory.json'
    if (folder.is_symlink() or any(not p.is_file() or p.is_symlink() or
            p.stat().st_uid!=os.getuid() for p in [index,archive])):
        raise Stop('backup_failed')
    meta=json.loads(index.read_text())
    if meta['id']!=ident:
        raise Stop('backup_failed')
    return meta,archive


def backup_list():
    rows=[]
    invalid=0
    for folder in backup_root().iterdir():
        if not re.fullmatch('[a-f0-9]{32}',folder.name):
            continue
        try:
            meta,path=backup_read(folder.name)
            rows.append(dict(id=folder.name,created=str(meta['created']),size=path.stat().st_size,
                             version=str(meta['version']),preventive=bool(meta['preventive'])))
        except (OSError,Stop,TypeError,ValueError,KeyError):
            invalid+=1
    return dict(rows=sorted(rows,key=lambda r:r['created'],reverse=True),invalid=invalid)


def backup_verify(ident):
    meta,archive=backup_read(ident)
    if backup_hash(archive)!=meta['sha'] or backup_check(archive)['runtimeVersion']!=meta['version']:
        raise Stop('backup_failed')
    return meta,archive


def backup_compatible(meta):
    if (meta['uid']!=os.getuid() or meta['home']!=str(HOME) or meta['external']
            or not re.fullmatch(r'[0-9]+(?:\.[0-9]+){2}(?:[-.][\w.-]+)?',meta['version'])):
        raise Stop('backup_layout')
    if not re.search(r'^OpenClaw '+re.escape(meta['version'])+r'(?:\s|$)',oc('--version')):
        raise Stop('backup_layout')


def backup_stage(meta,archive,stage,portable=False):
    source=Path(meta['home'])
    if not source.is_absolute() or source==Path('/') or '..' in source.parts:
        raise Stop('backup_layout')
    backup_compatible(dict(meta,home=str(HOME),uid=os.getuid()) if portable else meta)
    state=backup_layout()
    if state.stat().st_dev!=stage.parent.stat().st_dev:
        raise Stop('backup_layout')
    with tarfile.open(archive,'r|gz') as tar:
        required=sum(member.size for member in tar)
    backup_space(stage.parent,required+2*backup_size(state))
    report=backup_json('backup','restore',str(archive),'--target',str(stage))
    if (report.get('ok') is not True or report.get('assetCount')!=1
            or report.get('runtimeVersion')!=meta['version'] or report.get('sqliteInventoryVerified') is not True):
        raise Stop('backup_layout')
    restored=stage/report['archiveRoot']/'payload/posix'/(source/'.openclaw').relative_to('/')
    if (not restored.is_relative_to(stage) or restored.resolve()!=restored or not restored.is_dir()
            or not (restored/'openclaw.json').is_file() or (restored/'openclaw.json').is_symlink()):
        raise Stop('backup_layout')
    for item in restored.rglob('*'):
        if item.is_symlink() and not item.resolve().is_relative_to(restored):
            raise Stop('backup_layout')
    if portable and source != HOME:
        # Rewrite only the paths of the managed profile in staging. Keep session data intact.
        cfg=restored/'openclaw.json'
        data=json.loads(cfg.read_text())
        def relocate(value):
            if isinstance(value,dict):
                return {k:relocate(v) for k,v in value.items()}
            if isinstance(value,list):
                return [relocate(v) for v in value]
            if isinstance(value,str) and value.startswith(str(source)+'/'):
                relative=Path(value).relative_to(source)
                if '..' in relative.parts or not (relative.is_relative_to('.openclaw')
                        or relative.is_relative_to('.local/share/ai-devstation')):
                    raise Stop('backup_layout')
                return str(HOME/relative)
            return value
        with tempfile.NamedTemporaryFile(mode='w',dir=restored,delete=False) as out:
            json.dump(relocate(data),out)
        Path(out.name).replace(cfg)
    restored.chmod(0o700)
    return restored


def backup_idle():
    if (stack_root()/'login.pending').exists():
        raise Stop('backup_busy')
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


def backup_rpc(method,params):
    return backup_json('gateway','call','gateway.suspend.'+method,'--params',json.dumps(params))


def backup_start(room):
    if not user_service('start',GATE):
        raise Stop('workspace_service')
    wait_service(gateway_live,'workspace_gateway')
    if room:
        if not user_service('start',ROOM):
            raise Stop('workspace_service')
        wait_service(room_live,'workspace_room')


def backup_stop(room):
    for name in ([ROOM,GATE] if room else [GATE]):
        if not user_service('stop',name) or run('/usr/bin/systemctl','--user','show',name,
                '--property=ActiveState','--value',optional=True)!='inactive':
            raise Stop('workspace_service')


def backup_activate(restored):
    state=backup_layout()
    if not managed_equilibrium() or not own_unit(GATE) or not gateway_live():
        raise Stop('workspace_gateway')
    check_unit(ROOM)
    room=user_service('is-active','--quiet',ROOM)
    if room and not own_unit(ROOM):
        raise Stop('workspace_existing')
    backup_idle()
    lease=backup_rpc('prepare',dict(requestId='devstation-'+secrets.token_hex(16),
                                    drain=False,terminalPolicy='preserve'))
    sid=lease.get('suspensionId')
    stopped=swapped=False
    try:
        if not sid or lease.get('status')!='ready' or lease.get('activeCount')!=0:
            raise Stop('backup_busy')
        backup_idle()
        stopped=True
        backup_stop(room)
        sid=None
        backup_idle()
        safety=backup_create(preventive=True)
        exchange_directories(state,restored)
        swapped=True
        gateway_config()
        oc('config','validate')
        backup_start(room)
        if not bridge_live():
            raise Stop('workspace_bridge')
        return safety
    except Exception as cause:
        if stopped:
            try:
                if swapped:
                    backup_stop(room)
                    exchange_directories(state,restored)
                backup_start(room)
            except Exception as problem:
                raise Stop('backup_recovery') from problem
            if swapped:
                raise Stop('backup_reverted') from cause
        raise
    finally:
        if sid:
            backup_rpc('resume',dict(suspensionId=sid))


def backup_restore(meta,archive,portable=False):
    # Never auto-delete a directory that might hold the previous live state.
    folder=Path(tempfile.mkdtemp(prefix='recovery-',dir=backup_root()))
    original=backup_layout().stat()
    try:
        restored=backup_stage(meta,archive,folder/'stage',portable)
        if 'profile_restore' in globals():
            profile_restore(restored)
        gateway_config(staged=restored)
        return backup_activate(restored)
    finally:
        # A failed or refused activation can discard staging only if the
        # original directory is still live. Otherwise retain it for recovery.
        if os.path.samestat(original,(HOME/'.openclaw').stat()):
            shutil.rmtree(folder,ignore_errors=True)


def local_backup(action):
    try:
        if action=='backups':
            return backup_list()
        if action=='backup-folder':
            launch(['/usr/bin/xdg-open',str(backup_root())])
            return True
        if action=='backup-create':
            ident=backup_create()
            meta,_=backup_read(ident)
        else:
            verb,ident=action.split(':',1)
            if verb not in ('backup-verify','backup-restore'):
                raise Stop('selection')
            meta,archive=backup_verify(ident)
            if verb=='backup-restore':
                safety=backup_restore(meta,archive)
                return dict(**backup_list(),safety=safety)
        return dict(**backup_list(),technicalNames=list(REPOS.values()),verified=ident,projects=meta['projects'],external=meta['external'])
    except Stop:
        raise
    except (OSError,ValueError,TypeError,KeyError,tarfile.TarError,RuntimeError) as exc:
        raise Stop('backup_failed') from exc
