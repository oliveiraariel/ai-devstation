//! Local Git smoke check in a disposable repository. No hooks, remote or user config.
use super::Error;
use std::{
    fs::{self, DirBuilder},
    os::unix::fs::DirBuilderExt,
    path::{Path, PathBuf},
    process::{Command, Stdio},
    sync::atomic::{AtomicUsize, Ordering},
};

struct Scratch(PathBuf);
impl Drop for Scratch {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

pub fn git_commit() -> Result<String, Error> {
    git_at(Path::new("/usr/bin/git"))
}
/// Only for trusted executables in the isolated integration harness.
pub(crate) fn git_at(binary: &Path) -> Result<String, Error> {
    static NEXT: AtomicUsize = AtomicUsize::new(0);
    let dir = Path::new("/tmp").join(format!(
        "devstation-git-{}-{}",
        std::process::id(),
        NEXT.fetch_add(1, Ordering::Relaxed)
    ));
    DirBuilder::new()
        .mode(0o700)
        .create(&dir)
        .map_err(|_| Error::Storage)?;
    let work = Scratch(dir);
    let run = |args: &[&str]| {
        let result = Command::new("/usr/bin/timeout")
            .args(["-k", "1", "10"])
            .arg(binary)
            .args(args)
            .env_clear()
            .env("HOME", &work.0)
            .env("PATH", "/usr/bin:/bin")
            .env("GIT_CONFIG_NOSYSTEM", "1")
            .env("GIT_CEILING_DIRECTORIES", "/tmp")
            .env("GIT_ALLOW_PROTOCOL", "")
            .env("LC_ALL", "C")
            .current_dir(&work.0)
            .stdin(Stdio::null())
            .stderr(Stdio::null())
            .output()
            .map_err(|_| Error::Unsupported)?;
        if !result.status.success() {
            return Err(Error::Unsupported);
        }
        Ok(result.stdout)
    };
    let raw = String::from_utf8(run(&["--version"])?).map_err(|_| Error::Invalid)?;
    let version = raw
        .trim()
        .strip_prefix("git version ")
        .filter(|v| {
            !v.is_empty() && v.len() <= 64 && v.bytes().all(|b| b.is_ascii_digit() || b == b'.')
        })
        .ok_or(Error::Invalid)?;
    run(&["init", "--template=", "-q", "."])?;
    fs::write(work.0.join("sample"), b"AI DevStation\n").map_err(|_| Error::Storage)?;
    run(&["add", "--", "sample"])?;
    run(&[
        "-c",
        "user.name=DevStation",
        "-c",
        "user.email=test@example.invalid",
        "commit",
        "-qm",
        "Local check",
    ])?;
    if run(&["show", "HEAD:sample"])? != b"AI DevStation\n" {
        return Err(Error::Invalid);
    }
    Ok(version.into())
}
