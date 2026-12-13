//! Read a narrow subset of user unit definitions. These are not process health probes.
use super::{Context, Issue, Source};
use std::path::PathBuf;

#[derive(Debug, PartialEq, Eq)]
pub struct Service {
    pub unit: &'static str,
    /// A declared executable is never proof of which runtime is active.
    pub declared: Result<PathBuf, Issue>,
    pub resolved: Option<PathBuf>,
}

fn declared(s: &impl Source, c: &Context, unit: &str) -> Result<PathBuf, Issue> {
    let base = c
        .user_units
        .as_ref()
        .filter(|p| p.is_absolute())
        .ok_or(Issue::Unavailable)?;
    let mut files = vec![base.join(unit)];
    match s.entries(&base.join(format!("{unit}.d"))) {
        Ok(mut entries) => {
            entries.sort();
            files.extend(
                entries
                    .into_iter()
                    .filter(|p| p.extension().is_some_and(|e| e == "conf")),
            );
        }
        Err(Issue::Missing) => (),
        Err(e) => return Err(e),
    }
    let mut command = None;
    for file in files {
        let text = s.text(&file, 65536).map_err(|e| {
            if e == Issue::Missing && file != base.join(unit) {
                Issue::Unavailable
            } else {
                e
            }
        })?;
        let mut service = false;
        for line in text.lines().map(str::trim) {
            if line.starts_with('#') || line.starts_with(';') || line.is_empty() {
                continue;
            }
            if line.ends_with('\\') {
                return Err(Issue::Invalid);
            }
            if line.starts_with('[') {
                service = line == "[Service]";
                continue;
            }
            let Some((key, val)) = line.split_once('=') else {
                continue;
            };
            if !service || key.trim() != "ExecStart" {
                continue;
            }
            let val = val.trim();
            if val.is_empty() {
                command = None;
                continue;
            }
            if command.is_some() {
                return Err(Issue::Invalid);
            }
            let first = val.split_ascii_whitespace().next().ok_or(Issue::Invalid)?;
            if !first.starts_with('/')
                || first
                    .chars()
                    .any(|x| !x.is_ascii_alphanumeric() && !"/._-+".contains(x))
            {
                return Err(Issue::Invalid);
            }
            command = Some(PathBuf::from(first));
        }
    }
    command.ok_or(Issue::Unavailable)
}
pub(crate) fn scan(s: &impl Source, c: &Context) -> Vec<Service> {
    ["openclaw-gateway.service", "adaptive-control-room.service"]
        .into_iter()
        .map(|unit| {
            let declared = declared(s, c, unit);
            let resolved = declared.as_ref().ok().and_then(|p| s.executable(p).ok());
            Service {
                unit,
                declared,
                resolved,
            }
        })
        .collect()
}
