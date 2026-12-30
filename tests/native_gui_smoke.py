"""Run actual GTK widgets on a test display; simulate APT and never touch packages."""
import importlib.util
from pathlib import Path
from unittest.mock import patch
import sys
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib, Gdk

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("gui", ROOT / "packaging/native-gui.py")
gui = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gui)

def children(widget):
    yield widget
    if isinstance(widget, Gtk.Container):
        for child in widget.get_children():
            yield from children(child)

def scenario(ok, screenshot_dir=None, code=1):
    phase = "initial"
    errors = []
    ticks = 0
    def tick():
        nonlocal phase, ticks
        ticks += 1
        windows = [w for w in Gtk.Window.list_toplevels() if w.get_visible()]
        try:
            assert len(windows) == 1
            win = windows[0]
            buttons = {w.get_label(): w for w in children(win) if isinstance(w, Gtk.Button) and w.get_visible()}
            if phase == "initial":
                if ticks < 3: return True
                assert "Autorizar e instalar" in buttons and "Cancelar" in buttons
                assert "Abrir Devstation" not in buttons
                assert any("janela do Linux" in w.get_text() for w in children(win) if isinstance(w, Gtk.Label))
                if screenshot_dir:
                    w, h = win.get_size()
                    Gdk.pixbuf_get_from_window(win.get_window(), 0, 0, w, h).savev(str(screenshot_dir/"inicio.png"), "png", [], [])
                buttons["Autorizar e instalar"].clicked()
                phase = "working"
            elif phase == "working":
                label = "OK" if ok else "Fechar"
                if label not in buttons:
                    assert not buttons["Cancelar"].get_sensitive()
                    if ticks < 100: return True
                    raise AssertionError("operation did not finish")
                assert ("Abrir Devstation" in buttons) == ok
                assert buttons[label].get_sensitive()
                if ok:
                    assert "Autorizar e instalar" not in buttons
                    assert buttons["Abrir Devstation"].get_sensitive()
                    if screenshot_dir:
                        w, h = win.get_size()
                        Gdk.pixbuf_get_from_window(win.get_window(), 0, 0, w, h).savev(str(screenshot_dir/"fim.png"), "png", [], [])
                else:
                    assert buttons["Autorizar e instalar"].get_sensitive()
                    if code in (126,127):
                        expected = "Autorização cancelada" if code == 126 else "não conseguiu autorizar"
                        assert any(expected in w.get_text() for w in children(win) if isinstance(w, Gtk.Label))
                phase = "done"
                buttons[label].clicked()
                return False
            return True
        except Exception as error:
            errors.append(str(error) or "unexpected GTK state")
            for w in windows: w.destroy()
            return False
    with patch.object(gui, "logo_path", return_value=ROOT / "desktop/src-tauri/icons/128x128.png"), \
         patch.object(gui, "legacy_installed", return_value=[]), \
         patch.object(gui, "package_command", return_value=["/bin/sh", "-c", "sleep .3; exit "+("0" if ok else str(code))]), \
         patch.object(gui, "installed", return_value=ok), \
         patch.object(gui, "desktop", return_value=Path("/nonexistent")), \
         patch.object(gui, "shortcut", return_value=True), \
         patch.object(gui, "refresh_manager", return_value=""):
        GLib.timeout_add(150, tick)
        gui.gui("install")
    assert not errors, errors
    assert phase == "done"
    assert not any(w.get_visible() for w in Gtk.Window.list_toplevels())
    print("GTK success + OK closes" if ok else "GTK failure + retry/close, no false success")

if __name__ == "__main__":
    assert Gtk.init_check()[0], "requires test display"
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    scenario(True, folder)
    scenario(False)
    scenario(False, code=126)
    scenario(False, code=127)
