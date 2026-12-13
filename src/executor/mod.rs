//! Policy and sequencing. No host package manager or privilege escalation in this module.
pub mod demo;
pub mod editor;
pub mod history;
mod journal;
mod recovery;
pub use recovery::resume;
pub mod maintenance;
use maintenance::{
    settings::{CopyInfo, Settings},
    Action, Facts, Review,
};
pub mod verify;
use crate::planner::{hash, Block, Effect, Mode, Preview, Privilege, Step};
pub use journal::Journal;
use serde::{Deserialize, Serialize};
use std::{
    collections::HashSet,
    time::{SystemTime, UNIX_EPOCH},
};

#[derive(Debug, PartialEq, Eq)]
pub enum Error {
    Invalid,
    Denied,
    Drift,
    Busy,
    Storage,
    Uncertain,
    Unsupported,
}

#[derive(Debug, PartialEq, Eq, Serialize, Deserialize, Clone, Copy)]
#[serde(rename_all = "snake_case")]
pub enum State {
    Passed,
    Denied,
    Failed,
    VerificationFailed,
    VersionMismatch,
    Dependency,
    Blocked,
    Untrusted,
    Drift,
    Uncertain,
    Paused,
    Cancelled,
    Manual,
    BackupBlocked,
    ResetDeclined,
}
#[derive(Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Outcome {
    pub step: String,
    pub state: State,
    /// A successful operation is not evidence of functional readiness.
    pub receipt: Option<Receipt>,
    pub observed_version: Option<String>,
}
#[derive(Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Report {
    pub execution: String,
    pub revision: String,
    pub outcomes: Vec<Outcome>,
}
impl Report {
    pub fn passed(&self) -> bool {
        !self.outcomes.is_empty() && self.outcomes.iter().all(|o| o.state == State::Passed)
    }
}

#[derive(Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Operation {
    #[serde(rename = "apt.install")]
    Install,
    #[serde(rename = "apt.upgrade")]
    Upgrade,
    #[serde(rename = "apt.reinstall")]
    Reinstall,
}
#[derive(Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Request {
    pub execution: String,
    pub revision: String,
    pub step: String,
    pub attempt: String,
    pub operation: Operation,
    pub item: String,
    pub digest: String,
}
#[derive(Debug, PartialEq, Eq, Serialize, Deserialize, Copy, Clone)]
#[serde(rename_all = "snake_case")]
pub enum ResultCode {
    Completed,
    Denied,
    Failed,
    Uncertain,
}
#[derive(Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Receipt {
    pub attempt: String,
    pub digest: String,
    pub result: ResultCode,
    pub timestamp: u64,
}
impl Request {
    fn new(execution: &str, revision: &str, s: &Step, n: usize, operation: Operation) -> Self {
        let attempt = format!("attempt-{n}");

        let digest = hash(&(
            "ai-devstation/system/v1",
            execution,
            revision,
            &attempt,
            &operation,
            s,
        ));
        Self {
            execution: execution.into(),
            revision: revision.into(),
            step: s.id.clone(),
            attempt,
            operation,
            item: s.item.clone(),
            digest,
        }
    }
    pub fn receipt(&self, result: ResultCode) -> Receipt {
        Receipt {
            attempt: self.attempt.clone(),
            digest: self.digest.clone(),
            result,
            timestamp: SystemTime::now()
                .duration_since(UNIX_EPOCH)
                .unwrap_or_default()
                .as_secs(),
        }
    }
}
pub struct Evidence {
    pub version: String,
    pub functional: bool,
}

/// Trusted adapter, never supplied by the catalog. A future system service must
/// reconstruct its own plan, bind the caller to the target, check source and
/// archive, authorize exactly one request, then recheck before committing.
pub trait Backend {
    fn current(&mut self) -> Result<Preview, Error>;
    fn trusted(&mut self, step: &Step) -> bool;
    fn authorize(&mut self, request: &Request) -> bool;
    fn install(&mut self, request: &Request) -> Receipt;
    fn maintenance_facts(&mut self, _step: &Step) -> Facts {
        Facts::default()
    }
    /// The backend must independently simulate this exact operation, including
    /// reinstall effects. Installation support alone does not opt into maintenance.
    fn maintenance_allowed(&mut self, _request: &Request) -> bool {
        false
    }
    fn maintain(&mut self, r: &Request) -> Receipt {
        r.receipt(ResultCode::Denied)
    }
    fn authorize_reset(&mut self, _request: &Request, _copy: &CopyInfo) -> bool {
        false
    }
    fn verify(&mut self, step: &Step) -> Option<Evidence>;
    fn cancelled(&self) -> bool {
        false
    }
}

fn validate(p: &Preview) -> Result<(), Error> {
    let plan = &p.plan;
    if p.compare(p).is_err()
        || plan.version != 1
        || plan.steps.is_empty()
        || !matches!(
            plan.target.as_str(),
            "ubuntu-24.04-gnome-x86_64" | "linuxmint-22.3-cinnamon-x86_64"
        )
    {
        return Err(Error::Unsupported);
    }
    let mut seen = HashSet::new();
    for s in &plan.steps {
        if s.id != format!("step-{}", s.item)
            || !s.dependencies.iter().all(|d| seen.contains(d))
            || !seen.insert(&s.item)
        {
            return Err(Error::Invalid);
        }
    }
    if plan.items.is_empty() || !plan.items.iter().all(|i| seen.contains(i)) {
        return Err(Error::Invalid);
    }
    Ok(())
}

/// Only previously completed installations may have changed to Keep. The
/// remaining native transaction must still have exactly the approved impacts.
fn matches_remaining(original: &Preview, fresh: &Preview, changed: &HashSet<String>) -> bool {
    if changed.is_empty() {
        return original.compare(fresh).is_ok();
    }
    let (a, b) = (&original.plan, &fresh.plan);
    if validate(fresh).is_err()
        || a.target != b.target
        || a.mode != b.mode
        || a.catalog != b.catalog
        || a.items != b.items
        || a.profile != b.profile
        || a.steps.len() != b.steps.len()
    {
        return false;
    }
    let mut consumed = HashSet::new();
    for (before, now) in a.steps.iter().zip(&b.steps) {
        if !changed.contains(&before.item) {
            if before != now {
                return false;
            }
        } else {
            let (Some(x), Some(y)) = (&before.package, &now.package) else {
                return false;
            };
            if before.item != now.item
                || before.origin != now.origin
                || now.effect != Effect::Keep
                || !now.blocked.is_empty()
                || x.name != y.name
                || x.candidate != y.candidate
                || x.fingerprint != y.fingerprint
                || x.bytes != y.bytes
                || before.dependencies != now.dependencies
                || before.check != now.check
                || x.sha256 != y.sha256
                || y.installed.as_ref() != Some(&x.candidate)
            {
                return false;
            }
            consumed.insert(&x.name);
        }
    }
    a.impacts
        .iter()
        .filter(|o| !consumed.contains(&o.name))
        .eq(b.impacts.iter())
}

fn inspect(b: &mut impl Backend, s: &Step, out: &mut Outcome) {
    let Some(e) = b.verify(s) else {
        out.state = State::VerificationFailed;
        return;
    };
    let expected = &s
        .package
        .as_ref()
        .expect("package checked before verification")
        .candidate;
    if &e.version != expected {
        out.state = State::VersionMismatch;
        return;
    }
    out.observed_version = Some(expected.clone());
    out.state = if e.functional {
        State::Passed
    } else {
        State::VerificationFailed
    };
}

fn eligible(s: &Step, p: &Preview, maintenance: bool) -> bool {
    let Some(pkg) = s.package.as_ref() else {
        return false;
    };
    let allowed = match s.item.as_str() {
        "git" | "gh" | "python3" => s.item.as_str(),
        "venv" => "python3-venv",
        "code" => "code",
        _ => return false,
    };
    if pkg.name != allowed
        || s.origin
            != format!(
                "{}:{allowed}",
                if allowed == "code" {
                    "microsoft"
                } else {
                    "apt"
                }
            )
    {
        return false;
    }
    match s.effect {
        Effect::Keep => {
            s.privilege == Privilege::None
                && s.blocked.is_empty()
                && pkg.installed.as_ref() == Some(&pkg.candidate)
        }
        Effect::Upgrade if maintenance && s.item != "python3" => {
            s.privilege == Privilege::System
                && pkg.installed.is_some()
                && s.blocked == [Block::SourceUnverified]
                && p.plan
                    .impacts
                    .iter()
                    .filter(|x| x.name == pkg.name)
                    .eq([pkg])
        }
        Effect::Install if !maintenance => {
            s.privilege == Privilege::System
                && pkg.installed.is_none()
                && s.blocked == [Block::SourceUnverified]
                && p.plan
                    .impacts
                    .iter()
                    .filter(|x| x.name == pkg.name)
                    .eq([pkg])
        }
        _ => false,
    }
}

/// The caller must supply the revision explicitly approved by the operator.
/// A repeated execution ID returns historical evidence without replaying effects.
pub fn execute(
    p: &Preview,
    execution: &str,
    approved: &str,
    journal: &Journal,
    b: &mut impl Backend,
) -> Result<Report, Error> {
    run(p, execution, approved, journal, b, None, false)
}

fn run(
    p: &Preview,
    execution: &str,
    approved: &str,
    journal: &Journal,
    b: &mut impl Backend,
    maintenance: Option<(&Review, Option<&Settings>)>,
    recovering: bool,
) -> Result<Report, Error> {
    if approved != maintenance.map_or(p.revision.as_str(), |(r, _)| r.revision()) {
        return Err(Error::Denied);
    }
    validate(p)?;
    let guard = journal.reserve(execution)?;
    if let Some(report) = guard.previous(approved)? {
        if report.outcomes.len() != p.plan.steps.len()
            || report
                .outcomes
                .iter()
                .zip(&p.plan.steps)
                .any(|(o, s)| o.step != s.id)
        {
            return Err(Error::Storage);
        }
        return Ok(report);
    }

    let mut report = Report {
        execution: execution.into(),
        revision: approved.into(),
        outcomes: Vec::new(),
    };
    let mut passed = HashSet::new();
    let mut changed = HashSet::new();
    if recovering {
        recovery::recover(p, &guard, b, &mut report, &mut changed, &mut passed)?;
    } else {
        let initial = b.current()?;
        p.compare(&initial).map_err(|_| Error::Drift)?;
        guard.start(approved, p)?;
    }
    let mut stopped = false;
    for (n, s) in p.plan.steps.iter().enumerate().skip(report.outcomes.len()) {
        let mut out = Outcome {
            step: s.id.clone(),
            state: State::Blocked,
            receipt: None,
            observed_version: None,
        };
        let line = maintenance.map(|(r, _)| &r.lines()[n]);
        let action = line.map(|l| l.action);
        let reset = line.and_then(|l| l.reset.as_ref());
        let store = maintenance.and_then(|(_, store)| store);
        let backup_ok = || reset.is_none_or(|c| store.is_some_and(|st| st.check(c).is_ok()));
        if stopped {
            out.state = State::Paused
        } else if b.cancelled() {
            out.state = State::Cancelled;
            stopped = true
        } else if !s.dependencies.iter().all(|d| passed.contains(d)) {
            out.state = State::Dependency
        } else if eligible(s, p, maintenance.is_some())
            && matches!(
                action,
                None | Some(Action::Keep | Action::Upgrade | Action::Reinstall)
            )
        {
            let current = |backend: &mut dyn Backend| {
                line.is_none_or(|l| backend.maintenance_facts(s) == l.facts)
                    && backend
                        .current()
                        .is_ok_and(|v| matches_remaining(p, &v, &changed))
            };
            if !current(b) {
                out.state = State::Drift
            } else if !backup_ok() {
                out.state = State::BackupBlocked
            } else if s.effect == Effect::Keep && action != Some(Action::Reinstall) {
                inspect(b, s, &mut out)
            } else if p.plan.mode == Mode::Guided {
                out.state = State::Manual
            } else if !b.trusted(s) {
                out.state = State::Untrusted
            } else {
                let op = match action {
                    Some(Action::Upgrade) => Operation::Upgrade,
                    Some(Action::Reinstall) => Operation::Reinstall,
                    _ => Operation::Install,
                };
                let req = Request::new(execution, approved, s, n + 1, op);
                let allowed = |backend: &mut dyn Backend| {
                    maintenance.is_none() || backend.maintenance_allowed(&req)
                };
                guard.write(&req.attempt, &req)?;
                if !allowed(b) {
                    out.state = State::Blocked
                } else if !b.authorize(&req) {
                    out.state = State::Denied;
                    out.receipt = Some(req.receipt(ResultCode::Denied));
                } else if b.cancelled() {
                    out.state = State::Cancelled
                } else if !backup_ok() {
                    out.state = State::BackupBlocked
                } else if !current(b) || !b.trusted(s) || !allowed(b) {
                    out.state = State::Drift
                } else {
                    let r = if maintenance.is_some() {
                        b.maintain(&req)
                    } else {
                        b.install(&req)
                    };
                    let r =
                        if r.attempt != req.attempt || r.digest != req.digest || r.timestamp == 0 {
                            req.receipt(ResultCode::Uncertain)
                        } else {
                            r
                        };
                    guard.write(&format!("receipt-{}", n + 1), &r)?;
                    match r.result {
                        ResultCode::Completed => {
                            changed.insert(s.item.clone());
                            if b.current()
                                .is_ok_and(|next| matches_remaining(p, &next, &changed))
                            {
                                let status = if let (Some(c), Some(line), Some(store)) =
                                    (reset, line, store)
                                {
                                    maintenance::reset_after_install(
                                        b,
                                        &req,
                                        s,
                                        c,
                                        store,
                                        |backend| {
                                            backend.maintenance_facts(s) == line.facts
                                                && backend.current().is_ok_and(|v| {
                                                    matches_remaining(p, &v, &changed)
                                                })
                                        },
                                        || guard.write(&format!("reset-{}", n + 1), c),
                                    )?
                                } else {
                                    None
                                };
                                if status.is_none() || status == Some(State::ResetDeclined) {
                                    inspect(b, s, &mut out);
                                    if out.state == State::Passed && status.is_some() {
                                        out.state = State::ResetDeclined
                                    }
                                } else if let Some(state) = status {
                                    out.state = state
                                }
                            } else {
                                out.state = State::Uncertain
                            }
                        }
                        ResultCode::Failed => out.state = State::Failed,
                        ResultCode::Denied => out.state = State::Denied,
                        ResultCode::Uncertain => out.state = State::Uncertain,
                    }
                    out.receipt = Some(r);
                }
            }
        }
        if out.state == State::Passed {
            passed.insert(s.item.clone());
        }
        if matches!(
            out.state,
            State::Drift | State::Uncertain | State::Cancelled | State::VersionMismatch
        ) {
            stopped = true;
        }
        guard.write(&format!("outcome-{}", n + 1), &out)?;
        report.outcomes.push(out);
    }
    guard.finish(&report)?;
    Ok(report)
}
#[cfg(test)]
mod tests;
