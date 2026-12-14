#!/usr/bin/env bash
# Test only our locally built package as an unprivileged user. Never touch host dpkg state.
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $EUID != 0 ]]
deb=target/packages/ai-devstation_0.1.0-alpha.2.2_amd64.deb
root=$(mktemp -d)
trap 'rm -rf "$root"' EXIT
db=$root/var/lib/dpkg
mkdir -p "$db"/{updates,info,triggers} "$root/var/log" "$root/home/test"
export HOME="$root/home/test"
touch "$HOME/keep" "$db/status"
dpkg-deb -e "$deb" "$root/control"
[[ $(ls -A "$root/control") == $'control\nmd5sums\npostinst' ]]
[[ $(dpkg-deb -f "$deb" Version) == 0.1.0~alpha.2.2 ]]
dpkg --compare-versions "$(dpkg-deb -f "$deb" Version)" lt 0.1.0
# The isolated database has no dependency records. Check dependency resolution separately via APT.
# Some containers cannot assign root ownership even under --force-not-root.
# Repack only the test copy with the current uid and validate against the original hashes.
if [[ ${TEST_USER_OWNED:-0} == 1 ]]; then
    dpkg-deb -R "$deb" "$root/copy"
    (cd "$root/copy" && md5sum -c "$root/control/md5sums")
    deb="$root/test.deb"
    dpkg-deb -Znone --build "$root/copy" "$deb"
fi
pkg=(dpkg --log="$root/var/log/dpkg.log" "--path-include=/usr/share/doc/*" --root="$root" --force-script-chrootless --force-not-root --force-depends --no-triggers)
for mode in install reinstall; do
    "${pkg[@]}" --install "$deb"
    [[ $(dpkg-query --admindir="$db" -W -f='${Status}' ai-devstation) == "install ok installed" ]]
    (cd "$root" && md5sum -c control/md5sums)
    desktop-file-validate "$root"/usr/share/applications/*.desktop
    [[ $("$root/usr/bin/ai-devstation" --version) == 'ai-devstation 0.1.0-alpha.2.2' ]]
    "$root/usr/bin/ai-devstation" roadmap --item code >/dev/null
    echo "$mode OK"
done
"${pkg[@]}" --remove ai-devstation
[[ -f "$HOME/keep" && -z $(find "$root/usr" -type f 2>/dev/null || true) ]]
echo "remove OK"
