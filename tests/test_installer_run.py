"""Exercise the self-contained launcher without authorization or machine writes."""
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("installer_run", ROOT / "packaging/installer-run.py")
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


@unittest.skipIf(os.geteuid() == 0 or not shutil.which("dpkg-deb"), "requires non-root Debian tools")
class StandaloneInstaller(unittest.TestCase):
    def test_identity_and_corruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            metadata = folder / "fixture/DEBIAN"
            metadata.mkdir(parents=True)
            control = metadata / "control"
            control.write_text("Package: devstation-beta-2-1\nVersion: 2.1.0~beta.1\nArchitecture: amd64\nMaintainer: Test <test@example.invalid>\nDescription: inert test fixture\n")
            deb = folder / "fixture.deb"
            subprocess.run(["dpkg-deb", "--build", str(metadata.parent), str(deb)], check=True, capture_output=True)
            launcher = folder / "Installer with spaces.run"
            installer.build(deb, launcher)
            self.assertTrue(os.access(launcher, os.X_OK))
            result = subprocess.run(["bash", str(launcher), "--verify"], capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(b"integridade", result.stdout)
            self.assertNotEqual(subprocess.run(["bash", str(launcher), "--unknown"], capture_output=True).returncode, 0)
            with launcher.open("ab") as f:
                f.write(b"corrupt")
            result = subprocess.run(["bash", str(launcher), "--verify"], capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b"corrompido", result.stderr)
            control.write_text(control.read_text().replace("2.1.0~beta.1", "1.0"))
            subprocess.run(["dpkg-deb", "--build", str(metadata.parent), str(deb)], check=True, capture_output=True)
            installer.build(deb, launcher)
            self.assertNotEqual(subprocess.run(["bash", str(launcher), "--verify"], capture_output=True).returncode, 0)
