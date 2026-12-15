"""Prepare a local SQL Developer connection. Never send credentials to the webview."""
import json, os, re, stat, subprocess, tempfile, time
from pathlib import Path

HOME = Path.home()
DATA = HOME / '.local/share/ai-devstation'
POD = '/usr/bin/podman'
NAME = 'devstation-oracle-free'
ENDPOINT = '127.0.0.1:1521/FREEPDB1'
PROFILE = 'system26.2.0.186.2220'
JDK = '/usr/lib/jvm/java-17-openjdk-amd64'
LABEL = 'HR - DevStation'
INFO = dict(role='', SavePassword='false', OracleConnectionType='BASIC',
            RaptorConnectionType='Oracle', serviceName='FREEPDB1',
            customUrl='jdbc:oracle:thin:@//'+ENDPOINT, oraDriverType='thin',
            hostname='127.0.0.1', driver='oracle.jdbc.OracleDriver', port='1521',
            subtype='oraJDBC', OS_AUTHENTICATION='false', KERBEROS_AUTHENTICATION='false',
            user='HR', ConnName=LABEL)
ENTRY = dict(name=LABEL, type='jdbc', info=INFO)


class Issue(Exception):
    pass


def password():
    path = DATA/'oracle-hr.txt'
    if not path.is_file() or path.resolve()!=path:
        raise Issue('credentials')
    st = path.stat()
    if st.st_uid != os.getuid() or st.st_mode & 0o077 or st.st_size>512:
        raise Issue('credentials')
    lines = path.read_text().splitlines()
    if len(lines)!=3 or lines[:2]!=[ENDPOINT,'HR'] or not re.fullmatch('[A-Za-z0-9]{8,64}',lines[2]):
        raise Issue('credentials')
    return lines[2]


def pod(*args, data='', seconds=15):
    p = subprocess.run([POD,*args],input=data,text=True,capture_output=True,timeout=seconds)
    return p.stdout.strip() if p.returncode==0 else ''


def check():
    if not Path(POD).is_file() or (DATA/'oracle-pending-v1.json').exists():
        raise Issue('database')
    info = json.loads(pod('inspect','--type','container',NAME) or '[{}]')[0]
    cid = info.get('Id','')
    if (info.get('Config',{}).get('Labels',{}).get('io.devstation.study')!='1'
            or not re.fullmatch('[a-f0-9]{64}',cid)):
        raise Issue('database')
    secret = password()
    if not info['State']['Running'] and not pod('start',cid,seconds=60):
        raise Issue('database')
    if pod('port',cid,'1521/tcp')!='127.0.0.1:1521':
        raise Issue('port')
    deadline = time.monotonic()+150
    while True:
        state=pod('exec','-i',cid,'sqlplus','-L','-s','/ as sysdba',data="""whenever sqlerror exit failure
set heading off feedback off echo off
alter session set container=FREEPDB1;
select 'ACCOUNT_'||account_status from dba_users where username='HR';
select 'PDB_READY' from dual;
exit
""")
        if 'PDB_READY' in state:
            break
        if time.monotonic()>=deadline:
            raise Issue('starting')
        time.sleep(3)
    if 'ACCOUNT_OPEN' not in state:
        raise Issue('account')
    # Authenticate only once, via stdin. Count tables, not mutable exercise rows.
    result=pod('exec','-i',cid,'sqlplus','-L','-s','/nolog',data=f"""whenever sqlerror exit failure
set heading off feedback off echo off define off
connect HR/"{secret}"@//127.0.0.1:1521/FREEPDB1
select 'LOGIN_OK' from dual where user='HR';
select 'TABLES_OK' from user_tables where table_name in
('EMPLOYEES','DEPARTMENTS','COUNTRIES','REGIONS','JOB_HISTORY','JOBS','LOCATIONS') having count(*)=7;
exit
""")
    if 'LOGIN_OK' not in result:
        raise Issue('login')
    if 'TABLES_OK' not in result:
        raise Issue('tables')


def write(path, payload, old=None):
    if path.resolve()!=path:
        raise Issue('profile')
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        tmp=Path(f.name)
        f.write(payload)
    try:
        if old is None:
            os.link(tmp,path)
        else:
            if path.read_bytes()!=old:
                raise Issue('profile')
            os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)


def running():
    for proc in Path('/proc').glob('[0-9]*'):
        try:
            if proc.stat().st_uid!=os.getuid() or (proc/'comm').read_text().strip() not in ('java','sqldeveloper','sqldeveloper.sh'):
                continue
            if b'sqldeveloper' in (proc/'cmdline').read_bytes().lower():
                return True
        except OSError:
            continue
    return False


def prepare():
    base=HOME/'.sqldeveloper'
    fallback=DATA/'HR-DevStation.json'
    payload=json.dumps({'connections':[ENTRY]},indent=2).encode()
    if not os.path.lexists(fallback):
        write(fallback,payload)
    elif fallback.is_symlink() or fallback.read_bytes()!=payload:
        raise Issue('profile')
    profiles=[p for p in base.glob('system26.2*') if p.is_dir()]
    if len(profiles)>1 and base/PROFILE not in profiles:
        return 'import'
    folder=profiles[0] if len(profiles)==1 else base/PROFILE
    path=folder/'o.jdeveloper.db.connection/connections.json'
    if path.resolve()!=path or path.with_suffix('.xml').exists():
        return 'import'
    if not path.exists():
        write(path,payload)
        return 'ready'
    if not path.is_file() or path.stat().st_size>8_000_000:
        return 'import'
    old=path.read_bytes()
    try:
        doc=json.loads(old)
        items=doc['connections']
        if not isinstance(items,list) or any(not isinstance(r,dict) for r in items):
            return 'import'
        for row in items:
            if str(row.get('name')).casefold()==LABEL.casefold():
                info=row.get('info',{})
                if (isinstance(info,dict) and info.get('customUrl')==INFO['customUrl']
                        and str(info.get('user')).upper()=='HR' and info.get('hostname')=='127.0.0.1'
                        and info.get('port')=='1521' and info.get('serviceName')=='FREEPDB1'):
                    return 'ready'
                raise Issue('conflict')
    except (ValueError,KeyError,TypeError):
        return 'import'
    items.append(ENTRY)
    with tempfile.NamedTemporaryFile(prefix='connections-',suffix='.bak',dir=DATA,delete=False) as backup:
        backup.write(old)
    write(path,json.dumps(doc,ensure_ascii=False,indent=2).encode(),old)
    return 'ready'


def show_password():
    import gi
    gi.require_version('Gtk','3.0')
    from gi.repository import Gtk, GLib
    dialog=Gtk.Dialog(title='Oracle HR · DevStation')
    dialog.add_button('Fechar',Gtk.ResponseType.CLOSE)
    box=dialog.get_content_area()
    box.set_border_width(20)
    box.set_spacing(12)
    box.add(Gtk.Label(label='HR  ·  '+ENDPOINT))
    field=Gtk.Entry()
    field.set_visibility(False)
    field.set_editable(False)
    field.set_text(password())
    box.add(field)
    toggle=Gtk.CheckButton(label='Mostrar senha')
    toggle.connect('toggled',lambda b:field.set_visibility(b.get_active()))
    box.add(toggle)
    dialog.show_all()
    GLib.timeout_add_seconds(90,lambda: dialog.response(Gtk.ResponseType.CLOSE))
    dialog.run()
    dialog.destroy()


def launch():
    root=DATA/'sqldeveloper'
    exe=root/'sqldeveloper.sh'
    if not exe.is_file() or exe.resolve()!=exe or not os.access(exe,os.X_OK):
        raise Issue('desktop')
    if running():
        raise Issue('close')
    check()
    if running():
        raise Issue('close')
    result=prepare()
    env=dict(os.environ,JAVA_HOME=JDK,PATH=JDK+'/bin:'+os.environ.get('PATH',''))
    subprocess.Popen([str(exe)],cwd=root,env=env,stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
    return result


if __name__=='__main__':
    import sys
    os.umask(0o077)
    try:
        if sys.argv[1]=='password':
            show_password()
            print('closed')
        else:
            print(launch())
    except Issue as error:
        print(str(error))
    except Exception:
        print('unavailable')
