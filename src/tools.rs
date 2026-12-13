use super::{Context, Issue, Source};
use std::{
    collections::HashSet,
    path::{Path, PathBuf},
};

const TOOLS: [(&str, &str); 7] = [
    ("git", "git"),
    ("gh", "gh"),
    ("code", "code"),
    ("python3", "python3"),
    ("node", "nodejs"),
    ("npm", "npm"),
    ("openclaw", "openclaw"),
];

#[derive(Debug, PartialEq, Eq)]
pub enum Presence {
    Present,
    AbsentInScope,
    Unknown,
}
#[derive(Debug, PartialEq, Eq)]
pub enum Version {
    /// Package version, not necessarily the upstream executable version.
    Package(String),
    /// Inferred from a matching NVM directory, never a functional check.
    NvmLabel(String),
    Unknown,
}
#[derive(Debug, PartialEq, Eq)]
pub struct Installation {
    pub path: PathBuf,
    pub resolved: PathBuf,
    pub version: Version,
}
#[derive(Debug, PartialEq, Eq)]
pub struct Tool {
    pub name: &'static str,
    pub presence: Presence,
    pub installations: Vec<Installation>,
    /// Index of the first unambiguous candidate on PATH.
    pub selected: Option<usize>,
    pub issue: Option<Issue>,
}

#[derive(Debug, Clone, PartialEq, Eq, serde::Serialize)]
pub enum Freshness {
    Outdated,
    Same,
    LocalNewer,
    Unknown,
}

impl Installation {
    /// A candidate must belong to this installation and the same release channel.
    /// Native package ordering belongs to the package adapter, never to this comparator.
    pub fn compare_candidate(&self, candidate: Option<&str>) -> Freshness {
        match &self.version {
            Version::NvmLabel(v) => compare_stable(v, candidate),
            Version::Unknown | Version::Package(_) => Freshness::Unknown,
        }
    }
}

pub(crate) fn triplet(v: &str) -> Option<[u64; 3]> {
    let mut parts = v.strip_prefix('v').unwrap_or(v).split('.');
    let mut result = [0; 3];
    for part in &mut result {
        let raw = parts.next()?;
        if !raw.bytes().all(|b| b.is_ascii_digit()) || (raw.len() > 1 && raw.starts_with('0')) {
            return None;
        }
        *part = raw.parse().ok()?;
    }
    parts.next().is_none().then_some(result)
}

/// Compare only stable three-component releases from the same verified channel.
/// The caller supplies None when candidate provenance or compatibility is unclear.
pub fn compare_stable(local: &str, compatible_candidate: Option<&str>) -> Freshness {
    use std::cmp::Ordering::*;
    match (triplet(local), compatible_candidate.and_then(triplet)) {
        (Some(a), Some(b)) => match a.cmp(&b) {
            Less => Freshness::Outdated,
            Equal => Freshness::Same,
            Greater => Freshness::LocalNewer,
        },
        _ => Freshness::Unknown,
    }
}

fn package_metadata(s: &impl Source, status: &str, pkg: &str) -> Option<(String, String)> {
    let name = format!("Package: {pkg}");
    let mut records = status.split("\n\n").filter(|r| {
        r.lines().any(|x| x == name)
            && r.lines()
                .any(|x| x == "Status: install ok installed" || x == "Status: hold ok installed")
    });
    let record = records.next()?;
    if records.next().is_some() {
        return None;
    }
    let v = record.lines().find_map(|l| l.strip_prefix("Version: "))?;
    if v.is_empty()
        || !v
            .bytes()
            .all(|b| b.is_ascii_alphanumeric() || b".:~+-".contains(&b))
    {
        return None;
    }
    let list = Path::new("/var/lib/dpkg/info").join(format!("{pkg}.list"));
    Some((v.into(), s.text(&list, 4 * 1024 * 1024).ok()?))
}

pub(crate) fn scan(s: &impl Source, c: &Context) -> (Vec<Tool>, Option<Issue>) {
    let mut dirs: Vec<_> = c.path.iter().take(128).cloned().collect();
    let path_len = dirs.len();
    for fixed in ["/usr/local/bin", "/usr/bin", "/bin", "/snap/bin"] {
        dirs.push(fixed.into())
    }
    let root = c
        .nvm
        .as_ref()
        .filter(|p| p.is_absolute())
        .map(|p| p.join("versions/node"));
    let mut nvm_issue = None;
    if let Some(base) = &root {
        match s.entries(base) {
            Ok(entries) => dirs.extend(
                entries
                    .into_iter()
                    .filter(|p| {
                        p.parent() == Some(base)
                            && p.file_name()
                                .and_then(|x| x.to_str())
                                .and_then(triplet)
                                .is_some()
                    })
                    .map(|p| p.join("bin")),
            ),
            Err(Issue::Missing) => (),
            Err(e) => nvm_issue = Some(e),
        }
    }
    let status = s
        .text(Path::new("/var/lib/dpkg/status"), 32 * 1024 * 1024)
        .ok();
    let tools = TOOLS
        .iter()
        .map(|&(name, pkg)| {
            let metadata = std::cell::OnceCell::new();
            let mut installations = Vec::new();
            let mut seen = HashSet::new();
            let mut issue = None;
            let mut selected = None;
            for (index, dir) in dirs.iter().enumerate() {
                if !dir.is_absolute() {
                    issue = Some(Issue::Invalid);
                    continue;
                }
                let path = dir.join(name);
                let resolved = match s.executable(&path) {
                    Ok(p) => p,
                    Err(Issue::Missing) => continue,
                    Err(e) => {
                        issue = Some(e);
                        continue;
                    }
                };
                if !seen.insert(resolved.clone()) {
                    continue;
                }
                if index < path_len && selected.is_none() && issue.is_none() {
                    selected = Some(installations.len())
                }
                let label = resolved
                    .parent()
                    .filter(|p| p.ends_with("bin") && resolved.ends_with("node"))
                    .and_then(Path::parent)
                    .filter(|p| root.is_some() && p.parent() == root.as_deref() && name == "node")
                    .and_then(Path::file_name)
                    .and_then(|x| x.to_str())
                    .filter(|v| triplet(v).is_some());
                let version = if let Some(v) = label {
                    Version::NvmLabel(v.into())
                } else if let Some((v, _)) = metadata
                    .get_or_init(|| {
                        status
                            .as_deref()
                            .and_then(|data| package_metadata(s, data, pkg))
                    })
                    .as_ref()
                    .filter(|(_, list)| list.lines().any(|x| Path::new(x) == resolved))
                {
                    Version::Package(v.clone())
                } else {
                    Version::Unknown
                };
                installations.push(Installation {
                    path,
                    resolved,
                    version,
                });
            }
            if c.path.len() > path_len {
                issue = Some(Issue::TooLarge)
            }
            if c.path.is_empty() {
                issue = Some(Issue::Unavailable)
            }
            if matches!(name, "node" | "npm" | "openclaw") && nvm_issue.is_some() {
                issue = nvm_issue.clone()
            }
            let presence = if !installations.is_empty() {
                Presence::Present
            } else if issue.is_some() {
                Presence::Unknown
            } else {
                Presence::AbsentInScope
            };
            Tool {
                name,
                presence,
                installations,
                selected,
                issue,
            }
        })
        .collect();
    (tools, nvm_issue)
}
