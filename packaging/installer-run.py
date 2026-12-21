"""Build a single-file, user-session launcher containing the native Debian package."""
import base64
import hashlib
import io
import os
from pathlib import Path
import sys
import tarfile

ROOT = Path(__file__).resolve().parent.parent

def build(deb: Path, output: Path):
    content = io.BytesIO()
    with tarfile.open(fileobj=content, mode="w") as tar:
        for source, name in [
            (deb, "Devstation-Beta-2.10.deb"),
            (ROOT / "packaging/native-gui.py", "installer.py"),
            (ROOT / "desktop/src-tauri/icons/128x128.png", "devstation-logo.png"),
        ]:
            data = source.read_bytes()
            entry = tarfile.TarInfo(name)
            entry.size, entry.mode = len(data), 0o600
            entry.mtime = int(os.environ.get("SOURCE_DATE_EPOCH", "1797120000"))
            tar.addfile(entry, io.BytesIO(data))
    payload = content.getvalue()
    digest = hashlib.sha256(payload).hexdigest()
    header = """#!/bin/bash
set -euo pipefail
if [[ $EUID == 0 ]]; then echo 'Execute como usuário normal, sem sudo.' >&2; exit 1; fi
if [[ $# -gt 1 || (${1:-} != "" && ${1:-} != --verify) ]]; then echo 'Uso: bash instalador.run [--verify]' >&2; exit 2; fi
verify_mode=${1:-}
fail() {
  echo "$1" >&2
  if [[ $verify_mode != --verify && -n ${DISPLAY:-}${WAYLAND_DISPLAY:-} ]]; then
    /usr/bin/python3 -c 'import sys, gi; gi.require_version("Gtk","3.0"); from gi.repository import Gtk; d=Gtk.MessageDialog(message_type=Gtk.MessageType.ERROR,buttons=Gtk.ButtonsType.OK,text="Não foi possível abrir o instalador"); d.format_secondary_text(sys.argv[1]); d.run(); d.destroy()' "$1" 2>/dev/null || true
  fi
  exit 1
}
umask 077
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
tail -n +PAYLOAD_LINE -- "$0" | base64 -d > "$tmp/payload.tar" || fail "Instalador corrompido. Baixe novamente."
printf '%s  %s\n' 'PAYLOAD_HASH' "$tmp/payload.tar" | sha256sum -c --status || fail "Instalador corrompido. Baixe novamente."
tar --no-same-owner --no-same-permissions -xf "$tmp/payload.tar" -C "$tmp"
rm -- "$tmp/payload.tar"
deb="$tmp/Devstation-Beta-2.10.deb"
[[ $(dpkg-deb -f "$deb" Package) == devstation-beta-2-10 && $(dpkg-deb -f "$deb" Version) == 2.10.0~beta.2 && $(dpkg-deb -f "$deb" Architecture) == amd64 ]] || fail "Pacote incompatível."
if [[ ${1:-} == --verify ]]; then echo 'Devstation Beta 2.10: integridade e identidade verificadas.'; exit 0; fi
/usr/bin/python3 -c 'import gi; gi.require_version("Gtk","3.0"); from gi.repository import Gtk' || { echo 'GTK 3/Python indisponível. Use o pacote .deb alternativo.' >&2; exit 1; }
/usr/bin/python3 "$tmp/installer.py"
exit 0
"""
    header = header.replace("PAYLOAD_LINE", str(header.count("\n")+1)).replace("PAYLOAD_HASH", digest)
    output.write_bytes(header.encode("utf-8") + base64.encodebytes(payload))
    output.chmod(0o755)

if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
