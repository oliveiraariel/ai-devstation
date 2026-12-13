use super::{Context, Issue, Source};
use std::path::Path;

#[derive(Debug, PartialEq, Eq)]
pub enum Target {
    Planned,
    Outside,
    Unknown,
}
#[derive(Debug, PartialEq, Eq)]
pub struct Platform {
    pub distribution: Option<String>,
    pub version: Option<String>,
    pub architecture: String,
    pub desktop: Option<String>,
    pub target: Target,
    pub issue: Option<Issue>,
}

fn value(text: &str, name: &str) -> Option<String> {
    let mut lines = text
        .lines()
        .filter_map(|l| l.trim().split_once('='))
        .filter(|(k, _)| *k == name);
    let raw = lines.next()?.1;
    if lines.next().is_some() {
        return None;
    }
    let v = ['"', '\'']
        .into_iter()
        .find_map(|q| raw.strip_prefix(q)?.strip_suffix(q))
        .unwrap_or(raw);
    (!v.is_empty()
        && v.bytes()
            .all(|b| b.is_ascii_alphanumeric() || b"._-".contains(&b)))
    .then(|| v.to_ascii_lowercase())
}

pub(crate) fn detect(s: &impl Source, c: &Context) -> Platform {
    let data = match s.text(Path::new("/etc/os-release"), 65536) {
        Err(Issue::Missing) => s.text(Path::new("/usr/lib/os-release"), 65536),
        other => other,
    };
    let distribution = data.as_ref().ok().and_then(|x| value(x, "ID"));
    let version = data.as_ref().ok().and_then(|x| value(x, "VERSION_ID"));
    let issue = if distribution.is_none() || version.is_none() {
        Some(data.err().unwrap_or(Issue::Invalid))
    } else {
        None
    };
    let desktop = c.desktop.as_deref().unwrap_or("").to_ascii_lowercase();
    let matches_desktop = |d: &str| desktop.split(':').any(|v| v == d);
    let target = match (distribution.as_deref(), version.as_deref(), c.arch.as_str()) {
        (None, _, _) | (_, None, _) | (_, _, "" | "unknown") => Target::Unknown,
        (Some("linuxmint"), Some("22.3"), "x86_64")
            if matches_desktop("x-cinnamon") || matches_desktop("cinnamon") =>
        {
            Target::Planned
        }
        (Some("ubuntu"), Some("24.04"), "x86_64") if matches_desktop("gnome") => Target::Planned,
        (Some("linuxmint"), Some("22.3"), "x86_64") | (Some("ubuntu"), Some("24.04"), "x86_64")
            if desktop.is_empty() =>
        {
            Target::Unknown
        }
        _ => Target::Outside,
    };
    Platform {
        distribution,
        version,
        architecture: c.arch.clone(),
        desktop: c.desktop.clone(),
        target,
        issue,
    }
}
