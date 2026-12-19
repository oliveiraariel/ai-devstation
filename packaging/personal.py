"""Graphical user-only installer. Build with python3 packaging/personal.py PACKAGE.deb TARGET.zip."""
import os
import sys
import shutil
import platform
import tempfile
import subprocess
import zipfile
import zipapp
from pathlib import Path

ID = 'io.github.oliveiraariel.aidevstation'
VERSION = '1.6.0-beta.1'
RELEASE = 'Beta 1.6'
NAME = f'Instalar AI DevStation {RELEASE}'


def build(deb, target):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        subprocess.run(['dpkg-deb', '-x', deb, work], check=True)
        app = work / 'app'
        app.mkdir()
        shutil.copy(Path(__file__).with_name('uninstall.py'),app/'uninstall.py')
        shutil.copy(__file__, app / '__main__.py')
        shutil.copy(work / 'usr/lib/ai-devstation/desktop', app / 'desktop')
        shutil.copy(work / 'usr/bin/ai-devstation', app / 'ai-devstation')
        shutil.copy(work / f'usr/share/icons/hicolor/128x128/apps/{ID}.png', app / 'icon.png')
        shutil.copytree(work / 'usr/share/doc/ai-devstation', app / 'notices')
        import hashlib, json
        (app / "checks.json").write_text(json.dumps({str(p.relative_to(app)):hashlib.sha256(p.read_bytes()).hexdigest() for p in app.rglob("*") if p.is_file()}))
        zipapp.create_archive(app, work / NAME, interpreter='/usr/bin/python3 -I', compressed=True)
        (work / NAME).chmod(0o755)
        with zipfile.ZipFile(target, 'w') as z:
            z.write(work / NAME, NAME)


def install(archive, home, progress=lambda *args: None):
    if os.geteuid() == 0 or platform.machine() != 'x86_64':
        raise ValueError('Use uma conta comum no Linux x86-64.')
    if any(c in str(home) for c in '\n\r"%`$\\'):
        raise ValueError('Caminho pessoal incompatível.')
    progress(0.2, "Verificando arquivos e permissões")
    dest = home / '.local/opt/ai-devstation' / VERSION
    menu = home / '.local/share/applications' / (ID + '.desktop')
    marker = 'X-DevStation-Personal=true'
    if menu.is_symlink() or (menu.exists() and marker not in menu.read_text().splitlines()):
        raise ValueError('Já existe um atalho pessoal com o mesmo nome.')
    dest.parent.mkdir(parents=True, exist_ok=True)
    menu.parent.mkdir(parents=True, exist_ok=True)
    if dest.is_symlink() or (dest.exists() and not (dest / 'managed').is_file()):
        raise ValueError('Pasta de destino ocupada.')
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        work = Path(tmp)
        import json, hashlib
        with zipfile.ZipFile(archive) as z:
            checks=json.loads(z.read("checks.json"))
            for name in ['uninstall.py','desktop','ai-devstation','icon.png','notices/copyright','notices/third-party.txt.gz']:
                z.extract(name, work)
                if hashlib.sha256((work / name).read_bytes()).hexdigest() != checks[name]:
                    raise ValueError("Falha de integridade. Baixe o instalador novamente.")
        progress(0.55, "Preparando o aplicativo")
        for name in ['desktop','ai-devstation']:
            (work / name).chmod(0o755)
        check = subprocess.run([work / "ai-devstation","--version"], capture_output=True,timeout=10)
        if check.returncode or check.stdout.decode().strip() != "ai-devstation "+VERSION:
            raise ValueError("O aplicativo não passou na verificação de versão.")
        progress(0.75,"Registrando o aplicativo e os atalhos")
        (work / 'managed').touch()
        if not dest.exists():
            work.rename(dest)
        else:
            for item in work.iterdir():
                if item.is_file():
                    item.replace(dest / item.name)
    content = f"""[Desktop Entry]
Type=Application
Name=AI DevStation
Exec="{dest}/desktop"
Icon={dest}/icon.png
Terminal=false
Categories=Development;
{marker}
"""
    with tempfile.NamedTemporaryFile(mode='w', dir=menu.parent, delete=False) as f:
        f.write(content)
    Path(f.name).chmod(0o755)
    Path(f.name).replace(menu)
    remover=menu.with_name(ID+'-uninstall.desktop')
    if not os.path.lexists(remover) or (not remover.is_symlink() and remover.is_file() and marker in remover.read_text().splitlines()):
        with tempfile.NamedTemporaryFile(mode='w',dir=menu.parent,delete=False) as out:
            out.write(content.replace('Name=AI DevStation','Name=Desinstalar AI DevStation').replace(f'Exec="{dest}/desktop"',f'Exec=/usr/bin/python3 -I "{dest}/uninstall.py"'))
        Path(out.name).replace(remover)
    linked = False
    try:
        try:
            desk = Path(subprocess.check_output(['/usr/bin/xdg-user-dir','DESKTOP'], text=True).strip())
        except (OSError,subprocess.SubprocessError):
            desk=next((home/n for n in ('Área de Trabalho','Área de trabalho','Desktop') if (home/n).is_dir()),home).resolve()
        if desk.is_dir() and desk.resolve() != home.resolve() and desk.resolve().is_relative_to(home.resolve()):
            old = desk / "AI DevStation (pessoal).desktop"
            link = desk / "AI DevStation.desktop"
            if link.exists() and link.resolve() != menu.resolve():
                link = old
            if not link.is_symlink() and not link.exists():
                link.symlink_to(menu)
            linked = link.is_symlink() and link.resolve() == menu.resolve()
            if linked and old != link and old.is_symlink() and old.resolve() == menu.resolve():
                old.unlink()
    except (OSError, subprocess.SubprocessError):
        pass
    return dest / "desktop", linked


def gui():
    import ctypes
    import threading
    import gi
    gi.require_version('Gtk', '3.0')
    from gi.repository import Gtk, Gdk, GdkPixbuf, GLib
    window = Gtk.Window(title=NAME)
    window.set_position(Gtk.WindowPosition.CENTER)
    window.set_resizable(False)
    css = Gtk.CssProvider()
    css.load_from_data(b"""
    window {background:#10151d;color:#f5f8fc;}
    #hero {background:#17222c;border-bottom:1px solid #2c404a;padding:24px;}
    #body {padding:22px 26px;}
    #title {font: bold 24px Sans;}
    #version {font:bold 11px Monospace;color:#68e5c0;letter-spacing:1px;}
    #heading {font:bold 17px Sans;}
    #copy {font:14px Sans;color:#c1ccd8;}
    button {background:#202c38;border:1px solid #364556;border-radius:5px;color:white;box-shadow:none;text-shadow:none;padding:8px 18px;}
    button:hover {background:#344556;}
    button#go {background:#65e4bd;color:#0b2321;border-color:#65e4bd;font-weight:bold;}
    button#go:hover {background:#8af2d1;}
    progressbar trough {background:#304150;border:0;min-height:6px;}
    progressbar progress {background:#65e4bd;min-height:6px;border:0;}
    """)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, 800)
    def box(parent, vertical=True, gap=10, name=None):
        b=Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL,spacing=gap)
        if name:b.set_name(name)
        if parent:parent.pack_start(b,False,False,0)
        return b
    def label(parent,text,name):
        l=Gtk.Label(label=text,xalign=0)
        l.set_name(name)
        l.set_line_wrap(name != "version")
        l.set_max_width_chars(52)
        parent.pack_start(l,False,False,0)
        return l
    root=box(None,gap=0)
    window.add(root)
    hero=box(root,False,18,"hero")
    loader=GdkPixbuf.PixbufLoader.new_with_type("png")
    with zipfile.ZipFile(sys.argv[0]) as z:
        loader.write(z.read("icon.png"))
    loader.close()
    image=loader.get_pixbuf()
    window.set_icon(image)
    hero.pack_start(Gtk.Image.new_from_pixbuf(image.scale_simple(68,68,GdkPixbuf.InterpType.BILINEAR)),False,False,0)
    brand=box(hero,gap=4)
    brand.set_valign(Gtk.Align.CENTER)
    label(brand,"AI DevStation","title")
    label(brand,f"LINUX · {RELEASE.upper()} · x64","version")
    body=box(root,gap=14,name="body")
    heading=label(body,"Autorizar a instalação?","heading")
    copy=label(body,f"O AI DevStation {RELEASE} será instalado apenas para você. Seus projetos e perfis serão preservados.","copy")
    detail=label(body,"Destino  ·  ~/.local/opt/ai-devstation","copy")
    bar=Gtk.ProgressBar()
    body.pack_start(bar,False,False,0)
    buttons=box(body,False,10)
    cancel=Gtk.Button(label="Cancelar")
    go=Gtk.Button(label="Autorizar e instalar")
    if set(Path('/proc/cmdline').read_text().split()) & {'boot=casper','boot=live'}:
        heading.set_text("Você está em uma sessão Live")
        copy.set_text("As instalações podem desaparecer ao reiniciar. Para manter as ferramentas, inicie o Linux pelo disco instalado.")
        go.set_label("Instalar nesta sessão")
    go.set_name("go")
    buttons.pack_end(go,False,False,0)
    buttons.pack_end(cancel,False,False,0)
    installed=None
    def progress(n,msg):
        bar.set_fraction(n)
        detail.set_text(msg)
    def finished(result,error):
        nonlocal installed
        installed=result
        go.set_sensitive(True)
        cancel.set_sensitive(True)
        cancel.set_label("Fechar")
        if error:
            heading.set_text("Não foi possível concluir")
            copy.set_text(error)
            detail.set_text("Confira as bibliotecas do Linux e as permissões da pasta pessoal.")
            go.set_label("Tentar novamente")
        else:
            heading.set_text("AI DevStation instalado")
            copy.set_text("Abra o aplicativo pelo menu ou pelo botão abaixo.")
            progress(1,"Atalho na área de trabalho disponível." if result[1] else "Área de trabalho indisponível ou atalho ocupado.")
            go.set_label("Abrir AI DevStation")
    def worker():
        try:
            ctypes.CDLL("libwebkit2gtk-4.1.so.0")
            result=install(sys.argv[0],Path.home(),lambda n,msg:GLib.idle_add(progress,n,msg))
            GLib.idle_add(finished,result,None)
        except Exception as e:
            GLib.idle_add(finished,None,str(e))
    def start(_):
        if installed:
            try:
                subprocess.Popen([installed[0]],start_new_session=True)
                window.destroy()
            except OSError as error:
                copy.set_text(str(error))
            return
        bar.show()
        go.set_sensitive(False)
        cancel.set_sensitive(False)
        heading.set_text("Instalando AI DevStation")
        threading.Thread(target=worker).start()
    go.connect("clicked",start)
    cancel.connect("clicked",lambda _:window.destroy())
    window.connect("delete-event",lambda *_:not cancel.get_sensitive())
    window.connect("destroy",Gtk.main_quit)
    window.show_all()
    bar.hide()
    cancel.grab_focus()
    Gtk.main()


if __name__ == '__main__':
    if zipfile.is_zipfile(sys.argv[0]):
        gui()
    else:
        build(*sys.argv[1:])
