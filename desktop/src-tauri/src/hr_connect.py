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
OLD_LABEL = 'HR - DevStation'
LABEL = 'hr'
INFO = dict(role='', SavePassword='false', OracleConnectionType='BASIC',
            RaptorConnectionType='Oracle', serviceName='FREEPDB1',
            customUrl='jdbc:oracle:thin:@//'+ENDPOINT, oraDriverType='thin',
            hostname='127.0.0.1', driver='oracle.jdbc.OracleDriver', port='1521',
            subtype='oraJDBC', OS_AUTHENTICATION='false', KERBEROS_AUTHENTICATION='false',
            user='hr', ConnName=LABEL)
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
    if len(lines)!=3 or lines[:2]!=[ENDPOINT,'HR'] or not re.fullmatch('hr|[A-Za-z0-9]{8,64}',lines[2]):
        raise Issue('credentials')
    return lines[2]


def pod(*args, data='', seconds=15):
    try:
        p = subprocess.run([POD,*args],input=data,text=True,capture_output=True,timeout=seconds)
    except subprocess.TimeoutExpired:
        if 'PDB_READY' in data:
            return ''
        raise Issue('starting') from None
    if 'LOGIN_OK' in data and re.search(r'(?m)^\s*ORA-(12514|12528|12541|01033):',p.stdout+'\n'+p.stderr):
        raise Issue('starting')
    return p.stdout.strip() if p.returncode==0 else ''


def check(migrate=True):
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
    deadline = time.monotonic()+360
    while True:
        state=pod('exec','-i',cid,'sqlplus','-L','-s','/ as sysdba',data="""whenever sqlerror exit failure
set heading off feedback off echo off
alter session set container=FREEPDB1;
select 'ACCOUNT_'||account_status from dba_users where username='HR';
select 'PDB_READY' from v$pdbs where name='FREEPDB1' and open_mode='READ WRITE';
exit
""")
        if 'PDB_READY' in state:
            break
        if time.monotonic()>=deadline:
            raise Issue('starting')
        time.sleep(3)
    if 'ACCOUNT_OPEN' not in state:
        raise Issue('account')
    # A private marker allows recovery if SQL committed before the file was replaced.
    marker=DATA/'hr-change.pending'
    credentials=DATA/'oracle-hr.txt'
    if secret=='hr' or not migrate:
        # SYSDBA can query the PDB before the listener accepts client logins.
        while True:
            try:
                verify(cid,secret)
                break
            except Issue as error:
                if str(error)!='starting' or time.monotonic()>=deadline:
                    raise
                time.sleep(2)
        marker.unlink(missing_ok=True)
        return
    if not re.fullmatch('Hr9[a-f0-9]{20}',secret):
        raise Issue('custom')
    original=credentials.read_bytes()
    if marker.exists():
        if marker.is_symlink() or marker.read_text()!=cid:
            raise Issue('credentials')
        try:
            verify(cid,'hr')
        except Issue as error:
            if str(error)!='login':
                raise
            verify(cid,secret)
            marker.unlink()
            raise Issue('policy')
    else:
        verify(cid,secret)
        write(marker,cid.encode())
        result=pod('exec','-i',cid,'sqlplus','-L','-s','/nolog',data=f"""whenever sqlerror exit failure
set echo off define off
connect hr/"{secret}"@//127.0.0.1:1521/FREEPDB1
alter user HR identified by "hr" replace "{secret}";
prompt CHANGED_OK
exit
""")
        if 'CHANGED_OK' not in result:
            raise Issue('policy')
        verify(cid,'hr')
    write(credentials,(ENDPOINT+'\nHR\nhr\n').encode(),original)
    marker.unlink()


def verify(cid,secret):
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
    fallback=DATA/'hr.json'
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
        current=None
        for row in items:
            label=str(row.get('name')).casefold()
            if label not in (LABEL,OLD_LABEL.casefold()):
                continue
            info=row.get('info',{})
            local=(isinstance(info,dict) and info.get('customUrl')==INFO['customUrl']
                   and str(info.get('user')).upper()=='HR' and info.get('hostname')=='127.0.0.1'
                   and str(info.get('port'))=='1521' and info.get('serviceName')=='FREEPDB1')
            if label==LABEL:
                if not local:
                    raise Issue('conflict')
                return 'ready'
            if local:
                current=row
    except (ValueError,KeyError,TypeError):
        return 'import'
    if current is None:
        items.append(ENTRY)
    else:
        current['name']=LABEL
        current['info'].update(ConnName=LABEL,user=LABEL,SavePassword='false')
        current['info'].pop('password',None)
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
    box.add(Gtk.Label(label='hr  ·  '+ENDPOINT))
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


def install_launcher(source):
    """Only migrate the exact shell script emitted by install_desktop."""
    import shlex
    root=DATA/'sqldeveloper'
    launcher=root/'devstation-launch'
    helper=DATA/'hr-launch-2.20.py'
    payload=source.encode()
    if not os.path.lexists(helper):
        write(helper,payload)
    if helper.resolve()!=helper or not helper.is_file() or helper.read_bytes()!=payload:
        raise Issue('profile')
    old=('#!/bin/sh\nset -e\nexport JAVA_HOME='+JDK+
         '\nexport PATH="$JAVA_HOME/bin:$PATH"\ncd '+shlex.quote(str(root))+
         '\nexec ./sqldeveloper.sh\n').encode()
    if launcher.resolve()==launcher and launcher.is_file() and launcher.read_bytes()==old:
        with tempfile.NamedTemporaryFile(dir=root,delete=False) as f:
            tmp=Path(f.name)
            f.write(('#!/bin/sh\nexec /usr/bin/python3 -I '+shlex.quote(str(helper))+' shortcut\n').encode())
        try:
            tmp.chmod(0o700)
            if launcher.resolve()==launcher and launcher.read_bytes()==old:
                tmp.replace(launcher)
        finally:
            tmp.unlink(missing_ok=True)
    return helper


def launch(managed=True):
    import fcntl
    root=DATA/'sqldeveloper'
    exe=root/'sqldeveloper.sh'
    if not exe.is_file() or exe.resolve()!=exe or not os.access(exe,os.X_OK):
        raise Issue('desktop')
    # A second shortcut must not bypass an in-progress check. Hand the
    # launch lock to the shell while Java becomes visible in /proc.
    with (DATA/'hr-open.lock').open('a') as opening, (DATA/'batch.lock').open('a') as batch:
        try:
            for lock in (opening,batch):
                fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise Issue('close' if lock is opening else 'busy') from None
        if running():
            raise Issue('close')
        result='standalone'
        if managed:
            check(False)
            if running():
                raise Issue('close')
            result=prepare()
        env=dict(os.environ,JAVA_HOME=JDK,PATH=JDK+'/bin:'+os.environ.get('PATH',''))
        subprocess.Popen([str(exe)],cwd=root,env=env,stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                         start_new_session=True,pass_fds=(opening.fileno(),))
        return result


def shortcut():
    managed=(DATA/'oracle-hr.txt').is_file() and not (DATA/'hr-disabled').exists()
    try:
        result=launch(managed)
        if result!='import':
            return
        reason='profile'
    except Issue as error:
        reason=str(error)
        if reason=='close':
            return
    # Never fall through to a second, unchecked launch.
    import gi
    gi.require_version('Gtk','3.0')
    from gi.repository import Gtk
    messages={
        'busy':'O DevStation está em uso. Aguarde a operação terminar.',
        'starting':'O banco ainda está iniciando. Aguarde e tente novamente.',
        'account':'Verifique a conta HR no perfil Estudos.',
        'login':'Confira a senha do HR e o serviço FREEPDB1.',
        'tables':'A conexão foi aceita, mas faltam tabelas do HR.',
        'profile':'Confira a conexão hr no SQL Developer e o perfil Estudos no DevStation.',
    }
    dialog=Gtk.MessageDialog(text='Oracle SQL Developer',buttons=Gtk.ButtonsType.CLOSE)
    dialog.format_secondary_text(messages.get(reason,'Confira o Oracle HR no DevStation.'))
    dialog.run()
    dialog.destroy()


if __name__=='__main__':
    import sys
    os.umask(0o077)
    try:
        if sys.argv[1]=='password':
            show_password()
            print('closed')
        elif sys.argv[1]=='shortcut':
            shortcut()
        else:
            print(launch())
    except Issue as error:
        print(str(error))
    except Exception:
        print('unavailable')
