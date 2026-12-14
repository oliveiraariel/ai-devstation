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
NAME = 'Instalar AI DevStation'
VERSION = '0.1.0-alpha.2.2'


def build(deb, target):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        subprocess.run(['dpkg-deb', '-x', deb, work], check=True)
        app = work / 'app'
        app.mkdir()
        shutil.copy(__file__, app / '__main__.py')
        shutil.copy(work / 'usr/lib/ai-devstation/desktop', app / 'desktop')
        shutil.copy(work / 'usr/bin/ai-devstation', app / 'ai-devstation')
        shutil.copy(work / f'usr/share/icons/hicolor/128x128/apps/{ID}.png', app / 'icon.png')
        shutil.copytree(work / 'usr/share/doc/ai-devstation', app / 'notices')
        zipapp.create_archive(app, work / NAME, interpreter='/usr/bin/python3 -I', compressed=True)
        (work / NAME).chmod(0o755)
        with zipfile.ZipFile(target, 'w') as z:
            z.write(work / NAME, NAME)


def install(archive, home):
    if os.geteuid() == 0 or platform.machine() != 'x86_64':
        raise ValueError('Use uma conta comum no Linux x86-64.')
    if any(c in str(home) for c in '\n\r"%`$\\'):
        raise ValueError('Caminho pessoal incompatível.')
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
        with zipfile.ZipFile(archive) as z:
            for name in ['desktop','ai-devstation','icon.png','notices/copyright','notices/third-party.txt.gz']:
                z.extract(name, work)
        for name in ['desktop','ai-devstation']:
            (work / name).chmod(0o755)
        (work / 'managed').touch()
        if not dest.exists():
            work.rename(dest)
        else:
            for item in work.iterdir():
                if item.is_file():
                    item.replace(dest / item.name)
    content = f"""[Desktop Entry]
Type=Application
Name=AI DevStation (pessoal)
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
    linked = False
    try:
        desk = Path(subprocess.check_output(['/usr/bin/xdg-user-dir','DESKTOP'], text=True).strip())
        if desk.is_dir() and desk.resolve() != home.resolve() and desk.resolve().is_relative_to(home.resolve()):
            link = desk / 'AI DevStation (pessoal).desktop'
            if not link.is_symlink() and not link.exists():
                link.symlink_to(menu)
            linked = link.is_symlink() and link.resolve() == menu.resolve()
    except (OSError, subprocess.SubprocessError):
        pass
    return dest / 'desktop', linked


def gui():
    import gi
    gi.require_version('Gtk', '3.0')
    from gi.repository import Gtk
    def prompt(title, message, confirm=False):
        dialog = Gtk.MessageDialog(text=title, buttons=Gtk.ButtonsType.OK_CANCEL if confirm else Gtk.ButtonsType.OK)
        dialog.format_secondary_text(message)
        result = dialog.run()
        dialog.destroy()
        return result == Gtk.ResponseType.OK
    if not prompt('Instalar AI DevStation · Alpha 2.2?', 'Somente para seu usuário. Cria uma cópia em ~/.local/opt, uma entrada no menu e, se disponível, um atalho na área de trabalho. A instalação do sistema permanece separada.', True):
        return
    try:
        import ctypes
        ctypes.CDLL('libwebkit2gtk-4.1.so.0')
        app, linked = install(sys.argv[0], Path.home())
        prompt('Instalação pessoal concluída', 'Abra pelo menu AI DevStation (pessoal).' + (' Atalho criado.' if linked else ' Área de trabalho indisponível ou atalho já ocupado.'))
        subprocess.Popen([app], start_new_session=True)
    except Exception as e:
        prompt('Falha ao instalar ou iniciar', str(e))


if __name__ == '__main__':
    if zipfile.is_zipfile(sys.argv[0]):
        gui()
    else:
        build(*sys.argv[1:])
