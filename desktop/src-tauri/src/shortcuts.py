"""Desktop entries for verified batch results. Shared catalog globals come from install.py."""
CLI = {
    'git':'git','gh':'gh','python3':'python3','curl':'curl','wget':'wget','build-essential':'make',
    'pkg-config':'pkg-config','zip':'zip','unzip':'unzip','CMake':'cmake','Neovim':'nvim',
    'pip':'pip3','PHP':'php','Composer':'composer','OpenJDK':'java','Maven':'mvn',
    'Gradle':'gradle','Kotlin':'kotlin','Go':'go','.NET SDK':'dotnet','Ruby':'ruby',
    'Elixir':'iex','Rust + Cargo':'cargo','PostgreSQL':'psql','MariaDB':'mariadb',
    'MySQL':'mysql','SQLite':'sqlite3','Redis':'redis-cli','Valkey':'valkey-cli',
    'HTTPie':'http','Docker Engine':'docker','Podman':'podman','Docker Compose':'docker',
    'Poetry':'poetry','Helm':'helm','kubectl':'kubectl','bsdtar':'bsdtar',
    'OpenJDK 17':'java','Nginx':'nginx','Apache HTTP Server':'apache2','Caddy':'caddy',
    'uv':'uv','node':'node','npm':'npm'
}


def desktop_dir():
    try:
        path=Path(subprocess.check_output(['/usr/bin/xdg-user-dir','DESKTOP'],text=True,timeout=4).strip())
    except (OSError,subprocess.SubprocessError):
        path=next((HOME/n for n in ('Área de Trabalho','Desktop') if (HOME/n).is_dir()),HOME)
    path=path.resolve()
    if path==HOME.resolve() or not path.is_relative_to(HOME.resolve()) or not path.is_dir():
        raise ValueError('desktop')
    return path


def oracle_launcher():
    helper={'__name__':'helper'}
    exec(HR_HELPER,helper)
    helper['DATA']=DATA
    return helper['install_launcher'](HR_HELPER)


def shortcut_spec(item,record):
    if item=='bridge':
        return ['/usr/bin/env','DO_NOT_TRACK=1','OPENCLAW_NO_AUTO_UPDATE=1','OPENCLAW_TELEMETRY=0','PATH='+ENV['PATH'],str(stack_root()/REPOS['control-room']/'scripts/openclaw-workspace')],'applications-development',False
    if item==DESKTOP:
        root,menu=paths(item)
        icon=next((line[5:] for line in menu.read_text().splitlines() if line.startswith('Icon=')),'applications-development')
        if 'HR_HELPER' in globals():
            helper=oracle_launcher()
            return ['/usr/bin/python3','-I',str(helper),'shortcut'],icon,False
        return [str(root/'devstation-launch')],icon,False
    if item=='code':
        return [str(DATA/'vscode/bin/code')],str(DATA/'vscode/resources/app/resources/linux/code.png'),False
    if item in FLAT:
        return [FP,'run',FLAT[item]],FLAT[item],False
    if item in PROJECTS:
        if not record or not record.get('folder'):
            return
        base=paths(item,record['folder'])[0]
        if item in JS:
            name={'TypeScript':'tsc','Next.js':'next','Angular':'ng','Tauri':'tauri','SvelteKit':'svelte-kit','React Native':'react-native'}.get(item,JS[item])
            exe=base/'node_modules/.bin'/name
        elif item in PYTHON:
            exe=base/'.venv/bin'/('django-admin' if item=='Django' else PYTHON[item])
        elif item=='PHPUnit':
            exe=base/'vendor/bin/phpunit'
        elif item=='Rails':
            exe=base/'gems/bin/rails'
        else:
            return
        if not exe.is_file() or not exe.resolve().is_relative_to(base):
            return
    elif item in CLI or item in GLOBAL:
        name=GLOBAL.get(item) or CLI.get(item)
        if item=='OpenJDK 17':
            exe=JDK17/'bin/java'
        elif item in GLOBAL or item in ('node','npm','uv'):
            exe=BIN/name
        else:
            exe=next((Path(p)/name for p in ('/usr/bin','/usr/sbin') if (Path(p)/name).is_file()),None)
    else:
        return
    if not exe or not os.access(exe,os.X_OK):
        raise ValueError('executable')
    if item in ('SQLite','python3','Neovim','node','Elixir','Redis','Valkey'):
        return [str(exe)],'utilities-terminal',True
    import shlex
    # Only catalog arguments. Never start a system service on a double click.
    args=[str(exe)]
    if item=='Docker Compose':
        args.append('compose')
    args.append('-h' if item in ('Nginx','Apache HTTP Server','zip','unzip') else '--help')
    script='export PATH='+shlex.quote(str(BIN))+':'+shlex.quote(str(exe.parent))+':"$PATH"; '+shlex.join(args)+'; exec /bin/bash -i'
    return ['/bin/bash','-c',script],'utilities-terminal',True


def desktop_quote(value):
    if any(c in value for c in '\r\n%'):
        raise ValueError('argument')
    escaped=''.join(('\\' if c in '"`$\\' else '')+c for c in value)
    return '"'+escaped.replace('\\','\\\\')+'"'


def manage_link(desk,item,record,remove):
    title={'bridge':'OpenClaw Workspace','code':'VS Code','python3':'Python 3','gh':'GitHub CLI','node':'Node.js','git':'Git'}.get(item,item)
    link=desk/('AI DevStation - '+title+'.desktop')
    body_before=None
    if link.parent!=desk or link.is_symlink():
        raise ValueError('occupied')
    if link.exists():
        if not link.is_file() or link.stat().st_size>65536:
            raise ValueError('occupied')
        body_before=link.read_bytes()
        body,sep,digest=body_before.rpartition(b'X-DevStation-Checksum=')
        if not sep or hashlib.sha256(body).hexdigest().encode()!=digest.strip():
            raise ValueError('occupied')
        if remove:
            link.unlink()
            return
    if remove:
        return
    spec=shortcut_spec(item,record)
    if not spec:
        return
    argv,icon,terminal=spec
    if not Path(argv[0]).is_file() or '\n' in icon or '\r' in icon:
        raise ValueError('invalid')
    command=' '.join(desktop_quote(x) for x in argv)
    body=('[Desktop Entry]\nType=Application\nName='+title+'\nExec='+command+'\nIcon='+icon+
          '\nTerminal='+str(terminal).lower()+'\nCategories=Development;\n').encode()
    content=body+b'X-DevStation-Checksum='+hashlib.sha256(body).hexdigest().encode()+b'\n'
    if link.exists() and link.read_bytes()==content:
        return
    with tempfile.NamedTemporaryFile(dir=desk,delete=False) as f:
        f.write(content)
        temp=Path(f.name)
    try:
        temp.chmod(0o755)
        if link.exists():
            if link.read_bytes()!=body_before:
                raise ValueError('occupied')
            temp.replace(link)
        else:
            os.link(temp,link)
    finally:
        temp.unlink(missing_ok=True)
    try:
        subprocess.run(['/usr/bin/gio','set',str(link),'metadata::trusted','true'],capture_output=True,timeout=3)
    except (OSError,subprocess.SubprocessError):
        pass
    return True


def desktop_results(req,result):
    remove=req.get('remove')
    if not req.get('revision') or not isinstance(result,dict):
        return
    graphical=set(FLAT)|{DESKTOP,'code'}
    if any(r['id']=='bridge' and r['route']=='OpenClaw' for r in result.get('rows',[])):
        graphical.add('bridge')
    terminal=req.get('terminalLinks') is True
    if not remove and not terminal:
        try:
            desk=desktop_dir()
            for old in (set(CLI)|set(GLOBAL)|set(PROJECTS))-graphical:
                try: manage_link(desk,old,None,True)
                except (ValueError,OSError): pass
        except (ValueError,OSError): pass
    if not remove and 'HR_HELPER' in globals() and any(
            r['id'] in (DESKTOP,HR) and r['state'] in ('done','present')
            for r in result.get('rows',[])) and desktop_ready():
        try:
            oracle_launcher()
        except Exception:
            result.setdefault('shortcutErrors',[]).append(DESKTOP)
    if not remove and req.get('shortcuts') is not True: return
    errors=result.get("shortcutErrors",[])
    count=0
    for row in result.get('rows',[]):
        item=row['id']
        if row['state'] not in (('removed','archived') if remove else ('done','present')):
            continue
        if not remove and not terminal and item not in graphical: continue
        if item not in CLI and item not in GLOBAL and item not in FLAT and item not in PROJECTS and item not in (DESKTOP,'code','bridge'):
            continue
        try:
            record=None
            if not remove and (row['state']=='present' or item in PROJECTS or item=='code'):
                import contextlib
                with contextlib.closing(db()) as con:
                    record=read_receipt(con,item)
                if not record:
                    continue
            if manage_link(desktop_dir(),item,record,remove):
                count+=1
        except Exception:
            errors.append(item)
    result.update(shortcutsCreated=count,shortcutErrors=errors)
