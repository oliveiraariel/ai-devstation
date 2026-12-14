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
ROUTES={}
for route, group in [('APT',APT),('Flatpak',FLAT),('npm',JS),('Python',PYTHON),('npm-user',GLOBAL),('Composer',PHP),
                     ('Cargo',RUST),('Go',GO),('.NET',DOTNET),('GitHub',REPOS),('Guide',GUIDE),
                     ('Node.js',['node','npm']),('Oracle',['Oracle AI Database Free','Oracle HR']),
                     ('VS Code',['code','Oracle SQL Developer for VS Code']),('pip-user',['uv']),('Ruby',['Rails','Sinatra'])]:
    for key in group:
        assert key not in ROUTES
        ROUTES[key]=route
SYSTEM="/usr/bin:/bin"
ENV=dict(os.environ,PATH=f"{NODE}/bin:{BIN}:{SYSTEM}:/usr/local/bin",LC_ALL="C.UTF-8",GIT_TERMINAL_PROMPT="0",
         PIP_DISABLE_PIP_VERSION_CHECK="1",PIP_NO_INPUT="1",npm_config_audit="false",npm_config_fund="false")
class Stop(Exception):
    pass


def run(*args, cwd=None, seconds=300, data=None, optional=False):
    try:
        out=subprocess.run(args,cwd=cwd or HOME,env=ENV,input=data or "",capture_output=True,text=True,
                           errors="replace",timeout=seconds)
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
    raw=run('/usr/bin/dpkg-query','-W','-f=${Package} ${db:Status-Abbrev} ${Version}\\n',optional=True) or ''
    result={}
    for line in raw.splitlines():
        parts=line.split()
        if len(parts)==3 and parts[0] in names and parts[1] in ('ii','hi'):
            result[parts[0]]=parts[2]
    return result


def apt_plan(missing):
    if not missing:
        return []
    out=run('/usr/bin/apt-get','-s','--no-upgrade','--no-remove','install',*missing,optional=True)
    if out is None or re.search(r'^(Remv|Purg)|^Inst \S+ \[',out,re.M):
        return None
    changes=re.findall(r'^Inst ([a-z0-9.+:-]+) \(([^ ]+)',out,re.M)
    return [f"{p}={v}" for p,v in changes] if all(any(p==m for p,v in changes) for m in missing) else None


def preview(ids):
    if not ids or len(ids)!=len(set(ids)) or any(x not in ROUTES for x in ids):
        raise Stop("selection")
    names=packages(ids)
    present=installed(names)
    missing=[n for n in names if n not in present]
    changes=apt_plan(missing)
    rows=[]
    for x in ids:
        state='pending'
        if x in APT:
            if all(p in present for p in APT[x].split()):
                state='present'
            elif not changes or not Path('/usr/bin/pkexec').exists():
                state='blocked'
        if x in GUIDE:
            state='guide'
        if x in FLAT and not Path('/usr/bin/flatpak').is_file():
            state='blocked'
        rows.append(dict(id=x,route=ROUTES[x],state=state,url=GUIDE.get(x),target=APT.get(x) or FLAT.get(x) or JS.get(x) or PYTHON.get(x) or REPOS.get(x)))
    plan=dict(rows=rows,packages=missing,changes=changes or [],prior=[p+'='+v for p,v in present.items()])
    plan['revision']=hashlib.sha256(json.dumps(plan,sort_keys=True).encode()).hexdigest()
    return plan


def read_url(url,limit):
    with urllib.request.urlopen(url,timeout=40) as response:
        if not response.geturl().startswith("https://"):
            raise Stop("source")
        data=response.read(limit+1)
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
    if NODE.exists() or NODE.is_symlink():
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

def sql(text):
    result=run('/usr/bin/podman','exec','-i',ORACLE,'sqlplus','-s','/ as sysdba',
               data='whenever sqlerror exit failure\nset heading off feedback off echo off\nalter session set container=FREEPDB1;\n'+text+'\nexit\n',seconds=60)
    if re.search(r'(ORA|SP2)-\d+',result):
        raise Stop("oracle")
    return result


def oracle(item):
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
        if shutil.disk_usage(HOME).free < 15*1024**3:
            raise Stop("space")
        image='container-registry.oracle.com/database/free:latest'
        run(pod,'pull',image,seconds=2400)
        image_id=run(pod,'image','inspect','--format','{{.Id}}',image)
        token=secrets.token_hex(6)
        secret='devstation-'+token
        volume='devstation-data-'+token
        password='Ds9'+secrets.token_hex(12)
        run(pod,'secret','create',secret,'-',data=password)
        run(pod,'volume','create',volume)
        run(pod,'run','-d','--name',ORACLE,'--label','io.devstation.study=1',
            '--secret='+secret+',target=oracle_pwd','-p','127.0.0.1:1521:1521',
            '-v',volume+':/opt/oracle/oradata',image_id)
    else:
        raise Stop('oracle')
    for _ in range(90):
        try:
            if 'DS_READY' in sql("select 'DS_READY' from dual;"):
                break
        except Stop:
            pass
        time.sleep(4)
    else:
        raise Stop('oracle')
    if item=="Oracle AI Database Free":
        return 'present' if exists else 'done'
    if "HR_FOUND" in sql("select 'HR_FOUND' from dba_users where username='HR';"):
        if 'HR_OK' in sql("select 'HR_OK' from hr.employees where rownum=1;"):
            return 'present'
        raise Stop("conflict")
    scripts=[]
    for name,sha in [('hr_create','19bb40fdad9ff31b66aad4bb2eff1a13b730fec2f39eb13f25bd157c980e023f'),
                     ('hr_populate','420375c58700178b74949ccfc1a7b22bc2fd305c486fc558fca43f8ce3ddc4df')]:
        data=read_url("https://raw.githubusercontent.com/oracle-samples/db-sample-schemas/main/human_resources/"+name+".sql",150000)
        if hashlib.sha256(data).hexdigest()!=sha:
            raise Stop("integrity")
        scripts.append(data.decode())
    password="Hr9"+secrets.token_hex(10)
    credentials=DATA/'oracle-hr.txt'
    with credentials.open('x') as out:
        out.write("127.0.0.1:1521/FREEPDB1\nHR\n"+password+"\n")
    sql('create user HR identified by "'+password+'" default tablespace USERS quota 100M on USERS;\ngrant create session,create table,create view,create sequence,create procedure,create trigger to HR;')
    run(pod,'exec','-i',ORACLE,'sqlplus','-s','/nolog',data='whenever sqlerror exit failure\nconnect HR/"'+password+'"@localhost:1521/FREEPDB1\nset define off\n'+'\n'.join(scripts)+'\ncommit;\nexit\n')
    if 'HR_OK' not in sql("select 'HR_OK' from hr.employees having count(*)=107;"):
        raise Stop('oracle')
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
    return "done"


def execute(item,work):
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
        run("npm","install","--global","--prefix",HOME/'.local',"--registry=https://registry.npmjs.org",pkg,seconds=900)
        run(BIN/pkg,"--version",seconds=60)
    elif item=='uv':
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
            return 'present'
        dest.parent.mkdir(parents=True,exist_ok=True)
        run('/usr/bin/git','clone','--depth=1',url,dest)
        run('/usr/bin/git','-C',dest,'rev-parse','--verify','HEAD')
    elif item in ('Oracle HR','Oracle AI Database Free'):
        return oracle(item)
    elif item=='Oracle SQL Developer for VS Code':
        ext='Oracle.sql-developer'
        code=DATA/'vscode/bin/code'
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
    return con


def history():
    if not (DATA/'operations.sqlite').exists():
        return []
    con=db()
    return [dict(started=t,tool=i,status='open' if s=='running' else 'closed',operation='verify' if s=='present' else 'install',
                 passed=int(s in ('done','present')),checks=1) for t,i,s in con.execute(
        'SELECT started,tool,state FROM operations ORDER BY rowid DESC LIMIT 50') if i in ROUTES]


def apply(plan,emit,editor_ok,dependencies):
    con=db()
    lock=(DATA/'batch.lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    folder=None
    def work():
        nonlocal folder
        if folder is None:
            folder=Path(tempfile.mkdtemp(prefix="DevStation-Projeto-",dir=HOME))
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
    rows.sort(key=lambda r:ordered.index(r['id']))
    pending=[r for r in rows if r['route']=='APT' and r['state']=='pending']
    apt_done=False
    failures=set()
    for row in rows:
        item=row['id']
        if any(dep in failures and (item not in REPOS or dep=='git') for dep in dependencies.get(item,[])):
            failures.add(item)
            row.update(state='blocked', reason='dependency')
            emit(row)
            continue
        if item=='code':
            row['state']='done' if editor_ok else 'blocked'
            if not editor_ok:
                failures.add(item)
            emit(row)
            continue
        if row['state'] in ('guide','blocked','present'):
            if row['state']=='blocked':
                failures.add(item)
            emit(row)
            continue
        row['state']='running'
        emit(row)
        with con:
            rid=con.execute("INSERT INTO operations VALUES (?,?,?)",(int(time.time()),item,'running')).lastrowid
        try:
            if item in APT:
                if pending and not apt_done:
                    apt_done=True
                    if apt_plan(plan['packages'])!=plan['changes']:
                        raise Stop('changed')
                    chosen=[v for v in plan['changes'] if v.split('=')[0] in plan['packages']]
                    if len(chosen)!=len(plan['packages']) or not all(re.fullmatch('[a-z0-9.+-]+=[0-9A-Za-z.+:~-]+',v) for v in chosen):
                        raise Stop('changed')
                    run('/usr/bin/pkexec','/usr/bin/apt-get','--no-remove','--no-upgrade','-y','install',*chosen,seconds=3600,cwd=Path('/'))
                versions=installed(packages([item]))
                if not all(versions.get(p) and p+"="+versions[p] in plan['changes']+plan.get('prior',[]) for p in APT[item].split()):
                    raise Stop('apt')
                row['state']='done'
            elif (item in JS or item in GLOBAL or item=='npm') and 'node' in failures:
                raise Stop('node')
            elif item=='Oracle SQL Developer for VS Code' and not editor_ok:
                raise Stop('editor')
            else:
                row['state']=execute(item,work)
        except Exception as ex:
            failures.add(item)
            row.update(state='failed',reason=str(ex) if isinstance(ex,Stop) else 'unavailable')
        with con:
            con.execute("UPDATE operations SET state=? WHERE rowid=?",(row['state'],rid))
        emit(row)
    lock.close()
    con.close()
    return dict(rows=rows,folder=folder.name if folder else None)


def main():
    req=json.load(sys.stdin)
    if req.get('history'):
        return history()
    if 'guide' in req:
        url=GUIDE[req['guide']]
        subprocess.Popen(['/usr/bin/xdg-open',url],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        return True
    plan=preview(req['ids'])
    if req.get('revision') and 'Oracle AI Database Free' in req['ids'] and req.get("oracle") is not True:
        raise Stop("approval")
    if not req.get('revision'):
        return plan
    if plan['revision']!=req['revision']:
        raise Stop("changed")
    if os.geteuid()==0 or platform.machine()!='x86_64':
        raise Stop('platform')
    return apply(plan,lambda row:print(json.dumps({"progress":row}),flush=True),req.get('editor') is True,req['dependencies'])


if __name__=='__main__':
    os.umask(0o077)
    try:
        print(json.dumps({"result":main()}))
    except Exception as e:
        print(json.dumps({"error":str(e) if isinstance(e,Stop) else 'unavailable'}))
