//! Single-target receipt store for a trusted, private service directory.
//! A stale reservation or unfinished intent requires explicit reconciliation.
use super::{history, Error, Report, State};
use crate::{Issue, Local, Source};
use fs2::FileExt;
use rusqlite::{Connection, OptionalExtension};
use serde::Serialize;
use std::{
    fs::{self, DirBuilder, File, OpenOptions},
    io::Write,
    os::unix::fs::{DirBuilderExt, OpenOptionsExt, PermissionsExt},
    path::{Path, PathBuf},
};

pub struct Journal(pub(super) PathBuf);
pub(super) struct Reservation<'a> {
    _lock: File,
    pub(super) db: Connection,
    dir: PathBuf,
    id: &'a str,
}

fn sync(dir: &Path) -> Result<(), Error> {
    File::open(dir)
        .and_then(|f| f.sync_all())
        .map_err(|_| Error::Storage)
}
pub(super) fn persist(dir: &Path, name: &str, data: &impl Serialize) -> Result<(), Error> {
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
        let exists = |name: &str| self.0.join(name).try_exists().map_err(|_| Error::Storage);
        if exists("reserved")? || exists("pending")? {
            return Err(Error::Uncertain);
        }
        let path = self.0.join("history.lock");
        let lock = OpenOptions::new()
            .write(true)
            .create(true)
            .truncate(false)
            .mode(0o600)
            .custom_flags(0x20000)
            .open(path)
            .map_err(|_| Error::Storage)?;
        lock.try_lock_exclusive().map_err(|_| Error::Busy)?;
        if lock.metadata().map_err(|_| Error::Storage)?.len() > 0 && !exists("history.sqlite")? {
            return Err(Error::Storage);
        }
        let db = history::open(&self.0)?;
        lock.set_len(1)
            .and_then(|_| lock.sync_all())
            .map_err(|_| Error::Storage)?;
        sync(&self.0)?;
        Ok(Reservation {
            _lock: lock,
            db,
            dir: self.0.join(format!("run-{id}")),
            id,
        })
    }
}
impl Reservation<'_> {
    pub(super) fn read<T: serde::de::DeserializeOwned>(
        &self,
        name: &str,
    ) -> Result<Option<T>, Error> {
        history::get(&self.db, self.id, name)
    }
    pub(super) fn previous(&self, revision: &str) -> Result<Option<Report>, Error> {
        if let Some(report) = self.read::<Report>("report")? {
            if report.execution != self.id || report.revision != revision {
                return Err(Error::Drift);
            }
            for (n, out) in report.outcomes.iter().enumerate() {
                if self
                    .read::<super::Outcome>(&format!("outcome-{}", n + 1))?
                    .as_ref()
                    != Some(out)
                {
                    return Err(Error::Storage);
                }
            }
            match Local.text(&self.dir.join("report"), 1024 * 1024) {
                Ok(raw) if serde_json::from_str::<Report>(&raw).ok().as_ref() == Some(&report) => {}
                Err(Issue::Missing) => {}
                _ => return Err(Error::Storage),
            }
            return Ok(Some(report));
        }
        if self
            .db
            .prepare("SELECT 1 FROM ExecutionLog WHERE execution=?")?
            .exists([self.id])?
        {
            return Ok(None);
        }
        // Closed legacy journals are still readable.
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
    pub(super) fn start(&self, revision: &str, preview: &super::Preview) -> Result<(), Error> {
        if self
            .db
            .prepare("SELECT 1 FROM ExecutionLog WHERE status!='closed'")?
            .exists([])?
        {
            return Err(Error::Uncertain);
        }
        if self.dir.try_exists().map_err(|_| Error::Storage)? {
            return Err(Error::Storage);
        }
        let tx = self.db.unchecked_transaction()?;
        tx.execute(
            "INSERT INTO ExecutionLog VALUES(?,?,unixepoch(),NULL,'open')",
            [self.id, revision],
        )?;
        history::put(&tx, self.id, "preview", preview)?;
        tx.commit()?;
        Ok(())
    }
    pub(super) fn active(&self, revision: &str) -> Result<(), Error> {
        let saved = self
            .db
            .query_row(
                "SELECT revision FROM ExecutionLog WHERE execution=? AND status='open'",
                [self.id],
                |r| r.get::<_, String>(0),
            )
            .optional()?;
        if saved.as_deref() != Some(revision) {
            return Err(Error::Uncertain);
        }
        Ok(())
    }
    pub(super) fn write(&self, name: &str, data: &impl Serialize) -> Result<(), Error> {
        history::put(&self.db, self.id, name, data)
    }
    pub(super) fn finish(&self, report: &Report) -> Result<(), Error> {
        let status = if report.outcomes.iter().any(|o| o.state == State::Uncertain) {
            "uncertain"
        } else {
            "closed"
        };
        let tx = self.db.unchecked_transaction()?;
        history::put(&tx, self.id, "report", report)?;
        if tx.execute("UPDATE ExecutionLog SET finished=unixepoch(), status=? WHERE execution=? AND status='open'",[status,self.id])?!=1{return Err(Error::Storage)}
        tx.commit()?;
        DirBuilder::new()
            .mode(0o700)
            .create(&self.dir)
            .map_err(|_| Error::Storage)?;
        persist(&self.dir, "report", report)
    }
}

impl Drop for Reservation<'_> {
    fn drop(&mut self) {
        // Release even when a concurrent fork briefly inherited a descriptor.
        let _ = FileExt::unlock(&self._lock);
    }
}
