#!/usr/bin/python3
"""User-session installer/remover. All package writes are performed by APT."""
import os, sys, subprocess, tempfile, fcntl, threading, re
from pathlib import Path
PACKAGE = "devstation-beta-2-22"
VERSION = "2.22.0~beta.1"
NAME = "Devstation (Beta 2.22)"
MENU = Path("/usr/share/applications/devstation-beta-2-22.desktop")
EXE = Path("/usr/lib/devstation/beta-2-22/desktop")
APT = "/usr/bin/apt-get"
PKEXEC = "/usr/bin/pkexec"
LEGACY = {"ai-devstation": "Alpha",
          **{f"devstation-beta-1-{n}": f"Beta 1.{n}" for n in (8, 9, 10)},
          **{f"devstation-beta-2-{n}": f"Beta 2.{n}" for n in range(13)}}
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
    paths.update(Path("/usr/lib/devstation/beta-1-"+str(n)+"/desktop") for n in (8,9,10))
    paths.update(Path("/usr/lib/devstation/beta-2-"+str(n)+"/desktop") for n in range(13))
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
    marker = "X-Devstation-Shortcut=" + PACKAGE
    if link.is_symlink() and link.readlink() == MENU:
        link.unlink()
        if not create: return True
    if os.path.lexists(link):
        owned = (not link.is_symlink() and link.is_file() and
                 link.stat().st_uid == os.getuid() and
                 marker.encode() in link.read_bytes().splitlines())
        if not owned:
            if create: raise ValueError("Já existe um atalho particular com esse nome.")
            return False
        if not create:
            link.unlink()
            return True
    if not create: return False
    body = MENU.read_text().replace("Icon="+PACKAGE, "Icon=/usr/share/pixmaps/"+PACKAGE+".png")
    with tempfile.NamedTemporaryFile(mode="w", dir=folder, delete=False) as tmp:
        tmp.write(body.rstrip()+"\n"+marker+"\n")
    try:
        os.chmod(tmp.name, 0o755)
        os.replace(tmp.name, link)
    finally:
        Path(tmp.name).unlink(missing_ok=True)
    try:
        subprocess.run(["/usr/bin/gio","set",str(link),"metadata::trusted","true"],
                       timeout=3, capture_output=True)
    except (OSError, subprocess.TimeoutExpired):
        pass
    return True

def remove_legacy_shortcut(folder, package):
    if package == "ai-devstation" or package not in LEGACY:
        return
    link = folder / ("Devstation (" + LEGACY[package] + ").desktop")
    filename = package + ".desktop"
    if package in ("devstation-beta-1-8", "devstation-beta-1-9"):
        filename = "io.github.oliveiraariel.devstation.beta1" + package[-1] + ".desktop"
    if link.is_symlink():
        if link.readlink() == Path("/usr/share/applications") / filename:
            link.unlink()
    elif (link.is_file() and link.stat().st_uid == os.getuid() and link.stat().st_size < 65536
          and ("X-Devstation-Shortcut=" + package).encode() in link.read_bytes().splitlines()):
        link.unlink()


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
    return [PKEXEC,"/usr/lib/devstation/beta-2-22/remove-packages","pt-uninstall"]

# Installer styling is local to this process; the application's selected theme is unchanged.
STYLE = b"""
window.devstation { background: linear-gradient(150deg, #07111e, #102337 58%, #091322); color: #e8f5ff; }
.devstation label { color: #e8f5ff; }
.devstation .brand { font-size: 30px; font-weight: bold; }
.devstation .version { font-size: 13px; color: #63e5df; font-weight: bold; }
.devstation .halo { background: radial-gradient(circle, #184a54, #102b3e 58%, #102337); border: 1px solid #38d9cf; border-radius: 80px; box-shadow: 0 0 20px #218c91; padding: 15px; }
.devstation .muted { color: #b3c6d9; font-size: 13px; }
.devstation .status { font-weight: bold; font-size: 15px; }
.devstation .panel { background: #0d1c2c; border: 1px solid #31495b; border-radius: 10px; padding: 14px; }
.devstation button { background-image: none; background-color: #182c41; border: 1px solid #486578; border-radius: 7px; color: #e8f5ff; padding: 9px 20px; font-weight: bold; box-shadow: none; text-shadow: none; }
.devstation button.primary { background-color: #42e2d2; border-color: #6bfff1; color: #061d25; }
.devstation button.primary label { color: #061d25; }
.devstation button.primary:hover { background-color: #84f4e8; }
.devstation button:hover { border-color: #70efdf; }
.devstation button:disabled { opacity: 0.45; }
.devstation progressbar trough { min-height: 8px; border: 0; border-radius: 5px; background-color: #294055; }
.devstation progressbar progress { min-height: 8px; border: 0; border-radius: 5px; background-image: linear-gradient(to right, #28a8ed, #50f5d4); background-color: #50f5d4; }
.devstation textview, .devstation textview text { background-color: #081321; color: #c6e4e9; }
.devstation checkbutton check:checked { background-color: #159b96; }
"""

def logo_path():
    bundled = Path(__file__).resolve().with_name("devstation-logo.png")
    installed_logo = Path("/usr/share/pixmaps") / (PACKAGE + ".png")
    return next((p for p in (bundled, installed_logo) if p.is_file()), None)

def gui(mode):
    if os.geteuid()==0: raise SystemExit("Execute como usuário normal.")
    import gi
    gi.require_version("Gtk","3.0")
    from gi.repository import Gtk, GLib, Gdk, GdkPixbuf
    title=("Instalar " if mode=="install" else "Desinstalar ")+NAME
    win=Gtk.Window(title=title)
    win.set_decorated(False)
    win.set_default_size(480, -1); win.set_position(Gtk.WindowPosition.CENTER)
    win.get_style_context().add_class("devstation")
    css=Gtk.CssProvider(); css.load_from_data(STYLE)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12,margin=20)
    win.add(box)
    brand=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=5)
    grip=Gtk.EventBox()
    grip.set_visible_window(False)
    grip.add(brand)
    grip.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
    def drag(_, event):
        if event.button == 1 and event.type == Gdk.EventType.BUTTON_PRESS:
            win.begin_move_drag(1,int(event.x_root),int(event.y_root),event.time)
            return True
        return False
    grip.connect("button-press-event",drag)
    box.pack_start(grip,False,False,0)
    halo=Gtk.Box();halo.set_halign(Gtk.Align.CENTER);halo.get_style_context().add_class("halo")
    logo=logo_path()
    if logo:
        pix=GdkPixbuf.Pixbuf.new_from_file_at_scale(str(logo),80,80,True)
        halo.add(Gtk.Image.new_from_pixbuf(pix));win.set_icon(pix)
    else: halo.add(Gtk.Image.new_from_icon_name("applications-development",Gtk.IconSize.DIALOG))
    brand.pack_start(halo,False,False,5)
    heading=Gtk.Label(label="Devstation");heading.get_style_context().add_class("brand");brand.pack_start(heading,False,False,0)
    version=Gtk.Label(label="BETA 2.22  ·  "+("INSTALADOR" if mode=="install" else "DESINSTALADOR"))
    version.get_style_context().add_class("version");brand.pack_start(version,False,False,0)
    panel=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=10)
    panel.get_style_context().add_class("panel");box.pack_start(panel,False,False,0)
    note=Gtk.Label(label=("Instalar o DevStation?" if mode=="install" else "Pronto para desinstalar"));note.get_style_context().add_class("status");note.set_xalign(0);note.set_line_wrap(True);note.set_max_width_chars(52);panel.pack_start(note,False,False,0)
    info=Gtk.Label(label=("Digite sua senha na janela do Linux para instalar o DevStation. O Linux pode mostrar “apt-get” e o nome do pacote em uma mensagem em inglês." if mode=="install" else "Feche esta versão antes de continuar. As ferramentas, os projetos e os bancos serão preservados."))
    info.get_style_context().add_class("muted");info.set_xalign(0);info.set_line_wrap(True);info.set_max_width_chars(52);panel.pack_start(info,False,False,0)
    bar=Gtk.ProgressBar();bar.set_no_show_all(True);panel.pack_start(bar,False,False,0)
    log=Gtk.TextView(editable=False,monospace=True);log.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
    scroll=Gtk.ScrolledWindow();scroll.set_min_content_height(130);scroll.add(log)
    details=Gtk.Expander(label="Detalhes da operação");details.add(scroll);panel.pack_start(details,False,False,0)
    choice=Gtk.CheckButton(label="Criar atalho na área de trabalho" if mode=="install" else "Remover atalho gerenciado desta versão");choice.set_active(True)
    options=Gtk.Expander(label="Opções de instalação" if mode=="install" else "Opções de remoção")
    option_box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=6,margin_top=7)
    options.add(option_box);option_box.pack_start(choice,False,False,0);panel.pack_start(options,False,False,0)
    old_choices = {}
    if mode=="install":
        previous=legacy_installed()
        versions=option_box
        if len(previous)>3:
            area=Gtk.ScrolledWindow()
            area.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            area.set_min_content_height(108)
            versions=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=4)
            area.add(versions)
            option_box.pack_start(area,False,False,0)
        for package in previous:
            old=Gtk.CheckButton(label="Remover "+LEGACY[package]+" após instalar")
            old.set_active(False);versions.pack_start(old,False,False,0);old_choices[package]=old
    buttons=Gtk.Box(spacing=10);box.pack_start(buttons,False,False,0)
    close=Gtk.Button(label="Cancelar");go=Gtk.Button(label="Autorizar e instalar" if mode=="install" else "Desinstalar")
    go.get_style_context().add_class("primary")
    buttons.pack_end(go,False,False,0);buttons.pack_end(close,False,False,0)
    launch=Gtk.Button(label="Abrir Devstation");launch.get_style_context().add_class("primary")
    launch.set_no_show_all(True);buttons.pack_end(launch,False,False,0)
    launch.set_sensitive(False)
    def open_app(*_):
        try:
            subprocess.Popen(["/usr/bin/"+PACKAGE+"-desktop"],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
        except OSError:
            info.set_text("Não foi possível abrir automaticamente. Use o menu Desenvolvimento.")
            return
        win.destroy()
    launch.connect("clicked",open_app)
    active=False
    def append(line):
        buf=log.get_buffer();buf.insert(buf.get_end_iter(),line);log.scroll_to_iter(buf.get_end_iter(),0,False,0,0);return False
    def pulse():
        if not active:return False
        bar.pulse();return True
    def finish(ok,msg):
        nonlocal active
        active=False
        headline=("Instalação concluída" if mode=="install" else "Desinstalação concluída") if ok else "Operação não concluída"
        note.set_text(headline);info.set_text(msg)
        bar.set_fraction(1 if ok else 0);close.set_sensitive(True);close.set_label("OK" if ok else "Fechar")
        go.set_sensitive(not ok);choice.set_sensitive(not ok)
        for v in old_choices.values(): v.set_sensitive(not ok)
        if not ok:
            details.set_expanded(True)
            return False
        # The same small window becomes the final confirmation, exactly like the old
        # user-session assistant. No native package-manager window is left behind.
        options.hide()
        details.set_expanded(False)
        go.hide()
        if mode=="install":
            launch.set_sensitive(True);launch.show()
        close.grab_focus()
        win.resize(480, 1)
        return False
    def work(want, old_packages):
        try:
            deb=Path(__file__).resolve().with_name("Devstation-Beta-2.22.deb") if mode=="install" else None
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
                result=p.wait()
                if result==126:
                    raise ValueError("Autorização cancelada. Para tentar novamente, clique no botão de confirmação.")
                if result==127:
                    raise ValueError("O Linux não conseguiu autorizar a operação. Confira os detalhes e tente novamente.")
                if result or (not installed() if mode=="install" else present()):raise ValueError("APT não confirmou a operação. Consulte os detalhes da operação.")
                msg="Devstation (Beta 2.22) está instalado. Clique em OK para fechar ou abra o aplicativo agora." if mode=="install" else "Desinstalação concluída."
                if want:
                    try:
                        if shortcut(desktop(),mode=="install") and mode=="install": msg+=" Atalho na área de trabalho disponível."
                    except (OSError,ValueError) as e: msg+=" Atalho: "+str(e)
                if mode=="install" and old_packages:
                    try:
                        GLib.idle_add(info.set_text,"O Linux pode pedir sua senha novamente para remover as versões antigas selecionadas.")
                        cmd=legacy_remove_command(old_packages)
                        p=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors="replace")
                        for line in p.stdout: GLib.idle_add(append,line)
                        if p.wait() or set(old_packages)&set(legacy_installed()): raise ValueError("Remoção não confirmada.")
                        msg+=" Versões antigas selecionadas removidas."
                        for package in old_packages:
                            try:
                                remove_legacy_shortcut(desktop(), package)
                            except (OSError,ValueError):
                                msg+=" Confira o atalho de "+LEGACY[package]+"."
                    except (OSError,ValueError) as e: msg+=" Versões antigas: "+str(e)
                msg+=refresh_manager()
                GLib.idle_add(finish,True,msg)
        except Exception as e: GLib.idle_add(finish,False,str(e))
    def start(*_):
        nonlocal active
        if active:return
        active=True;bar.show();close.set_sensitive(False);go.set_sensitive(False);choice.set_sensitive(False)
        note.set_text("Instalando…" if mode=="install" else "Desinstalando…");info.set_text("Autorize a instalação do DevStation na janela do Linux. O comando apt-get instala o pacote selecionado." if mode=="install" else "Digite sua senha na janela do Linux para desinstalar esta versão do DevStation.");GLib.timeout_add(120,pulse)
        old_packages=[k for k,v in old_choices.items() if v.get_active()]
        for v in old_choices.values(): v.set_sensitive(False)
        threading.Thread(target=work,args=(choice.get_active(),old_packages),daemon=True).start()
    go.connect("clicked",start);close.connect("clicked",lambda *_:win.destroy())
    win.connect("delete-event",lambda *_:active);win.connect("destroy",Gtk.main_quit)
    def escape(_,event):
        if event.keyval == Gdk.KEY_Escape and not active:
            win.close()
            return True
        return False
    win.connect("key-press-event",escape)
    win.show_all();Gtk.main()

if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="refresh":
        if os.geteuid()==0: raise SystemExit(1)
        raise SystemExit(0 if refresh_manager().startswith(" Gerenciador") else 1)
    gui("remove" if len(sys.argv)==2 and sys.argv[1]=="remove" else "install")
