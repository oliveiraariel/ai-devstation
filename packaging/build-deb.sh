#!/usr/bin/env bash
# Run from a checkout with npm ci completed in desktop/.
set -euo pipefail
cd "$(dirname "$0")/.."
umask 022
[[ $(dpkg --print-architecture) == amd64 && $(uname -m) == x86_64 ]]
version=$(node -p 'require("./desktop/package.json").version')
[[ $version == 2.21.0-beta.1 ]]
export CARGO_PROFILE_RELEASE_OPT_LEVEL=1 CARGO_PROFILE_RELEASE_STRIP=symbols
export SOURCE_DATE_EPOCH=${SOURCE_DATE_EPOCH:-1797120000}
(cd desktop && npm run build)
cargo build --release --locked --manifest-path desktop/src-tauri/Cargo.toml --features custom-protocol
cargo build --release --locked --bin ai-devstation
[[ $(target/release/ai-devstation --version) == "devstation-beta-2-21 $version" ]]
root=$(mktemp -d)
trap 'rm -rf "$root"' EXIT
package=devstation-beta-2-21
id=io.github.oliveiraariel.devstation.beta221
doc="$root/usr/share/doc/$package"
install -Dm755 target/release/ai-devstation "$root/usr/bin/$package"
install -Dm755 desktop/src-tauri/target/release/ai-devstation-desktop "$root/usr/lib/devstation/beta-2-21/desktop"
install -Dm755 packaging/desktop-launch "$root/usr/bin/$package-desktop"
install -Dm644 desktop/src-tauri/icons/128x128.png "$root/usr/share/icons/hicolor/128x128/apps/$id.png"
# Mintinstall's fallback can resolve the Debian package name as icon/desktop ID.
install -Dm644 desktop/src-tauri/icons/128x128.png "$root/usr/share/icons/hicolor/128x128/apps/$package.png"
install -Dm644 desktop/src-tauri/icons/128x128.png "$root/usr/share/pixmaps/$package.png"
install -Dm644 packaging/ai-devstation.desktop "$root/usr/share/applications/$package.desktop"
install -Dm755 packaging/native-gui.py "$root/usr/lib/devstation/beta-2-21/native-gui.py"
python3 packaging/build-apt.py "$root/usr/lib/devstation/beta-2-21"
install -Dm755 packaging/remove-packages.py "$root/usr/lib/devstation/beta-2-21/remove-packages"
install -Dm644 packaging/apt-session.policy "$root/usr/share/polkit-1/actions/$id.policy"
install -Dm644 packaging/uninstall.desktop "$root/usr/share/applications/$id-uninstall.desktop"
desktop-file-validate "$root/usr/share/applications/$package.desktop" "$root/usr/share/applications/$id-uninstall.desktop"
install -Dm644 packaging/devstation.metainfo.xml "$root/usr/share/metainfo/$id.metainfo.xml"
if [[ ${SKIP_APPSTREAM_VALIDATION:-0} == 1 ]]; then
    echo "WARNING: AppStream validation skipped explicitly" >&2
else
    appstreamcli validate --no-net "$root/usr/share/metainfo/$id.metainfo.xml"
fi
install -Dm644 LICENSE "$doc/copyright"
python3 packaging/notices.py "$doc/third-party.txt.gz"
mkdir "$root/DEBIAN"
(cd "$root" && find usr -type f -print0 | LC_ALL=C sort -z | xargs -0 md5sum > DEBIAN/md5sums)
cat > "$root/DEBIAN/control" <<CONTROL
Package: $package
Version: ${version/-/\~}
Section: devel
Priority: optional
Architecture: amd64
Maintainer: Devstation contributors <oliveiraariel@users.noreply.github.com>
Homepage: https://github.com/oliveiraariel/ai-devstation
Installed-Size: $(du -sk "$root/usr" | cut -f1)
Recommends: libsecret-tools
Depends: libc6 (>= 2.39), libgcc-s1, libgtk-3-0t64, libglib2.0-0t64, libgdk-pixbuf-2.0-0, libcairo2, libdbus-1-3, libwebkit2gtk-4.1-0, libjavascriptcoregtk-4.1-0, libsoup-3.0-0, ca-certificates, curl, python3 (>= 3.11), python3-gi, gir1.2-gtk-3.0, policykit-1, gpg, dpkg, apt, coreutils, xdg-user-dirs, util-linux, bsdutils
Description: Devstation (Beta 2.21)
 Desktop and command-line tools for inventory and planning.
 For disposable test machines only. Review required before applying packages.
CONTROL
mkdir -p target/packages
deb="target/packages/Devstation-Beta-2.21.deb"
dpkg-deb --root-owner-group -Zxz -z6 --build "$root" "$deb"
(cd target/packages && sha256sum "$(basename "$deb")")

# Convenience graphical installer, still installs the same native .deb.
python3 packaging/installer-run.py "$deb" target/packages/Devstation-Beta-2.21.run
python3 packaging/installer-zip.py target/packages/Devstation-Beta-2.21.run target/packages/Devstation-Beta-2.21.zip
(cd target/packages && sha256sum Devstation-Beta-2.21.{deb,run,zip} > Devstation-Beta-2.21.sha256)
