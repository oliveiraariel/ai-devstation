use super::*;
use std::os::unix::fs::PermissionsExt;
#[test]
fn abrupt_child() {
    let Some(dir) = std::env::var_os("DEVSTATION_TEST_EXIT_DIR") else {
        return;
    };
    let mut f = Fixture::new(
        &["gh"],
        if std::env::var_os("DEVSTATION_TEST_RECEIPT").is_some() {
            "exit_after_receipt"
        } else {
            "exit_after_first"
        },
    );
    let p = f.current().unwrap();
    execute(
        &p,
        "restart",
        &p.revision,
        &Journal::open(PathBuf::from(dir).as_path()).unwrap(),
        &mut f,
    )
    .unwrap();
    panic!("expected an abrupt exit");
}
#[test]
fn process_exit_after_receipt_and_after_outcome_never_resends_git() {
    for receipt in [true, false] {
        let dir = Temp::new();
        let mut child = Command::new(std::env::current_exe().unwrap());
        child
            .args(["--exact", "executor::tests::restart::abrupt_child"])
            .env("DEVSTATION_TEST_EXIT_DIR", &dir.0);
        if receipt {
            child.env("DEVSTATION_TEST_RECEIPT", "1");
        }
        assert_eq!(child.status().unwrap().code(), Some(73));
        let mut f = Fixture::new(&["gh"], "");
        let p = f.current().unwrap();
        let j = dir.journal();
        let rows = j.history().unwrap();
        assert_eq!(rows[0].status, "open");
        assert_eq!(rows[0].outcomes.len(), usize::from(!receipt));
        assert_eq!(resume("restart", "bad", &j, &mut f), Err(Error::Denied));
        assert_eq!(
            resume("restart", &p.revision, &j, &mut f),
            Err(Error::Drift)
        );
        f.installed.insert("git".into());
        f.fault = "broken";
        assert_eq!(
            resume("restart", &p.revision, &j, &mut f),
            Err(Error::Drift)
        );
        assert!(f.actions.is_empty());
        f.fault = "";
        let result = resume("restart", &p.revision, &j, &mut f).unwrap();
        assert!(result.passed());
        assert_eq!(resume("restart", &p.revision, &j, &mut f).unwrap(), result);
        assert_eq!(f.actions, ["gh"]);
        assert_eq!(f.prompts, 1);
        assert_eq!(j.history().unwrap()[0].status, "closed");
    }
}
#[test]
fn missing_receipt_blocks_same_and_other_executions() {
    let dir = Temp::new();
    let j = dir.journal();
    let mut f = Fixture::new(&["git"], "");
    let p = f.current().unwrap();
    {
        let guard = j.reserve("lost").unwrap();
        guard.start(&p.revision, &p).unwrap();
        let req = Request::new("lost", &p.revision, &p.plan.steps[0], 1, Operation::Install);
        guard.write(&req.attempt, &req).unwrap();
    }
    assert_eq!(
        resume("lost", &p.revision, &j, &mut f),
        Err(Error::Uncertain)
    );
    assert_eq!(
        execute(&p, "other", &p.revision, &j, &mut f),
        Err(Error::Uncertain)
    );
    f.installed.insert("git".into());
    assert_eq!(
        resume("lost", &p.revision, &j, &mut f),
        Err(Error::Uncertain)
    );
    assert!(f.actions.is_empty());
}
#[test]
fn backup_restore_is_separate_checked_private_and_never_overwrites() {
    let dir = Temp::new();
    let mut f = Fixture::new(&["git"], "");
    assert!(f.run(&dir).passed());
    let j = dir.journal();
    let reference = j.backup().unwrap();
    let src = dir.0.join(reference.split_once('@').unwrap().0);
    assert_eq!(
        fs::metadata(&src).unwrap().permissions().mode() & 0o777,
        0o600
    );
    let p = f.current().unwrap();
    execute(&p, "second", &p.revision, &j, &mut f).unwrap();
    assert_eq!(j.restore(&reference).unwrap().len(), 1);
    assert!(j.restore(&reference).is_err());
    assert_eq!(j.history().unwrap().len(), 2);
    let damaged = j.backup().unwrap();
    fs::write(dir.0.join(damaged.split_once('@').unwrap().0), "broken").unwrap();
    assert!(j.restore(&damaged).is_err());
    assert!(j.restore("../db@foo").is_err());
}
#[test]
fn corrupted_record_and_missing_database_fail_closed() {
    let dir = Temp::new();
    let mut f = Fixture::new(&["git"], "");
    let p = f.current().unwrap();
    f.run(&dir);
    let path = dir.0.join("history.sqlite");
    rusqlite::Connection::open(&path)
        .unwrap()
        .execute(
            "UPDATE ExecutionEvent SET payload='{}' WHERE name='outcome-1'",
            [],
        )
        .unwrap();
    assert!(dir.journal().history().is_err());
    assert_eq!(
        execute(&p, "run1", &p.revision, &dir.journal(), &mut f),
        Err(Error::Storage)
    );
    fs::remove_file(path).unwrap();
    assert!(dir.journal().history().is_err());
    assert_eq!(f.actions, ["git"]);
}
#[test]
fn python_v2_upgrades_in_rust_and_python_validates_both_snapshots() {
    let dir = Temp::new();
    let run = |script: &str| {
        assert!(Command::new("python3")
            .args(["-B", "-c", script])
            .arg(&dir.0)
            .status()
            .unwrap()
            .success())
    };
    run("from migrations import database as m;import sys;from pathlib import Path;p=Path(sys.argv[1])/'history.sqlite';m.migrate(m.connect(p),2);p.chmod(0o600)");
    let mut f = Fixture::new(&["git"], "");
    assert!(f.run(&dir).passed());
    run("from migrations import database as m;import sys;from pathlib import Path;p=Path(sys.argv[1]);assert m.validate(m.connect(p/'before-v2-to-v3.sqlite'))==2;db=m.connect(p/'history.sqlite');assert m.validate(db)==3;assert db.execute('SELECT status FROM ExecutionLog').fetchone()==('closed',)");
}

#[test]
fn real_dpkg_resume_at_last_step_preserves_package_log() {
    for verified in [false, true] {
        let dir = Temp::new();
        let j = dir.journal();
        let mut f = Fixture::new(&["git"], "");
        f.package = Some(Deb::build());
        let p = f.current().unwrap();
        let s = &p.plan.steps[0];
        {
            let guard = j.reserve("dpkg").unwrap();
            guard.start(&p.revision, &p).unwrap();
            let req = Request::new("dpkg", &p.revision, s, 1, Operation::Install);
            guard.write("attempt-1", &req).unwrap();
            assert!(f.authorize(&req));
            let receipt = f.install(&req);
            guard.write("receipt-1", &receipt).unwrap();
            if verified {
                let mut out = Outcome {
                    step: s.id.clone(),
                    state: State::Blocked,
                    receipt: Some(receipt),
                    observed_version: None,
                };
                inspect(&mut f, s, &mut out);
                assert_eq!(out.state, State::Passed);
                guard.write("outcome-1", &out).unwrap();
            }
        }
        let path = f.package.as_ref().unwrap().dir.0.join("test.log");
        let before = fs::read(&path).unwrap();
        assert!(!before.is_empty());
        assert!(resume("dpkg", &p.revision, &dir.journal(), &mut f)
            .unwrap()
            .passed());
        assert_eq!(fs::read(path).unwrap(), before);
        assert_eq!(f.actions, ["git"]);
        assert_eq!(f.checks, usize::from(verified) + 1);
    }
}

#[test]
fn cleanup_requires_current_approval_and_keeps_receipts_and_backup() {
    let dir = Temp::new();
    let j = dir.journal();
    let mut f = Fixture::new(&["git"], "");
    let p = f.current().unwrap();
    let report = f.run(&dir);
    let preview = j.cleanup("run1", None).unwrap();
    assert!(preview.report_bytes > 0 && !preview.removed);
    let key = j.backup().unwrap();
    assert!(matches!(
        j.cleanup("run1", Some(&preview.revision)),
        Err(Error::Drift)
    ));
    let preview = j.cleanup("run1", None).unwrap();
    assert_eq!(preview.protected_backups.len(), 1);
    assert!(j.cleanup("run1", Some(&preview.revision)).unwrap().removed);
    assert!(!dir.0.join("run-run1/report").exists());
    assert_eq!(j.restore(&key).unwrap().len(), 1);
    assert_eq!(
        execute(&p, "run1", &p.revision, &j, &mut f).unwrap(),
        report
    );
    assert_eq!(f.actions, ["git"]);
}

#[test]
fn desktop_reads_existing_history_without_writes_or_private_fields() {
    let dir = Temp::new();
    let path = dir.0.join("history.sqlite");
    assert!(history::recent(&dir.0.join("missing")).unwrap().is_empty());
    assert!(history::recent(&dir.0).unwrap().is_empty());
    assert!(!path.exists());
    let mut fixture = Fixture::new(&["git"], "");
    fixture.run(&dir);
    let before = fs::read(&path).unwrap();
    let records = history::recent(&dir.0).unwrap();
    assert_eq!(records.len(), 1);
    assert_eq!(records[0].status, "closed");
    assert_eq!(records[0].checks, 1);
    assert_eq!(records[0].passed, 1);
    assert_eq!(fs::read(&path).unwrap(), before);
    let json = serde_json::to_value(&records[0]).unwrap();
    assert_eq!(json.as_object().unwrap().len(), 8);
    assert!(json.get("execution").is_none() && json.get("revision").is_none());
    fs::set_permissions(&path, fs::Permissions::from_mode(0o644)).unwrap();
    assert!(history::recent(&dir.0).is_err());
    fs::set_permissions(&path, fs::Permissions::from_mode(0o600)).unwrap();
    fs::write(&path, b"broken").unwrap();
    assert!(history::recent(&dir.0).is_err());
    assert_eq!(fs::read(&path).unwrap(), b"broken");
}

#[test]
fn editor_save_proof_is_required_and_reported_in_history() {
    for (installed, verified, expected) in [
        (false, false, State::Failed),
        (true, false, State::VerificationFailed),
        (true, true, State::Passed),
    ] {
        let dir = Temp::new();
        let j = dir.journal();
        let lock = j.reserve("code-test").unwrap();
        lock.start("revision", &serde_json::json!({"kind":"user-code"}))
            .unwrap();
        let mut notified = false;
        let result = editor::record(
            &lock,
            "code-test",
            "revision",
            |ready| {
                if installed {
                    ready(&serde_json::json!({"version":"1.150.0","existing":verified}))
                }
                if verified {
                    Ok(serde_json::json!({"verified":true}))
                } else {
                    Err("open")
                }
            },
            &mut || notified = true,
        )
        .unwrap();
        assert_eq!(notified, installed);
        assert_eq!(result["verified"], verified);
        drop(lock);
        assert_eq!(j.history().unwrap()[0].outcomes, [expected]);
        let rows = history::recent(&dir.0).unwrap();
        assert_eq!(rows[0].tool, Some("VS Code"));
        assert_eq!(
            rows[0].operation,
            installed.then_some(if verified { "verify" } else { "install" })
        );
        assert_eq!(rows[0].version.as_deref(), installed.then_some("1.150.0"));
    }
}

#[test]
fn legacy_code_is_identified_without_inventing_action_or_version() {
    let dir = Temp::new();
    let j = dir.journal();
    let lock = j.reserve("legacy").unwrap();
    lock.start("r", &serde_json::json!({"kind":"user-code","revision":"r"}))
        .unwrap();
    let outcome = Outcome {
        step: "code".into(),
        state: State::Passed,
        receipt: None,
        observed_version: None,
    };
    lock.write("outcome-1", &outcome).unwrap();
    lock.finish(&Report {
        execution: "legacy".into(),
        revision: "r".into(),
        outcomes: vec![outcome],
    })
    .unwrap();
    drop(lock);
    let rows = history::recent(&dir.0).unwrap();
    assert_eq!(rows[0].tool, Some("VS Code"));
    assert_eq!(rows[0].operation, None);
    assert_eq!(rows[0].version, None);
}
