//! Only AI DevStation's own per-item preferences. Never traverse a user profile.
use crate::{planner::hash, Local, Source};
use serde::{Deserialize, Serialize};
use std::{
    fs::{self, File, OpenOptions},
    io::Write,
    os::unix::fs::{MetadataExt, OpenOptionsExt, PermissionsExt},
    path::{Path, PathBuf},
};

#[derive(Debug, PartialEq, Eq)]
pub enum Problem {
    Invalid,
    Changed,
    Missing,
    Corrupt,
    NoSpace,
    Storage,
    Denied,
    Occupied,
}
type Result<T> = std::result::Result<T, Problem>;

#[derive(Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Preferences {
    pub show_details: bool,
    pub notify_updates: bool,
}

#[derive(Debug, PartialEq, Eq, Serialize, Clone)]
pub struct CopyInfo {
    pub item: String,
    pub bytes: usize,
    pub digest: String,
}
impl CopyInfo {
    pub fn restore_revision(&self) -> String {
        hash(&("restore/v1", self))
    }
}
pub struct Settings(PathBuf);
fn io(e: std::io::Error) -> Problem {
    match e.kind() {
        std::io::ErrorKind::NotFound => Problem::Missing,
        std::io::ErrorKind::AlreadyExists => Problem::Occupied,
        _ if e.raw_os_error() == Some(28) => Problem::NoSpace,
        _ => Problem::Storage,
    }
}
fn eligible(id: &str) -> Result<()> {
    if matches!(id, "git" | "code" | "gh" | "venv") {
        Ok(())
    } else {
        Err(Problem::Invalid)
    }
}
fn read(path: &Path) -> Result<String> {
    let m = fs::symlink_metadata(path).map_err(io)?;
    if !m.is_file() || m.nlink() != 1 || m.permissions().mode() & 0o077 != 0 {
        return Err(Problem::Invalid);
    }
    let raw = Local.text(path, 4096).map_err(|_| Problem::Corrupt)?;
    serde_json::from_str::<Preferences>(&raw).map_err(|_| Problem::Corrupt)?;
    Ok(raw)
}
impl Settings {
    /// Caller owns a private application directory and serializes writers.
    pub fn open(dir: &Path) -> Result<Self> {
        let m = fs::symlink_metadata(dir).map_err(io)?;
        if !dir.is_absolute() || !m.is_dir() || m.permissions().mode() & 0o077 != 0 {
            return Err(Problem::Invalid);
        }
        Ok(Self(dir.into()))
    }
    fn path(&self, id: &str) -> PathBuf {
        self.0.join(format!("preferences-{id}.json"))
    }
    fn snapshot(&self, c: &CopyInfo) -> PathBuf {
        self.0.join(format!("backup-{}.json", c.digest))
    }
    fn describe(&self, id: &str, raw: &str) -> CopyInfo {
        CopyInfo {
            item: id.into(),
            bytes: raw.len(),
            digest: hash(&(
                "preferences/v1",
                self.0.as_os_str().as_encoded_bytes(),
                id,
                raw,
            )),
        }
    }
    fn create(&self, path: &Path, raw: &str) -> Result<()> {
        self.create_with(path, raw, |f| f.write_all(raw.as_bytes()))
    }
    fn create_with(
        &self,
        path: &Path,
        raw: &str,
        write: impl FnOnce(&mut File) -> std::io::Result<()>,
    ) -> Result<()> {
        let mut f = OpenOptions::new()
            .write(true)
            .create_new(true)
            .mode(0o600)
            .open(path)
            .map_err(io)?;
        if let Err(e) = write(&mut f).and_then(|_| f.sync_all()) {
            let _ = fs::remove_file(path);
            return Err(io(e));
        }
        File::open(&self.0).and_then(|d| d.sync_all()).map_err(io)?;
        if read(path)? != raw {
            return Err(Problem::Corrupt);
        }
        Ok(())
    }
    pub fn initialize(&self, id: &str, prefs: &Preferences) -> Result<()> {
        eligible(id)?;
        self.create(
            &self.path(id),
            &serde_json::to_string(prefs).map_err(|_| Problem::Invalid)?,
        )
    }
    pub fn backup(&self, id: &str) -> Result<CopyInfo> {
        eligible(id)?;
        let raw = read(&self.path(id))?;
        let info = self.describe(id, &raw);
        match self.create(&self.snapshot(&info), &raw) {
            Ok(()) | Err(Problem::Occupied) => {}
            Err(e) => return Err(e),
        }
        self.check(&info)?;
        Ok(info)
    }
    fn verified(&self, c: &CopyInfo) -> Result<String> {
        eligible(&c.item)?;
        if c.digest.len() != 64 || !c.digest.bytes().all(|b| b.is_ascii_hexdigit()) {
            return Err(Problem::Invalid);
        }
        let raw = read(&self.snapshot(c))?;
        if self.describe(&c.item, &raw) != *c {
            return Err(Problem::Corrupt);
        }
        Ok(raw)
    }
    pub fn check(&self, c: &CopyInfo) -> Result<()> {
        if self.verified(c)? != read(&self.path(&c.item))? {
            return Err(Problem::Changed);
        }
        Ok(())
    }
    pub(in crate::executor) fn reset(&self, c: &CopyInfo) -> Result<()> {
        self.check(c)?;
        fs::remove_file(self.path(&c.item)).map_err(io)?;
        File::open(&self.0).and_then(|d| d.sync_all()).map_err(io)
    }
    pub fn restore(&self, c: &CopyInfo, approved: &str) -> Result<()> {
        if approved != c.restore_revision() {
            return Err(Problem::Denied);
        }
        let data = self.verified(c)?;
        self.create(&self.path(&c.item), &data)?;
        self.check(c)
    }
}

#[test]
fn disk_full_discards_partial_copy_and_keeps_original() {
    use std::os::unix::fs::DirBuilderExt;
    let dir = std::env::temp_dir().join(format!("devstation-full-{}", std::process::id()));
    fs::DirBuilder::new().mode(0o700).create(&dir).unwrap();
    let store = Settings::open(&dir).unwrap();
    store
        .initialize(
            "git",
            &Preferences {
                show_details: false,
                notify_updates: true,
            },
        )
        .unwrap();
    let raw = read(&store.path("git")).unwrap();
    let target = store.snapshot(&store.describe("git", &raw));
    let failure = store.create_with(&target, &raw, |file| {
        file.write_all(b"{")?;
        Err(std::io::Error::from_raw_os_error(28))
    });
    assert_eq!(failure, Err(Problem::NoSpace));
    assert!(!target.exists());
    assert_eq!(read(&store.path("git")).unwrap(), raw);
    fs::remove_dir_all(dir).unwrap();
}
