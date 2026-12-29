#!/usr/bin/env bash
# Verify the compiled package against an isolated dpkg database, never the host.
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $EUID != 0 ]]
deb="$(realpath "${1:-target/packages/Devstation-Beta-2.18.deb}")"
package=devstation-beta-2-18
version=2.18.0~beta.1
id=io.github.oliveiraariel.devstation.beta218
root=$(mktemp -d)
trap 'rm -rf "$root"' EXIT
db=$root/var/lib/dpkg
mkdir -p "$db"/{updates,info,triggers} "$root/var/log" "$root/home/test"
export HOME="$root/home/test"
mkdir -p "$HOME/.local/share/ai-devstation" "$HOME/.local/opt/ai-devstation/1.7.0-beta.1"
echo keep > "$HOME/.local/share/ai-devstation/operations.sqlite"
echo keep > "$HOME/.local/opt/ai-devstation/1.7.0-beta.1/managed"
echo keep > "$HOME/project"
touch "$db/status"
dpkg-deb -e "$deb" "$root/control"
[[ $(ls -A "$root/control") == $'control\nmd5sums' ]]
[[ $(dpkg-deb -f "$deb" Package) == "$package" ]]
[[ $(dpkg-deb -f "$deb" Version) == "$version" ]]
[[ $(dpkg-deb -f "$deb" Description | head -1) == 'Devstation (Beta 2.18)' ]]
# Represent the Alpha's actual package name and paths with an inert test fixture.
mkdir -p "$root/legacy/DEBIAN" "$root/legacy/usr/bin" "$root/legacy/usr/share/applications"
cat > "$root/legacy/DEBIAN/control" <<CONTROL
Package: ai-devstation
Version: 0.1.0~alpha.1
Architecture: amd64
Maintainer: Test fixture <test@example.invalid>
Description: Inert Alpha registration fixture
CONTROL
echo legacy > "$root/legacy/usr/bin/ai-devstation"
echo legacy > "$root/legacy/usr/share/applications/io.github.oliveiraariel.aidevstation.desktop"
dpkg-deb --build "$root/legacy" "$root/legacy.deb"
# Repack the test copy as the current uid, after verifying the original contents.
dpkg-deb -R "$deb" "$root/copy"
(cd "$root/copy" && md5sum -c "$root/control/md5sums")
dpkg-deb -Znone --build "$root/copy" "$root/test.deb"
pkg=(dpkg --log="$root/var/log/dpkg.log" --root="$root" --force-script-chrootless --force-not-root --force-depends --no-triggers --path-include=/usr/share/doc/*)
status() { dpkg-query --admindir="$db" -W -f='${Status}' "$1"; }
"${pkg[@]}" --install "$root/legacy.deb"
for mode in install reinstall; do
    "${pkg[@]}" --install "$root/test.deb"
    [[ $(status "$package") == "install ok installed" ]]
    [[ $(status ai-devstation) == "install ok installed" ]]
    (cd "$root" && md5sum -c control/md5sums)
    test -s "$root/usr/share/polkit-1/actions/$id.policy"
    desktop-file-validate "$root/usr/share/applications/$package.desktop"
    [[ -s "$root/usr/share/pixmaps/$package.png" && -s "$root/usr/share/icons/hicolor/128x128/apps/$package.png" ]]
    if [[ ${SKIP_APPSTREAM_VALIDATION:-0} == 1 ]]; then
    echo "WARNING: AppStream validation skipped explicitly" >&2
else
    appstreamcli validate --no-net "$root/usr/share/metainfo/$id.metainfo.xml"
fi
    [[ $("$root/usr/bin/$package" --version) == 'devstation-beta-2-18 2.18.0-beta.1' ]]
    "$root/usr/bin/$package" roadmap --item code >/dev/null
    [[ ! -e "$root/etc/xdg/autostart/$id.desktop" ]]
    echo "$mode OK"
done
"${pkg[@]}" --remove "$package"
[[ $(status ai-devstation) == "install ok installed" ]]
[[ $(cat "$root/usr/bin/ai-devstation") == legacy ]]
[[ $(cat "$root/usr/share/applications/io.github.oliveiraariel.aidevstation.desktop") == legacy ]]
while read -r _ path; do [[ ! -e "$root/$path" ]]; done < "$root/control/md5sums"
[[ $(cat "$HOME/.local/share/ai-devstation/operations.sqlite") == keep ]]
[[ $(cat "$HOME/.local/opt/ai-devstation/1.7.0-beta.1/managed") == keep ]]
[[ $(cat "$HOME/project") == keep ]]
# Reinstall and purge, preserving the legacy package and HOME.
"${pkg[@]}" --install "$root/test.deb"
"${pkg[@]}" --purge "$package"
[[ $(status ai-devstation) == "install ok installed" ]]
while read -r _ path; do [[ ! -e "$root/$path" ]]; done < "$root/control/md5sums"
[[ $(cat "$HOME/.local/share/ai-devstation/operations.sqlite") == keep ]]
echo "remove, reinstall and purge OK; legacy package and user files preserved"
