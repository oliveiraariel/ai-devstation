//! Fixed local endpoints and trusted system binaries. Never relay provider output.
use super::{Gateway, Probes};
use crate::executor::verify::git_commit;
use serde_json::Value;
use std::{
    fs::{self, DirBuilder},
    os::unix::fs::DirBuilderExt,
    process::{Command, Stdio},
    sync::atomic::{AtomicUsize, Ordering},
};
pub struct Local;
fn command(bin: &str) -> Command {
    let mut c = Command::new("/usr/bin/timeout");
    c.args(["-k", "1", "10", bin])
        .env_clear()
        .env("PATH", "/usr/bin:/bin")
        .current_dir("/")
        .stdin(Stdio::null())
        .stderr(Stdio::null());
    c
}
fn success(c: &mut Command) -> bool {
    c.stdout(Stdio::null()).status().is_ok_and(|s| s.success())
}
fn python() -> bool {
    static NEXT: AtomicUsize = AtomicUsize::new(0);
    let dir = std::path::Path::new("/tmp").join(format!(
        "devstation-python-{}-{}",
        std::process::id(),
        NEXT.fetch_add(1, Ordering::Relaxed)
    ));
    if DirBuilder::new().mode(0o700).create(&dir).is_err() {
        return false;
    }
    let ok=success(command("/usr/bin/python3").args(["-I","-B","-m","venv","--without-pip"]).arg(&dir))
        && success(command(dir.join("bin/python3").to_str().unwrap()).args(["-I","-B","-c","import sys, pathlib; sys.exit(not (sys.prefix != sys.base_prefix and pathlib.Path(sys.prefix).samefile(sys.argv[1])))"]).arg(&dir));
    fs::remove_dir_all(dir).is_ok() && ok
}
fn user_command(bin: &str) -> Command {
    let mut c = command(bin);
    for k in [
        "HOME",
        "XDG_RUNTIME_DIR",
        "DBUS_SESSION_BUS_ADDRESS",
        "XDG_CONFIG_HOME",
    ] {
        if let Some(v) = std::env::var_os(k) {
            c.env(k, v);
        }
    }
    c
}
fn get(url: &str) -> Option<Value> {
    let o = command("/usr/bin/curl")
        .args([
            "-q",
            "--silent",
            "--fail",
            "--noproxy",
            "*",
            "--max-time",
            "3",
            "--max-filesize",
            "2097152",
            "--write-out",
            "\n%{http_code}",
            url,
        ])
        .output()
        .ok()?;
    if !o.status.success() {
        return None;
    }
    let body = o.stdout.strip_suffix(b"\n200")?;
    if body.len() > 2097152 {
        return None;
    }
    serde_json::from_slice(body).ok()
}
pub fn room_snapshot() -> Option<Value> {
    get("http://127.0.0.1:8787/api/snapshot")
}
impl Probes for Local {
    fn git(&mut self) -> bool {
        git_commit().is_ok()
    }
    fn python(&mut self) -> bool {
        python()
    }
    fn gateway(&mut self) -> Gateway {
        let running = success(user_command("/usr/bin/systemctl").args([
            "--user",
            "is-active",
            "--quiet",
            "openclaw-gateway.service",
        ]));
        let ready = get("http://127.0.0.1:18789/readyz").is_some_and(|v| v["ready"] == true);
        // HTTP readiness alone cannot prove the versions used by the daemon.
        Gateway {
            running,
            ready,
            versions_match: false,
        }
    }
    fn github(&mut self, repo: &str) -> bool {
        if !super::repository(repo) {
            return false;
        }
        let mut c = user_command("/usr/bin/gh");
        c.env("GH_PROMPT_DISABLED", "1")
            .env("GH_NO_UPDATE_NOTIFIER", "1")
            .env("GH_NO_EXTENSION_UPDATE_NOTIFIER", "1");
        let Ok(out) = c
            .args([
                "api",
                "--hostname",
                "github.com",
                "--method",
                "GET",
                &format!("repos/{repo}"),
                "--jq",
                ".permissions.pull",
            ])
            .output()
        else {
            return false;
        };
        out.status.success() && out.stdout.strip_suffix(b"\n").unwrap_or(&out.stdout) == b"true"
    }
    fn room(&mut self) -> bool {
        get("http://127.0.0.1:8787/api/health").is_some_and(|v| v["ok"] == true)
    }
}
