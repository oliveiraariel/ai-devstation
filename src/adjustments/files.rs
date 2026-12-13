use super::{Error, Result, Session, Setting};
use crate::{Local, Source};
use std::{
    fs::{self, DirBuilder, File, Metadata, OpenOptions},
    io::Write,
    os::unix::fs::{DirBuilderExt, MetadataExt, OpenOptionsExt},
    path::{Path, PathBuf},
};

#[derive(PartialEq, Eq, Debug)]
pub(super) enum Ownership {
    Absent,
    Managed((u64, u64)),
    Conflict,
}
pub(super) struct Files<'a> {
    session: &'a Session,
    setting: Setting,
    dir: PathBuf,
    active: PathBuf,
    saved: PathBuf,
}
pub(super) struct Lock(PathBuf);
impl Drop for Lock {
    fn drop(&mut self) {
        let _ = fs::remove_file(&self.0);
    }
}
fn metadata(path: &Path) -> Result<Option<Metadata>> {
    match fs::symlink_metadata(path) {
        Ok(m) => Ok(Some(m)),
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(None),
        _ => Err(Error::Storage),
    }
}
fn sync(path: &Path) -> Result<()> {
    File::open(path)
        .and_then(|d| d.sync_all())
        .map_err(|_| Error::Storage)
}
impl<'a> Files<'a> {
    pub(super) fn new(session: &'a Session, setting: Setting) -> Self {
        let dir = session.config.join("environment.d");
        let active = dir.join(setting.file());
        // Dedicated, non-.conf record. Retain the exact template after undo.
        let saved = dir.join(format!(".{}.absent", setting.file()));
        Self {
            session,
            setting,
            dir,
            active,
            saved,
        }
    }
    fn directory(&self, p: &Path, m: &Metadata) -> bool {
        m.is_dir()
            && m.uid() == self.session.uid
            && m.mode() & 0o022 == 0
            && fs::canonicalize(p).is_ok_and(|x| x.as_os_str() == p.as_os_str())
    }
    pub(super) fn safe_target(&self, p: &Path) -> bool {
        metadata(p).is_ok_and(|x| x.is_some_and(|m| self.directory(p, &m)))
            && p.parent().is_some_and(|d| {
                metadata(d).is_ok_and(|x| x.is_some_and(|m| self.directory(d, &m)))
            })
    }
    fn dirs(&self, create: bool) -> Result<()> {
        for p in [&self.session.home, &self.session.config, &self.dir] {
            if metadata(p)?.is_none() {
                if p == &self.session.home
                    || (p == &self.session.config && p.parent() != Some(&self.session.home))
                {
                    return Err(Error::Unsafe);
                }
                if !create {
                    continue;
                }
                DirBuilder::new()
                    .mode(0o700)
                    .create(p)
                    .map_err(|_| Error::Storage)?;
                sync(p.parent().ok_or(Error::Unsafe)?)?;
            }
            if !self.directory(p, &metadata(p)?.ok_or(Error::Unsafe)?) {
                return Err(Error::Unsafe);
            }
        }
        Ok(())
    }
    pub(super) fn lock(&self) -> Result<Lock> {
        self.dirs(true)?;
        let path = self.dir.join(".ai-devstation.lock");
        OpenOptions::new()
            .create_new(true)
            .write(true)
            .mode(0o600)
            .open(&path)
            .map_err(|e| {
                if e.kind() == std::io::ErrorKind::AlreadyExists {
                    Error::Busy
                } else {
                    Error::Storage
                }
            })?;
        Ok(Lock(path))
    }
    pub(super) fn status(&self) -> Result<Ownership> {
        self.dirs(false)?;
        let active = metadata(&self.active)?;
        let Some(saved) = metadata(&self.saved)? else {
            return Ok(if active.is_some() {
                Ownership::Conflict
            } else {
                Ownership::Absent
            });
        };
        if !saved.is_file()
            || saved.uid() != self.session.uid
            || saved.mode() & 0o777 != 0o600
            || Local.text(&self.saved, 1024).as_deref() != Ok(self.setting.content())
        {
            return Ok(Ownership::Conflict);
        }
        match active {
            Some(m)
                if m.is_file()
                    && m.nlink() == 2
                    && (m.dev(), m.ino()) == (saved.dev(), saved.ino()) =>
            {
                Ok(Ownership::Managed((m.dev(), m.ino())))
            }
            None if saved.nlink() == 1 => Ok(Ownership::Absent),
            _ => Ok(Ownership::Conflict),
        }
    }
    pub(super) fn add(&self) -> Result<()> {
        if self.status()? != Ownership::Absent {
            return Err(Error::Drift);
        }
        if metadata(&self.saved)?.is_none() {
            let mut f = OpenOptions::new()
                .create_new(true)
                .write(true)
                .mode(0o600)
                .open(&self.saved)
                .map_err(|_| Error::Storage)?;
            f.write_all(self.setting.content().as_bytes())
                .and_then(|_| f.sync_all())
                .map_err(|_| Error::Storage)?;
            sync(&self.dir)?;
        }
        if self.status()? != Ownership::Absent {
            return Err(Error::Drift);
        }
        // Publish atomically without overwriting an existing file or symlink.
        fs::hard_link(&self.saved, &self.active).map_err(|_| Error::Storage)?;
        sync(&self.dir).map_err(|_| Error::Recovery)?;
        if !matches!(self.status()?, Ownership::Managed(_)) {
            return Err(Error::Recovery);
        }
        Ok(())
    }
    pub(super) fn undo(&self) -> Result<()> {
        if !matches!(self.status()?, Ownership::Managed(_)) {
            return Err(Error::Drift);
        }
        fs::remove_file(&self.active).map_err(|_| Error::Storage)?;
        sync(&self.dir).map_err(|_| Error::Recovery)
    }
}
