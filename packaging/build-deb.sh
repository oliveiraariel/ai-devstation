#!/usr/bin/env bash
# Run from a checkout with npm ci completed in desktop/.
set -euo pipefail
cd "$(dirname "$0")/.."
umask 022
[[ $(dpkg --print-architecture) == amd64 && $(uname -m) == x86_64 ]]
version=$(node -p 'require("./desktop/package.json").version')
[[ $version == 0.1.0-alpha.2.1 ]]
export CARGO_PROFILE_RELEASE_OPT_LEVEL=1 CARGO_PROFILE_RELEASE_STRIP=symbols
export SOURCE_DATE_EPOCH=${SOURCE_DATE_EPOCH:-1797120000}
(cd desktop && npm run build)
cargo build --release --locked --manifest-path desktop/src-tauri/Cargo.toml --features custom-protocol
cargo build --release --locked --bin ai-devstation
[[ $(target/release/ai-devstation --version) == "ai-devstation $version" ]]
root=$(mktemp -d)
trap 'rm -rf "$root"' EXIT
id=io.github.oliveiraariel.aidevstation
doc="$root/usr/share/doc/ai-devstation"
install -Dm755 target/release/ai-devstation "$root/usr/bin/ai-devstation"
install -Dm755 desktop/src-tauri/target/release/ai-devstation-desktop "$root/usr/lib/ai-devstation/desktop"
install -Dm755 packaging/desktop-launch "$root/usr/bin/ai-devstation-desktop"
install -Dm644 packaging/shortcut.desktop "$root/etc/xdg/autostart/$id.desktop"
install -Dm644 desktop/src-tauri/icons/128x128.png "$root/usr/share/icons/hicolor/128x128/apps/$id.png"
install -Dm755 packaging/ai-devstation.desktop "$root/usr/share/applications/$id.desktop"
desktop-file-validate "$root/usr/share/applications/$id.desktop"
install -Dm644 LICENSE "$doc/copyright"
python3 packaging/notices.py "$doc/third-party.txt.gz"
mkdir "$root/DEBIAN"
install -m755 packaging/postinst "$root/DEBIAN/postinst"
(cd "$root" && find usr -type f -print0 | LC_ALL=C sort -z | xargs -0 md5sum > DEBIAN/md5sums)
cat > "$root/DEBIAN/control" <<CONTROL
Package: ai-devstation
Version: ${version/-/\~}
Section: devel
Priority: optional
Architecture: amd64
Maintainer: AI DevStation contributors <oliveiraariel@users.noreply.github.com>
Homepage: https://github.com/oliveiraariel/ai-devstation
Installed-Size: $(du -sk "$root/usr" | cut -f1)
Depends: libc6 (>= 2.39), libgcc-s1, libgtk-3-0t64, libglib2.0-0t64, libgdk-pixbuf-2.0-0, libcairo2, libdbus-1-3, libwebkit2gtk-4.1-0, libjavascriptcoregtk-4.1-0, libsoup-3.0-0, ca-certificates, curl, python3 (>= 3.11), gpg, dpkg, apt, coreutils, xdg-user-dirs, util-linux, bsdutils
Description: Development environment planner (experimental Alpha 2.1)
 Desktop and command-line tools for inventory and planning.
 For disposable test machines only. Experimental per-user VS Code support.
CONTROL
mkdir -p target/packages
deb="target/packages/ai-devstation_${version}_amd64.deb"
dpkg-deb --root-owner-group -Zxz -z6 --build "$root" "$deb"
(cd target/packages && sha256sum "$(basename "$deb")")
