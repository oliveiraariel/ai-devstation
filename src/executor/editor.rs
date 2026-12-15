//! One Microsoft Code install for the current user, never a system request.
use super::{history, Journal, Outcome, Report, State};
use crate::{Context, Local, Target};
use serde_json::{json, Value};
use std::{
    fs::DirBuilder,
    io::{BufRead, BufReader},
    os::unix::fs::DirBuilderExt,
    process::{Command, Stdio},
    time::{SystemTime, UNIX_EPOCH},
};

type Result<T> = std::result::Result<T, &'static str>;
const PROVIDER: &str = include_str!("../editor/provider.py");

fn target() -> Result<()> {
    if crate::platform::detect(&Local, &Context::current()).target != Target::Planned {
        return Err("platform");
    }
    Ok(())
}
fn provider(
    revision: &str,
    mut transfer: impl FnMut(&Value),
    mut ready: impl FnMut(&Value),
) -> Result<Value> {
    let mut child = Command::new("/usr/bin/python3")
        .args(["-I", "-B", "-S", "-c", PROVIDER, revision])
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .spawn()
        .map_err(|_| "tool")?;
    let mut result = None;
    for line in BufReader::new(child.stdout.take().ok_or("tool")?).lines() {
        let value: Value = serde_json::from_str(&line.map_err(|_| "tool")?).map_err(|_| "tool")?;
        if value["transfer"] == true {
            transfer(&value)
        } else if value["ready"] == true {
            ready(&value)
        } else {
            result = Some(value)
        }
    }
    if !child.wait().map_err(|_| "tool")?.success() {
        return Err("tool");
    }
    let value = result.ok_or("tool")?;
    if let Some(reason) = value["error"].as_str() {
        for known in [
            "root",
            "platform",
            "conflict",
            "home",
            "tool",
            "network",
            "integrity",
            "space",
            "stale",
            "changed",
            "publish",
            "version",
            "open",
            "timeout",
        ] {
            if reason == known {
                return Err(known);
            }
        }
        return Err("unavailable");
    }
    Ok(value)
}

pub fn preview() -> Result<Value> {
    target()?;
    provider("preview", |_| {}, |_| {})
}

pub fn apply(revision: &str, ready: impl FnMut()) -> Result<Value> {
    apply_with_progress(revision, ready, |_| {})
}
pub fn apply_with_progress(
    revision: &str,
    mut ready: impl FnMut(),
    transfer: impl FnMut(&Value),
) -> Result<Value> {
    target()?;
    if revision.len() != 64 || !revision.bytes().all(|c| c.is_ascii_hexdigit()) {
        return Err("changed");
    }
    let dir = history::user_directory().map_err(|_| "storage")?;
    DirBuilder::new()
        .recursive(true)
        .mode(0o700)
        .create(&dir)
        .map_err(|_| "storage")?;
    let journal = Journal::open(&dir).map_err(|_| "storage")?;
    let id = format!(
        "code-{}",
        SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map_err(|_| "storage")?
            .as_nanos()
    );
    let lock = journal.reserve(&id).map_err(|_| "busy")?;
    lock.start(revision, &json!({"kind":"user-code","revision":revision}))
        .map_err(|_| "busy")?;
    record(
        &lock,
        &id,
        revision,
        |callback| provider(revision, transfer, callback),
        &mut ready,
    )
}
pub(super) fn record(
    lock: &super::journal::Reservation<'_>,
    id: &str,
    revision: &str,
    run: impl FnOnce(&mut dyn FnMut(&Value)) -> Result<Value>,
    ready: &mut dyn FnMut(),
) -> Result<Value> {
    let mut installed = false;
    let mut info = None;
    let result = run(&mut |v| {
        info = Some(json!({"version":v["version"],"existing":v["existing"]}));
        installed = true;
        ready()
    });
    if let Some(data) = info {
        lock.write("editor-info", &data).map_err(|_| "storage")?;
    }
    let passed = installed && result.as_ref().is_ok_and(|v| v["verified"] == true);
    let outcome = Outcome {
        step: "code".into(),
        state: if passed {
            State::Passed
        } else if installed {
            State::VerificationFailed
        } else {
            State::Failed
        },
        receipt: None,
        observed_version: None,
    };
    lock.write("outcome-1", &outcome).map_err(|_| "storage")?;
    lock.finish(&Report {
        execution: id.to_owned(),
        revision: revision.to_owned(),
        outcomes: vec![outcome],
    })
    .map_err(|_| "storage")?;
    Ok(json!({"installed":installed,"verified":passed,"error":result.err()}))
}
