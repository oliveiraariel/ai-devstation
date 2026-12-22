"""Single-file distribution retaining POSIX execute permissions after extraction."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import stat
import sys

def build(launcher: Path, output: Path):
    name = "Instalar Devstation Beta 2.12"
    info = ZipInfo(name)
    info.create_system = 3  # Unix; used by Mint's archive manager.
    info.external_attr = (stat.S_IFREG | 0o755) << 16
    info.compress_type = ZIP_DEFLATED
    with ZipFile(output, "w", ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr(info, launcher.read_bytes())

if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
