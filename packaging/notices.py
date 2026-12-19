"""Collect attribution files from locked dependencies for the Linux package."""
import gzip
import json
import pathlib
import subprocess
import sys

Path = pathlib.Path
cargo = ["cargo", "metadata", "--locked", "--offline", "--format-version", "1",
         "--manifest-path", "desktop/src-tauri/Cargo.toml", "--features", "custom-protocol",
         "--filter-platform", "x86_64-unknown-linux-gnu"]
packages = json.loads(subprocess.check_output(cargo))["packages"]
records = {}
for p in packages:
    if p["source"]:
        records[p["name"] + " " + p["version"]] = (Path(p["manifest_path"]).parent, p["license"])
for name, p in json.loads(Path("desktop/package-lock.json").read_text())["packages"].items():
    if name and not p.get("dev"):
        records[name.removeprefix("node_modules/") + " " + p["version"]] = (Path("desktop") / name, p.get("license"))
texts = {}
lines = []
records["Oracle HR | oracle-samples/db-sample-schemas/human_resources"] = (Path("desktop/src-tauri/src/hr"), "MIT")
for label, (folder, license_id) in sorted(records.items()):
    refs = []
    for f in sorted(folder.iterdir()):
        if f.is_file() and f.name.upper().startswith(("LICENSE", "LICENCE", "COPYING", "NOTICE", "OFL", "UNLICENSE")):
            body = f.read_text(errors="replace").strip()
            refs.append(str(texts.setdefault(body, len(texts) + 1)))
    lines.append(f"{label} | {license_id} | {', '.join(refs) or 'see upstream'}")
lines.extend(f"\n[{n}]\n{body}" for body, n in texts.items())
Path(sys.argv[1]).write_bytes(gzip.compress("\n".join(lines).encode(), mtime=0))
