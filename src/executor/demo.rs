//! Optional Adaptive demonstration. Only a trusted integration can implement
//! the authority checks. There is deliberately no CLI for submitting tasks.
use super::{hash, journal::persist, Error, Journal};
use crate::{integrations::State, Issue, Local, Source};
use serde::Serialize;
use serde_json::Value;

#[derive(Serialize, Clone)]
pub struct Plan {
    /// Unique per local execution. Use opaque IDs, never paths or account names.
    pub run: String,
    pub target: String,
    pub revision: String,
    pub provider: String,
    pub node: String,
    pub openclaw: String,
    pub skills: Vec<String>,
}
fn id(s: &str) -> bool {
    !s.is_empty()
        && s.len() <= 120
        && s.bytes()
            .all(|b| b.is_ascii_alphanumeric() || b"._:-".contains(&b))
}
fn release(v: &str) -> bool {
    let parts = v.split('.');
    parts.clone().count() == 3
        && parts.into_iter().all(|n| {
            !n.is_empty() && n.bytes().all(|b| b.is_ascii_digit()) && n.parse::<u32>().is_ok()
        })
}
impl Plan {
    pub fn challenge(&self) -> Result<String, Error> {
        if ![&self.run, &self.target, &self.provider, &self.revision]
            .iter()
            .all(|s| id(s))
            || !release(&self.node)
            || !release(&self.openclaw)
            || self.skills.is_empty()
            || self.skills.len() > 12
            || self
                .skills
                .iter()
                .enumerate()
                .any(|(i, s)| !id(s) || self.skills[..i].contains(s))
        {
            return Err(Error::Invalid);
        }
        Ok(hash(&("adaptive-demo-v1", self)))
    }
}
pub struct Capabilities {
    pub gateway_ready: bool,
    pub node: String,
    pub openclaw: String,
    pub python_isolated: bool,
    pub bridge_v1: bool,
    pub skills: Vec<String>,
    pub provider_connected: bool,
}
pub struct Outcome {
    pub request: String,
    pub orchestration: String,
    pub session: String,
    pub unit: String,
    pub execution: String,
    pub result: ResultCode,
}
#[derive(PartialEq, Eq)]
pub enum ResultCode {
    Running,
    Failed,
    Succeeded,
}
pub trait Bridge {
    /// Read-only; never launch a worker from this method or from lookup.
    fn capabilities(&mut self, plan: &Plan) -> Option<Capabilities>;
    /// Verify the account holder and binding to the displayed plan independently.
    fn holder_authorized(&mut self, plan: &Plan, challenge: &str) -> bool;
    fn submit_once(&mut self, plan: &Plan, request: &str) -> Option<Outcome>;
    fn lookup(&mut self, request: &str) -> Option<Outcome>;
    fn snapshot(&mut self) -> Option<Value> {
        crate::integrations::local::room_snapshot()
    }
}
pub enum Decision<'a> {
    Defer,
    Decline,
    Approve(&'a str),
    Refresh,
}

pub fn verify(
    plan: &Plan,
    choice: Decision<'_>,
    journal: &Journal,
    bridge: &mut impl Bridge,
) -> Result<State, Error> {
    let request = plan.challenge()?;
    if matches!(choice, Decision::Defer | Decision::Decline) {
        return Ok(State::NeedsConsent);
    }
    if let Decision::Approve(value) = choice {
        if value != request {
            return Err(Error::Denied);
        }
    }
    let guard = journal.reserve("adaptive-demo")?;
    if guard
        .db
        .prepare("SELECT 1 FROM ExecutionLog WHERE status!='closed'")?
        .exists([])?
    {
        return Err(Error::Uncertain);
    }
    let name = format!("demo-{}", hash(&plan.run));
    let existing = match Local.text(&journal.0.join(&name), 256) {
        Err(Issue::Missing) => false,
        Ok(raw) if serde_json::from_str::<String>(&raw).ok().as_ref() == Some(&request) => true,
        Ok(_) => return Err(Error::Drift),
        Err(_) => return Err(Error::Storage),
    };
    if !existing && matches!(choice, Decision::Refresh) {
        return Ok(State::NeedsConsent);
    }
    let Some(c) = bridge.capabilities(plan) else {
        return Ok(State::Unavailable);
    };
    if !c.gateway_ready || !c.python_isolated {
        return Ok(State::Unavailable);
    }
    if c.node != plan.node || c.openclaw != plan.openclaw {
        return Ok(State::ReviewVersions);
    }
    if !c.bridge_v1 || !plan.skills.iter().all(|s| c.skills.contains(s)) {
        return Ok(State::NeedsBridge);
    }
    if !c.provider_connected {
        return Ok(State::ProviderLogin);
    }
    let response = if existing {
        bridge.lookup(&request)
    } else {
        if !bridge.holder_authorized(plan, &request) {
            return Err(Error::Denied);
        }
        // Persist and fsync before crossing the external boundary. A crash in
        // this interval may need manual resolution, never an automatic replay.
        persist(&journal.0, &name, &request)?;
        bridge.submit_once(plan, &request)
    };
    let Some(o) = response else {
        return Ok(State::Waiting);
    };
    if o.request != request
        || ![&o.orchestration, &o.session, &o.unit, &o.execution]
            .iter()
            .all(|s| id(s))
    {
        return Ok(State::Disagreement);
    }
    match o.result {
        ResultCode::Running => Ok(State::Waiting),
        ResultCode::Failed => Ok(State::Failed),
        ResultCode::Succeeded => Ok(match bridge.snapshot() {
            Some(v) if matches_snapshot(&o, &v) => State::Passed,
            Some(_) => State::Disagreement,
            None => State::Waiting,
        }),
    }
}
fn matches_snapshot(o: &Outcome, v: &Value) -> bool {
    let one = |key: &str, field: &str, expected: &str| {
        let mut rows = v[key]
            .as_array()?
            .iter()
            .filter(|r| r[field].as_str() == Some(expected));
        let row = rows.next()?;
        (rows.next().is_none()
            && row["orchestration_id"] == o.orchestration
            && row["operational_session_id"] == o.session)
            .then_some(row)
    };
    one("operational_sessions", "orchestration_id", &o.orchestration)
        .is_some_and(|s| s["state"] == "CLOSED" && s["final_status"] == "SUCCEEDED")
        && one("session_executions", "execution_id", &o.execution).is_some_and(|r| {
            r["work_unit_id"] == o.unit
                && matches!(r["status"].as_str(), Some("COMPLETED" | "ACCEPTED"))
        })
}
