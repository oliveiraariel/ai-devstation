use super::{valid_name, valid_version, Error, Offer, Origin};
use crate::Freshness;

fn field<'a>(text: &'a str, name: &str) -> Result<Option<&'a str>, Error> {
    let mut values = text
        .lines()
        .filter_map(|l| l.strip_prefix(name))
        .map(str::trim);
    let value = values.next();
    if values.next().is_some() || value == Some("") {
        return Err(Error::InvalidResponse);
    }
    Ok(value)
}

pub(super) fn policy(raw: &str, name: &str) -> Result<(Option<String>, String, Origin), Error> {
    if raw.trim().is_empty() {
        return Err(Error::NotIndexed);
    }
    if raw.lines().next() != Some(format!("{name}:").as_str()) {
        return Err(Error::InvalidResponse);
    }
    let installed = match field(raw, "  Installed:")? {
        Some("(none)") => None,
        Some(v) if valid_version(v) => Some(v.to_string()),
        _ => return Err(Error::InvalidResponse),
    };
    let candidate = match field(raw, "  Candidate:")? {
        Some("(none)") => return Err(Error::NoCandidate),
        Some(v) if valid_version(v) => v,
        _ => return Err(Error::InvalidResponse),
    };
    let (_, table) = raw
        .split_once("Version table:")
        .ok_or(Error::InvalidResponse)?;
    let mut selected = false;
    let mut origin = None;
    for line in table.lines().map(str::trim).filter(|l| !l.is_empty()) {
        let clean = line.strip_prefix("*** ").unwrap_or(line);
        let parts: Vec<_> = clean.split_whitespace().collect();
        if parts.len() == 2 && valid_version(parts[0]) && parts[1].parse::<i32>().is_ok() {
            selected = parts[0] == candidate;
            continue;
        }
        if !selected {
            continue;
        }
        if parts.len() == 2 && parts[1].ends_with("/status") {
            continue;
        }
        let [priority, url, suite, arch, "Packages"] = parts.as_slice() else {
            return Err(Error::InvalidResponse);
        };
        if origin.is_some() {
            return Err(Error::AmbiguousOrigin);
        }
        if !matches!(*arch, "amd64" | "all") {
            return Err(Error::UnsupportedArchitecture);
        }
        if !url.starts_with("https://") && !url.starts_with("http://") {
            return Err(Error::NoRepository);
        }
        if url.contains(['@', '?', '#']) || url.chars().any(char::is_control) {
            return Err(Error::InvalidResponse);
        }
        origin = Some(Origin {
            priority: priority.parse().map_err(|_| Error::InvalidResponse)?,
            repository: url.to_string(),
            suite_component: suite.to_string(),
            architecture: arch.to_string(),
        });
    }
    Ok((
        installed,
        candidate.to_owned(),
        origin.ok_or(Error::NoRepository)?,
    ))
}

pub(super) fn metadata(
    raw: &str,
    name: &str,
    candidate: &str,
    origin: Origin,
) -> Result<Offer, Error> {
    let mut records = raw.split("\n\n").filter(|r| !r.trim().is_empty());
    let record = records.next().ok_or(Error::IncompleteMetadata)?;
    if records.next().is_some() {
        return Err(Error::AmbiguousOrigin);
    }
    let mut unfolded = String::new();
    for line in record.lines() {
        if line.starts_with([' ', '\t']) {
            unfolded.push(' ');
            unfolded.push_str(line.trim())
        } else {
            unfolded.push('\n');
            unfolded.push_str(line)
        }
    }
    let required = |key| field(&unfolded, key)?.ok_or(Error::IncompleteMetadata);
    if required("Package:")? != name || required("Version:")? != candidate {
        return Err(Error::Changed);
    }
    let architecture = required("Architecture:")?;
    if !matches!(architecture, "amd64" | "all") {
        return Err(Error::UnsupportedArchitecture);
    }
    let digest = required("SHA256:")?;
    if digest.len() != 64 || !digest.bytes().all(|c| c.is_ascii_hexdigit()) {
        return Err(Error::IncompleteMetadata);
    }
    let bytes = required("Size:")?
        .parse()
        .map_err(|_| Error::IncompleteMetadata)?;
    if bytes == 0 {
        return Err(Error::IncompleteMetadata);
    }
    Ok(Offer {
        package: name.into(),
        installed: None,
        candidate: candidate.into(),
        origin,
        architecture: architecture.into(),
        sha256: digest.to_ascii_lowercase(),
        bytes,
        freshness: Freshness::Unknown,
        depends: field(&unfolded, "Depends:")?.map(str::to_owned),
        pre_depends: field(&unfolded, "Pre-Depends:")?.map(str::to_owned),
        conflicts: field(&unfolded, "Conflicts:")?.map(str::to_owned),
        breaks: field(&unfolded, "Breaks:")?.map(str::to_owned),
    })
}

pub(super) fn simulation(raw: &str) -> Result<Vec<(String, String)>, Error> {
    let mut changes = Vec::new();
    let mut configured = std::collections::HashSet::new();
    for line in raw.lines().map(str::trim).filter(|l| !l.is_empty()) {
        let mut fields = line.split_whitespace();
        let action = fields.next().ok_or(Error::InvalidResponse)?;
        if matches!(action, "Remv" | "Purg") {
            return Err(Error::RemovalRequired);
        }
        let name = fields.next().ok_or(Error::InvalidResponse)?;
        let name = name.strip_suffix(":amd64").unwrap_or(name);
        if !valid_name(name) {
            return Err(Error::InvalidResponse);
        }
        let version = fields
            .find_map(|x| x.strip_prefix('('))
            .map(|x| x.trim_end_matches(')'))
            .filter(|x| valid_version(x))
            .ok_or(Error::InvalidResponse)?;
        let pair = (name.to_owned(), version.to_owned());
        match action {
            "Inst" if changes.len() >= 128 => return Err(Error::OutputLimit),
            "Inst" if !changes.contains(&pair) => changes.push(pair),
            "Conf" if changes.contains(&pair) && configured.insert(pair.clone()) => (),
            _ => return Err(Error::InvalidResponse),
        }
    }
    if changes.len() != configured.len() {
        return Err(Error::InvalidResponse);
    }
    Ok(changes)
}
