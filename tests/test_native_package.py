"""Guard native package identity and removal boundaries."""
import configparser
import json
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

class NativePackage(unittest.TestCase):
    def test_desktop_and_appstream_agree(self):
        entry = configparser.ConfigParser(interpolation=None)
        entry.read(ROOT / "packaging/ai-devstation.desktop")
        desktop = entry["Desktop Entry"]
        app = ET.parse(ROOT / "packaging/devstation.metainfo.xml").getroot()
        config = json.loads((ROOT / "desktop/src-tauri/tauri.conf.json").read_text())
        # Preserve the Tauri storage identity; native package/catalog identity is versioned.
        self.assertEqual(config["identifier"], "io.github.oliveiraariel.aidevstation")
        self.assertEqual(app.findtext("id"), "io.github.oliveiraariel.devstation.beta212")
        self.assertEqual(app.findtext("launchable"), app.findtext("pkgname") + ".desktop")
        self.assertEqual(app.findtext("name"), desktop["Name"])
        self.assertEqual(app.findtext("icon"), desktop["Icon"])
        self.assertEqual(app.findtext("pkgname"), desktop["Icon"])
        self.assertEqual(desktop["Exec"], desktop["TryExec"])
        self.assertEqual(app.find("releases/release").attrib["version"], config["version"])

    def test_no_personal_installer_or_root_home_hooks(self):
        build = (ROOT / "packaging/build-deb.sh").read_text()
        launch = (ROOT / "packaging/desktop-launch").read_text()
        for forbidden in ("DEBIAN/postinst", "DEBIAN/prerm", "DEBIAN/postrm", "/etc/xdg/autostart", "/home/", "/usr/bin/ai-devstation", "/usr/lib/ai-devstation/"):
            self.assertNotIn(forbidden, build)
        for forbidden in ("ln -s", "xdg-user-dir", "mkdir", "rm -", "--shortcut-only"):
            self.assertNotIn(forbidden, launch)
        self.assertIn("/usr/lib/devstation/beta-2-12/desktop", launch)
        self.assertNotIn("personal_remove", (ROOT / "desktop/src-tauri/src/main.rs").read_text())
