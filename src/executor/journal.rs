//! Single-target receipt store for a trusted, private service directory.
//! A stale reservation or unfinished intent requires explicit reconciliation.
use super::{Error, Report, State};
use crate::{Issue, Local, Source};
use serde::Serialize;
use std::{
    fs::{self, DirBuilder, File, OpenOptions},
    io::Write,
    os::unix::fs::{DirBuilderExt, OpenOptionsExt, PermissionsExt},
    path::{Path, PathBuf},
};

pub struct Journal(PathBuf);
pub(super) struct Reservation<'a> {
    root: &'a Path,
    dir: PathBuf,
    id: &'a str,
}

fn sync(dir: &Path) -> Result<(), Error> {
    File::open(dir)
        .and_then(|f| f.sync_all())
        .map_err(|_| Error::Storage)
}
fn persist(dir: &Path, name: &str, data: &impl Serialize) -> Result<(), Error> {
    let bytes = serde_json::to_vec(data).map_err(|_| Error::Storage)?;
    let mut f = OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o600)
        .open(dir.join(name))
        .map_err(|_| Error::Storage)?;
    f.write_all(&bytes)
        .and_then(|_| f.sync_all())
        .map_err(|_| Error::Storage)?;
    sync(dir)
}
impl Journal {
    /// The service supplies this path. Never use a client-controlled directory.
    pub fn open(dir: &Path) -> Result<Self, Error> {
        let m = fs::symlink_metadata(dir).map_err(|_| Error::Storage)?;
        if !dir.is_absolute() || !m.is_dir() || m.permissions().mode() & 0o077 != 0 {
            return Err(Error::Storage);
        }
        Ok(Self(dir.into()))
    }
    pub(super) fn reserve<'a>(&'a self, id: &'a str) -> Result<Reservation<'a>, Error> {
        if id.is_empty()
            || id.len() > 96
            || !id.as_bytes()[0].is_ascii_alphanumeric()
            || !id
                .bytes()
                .all(|c| c.is_ascii_alphanumeric() || b"._-".contains(&c))
        {
            return Err(Error::Invalid);
        }
        OpenOptions::new()
            .write(true)
            .create_new(true)
            .mode(0o600)
            .open(self.0.join("reserved"))
            .map_err(|e| {
                if e.kind() == std::io::ErrorKind::AlreadyExists {
                    Error::Busy
                } else {
                    Error::Storage
                }
            })?;
        Ok(Reservation {
            root: &self.0,
            dir: self.0.join(format!("run-{id}")),
            id,
        })
    }
}
impl Drop for Reservation<'_> {
    fn drop(&mut self) {
        let _ = fs::remove_file(self.root.join("reserved"));
    }
}
impl Reservation<'_> {
    pub(super) fn previous(&self, revision: &str) -> Result<Option<Report>, Error> {
        match Local.text(&self.dir.join("report"), 1024 * 1024) {
            Ok(raw) => {
                let report: Report = serde_json::from_str(&raw).map_err(|_| Error::Storage)?;
                if report.execution != self.id || report.revision != revision {
                    return Err(Error::Drift);
                }
                for (n, outcome) in report.outcomes.iter().enumerate() {
                    let raw = Local
                        .text(&self.dir.join(format!("outcome-{}", n + 1)), 65536)
                        .map_err(|_| Error::Storage)?;
                    let recorded: super::Outcome =
                        serde_json::from_str(&raw).map_err(|_| Error::Storage)?;
                    if recorded != *outcome {
                        return Err(Error::Storage);
                    }
                }
                Ok(Some(report))
            }
            Err(Issue::Missing) => Ok(None),
            _ => Err(Error::Storage),
        }
    }
    pub(super) fn start(&self, revision: &str) -> Result<(), Error> {
        if self
            .root
            .join("pending")
            .try_exists()
            .map_err(|_| Error::Storage)?
        {
            return Err(Error::Uncertain);
        }
        DirBuilder::new()
            .mode(0o700)
            .create(&self.dir)
            .map_err(|_| Error::Storage)?;
        persist(self.root, "pending", &(self.id, revision))
    }
    pub(super) fn write(&self, name: &str, data: &impl Serialize) -> Result<(), Error> {
        persist(&self.dir, name, data)
    }
    pub(super) fn finish(&self, report: &Report) -> Result<(), Error> {
        self.write("report", report)?;
        if !report.outcomes.iter().any(|o| o.state == State::Uncertain) {
            fs::remove_file(self.root.join("pending")).map_err(|_| Error::Storage)?;
            sync(self.root)?;
        }
        Ok(())
    }
}
