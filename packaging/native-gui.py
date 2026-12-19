#!/usr/bin/python3
"""User-session installer/remover. All package writes are performed by APT."""
import os, sys, subprocess, tempfile, fcntl, threading, re
from pathlib import Path
PACKAGE = "devstation-beta-1-10"
VERSION = "1.10.0~beta.1"
NAME = "Devstation (Beta 1.10)"
MENU = Path("/usr/share/applications/devstation-beta-1-10.desktop")
EXE = Path("/usr/lib/devstation/beta-1-10/desktop")
APT = "/usr/bin/apt-get"
PKEXEC = "/usr/bin/pkexec"
LEGACY = {"ai-devstation": "Alpha", "devstation-beta-1-8": "Beta 1.8", "devstation-beta-1-9": "Beta 1.9"}
MINT_REFRESH = Path("/usr/bin/mintinstall-update-pkgcache")

def legacy_installed():
    found = []
    for package in LEGACY:
        p = subprocess.run(["/usr/bin/dpkg-query", "-W", "-f=${Status}|${Version}", package], capture_output=True, text=True)
        if p.returncode or not p.stdout.startswith("install ok installed|"): continue
        version = p.stdout.split("|",1)[1]
        if package == "ai-devstation" and not re.fullmatch(r"0\.1\.0~alpha\.[0-9]+",version): continue
        found.append(package)
    return found

def legacy_remove_command(packages):
    if not packages or set(packages)-set(legacy_installed()) or len(set(packages)) != len(packages):
        raise ValueError("Versões antigas não reconhecidas.")
    paths = {Path("/usr/bin/ai-devstation"), Path("/usr/bin/ai-devstation-desktop"), Path("/usr/lib/ai-devstation/desktop")}
    paths.update(Path("/usr/lib/devstation/beta-1-"+str(n)+"/desktop") for n in (8,9))
    for proc in Path("/proc").glob("[0-9]*/exe"):
        try:
            if proc.readlink() in paths: raise ValueError("Feche as versões anteriores antes de removê-las.")
        except OSError: pass
    # Only the named historical packages can be removed; never autoremove or purge.
    result = subprocess.run([APT,"-s","remove",*packages],capture_output=True,text=True,env={**os.environ,"LC_ALL":"C"})
    removals = {line.split()[1].split(":")[0] for line in result.stdout.splitlines() if line.startswith("Remv ")}
    if result.returncode or removals != set(packages) or any(line.startswith("Inst ") for line in result.stdout.splitlines()):
        raise ValueError("O APT não confirmou a remoção exclusiva das versões antigas.")
    return [PKEXEC,APT,"-y","remove",*packages]

def refresh_manager():
    # Official Mint user-session helper, never run as root or edit its cache directly.
    if not MINT_REFRESH.is_file(): return ""
    try:
        p = subprocess.run([str(MINT_REFRESH)],capture_output=True,text=True,timeout=75)
        if p.returncode == 0: return " Gerenciador de Aplicativos atualizado; reabra-o."
    except (OSError,subprocess.TimeoutExpired): pass
    return " Não foi possível atualizar o catálogo do Mint; feche e reabra o Gerenciador."


def desktop(home=None):
    home = (home or Path.home()).resolve()
    try:
        path = Path(subprocess.check_output(["/usr/bin/xdg-user-dir","DESKTOP"], text=True, timeout=4).strip()).resolve()
    except (OSError, subprocess.SubprocessError):
        path = next((home/n for n in ("Área de Trabalho","Área de trabalho","Desktop") if (home/n).is_dir()),home)
    if path == home or not path.is_relative_to(home) or not path.is_dir():
        raise ValueError("Pasta da área de trabalho indisponível.")
    return path

def shortcut(folder, create):
    link = folder / (NAME+".desktop")
    # A symlink to the DPkg-owned entry ensures it cannot launch after package removal.
    if link.is_symlink() and link.readlink() == MENU:
        if not create: link.unlink()
        return True
    if not create: return False
    if os.path.lexists(link): raise ValueError("Já existe um atalho particular com esse nome.")
    if not MENU.is_file(): raise ValueError("Entrada do menu não instalada.")
    link.symlink_to(MENU)
    return True

def installed():
    p=subprocess.run(["/usr/bin/dpkg-query","-W","-f=${Status}|${Version}",PACKAGE],capture_output=True,text=True)
    return p.returncode==0 and p.stdout=="install ok installed|"+VERSION

def present():
    p=subprocess.run(["/usr/bin/dpkg-query","-W","-f=${db:Status-Status}",PACKAGE],capture_output=True,text=True)
    return p.returncode==0 and p.stdout not in ("not-installed","config-files")

def running():
    for proc in Path("/proc").glob("[0-9]*/exe"):
        try:
            if proc.readlink()==EXE: return True
        except OSError: pass
    return False

def package_command(mode, deb=None):
    if mode=="install":
        if deb is None or not deb.is_file() or deb.is_symlink(): raise ValueError("Pacote não encontrado.")
        for field,value in (("Package",PACKAGE),("Version",VERSION),("Architecture","amd64")):
            if subprocess.check_output(["/usr/bin/dpkg-deb","-f",str(deb),field],text=True).strip()!=value:
                raise ValueError("O pacote não corresponde a esta versão.")
        return [PKEXEC,APT,"-y","--no-remove","install",str(deb)]
    if mode!="remove": raise ValueError("Operação inválida.")
    if running(): raise ValueError("Feche o Devstation desta versão e tente novamente.")
    result = subprocess.run([APT,"-s","remove",PACKAGE],capture_output=True,text=True,env={**os.environ,"LC_ALL":"C"})
    if result.returncode or any(line.split()[1].split(":")[0]!=PACKAGE for line in result.stdout.splitlines() if line.startswith("Remv ")):
        raise ValueError("O APT não confirmou uma remoção exclusiva desta versão.")
    return [PKEXEC,APT,"-y","remove",PACKAGE]

def gui(mode):
    if os.geteuid()==0: raise SystemExit("Execute como usuário normal.")
    import gi
    gi.require_version("Gtk","3.0")
    from gi.repository import Gtk, GLib
    title=("Instalar " if mode=="install" else "Desinstalar ")+NAME
    win=Gtk.Window(title=title);win.set_default_size(560,420);win.set_position(Gtk.WindowPosition.CENTER)
    box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12,margin=18)
    win.add(box)
    heading=Gtk.Label();heading.set_markup("<span size='x-large' weight='bold'>"+title+"</span>"); heading.set_xalign(0); box.pack_start(heading,False,False,0)
    note=Gtk.Label(label=("O pacote será registrado no Linux. A senha administrativa pode ser solicitada." if mode=="install" else "Feche esta versão do Devstation antes de continuar. Apenas esta versão será removida; ferramentas, projetos, perfis e bancos permanecerão."));note.set_xalign(0);note.set_line_wrap(True);box.pack_start(note,False,False,0)
    bar=Gtk.ProgressBar();box.pack_start(bar,False,False,0)
    log=Gtk.TextView(editable=False,monospace=True);log.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
    scroll=Gtk.ScrolledWindow();scroll.add(log);box.pack_start(scroll,True,True,0)
    choice=Gtk.CheckButton(label="Criar atalho na área de trabalho" if mode=="install" else "Remover atalho gerenciado desta versão");choice.set_active(True);box.pack_start(choice,False,False,0)
    old_choices = {}
    if mode=="install":
        for package in legacy_installed():
            old=Gtk.CheckButton(label="Remover "+LEGACY[package]+" ("+package+") após instalar")
            old.set_active(False);box.pack_start(old,False,False,0);old_choices[package]=old
        if old_choices:
            note.set_text(note.get_text()+" Se desejar, marque as versões antigas a remover. Projetos e ferramentas permanecem.")
    buttons=Gtk.Box(spacing=8);box.pack_start(buttons,False,False,0)
    close=Gtk.Button(label="Cancelar");go=Gtk.Button(label="Instalar" if mode=="install" else "Desinstalar");launch=Gtk.Button(label="Abrir Devstation")
    buttons.pack_end(go,False,False,0);buttons.pack_end(close,False,False,0);buttons.pack_start(launch,False,False,0)
    active=False
    def append(line):
        buf=log.get_buffer();buf.insert(buf.get_end_iter(),line);log.scroll_to_iter(buf.get_end_iter(),0,False,0,0);return False
    def pulse():
        if not active:return False
        bar.pulse();return True
    def finish(ok,msg):
        nonlocal active
        active=False;note.set_text(msg);
        for v in old_choices.values(): v.set_sensitive(not ok)
        bar.set_fraction(1 if ok else 0);close.set_sensitive(True);close.set_label("Concluir" if ok else "Fechar");go.set_sensitive(not ok);choice.set_sensitive(not ok);launch.set_sensitive(ok and mode=="install");return False
    def work(want, old_packages):
        try:
            deb=Path(__file__).resolve().with_name("Devstation-Beta-1.10.deb") if mode=="install" else None
            data=Path.home()/".local/share/ai-devstation"
            if mode=="remove" or old_packages:
                if data.resolve()!=data: raise ValueError("Diretório de dados não reconhecido.")
                data.mkdir(parents=True,exist_ok=True)
                lock=os.fdopen(os.open(data/"batch.lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600),"r+")
            else: lock=tempfile.TemporaryFile()
            with lock:
                fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                cmd=package_command(mode,deb)
                p=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors="replace")
                for line in p.stdout: GLib.idle_add(append,line)
                if p.wait() or (not installed() if mode=="install" else present()):raise ValueError("APT não confirmou a operação. Consulte o registro acima.")
                msg="Instalação concluída." if mode=="install" else "Desinstalação concluída."
                if want:
                    try: shortcut(desktop(),mode=="install")
                    except (OSError,ValueError) as e: msg+=" Atalho: "+str(e)
                if mode=="install" and old_packages:
                    try:
                        cmd=legacy_remove_command(old_packages)
                        p=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors="replace")
                        for line in p.stdout: GLib.idle_add(append,line)
                        if p.wait() or set(old_packages)&set(legacy_installed()): raise ValueError("Remoção não confirmada.")
                        msg+=" Versões antigas selecionadas removidas."
                        # Remove only the exact symlinks previously created by our graphical installers.
                        for package in old_packages:
                            if package=="ai-devstation": continue
                            n=package.rsplit("-",1)[1]
                            try:
                                link=desktop()/("Devstation (Beta 1."+n+").desktop")
                                if link.is_symlink() and link.readlink()==Path("/usr/share/applications/io.github.oliveiraariel.devstation.beta1"+n+".desktop"): link.unlink()
                            except (OSError,ValueError): pass
                    except (OSError,ValueError) as e: msg+=" Versões antigas: "+str(e)
                msg+=refresh_manager()
                GLib.idle_add(finish,True,msg)
        except Exception as e: GLib.idle_add(finish,False,str(e))
    def start(*_):
        nonlocal active
        if active:return
        active=True;close.set_sensitive(False);go.set_sensitive(False);choice.set_sensitive(False);launch.set_sensitive(False)
        note.set_text("Aguardando autorização e processamento do APT…");GLib.timeout_add(120,pulse)
        old_packages=[k for k,v in old_choices.items() if v.get_active()]
        for v in old_choices.values(): v.set_sensitive(False)
        threading.Thread(target=work,args=(choice.get_active(),old_packages),daemon=True).start()
    go.connect("clicked",start);close.connect("clicked",lambda *_:win.destroy())
    launch.connect("clicked",lambda *_:(subprocess.Popen(["/usr/bin/"+PACKAGE+"-desktop"],start_new_session=True),win.destroy()))
    win.connect("delete-event",lambda *_:active);win.connect("destroy",Gtk.main_quit)
    win.show_all();launch.set_sensitive(False);Gtk.main()

if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="refresh":
        if os.geteuid()==0: raise SystemExit(1)
        raise SystemExit(0 if refresh_manager().startswith(" Gerenciador") else 1)
    gui("remove" if len(sys.argv)==2 and sys.argv[1]=="remove" else "install")
