use super::{Catalog, Error, Result};
use crate::{Issue, Local, Source};
use ed25519_dalek::{Signature, VerifyingKey};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::{
    fs::{self, OpenOptions},
    io::Write,
    os::unix::fs::{OpenOptionsExt, PermissionsExt},
    path::PathBuf,
};

const LIMIT: usize = 128 * 1024;

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Envelope {
    key_id: String,
    payload: String,
    sha256: String,
    signature: Vec<u8>,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Payload {
    issued: u64,
    expires: u64,
    catalog: super::Data,
}
#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Entry {
    envelope: Envelope,
    checked_at: u64,
}
#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct History {
    latest: Entry,
    previous: Option<Entry>,
}

/// Offline display only. Even a fresh snapshot does not authorize package operations.
pub struct Snapshot {
    pub catalog: Catalog,
    pub checked_at: u64,
    pub expires: u64,
}
/// The caller supplies an application-pinned key and an operator-owned private directory.
/// Neither the catalog nor the transport chooses the trust root.
pub struct Cache {
    dir: PathBuf,
    key_id: String,
    key: VerifyingKey,
}
struct Temporary(PathBuf, bool);
impl Drop for Temporary {
    fn drop(&mut self) {
        if self.1 {
            let _ = fs::remove_file(&self.0);
        }
    }
}
impl Cache {
    pub fn new(dir: PathBuf, key_id: &str, public: [u8; 32]) -> Result<Self> {
        let key = VerifyingKey::from_bytes(&public).map_err(|_| Error::Key)?;
        if key.is_weak()
            || key_id.is_empty()
            || key_id.len() > 64
            || !key_id
                .bytes()
                .all(|c| c.is_ascii_alphanumeric() || c == b'-')
        {
            return Err(Error::Key);
        }
        let meta = fs::symlink_metadata(&dir).map_err(|_| Error::Storage)?;
        if !dir.is_absolute() || !meta.is_dir() || meta.permissions().mode() & 0o077 != 0 {
            return Err(Error::Storage);
        }
        Ok(Self {
            dir,
            key_id: key_id.into(),
            key,
        })
    }
    fn verify(&self, entry: &Entry) -> Result<Snapshot> {
        let e = &entry.envelope;
        if e.key_id != self.key_id {
            return Err(Error::Key);
        }
        let digest = format!("{:x}", Sha256::digest(e.payload.as_bytes()));
        if digest != e.sha256 {
            return Err(Error::Digest);
        }
        let message = format!("ai-devstation/catalog/v1\n{}\n{}", e.key_id, digest);
        let sig = Signature::from_slice(&e.signature).map_err(|_| Error::Signature)?;
        self.key
            .verify_strict(message.as_bytes(), &sig)
            .map_err(|_| Error::Signature)?;
        let p: Payload = serde_json::from_str(&e.payload).map_err(|_| Error::Format)?;
        if !(p.issued..p.expires).contains(&entry.checked_at) {
            return Err(Error::Time);
        }
        let catalog = Catalog(p.catalog);
        catalog.validate()?;
        if catalog.revision() <= Catalog::builtin().revision() {
            return Err(Error::Revision);
        }
        Ok(Snapshot {
            catalog,
            checked_at: entry.checked_at,
            expires: p.expires,
        })
    }
    fn history(&self) -> Result<History> {
        let raw = Local
            .text(&self.dir.join("catalog.json"), LIMIT * 3)
            .map_err(|e| match e {
                Issue::Missing => Error::Empty,
                _ => Error::Storage,
            })?;
        serde_json::from_str(&raw).map_err(|_| Error::Storage)
    }
    pub fn latest(&self) -> Result<Snapshot> {
        self.verify(&self.history()?.latest)
    }
    /// Read the previous signed revision without lowering the revision floor.
    pub fn fallback(&self) -> Result<Snapshot> {
        self.verify(&self.history()?.previous.ok_or(Error::Empty)?)
    }
    /// Validate a complete signed response at Unix time now. Only success yields
    /// a revalidated catalog. A failed refresh leaves both snapshots untouched.
    pub fn refresh(&self, raw: &[u8], now: u64) -> Result<Catalog> {
        if raw.len() > LIMIT {
            return Err(Error::Format);
        }
        let latest = Entry {
            envelope: serde_json::from_slice(raw).map_err(|_| Error::Format)?,
            checked_at: now,
        };
        let fresh = self.verify(&latest)?;
        let path = self.dir.join("catalog.pending");
        let mut file = OpenOptions::new()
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
        let mut temp = Temporary(path, true);
        let previous = match self.history() {
            Err(Error::Empty) => None,
            Err(e) => return Err(e),
            Ok(old) => {
                let current = self.verify(&old.latest)?;
                match fresh.catalog.revision().cmp(&current.catalog.revision()) {
                    std::cmp::Ordering::Less => return Err(Error::Revision),
                    std::cmp::Ordering::Equal => {
                        if latest.envelope.sha256 != old.latest.envelope.sha256 {
                            return Err(Error::Revision);
                        }
                        old.previous
                    }
                    std::cmp::Ordering::Greater => Some(old.latest),
                }
            }
        };
        let bytes =
            serde_json::to_vec(&History { latest, previous }).map_err(|_| Error::Storage)?;
        if bytes.len() > LIMIT * 3 {
            return Err(Error::Storage);
        }
        file.write_all(&bytes)
            .and_then(|_| file.sync_all())
            .map_err(|_| Error::Storage)?;
        fs::rename(&temp.0, self.dir.join("catalog.json")).map_err(|_| Error::Storage)?;
        // The pending name can already belong to a different writer after rename.
        temp.1 = false;
        fs::File::open(&self.dir)
            .and_then(|d| d.sync_all())
            .map_err(|_| Error::Storage)?;
        Ok(fresh.catalog)
    }
}
