import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

spec = importlib.util.spec_from_file_location('native_gui', Path(__file__).resolve().parents[1]/'packaging/native-gui.py')
gui = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gui)

class NativeGui(unittest.TestCase):
    def test_shortcut_only_managed(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            menu = folder/'menu.desktop'
            menu.write_text('entry')
            link = folder/(gui.NAME+'.desktop')
            with patch.object(gui,'MENU',menu):
                self.assertTrue(gui.shortcut(folder, True))
                self.assertEqual(link.readlink(),menu)
                self.assertTrue(gui.shortcut(folder,True))
                menu.unlink()
                self.assertTrue(gui.shortcut(folder,False))
                link.write_text('personal')
                self.assertFalse(gui.shortcut(folder,False))
                with self.assertRaises(ValueError): gui.shortcut(folder,True)
                self.assertEqual(link.read_text(),'personal')
    def test_install_identity_and_no_remove(self):
        with tempfile.TemporaryDirectory() as tmp:
            deb=Path(tmp)/'package.deb'; deb.touch()
            with patch.object(gui.subprocess,'check_output',side_effect=[gui.PACKAGE,gui.VERSION,'amd64']):
                self.assertEqual(gui.package_command('install',deb),[gui.PKEXEC,gui.APT,'-y','--no-remove','install',str(deb)])
            with patch.object(gui.subprocess,'check_output',return_value='other'):
                with self.assertRaises(ValueError): gui.package_command('install',deb)
    def test_remove_refuses_other_packages_and_running_app(self):
        with patch.object(gui,'running',return_value=True):
            with self.assertRaises(ValueError): gui.package_command('remove')
        with patch.object(gui,'running',return_value=False), patch.object(gui.subprocess,'run',return_value=MagicMock(returncode=0,stdout='Remv other [1]\n')):
            with self.assertRaises(ValueError): gui.package_command('remove')
        with patch.object(gui,'running',return_value=False), patch.object(gui.subprocess,'run',return_value=MagicMock(returncode=0,stdout='Remv '+gui.PACKAGE+' [1]\n')):
            self.assertEqual(gui.package_command('remove'),[gui.PKEXEC,gui.APT,'-y','remove',gui.PACKAGE])
