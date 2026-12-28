"""OpenClaw adapter for cloud operations; loaded beside the local adapter.

Requests arrive over the provider's standard-input pipe. Passwords are not
passed in argv or included in responses. The UI must obtain consent for writes.
"""
from cloud_backup_service import CloudBackupService
import datetime
import subprocess
from cloud_backup_github import GitHubBackupError, Repository, GitHubCLI
from cloud_backup_archive import ArchiveError
from cloud_backup_crypto import CryptoError


def cloud_service():
    def verify_native(archive, metadata):
        result = backup_check(archive)
        version = metadata.get('version')
        return isinstance(version, str) and bool(version) and result.get('runtimeVersion') == version

    return CloudBackupService(backup_root(), backup_verify, verify_native)


def cloud_action(request):
    if os.geteuid() == 0 or not isinstance(request, dict):
        raise Stop('cloud_failed')
    op = request.get('op')
    if op not in ('discover', 'create', 'list', 'upload', 'download', 'restore', 'projects', 'project',
                  'status','schedule','off','due','fresh'):
        raise Stop('selection')
    name = request.get('repository', '')
    ident = request.get('repoId')
    backup = request.get('backupId', '')
    tag = request.get('tag', '')
    password = request.get('password', '')
    use_vault = request.get('useVault') is True
    if (not isinstance(name, str) or len(name) > 140 or
            not isinstance(backup, str) or len(backup) > 32 or
            not isinstance(tag, str) or len(tag) > 80 or
            not isinstance(password, str) or len(password) > 1024 or
            (op in ('list', 'upload', 'download', 'schedule','fresh') and (type(ident) is not int or ident <= 0)) or
            (op in ('upload','projects','project','restore') and not re.fullmatch('[a-f0-9]{32}', backup))
            or (op in ('upload','fresh','schedule') and (len(password.strip())<12 or password.strip()!=password))
            or any(c in password for c in '\n\r\0') or
            (use_vault and (op != 'download' or password or not request.get('login'))) or
            (op == 'download' and not password and not use_vault)):
        raise Stop('selection')
    try:
        DATA.mkdir(mode=0o700, parents=True, exist_ok=True)
        with (DATA/'batch.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if op=='status':
                status=dict(schedule=schedule_status(),gpg=os.access('/usr/bin/gpg',os.X_OK),
                            gh=os.access('/usr/bin/gh',os.X_OK),vault=os.access(VAULT,os.X_OK),
                            openclaw=os.access(BIN/'openclaw',os.X_OK))
                try:
                    status['login']=GitHubCLI().account()
                except (ValueError,GitHubBackupError):
                    pass
                return status
            if op=='off':
                return schedule_off()
            if op=='due':
                return scheduled_backup()
            if op=='projects':
                return project_inventory(backup)
            if op=='project':
                expected = request.get('expected')
                if not isinstance(expected, dict):
                    raise Stop('selection')
                return recover_project(backup,request.get('index'),expected)
            if op=='restore':
                meta,archive=backup_verify(backup)
                return dict(safety=backup_restore(meta,archive,portable=True))
            if request.get('login') is not None and GitHubCLI().account()!=request['login']:
                raise Stop('cloud_auth')
            if op=='schedule':
                return schedule_set(Repository(name,ident),request.get('days'),request.get('keep'),password)
            service = cloud_service()
            if op=='fresh':
                Repository(name,ident).check(write=True)
                backup=backup_create()
                op='upload'
            if op == 'create':
                account=GitHubCLI().account()
                if not re.fullmatch(r'[A-Za-z0-9_.-]{1,100}', name) or name in ('.','..'):
                    raise Stop('selection')
                try:
                    GitHubCLI().run('api','--hostname','github.com',f'repos/{account}/{name}')
                except GitHubBackupError as problem:
                    if str(problem)!='missing':
                        raise
                else:
                    raise Stop('cloud_exists')
                return service.create(name)
            if op == 'discover':
                return service.discover(name)
            if op == 'list':
                rows = service.list_backups(name, ident)
                eligible = scheduled_tags(name, ident, request.get('login'))
                return {'rows': [dict(row, vault=row['tag'] in eligible) for row in rows]}
            if op == 'upload':
                return {'tag': service.upload(name, ident, backup, password)}
            if use_vault:
                key = scheduled_tags(name, ident, request.get('login')).get(tag)
                if not key:
                    raise Stop('cloud_vault')
                password = cloud_secret('lookup', key)
            return {'id': service.download(name, ident, tag, password)}
    except (GitHubBackupError, ArchiveError, CryptoError, OSError, ValueError, subprocess.SubprocessError) as exc:
        reason = str(exc)
        if reason in ('missing','access','auth','oversize','decrypt_failed','remote_mismatch'):
            raise Stop('cloud_'+reason) from exc
        if reason == 'copy_exists':
            raise Stop('cloud_copy_exists') from exc
        if reason in ('not_private', 'identity_changed', 'marker_unverified',
                      'read_not_confirmed', 'write_not_confirmed', 'unavailable'):
            raise Stop('cloud_destination') from exc
        raise Stop('cloud_failed') from exc



CLOUD_TIMER = 'devstation-cloud-213.timer'
CLOUD_UNIT = 'devstation-cloud-213.service'
CLOUD_BINARY = '/usr/lib/devstation/beta-2-13/desktop'
VAULT = '/usr/bin/secret-tool'


def cloud_units(days):
    return {
        CLOUD_UNIT: ('[Unit]\nDescription=DevStation encrypted OpenClaw backup\n'
                     f'ConditionFileIsExecutable={CLOUD_BINARY}\n[Service]\nType=oneshot\n'
                     f'UMask=0077\nExecStart={CLOUD_BINARY} --cloud-due\n'),
        CLOUD_TIMER: ('[Unit]\nDescription=DevStation backup schedule\n[Timer]\n'
                      f'OnCalendar={ {1:"daily",7:"weekly"}[days] }\nPersistent=true\n'
                      '[Install]\nWantedBy=timers.target\n')
    }


def cloud_secret(action, key, password=None):
    args = [VAULT, action]
    if action == 'store':
        args.append('--label=DevStation • OpenClaw')
    result = run(*args, 'application', 'devstation-cloud', 'entry', key,
                 data=password, seconds=30, optional=True)
    if result is None or (action == 'lookup' and not result):
        raise Stop('cloud_vault')
    return result


def cloud_state(value=None):
    dest = DATA/'cloud-213.json'
    if dest.is_symlink():
        raise Stop('cloud_schedule')
    if value is not None:
        with tempfile.NamedTemporaryFile(mode='w', dir=DATA, delete=False) as f:
            json.dump(value, f)
        Path(f.name).replace(dest)
    return json.loads(dest.read_text()) if dest.exists() else {}


def scheduled_tags(name, ident, login):
    # Recheck local ownership under the batch lock, even if the UI offered the vault.
    state = cloud_state()
    if (not login or state.get('account') != login or state.get('repository') != name
            or state.get('repoId') != ident or not isinstance(state.get('key'), str)
            or not re.fullmatch('[a-f0-9]{32}', state['key'])):
        return {}
    return {row['tag']: state['key'] for row in state.get('history', [])
            if isinstance(row, dict) and isinstance(row.get('tag'), str)
            and re.fullmatch('devstation-backup-[a-f0-9]{32}', row['tag'])}


def schedule_status():
    state = cloud_state()
    return {k: state[k] for k in ('repository','days','keep','last','result') if k in state}


def schedule_set(repo, days, keep, password):
    if (type(days) is not int or days not in (1,7) or type(keep) is not int
            or keep not in (0,3,7,30) or cloud_state() or not os.access(CLOUD_BINARY, os.X_OK)):
        raise Stop('cloud_schedule')
    repo.check(write=True)
    units = cloud_units(days)
    if any(os.path.lexists(unit_path(n)) for n in units):
        raise Stop('cloud_schedule')
    key = secrets.token_hex(16)
    cloud_secret('store', key, password)
    created = []
    try:
        if cloud_secret('lookup', key) != password:
            raise Stop('cloud_vault')
        for name, contents in units.items():
            path = unit_path(name)
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open('x') as f:
                created.append(path)
                f.write(contents)
        cloud_state(dict(repository=repo.name, repoId=repo.repository_id, days=days, keep=keep,
                         account=repo.cli.account(), key=key, history=[]))
        if not (user_service('daemon-reload') and user_service('enable','--now',CLOUD_TIMER)):
            raise Stop('cloud_schedule')
    except Exception:
        if unit_path(CLOUD_TIMER) in created:
            user_service('disable','--now',CLOUD_TIMER)
        for path in created:
            path.unlink(missing_ok=True)
        cloud_state({})
        cloud_secret('clear', key)
        raise
    return schedule_status()


def schedule_off():
    state = cloud_state()
    if not state:
        return {}
    units = cloud_units(state['days'])
    for name, content in units.items():
        path = unit_path(name)
        if path.is_symlink() or (path.exists() and path.read_text()!=content):
            raise Stop('cloud_schedule')
    if unit_path(CLOUD_TIMER).exists() and not user_service('disable','--now',CLOUD_TIMER):
        raise Stop('cloud_schedule')
    for name in units:
        unit_path(name).unlink(missing_ok=True)
    user_service('daemon-reload')
    cloud_secret('clear', state['key'])
    return cloud_state({})


def scheduled_backup():
    state = cloud_state()
    if not state:
        return {}
    state.update(last=datetime.datetime.now().astimezone().isoformat(), result='interrupted')
    cloud_state(state)
    try:
        repo = Repository(state['repository'], state['repoId'])
        if repo.cli.account() != state['account']:
            raise Stop('cloud_auth')
        repo.check(write=True)
        password = cloud_secret('lookup',state['key'])
        if len(password)<12:
            raise Stop('cloud_vault')
        ident = backup_create()
        meta, archive = backup_verify(ident)
        tag = repo.upload(archive.parent, backup_root(), password)
        state['history'].append(dict(tag=tag, digest=repo.last_digest))
        state['result']='retention'
        cloud_state(state)
        repo.prune(state['history'], state['keep'], backup_root())
        state['result']='ok'
    except Exception as exc:
        if state['result']=='interrupted':
            state['result']='failed'
        raise Stop('cloud_schedule') from exc
    finally:
        cloud_state(state)
    return schedule_status()



def project_inventory(ident):
    meta, _ = backup_verify(ident)
    base = HOME/'Projetos'
    rows, unavailable = [], []
    for i, item in enumerate(meta['projects']):
        if not isinstance(item, dict):
            raise Stop('backup_failed')
        slug, commit = item.get('github'), item.get('commit')
        # Never use an absolute path from the source machine as a destination.
        folder = None
        old_home, path = meta.get('home'), item.get('path')
        if isinstance(old_home, str) and isinstance(path, str):
            source = Path(path)
            if (source.parent == Path(old_home)/'Projetos'
                    and re.fullmatch(r'[\w][\w .()\-]{0,119}', source.name)
                    and source.name == source.name.strip()):
                folder = source.name
        if (not isinstance(slug,str) or not isinstance(commit,str)
                or not re.fullmatch(r'[a-zA-Z0-9-]{1,39}/[a-zA-Z0-9_.-]{1,100}',slug)
                or slug.split('/')[1] in ('.','..','.git') or not re.fullmatch('[a-f0-9]{40}',commit)):
            unavailable.append(folder)
            continue
        folder = folder or slug.split('/')[1]
        branch = item.get('branch')
        if not isinstance(branch,str) or not re.fullmatch(r'[\w./-]{1,160}',branch):
            branch = None
        rows.append(dict(index=i, github=slug, commit=commit, folder=folder, branch=branch,
                         occupied=base.resolve()!=base or os.path.lexists(base/folder),
                         partial=item.get('dirty') is not False or item.get('ahead')!=0))
    return dict(technicalNames=list(REPOS.values()),projects=rows, unavailable=unavailable)


def project_details(ident):
    return project_inventory(ident)['projects']


def recover_project(ident, index, expected=None):
    import ctypes
    if type(index) is not int:
        raise Stop('selection')
    item = next((r for r in project_details(ident) if r['index']==index), None)
    if not item or (expected is not None and any(expected.get(k)!=item[k]
            for k in ('github','commit','folder'))):
        raise Stop('selection')
    base=HOME/'Projetos'
    base.mkdir(mode=0o700, exist_ok=True)
    target=base/item['folder']
    if base.resolve()!=base or os.path.lexists(target):
        raise Stop('cloud_project')
    env={k:v for k,v in os.environ.items() if k in ('HOME','XDG_RUNTIME_DIR','DBUS_SESSION_BUS_ADDRESS','GH_CONFIG_DIR','XDG_CONFIG_HOME')}
    env.update(PATH='/usr/bin:/bin',GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',
               GIT_CONFIG_GLOBAL='/dev/null',GIT_ALLOW_PROTOCOL='https', GH_PROMPT_DISABLED='1')
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        folder=Path(tmp)/'checkout'
        def git(*args):
            result=subprocess.run(['/usr/bin/git','-c','core.hooksPath=/dev/null',
                '-c','credential.helper=!/usr/bin/gh auth git-credential',*args],
                cwd=tmp,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,timeout=600)
            if result.returncode:
                raise Stop('cloud_project')
        git('clone','--no-checkout','--','https://github.com/'+item['github']+'.git',folder)
        git('-C',folder,'checkout','--detach',item['commit'])
        if ctypes.CDLL(None).renameat2(-100,os.fsencode(folder),-100,os.fsencode(target),1):
            raise Stop('cloud_project')
    return dict(project=item['github'])
