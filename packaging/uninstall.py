"""Remove only the personal distribution, keeping installed tools and their receipts."""
from pathlib import Path
import os, re, sqlite3, subprocess, fcntl

APP='io.github.oliveiraariel.aidevstation'
FILES=('desktop','ai-devstation','icon.png','notices/copyright','notices/third-party.txt.gz','uninstall.py','managed')

def versions(home):
    base=home/'.local/opt/ai-devstation'
    if base.resolve()!=base or not base.is_dir(): return []
    return [p for p in base.iterdir() if re.fullmatch(r'\d+\.\d+\.\d+(?:-[\w.-]+)?',p.name)
            and p.resolve()==p and (p/'managed').is_file() and not (p/'managed').is_symlink()
            and (p/'managed').stat().st_size==0 and (p/'desktop').is_file()]

def remove(home,current,older,history):
    dirs=versions(home)
    menu=home/'.local/share/applications'
    data=home/'.local/share/ai-devstation'
    if current not in dirs or menu.resolve()!=menu or data.resolve()!=data:
        raise ValueError('Instalação pessoal não reconhecida.')
    entry=menu/(APP+'.desktop')
    targets=[current] if not older else dirs
    if entry.is_file() and f'Exec="{current}/desktop"' not in entry.read_text().splitlines():
        raise ValueError('Use o desinstalador da versão ativa.')
    data.mkdir(mode=0o700,parents=True,exist_ok=True)
    with os.fdopen(os.open(data/'batch.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600),'r+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for proc in Path('/proc').glob('[0-9]*/exe'):
            try: exe=proc.readlink()
            except OSError: continue
            if exe.parent in targets: raise ValueError('Feche o DevStation e tente novamente.')
        if history:
            db=data/'operations.sqlite'
            if db.is_file() and db.resolve()==db:
                with sqlite3.connect(db) as conn: conn.execute('DELETE FROM operations')
        try:
            try:
                desk=Path(subprocess.check_output(['/usr/bin/xdg-user-dir','DESKTOP'],text=True).strip()).resolve()
            except (OSError,subprocess.SubprocessError):
                desk=next((home/n for n in ('Área de Trabalho','Área de trabalho','Desktop') if (home/n).is_dir()),home).resolve()
            if desk!=home and desk.is_relative_to(home):
                for name in ['AI DevStation','AI DevStation (pessoal)']:
                    link=desk/(name+'.desktop')
                    if link.is_symlink() and link.readlink()==entry: link.unlink()
        except (OSError,subprocess.SubprocessError): pass
        for suffix,cmd in [('.desktop','desktop'),('-uninstall.desktop','uninstall.py')]:
            p=menu/(APP+suffix)
            if p.is_file() and not p.is_symlink():
                lines=p.read_text().splitlines()
                if 'X-DevStation-Personal=true' in lines and any(str(current/cmd) in l and l.startswith('Exec=') for l in lines):
                    p.unlink()
        for d in targets:
            for name in FILES:
                p=d/name
                if p.resolve()==p and p.is_file(): p.unlink()
            for p in [d/'notices',d,d.parent]:
                try: p.rmdir()
                except OSError: pass

def main():
    import gi
    gi.require_version('Gtk','3.0')
    from gi.repository import Gtk
    dialog=Gtk.MessageDialog(text='Desinstalar o AI DevStation?',message_type=Gtk.MessageType.QUESTION)
    dialog.format_secondary_text('Feche o DevStation antes de confirmar. As ferramentas, os projetos, as preferências e os bancos de dados serão preservados.')
    opts=[Gtk.CheckButton(label=s) for s in ['Remover também versões pessoais anteriores','Apagar histórico de operações']]
    for opt in opts: dialog.get_message_area().add(opt)
    dialog.add_button('Cancelar',Gtk.ResponseType.CANCEL)
    dialog.add_button('Desinstalar',Gtk.ResponseType.OK)
    dialog.set_default_response(Gtk.ResponseType.CANCEL)
    dialog.show_all()
    if dialog.run()!=Gtk.ResponseType.OK: return
    dialog.hide()
    try:
        remove(Path.home(),Path(__file__).resolve().parent,*(o.get_active() for o in opts))
        msg='AI DevStation removido.'
    except Exception as e: msg='Não foi possível concluir a remoção. '+str(e)
    Gtk.MessageDialog(text=msg,buttons=Gtk.ButtonsType.CLOSE).run()

if __name__=='__main__': main()
