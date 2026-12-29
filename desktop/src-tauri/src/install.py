"""Fixed desktop recipes. No command, URL or package name comes from the UI."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import secrets
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.request

HOME = Path.home()
DATA = HOME / ".local/share/ai-devstation"
BIN = HOME / ".local/bin"
NODE = DATA / "node"
ORACLE = "devstation-oracle-free"
APT = {x:x for x in "git gh python3 curl wget build-essential pkg-config zip unzip ca-certificates".split()}
APT.update({"venv":"python3-venv","CMake":"cmake","Neovim":"neovim","pip":"python3-pip",
    "PHP":"php-cli","Composer":"composer","OpenJDK":"default-jdk","Maven":"maven","Gradle":"gradle",
    "Kotlin":"kotlin","Go":"golang-go",".NET SDK":"dotnet-sdk-8.0","Ruby":"ruby-full","Elixir":"elixir",
    "Rust + Cargo":"rustc cargo","PostgreSQL":"postgresql","MariaDB":"mariadb-server","MySQL":"mysql-server",
    "SQLite":"sqlite3","Redis":"redis-server","Valkey":"valkey-server","HTTPie":"httpie","Docker Engine":"docker.io",
    "Podman":"podman","Docker Compose":"docker-compose-v2","Nginx":"nginx","Apache HTTP Server":"apache2",
    "Caddy":"caddy","Poetry":"python3-poetry","Helm":"helm","kubectl":"kubernetes-client"})
FLAT={"Google Chrome":"com.google.Chrome","VSCodium":"com.vscodium.codium","IntelliJ IDEA":"com.jetbrains.IntelliJ-IDEA-Community",
      "PyCharm":"com.jetbrains.PyCharm-Community","WebStorm":"com.jetbrains.WebStorm","PhpStorm":"com.jetbrains.PhpStorm",
      "Eclipse":"org.eclipse.Java","Android Studio":"com.google.AndroidStudio","DBeaver":"io.dbeaver.DBeaverCommunity",
      "pgAdmin":"org.pgadmin.pgadmin4","MySQL Workbench":"com.mysql.Workbench","Postman":"com.getpostman.Postman",
      "Insomnia":"rest.insomnia.Insomnia","Bruno":"com.usebruno.Bruno","Firefox":"org.mozilla.firefox","Chromium":"org.chromium.Chromium"}
JS={x:x.lower() for x in "Express Fastify Koa Hono Prisma TypeORM TypeScript Vite React Vue Svelte Astro Preact Lit Next.js Nuxt Pinia Bootstrap Sass PostCSS ESLint Prettier Vitest Jest Playwright Cypress Storybook Electron".split()}
JS.update({"NestJS":"@nestjs/core","SolidJS":"solid-js","Angular":"@angular/core","Next.js":"next",
  "React Router":"react-router","React Native":"react-native","SvelteKit":"@sveltejs/kit","Tailwind CSS":"tailwindcss",
  "Testing Library":"@testing-library/dom","Tauri":"@tauri-apps/cli"})
PYTHON={x:x.lower() for x in ["FastAPI","Django","Flask","SQLAlchemy","pytest","PySide6"]}
PYTHON["Django REST Framework"]="djangorestframework"
GLOBAL={"pnpm":"pnpm","Yarn":"yarn","openclaw":"openclaw","Deno":"deno","Bun":"bun"}
PHP={"Laravel":"laravel/framework","Symfony":"symfony/framework-bundle","Slim":"slim/slim","PHPUnit":"phpunit/phpunit"}
RUST={"Axum":"axum","Actix Web":"actix-web"}
GO={"Gin":"github.com/gin-gonic/gin","Fiber":"github.com/gofiber/fiber/v2","Echo":"github.com/labstack/echo/v4"}
DOTNET={"Blazor":"blazor","ASP.NET Core":"webapi","Entity Framework Core":"Microsoft.EntityFrameworkCore"}
REPOS={"adaptive":"adaptive-ai-orchestrator","skills":"ariel-agent-skills","control-room":"adaptive-control-room"}
GUIDE={"gateway":"https://docs.openclaw.ai/gateway","bridge":"https://github.com/oliveiraariel/adaptive-ai-orchestrator",
 "SQLcl":"https://www.oracle.com/database/sqldeveloper/technologies/sqlcl/","Dart":"https://dart.dev/get-dart",
 "Flutter SDK":"https://docs.flutter.dev/install","MongoDB":"https://www.mongodb.com/docs/manual/installation/",
 "Spring Boot":"https://start.spring.io/","Quarkus":"https://code.quarkus.io/","Micronaut":"https://micronaut.io/launch/",
 "JUnit":"https://junit.org/","Ktor":"https://start.ktor.io/","Phoenix":"https://hexdocs.pm/phoenix/installation.html"}
APT.update({'OpenJDK 17':'openjdk-17-jdk','bsdtar':'libarchive-tools'})
ROUTES={'Oracle SQL Developer Desktop':'Oracle Desktop'}
for route, group in [('APT',APT),('Flatpak',FLAT),('npm',JS),('Python',PYTHON),('npm-user',GLOBAL),('Composer',PHP),
                     ('Cargo',RUST),('Go',GO),('.NET',DOTNET),('GitHub',REPOS),('Guide',GUIDE),
                     ('Node.js',['node','npm']),('Oracle',['Oracle AI Database Free','Oracle HR']),
                     ('VS Code',['code','Oracle SQL Developer for VS Code']),('pip-user',['uv']),('Ruby',['Rails','Sinatra'])]:
    for key in group:
        assert key not in ROUTES
        ROUTES[key]=route
SYSTEM="/usr/bin:/bin"
ENV=dict(os.environ,DO_NOT_TRACK="1",OPENCLAW_NO_AUTO_UPDATE="1",OPENCLAW_TELEMETRY="0",PATH=f"{NODE}/bin:{BIN}:{SYSTEM}:/usr/local/bin",LC_ALL="C.UTF-8",GIT_TERMINAL_PROMPT="0",
         PIP_DISABLE_PIP_VERSION_CHECK="1",PIP_NO_INPUT="1",npm_config_audit="false",npm_config_fund="false")
class Stop(Exception):
    pass


ACTIVE=None


def report(**values):
    if ACTIVE:
        emit,row=ACTIVE
        emit({**row,**values})


APT_OPTIONS=('-o','Acquire::Retries=3','-o','DPkg::Lock::Timeout=60',
             '-o','Acquire::http::Timeout=30','-o','Acquire::https::Timeout=30')


def apt_reason(code,output):
    # Do not send raw repository URLs, proxy credentials or terminal text to the UI.
    if code in (126,127):
        return 'apt_auth'
    text=output.decode('utf8','replace').lower()
    for reason,needles in (
        ('apt_disk',('no space left','not enough free space','espaço insuficiente','sem espaço')),
        ('apt_dpkg',('dpkg was interrupted','dpkg foi interrompido','dpkg --configure -a')),
        ('apt_clock',('invalid for another','inválido por mais','não é válido até o momento','release file is not valid yet')),
        ('apt_tls',('certificate verification','certificate has expired','not valid yet','ainda não é válido','certificado')),
        ('apt_signature',('signature verification failed','not signed','não assinado','não é assinado','invalid signature','assinatura inválida','no_pubkey','expkeysig','badsig','is not signed','não está assinado','assinaturas inválidas')),
        ('apt_dns',('resolving','could not resolve','falha temporária resolvendo','resolver o nome','ao resolver')),
        ('apt_stale',('404 ','hash sum mismatch','file has unexpected size','was not found','tamanho inesperado')),
        ('apt_network',('connection failed','could not connect','network is unreachable','timed out','conectar','tempo limite','rede inacessível')),
        ('apt_lock',('não foi possível obter a trava','não foi possível obter o bloqueio','could not get lock','unable to acquire','held by process','bloqueio','obter trava','lock-frontend','/lists/lock')),
    ):
        if any(x in text for x in needles):
            return reason
    return 'apt_apply'


def apt_request(payload):
    print(json.dumps({'aptRequest':payload}),flush=True)
    error=json.loads(sys.stdin.readline())['error']
    if error:
        raise Stop(error)


def refresh_index(ids,action):
    (DATA/'apt-refresh-v1').unlink(missing_ok=True)
    if not os.access('/usr/bin/pkexec',os.X_OK):
        raise Stop('auth_missing')
    try:
        apt_request(dict(ids=ids,action=action))
    except Stop as error:
        if str(error)=='apt_apply':
            raise Stop('apt_index')
        raise
    DATA.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=DATA,delete=False) as mark:
        mark.write(b'ok')
    os.replace(mark.name,DATA/'apt-refresh-v1')
    return True


def needs_refresh(ids,action='install'):
    # A fresh review requires a refresh for every actual APT operation.
    # Native maintenance may use alternate package names (e.g. Firefox and Python).
    if action in ('update','reinstall'):
        names=sorted({p for item in ids for p in system_names(item)})
        return bool(names and installed(names))
    names=packages(ids)
    return bool(names and set(names)-set(installed(names)))


def apt_refresh_recent():
    # Only a successful refresh in this preparation flow is eligible for review.
    # This bound permits time to review without repeating authentication at apply.
    try:
        return 0 <= time.time()-(DATA/'apt-refresh-v1').stat().st_mtime < 21600
    except OSError:
        return False


def stream_operation(args,seconds):
    import selectors
    deadline=time.monotonic()+seconds
    proc=subprocess.Popen(args,cwd='/',env=ENV,stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    layers=0
    recent=b''
    try:
        with selectors.DefaultSelector() as sel:
            sel.register(proc.stdout,selectors.EVENT_READ)
            pending=b''
            while True:
                left=deadline-time.monotonic()
                if left<=0 or not sel.select(left):
                    raise Stop('timeout')
                chunk=os.read(proc.stdout.fileno(),32768)
                if not chunk:
                    break
                recent=(recent+chunk)[-65536:]
                lines=(pending+chunk).replace(b'\r',b'\n').split(b'\n')
                pending=lines.pop()[-4096:]
                for line in lines:
                    # APT reports a stage percentage for the whole transaction.
                    # Never forward raw messages, repository URLs or credentials.
                    match=re.match(rb'^(dlstatus|pmstatus):([^:]*)(?::[a-z][a-z0-9-]*)?:([0-9]+(?:\.[0-9]+)?):(.*)',line)
                    if match:
                        task='download' if match[1]==b'dlstatus' else 'packages'
                        detail=match[4].strip().lower()
                        if task=='packages':
                            if detail.startswith(b'preparing to configure'):
                                task='configure'
                            elif detail.startswith(b'preparing '):
                                task='prepare'
                            elif detail.startswith((b'unpacking',b'preparing to unpack',b'installing')):
                                task='unpack'
                            elif detail.startswith((b'configuring',b'setting up')):
                                task='configure'
                            elif detail.startswith(b'installed '):
                                task='installed'
                        args_progress=dict(task=task,percent=min(100,int(float(match[3]))))
                        if task!='download' and match[2]!=b'dpkg-exec' and re.fullmatch(rb'[a-z0-9][a-z0-9.+-]{0,99}',match[2]):
                            args_progress['package']=match[2].decode('ascii')
                        report(**args_progress)
                    elif line.startswith(b'Copying blob'):
                        layers+=1
                        report(task='layers',layers=layers)
                    elif b'Writing manifest' in line:
                        report(task='image')
        status=proc.wait(timeout=max(1,deadline-time.monotonic()))
        if status:
            if args[0]=='/usr/bin/apt-get':
                raise Stop(apt_reason(status,recent))
            raise Stop('command')
    finally:
        proc.stdout.close()
        if proc.poll() is None:
            proc.kill()
            proc.wait()


def apt_run(pins,changes,emit,row):
    emit(dict(phase='apt',id=row['id'],state='running',route='APT',task='simulate'))
    apt_request(dict(pins=pins,changes=changes))


def stack_root():
    legacy=DATA/'workspace-2.9'
    current=DATA/'workspace'
    return legacy if not current.exists() and (legacy/'equilibrio.enabled').is_file() else current


def run(*args, cwd=None, seconds=300, data=None, optional=False, extra_env=None, sql_stage=None):
    try:
        if args[:2] in (('/usr/bin/pkexec','/usr/bin/apt-get'),('/usr/bin/podman','pull')) and ACTIVE:
            stream_operation(args,seconds)
            return ''
        # dpkg checks for ldconfig and start-stop-daemon even with --no-act.
        env = dict(ENV, PATH='/usr/sbin:/usr/bin:/sbin:/bin') if args[0]=='/usr/bin/dpkg' else ENV
        out=subprocess.run(args,cwd=cwd or HOME,env={**env, **(extra_env or {})},input=data or "",capture_output=True,text=True,
                           errors="replace",timeout=seconds)
        if sql_stage:
            # SQL*Plus may echo credentials and SQL. Only propagate a numeric code.
            error=re.search(r'(?m)^\s*((?:ORA|SP2|PLS)-[0-9]{3,5}):',out.stdout+'\n'+out.stderr)
            if error:
                if sql_stage=='hr_login' and error[1] in ('ORA-12514','ORA-12541','ORA-12528'):
                    return error[1]
                raise Stop(sql_stage+':'+error[1])
            if out.returncode:
                raise Stop(sql_stage)
        if optional and 'sqlplus' in args and re.search(r'ORA-(12514|12541|12528)',out.stdout): return 'ORA-12514'
        if out.returncode == 0:
            return out.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        pass
    if optional:
        return None
    raise Stop("command")


def packages(ids):
    return sorted({pkg for item in ids if item in APT for pkg in APT[item].split()})


def installed(names):
    if not names:
        return {}
    raw=run('/usr/bin/dpkg-query','-W','-f=${Package} ${db:Status-Abbrev} ${Version}\\n')
    result={}
    for line in raw.splitlines():
        parts=line.split()
        if len(parts)==3 and parts[0] in names and parts[1] in ('ii','hi'):
            result[parts[0]]=parts[2]
    return result


class AptChanges(list):
    def __init__(self):
        super().__init__()
        self.updates=[]


def apt_plan(missing):
    if not missing:
        return AptChanges()
    out=run('/usr/bin/apt-get','-s','--no-remove','install',*missing,optional=True,seconds=45)
    if not out or re.search(r'^(Remv|Purg|E:)',out,re.M):
        return None
    changes=AptChanges()
    for line in out.splitlines():
        if not line.startswith('Inst '):
            continue
        match=re.match(r'^Inst ([a-z0-9.+:-]+) (?:\[([^\]]+)\] )?\(([0-9a-zA-Z.+:~-]+) ',line)
        if not match:
            return None
        pkg,old,new=match.groups()
        if old:
            # The resolver can require a newer library for a new tool.
            if pkg in missing or not version_text(old) or not version_text(new):
                return None
            if run('/usr/bin/dpkg','--compare-versions',old,'lt',new,optional=True) is None:
                return None
            changes.updates.append(f'{pkg} · {old} → {new}')
        changes.append(f'{pkg}={new}')
    if not set(missing).issubset({s.split('=')[0] for s in changes}):
        return None
    return changes


def apt_selection(ids,present):
    missing=[n for n in packages(ids) if n not in present]
    if not missing:
        return [],AptChanges(),{}
    if not os.access('/usr/bin/pkexec',os.X_OK):
        return [],AptChanges(),{n:'auth_missing' for n in missing}
    changes=apt_plan(missing)
    if changes is not None:
        return missing,changes,{}
    # Retry by tool to keep an unavailable package from blocking independent ones.
    accepted=[]
    changes=AptChanges()
    blocked={}
    for item in ids:
        group=[n for n in packages([item]) if n in missing and n not in accepted]
        if not group:
            continue
        trial=sorted(accepted+group)
        result=apt_plan(trial) if trial!=missing else None
        if result is None:
            for n in group:
                blocked[n]='apt_resolution'
        else:
            accepted,changes=trial,result
    return accepted,changes,blocked


FALLBACK={
    'Helm':'https://helm.sh/docs/intro/install/',
    'kubectl':'https://kubernetes.io/docs/tasks/tools/install-kubectl-linux/',
    'Valkey':'https://valkey.io/download/',
    'MySQL Workbench':'https://dev.mysql.com/downloads/workbench/',
}


def preview(ids):
    if not ids or len(ids)!=len(set(ids)) or any(x not in ROUTES for x in ids):
        raise Stop("selection")
    names=packages(ids)
    present=installed(names)
    missing,changes,blocked=apt_selection(ids,present)
    rows=[]
    live=DBFREE in ids and running_oracle()
    for x in ids:
        state='pending'
        reason=None
        if x in APT:
            if all(p in present for p in APT[x].split()):
                state='present'
            elif any(p in blocked for p in APT[x].split()):
                state='blocked'
                reason=next(blocked[p] for p in APT[x].split() if p in blocked)
        if x in FALLBACK and x in APT and reason=='apt_resolution' and not policy_versions(
                run('/usr/bin/apt-cache','policy',APT[x],optional=True)).get(APT[x]):
            state,reason='guide','manual_source'

        if x=='uv' and (DATA/'uv/bin/uv').is_file() and (BIN/'uv').resolve()==DATA/'uv/bin/uv':
            state='present'
        if x in GLOBAL and (BIN/GLOBAL[x]).is_file():
            try:
                if package_version(HOME/'.local/lib/node_modules'/GLOBAL[x],GLOBAL[x])[0]:
                    state='present'
            except (OSError,ValueError,AttributeError):
                state,reason='blocked','changed'
        if x==DESKTOP and desktop_ready():
            state='present'
        if x==EXT and extension_metadata():
            state='present'
        if live and (x==DBFREE or (x==HR and not os.path.lexists(DATA/'hr-disabled') and hr_ready())):
            state='present'
        if x in GUIDE:
            state='present' if guide_presence(x,[])[0] else 'guide'
        if x in FLAT:
            alt=DEB_ALT.get(x)
            if (alt and installed([alt])) or run(FP,'info',FLAT[x],optional=True) is not None:
                state='present'
            elif x=='MySQL Workbench':
                state,reason='guide','manual_source'
            elif not Path(FP).is_file():
                state='blocked'
        rows.append(dict(id=x,route=ROUTES[x],state=state,reason=reason,url=(GUIDE.get(x) or FALLBACK.get(x)) if state=='guide' else None,target=('Oracle · '+SQLVER+' · Linux RPM') if x==DESKTOP else APT.get(x) or FLAT.get(x) or JS.get(x) or PYTHON.get(x) or REPOS.get(x)))
    if 'STACK' in globals() and STACK.issubset(ids):
        for row in rows:
            if row['id'] in ('gateway','bridge'):
                row.update(route='OpenClaw',state='pending',url=None,target=GATE if row['id']=='gateway' else SKILL)
    plan=dict(rows=rows,packages=missing,changes=changes,updates=changes.updates,prior=[p+'='+v for p,v in present.items()])
    plan['revision']=hashlib.sha256(json.dumps(plan,sort_keys=True).encode()).hexdigest()
    return plan


def read_url(url,limit):
    with urllib.request.urlopen(url,timeout=40) as response:
        if not response.geturl().startswith("https://"):
            raise Stop("source")
        data=bytearray()
        total=int(getattr(response,'headers',{}).get('Content-Length') or 0)
        while block:=response.read(min(1024*1024,limit+1-len(data))):
            data.extend(block)
            if len(data)>=1024*1024:
                report(task='download',received=len(data),total=total)
        data=bytes(data)
        if len(data)>limit:
            raise Stop("source")
        return data


def node():
    binary=shutil.which("node",path=ENV["PATH"])
    if binary:
        version=run(binary,"--version")
        if not re.fullmatch(r'v\d+\.\d+\.\d+',version):
            raise Stop("version")
        parts=tuple(map(int,version[1:].split(".")))
        if parts[0] not in (24,26) or parts < ((24,22,1) if parts[0]==24 else (26,12,1)):
            raise Stop("node")
        return "present"
    if NODE.exists() or NODE.is_symlink() or any(os.path.lexists(BIN/k) for k in ('node','npm','npx')):
        raise Stop("conflict")
    releases=json.loads(read_url("https://nodejs.org/dist/index.json",8_000_000))
    version=next(r['version'] for r in releases if r.get('lts') and re.fullmatch(r'v(24|26)\.\d+\.\d+',r['version']) and 'linux-x64' in r['files'])
    base="https://nodejs.org/dist/"+version+"/"
    name="node-"+version+"-linux-x64.tar.xz"
    hashes=read_url(base+"SHASUMS256.txt",200000).decode().splitlines()
    sha=next(x.split()[0] for x in hashes if x.split()[-1]==name)
    archive=read_url(base+name,130_000_000)
    if hashlib.sha256(archive).hexdigest()!=sha:
        raise Stop("integrity")
    import tarfile,io
    with tempfile.TemporaryDirectory(dir=DATA) as tmp:
        with tarfile.open(fileobj=io.BytesIO(archive),mode='r:xz') as tar:
            tar.extractall(tmp,filter="data")
        dest=Path(tmp)/name[:-7]
        if run(dest/'bin/node','--version')!=version:
            raise Stop("version")
        dest.rename(NODE)
    BIN.mkdir(parents=True,exist_ok=True)
    for name in ("node","npm","npx"):
        link=BIN/name
        if not link.is_symlink() and not link.exists():
            link.symlink_to(NODE/"bin"/name)
    return "done"


def flat(item):
    app=FLAT[item]
    command="/usr/bin/flatpak"
    if run(command,"info",app,optional=True) is not None:
        return "present"
    remotes=run(command,"--user","remotes","--columns=name,url")
    if not re.search(r"^flathub\s+https://(dl\.)?flathub.org/repo/?\s*$",remotes,re.M):
        run(command,"--user","remote-add","--if-not-exists","flathub","https://flathub.org/repo/flathub.flatpakrepo")
        if not re.search(r"^flathub\s+https://(dl\.)?flathub.org/repo/?\s*$",run(command,"--user","remotes","--columns=name,url"),re.M):
            raise Stop("source")
    run(command,"--user","install","--noninteractive","-y","flathub",app,seconds=1200)
    run(command,"--user","info",app)
    return "done"

DESKTOP='Oracle SQL Developer Desktop'
SQLVER='26.2.0.186.2220'
BSDTAR=Path('/usr/bin/bsdtar')
JDK17=Path('/usr/lib/jvm/java-17-openjdk-amd64')
RPM='https://download.oracle.com/otn_software/java/sqldeveloper/sqldeveloper-26.2.0-186.2220.noarch.rpm'


def fetch_rpm(path):
    h=hashlib.sha1()
    size=0
    try:
        with urllib.request.urlopen(RPM,timeout=90) as response, path.open('xb') as out:
            if not response.geturl().startswith('https://download.oracle.com/'):
                raise Stop('source')
            while block:=response.read(1024*1024):
                size+=len(block)
                if size>1200*1024*1024:
                    raise Stop('source')
                h.update(block)
                out.write(block)
                report(task='download',received=size,total=int(getattr(response,'headers',{}).get('Content-Length') or 0))
    except OSError:
        raise Stop('desktop_download')
    if h.hexdigest()!='80dfe33e032c043fc890e86366d62d6a0552f2b2':
        raise Stop('integrity')


def desktop_ready():
    root,menu=paths(DESKTOP)
    return (not root.is_symlink() and not menu.is_symlink() and menu.is_file()
            and (root/'sqldeveloper.sh').is_file() and (root/'devstation-launch').is_file()
            and (JDK17/'bin/java').is_file())


def install_desktop():
    import shlex
    root,menu=paths(DESKTOP)
    if desktop_ready():
        return 'present'
    if any(os.path.lexists(f) for f in (root,menu)):
        raise Stop('conflict')
    menu.parent.mkdir(parents=True,exist_ok=True)
    if menu.parent.resolve()!=menu.parent or DATA.resolve()!=DATA:
        raise Stop('conflict')
    if not (JDK17/'bin/java').is_file() or not BSDTAR.is_file():
        raise Stop('dependency')
    if shutil.disk_usage(DATA).free<3*1024**3:
        raise Stop('desktop_space')
    if not re.fullmatch(r'/[a-zA-Z0-9 _./-]+',str(root)):
        raise Stop('conflict')
    with tempfile.TemporaryDirectory(dir=DATA) as tmp:
        base=Path(tmp)
        rpm=base/'oracle.rpm'
        fetch_rpm(rpm)
        report(task='extract')
        unpack=base/'unpacked'
        unpack.mkdir()
        run(str(BSDTAR),'--no-same-owner','--no-same-permissions','-xf',rpm,cwd=unpack)
        matches=[x for x in unpack.rglob('sqldeveloper.sh') if (x.parent/'sqldeveloper/bin').is_dir()]
        if len(matches)!=1:
            raise Stop('desktop_layout')
        src=matches[0].parent
        if src.resolve()!=src or any(p.is_symlink() and not p.resolve().is_relative_to(src) for p in src.rglob('*')):
            raise Stop('conflict')
        if matches[0].is_symlink() or not matches[0].is_file():
            raise Stop('desktop_layout')
        matches[0].chmod(0o700)
        launcher=src/'devstation-launch'
        with launcher.open('x') as script:
            print('#!/bin/sh','set -e','export JAVA_HOME='+str(JDK17),
                  'export PATH="$JAVA_HOME/bin:$PATH"','cd '+shlex.quote(str(root)),
                  'exec ./sqldeveloper.sh',sep=chr(10),file=script)
        launcher.chmod(0o700)
        icon=next((root/p.relative_to(src) for p in src.rglob('sqldeveloper.png') if p.is_file()),'applications-development')
        shortcut=base/'desktop'
        with shortcut.open('x') as out:
            print('[Desktop Entry]','Name=Oracle SQL Developer','Type=Application',
                  'Exec="'+str(root/'devstation-launch')+'"','Icon='+str(icon),
                  'Terminal=false','Categories=Development;Database;',sep=chr(10),file=out)
        shortcut.chmod(0o700)
        if os.path.lexists(root):
            raise Stop('conflict')
        src.rename(root)
        try:
            os.link(shortcut,menu)
        except OSError:
            root.rename(src)
            raise Stop('conflict')
    return 'done'


def hr_ready():
    try:
        answer=sql("""select 'HR_READY' from dba_users where username='HR' and account_status='OPEN'
and (select count(*) from dba_tables where owner='HR' and table_name in
('EMPLOYEES','DEPARTMENTS','LOCATIONS','REGIONS','COUNTRIES','JOBS','JOB_HISTORY'))=7;""",seconds=6)
        return 'HR_READY' in answer
    except Stop:
        return False


def running_oracle():
    try:
        info=json.loads(run(POD,'inspect','--type','container',ORACLE,seconds=5))[0]
        return info['Config']['Labels'].get('io.devstation.study')=='1' and info['State']['Running']
    except (Stop,KeyError,ValueError,IndexError,TypeError):
        return False


def sql(text,seconds=60,*,stage=None):
    result=run('/usr/bin/podman','exec','-i',ORACLE,'sqlplus','-s','/ as sysdba',
               sql_stage=stage,data='whenever sqlerror exit failure\nset heading off feedback off echo off\nalter session set container=FREEPDB1;\n'+text+'\nexit\n',seconds=seconds)
    if re.search(r'(ORA|SP2)-\d+',result):
        raise Stop("oracle")
    return result


def start_database(token,image_id,lite=False):
    run('/usr/bin/podman','run','-d','--name',ORACLE,'--label','io.devstation.study=1',
        '--label','io.devstation.storage='+token,'--label','io.devstation.edition='+('lite' if lite else 'full'),'--secret=devstation-'+token+',target=oracle_pwd',
        '-p','127.0.0.1:1521:1521','-v','devstation-data-'+token+':/opt/oracle/oradata',image_id)


def hr_storage(record):
    token=record['Config']['Labels'].get('io.devstation.storage','')
    if (record['Config']['Labels'].get('io.devstation.study')!='1'
        or not re.fullmatch('[0-9a-f]{12}',token)
        or not any(m.get('Name')=='devstation-data-'+token and
                   m.get('Destination')=='/opt/oracle/oradata' for m in record['Mounts'])):
        raise Stop('hr_volume')
    return token


def resume_hr(record):
    marker=DATA/'hr-disabled'
    if not os.path.lexists(marker):
        if not hr_ready():
            raise Stop('hr_locked')
        return 'present'
    token=hr_storage(record)
    cid=record.get('Id','')
    if (not re.fullmatch('[0-9a-f]{64}',cid) or marker.is_symlink() or not marker.is_file()
        or marker.stat().st_uid!=os.getuid() or marker.stat().st_size>128):
        raise Stop('hr_volume')
    saved=marker.read_text()
    if saved!='volume:'+token and saved!=cid:
        # Beta 2.4 stored a transient container ID. Require a recorded lock,
        # removal and subsequent managed database restore before adoption.
        if not re.fullmatch('[0-9a-f]{64}',saved):
            raise Stop('hr_volume')
        con=db()
        try:
            receipt_db=read_receipt(con,DBFREE)
            restored=con.execute("""SELECT 1 FROM operations l JOIN operations r ON r.rowid>l.rowid
                JOIN operations d ON d.rowid>r.rowid WHERE l.tool=? AND l.state='locked'
                AND r.tool=? AND r.state='removed' AND d.tool=? AND d.state='done' LIMIT 1""",
                (HR,DBFREE,DBFREE)).fetchone()
            if not restored or receipt_db.get('signature')!=cid:
                raise Stop('hr_volume')
        finally:
            con.close()
    if run(POD,'port',cid,'1521/tcp').strip()!='127.0.0.1:1521':
        raise Stop('hr_port')
    run(POD,'secret','exists','devstation-'+token)
    helper={'__name__':'helper'}
    exec(HR_HELPER,helper)
    helper['DATA']=DATA
    try:
        password=helper['password']()
    except Exception:
        raise Stop('hr_credentials') from None
    status=sql("select account_status from dba_users where username='HR';").strip()
    if status=='LOCKED':
        sql('alter user HR account unlock;')
    elif status!='OPEN':
        raise Stop('hr_locked')
    if not hr_ready():
        raise Stop('hr_locked')
    try:
        helper['verify'](cid,password)
    except Exception as exc:
        raise Stop('hr_partial' if str(exc)=='tables' else 'hr_login') from None
    marker.unlink()
    return 'done'


def hr_tablespace(token):
    if not re.fullmatch('[a-f0-9]{12}',token):
        raise Stop('hr_volume')
    dedicated='DS_HR_'+token.upper()
    # Only an explicit empty result permits DDL. Never infer absence from
    # blank SQL*Plus output, line wrapping or a failed query.
    query=f"""set pagesize 0 linesize 512 trimout on tab off
set define off
select case when ts is null then 'DS_NONE' else 'DS_TS=' || ts end from (
 select min(tablespace_name) keep (dense_rank first order by
 case tablespace_name when 'USERS' then 1 when '{dedicated}' then 2 else 3 end) ts
 from dba_tablespaces
 where contents='PERMANENT' and status='ONLINE'
 and tablespace_name not in ('SYSTEM','SYSAUX')
 and (tablespace_name in ('USERS','{dedicated}') or tablespace_name=(
 select property_value from database_properties where property_name='DEFAULT_PERMANENT_TABLESPACE'))
);"""
    result=sql(query,stage='hr_storage').strip()
    if result=='DS_NONE':
        # Session-local OMF destination inside the validated persistent mount.
        # Oracle chooses a new filename. Never reuse or overwrite a datafile.
        sql(f"""alter session set db_create_file_dest='/opt/oracle/oradata';
create tablespace {dedicated} datafile size 16M autoextend on next 8M maxsize 128M;""",
            stage='hr_allocate')
        result=sql(query,stage='hr_storage').strip()
        if result!='DS_TS='+dedicated:
            raise Stop('hr_allocate')
    match=re.fullmatch(r'DS_TS=([A-Z][A-Z0-9_#$]{0,127})',result)
    if not match or match[1] in ('SYSTEM','SYSAUX'):
        raise Stop('hr_storage')
    return match[1]


def provision_hr(token,found):
    # Never grant privileges to an unrelated HR account. Bind retry to the
    # managed volume and Oracle user ID, not just a saved password file.
    pending=DATA/'hr-grant.pending'
    if found and not os.path.lexists(pending):
        return
    if pending.is_symlink():
        raise Stop('hr_credentials')
    if not found:
        space=hr_tablespace(token)
        sql(f'create user HR identified by "hr" default tablespace "{space}" quota 100M on "{space}";',
            stage='hr_create')
    uid=sql("select to_char(user_id,'FM999999999999') from dba_users where username='HR';",
            stage='hr_grant').strip()
    if not re.fullmatch(r'[0-9]{1,12}',uid):
        raise Stop('hr_grant')
    identity=token+':'+uid
    if found:
        if not pending.is_file() or pending.stat().st_uid!=os.getuid() or pending.read_text()!=identity:
            raise Stop('hr_partial')
    else:
        with tempfile.NamedTemporaryFile(dir=DATA,mode='w',delete=False) as marker:
            marker.write(identity)
        Path(marker.name).replace(pending)
    sql('grant create session,create table,create view,create sequence,create procedure,create trigger to HR;',
        stage='hr_grant')
    pending.unlink()


def wait_hr_listener():
    for _ in range(45):
        status=run(POD,'exec',ORACLE,'lsnrctl','services',optional=True,seconds=6) or ''
        if re.search(r'(?im)^\s*service\s+"freepdb1(?:[.][^"]*)?"(?:(?!\n\s*service ")[\s\S])*?status\s+READY\b',status):
            break
        time.sleep(2)
    else:
        raise Stop('hr_listener')


def oracle(item,lite=False):
    pod='/usr/bin/podman'
    info=run(pod,'inspect','--type','container',ORACLE,optional=True)
    exists=info is not None
    if exists:
        record=json.loads(info)[0]
        if record['Config']['Labels'].get('io.devstation.study')!='1':
            raise Stop("conflict")
        if not record['State']['Running']:
            run(pod,'start',ORACLE)
    elif item=="Oracle AI Database Free":
        saved=DATA/'oracle-volume.json'
        if saved.is_file():
            backup=json.loads(saved.read_text())
            token=backup['token']
            image_id=backup['image']
            if not re.fullmatch('[0-9a-f]{12}',token) or not re.fullmatch('(?:sha256:)?[0-9a-f]{64}',image_id):
                raise Stop('changed')
            run(pod,'volume','exists','devstation-data-'+token)
            run(pod,'secret','exists','devstation-'+token)
            run(pod,'image','exists',image_id)
            start_database(token,image_id,backup.get('lite') is True)
            saved.unlink()
            oracle(item)
            return 'done'
        if shutil.disk_usage(HOME).free < 15*1024**3:
            raise Stop("space")
        image='container-registry.oracle.com/database/free:' + ('23.26.3.0-lite-amd64' if lite else 'latest')
        report(task='oraclePullLite' if lite else 'oraclePull')
        run(pod,'pull',image,seconds=2400)
        report(task='oracleStart')
        image_id=run(pod,'image','inspect','--format','{{.Id}}',image)
        token=secrets.token_hex(6)
        secret='devstation-'+token
        volume='devstation-data-'+token
        password='Ds9'+secrets.token_hex(12)
        run(pod,'secret','create',secret,'-',data=password)
        run(pod,'volume','create',volume)
        start_database(token,image_id,lite)
    else:
        raise Stop('oracle')
    if item in (DBFREE,HR):
        try:
            current=record if exists else json.loads(run(pod,'inspect',ORACLE))[0]
            token=current['Config']['Labels']['io.devstation.storage']
            if not re.fullmatch('[a-f0-9]{12}',token) or not any(m.get('Name')=='devstation-data-'+token and m.get('Destination')=='/opt/oracle/oradata' for m in current['Mounts']):
                raise Stop('hr_volume')
        except (KeyError,TypeError,IndexError,ValueError): raise Stop('hr_volume')
    report(task='database')
    for _ in range(90):
        try:
            if 'DS_READY' in sql("select 'DS_READY' from v$pdbs where name='FREEPDB1' and open_mode='READ WRITE';",seconds=8):
                break
        except Stop:
            pass
        time.sleep(4)
    else:
        raise Stop('hr_start')
    if item=="Oracle AI Database Free":
        return 'present' if exists else 'done'
    report(task='checkHR')
    found="HR_FOUND" in sql("select 'HR_FOUND' from dba_users where username='HR';")
    credentials=DATA/'oracle-hr.txt'
    expected="127.0.0.1:1521/FREEPDB1\nHR\nhr\n"
    if found:
        state=sql("""select case when count(*)=0 then 'HR_EMPTY'
when count(case when object_type='TABLE' and object_name in
('EMPLOYEES','DEPARTMENTS','LOCATIONS','REGIONS','COUNTRIES','JOBS','JOB_HISTORY') then 1 end)=7
then 'HR_OK' else 'HR_PARTIAL' end from dba_objects where owner='HR';""")
        if 'HR_OK' in state:
            return resume_hr(record)
        if 'HR_EMPTY' not in state or not credentials.is_file():
            raise Stop('hr_partial')
    if credentials.is_symlink() or (credentials.exists() and
            (not credentials.is_file() or credentials.stat().st_uid!=os.getuid()
             or credentials.stat().st_mode & 0o077 or credentials.read_text()!=expected)):
        raise Stop('hr_credentials')
    scripts=[]
    for name,sha in [('hr_create','19bb40fdad9ff31b66aad4bb2eff1a13b730fec2f39eb13f25bd157c980e023f'),
                     ('hr_populate','420375c58700178b74949ccfc1a7b22bc2fd305c486fc558fca43f8ce3ddc4df')]:
        data=HR_BUNDLE[name].encode() if 'HR_BUNDLE' in globals() else read_url("https://raw.githubusercontent.com/oracle-samples/db-sample-schemas/main/human_resources/"+name+".sql",150000)
        if hashlib.sha256(data).hexdigest()!=sha:
            raise Stop("integrity")
        scripts.append(data.decode())
        report(task='scripts',percent=len(scripts)*50)
    report(task='listener')
    if run(pod,'port',ORACLE,'1521/tcp').strip()!='127.0.0.1:1521':
        raise Stop('hr_port')
    # A local SYSDBA session can succeed before the PDB has registered with the listener.
    wait_hr_listener()
    report(task='hrLogin')
    if not credentials.exists():
        with os.fdopen(os.open(credentials,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'w') as out:
            out.write(expected)
    provision_hr(token,found)
    cmd=(pod,'exec','-i',ORACLE,'sqlplus','-L','-s','/nolog')
    connect='whenever sqlerror exit failure rollback\nconnect HR/"hr"@//127.0.0.1:1521/FREEPDB1\n'
    for attempt in range(6):
        login=run(*cmd,sql_stage='hr_login',data=connect+"select 'LOGIN_OK' from dual;\nexit\n",optional=True,seconds=10) or ''
        if 'LOGIN_OK' in login: break
        if stop_requested(): raise Stop('stopped')
        # Only retry transient listener errors, never a rejected credential.
        if not re.search(r'ORA-(12514|12541|12528)',login): raise Stop('hr_login')
        time.sleep(3)
    else: raise Stop('hr_listener')
    report(task='schema')
    output=run(*cmd,sql_stage='hr_verify',data=connect+'set define off\nset sqlblanklines on\n'+'\n'.join(scripts)+'\ncommit;\nexit\n',optional=True)
    report(task='checkHR')
    if output is None or re.search(r'(ORA|SP2)-[0-9]+',output) or not hr_ready() or 'HR_OK' not in sql("select 'HR_OK' from hr.employees having count(*)=107;"):
        raise Stop('hr_verify')
    return 'done'


def project(item,root):
    if item in JS:
        package=JS[item]
        if not (root/'package.json').exists():
            (root/'package.json').write_text('{"name":"devstation","version":"1.0.0","private":true}')
        run("npm","install","--ignore-scripts","--save-exact","--registry=https://registry.npmjs.org",package,cwd=root,seconds=600)
        run("npm","ls","--depth=0",package,cwd=root)
    elif item in PYTHON:
        python=root/'.venv/bin/python'
        if not python.exists():
            run('/usr/bin/python3','-I','-m','venv',root/'.venv')
        run(python,'-I','-m','pip','--isolated','install','--only-binary=:all:',PYTHON[item],cwd=root,seconds=600)
        run(python,'-I','-m','pip','show',PYTHON[item],cwd=root)
    elif item in PHP:
        run('/usr/bin/composer','--no-plugins','--no-scripts','--no-interaction','require',PHP[item],cwd=root)
        run('/usr/bin/composer','--no-plugins','show',PHP[item],cwd=root)
    elif item in GO:
        if not (root/'go.mod').exists():
            run('go','mod','init','example.local/study',cwd=root)
        run('go','get',GO[item]+'@latest',cwd=root)
        run('go','list','-m',GO[item],cwd=root)
    elif item in RUST:
        if not (root/'Cargo.toml').exists():
            run('cargo','init','--name','devstation','--vcs','none',cwd=root)
        run('cargo','add',RUST[item],cwd=root)
        run('cargo','generate-lockfile',cwd=root)
        if RUST[item] not in (root/'Cargo.toml').read_text():
            raise Stop("verify")
    elif item in DOTNET:
        dest=root/('App'+str(list(DOTNET).index(item)))
        run('dotnet','new','classlib' if item=='Entity Framework Core' else DOTNET[item],'-o',dest,cwd=root)
        if item=='Entity Framework Core':
            run('dotnet','add','package',DOTNET[item],cwd=dest)
        run('dotnet','restore',cwd=dest)
    elif item in ('Rails','Sinatra'):
        run('gem','install',item.lower(),'--no-document','--install-dir',root/'gems',cwd=root)
        if not list((root/'gems/specifications').glob(item.lower()+'-*.gemspec')):
            raise Stop("verify")
    else:
        raise Stop("unsupported")
    if not project_info(item,root)[0]:
        raise Stop('verify')
    return "done"


def execute(item,work,lite=False):
    if item==DESKTOP:
        return install_desktop()
    if item in FLAT:
        return flat(item)
    if item=='node':
        return node()
    if item=='npm':
        run("npm","--version")
        return "present"
    if item in GLOBAL:
        pkg=GLOBAL[item]
        if shutil.which(pkg,path=ENV["PATH"]):
            run(pkg,"--version",seconds=60)
            return "present"
        if os.path.lexists(HOME/'.local/lib/node_modules'/pkg) or os.path.lexists(BIN/pkg):
            raise Stop('conflict')
        run("npm","install","--global","--prefix",HOME/'.local',"--registry=https://registry.npmjs.org","openclaw@2026.12.16" if item=="openclaw" else pkg,seconds=900)
        run(BIN/pkg,"--version",seconds=60)
    elif item=='uv':
        if (DATA/'uv/bin/uv').exists():
            run(DATA/'uv/bin/uv','--version')
            return 'present'
        if os.path.lexists(BIN/'uv'):
            raise Stop('conflict')
        if not (DATA/'uv/bin/uv').exists():
            if (DATA/'uv').exists():
                raise Stop('conflict')
            run('/usr/bin/python3','-I','-m','venv',DATA/'uv')
            run(DATA/'uv/bin/python','-I','-m','pip','--isolated','install','--only-binary=:all:','uv')
        run(DATA/'uv/bin/uv','--version')
        BIN.mkdir(exist_ok=True,parents=True)
        if not (BIN/'uv').exists():
            (BIN/'uv').symlink_to(DATA/'uv/bin/uv')
    elif item in REPOS:
        repo=REPOS[item]
        url='https://github.com/oliveiraariel/'+repo+'.git'
        dest=HOME/'Projetos'/repo
        if dest.exists():
            if dest.is_symlink() or not (dest/".git").is_dir() or run('/usr/bin/git','-C',dest,'remote','get-url','origin')!=url:
                raise Stop("conflict")
            if not repo_revision(dest):
                raise Stop('changed')
            return 'present'
        dest.parent.mkdir(parents=True,exist_ok=True)
        if run('/usr/bin/git','clone','--depth=1',url,dest,optional=True) is None:
            raise Stop('repo_access')
        run('/usr/bin/git','-C',dest,'rev-parse','--verify','HEAD')
    elif item in ('Oracle HR','Oracle AI Database Free'):
        return oracle(item,lite)
    elif item=='Oracle SQL Developer for VS Code':
        ext='Oracle.sql-developer'
        code=extension()
        if ext_version():
            return 'present'
        if not code.is_file():
            raise Stop("editor")
        run(code,'--install-extension',ext)
        if ext.lower() not in run(code,'--list-extensions').lower().splitlines():
            raise Stop("verify")
    else:
        return project(item,work())
    return "done"


def db():
    DATA.mkdir(mode=0o700,parents=True,exist_ok=True)
    path=DATA/'operations.sqlite'
    if path.is_symlink() or DATA.is_symlink():
        raise Stop('storage')
    con=sqlite3.connect(path,timeout=5)
    con.execute("CREATE TABLE IF NOT EXISTS operations (started INTEGER, tool TEXT, state TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS receipts (tool TEXT PRIMARY KEY,detail TEXT NOT NULL)")
    con.execute("CREATE TABLE IF NOT EXISTS uses (tool TEXT,owner TEXT,PRIMARY KEY(tool,owner))")
    return con


def history():
    if not (DATA/'operations.sqlite').exists():
        return []
    con=db()
    return [dict(started=t,tool=i,status='open' if s.endswith('running') or s=='removing' else 'closed',operation=s.split('_')[0] if s.startswith(('update_','reinstall_')) else 'verify' if s=='present' else s if s in ('archived','locked','removed','remove_failed','removing') else 'install',
                 passed=int(s in ('update_done','reinstall_done','done','present','removed','archived','locked')),checks=1) for t,i,s in con.execute(
        'SELECT started,tool,state FROM operations ORDER BY rowid DESC LIMIT 50') if i in ROUTES]


# Only catalogue identifiers enter this layer. Stored paths never become commands.
PROJECTS = set(JS)|set(PYTHON)|set(PHP)|set(GO)|set(DOTNET)|set(RUST)|{'Rails','Sinatra'}
POD='/usr/bin/podman'
FP='/usr/bin/flatpak'
DBFREE='Oracle AI Database Free'
HR='Oracle HR'
EXT='Oracle SQL Developer for VS Code'
PROTECTED={'python3','ca-certificates'}
def track(con,item,profile,receipt=None):
    with con:
        if receipt:
            con.execute('INSERT OR REPLACE INTO receipts VALUES (?,?)',(item,json.dumps(receipt,sort_keys=True)))
        con.execute('INSERT OR IGNORE INTO uses VALUES (?,?)',(item,profile))


def read_receipt(con,item):
    row=con.execute('SELECT detail FROM receipts WHERE tool=?',(item,)).fetchone()
    return json.loads(row[0]) if row else {}


def stamp(paths):
    dig=hashlib.sha256()
    def visit(p):
        st=p.lstat()
        dig.update(json.dumps([str(p),st.st_mode,st.st_size,st.st_mtime_ns]).encode())
        if p.is_symlink():
            dig.update(os.fsencode(p.readlink()))
        elif p.is_dir():
            for child in sorted(p.iterdir()):
                visit(child)
        elif p.is_file():
            with p.open('rb') as stream:
                dig.update(hashlib.file_digest(stream,'sha256').digest())
        else:
            raise Stop('changed')
    for path in paths:
        if path.parent.resolve()!=path.parent:
            raise Stop('changed')
        visit(path)
    return dig.hexdigest()


def paths(item,folder=''):
    if item==DESKTOP:
        return [DATA/'sqldeveloper',DATA.parent/'applications/ai-devstation-sqldeveloper.desktop']
    if item in PROJECTS:
        if not re.fullmatch(r'DevStation-Projeto-[a-z0-9_]{8}',folder):
            raise Stop('changed')
        root=HOME/folder
        if root.is_symlink() or not root.is_dir():
            raise Stop('changed')
        return [root]
    if item in REPOS:
        return [HOME/'Projetos'/REPOS[item]]
    if item=='code':
        return [DATA/'vscode',BIN/'code',DATA.parent/'applications/ai-devstation-code.desktop']
    if item=='uv':
        return [DATA/'uv',BIN/'uv']
    if item=='node':
        return [NODE]+[BIN/n for n in ('node','npm','npx') if (BIN/n).is_symlink() and (BIN/n).readlink()==NODE/'bin'/n]
    if item in GLOBAL:
        root=HOME/'.local/lib/node_modules'/GLOBAL[item]
        links=[p for p in sorted(BIN.iterdir()) if p.is_symlink() and p.resolve().is_relative_to(root)]
        if BIN/GLOBAL[item] not in links:
            raise Stop('conflict')
        return [root]+links
    return []


def extension_metadata():
    for p in (HOME/'.vscode/extensions').glob('oracle.sql-developer-*/package.json'):
        try:
            obj=json.loads(read_meta(p))
            if isinstance(obj,dict) and str(obj.get('publisher','')).lower()=='oracle' and str(obj.get('name','')).lower()=='sql-developer':
                return version_text(obj.get('version'))
        except (ValueError,OSError):
            continue
    return None


def extension():
    for binary in (DATA/'vscode/bin/code',Path('/usr/bin/code')):
        if binary.is_file():
            return binary
    raise Stop('editor')


def ext_version():
    for line in run(extension(),'--list-extensions','--show-versions').splitlines():
        if line.lower().startswith('oracle.sql-developer@'):
            return line.split('@',1)[1]
    return ''


def footprint(item,folder=''):
    if item in FLAT:
        return run(FP,'--user','info','--show-commit',FLAT[item])
    if item==EXT:
        return ext_version()
    if item in (HR,DBFREE):
        rec=json.loads(run(POD,'inspect','--type','container',ORACLE))[0]
        if rec['Config']['Labels'].get('io.devstation.study')!='1' or not re.fullmatch('[0-9a-f]{64}',rec['Id']):
            raise Stop('conflict')
        return rec['Id']
    return stamp(paths(item,folder))


def receipt(item,folder='',prior=None):
    files=paths(item,folder)
    version=SQLVER if item==DESKTOP else ''
    if item=='code':
        version=json.loads((files[0]/'resources/app/package.json').read_text())['version']
    elif item in GLOBAL:
        version=json.loads((files[0]/'package.json').read_text())['version']
    elif item in ('node','uv'):
        version=tool_release(run(files[0]/'bin'/item,'--version'))
        if not version:
            raise Stop('verify')
    signature=footprint(item,folder)
    if not signature:
        raise Stop('verify')
    return dict(route=ROUTES[item],signature=signature,version=version or signature[:12],folder=folder,
                files=list(map(str,files)),scope='project' if folder else 'user',prior=prior or {})


def removal_packages(names):
    # dpkg does not resolve extra removals. Refuse held, protected and essential packages.
    for pkg in names:
        status=run('/usr/bin/dpkg-query','-W','-f=${db:Status-Abbrev}|${Essential}|${Protected}|${Priority}',pkg)
        fields=status.split('|')
        if len(fields)!=4 or fields[0].strip()!='ii' or 'yes' in fields or fields[-1] in ('required','important'):
            raise Stop('protected')
    try:
        run('/usr/bin/dpkg','--no-act','--remove',*names)
    except Stop:
        raise Stop('remove_check')


def inspect_removal(item,rec,individual):
    row=dict(id=item,route=ROUTES[item],state='pending',external=not bool(rec),target='')
    if item in ('gateway','bridge') and rec and rec.get('route')=='OpenClaw':
        name=GATE if item=='gateway' else ROOM
        if os.path.lexists(unit_path(name)) and not own_unit(name):
            raise Stop('workspace_existing')
        row.update(route='OpenClaw',target=name)
        return row
    if item in PROTECTED or item in GUIDE or item=='npm':
        raise Stop('bundled' if item=='npm' else 'protected')
    if not rec and not individual:
        raise Stop('prior')
    if item=='code' and not rec and ((DATA/'vscode').is_symlink() or (HOME/'.local/share/flatpak/app/com.visualstudio.code').exists() or Path('/var/lib/flatpak/app/com.visualstudio.code').exists()):
        raise Stop('conflict')
    alt=DEB_ALT.get(item) if item in FLAT and not rec else None
    if alt and installed([alt]) and run(FP,'info',FLAT[item],optional=True) is not None:
        raise Stop('conflict')
    if item in APT or (alt and installed([alt])) or (item=='code' and not rec and not (DATA/'vscode').exists()):
        names=APT[item].split() if item in APT else [alt or 'code']
        if rec:
            names=[n for n in names if n in rec.get('packages',{})]
        versions=installed(names)
        if not names or len(versions)!=len(names) or (rec and rec['packages']!=versions):
            raise Stop('changed')
        if item=='code' and (Path('/usr/bin/code').resolve()!=Path('/usr/share/code/bin/code') or
                             (BIN/'code').exists() or Path('/snap/bin/code').exists()):
            raise Stop('conflict')
        if not Path('/usr/bin/pkexec').is_file():
            raise Stop('apt')
        removal_packages(names)
        row.update(route='APT',target=', '.join(k+' '+v for k,v in versions.items()),packages=versions)
    elif item in FLAT:
        version=footprint(item)
        if not version or (rec and version!=rec['signature']):
            raise Stop('changed')
        row.update(target=FLAT[item],signature=version)
    elif item=='code' and not rec:
        root,link,menu=paths(item)
        if (root.is_symlink() or not link.is_symlink() or link.readlink()!=root/'bin/code'
            or not (root/'code').is_file() or menu.is_symlink() or str(root) not in menu.read_text()
            or Path('/usr/bin/code').exists() or Path('/snap/bin/code').exists()):
            raise Stop('conflict')
        row.update(target=str(root),signature=stamp([root,link,menu]),archive=True)
    elif not rec:
        raise Stop('prior')
    else:
        folder=rec.get('folder','')
        files=paths(item,folder)
        signature=footprint(item,folder)
        if rec['route']!=ROUTES[item]:
            raise Stop('changed')
        if signature!=rec['signature']:
            # First launch can modify SQL Developer's tree. Archive the reviewed
            # workspace intact, including changes, only for our own fixed paths.
            if item!=DESKTOP or rec.get('files')!=list(map(str,files)) or folder:
                raise Stop('changed')
            root,menu=files
            launcher=root/'devstation-launch'
            if (root.is_symlink() or menu.is_symlink() or launcher.is_symlink()
                or not launcher.is_file() or not menu.is_file()
                or 'Exec="'+str(launcher)+'"' not in menu.read_text().splitlines()):
                raise Stop('changed')
            row['modified']=True
        row.update(target=str(files[0]) if files else item,signature=signature,
                   archive=bool(files),folder=folder)
    return row


def remove_batch(rows):
    names=list(dict.fromkeys(name for row in rows for name in row['packages']))
    removal_packages(names)
    reason='verify'
    try:
        run('/usr/bin/pkexec','/usr/bin/dpkg','--remove',*names,cwd=Path('/'),seconds=1800)
    except Stop as ex:
        # dpkg may have removed only part of the group.
        reason=str(ex)
    status=run('/usr/bin/dpkg-query','-W','-f=${Package} ${db:Status-Abbrev}\n')
    records=[line.split() for line in status.splitlines()]
    if not records or any(len(parts)!=2 or len(parts[1])<2 for parts in records):
        raise Stop('verify')
    remaining={pkg for pkg,state in records if state[1] not in ('c','n')}
    for row in rows:
        if remaining.intersection(row['packages']):
            row.update(state='remove_failed',reason=reason)
        else:
            row['state']='removed'


def remove_one(row):
    item=row['id']
    if row['route']=='OpenClaw':
        remove_unit(GATE if item=='gateway' else ROOM)
        (stack_root()/'integrated').unlink(missing_ok=True)
        return 'removed'
    if row['route']=='APT':
        remove_batch([row])
        if row['state']=='remove_failed':
            raise Stop(row['reason'])
    elif item in FLAT:
        run(FP,'--user','uninstall','--noninteractive','-y','--app',FLAT[item])
        if FLAT[item] in run(FP,'--user','list','--app','--columns=application').splitlines():
            raise Stop('verify')
    elif item==EXT:
        run(extension(),'--uninstall-extension','Oracle.sql-developer')
        if ext_version():
            raise Stop('verify')
    elif item==HR:
        record=json.loads(run(POD,'inspect','--type','container',ORACLE))[0]
        if record.get('Id')!=row['signature']:
            raise Stop('changed')
        token=hr_storage(record)
        marker=DATA/'hr-disabled'
        if sql("select account_status from dba_users where username='HR';").strip()!='OPEN':
            raise Stop('hr_locked')
        with marker.open('x') as out:
            out.write('volume:'+token)
        sql('alter user HR account lock;')
        if 'LOCK_OK' not in sql("select 'LOCK_OK' from dba_users where username='HR' and account_status='LOCKED';"):
            raise Stop('verify')
        return 'locked'
    elif item==DBFREE:
        identifier=row['signature']
        rec=json.loads(run(POD,'inspect','--type','container',identifier))[0]
        token=rec['Config']['Labels']['io.devstation.storage']
        image=rec['Image']
        if not re.fullmatch('[a-f0-9]{12}',token) or not re.fullmatch('(?:sha256:)?[a-f0-9]{64}',image):
            raise Stop('changed')
        if not any(m.get('Name')=='devstation-data-'+token and m.get('Destination')=='/opt/oracle/oradata' for m in rec['Mounts']):
            raise Stop('conflict')
        run(POD,'secret','exists','devstation-'+token)
        saved=DATA/'oracle-volume.json'
        with saved.open('x') as f:
            json.dump(dict(token=token,image=image,lite=rec['Config']['Labels'].get('io.devstation.edition')=='lite'),f)
        try:
            run(POD,'stop',identifier)
            run(POD,'rm',identifier)
        except Stop:
            if run(POD,'inspect','--type','container',identifier,optional=True):
                saved.unlink()
            raise
        run(POD,'volume','exists','devstation-data-'+token)
        if identifier in run(POD,'ps','-a','--no-trunc','--format','{{.ID}}').splitlines():
            raise Stop('verify')
        row['target']='devstation-data-'+token
    elif row.get('archive'):
        files=paths(item,row.get('folder',''))
        if not files or stamp(files)!=row['signature']:
            raise Stop('changed')
        archive=DATA/'preservados'
        archive.mkdir(mode=0o700,exist_ok=True)
        if archive.resolve()!=archive:
            raise Stop('storage')
        dest=Path(tempfile.mkdtemp(dir=archive))
        moved=[]
        try:
            for k,path in enumerate(files):
                target=dest/(str(k)+'-'+path.name)
                path.rename(target)
                moved.append((path,target))
            (dest/'origem.json').write_text(json.dumps([str(p) for p in files]))
            if any(os.path.lexists(p) for p in files):
                raise Stop('verify')
        except Exception:
            for p,target in reversed(moved):
                if not os.path.lexists(p):
                    target.rename(p)
            raise
        row['target']=str(dest)
        return 'archived'
    else:
        raise Stop('protected')
    return 'removed'


def removal(req,emit):
    from contextlib import closing
    with closing(db()) as con, (DATA/'batch.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        return locked_removal(req,emit,con)


def locked_removal(req,emit,con):
    scope=req['profile']
    individual=scope=='single'
    graph=req['dependencies']
    uses={}
    for key,owner in con.execute('SELECT tool,owner FROM uses'):
        uses.setdefault(key,set()).add(owner)
    selected=req['ids'] if individual else sorted(k for k,v in uses.items() if scope in v and k in ROUTES)
    ordered=[]
    def visit(key):
        if key not in ordered:
            ordered.append(key)
            for other,deps in graph.items():
                if key in deps and other in selected:
                    visit(other)
            ordered.remove(key)
            ordered.append(key)
    # Process user applications before their system packages.
    for key in sorted(selected,key=lambda k: ROUTES[k]=="APT"):
        visit(key)
    rows=[]
    keep=set(uses)-set(selected)
    for key in ordered:
        row=dict(id=key,route=ROUTES[key],state='kept')
        rec=read_receipt(con,key)
        try:
            consumers={k for k in keep if key in graph.get(k,[])}
            # An archived or retained project checkout does not use the private runtime.
            if key in ('bridge','gateway') and rec.get('route')=='OpenClaw':
                consumers.difference_update(k for k in REPOS if k in selected and not uses.get(k,set())-{scope})
            if key=='node':
                consumers.discard('npm')
                consumers.update(k for k in keep if k in GLOBAL or 'npm' in graph.get(k,[]))
            if consumers and not individual:
                row['blockedBy']=sorted(consumers)
                raise Stop('shared')
            if not individual and uses[key]-{scope}:
                raise Stop('shared')
            row=inspect_removal(key,rec,individual)
            row['owners']=sorted(uses.get(key,set()))
            if individual and consumers:
                row['affected']=sorted(consumers)
        except Exception as e:
            row['reason']=str(e) if isinstance(e,Stop) else 'changed'
            row['release']=not individual and (row['reason'] in ('prior','protected','bundled') or
                (row['reason']=='shared' and bool(uses.get(key,set())-{scope})))
            if row['reason']!='bundled':
                keep.add(key)
        rows.append(row)
    key=hashlib.sha256(json.dumps([rows,scope],sort_keys=True).encode()).hexdigest()
    if not req.get('revision'):
        return dict(rows=rows,revision=key)
    if key!=req['revision']:
        raise Stop('changed')
    failed=set()
    def depends(k,item):
        if item in ('gateway','bridge') and k in REPOS:
            return False
        return item in graph.get(k,[]) or (item=='node' and (k in GLOBAL or 'npm' in graph.get(k,[])))

    def finish(row,rid):
        item=row['id']
        if row['state']=='remove_failed':
            failed.add(item)
        with con:
            if row['state']!='remove_failed':
                con.execute('DELETE FROM uses WHERE tool=?',(item,))
                con.execute('DELETE FROM receipts WHERE tool=?',(item,))
                if item=='node':
                    con.execute("DELETE FROM uses WHERE tool='npm'")
            con.execute('UPDATE operations SET state=? WHERE rowid=?',(row['state'],rid))
        emit(row)

    pending=[r for r in rows if r['state']!='kept']
    for row in rows:
        if row.get('release') and not stop_requested():
            with con:
                con.execute('DELETE FROM uses WHERE tool=? AND owner=?',(row['id'],scope))
    while pending:
        group=[pending.pop(0)]
        # Never batch a prerequisite with a consumer that might fail.
        if group[0]['route']=='APT':
            while pending and pending[0]['route']=='APT' and not any(
                    depends(r['id'],pending[0]['id']) for r in group):
                group.append(pending.pop(0))
        ready=[]
        for row in group:
            item=row['id']
            if stop_requested():
                row.update(state='stopped')
                continue
            emit({**row,'state':'running'})
            with con:
                rid=con.execute('INSERT INTO operations VALUES (?,?,?)',(int(time.time()),item,'removing')).lastrowid
            try:
                if any(depends(k,item) for k in failed):
                    raise Stop('dependency')
                if inspect_removal(item,read_receipt(con,item),individual)!={k:v for k,v in row.items() if k not in ('owners','affected')}:
                    raise Stop('changed')
                ready.append((row,rid))
            except Exception as ex:
                row.update(state='remove_failed',reason=str(ex) if isinstance(ex,Stop) else 'command')
                finish(row,rid)
        if not ready:
            continue
        try:
            if len(ready)==1:
                ready[0][0]['state']=remove_one(ready[0][0])
            else:
                remove_batch([r for r,_ in ready])
        except Exception as ex:
            for row,_ in ready:
                row.update(state='remove_failed',reason=str(ex) if isinstance(ex,Stop) else 'command')
        for row,rid in ready:
            finish(row,rid)
    return dict(rows=rows)


def apply(plan,emit,editor_ok,dependencies,profile='single',lite=False):

    global ACTIVE
    con=db()
    lock=(DATA/'batch.lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    folders=[]
    folder=None
    def work():
        nonlocal folder
        if folder is None:
            folder=Path(tempfile.mkdtemp(prefix="DevStation-Projeto-",dir=HOME))
        folders.append(folder.name)
        return folder
    rows=plan['rows']
    ordered=[]
    def add(item):
        if item in ordered:
            return
        for dep in dependencies.get(item,[]):
            add(dep)
        ordered.append(item)
    for row in rows:
        add(row['id'])
    stack=any(r['route']=='OpenClaw' for r in rows)
    rows.sort(key=lambda r:(r['route']=='OpenClaw',ordered.index(r['id'])))
    pending=[r for r in rows if r['route']=='APT' and r['state']=='pending']
    apt_done=False
    apt_failure=None
    failures=set()
    for row in rows:
        item=row['id']
        if stop_requested() and item!="code" and not (apt_done and item in APT):
            row.update(state="stopped")
            continue
        if stack and item=='gateway' and failures.intersection(STACK):
            failures.add(item)
            row.update(state='blocked',reason='dependency',blockedBy=sorted(failures.intersection(STACK)-{item}))
            emit(row)
            continue
        if any(dep in failures and (item not in REPOS or dep=='git') for dep in dependencies.get(item,[])):
            failures.add(item)
            row.update(state='blocked', reason='dependency',blockedBy=[dep for dep in dependencies.get(item,[]) if dep in failures])
            emit(row)
            continue
        if item=='code':
            if editor_ok:
                track(con,item,profile)
            row['state']='done' if editor_ok else 'blocked'
            if not editor_ok:
                failures.add(item)
            emit(row)
            continue
        if row['state'] in ('guide','blocked','present'):
            if row['state'] in ('blocked','guide'):
                failures.add(item)
            if row['state']=='present':
                track(con,item,profile)
            emit(row)
            continue
        row['state']='running'
        ACTIVE=(emit,row)
        emit(row.copy())
        with con:
            rid=con.execute("INSERT INTO operations VALUES (?,?,?)",(int(time.time()),item,'running')).lastrowid
        try:
            if stack and item in REPOS and stack_root().name=='workspace':
                snapshot(item)
                track(con,item,profile)
                row['state']='done'
            elif row['route']=='OpenClaw':
                track(con,item,profile,dict(route='OpenClaw'))
                if item=='gateway':
                    prepare_gateway()
                else:
                    prepare_bridge()
                    row['needsLogin']=not connected()
                row['state']='done'
            elif item in APT:
                if apt_failure:
                    raise Stop(apt_failure)
                if pending and not apt_done:
                    apt_done=True
                    emit({**row,'task':'simulate'})
                    check=apt_plan(plan['packages'])
                    if check!=plan['changes'] or getattr(check,'updates',[])!=plan.get('updates',[]):
                        raise Stop('changed')
                    chosen=[v for v in plan['changes'] if v.split('=')[0] in plan['packages']]
                    if len(chosen)!=len(plan['packages']) or not all(re.fullmatch('[a-z0-9.+-]+=[0-9A-Za-z.+:~-]+',v) for v in chosen):
                        raise Stop('changed')
                    apt_run(chosen,check,emit,row)
                emit({**row,'task':'verify'})
                versions=installed(packages([item]))
                if not all(versions.get(p) and p+"="+versions[p] in plan['changes']+plan.get('prior',[]) for p in APT[item].split()):
                    raise Stop('apt')
                added={p:versions[p] for p in APT[item].split() if p in plan['packages']}
                track(con,item,profile,dict(route='APT',scope='system',packages=added,prior=plan.get('prior',[])))
                row['state']='done'
            elif (item in JS or item in GLOBAL or item=='npm') and 'node' in failures:
                raise Stop('node')
            elif item=='Oracle SQL Developer for VS Code' and not editor_ok:
                raise Stop('editor')
            else:
                old=read_receipt(con,item)
                folder=None
                if old and item in PROJECTS:
                    if footprint(item,old['folder'])!=old['signature']:
                        raise Stop('changed')
                    row['state']='present'
                    folders.append(old['folder'])
                else:
                    row['state']=execute(item,work,True) if lite and item==DBFREE else execute(item,work)
                if row['state']=='done':
                    record=receipt(item,folder.name if folder else '')
                    track(con,item,profile,record)
                elif row['state']=='present':
                    track(con,item,profile)

        except Exception as ex:
            failures.add(item)
            if item in APT and isinstance(ex,Stop) and (str(ex) in ('command','changed','timeout') or str(ex).startswith('apt_')):
                apt_failure='apt_apply' if str(ex)=='command' else str(ex)
                # One apt-get executes the group. Reconcile actual packages on partial exit.
                expected=dict(v.split('=',1) for v in plan['changes'])
                try:
                    found=installed(packages([item])) if apt_failure not in ('changed','apt_auth','apt_lock') else {}
                    if all(p in found and found[p]==expected.get(p) for p in APT[item].split()):
                        track(con,item,profile,dict(route='APT',scope='system',packages={p:v for p,v in found.items() if p in plan['packages']},prior=plan.get('prior',[])))
                        row['state']='done'
                        failures.discard(item)
                        with con:
                            con.execute("UPDATE operations SET state='done' WHERE rowid=?",(rid,))
                        emit(row)
                        continue
                except (Stop,OSError,sqlite3.Error):
                    pass
                ex=Stop(apt_failure)
            row.update(state='failed',reason=str(ex) if isinstance(ex,Stop) else 'unavailable')
        with con:
            con.execute("UPDATE operations SET state=? WHERE rowid=?",(row['state'],rid))
        emit(row)
    lock.close()
    con.close()
    return dict(rows=rows,folder=", ~/".join(folders) or None)


# Read-only catalogue inventory. Do not import project modules or execute PATH tools.
CORE={'git','gh','python3','node','npm','openclaw','code'}
DEB_ALT={'MySQL Workbench':'mysql-workbench-community','Google Chrome':'google-chrome-stable','Firefox':'firefox','Chromium':'chromium',
         'VSCodium':'codium','DBeaver':'dbeaver-ce','MongoDB':'mongodb-org-server','Dart':'dart',
         'code':'code','venv':'python3.12-venv','pip':'python3-pip','PHP':'php8.3-cli',
         'OpenJDK':'openjdk-21-jdk','Go':'golang-1.22-go','Ruby':'ruby','PostgreSQL':'postgresql-16',
         'Docker Engine':'docker-ce','Node.js':'nodejs','node':'nodejs','npm':'npm'}
def scan_cmd(*args):
    return run(*args,optional=True,seconds=4,cwd=Path('/'))


DEB_ALT.update({'FastAPI':'python3-fastapi','Django':'python3-django','Flask':'python3-flask',
    'SQLAlchemy':'python3-sqlalchemy','pytest':'python3-pytest','Django REST Framework':'python3-djangorestframework',
    'Rails':'rails','Sinatra':'ruby-sinatra','TypeScript':'node-typescript','React':'node-react','Vue':'node-vue',
    'Express':'node-express','ESLint':'eslint','Bootstrap':'libjs-bootstrap','Jest':'jest','PostCSS':'node-postcss'})


def tool_release(value):
    # Earlier receipts contain "uv x.y.z (...)" or a leading v for Node.
    if not isinstance(value,str):
        return None
    match=re.fullmatch(r'(?:uv )?v?([0-9]+[.][0-9]+[.][0-9]+)(?: [(][^)]*[)])?',value.strip())
    return match[1] if match else None


def repo_revision(root):
    git=root/'.git'
    if git.is_symlink() or root.is_symlink():
        return None
    head=read_meta(git/'HEAD').strip()
    if head.startswith('ref: '):
        ref=head[5:]
        if not re.fullmatch(r'refs/heads/[a-zA-Z0-9_./-]+',ref) or '..' in ref:
            return None
        head=read_meta(git/ref).strip()
        if not head:
            head=next((l.split()[0] for l in read_meta(git/'packed-refs').splitlines() if l.endswith(' '+ref)),'')
    return head[:12] if re.fullmatch('[a-f0-9]{40}|[a-f0-9]{64}',head) else None


def version_text(value):
    if isinstance(value,str) and re.fullmatch(r'[vV]?[0-9][0-9a-zA-Z.+:~_-]{0,95}',value):
        return value
    return None


def read_meta(file):
    if file.is_file() and not file.is_symlink() and file.stat().st_size<=4_000_000:
        return file.read_text(errors='replace')
    return ''


def package_version(root,name):
    file=root/'package.json'
    if file.is_file():
        data=json.loads(read_meta(file))
        if data.get('name')==name:
            return True,version_text(data.get('version'))
    return False,None


def policy_versions(raw):
    result={}
    name=None
    for line in (raw or '').splitlines():
        if line and not line[0].isspace():
            name=line.split(':')[0]
        elif line.strip().startswith('Candidate:'):
            result[name]=version_text(line.split(':',1)[1].strip())
    return result


def project_info(k,root):
    if k in JS:
        return package_version(root/'node_modules'/JS[k],JS[k])
    if k in PYTHON or k=='uv':
        pkg=PYTHON.get(k,k).lower().replace('-','_')
        for p in root.glob('.venv/lib/python*/site-packages/*.dist-info/METADATA' if k!='uv' else 'lib/python*/site-packages/*.dist-info/METADATA'):
            if p.parent.name.lower().startswith(pkg+'-'):
                match=re.search(r'^Version: (\S+)',read_meta(p),re.M)
                return True,version_text(match[1]) if match else None
    if k in PHP:
        data=read_meta(root/'vendor/composer/installed.json')
        if data:
            for pkg in json.loads(data)['packages']:
                if pkg['name']==PHP[k]:
                    return True,version_text(pkg['version'])
    if k in GO:
        v=re.search(r'^\s*(?:require\s+)?'+re.escape(GO[k])+r'\s+(\S+)',read_meta(root/'go.mod'),re.M)
        if v:
            return True,version_text(v[1])
    if k in RUST:
        v=re.search('name = "'+re.escape(RUST[k])+'"\\nversion = "([^"]+)"',read_meta(root/'Cargo.lock'))
        if v:
            return True,version_text(v[1])
    if k in DOTNET:
        dest=root/('App'+str(list(DOTNET).index(k)))
        meta=read_meta(dest/'obj/project.assets.json')
        if meta:
            if k=='Entity Framework Core':
                for package in json.loads(meta)['libraries']:
                    if package.startswith(DOTNET[k]+'/'):
                        return True,version_text(package.split('/')[1])
            elif list(dest.glob('*.csproj')):
                # Template projects have a target framework, not an independently installed SDK patch.
                frameworks=json.loads(meta).get('project',{}).get('frameworks',{})
                major=next((x[3:] for x in frameworks if re.fullmatch(r'net[0-9]+[.]0',x)),None)
                return True,major
    if k in ('Rails','Sinatra'):
        for path in root.glob('gems/specifications/'+k.lower()+'-*.gemspec'):
            return True,version_text(path.stem.split('-',1)[1])
    return False,None


def flat_versions(raw):
    return {key:version_text(version.strip()) for line in (raw or '').splitlines()
            for key,_,version in [line.partition('\t')] if key}


# Inspect files only. Never run a command supplied by a project or a PATH entry.
def guide_presence(key,roots):
    bins={'Dart':'dart','Flutter SDK':'flutter','SQLcl':'sql','MongoDB':'mongod',
          'Micronaut':'mn','Spring Boot':'spring','Quarkus':'quarkus','Phoenix':'phx.new'}
    if key=='bridge':
        return (stack_root()/'integrated').is_file() and (HOME/'.config/systemd/user/openclaw-gateway.service').is_file(),None
    if key=='gateway':
        service='openclaw-gateway.service'
        return any((p/service).is_file() for p in [HOME/'.config/systemd/user',Path('/etc/systemd/system'),Path('/usr/lib/systemd/user')]),None
    if key in bins:
        dirs=[HOME/'.local/bin',HOME/'bin',Path('/usr/bin'),Path('/usr/local/bin'),Path('/snap/bin'),
              HOME/'.sdkman/candidates/springboot/current/bin',HOME/'.sdkman/candidates/micronaut/current/bin',
              HOME/'.quarkus/bin',HOME/'flutter/bin',HOME/'development/flutter/bin',Path('/opt/flutter/bin'),
              HOME/'sqlcl/bin',Path('/opt/sqlcl/bin'),Path('/usr/lib/dart/bin'),DATA/'sqlcl/bin']
        for base in dirs:
            f=base/bins[key]
            if f.is_file() and os.access(f,os.X_OK):
                if key=='SQLcl' and 'sqlcl' not in str(f.resolve()).lower():
                    continue
                return True,version_text(read_meta(base.parent/'version').strip())
    patterns={'JUnit':'org/junit/jupiter/junit-jupiter-api/*/junit-jupiter-api-*.jar',
              'Ktor':'io/ktor/ktor-server-core*/*/ktor-server-core*.jar',
              'Spring Boot':'org/springframework/boot/spring-boot/*/spring-boot-*.jar',
              'Quarkus':'io/quarkus/quarkus-core/*/quarkus-core-*.jar',
              'Micronaut':'io/micronaut/micronaut-core/*/micronaut-core-*.jar'}
    if key in patterns:
        for p in (HOME/'.m2/repository').glob(patterns[key]):
            if p.is_file():
                return True,version_text(p.parent.name)
    if key=='Phoenix':
        return any((root/'deps/phoenix/mix.exs').is_file() for root in roots),None
    return False,None


def python_packages():
    # Only the distro interpreter, never a virtual environment or a PATH shim.
    exe=Path('/usr/bin/python3').resolve()
    if exe.parent==Path('/usr/bin') and re.fullmatch(r'python3[.][0-9]{1,2}',exe.name):
        return [exe.name+'-minimal',exe.name,'python3']
    return ['python3']


def python_updates(names,versions,policy):
    return [p for p in names if version_text(versions.get(p)) and version_text(policy.get(p))
            and versions[p]!=policy[p] and scan_cmd('/usr/bin/dpkg','--compare-versions',
                                                  versions[p],'lt',policy[p]) is not None]


def scan_catalog():
    import concurrent.futures
    py=python_packages()
    names=sorted(set(packages(APT))|set(DEB_ALT.values())|set(py))
    tasks={
      'installed':('/usr/bin/dpkg-query','-W','-f=${Package} ${db:Status-Abbrev} ${Version}\\n'),
      'policy':('/usr/bin/apt-cache','policy',*names),
      'flat':('/usr/bin/flatpak','list','--app','--columns=application,version'),
      'remote':('/usr/bin/flatpak','remote-ls','--cached','--app','--columns=application,version'),
    }
    if (DATA/'oracle-hr.txt').is_file() or (HOME/'.local/share/containers/storage').exists():
        tasks['pod']=(POD,'inspect','--type','container',ORACLE)
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        jobs={k:pool.submit(scan_cmd,*args) for k,args in tasks.items()}
        raw={k:v.result() for k,v in jobs.items()}
    dpkg={}
    for line in (raw['installed'] or '').splitlines():
        fields=line.split()
        if len(fields)==3 and fields[1] in ('ii','hi'):
            dpkg[fields[0]]=version_text(fields[2])
    policy=policy_versions(raw['policy'])
    flat=flat_versions(raw['flat'])
    remote=flat_versions(raw['remote'])
    records={}
    ledger=DATA/'operations.sqlite'
    if ledger.is_file() and not ledger.is_symlink():
        try:
            with sqlite3.connect(ledger.as_uri()+'?mode=ro',uri=True,timeout=.3) as dbro:
                for key,detail in dbro.execute('SELECT tool,detail FROM receipts'):
                    records[key]=json.loads(detail)
            dbro.close()
        except (ValueError,sqlite3.Error):
            pass
    roots=[p for p in HOME.glob('DevStation-Projeto-*') if p.is_dir() and not p.is_symlink()]
    roots.sort(key=lambda f:f.name)
    result=[]
    for k,route in ROUTES.items():
        present=False
        known=True
        local=available=None
        source=route
        try:
            if k in APT or k in DEB_ALT:
                candidates=APT.get(k,'').split()
                if k in DEB_ALT:
                    candidates.append(DEB_ALT[k])
                if k=='python3':
                    candidates=python_updates(py,dpkg,policy) or py
                pkg=next((n for n in candidates if n in dpkg),candidates[0])
                present=pkg in dpkg
                known=bool(raw['installed'])
                local=dpkg.get(pkg)
                available=policy.get(pkg)
                source='dpkg'
            if not present and k in FLAT:
                app=FLAT[k]
                present=app in flat
                known=known and (raw['flat'] is not None or not Path(FP).is_file())
                if present or app in remote:
                    source='Flatpak'
                    local,available=flat.get(app),remote.get(app)
            elif k in PROJECTS and (not present or k in records):
                present,local=False,None
                source='DevStation'
                available=None
                for root in roots:
                    found,v=project_info(k,root)
                    if found:
                        present,local=True,v
                        if root.name==records.get(k,{}).get('folder'):
                            break
                if not present and k in JS:
                    for root in [HOME/'.local/lib/node_modules',Path('/usr/local/lib/node_modules'),Path('/usr/lib/node_modules')]:
                        present,local=package_version(root/JS[k],JS[k])
                        if present:
                            source='npm-user'
                            break
                if not present and k in PYTHON:
                    pkg=PYTHON[k].replace('-','_')
                    for meta in (HOME/'.local/lib').glob('python*/site-packages/*.dist-info/METADATA'):
                        if meta.parent.name.lower().startswith(pkg+'-'):
                            v=re.search(r'^Version: (\S+)',read_meta(meta),re.M)
                            present,local,source=True,version_text(v[1]) if v else None,'pip-user'
                            break
                known=present or (known and k not in records)
            elif k in GLOBAL:
                for root in [HOME/'.local/lib/node_modules',Path('/usr/local/lib/node_modules'),Path('/usr/lib/node_modules')]:
                    present,local=package_version(root/GLOBAL[k],GLOBAL[k])
                    if present:
                        break
            elif k=='uv':
                present,local=project_info(k,DATA/'uv')
            elif k in REPOS:
                root=HOME/'Projetos'/REPOS[k]
                present=(root/'.git/HEAD').is_file()
                local=repo_revision(root) if present else None
                managed=stack_root()
                if (managed.name=='workspace' and (managed/REPOS[k]).is_dir()
                    and read_meta(managed/(k+'.sha')).strip()==PINNED[k][1]):
                    present,local=True,PINNED[k][0][:12]
            elif k==EXT:
                local=extension_metadata()
                present=bool(local)
            elif k==DESKTOP:
                present=desktop_ready()
                if present:
                    local=version_text(records.get(k,{}).get('version'))
            elif k in (DBFREE,HR):
                if raw.get('pod'):
                    info=json.loads(raw['pod'])[0]
                    valid=info['Config']['Labels'].get('io.devstation.study')=='1'
                    present=valid and k==DBFREE
                    known=present or (k==HR and not (DATA/'oracle-hr.txt').exists())
                    if k==HR and valid and info.get('State',{}).get('Running'):
                        present=hr_ready()
                        known=present or known
                    if present and k==DBFREE:
                        local=version_text(info.get('Config',{}).get('Labels',{}).get('version'))
                        source='Oracle image'
                        if info.get('State',{}).get('Running'):
                            try:
                                local=ora_version(ORACLE)
                                source='Oracle SQL'
                            except Stop:
                                pass
                else:
                    known='pod' not in tasks or (DATA/'oracle-volume.json').exists()
            elif k in GUIDE and not present:
                present,local=guide_presence(k,roots)
                known=known and (k not in DEB_ALT or bool(raw['installed']))
                source='Local'
            if k==DESKTOP and not present:
                for root in [Path('/opt/sqldeveloper'),Path('/usr/lib/sqldeveloper'),HOME/'sqldeveloper']:
                    if (root/'sqldeveloper.sh').is_file():
                        present=True
                        break
            if k=='code' and (DATA/'vscode/bin/code').is_file():
                version=version_text(json.loads(read_meta(DATA/'vscode/resources/app/package.json')).get('version'))
                present,known,local,source,available=True,True,version,'DevStation',None
            if k==HR and raw.get("pod") and not present and not known and valid and not info.get('State',{}).get('Running') and records.get(k,{}).get('signature')==info.get('Id') and info.get('Id') and not (DATA/'hr-disabled').exists():
                present,known=True,True
            if k in ('node','npm') and (NODE/'bin'/k).is_file():
                present=True
                source='Node.js'
                available=None
                if k=='npm':
                    local=package_version(NODE/'lib/node_modules/npm','npm')[1]
                else:
                    header=read_meta(NODE/'include/node/node_version.h')
                    local='.'.join(re.findall(r'#define NODE_(?:MAJOR|MINOR|PATCH)_VERSION\s+(\d+)',header)) or None
        except Exception:
            known=False
        if k=='Rust + Cargo' and ('rustc' in dpkg)!=('cargo' in dpkg):
            known=False
            present=False
        if k==DBFREE and (DATA/'oracle-pending-v1.json').exists():
            present,known,source=True,True,'Oracle recovery'
        state='Present' if present else 'AbsentInScope' if known else 'Unknown'
        result.append(dict(id=k,managed=k in records,route=route,source=source,presence=state,version=local,candidate=available,
             copies=int(present),partial=not known,freshness='Same' if local and available==local else 'Unknown'))
    return result


def allowed_actions(row):
    # A capability is an invitation to review. Every write still needs a fresh plan.
    k=row['id']
    if row.get('partial') or row['presence']=='Unknown':
        return []
    if row['presence']=='AbsentInScope':
        return ['install']
    source=row.get('source')
    owned=row.get('managed',False)
    apt=source=='dpkg' and bool(system_names(k))
    if source=='Oracle recovery':
        return ['update']
    if k in GUIDE:
        return []
    actions=[]
    if apt or (k in FLAT and source=='Flatpak') or k==EXT or (
            owned and k in (PROJECTS|set(GLOBAL)|{'node','uv','code'})):
        if k not in ('Blazor','ASP.NET Core'):
            actions.append('update')
        actions.append('reinstall')
    if k==DBFREE and source=='Oracle SQL':
        actions.append('update')
    if owned and k==DESKTOP:
        actions.append('reinstall')
    if k not in PROTECTED and k!='npm' and (owned or k in FLAT or k in APT or k=='code'):
        actions.append('remove')
    return actions


def merge_catalog(base):
    rows={row['id']:row for row in base}
    for row in scan_catalog():
        old=rows.get(row['id'])
        if old:
            old['managed']=row.get('managed',False)
            old['route']=row.get('route')
        if old and old['presence']=='Present':
            if row['id']=='python3':
                if old.get('systemPython') and row['presence']=='Present':
                    old.update(source='dpkg',version=row['version'],candidate=row['candidate'],
                               freshness=row['freshness'])
                else:
                    old.update(candidate=None,freshness='Unknown')
                continue
            if row['presence']=='Present' and old.get('source')=='dpkg' and old.get('version')==row['version'] and not old.get('candidate'):
                old.update(candidate=row['candidate'],freshness=row['freshness'])
            if not old.get('version') and row.get('version'):
                old.update(source=row['source'],version=row['version'])
            continue
        if old and row['presence']!='Present':
            if old['presence']=='AbsentInScope' and row.get('candidate'):
                old['candidate']=row['candidate']
            continue
        rows[row['id']]=row
    for row in rows.values():
        row['actions']=allowed_actions(row)
        a,b=row.get('version'),row.get('candidate')
        if row['source']=='dpkg' and version_text(a) and version_text(b) and row['freshness']=='Unknown':
            row['freshness']='Same' if a==b else 'Outdated' if scan_cmd('/usr/bin/dpkg','--compare-versions',a,'lt',b) is not None else 'LocalNewer'
    return list(rows.values())


# Explicit maintenance never invokes the installation fallback for unrelated providers.
def system_names(item):
    if item=='python3':
        return python_packages()
    return list(dict.fromkeys(APT.get(item,'').split()+([DEB_ALT[item]] if item in DEB_ALT else [])))


def apt_maintenance(args,reinstall):
    flags= ['--no-remove']
    if reinstall:
        flags.append('--reinstall')
    cmd=['/usr/bin/apt-get',*flags,'install',*args]
    raw=run(cmd[0],'-s',*cmd[1:],seconds=50)
    if re.search(r'^(Remv|Purg|E:)',raw,re.M):
        raise Stop('apt_resolution')
    changes=[]
    for line in raw.splitlines():
        if not line.startswith('Inst '):
            continue
        m=re.match(r'^Inst ([a-z0-9.+:-]+) (?:\[([^\]]+)\] )?\(([0-9a-zA-Z.+:~-]+) ',line)
        if not m:
            raise Stop('apt_resolution')
        pkg,old,new=m.groups()
        if old and (not version_text(old) or run('/usr/bin/dpkg','--compare-versions',old,'le',new,optional=True) is None):
            raise Stop('apt_resolution')
        changes.append(pkg+'='+new)
    if not set(args)<=set(changes):
        raise Stop('apt_resolution')
    return sorted(changes),cmd


def maintenance_plan(ids,action,con):
    reinstall=action=='reinstall'
    names=sorted({p for item in ids for p in system_names(item)})
    versions=installed(names)
    candidates=policy_versions(run('/usr/bin/apt-cache','policy',*names)) if names and not reinstall else {}
    rows=[]
    for item in ids:
        rec=read_receipt(con,item)
        row=dict(id=item,state='pending',route=ROUTES[item])
        rows.append(row)
        try:
            if item==DBFREE:
                if reinstall:
                    raise Stop('unsupported')
                row.update(ora_plan())
                continue
            packages_here=[p for p in system_names(item) if p in versions]
            if item in FLAT and packages_here and run(FP,'info',FLAT[item],optional=True) is not None:
                raise Stop('conflict')
            if (item=='code' and (DATA/'vscode').exists()) or (rec and rec.get('route')!='APT'):
                packages_here=[]
            if item=='python3' and packages_here and not reinstall:
                upgrades=python_updates(packages_here,versions,candidates)
                if not upgrades:
                    raise Stop('current' if all(candidates.get(p) for p in packages_here) else 'apt_resolution')
                packages_here=upgrades
            if packages_here:
                chosen={}
                for pkg in packages_here:
                    old=versions[pkg]
                    new=old if reinstall else candidates.get(pkg)
                    if not version_text(old) or not version_text(new):
                        raise Stop('apt_resolution')
                    if not reinstall and run('/usr/bin/dpkg','--compare-versions',old,'lt',new,optional=True) is None:
                        continue
                    chosen[pkg]=new
                    if item!='python3' and (item not in APT or pkg in APT[item].split() and len(APT[item].split())==1):
                        break
                if not chosen:
                    raise Stop('current')
                row.update(route='APT',packages=chosen,target=', '.join(p+' '+versions[p]+(' → '+v if v!=versions[p] else '') for p,v in chosen.items()))
            elif item in FLAT:
                if run(FP,'--user','info','--show-origin',FLAT[item],optional=True)!='flathub':
                    raise Stop('unsupported')
                remotes=run(FP,'--user','remotes','--columns=name,url')
                if not re.search(r'^flathub\s+https://(dl\.)?flathub.org/repo/?\s*$',remotes,re.M):
                    raise Stop('source')
                row.update(target=FLAT[item],before=run(FP,'--user','info','--show-commit',FLAT[item]))
            elif item==EXT and extension_metadata():
                row.update(target=extension_metadata())
            elif item in PROJECTS and rec and rec.get('folder'):
                if not reinstall and item in ('ASP.NET Core','Blazor'):
                    raise Stop('bundled')
                folder=rec['folder']
                root=paths(item,folder)[0]
                if rec['signature']!=footprint(item,folder):
                    raise Stop('changed')
                if any(k!=item and json.loads(detail).get('folder')==folder for k,detail in con.execute('SELECT tool,detail FROM receipts')):
                    raise Stop('shared')
                local=project_info(item,root)[1]
                row.update(folder=folder,target=folder,signature=rec['signature'],before=local)
            elif (item in ('code',DESKTOP,'uv','node') or item in GLOBAL) and rec:
                if rec['signature']!=footprint(item):
                    raise Stop('changed')
                if item not in ('code',DESKTOP):
                    before=tool_release(rec['version']) if item in ('node','uv') else rec['version']
                    if not version_text(before):
                        raise Stop('changed')
                    row.update(target=before,before=before)
                elif item==DESKTOP:
                    if not reinstall:
                        raise Stop('current')
                    row.update(target=SQLVER)
                else:
                    with tempfile.TemporaryDirectory(dir=DATA) as tmp:
                        offer,_=EDITOR['metadata'](Path(tmp))
                    old=rec['version']
                    if not re.fullmatch(r'\d+\.\d+\.\d+',old):
                        raise Stop('changed')
                    if tuple(map(int,offer['version'].split('.'))) < tuple(map(int,old.split('.'))):
                        raise Stop('changed')
                    if old==offer['version'] and not reinstall:
                        raise Stop('current')
                    row.update(target=old+' → '+offer['version'],offer=offer)
                row['signature']=rec['signature']
            else:
                raise Stop('unsupported')
        except Exception as ex:
            row.update(state='blocked',reason=str(ex) if isinstance(ex,Stop) else 'unavailable')
    args=sorted({p+'='+v for r in rows for p,v in r.get('packages',{}).items()})
    changes=[]
    if args:
        try:
            changes,_=apt_maintenance(args,reinstall)
        except Stop:
            # A missing pinned version must not disable unrelated updates.
            args=[]
            for r in rows:
                if not r.get('packages'):
                    continue
                trial=sorted(set(args)|{p+'='+v for p,v in r['packages'].items()})
                try:
                    changes,_=apt_maintenance(trial,reinstall)
                    args=trial
                except Stop:
                    r.pop('packages')
                    r.update(state='blocked',reason='apt_resolution')
    key=hashlib.sha256(json.dumps([action,rows,changes],sort_keys=True).encode()).hexdigest()
    return dict(rows=rows,packages=args,changes=changes,revision=key)


def replace_managed(row,con,action):
    item=row['id']
    folder=row.get('folder','')
    files=paths(item,folder)
    if stamp(files)!=row['signature']:
        raise Stop('changed')
    archive=DATA/'preservados'
    archive.mkdir(mode=0o700,exist_ok=True)
    if archive.resolve()!=archive:
        raise Stop('storage')
    dest=Path(tempfile.mkdtemp(dir=archive))
    moved=[]
    with tempfile.TemporaryDirectory(dir=DATA) as tmp:
        if item=='code':
            offer,source=EDITOR['metadata'](Path(tmp))
            if offer!=row['offer']:
                raise Stop('changed')
            if EDITOR['inspect_local']()[1]!=files[0]:
                raise Stop('conflict')
        try:
            (dest/'origem.json').write_text(json.dumps(list(map(str,files))))
            for n,f in enumerate(files):
                backup=dest/(str(n)+'-'+f.name)
                f.rename(backup)
                moved.append((f,backup))
            if item in PROJECTS:
                files[0].mkdir(mode=0o700)
                project(item,files[0])
            elif item==DESKTOP:
                install_desktop()
            elif item!='code':
                if execute(item,None)!='done':
                    raise Stop('conflict')
            else:
                root=EDITOR['install'](Path(tmp),offer,source)
                EDITOR['verify'](root,offer['version'],Path(tmp))
            record=receipt(item,folder)
            if action=='update' and row.get('before'):
                after=project_info(item,files[0])[1] if folder else record['version']
                if not version_text(after) or not version_text(row['before']) or run('/usr/bin/dpkg','--compare-versions',row['before'],'lt',after,optional=True) is None:
                    raise Stop('current')
            with con:
                con.execute('UPDATE receipts SET detail=? WHERE tool=?',(json.dumps(record),item))
        except Exception:
            for f,backup in reversed(moved):
                if os.path.lexists(f):
                    f.rename(dest/('partial-'+backup.name))
                backup.rename(f)
            raise


def maintenance(req,emit):
    global ACTIVE
    from contextlib import closing
    action=req['action']
    ids=req['ids']
    if action not in ('update','reinstall') or not ids or len(set(ids))!=len(ids) or any(i not in ROUTES for i in ids):
        raise Stop('selection')
    with closing(db()) as con,(DATA/'batch.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        plan=maintenance_plan(ids,action,con)
        if not req.get('revision'):
            return plan
        if plan['revision']!=req['revision']:
            raise Stop('changed')
        if any(r['id']==DBFREE and r['state']=='pending' for r in plan['rows']) and req.get('oracle') is not True:
            raise Stop('approval')
        apt_result=None
        for r in plan['rows']:
            if r['state']!='pending':
                continue
            if stop_requested() and not (apt_result is not None and r.get('packages')):
                r.update(state='stopped')
                continue
            item=r['id']
            r['state']='running'
            ACTIVE=(emit,r)
            emit(r.copy())
            with con:
                rid=con.execute('INSERT INTO operations VALUES (?,?,?)',(int(time.time()),item,action+'_running')).lastrowid
            try:
                if item==DBFREE:
                    ora_upgrade(r,con)
                elif r.get('packages'):
                    if apt_result is None:
                        apt_result=False
                        emit({**r,'task':'simulate'})
                        changes,cmd=apt_maintenance(plan['packages'],action=='reinstall')
                        if changes!=plan['changes']:
                            raise Stop('changed')
                        apt_run(plan['packages'],changes,emit,r)
                        apt_result=True
                    emit({**r,'task':'verify'})
                    if not apt_result or installed(list(r['packages']))!=r['packages']:
                        raise Stop('apt_apply')
                    rec=read_receipt(con,item)
                    if rec and rec.get('route')=='APT':
                        for p,v in r['packages'].items():
                            if p in rec['packages']:
                                rec['packages'][p]=v
                        with con:
                            con.execute('UPDATE receipts SET detail=? WHERE tool=?',(json.dumps(rec),item))
                elif item in FLAT:
                    mode=['install','--reinstall','flathub'] if action=='reinstall' else ['update']
                    run(FP,'--user','--noninteractive','-y',*mode,FLAT[item],seconds=1800)
                    commit=run(FP,'--user','info','--show-commit',FLAT[item])
                    if not commit or (action=='update' and commit==r['before']):
                        raise Stop('current')
                elif item==EXT:
                    run(extension(),'--install-extension','Oracle.sql-developer','--force')
                    version=ext_version()
                    if not version_text(version) or (action=='update' and run('/usr/bin/dpkg','--compare-versions',r['target'],'lt',version,optional=True) is None):
                        raise Stop('current')
                else:
                    replace_managed(r,con,action)
                if (item in FLAT or item==EXT) and read_receipt(con,item):
                    with con:
                        con.execute('UPDATE receipts SET detail=? WHERE tool=?',(json.dumps(receipt(item)),item))
                if r['state']!='restored':
                    r['state']='done'
            except Exception as e:
                r.update(state='failed',reason=str(e) if isinstance(e,Stop) else 'unavailable')
            with con:
                con.execute('UPDATE operations SET state=? WHERE rowid=?',(action+'_'+r['state'],rid))
            emit(r.copy())
        return dict(rows=plan['rows'])


def postcheck(item):
    try:
        if item in ('gateway','bridge') and (stack_root()/'integrated').is_file(): return 'configured'
        if item=='code': return 'verified' if (DATA/'vscode/bin/code').is_file() else 'installed'
        if item==HR:
            if not hr_ready(): return 'account'
            helper={'__name__':'helper'}
            exec(HR_HELPER,helper)
            helper['check'](False)
            if desktop_ready():
                if helper['running']() or helper['prepare']()!='ready': return 'profile'
            return 'ready'
        if item==DBFREE:
            return 'ready' if 'DS_OK' in sql("select 'DS_OK' from dual;",seconds=8) else 'pending'
        if item==DESKTOP: return 'configured' if desktop_ready() else 'pending'
        if item=='OpenJDK 17':
            # -version writes to stderr, while run() reads stdout.
            for binary in ('java','javac'):
                version=run(str(JDK17/'bin'/binary),'--version',optional=True,seconds=6) or ''
                if not re.match(r'^(?:openjdk|java|javac) 17(?:[. +\-]|$)',version):
                    return 'pending'
            return 'verified'
        if item in CLI and item in APT:
            exe=Path('/usr/bin')/CLI[item]
            if item in ('git','python3','bsdtar','Podman','curl','wget','SQLite','gh','CMake','zip','unzip','pkg-config'):
                arg={'zip':'-v','unzip':'-v'}.get(item,'--version')
                return 'verified' if run(str(exe),arg,optional=True,seconds=6) else 'pending'
        if item=='venv':
            return 'verified' if run('/usr/bin/python3','-I','-m','venv','--help',optional=True,seconds=5) else 'pending'
        return 'installed'
    except Exception as exc:
        return str(exc) if item==HR and str(exc) in ('custom','login','tables','credentials','profile','account','port','database','starting','conflict') else 'pending'

def main():
    req=json.loads(sys.stdin.readline())
    result=dispatch(req)
    if req.get('revision') and not req.get('remove') and isinstance(result,dict):
        for row in result.get('rows',[]):
            if row.get('state') not in ('done','present'): continue
            row['check']=postcheck(row['id'])
    if 'desktop_results' in globals():
        desktop_results(req,result)
    return result


STOP_FILE=None

def stop_requested():
    return STOP_FILE is not None and STOP_FILE.exists()

def clock_check():
    import email.utils
    offsets=[]
    for url in ('https://archive.ubuntu.com/ubuntu/','https://packages.linuxmint.com/'):
        try:
            request=urllib.request.Request(url,method='HEAD',headers={'Cache-Control':'no-cache'})
            with urllib.request.urlopen(request,timeout=2) as r:
                if not r.url.startswith('https://') or int(r.headers.get('Age','0'))>60: continue
                offsets.append(email.utils.parsedate_to_datetime(r.headers['Date']).timestamp()-time.time())
        except Exception: pass
    if len(offsets)==2 and abs(offsets[0]-offsets[1])<90 and min(map(abs,offsets))>300:
        return 'skew'
    if any(abs(v)<120 for v in offsets): return 'ok'
    return 'unsynced' if run('/usr/bin/timedatectl','show','--property=NTPSynchronized','--value',optional=True,seconds=3)=='no' else 'unknown'

def dispatch(req):
    global STOP_FILE
    job=req.get('jobId','')
    STOP_FILE=DATA/('stop-'+job) if re.fullmatch('[0-9a-f]{32}',job) else None
    if 'roleProfiles' in req: return profile_action(req['roleProfiles'])
    if 'cloudBackup' in req: raise Stop('selection')
    if 'workspace' in req: return workspace_action(req['workspace'])
    if req.get('clockCheck'): return clock_check()
    global ACTIVE
    if req.get('refreshApt') is True:
        ACTIVE=(lambda row:print(json.dumps({'progress':row}),flush=True),
                dict(phase='index',route='APT',state='running',id=''))
        if os.geteuid()==0:
            raise Stop('platform')
        return refresh_index(req['ids'],req['action'])
    if 'scan' in req:
        return merge_catalog(req['scan'])
    if 'updates' in req:
        return registry_updates(req['updates'])
    if req.get('history'):
        return history()
    if 'guide' in req:
        url={**GUIDE,**FALLBACK}[req['guide']]
        subprocess.Popen(['/usr/bin/xdg-open',url],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        return True
    if os.geteuid()==0 or platform.machine()!='x86_64':
        raise Stop('platform')
    if (DATA/'oracle-pending-v1.json').exists() and set(req.get('ids',[])) & {DBFREE,HR} and req.get('action')!='update':
        raise Stop('oracle_recovery')
    def emit(row):
        print(json.dumps({"progress":row}),flush=True)
    scope=req.get('profile','single')
    if not re.fullmatch(r'[a-zA-Z0-9_.-]{1,120}',scope):
        raise Stop('selection')
    if req.get('recordEditor'):
        con=db()
        root=DATA/'vscode'
        fresh=req.get('fresh') and root.is_dir() and not root.is_symlink()
        track(con,'code',scope,receipt('code') if fresh else None)
        return True
    if req.get('remove'):
        return removal(req,emit)
    emit({'phase':'inventory'})
    action=req.get('action','install')
    if needs_refresh(req['ids'],action):
        if not req.get('afterRefresh') or not apt_refresh_recent():
            if req.get('revision'):
                raise Stop('changed')
            return dict(prepareLinux=True,rows=[],packages=[],changes=[],revision='prepare-linux')
    if action in ('update','reinstall'):
        EDITOR['transfer']=lambda n,total:report(task='download',received=n,total=total)
        return maintenance(req,emit)
    plan=preview(req['ids'])
    emit({'phase':'plan'})
    if req.get('revision') and any(r['id'] in (HR,DBFREE) and r['state']=='pending' for r in plan['rows']) and req.get("oracle") is not True:
        raise Stop("approval")
    if not req.get('revision'):
        return plan
    if plan['revision']!=req['revision']:
        raise Stop("changed")
    return apply(plan,emit,req.get('editor') is True,req['dependencies'],scope,req.get('oracleLite') is True)


if __name__=='__main__':
    os.umask(0o077)
    try:
        print(json.dumps({"result":main()}))
    except Exception as e:
        print(json.dumps({"error":str(e) if isinstance(e,Stop) else 'unavailable'}))
