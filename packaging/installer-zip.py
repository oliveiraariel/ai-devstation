"""ZIP transport for the single-file native package installer."""
from pathlib import Path
from zipfile import ZipFile, ZIP_STORED
import sys
launcher = Path(sys.argv[1])
with ZipFile(sys.argv[2], "w", ZIP_STORED) as z:
    z.write(launcher, launcher.name)
