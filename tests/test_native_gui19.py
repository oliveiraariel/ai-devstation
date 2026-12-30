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
            menu.write_text('[Desktop Entry]\nIcon='+gui.PACKAGE)
            link = folder/(gui.NAME+'.desktop')
            with patch.object(gui,'MENU',menu):
                self.assertTrue(gui.shortcut(folder, True))
                self.assertFalse(link.is_symlink())
                self.assertEqual(link.stat().st_mode & 0o777, 0o755)
                self.assertIn("Icon=/usr/share/pixmaps/"+gui.PACKAGE+".png",link.read_text())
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
            self.assertEqual(gui.package_command('remove'),[gui.PKEXEC,'/usr/lib/devstation/beta-2-22/remove-packages','pt-uninstall'])

    def test_legacy_removal_requires_exact_known_set(self):
        with patch.object(gui,'legacy_installed',return_value=['ai-devstation','devstation-beta-1-8']), patch.object(gui.subprocess,'run',return_value=MagicMock(returncode=0,stdout='Remv ai-devstation [0.1]\n')):
            self.assertEqual(gui.legacy_remove_command(['ai-devstation']),[gui.PKEXEC,gui.APT,'-y','remove','ai-devstation'])
            with self.assertRaises(ValueError): gui.legacy_remove_command(['git'])
            with self.assertRaises(ValueError): gui.legacy_remove_command(['ai-devstation','devstation-beta-1-8'])
        with patch.object(gui,'legacy_installed',return_value=['ai-devstation']), patch.object(gui.subprocess,'run',return_value=MagicMock(returncode=0,stdout='Remv ai-devstation [0.1]\nRemv git [1]\n')):
            with self.assertRaises(ValueError): gui.legacy_remove_command(['ai-devstation'])

    def test_legacy_detection_checks_alpha_version(self):
        def query(command, **kwargs):
            installed={"ai-devstation":"9.0", "devstation-beta-1-8":"1.8.0~beta.1",
                       "devstation-beta-2-12":"2.12.0~beta.1"}
            return MagicMock(returncode=int(command[-1] not in installed),
                             stdout="install ok installed|"+installed.get(command[-1],""))
        with patch.object(gui.subprocess,'run',side_effect=query):
            self.assertEqual(gui.legacy_installed(),['devstation-beta-1-8','devstation-beta-2-12'])
        self.assertNotIn(gui.PACKAGE,gui.LEGACY)

    def test_previous_shortcuts_only_for_selected_managed_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            for n in range(9,13):
                package=f'devstation-beta-2-{n}'
                path=folder/f'Devstation (Beta 2.{n}).desktop'
                path.write_text('X-Devstation-Shortcut=personal')
                gui.remove_legacy_shortcut(folder,package)
                self.assertTrue(path.is_file())
                path.write_text('X-Devstation-Shortcut='+package+'\n')
                gui.remove_legacy_shortcut(folder,package)
                self.assertFalse(path.exists())
                path.symlink_to('/usr/share/applications/'+package+'.desktop')
                gui.remove_legacy_shortcut(folder,package)
                self.assertFalse(path.is_symlink())
