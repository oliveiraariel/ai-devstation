"""Fixed, unprivileged Microsoft Code adapter. Called by Rust in isolated Python."""
import gzip
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = "https://packages.microsoft.com/repos/code/"
KEY = "BC528686B50D79E339D3721CEB3E94ADBE1229CF"
API = "https://update.code.visualstudio.com/api/update/linux-deb-x64/stable/latest"


class Stop(Exception):
    pass


def require(condition, reason="integrity"):
    if not condition:
        raise Stop(reason)


def run(*args, timeout=30):
    out = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL, timeout=timeout, check=False)
    require(out.returncode == 0, "tool")
    return out.stdout.decode("utf-8")


def download(url, path, limit):
    seconds = 300 if limit > 10000000 else 18
    if not os.access('/usr/bin/curl',os.X_OK):
        # A clean desktop may not have curl yet. Keep the same signed manifest checks.
        import urllib.request
        class Direct(urllib.request.HTTPRedirectHandler):
            def redirect_request(self,*args):
                raise Stop('network')
        require(url.startswith((REPO,'https://packages.microsoft.com/keys/',API)))
        try:
            with urllib.request.build_opener(Direct).open(url,timeout=seconds) as response, path.open("wb") as f:
                require(response.status==200,"network")
                while block:=response.read(min(262144,limit+1-f.tell())):
                    require(f.tell()+len(block)<=limit,"network")
                    f.write(block)
                require(f.tell()>0,"network")
        except OSError:
            raise Stop("network") from None
        return
    try:
        result = run("/usr/bin/curl", "-q", "--fail", "--silent", "--retry", "2", "--retry-max-time", "20", "--proto", "=https",
                     "--connect-timeout", "8", "--max-time", str(seconds),
                     "--max-filesize", str(limit), "--output", path, "--write-out",
                     "%{http_code}", url, timeout=seconds+25)
    except (Stop, subprocess.TimeoutExpired):
        raise Stop("network") from None
    require(result == "200" and 0 < path.stat().st_size <= limit, "network")


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def metadata(work):
    require(os.access('/usr/bin/gpg',os.X_OK),'tool')
    key, release, index, api = [work / x for x in ("key.asc", "InRelease", "Packages.gz", "api")]
    download("https://packages.microsoft.com/keys/microsoft.asc", key, 65536)
    download(REPO+"dists/stable/InRelease", release, 131072)
    gpg = ["/usr/bin/gpg", "--no-options", "--homedir", work, "--batch"]
    run(*gpg, "--output", work/"key.gpg", "--dearmor", key)
    status = run(*gpg, "--no-default-keyring", "--keyring", work/"key.gpg",
                 "--no-auto-key-retrieve", "--status-fd", "1", "--output",
                 work/"verified", "--decrypt", release)
    valid = [s.split() for s in status.splitlines() if s.startswith("[GNUPG:] VALIDSIG ")]
    require(len(valid) == 1 and valid[0][2] == KEY and valid[0][9] in ("8", "9", "10"))
    require(-300 <= time.time()-int(valid[0][4]) <= 30*86400, "stale")
    text = (work/"verified").read_text()
    require("\nSuite: stable\n" in text and text.startswith("Origin: code stable\n"))
    entry = re.findall(r"^ ([a-f0-9]{64}) +([0-9]+) main/binary-amd64/Packages\.gz$", text, re.M)
    require(len(entry) == 1)
    download(REPO+"dists/stable/main/binary-amd64/Packages.gz", index, 4194304)
    require(sha(index) == entry[0][0] and index.stat().st_size == int(entry[0][1]))
    download(API, api, 65536)
    info = json.loads(api.read_bytes())
    require(re.fullmatch(r"\d+\.\d+\.\d+", info["productVersion"]))
    with gzip.open(index, "rt") as f:
        data = f.read(16777216)
    require(len(data) < 16777216)
    for record in data.split("\n\n"):
        row = dict(line.split(": ", 1) for line in record.splitlines() if ": " in line)
        if (row.get("Package"), row.get("Architecture"), row.get("SHA256")) != ("code", "amd64", info["sha256hash"]):
            continue
        require(re.fullmatch(r"[a-f0-9]{64}", row["SHA256"]))
        require(re.fullmatch(re.escape(info["productVersion"])+r"-\d+", row["Version"]))
        require(row["Filename"] == "pool/main/c/code/code_"+row["Version"]+"_amd64.deb")
        require(0 < int(row["Size"]) <= 536870912)
        return dict(version=info["productVersion"], size=int(row["Size"]),
                    digest=row["SHA256"], existing=False), row["Filename"]
    raise Stop("stale")


def locations():
    home = Path.home()
    require(home.is_absolute() and home.is_dir() and re.fullmatch(r"/[a-zA-Z0-9._/-]+", str(home)), "home")
    data = home/".local/share"
    return data/"ai-devstation/vscode", home/".local/bin/code", data/"applications/ai-devstation-code.desktop"


def inspect_local():
    root, link, menu = locations()
    system = Path("/usr/share/code")
    found = {Path(p, "code").resolve() for p in os.get_exec_path()+["/usr/bin", "/snap/bin","/usr/local/bin",str(link.parent)]
             if p and os.path.lexists(Path(p,"code"))}
    if os.path.lexists(root):
        require(not root.is_symlink() and link.is_symlink() and link.resolve()==root/"bin/code" and menu.is_file(), "conflict")
    elif os.path.lexists(system):
        root = system
    else:
        require(not found and not os.path.lexists(menu) and not os.path.lexists(Path.home()/".local/share/flatpak/app/com.visualstudio.code")
                and not Path("/var/lib/flatpak/app/com.visualstudio.code").exists(), "conflict")
        return None
    require(found <= {root/"bin/code"} and (root/"code").is_file(), "conflict")
    version = json.loads((root/"resources/app/package.json").read_bytes())["version"]
    require(re.fullmatch(r"\d+\.\d+\.\d+",version), "conflict")
    return dict(version=version,size=0,digest=sha(root/"code"),existing=True),root


def transfer(n,total):
    print(json.dumps(dict(transfer=True,received=n,total=total)),flush=True)


def install(work, offer, filename):
    root, link, menu = locations()
    require(shutil.disk_usage(work).free > offer["size"]*6, "space")
    deb = work/"code.deb"
    import threading
    stop=threading.Event()
    def sample():
        last=-1
        while not stop.wait(.5):
            try:
                n=deb.stat().st_size
            except OSError:
                continue
            if n!=last:
                transfer(n,offer["size"])
                last=n
    thread=threading.Thread(target=sample,daemon=True)
    thread.start()
    try:
        download(REPO+filename, deb, offer["size"])
    finally:
        stop.set()
        thread.join()
    transfer(offer["size"],offer["size"])
    require(deb.stat().st_size==offer["size"] and sha(deb)==offer["digest"])
    run("/usr/bin/dpkg-deb","--extract",deb,work/"stage",timeout=150)
    src = work/"stage/usr/share/code"
    require(json.loads((src/"resources/app/package.json").read_bytes())["version"] == offer["version"])
    require((src/"bin/code").is_file() and (src/"code").is_file())
    (src/"chrome-sandbox").chmod(0o755)
    require((src/"bin/code").is_file() and os.access(src/"bin/code",os.X_OK),"tool")
    for directory in (root.parent,link.parent,menu.parent):
        directory.mkdir(parents=True,exist_ok=True)
    require(inspect_local() is None, "changed")
    launcher = work/"launcher"
    launcher.write_text("[Desktop Entry]\nType=Application\nName=Visual Studio Code\n"
                        f"Exec={root}/bin/code %F\nIcon={root}/resources/app/resources/linux/code.png\n"
                        "Terminal=false\nCategories=Development;IDE;\n")
    # Claim the directory exclusively. Never replace an existing installation.
    root.mkdir(mode=0o700)
    linked = False
    try:
        for file in src.iterdir():
            file.rename(root/file.name)
        link.symlink_to(root/"bin/code")
        linked = True
        os.link(launcher,menu)
    except OSError:
        if linked and link.is_symlink() and link.readlink()==root/"bin/code":
            link.unlink()
        shutil.rmtree(root)
        raise Stop("publish") from None
    return root


def verify(root, version, work):
    env = os.environ.copy()
    env.pop("VSCODE_IPC_HOOK_CLI",None)
    env.pop("ELECTRON_RUN_AS_NODE",None)
    env.pop("VSCODE_PORTABLE",None)
    env["PATH"]="/usr/bin:/bin"
    binary=root/"bin/code"
    check=subprocess.run([binary,"--version"],env=env,capture_output=True,timeout=15)
    require(check.returncode==0 and check.stdout.splitlines()[:1]==[version.encode()], "version")
    marker=secrets.token_hex(8)
    doc=work/"AI-DevStation.txt"
    doc.write_text("AI DevStation · "+marker+"\nVerificação automática / Automatic check\n")
    initial=doc.read_text()
    # Only this disposable extension sees the disposable document.
    probe=work/"extensions"/"ai-devstation.probe-1.0.0"
    probe.mkdir(parents=True)
    (probe/"package.json").write_text(json.dumps(dict(name="probe",publisher="ai-devstation",
        version="1.0.0",engines={"vscode":"^1.80.0"},main="./index.js",
        activationEvents=["onStartupFinished","onLanguage:plaintext"],
        capabilities={"untrustedWorkspaces":{"supported":True}})))
    (probe/"index.js").write_text("const [file,expected]="+json.dumps([str(doc),initial])+""";
const api=require('vscode');
exports.activate=async function(){
 const d=await api.workspace.openTextDocument(api.Uri.file(file));
 if(d.isDirty || d.getText()!==expected) return;
 const edit=new api.WorkspaceEdit();
 edit.insert(d.uri,d.positionAt(expected.length),'OK');
 if(await api.workspace.applyEdit(edit)) await d.save();
};
""")
    proc=subprocess.Popen([root/"code","--disable-telemetry","--skip-welcome",
                           "--skip-release-notes","--new-window","--user-data-dir",work/"profile",
                           "--extensions-dir",work/"extensions",doc],env=env,stdin=subprocess.DEVNULL,
                          stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(720):
            if doc.is_file() and not doc.is_symlink() and doc.stat().st_size<2048 and doc.read_text().strip()==initial+"OK":
                return
            require(proc.poll() is None, "open")
            time.sleep(.25)
        raise Stop("timeout")
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def main():
    require(os.geteuid()!=0,"root")
    require(sys.version_info >= (3, 11), "tool")
    os.umask(0o077)
    expected=sys.argv[1]
    current=inspect_local()
    with tempfile.TemporaryDirectory(dir=Path.home(),prefix=".ai-devstation-") as tmp:
        work=Path(tmp)
        offer,source=current or metadata(work)
        revision=hashlib.sha256(json.dumps(offer,sort_keys=True).encode()).hexdigest()
        if expected=="preview":
            return dict(offer,revision=revision)
        require(expected==revision,"changed")
        root=source if current else install(work,offer,source)
        print(json.dumps(dict(ready=True,version=offer["version"],existing=offer["existing"])),flush=True)
        verify(root,offer["version"],work)
        return {"verified":True}


if __name__=="__main__" and sys.argv[0]=="-c":
    try:
        print(json.dumps(main()))
    except Stop as err:
        print(json.dumps({"error":str(err)}))
    except Exception:
        print(json.dumps({"error":"unavailable"}))
