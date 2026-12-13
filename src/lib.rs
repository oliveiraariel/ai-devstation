//! Linux inventory, APT simulation and declarative catalog.
#![forbid(unsafe_code)]
pub mod integrations;
mod platform;
mod services;
mod tools;
pub use platform::*;
pub use services::*;
use std::{
    env, fs,
    io::{self, Read},
    os::unix::fs::{OpenOptionsExt, PermissionsExt},
    path::{Path, PathBuf},
    time::SystemTime,
};
pub use tools::*;

/// Paths are local evidence. Do not serialize them directly to a public report.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Issue {
    Missing,
    Denied,
    Invalid,
    TooLarge,
    Unavailable,
}
impl From<io::Error> for Issue {
    fn from(e: io::Error) -> Self {
        match e.kind() {
            io::ErrorKind::NotFound => Self::Missing,
            io::ErrorKind::PermissionDenied => Self::Denied,
            _ => Self::Unavailable,
        }
    }
}

/// A test double can implement this interface without touching a live host.
pub trait Source {
    fn text(&self, path: &Path, limit: usize) -> Result<String, Issue>;
    fn executable(&self, path: &Path) -> Result<PathBuf, Issue>;
    fn entries(&self, path: &Path) -> Result<Vec<PathBuf>, Issue>;
}

pub struct Local;
impl Source for Local {
    fn text(&self, path: &Path, limit: usize) -> Result<String, Issue> {
        let path =
            if path == Path::new("/etc/os-release") && fs::symlink_metadata(path)?.is_symlink() {
                if fs::canonicalize(path)? != Path::new("/usr/lib/os-release") {
                    return Err(Issue::Invalid);
                }
                Path::new("/usr/lib/os-release")
            } else {
                path
            };
        if !fs::symlink_metadata(path)?.is_file() {
            return Err(Issue::Invalid);
        }
        // Linux x86_64: O_NOFOLLOW | O_NONBLOCK. Refuse non-regular input.
        let file = fs::OpenOptions::new()
            .read(true)
            .custom_flags(0x20000 | 0x800)
            .open(path)?;
        if !file.metadata()?.is_file() {
            return Err(Issue::Invalid);
        }
        let mut buf = Vec::new();
        file.take(limit.min(32 * 1024 * 1024) as u64 + 1)
            .read_to_end(&mut buf)?;
        if buf.len() > limit.min(32 * 1024 * 1024) {
            return Err(Issue::TooLarge);
        }
        String::from_utf8(buf).map_err(|_| Issue::Invalid)
    }
    fn executable(&self, path: &Path) -> Result<PathBuf, Issue> {
        fs::symlink_metadata(path)?;
        let real = fs::canonicalize(path).map_err(|e| {
            if e.kind() == io::ErrorKind::NotFound {
                Issue::Invalid
            } else {
                e.into()
            }
        })?;
        let m = fs::metadata(&real)?;
        if m.is_file() && m.permissions().mode() & 0o111 != 0 {
            Ok(real)
        } else {
            Err(Issue::Invalid)
        }
    }
    fn entries(&self, path: &Path) -> Result<Vec<PathBuf>, Issue> {
        let mut result = Vec::new();
        for entry in fs::read_dir(path)? {
            if result.len() >= 256 {
                return Err(Issue::TooLarge);
            }
            result.push(entry?.path());
        }
        result.sort();
        Ok(result)
    }
}

#[derive(Clone, Debug, Default)]
pub struct Context {
    pub arch: String,
    pub desktop: Option<String>,
    pub path: Vec<PathBuf>,
    pub nvm: Option<PathBuf>,
    pub user_units: Option<PathBuf>,
}
impl Context {
    pub fn current() -> Self {
        let home = env::var_os("HOME")
            .map(PathBuf::from)
            .filter(|p| p.is_absolute());
        let dir = |key: &str, default: &str| {
            env::var_os(key)
                .map(PathBuf::from)
                .filter(|p| p.is_absolute())
                .or_else(|| home.as_ref().map(|p| p.join(default)))
        };
        Self {
            arch: env::consts::ARCH.into(),
            desktop: env::var("XDG_CURRENT_DESKTOP")
                .ok()
                .filter(|s| !s.trim().is_empty()),
            path: env::var_os("PATH")
                .map(|v| env::split_paths(&v).collect())
                .unwrap_or_default(),
            nvm: dir("NVM_DIR", ".nvm"),
            user_units: dir("XDG_CONFIG_HOME", ".config").map(|p| p.join("systemd/user")),
        }
    }
}

#[derive(Debug)]
pub struct Inventory {
    pub observed_at: SystemTime,
    pub platform: Platform,
    pub tools: Vec<Tool>,
    pub services: Vec<Service>,
    pub nvm_issue: Option<Issue>,
}
pub fn inspect(source: &impl Source, context: &Context) -> Inventory {
    let observed_at = SystemTime::now();
    let platform = platform::detect(source, context);
    let (tools, nvm_issue) = tools::scan(source, context);
    let services = services::scan(source, context);
    Inventory {
        observed_at,
        platform,
        tools,
        services,
        nvm_issue,
    }
}

#[derive(Debug, PartialEq, Eq)]
pub enum RuntimeRelation {
    SameNode,
    DifferentNode,
    Unknown,
}

impl Inventory {
    /// Static evidence only. Even a matching path cannot authorize removal.
    pub fn node_relation(&self, unit: &str) -> RuntimeRelation {
        let selected = self
            .tools
            .iter()
            .find(|t| t.name == "node")
            .and_then(|t| t.selected.and_then(|i| t.installations.get(i)));
        let service = self
            .services
            .iter()
            .find(|s| s.unit == unit)
            .and_then(|s| s.resolved.as_deref());
        match (selected, service) {
            (Some(node), Some(path)) if node.resolved == path => RuntimeRelation::SameNode,
            (Some(_), Some(path)) if path.ends_with("node") => RuntimeRelation::DifferentNode,
            _ => RuntimeRelation::Unknown,
        }
    }
}
pub mod adjustments;
pub mod apt;
pub mod catalog;
pub mod executor;
pub mod overview;
pub mod planner;
pub mod releases;
