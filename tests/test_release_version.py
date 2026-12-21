"""Prevent an experimental release from retaining a previous software version."""
import json
import re
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

class ReleaseVersion(unittest.TestCase):
    def test_release_identity_is_consistent(self):
        def read(path):
            return (ROOT / path).read_text()
        def toml(path):
            return tomllib.loads(read(path))
        version = toml("Cargo.toml")["package"]["version"]
        match = re.fullmatch(r"(\d+)\.(\d+)\.0-beta\.[1-9]\d*", version)
        self.assertIsNotNone(match)
        label = f"Beta {match[1]}.{match[2]}"
        self.assertEqual(toml("desktop/src-tauri/Cargo.toml")["package"]["version"], version)
        for path in ("Cargo.lock", "desktop/src-tauri/Cargo.lock"):
            for pkg in toml(path)["package"]:
                if pkg["name"] in ("ai-devstation", "ai-devstation-desktop"):
                    self.assertEqual(pkg["version"], version, path)
        for path in ("desktop/package.json", "desktop/package-lock.json", "desktop/src-tauri/tauri.conf.json"):
            self.assertEqual(json.loads(read(path))["version"], version, path)
        self.assertEqual(json.loads(read("desktop/package-lock.json"))["packages"][""]["version"], version)
        display = f"Devstation ({label})"
        slug = f"devstation-beta-{match[1]}-{match[2]}"
        config = json.loads(read("desktop/src-tauri/tauri.conf.json"))
        self.assertEqual(config["productName"], display)
        self.assertEqual(config["app"]["windows"][0]["title"], display)
        self.assertIn(f"Name={display}", read("packaging/ai-devstation.desktop"))
        self.assertIn(f"Exec=/usr/bin/{slug}-desktop", read("packaging/ai-devstation.desktop"))
        self.assertIn(f"Description: {display}", read("packaging/build-deb.sh"))
        self.assertIn(f"package={slug}", read("packaging/build-deb.sh"))
        self.assertIn(f"<name>{display}</name>", read("packaging/devstation.metainfo.xml"))
        self.assertIn(f"<pkgname>{slug}</pkgname>", read("packaging/devstation.metainfo.xml"))
        self.assertFalse((ROOT / "packaging/personal.py").exists())
        for path in ("packaging/postinst", "packaging/shortcut.desktop"):
            self.assertFalse((ROOT / path).exists())
        self.assertIn(f"$version == {version}", read("packaging/build-deb.sh"))
        self.assertIn(f'"{label}"', read("desktop/src/main.tsx"))
        for path in ("README.md", "STATUS.md"):
            self.assertIn(label, read(path).splitlines()[1])
        entry = f"docs/engineering/beta-{match[1]}-{match[2]}.md"
        self.assertTrue((ROOT / entry).is_file())
        self.assertIn(entry, read("CHANGELOG.md"))
