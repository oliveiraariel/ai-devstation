"""Graphical launcher alongside the actual Debian package; no personal installs."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import sys, tempfile
deb=Path(sys.argv[1])
with tempfile.TemporaryDirectory() as tmp:
    launcher=Path(tmp)/"Instalar Devstation Beta 1.10"
    launcher.write_bytes(Path(__file__).with_name("native-gui.py").read_bytes())
    launcher.chmod(0o755)
    with ZipFile(sys.argv[2],"w",ZIP_DEFLATED) as z:
        z.write(deb,deb.name)
        z.write(launcher,launcher.name)
