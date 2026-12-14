//! SQLite projection and durable checkpoints. Keep transactions short and
//! never hold a database transaction over an external action.
use super::{hash, Error, Journal, Report, State};
use rusqlite::{params, Connection, DatabaseName, OpenFlags, OptionalExtension};
use serde::{de::DeserializeOwned, Serialize};
use sha2::{Digest, Sha256};
use std::{
    fs::{self, File, OpenOptions},
    io::Read,
    os::unix::fs::{MetadataExt, OpenOptionsExt},
    path::Path,
};

const SCRIPTS: [&str; 3] = [
    include_str!("../../migrations/001_base.sql"),
    include_str!("../../migrations/002_consultas.sql"),
    include_str!("../../migrations/003_historico.sql"),
];
const APP: i64 = 0x41494453;
impl From<rusqlite::Error> for Error {
    fn from(_: rusqlite::Error) -> Self {
        Self::Storage
    }
}
fn storage<T>(r: std::io::Result<T>) -> Result<T, Error> {
    r.map_err(|_| Error::Storage)
}
fn private(path: &Path) -> Result<(), Error> {
    let m = storage(fs::symlink_metadata(path))?;
    if !m.is_file() || m.mode() & 0o077 != 0 || m.nlink() != 1 {
        return Err(Error::Storage);
    }
    Ok(())
}
fn create(path: &Path) -> Result<File, Error> {
    storage(
        OpenOptions::new()
            .write(true)
            .create_new(true)
            .mode(0o600)
            .open(path),
    )
}
fn schema(db: &Connection) -> Result<Vec<(String, String, String)>, Error> {
    let mut q = db.prepare(
        "SELECT type,name,sql FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%' ORDER BY type,name",
    )?;
    let rows = q.query_map([], |r| Ok((r.get(0)?, r.get(1)?, r.get(2)?)))?;
    Ok(rows.collect::<Result<_, _>>()?)
}
fn validate(db: &Connection) -> Result<usize, Error> {
    let v: usize = db.query_row("PRAGMA user_version", [], |r| r.get(0))?;
    let app: i64 = db.query_row("PRAGMA application_id", [], |r| r.get(0))?;
    if v > SCRIPTS.len() || app != if v == 0 { 0 } else { APP } {
        return Err(Error::Storage);
    }
    let model = Connection::open_in_memory()?;
    for sql in &SCRIPTS[..v] {
        model.execute_batch(sql)?
    }
    if schema(db)? != schema(&model)?
        || db.query_row("PRAGMA integrity_check", [], |r| r.get::<_, String>(0))? != "ok"
        || db.prepare("PRAGMA foreign_key_check")?.exists([])?
    {
        return Err(Error::Storage);
    }
    Ok(v)
}
fn connect(path: &Path, read_only: bool) -> Result<Connection, Error> {
    private(path)?;
    let flags = if read_only {
        OpenFlags::SQLITE_OPEN_READ_ONLY
    } else {
        OpenFlags::SQLITE_OPEN_READ_WRITE
    };
    let db = Connection::open_with_flags(path, flags | OpenFlags::SQLITE_OPEN_NOFOLLOW)?;
    db.execute_batch("PRAGMA foreign_keys=ON;PRAGMA recursive_triggers=ON;PRAGMA trusted_schema=OFF;PRAGMA synchronous=FULL;")?;
    Ok(db)
}
fn checksum(path: &Path) -> Result<String, Error> {
    private(path)?;
    let mut hasher = Sha256::new();
    let mut input = storage(File::open(path))?;
    let mut buf = [0; 16384];
    loop {
        let n = storage(input.read(&mut buf))?;
        if n == 0 {
            break;
        }
        hasher.update(&buf[..n]);
    }
    Ok(format!("{:x}", hasher.finalize()))
}
fn check_events(db: &Connection) -> Result<(), Error> {
    let mut q = db.prepare("SELECT execution,name,payload,digest FROM ExecutionEvent")?;
    let mut rows = q.query([])?;
    while let Some(r) = rows.next()? {
        let fields = (
            r.get::<_, String>(0)?,
            r.get::<_, String>(1)?,
            r.get::<_, String>(2)?,
        );
        if hash(&fields) != r.get::<_, String>(3)? {
            return Err(Error::Storage);
        }
    }
    Ok(())
}
fn snapshot(db: &Connection, path: &Path, v: usize) -> Result<String, Error> {
    let f = create(path)?;
    db.backup(DatabaseName::Main, path, None)?;
    storage(f.sync_all())?;
    storage(File::open(path.parent().ok_or(Error::Storage)?).and_then(|d| d.sync_all()))?;
    let copy = connect(path, true)?;
    if validate(&copy)? != v {
        return Err(Error::Storage);
    }
    if v == 3 {
        check_events(&copy)?
    }
    checksum(path)
}
pub(super) fn open(dir: &Path) -> Result<Connection, Error> {
    let path = dir.join("history.sqlite");
    let new = !storage(path.try_exists())?;
    if new {
        create(&path)?;
    }
    let mut db = connect(&path, false)?;
    let v = validate(&db)?;
    if !new && v == 0 {
        return Err(Error::Storage);
    }
    if v < SCRIPTS.len() {
        if v > 0 {
            snapshot(&db, &dir.join(format!("before-v{v}-to-v3.sqlite")), v)?;
        }
        let tx = db.transaction_with_behavior(rusqlite::TransactionBehavior::Immediate)?;
        if validate(&tx)? != v {
            return Err(Error::Storage);
        }
        for sql in &SCRIPTS[v..] {
            tx.execute_batch(sql)?
        }
        tx.pragma_update(None, "application_id", APP)?;
        tx.pragma_update(None, "user_version", SCRIPTS.len())?;
        validate(&tx)?;
        tx.commit()?;
    }
    Ok(db)
}
pub(super) fn put(
    db: &Connection,
    id: &str,
    name: &str,
    data: &impl Serialize,
) -> Result<(), Error> {
    let payload = serde_json::to_string(data).map_err(|_| Error::Storage)?;
    db.execute(
        "INSERT INTO ExecutionEvent VALUES(?,?,?,?)",
        params![id, name, payload, hash(&(id, name, &payload))],
    )?;
    Ok(())
}
pub(super) fn get<T: DeserializeOwned>(
    db: &Connection,
    id: &str,
    name: &str,
) -> Result<Option<T>, Error> {
    let row = db
        .query_row(
            "SELECT payload,digest FROM ExecutionEvent WHERE execution=? AND name=?",
            [id, name],
            |r| Ok((r.get::<_, String>(0)?, r.get::<_, String>(1)?)),
        )
        .optional()?;
    row.map(|(data, digest)| {
        if hash(&(id, name, &data)) != digest {
            return Err(Error::Storage);
        }
        serde_json::from_str(&data).map_err(|_| Error::Storage)
    })
    .transpose()
}
#[derive(Debug, Serialize)]
pub struct Entry {
    pub execution: String,
    pub revision: String,
    pub started: i64,
    pub finished: Option<i64>,
    pub status: String,
    pub outcomes: Vec<State>,
}
fn entries(db: &Connection) -> Result<Vec<Entry>, Error> {
    check_events(db)?;
    let mut q=db.prepare("SELECT execution,revision,started,finished,status FROM ExecutionLog ORDER BY started DESC,rowid DESC")?;
    let mut rows = q.query([])?;
    let mut list = vec![];
    while let Some(r) = rows.next()? {
        let mut entry = Entry {
            execution: r.get(0)?,
            revision: r.get(1)?,
            started: r.get(2)?,
            finished: r.get(3)?,
            status: r.get(4)?,
            outcomes: vec![],
        };
        while let Some(out) = get::<super::Outcome>(
            db,
            &entry.execution,
            &format!("outcome-{}", entry.outcomes.len() + 1),
        )? {
            entry.outcomes.push(out.state)
        }
        let report = get::<Report>(db, &entry.execution, "report")?;
        if let Some(report) = report {
            if entry.status == "open"
                || report.execution != entry.execution
                || report.revision != entry.revision
                || !report
                    .outcomes
                    .iter()
                    .map(|o| o.state)
                    .eq(entry.outcomes.iter().copied())
            {
                return Err(Error::Storage);
            }
        } else if entry.status != "open" {
            return Err(Error::Storage);
        }
        list.push(entry);
    }
    Ok(list)
}
impl Journal {
    pub fn history(&self) -> Result<Vec<Entry>, Error> {
        entries(&self.reserve("history")?.db)
    }
    /// Destination is a new file inside the private journal.
    pub fn backup(&self) -> Result<String, Error> {
        let guard = self.reserve("backup")?;
        let key = format!(
            "backup-{}.sqlite",
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .map_err(|_| Error::Storage)?
                .as_nanos()
        );
        let path = self.0.join(&key);
        let digest = snapshot(&guard.db, &path, 3)?;
        Ok(format!("{key}@{digest}"))
    }
    /// Recover to an isolated archive. Never roll live receipts back in time.
    pub fn restore(&self, reference: &str) -> Result<Vec<Entry>, Error> {
        let (name, digest) = reference.split_once('@').ok_or(Error::Invalid)?;
        if !name
            .strip_prefix("backup-")
            .and_then(|s| s.strip_suffix(".sqlite"))
            .is_some_and(|s| s.parse::<u128>().is_ok())
            || digest.len() != 64
        {
            return Err(Error::Invalid);
        }
        let src = self.0.join(name);
        if checksum(&src)? != digest {
            return Err(Error::Storage);
        }
        let copy = connect(&src, true)?;
        if validate(&copy)? != 3 {
            return Err(Error::Storage);
        }
        let list = entries(&copy)?;
        let dest = self.0.join(format!("restored-{name}"));
        let mut out = create(&dest)?;
        storage(std::io::copy(&mut storage(File::open(&src))?, &mut out))?;
        storage(out.sync_all())?;
        if checksum(&dest)? != digest {
            return Err(Error::Storage);
        }
        storage(File::open(&self.0).and_then(|f| f.sync_all()))?;
        Ok(list)
    }
}

#[derive(Debug, Serialize)]
pub struct Cleanup {
    pub execution: String,
    pub report_bytes: u64,
    pub protected_backups: Vec<(String, u64)>,
    pub revision: String,
    pub removed: bool,
}
impl Journal {
    /// Only the redundant export is disposable. All backups and the
    /// authoritative ledger stay protected, including unresolved operations.
    pub fn cleanup(&self, id: &str, confirmation: Option<&str>) -> Result<Cleanup, Error> {
        let guard = self.reserve(id)?;
        let revision: String = guard
            .db
            .query_row(
                "SELECT revision FROM ExecutionLog WHERE execution=? AND status='closed'",
                [id],
                |r| r.get(0),
            )
            .optional()?
            .ok_or(Error::Denied)?;
        guard.previous(&revision)?.ok_or(Error::Storage)?;
        let dir = self.0.join(format!("run-{id}"));
        if !storage(fs::symlink_metadata(&dir))?.is_dir() {
            return Err(Error::Storage);
        }
        let path = dir.join("report");
        let digest = checksum(&path)?;
        let report_bytes = storage(fs::metadata(&path))?.len();
        let mut protected_backups = vec![];
        for file in storage(fs::read_dir(&self.0))? {
            let file = storage(file)?;
            let key = file.file_name().to_string_lossy().into_owned();
            if key.ends_with(".sqlite")
                && key != "history.sqlite"
                && storage(file.file_type())?.is_file()
            {
                protected_backups.push((key, storage(file.metadata())?.len()));
            }
        }
        protected_backups.sort();
        let revision = hash(&(
            "cleanup-v1",
            id,
            revision,
            digest,
            report_bytes,
            &protected_backups,
        ));
        if let Some(expected) = confirmation {
            if expected != revision {
                return Err(Error::Drift);
            }
            storage(fs::remove_file(path))?;
            storage(File::open(dir).and_then(|d| d.sync_all()))?;
        }
        Ok(Cleanup {
            execution: id.to_string(),
            report_bytes,
            protected_backups,
            revision,
            removed: confirmation.is_some(),
        })
    }
}

/// Shared by the CLI and the desktop. Only the CLI may initialize the ledger.
pub fn user_directory() -> Result<std::path::PathBuf, Error> {
    use std::{env, path::PathBuf};
    let root = env::var_os("XDG_STATE_HOME")
        .map(PathBuf::from)
        .filter(|p| p.is_absolute())
        .or_else(|| {
            env::var_os("HOME")
                .map(PathBuf::from)
                .filter(|p| p.is_absolute())
                .map(|p| p.join(".local/state"))
        })
        .ok_or(Error::Storage)?;

    Ok(root.join("ai-devstation"))
}

#[derive(Serialize)]
pub struct Summary {
    pub tool: Option<&'static str>,
    pub operation: Option<&'static str>,
    pub version: Option<String>,
    pub finished: Option<i64>,
    pub started: i64,
    pub status: String,
    pub checks: usize,
    pub passed: usize,
}

/// No identifiers, paths, payloads or free-form diagnostics cross the desktop boundary.
pub fn recent(dir: &Path) -> Result<Vec<Summary>, Error> {
    if !dir.is_absolute() {
        return Err(Error::Storage);
    }
    if !storage(dir.try_exists())? {
        return Ok(vec![]);
    }
    Journal::open(dir)?;
    let path = dir.join("history.sqlite");
    if !storage(path.try_exists())? {
        return Ok(vec![]);
    }
    let mut db = connect(&path, true)?;
    let tx = db.transaction()?;
    if validate(&tx)? != SCRIPTS.len() {
        return Err(Error::Storage);
    }
    let mut result = vec![];
    for entry in entries(&tx)?.into_iter().take(50) {
        if !matches!(entry.status.as_str(), "open" | "closed" | "uncertain")
            || !(1..=253402300799).contains(&entry.started)
        {
            return Err(Error::Storage);
        }
        let preview =
            get::<serde_json::Value>(&tx, &entry.execution, "preview")?.unwrap_or_default();
        let code = preview["kind"] == "user-code";
        let info =
            get::<serde_json::Value>(&tx, &entry.execution, "editor-info")?.unwrap_or_default();
        let version = info["version"]
            .as_str()
            .filter(|v| {
                code && v.len() <= 32
                    && v.split('.').count() == 3
                    && v.split('.')
                        .all(|part| !part.is_empty() && part.bytes().all(|b| b.is_ascii_digit()))
            })
            .map(str::to_owned);
        result.push(Summary {
            tool: code.then_some("VS Code"),
            finished: entry.finished,
            operation: info["existing"].as_bool().filter(|_| code).map(|v| {
                if v {
                    "verify"
                } else {
                    "install"
                }
            }),
            version,
            started: entry.started,
            status: entry.status,
            checks: entry.outcomes.len(),
            passed: entry
                .outcomes
                .iter()
                .filter(|s| **s == State::Passed)
                .count(),
        });
    }
    Ok(result)
}
