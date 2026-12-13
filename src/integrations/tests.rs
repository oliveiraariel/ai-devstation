use super::{demo::*, *};
use crate::executor::{Error, Journal};
use serde_json::Value;
use std::{
    fs,
    os::unix::fs::DirBuilderExt,
    path::PathBuf,
    sync::atomic::{AtomicUsize, Ordering},
};

#[derive(Default)]
struct Probe {
    external: Vec<String>,
    account: bool,
    running: bool,
    ready: bool,
}
impl Probes for Probe {
    fn git(&mut self) -> bool {
        true
    }
    fn python(&mut self) -> bool {
        true
    }
    fn gateway(&mut self) -> Gateway {
        self.external.push("gateway".into());
        Gateway {
            running: self.running,
            ready: self.ready,
            versions_match: false,
        }
    }
    fn room(&mut self) -> bool {
        self.external.push("room".into());
        true
    }
    fn github(&mut self, repo: &str) -> bool {
        self.external.push(repo.into());
        self.account
    }
}
#[test]
fn essential_and_invalid_selections_never_request_accounts() {
    let mut p = Probe::default();
    let r = check("essential", None, &mut p).unwrap();
    assert!(r.base_local);
    assert_eq!(r.checks.len(), 2);
    assert!(check("essential", Some("org/repo"), &mut p).is_none());
    for repo in [
        "",
        "org/../repo",
        "org/.",
        "org/repo?token=secret",
        "host:repo",
        "org/repo\n",
    ] {
        assert!(check("adaptive", Some(repo), &mut p).is_none());
    }
    assert!(p.external.is_empty());
}
#[test]
fn deferred_then_verified_does_not_release_other_dependencies() {
    let mut p = Probe {
        running: true,
        ..Probe::default()
    };
    let r = check("adaptive", None, &mut p).unwrap();
    assert!(r.base_local);
    assert_eq!(r.checks[2].state, State::Deferred);
    assert_eq!(p.external, ["gateway", "room"]);
    assert_eq!(r.checks[4].state, State::ProcessOnly);
    for account in [false, true] {
        p.account = account;
        p.ready = true;
        let r = check("adaptive", Some("hidden/private-canary"), &mut p).unwrap();
        assert_eq!(
            r.checks[2].state,
            if account {
                State::Passed
            } else {
                State::CheckLogin
            }
        );
        assert_eq!(r.checks[4].state, State::ReviewVersions);
        assert_eq!(r.checks.last().unwrap().state, State::NeedsBridge);
        assert!(!serde_json::to_string(&r).unwrap().contains("canary"));
    }
}
struct Temp(PathBuf);
impl Temp {
    fn new() -> Self {
        static N: AtomicUsize = AtomicUsize::new(0);
        let dir = std::env::temp_dir().join(format!(
            "devstation-demo-{}-{}",
            std::process::id(),
            N.fetch_add(1, Ordering::Relaxed)
        ));
        fs::DirBuilder::new().mode(0o700).create(&dir).unwrap();
        Self(dir)
    }
    fn journal(&self) -> Journal {
        Journal::open(&self.0).unwrap()
    }
}
impl Drop for Temp {
    fn drop(&mut self) {
        fs::remove_dir_all(&self.0).unwrap()
    }
}
fn plan() -> Plan {
    Plan {
        run: "run1".into(),
        target: "station".into(),
        revision: "abc".into(),
        provider: "provider-canary".into(),
        node: "24.24.0".into(),
        openclaw: "2026.12.8".into(),
        skills: vec!["implementation".into(), "testing".into()],
    }
}
struct TestBridge {
    calls: usize,
    reads: usize,
    fault: &'static str,
    room: Value,
}
impl TestBridge {
    fn new(fault: &'static str) -> Self {
        Self {
            calls: 0,
            reads: 0,
            fault,
            room: serde_json::from_str(include_str!("room.json")).unwrap(),
        }
    }
    fn result(&self, key: &str) -> Outcome {
        Outcome {
            request: if self.fault == "request" {
                "old".into()
            } else {
                key.into()
            },
            orchestration: "orch".into(),
            session: "orch:run-session:1".into(),
            execution: "task".into(),
            unit: "unit".into(),
            result: match self.fault {
                "running" => ResultCode::Running,
                "failed" => ResultCode::Failed,
                _ => ResultCode::Succeeded,
            },
        }
    }
}
impl Bridge for TestBridge {
    fn capabilities(&mut self, p: &Plan) -> Option<Capabilities> {
        Some(Capabilities {
            gateway_ready: self.fault != "gateway",
            node: if self.fault == "node" {
                "22".into()
            } else {
                p.node.clone()
            },
            openclaw: if self.fault == "openclaw" {
                "old".into()
            } else {
                p.openclaw.clone()
            },
            python_isolated: self.fault != "python",
            bridge_v1: self.fault != "bridge",
            skills: if self.fault == "skills" {
                vec![]
            } else {
                p.skills.clone()
            },
            provider_connected: self.fault != "account",
        })
    }
    fn holder_authorized(&mut self, _: &Plan, _: &str) -> bool {
        self.fault != "holder"
    }
    fn submit_once(&mut self, _: &Plan, key: &str) -> Option<Outcome> {
        self.calls += 1;
        (self.fault != "lost").then(|| self.result(key))
    }
    fn lookup(&mut self, key: &str) -> Option<Outcome> {
        self.reads += 1;
        Some(self.result(key))
    }
    fn snapshot(&mut self) -> Option<Value> {
        Some(self.room.clone())
    }
}
#[test]
fn consent_bound_to_plan_and_account_holder() {
    let t = Temp::new();
    let p = plan();
    let mut b = TestBridge::new("holder");
    for choice in [Decision::Defer, Decision::Decline, Decision::Refresh] {
        assert_eq!(
            verify(&p, choice, &t.journal(), &mut b),
            Ok(State::NeedsConsent)
        );
    }
    let k = p.challenge().unwrap();
    assert_eq!(
        verify(&p, Decision::Approve(&k), &t.journal(), &mut b),
        Err(Error::Denied)
    );
    let mut changed = p.clone();
    changed.target = "elsewhere".into();
    assert_eq!(
        verify(&changed, Decision::Approve(&k), &t.journal(), &mut b),
        Err(Error::Denied)
    );
    assert_eq!((b.calls, b.reads), (0, 0));
}
#[test]
fn unverified_prerequisites_block_submission() {
    let p = plan();
    for fault in [
        "python", "node", "openclaw", "bridge", "skills", "account", "gateway",
    ] {
        let t = Temp::new();
        let mut b = TestBridge::new(fault);
        assert_ne!(
            verify(
                &p,
                Decision::Approve(&p.challenge().unwrap()),
                &t.journal(),
                &mut b
            )
            .unwrap(),
            State::Passed
        );
        assert_eq!(b.calls, 0);
    }
}
#[test]
fn lost_reply_restart_and_repeat_approval_use_only_lookup() {
    let t = Temp::new();
    let mut p = plan();
    let k = p.challenge().unwrap();
    let mut b = TestBridge::new("lost");
    assert_eq!(
        verify(&p, Decision::Approve(&k), &t.journal(), &mut b),
        Ok(State::Waiting)
    );
    for choice in [Decision::Refresh, Decision::Approve(&k)] {
        assert_eq!(verify(&p, choice, &t.journal(), &mut b), Ok(State::Passed));
    }
    p.revision = "new".into();
    assert_eq!(
        verify(
            &p,
            Decision::Approve(&p.challenge().unwrap()),
            &t.journal(),
            &mut b
        ),
        Err(Error::Drift)
    );
    assert_eq!((b.calls, b.reads), (1, 2));
    t.journal().backup().unwrap();
    for file in fs::read_dir(&t.0).unwrap() {
        let data = fs::read(file.unwrap().path()).unwrap();
        assert!(!data.windows(6).any(|s| s == b"canary"))
    }
}
#[test]
fn stale_incomplete_duplicate_or_conflicting_room_never_passes() {
    let t = Temp::new();
    let p = plan();
    let mut b = TestBridge::new("");
    assert_eq!(
        verify(
            &p,
            Decision::Approve(&p.challenge().unwrap()),
            &t.journal(),
            &mut b
        ),
        Ok(State::Passed)
    );
    let orig = b.room.clone();
    for (section, field) in [
        ("operational_sessions", "final_status"),
        ("operational_sessions", "state"),
        ("session_executions", "orchestration_id"),
        ("session_executions", "work_unit_id"),
        ("session_executions", "execution_id"),
        ("session_executions", "operational_session_id"),
        ("session_executions", "status"),
    ] {
        b.room = orig.clone();
        b.room[section][0][field] = "old".into();
        assert_eq!(
            verify(&p, Decision::Refresh, &t.journal(), &mut b),
            Ok(State::Disagreement)
        );
    }
    b.room = orig.clone();
    b.room["session_executions"]
        .as_array_mut()
        .unwrap()
        .push(orig["session_executions"][0].clone());
    assert_eq!(
        verify(&p, Decision::Refresh, &t.journal(), &mut b),
        Ok(State::Disagreement)
    );
    b.room = orig.clone();
    let mut newer = orig["operational_sessions"][0].clone();
    newer["operational_session_id"] = "orch:run-session:2".into();
    b.room["operational_sessions"]
        .as_array_mut()
        .unwrap()
        .push(newer);
    assert_eq!(
        verify(&p, Decision::Refresh, &t.journal(), &mut b),
        Ok(State::Disagreement)
    );
    b.room = orig;
    for (fault, state) in [
        ("request", State::Disagreement),
        ("running", State::Waiting),
        ("failed", State::Failed),
    ] {
        b.fault = fault;
        assert_eq!(
            verify(&p, Decision::Refresh, &t.journal(), &mut b),
            Ok(state)
        );
    }
    assert_eq!(b.calls, 1)
}
