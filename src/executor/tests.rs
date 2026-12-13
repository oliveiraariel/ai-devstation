use super::*;
use crate::{
    apt::{self, Batch, Offer, Origin, Solver},
    catalog::Catalog,
    planner::{preview, Selection},
    Freshness, Inventory, Platform, Target,
};
use std::{
    fs::{self, DirBuilder},
    os::unix::fs::DirBuilderExt,
    path::PathBuf,
    process::Command,
    sync::atomic::{AtomicUsize, Ordering},
};
fn inventory() -> Inventory {
    Inventory {
        observed_at: UNIX_EPOCH,
        platform: Platform {
            distribution: Some("ubuntu".into()),
            version: Some("24.04".into()),
            architecture: "x86_64".into(),
            desktop: Some("GNOME".into()),
            target: Target::Planned,
            issue: None,
        },
        tools: vec![],
        services: vec![],
        nvm_issue: None,
    }
}
fn offer(name: &str) -> Offer {
    Offer {
        package: name.into(),
        installed: None,
        candidate: "2".into(),
        freshness: Freshness::Unknown,
        origin: Origin {
            repository: "https://example.invalid/private".into(),
            suite_component: "test/main".into(),
            architecture: "amd64".into(),
            priority: 500,
        },
        architecture: "amd64".into(),
        sha256: "a".repeat(64),
        bytes: 12,
        depends: None,
        pre_depends: None,
        conflicts: None,
        breaks: None,
    }
}
struct Temp(PathBuf);
impl Temp {
    fn new() -> Self {
        static NEXT: AtomicUsize = AtomicUsize::new(0);
        let dir = std::env::temp_dir().join(format!(
            "devstation-run-{}-{}",
            std::process::id(),
            NEXT.fetch_add(1, Ordering::Relaxed)
        ));
        DirBuilder::new().mode(0o700).create(&dir).unwrap();
        Self(dir)
    }
    fn journal(&self) -> Journal {
        Journal::open(&self.0).unwrap()
    }
}
impl Drop for Temp {
    fn drop(&mut self) {
        fs::remove_dir_all(&self.0).unwrap();
    }
}
#[derive(Default)]
struct Fixture {
    roots: Vec<String>,
    installed: HashSet<String>,
    actions: Vec<String>,
    prompts: usize,
    checks: usize,
    fault: &'static str,
    guided: bool,
    package: Option<Deb>,
    outdated: HashSet<String>,
    resets: Vec<String>,
}
impl Fixture {
    fn new(roots: &[&str], fault: &'static str) -> Self {
        Self {
            roots: roots.iter().map(|s| s.to_string()).collect(),
            fault,
            ..Self::default()
        }
    }
    fn run(&mut self, dir: &Temp) -> Report {
        let p = self.current().unwrap();
        execute(&p, "run1", &p.revision, &dir.journal(), self).unwrap()
    }
}
impl Solver for Fixture {
    fn solve(&self, names: &[&str]) -> Result<Batch, apt::Error> {
        let mut requested = vec![];
        let mut changes = vec![];
        for name in names {
            let mut o = offer(name);
            if let Some(d) = &self.package {
                o.candidate = d.version.clone();
                o.sha256 = d.sha.clone();
                o.bytes = fs::metadata(d.archive()).unwrap().len();
            }
            if self.fault == "drift" && self.prompts > 0 {
                o.origin.priority = 99
            }
            let installed = match &self.package {
                Some(d) => d.installed(),
                None if self.outdated.contains(*name) => Some("1".into()),
                None => self.installed.contains(*name).then(|| o.candidate.clone()),
            };
            if installed.as_ref().is_some_and(|v| v != &o.candidate) {
                o.installed = installed;
                o.freshness = Freshness::Outdated;
                changes.push(o.clone());
            } else if installed.is_some() {
                if self.fault == "new_origin" {
                    o.origin.priority = 100;
                }
                o.installed = Some(o.candidate.clone());
                o.freshness = Freshness::Same;
            } else {
                changes.push(o.clone())
            }
            requested.push(o);
        }
        if self.fault == "extra" {
            changes.push(offer("unplanned"))
        }
        Ok(Batch { requested, changes })
    }
}
impl Backend for Fixture {
    fn current(&mut self) -> Result<Preview, Error> {
        preview(
            &Catalog::builtin(),
            &inventory(),
            Selection::Items(self.roots.clone()),
            if self.guided {
                Mode::Guided
            } else {
                Mode::Automatic
            },
            self,
        )
        .map_err(|_| Error::Invalid)
    }
    fn trusted(&mut self, s: &Step) -> bool {
        self.fault != "untrusted"
            && self
                .package
                .as_ref()
                .is_none_or(|d| s.item == "git" && d.digest() == s.package.as_ref().unwrap().sha256)
    }
    fn cancelled(&self) -> bool {
        if self.fault == "exit_after_first" && !self.actions.is_empty() {
            std::process::exit(73)
        }
        (self.fault == "cancel" && self.prompts > 0)
            || (self.fault == "after_first" && !self.actions.is_empty())
    }
    fn authorize(&mut self, r: &Request) -> bool {
        self.prompts += 1;
        let raw = serde_json::to_string(r).unwrap();
        assert_eq!(serde_json::from_str::<Request>(&raw).unwrap(), *r);
        self.fault != "deny"
    }
    fn maintenance_facts(&mut self, s: &Step) -> Facts {
        use maintenance::Ownership;
        Facts {
            ownership: if self.fault == "external" && s.item == "gh" {
                Ownership::External
            } else {
                Ownership::Managed
            },
            compatible_candidate: self.fault != "incompatible",
            consumers_clear: self.fault != "busy" && !(self.fault == "linked" && self.prompts > 0),
        }
    }
    fn maintenance_allowed(&mut self, req: &Request) -> bool {
        matches!(req.operation, Operation::Upgrade | Operation::Reinstall)
            && self.fault != "additional"
    }
    fn maintain(&mut self, r: &Request) -> Receipt {
        self.outdated.remove(&r.item);
        self.install(r)
    }
    fn authorize_reset(&mut self, r: &Request, c: &CopyInfo) -> bool {
        assert_eq!(r.item, c.item);
        assert_eq!(r.operation, Operation::Reinstall);
        self.resets.push(c.item.clone());
        self.fault != "refuse_reset"
    }
    fn install(&mut self, r: &Request) -> Receipt {
        self.actions.push(r.item.clone());
        if self.fault == "failure" && r.item == "code" {
            return r.receipt(ResultCode::Failed);
        }
        if let Some(d) = &self.package {
            assert_eq!(r.item, "git");
            d.install();
        }
        self.installed.insert(r.item.clone());
        let mut receipt = r.receipt(ResultCode::Completed);
        if self.fault == "stale" {
            receipt.digest = "old".into()
        }
        receipt
    }
    fn verify(&mut self, _s: &Step) -> Option<Evidence> {
        if self.fault == "exit_after_receipt" {
            std::process::exit(73)
        }
        self.checks += 1;
        if let Some(d) = &self.package {
            return Some(d.check());
        }
        Some(Evidence {
            version: if self.fault == "version" { "9" } else { "2" }.into(),
            functional: self.fault != "broken",
        })
    }
}
fn states(r: &Report) -> Vec<State> {
    r.outcomes.iter().map(|o| o.state).collect()
}

#[test]
fn denied_once_blocks_dependents_and_replays_receipt() {
    let dir = Temp::new();
    let mut f = Fixture::new(&["gh"], "deny");
    let r = f.run(&dir);
    assert_eq!(states(&r), [State::Denied, State::Dependency]);
    assert_eq!(f.run(&dir), r);
    assert_eq!(f.prompts, 1);
    assert!(f.actions.is_empty());
}
#[test]
fn independent_install_can_follow_known_failure() {
    let mut f = Fixture::new(&["code", "git"], "failure");
    let r = f.run(&Temp::new());
    assert_eq!(states(&r), [State::Failed, State::Passed]);
    assert!(!r.passed());
    assert_eq!(f.actions, ["code", "git"]);
    assert_eq!(f.checks, 1);
}
#[test]
fn only_verified_dependencies_unlock_following_steps() {
    let mut f = Fixture::new(&["gh"], "broken");
    let r = f.run(&Temp::new());
    assert_eq!(states(&r), [State::VerificationFailed, State::Dependency]);
    assert_eq!(f.actions, ["git"]);
    let mut f = Fixture::new(&["gh"], "");
    assert!(f.run(&Temp::new()).passed());
    assert_eq!(f.actions, ["git", "gh"]);
}
#[test]
fn editor_open_failure_keeps_receipt_but_never_passes() {
    let mut f = Fixture::new(&["code"], "broken");
    let r = f.run(&Temp::new());
    assert_eq!(
        r.outcomes[0].receipt.as_ref().unwrap().result,
        ResultCode::Completed
    );
    assert_eq!(states(&r), [State::VerificationFailed]);
    assert!(!r.passed());
}
#[test]
fn compatible_editor_is_checked_without_install_or_authorization() {
    let mut f = Fixture::new(&["code"], "");
    f.installed.insert("code".into());
    assert!(f.run(&Temp::new()).passed());
    assert_eq!((f.actions.len(), f.prompts, f.checks), (0, 0, 1));
}
#[test]
fn manual_completion_requires_fresh_plan_and_verification() {
    let mut f = Fixture::new(&["git"], "");
    f.guided = true;
    let dir = Temp::new();
    let p = f.current().unwrap();
    assert_eq!(states(&f.run(&dir)), [State::Manual]);
    f.installed.insert("git".into());
    assert_eq!(
        execute(&p, "new", &p.revision, &dir.journal(), &mut f),
        Err(Error::Drift)
    );
    let p = f.current().unwrap();
    assert!(execute(&p, "new", &p.revision, &dir.journal(), &mut f)
        .unwrap()
        .passed());
    assert!(f.actions.is_empty());
}
#[test]
fn stop_before_unapproved_effect() {
    for (fault, expected) in [
        ("untrusted", State::Untrusted),
        ("extra", State::Blocked),
        ("cancel", State::Cancelled),
        ("drift", State::Drift),
    ] {
        let mut f = Fixture::new(&["git"], fault);
        assert_eq!(states(&f.run(&Temp::new())), [expected]);
        assert!(f.actions.is_empty());
    }
}
#[test]
fn stale_receipt_stops_other_actions_and_blocks_new_writes() {
    let dir = Temp::new();
    let mut f = Fixture::new(&["code", "git"], "stale");
    assert_eq!(states(&f.run(&dir)), [State::Uncertain, State::Paused]);
    let p = f.current().unwrap();
    assert_eq!(
        execute(&p, "other", &p.revision, &dir.journal(), &mut f),
        Err(Error::Uncertain)
    );
    assert_eq!(f.actions, ["code"]);
}
#[test]
fn version_mismatch_pauses() {
    let mut f = Fixture::new(&["code", "git"], "version");
    assert_eq!(
        states(&f.run(&Temp::new())),
        [State::VersionMismatch, State::Paused]
    );
}
#[test]
fn reservation_confirmation_and_request_identity() {
    let dir = Temp::new();
    let j = dir.journal();
    let mut f = Fixture::new(&["git"], "");
    let p = f.current().unwrap();
    assert_eq!(execute(&p, "bad", "", &j, &mut f), Err(Error::Denied));
    assert_eq!(
        execute(&p, "../bad", &p.revision, &j, &mut f),
        Err(Error::Invalid)
    );
    let lock = j.reserve("a").unwrap();
    assert_eq!(
        execute(&p, "run1", &p.revision, &j, &mut f),
        Err(Error::Busy)
    );
    drop(lock);
    let first = f.run(&dir);
    assert_eq!(execute(&p, "run1", &p.revision, &j, &mut f).unwrap(), first);
    let after = f.current().unwrap();
    assert_eq!(
        execute(&after, "run1", &after.revision, &j, &mut f),
        Err(Error::Drift)
    );
    assert_eq!(f.actions, ["git"]);
}
#[test]
fn interrupted_journal_is_not_retried() {
    let dir = Temp::new();
    let j = dir.journal();
    let mut f = Fixture::new(&["git"], "");
    let p = f.current().unwrap();
    j.reserve("lost").unwrap().start(&p.revision, &p).unwrap();
    assert_eq!(
        execute(&p, "lost", &p.revision, &j, &mut f),
        Err(Error::Uncertain)
    );
    assert!(f.actions.is_empty());
}

struct Deb {
    dir: Temp,
    version: String,
    sha: String,
}
impl Deb {
    fn archive(&self) -> PathBuf {
        self.dir.0.join("git.deb")
    }
    fn digest(&self) -> String {
        use sha2::{Digest, Sha256};
        format!("{:x}", Sha256::digest(fs::read(self.archive()).unwrap()))
    }
    fn build() -> Self {
        let mut d = Self {
            dir: Temp::new(),
            version: verify::git_commit().unwrap(),
            sha: String::new(),
        };
        d.pack();
        d
    }
    fn pack(&mut self) {
        let d = self;
        let path = &d.dir.0;
        for sub in [
            "root/var/lib/dpkg/info",
            "root/var/lib/dpkg/updates",
            "root/var/lib/dpkg/triggers",
            "pkg/usr/bin",
            "pkg/DEBIAN",
        ] {
            fs::create_dir_all(path.join(sub)).unwrap();
        }
        let status = path.join("root/var/lib/dpkg/status");
        if !status.exists() {
            fs::write(status, "").unwrap();
        }
        fs::copy("/usr/bin/git", path.join("pkg/usr/bin/git")).unwrap();
        fs::write(path.join("pkg/DEBIAN/control"),format!("Package: git\nVersion: {}\nArchitecture: amd64\nMaintainer: Test <test@example.invalid>\nDescription: disposable Git check\n",d.version)).unwrap();
        let build = Command::new("/usr/bin/dpkg-deb")
            .env_clear()
            .env("PATH", "/usr/bin:/bin")
            .current_dir(path)
            .args(["-Znone", "--build", "pkg", "git.deb"])
            .output()
            .unwrap();
        assert!(build.status.success());
        d.sha = d.digest();
    }
    fn install(&self) {
        let path = &self.dir.0;
        assert_eq!(self.digest(), self.sha);
        let status = Command::new("/usr/bin/dpkg")
            .env_clear()
            .env("PATH", "/usr/sbin:/usr/bin:/sbin:/bin")
            .current_dir(path)
            .arg(format!("--root={}", path.join("root").display()))
            .arg(format!("--log={}", path.join("test.log").display()))
            .args(["--force-not-root", "--install", "git.deb"])
            .output()
            .unwrap();
        assert!(status.status.success(), "isolated dpkg failed");
    }
    fn installed(&self) -> Option<String> {
        let root = self.dir.0.join("root");
        let data = Command::new("/usr/bin/dpkg-query")
            .env_clear()
            .arg(format!(
                "--admindir={}",
                root.join("var/lib/dpkg").display()
            ))
            .args(["-W", "-f=${Status} ${Version}", "git"])
            .output()
            .unwrap();
        if data.status.code() == Some(1) && data.stdout.is_empty() {
            return None;
        }
        assert!(data.status.success());
        let version = String::from_utf8(data.stdout)
            .unwrap()
            .strip_prefix("install ok installed ")
            .unwrap()
            .to_string();
        Some(version)
    }
    fn check(&self) -> Evidence {
        let root = self.dir.0.join("root");
        let version = self.installed().unwrap();
        Evidence {
            functional: verify::git_at(&root.join("usr/bin/git")).unwrap() == version,
            version,
        }
    }
}
#[test]
fn real_dpkg_in_private_root_then_real_git_commit() {
    let mut f = Fixture::new(&["git"], "");
    f.package = Some(Deb::build());
    let dir = Temp::new();
    let p = f.current().unwrap();
    let r = f.run(&dir);
    assert!(r.passed());
    let stored = execute(&p, "run1", &p.revision, &dir.journal(), &mut f).unwrap();
    assert_eq!(r, stored);
    assert_eq!(f.actions, ["git"]);
    assert_eq!(f.checks, 1);
}

#[test]
fn dbus_binary_receipt_roundtrip() {
    use std::{io::Write, process::Stdio};
    let mut f = Fixture::new(&["git"], "");
    let p = f.current().unwrap();
    for op in [Operation::Install, Operation::Upgrade, Operation::Reinstall] {
        let req = Request::new("wire", &p.revision, &p.plan.steps[0], 1, op);
        let mut proc = Command::new("/usr/bin/timeout")
            .args([
                "10",
                "/usr/bin/python3",
                "-IB",
                "docs/engineering/contracts/bus.py",
            ])
            .env_clear()
            .env("PATH", "/usr/bin:/bin")
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .spawn()
            .unwrap();
        proc.stdin
            .take()
            .unwrap()
            .write_all(&serde_json::to_vec(&req).unwrap())
            .unwrap();
        let result = proc.wait_with_output().unwrap();
        assert!(result.status.success());
        let r: Receipt = serde_json::from_slice(&result.stdout).unwrap();
        assert_eq!(r.attempt, req.attempt);
        assert_eq!(r.digest, req.digest);
        assert_eq!(r.result, ResultCode::Denied);
        assert!(r.timestamp > 0);
        let mut raw = serde_json::to_value(req).unwrap();
        raw["operation"] = serde_json::json!("apt.remove");
        assert!(serde_json::from_value::<Request>(raw.clone()).is_err());
        raw["operation"] = serde_json::json!("apt.install");
        raw["command"] = serde_json::json!("invalid");
        assert!(serde_json::from_value::<Request>(raw).is_err());
    }
}

#[test]
fn post_install_source_change_never_counts_as_ready() {
    let mut f = Fixture::new(&["git"], "new_origin");
    let r = f.run(&Temp::new());
    assert_eq!(states(&r), [State::Uncertain]);
    assert_eq!(f.checks, 0);
}

#[test]
fn malformed_history_fails_without_repeating_the_effect() {
    let mut f = Fixture::new(&["git"], "");
    let dir = Temp::new();
    let p = f.current().unwrap();
    assert!(f.run(&dir).passed());
    fs::write(dir.0.join("run-run1/report"), "{").unwrap();
    assert_eq!(
        execute(&p, "run1", &p.revision, &dir.journal(), &mut f),
        Err(Error::Storage)
    );
    assert_eq!(f.actions, ["git"]);
}

mod restart;
mod upkeep;
