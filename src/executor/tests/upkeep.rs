use super::*;
use maintenance::{
    node_consumers,
    settings::{Preferences, Problem},
    Action, Kind, Ownership,
};
use std::os::unix::fs::symlink;

fn managed(ids: &[&str], fault: &'static str) -> Fixture {
    let mut f = Fixture::new(ids, fault);
    f.installed.extend(ids.iter().map(|s| s.to_string()));
    f
}
fn review(f: &mut Fixture, kind: Kind, copies: &[CopyInfo]) -> (Preview, Review) {
    let p = f.current().unwrap();
    let r = Review::build(&p, kind, |s| f.maintenance_facts(s), copies).unwrap();
    (p, r)
}
fn prefs(d: &Temp, id: &str) -> (Settings, CopyInfo) {
    let store = Settings::open(&d.0).unwrap();
    store
        .initialize(
            id,
            &Preferences {
                show_details: true,
                notify_updates: false,
            },
        )
        .unwrap();
    let c = store.backup(id).unwrap();
    (store, c)
}
#[test]
fn mixed_update_keeps_current_and_external() {
    let mut f = managed(&["git", "gh", "code"], "external");
    f.outdated.insert("code".into());
    let (p, r) = review(&mut f, Kind::Update, &[]);
    assert_eq!(
        r.lines().iter().map(|l| l.action).collect::<Vec<_>>(),
        [Action::Upgrade, Action::Keep, Action::External]
    );
    let d = Temp::new();
    let report = r
        .execute(&p, "mixed", r.revision(), &d.journal(), &mut f, None)
        .unwrap();
    assert_eq!(
        states(&report),
        [State::Passed, State::Passed, State::Blocked]
    );
    assert_eq!(f.actions, ["code"]);
    assert_eq!(
        review(&mut f, Kind::Update, &[]).1.lines()[0].action,
        Action::Keep
    );
}
#[test]
fn two_reinstalls_one_reset_and_verified_restore() {
    let d = Temp::new();
    let (store, c) = prefs(&d, "git");
    let (_, other) = prefs(&d, "code");
    let before = fs::read(d.0.join("preferences-git.json")).unwrap();
    let mut f = managed(&["git", "code"], "");
    let (p, r) = review(&mut f, Kind::Clean, std::slice::from_ref(&c));
    let plain = review(&mut f, Kind::Clean, &[]).1;
    assert_eq!(
        r.execute(
            &p,
            "mix",
            plain.revision(),
            &d.journal(),
            &mut f,
            Some(&store)
        ),
        Err(Error::Denied)
    );
    let report = r
        .execute(&p, "mix", r.revision(), &d.journal(), &mut f, Some(&store))
        .unwrap();
    assert!(report.passed());
    assert_eq!(f.actions, ["code", "git"]);
    assert_eq!(f.resets, ["git"]);
    assert!(!d.0.join("preferences-git.json").exists());
    store.check(&other).unwrap();
    assert_eq!(store.restore(&c, r.revision()), Err(Problem::Denied));
    store.restore(&c, &c.restore_revision()).unwrap();
    assert_eq!(fs::read(d.0.join("preferences-git.json")).unwrap(), before);
    assert_eq!(
        store.restore(&c, &c.restore_revision()),
        Err(Problem::Occupied)
    );
    assert_eq!(
        r.execute(&p, "mix", r.revision(), &d.journal(), &mut f, Some(&store))
            .unwrap(),
        report
    );
    store.check(&c).unwrap();
    assert_eq!(f.actions.len(), 2);
}
#[test]
fn refusing_cleanup_preserves_preferences() {
    let d = Temp::new();
    let (store, c) = prefs(&d, "git");
    let mut f = managed(&["git"], "refuse_reset");
    let (p, r) = review(&mut f, Kind::Clean, std::slice::from_ref(&c));
    let result = r
        .execute(
            &p,
            "refused",
            r.revision(),
            &d.journal(),
            &mut f,
            Some(&store),
        )
        .unwrap();
    assert_eq!(states(&result), [State::ResetDeclined]);
    store.check(&c).unwrap();
}
#[test]
fn missing_corrupt_changed_or_redirected_data_blocks_before_package_call() {
    for fault in ["missing", "corrupt", "changed", "link"] {
        let d = Temp::new();
        let (store, c) = prefs(&d, "git");
        let path = d.0.join("preferences-git.json");
        let backup = d.0.join(format!("backup-{}.json", c.digest));
        let mut f = managed(&["git"], "");
        let (p, r) = review(&mut f, Kind::Clean, &[c]);
        let new = r#"{"show_details":false,"notify_updates":false}"#;
        match fault {
            "missing" => fs::remove_file(&backup).unwrap(),
            "corrupt" => fs::write(&backup, new).unwrap(),
            "changed" => fs::write(&path, new).unwrap(),
            _ => {
                fs::remove_file(&path).unwrap();
                symlink(&backup, &path).unwrap();
            }
        }
        let result = r
            .execute(
                &p,
                "invalid",
                r.revision(),
                &d.journal(),
                &mut f,
                Some(&store),
            )
            .unwrap();
        assert_eq!(states(&result), [State::BackupBlocked]);
        assert!(f.actions.is_empty());
        assert_eq!(f.prompts, 0);
        assert!(path.exists());
    }
}
#[test]
fn reject_foreign_files_and_nonselected_resets() {
    let d = Temp::new();
    let (store, c) = prefs(&d, "code");
    assert_eq!(store.backup("../git"), Err(Problem::Invalid));
    assert_eq!(store.backup("python3"), Err(Problem::Invalid));
    let mut f = managed(&["git"], "");
    let p = f.current().unwrap();
    assert!(Review::build(&p, Kind::Clean, |s| f.maintenance_facts(s), &[c]).is_err());
}
#[test]
fn system_python_implicit_dependency_and_unknown_owner_cannot_be_reinstalled() {
    let mut f = managed(&["git", "gh", "python3"], "");
    f.roots = vec!["gh".into(), "python3".into()];
    let (p, r) = review(&mut f, Kind::Clean, &[]);
    assert_eq!(
        r.lines().iter().map(|l| l.action).collect::<Vec<_>>(),
        [Action::Keep, Action::Reinstall, Action::Keep]
    );
    let unknown = Review::build(&p, Kind::Clean, |_| Facts::default(), &[]).unwrap();
    assert_eq!(unknown.lines()[1].action, Action::Unknown);
    r.execute(
        &p,
        "only",
        r.revision(),
        &Temp::new().journal(),
        &mut f,
        None,
    )
    .unwrap();
    assert_eq!(f.actions, ["gh"]);
    f.outdated.insert("python3".into());
    assert_eq!(
        review(&mut f, Kind::Update, &[]).1.lines()[2].action,
        Action::Protected
    );
}
#[test]
fn consumer_or_effect_drift_stops_changes() {
    for fault in ["busy", "linked", "additional", "incompatible", "deny"] {
        let mut f = managed(&["git"], fault);
        let (p, r) = review(&mut f, Kind::Clean, &[]);
        let report = r
            .execute(
                &p,
                "test",
                r.revision(),
                &Temp::new().journal(),
                &mut f,
                None,
            )
            .unwrap();
        assert!(!report.passed());
        assert!(f.actions.is_empty());
    }
}
#[test]
fn control_room_still_uses_old_node() {
    use crate::{Installation, Issue, Presence, Service, Tool, Version};
    let old = PathBuf::from("/nvm/24.19/bin/node");
    let new = PathBuf::from("/nvm/24.24/bin/node");
    let mut i = inventory();
    i.tools.push(Tool {
        name: "node",
        presence: Presence::Present,
        issue: None,
        selected: Some(1),
        installations: [&old, &new]
            .into_iter()
            .map(|p| Installation {
                path: p.clone(),
                resolved: p.clone(),
                version: Version::Unknown,
            })
            .collect(),
    });
    let service = |unit, p: &PathBuf| Service {
        unit,
        declared: Ok(p.clone()),
        resolved: Some(p.clone()),
    };
    i.services = vec![
        service("openclaw-gateway.service", &new),
        service("adaptive-control-room.service", &old),
    ];
    let links = node_consumers(&i, &old);
    assert_eq!(links.users, ["adaptive-control-room.service"]);
    assert!(!links.may_offer_removal(Ownership::Managed, true));
    i.services[1].declared = Err(Issue::Denied);
    i.services[1].resolved = None;
    assert!(node_consumers(&i, &old).unknown);
    i.services[1] = service("adaptive-control-room.service", &new);
    let links = node_consumers(&i, &old);
    assert!(!links.may_offer_removal(Ownership::External, true));
    assert!(!links.may_offer_removal(Ownership::Managed, false));
    assert!(links.may_offer_removal(Ownership::Managed, true));
}
#[test]
fn isolated_dpkg_upgrade_reinstall_recovery_preserves_protected_files() {
    let mut d = Deb::build();
    let candidate = d.version.clone();
    d.version = "1".into();
    d.pack();
    d.install();
    assert_eq!(d.installed().as_deref(), Some("1"));
    let root = d.dir.0.join("root");
    let repo = root.join("home/test/project");
    fs::create_dir_all(&repo).unwrap();
    let git = |args: &[&str]| {
        let out = Command::new("/usr/bin/git")
            .env_clear()
            .env("HOME", &repo)
            .env("GIT_CONFIG_NOSYSTEM", "1")
            .env("GIT_ALLOW_PROTOCOL", "")
            .current_dir(&repo)
            .args(args)
            .output()
            .unwrap();
        assert!(out.status.success());
        out.stdout
    };
    git(&["init", "-q", "--template=", "-b", "main"]);
    fs::write(repo.join("tracked"), "saved").unwrap();
    git(&["add", "tracked"]);
    git(&[
        "-c",
        "user.name=Test",
        "-c",
        "user.email=test@example.invalid",
        "commit",
        "-qm",
        "private",
    ]);
    fs::write(repo.join("tracked"), "uncommitted").unwrap();
    let head = git(&["rev-parse", "HEAD"]);
    let diff = git(&["diff"]);
    assert!(!diff.is_empty());
    let protected = [
        "home/test/project/unsaved.rs",
        "home/test/.ssh/key",
        "home/test/.openclaw/credentials",
        "usr/bin/python3",
    ];
    for name in protected {
        let p = root.join(name);
        fs::create_dir_all(p.parent().unwrap()).unwrap();
        fs::write(p, format!("protected-{name}")).unwrap();
    }
    d.version = candidate;
    d.pack();
    let private = Temp::new();
    let (store, c) = prefs(&private, "git");
    let mut f = Fixture::new(&["git"], "");
    f.package = Some(d);
    for (kind, id, copies) in [
        (Kind::Update, "upgrade", vec![]),
        (Kind::Clean, "clean", vec![c.clone()]),
    ] {
        let (p, r) = review(&mut f, kind, &copies);
        assert_eq!(
            r.lines()[0].action,
            if kind == Kind::Update {
                Action::Upgrade
            } else {
                Action::Reinstall
            }
        );
        assert!(r
            .execute(
                &p,
                id,
                r.revision(),
                &private.journal(),
                &mut f,
                Some(&store)
            )
            .unwrap()
            .passed());
        assert_eq!(git(&["rev-parse", "HEAD"]), head);
        assert_eq!(git(&["diff"]), diff);
        for name in protected {
            assert_eq!(
                fs::read_to_string(root.join(name)).unwrap(),
                format!("protected-{name}")
            );
        }
    }
    assert_eq!(f.actions, ["git", "git"]);
    assert_eq!(f.checks, 2);
    store.restore(&c, &c.restore_revision()).unwrap();
    assert_eq!(git(&["rev-parse", "HEAD"]), head);
    assert_eq!(git(&["diff"]), diff);
    for name in protected {
        assert_eq!(
            fs::read_to_string(root.join(name)).unwrap(),
            format!("protected-{name}")
        );
    }
}

#[test]
fn cancelling_after_first_reinstall_stops_before_second() {
    let mut f = managed(&["git", "code"], "after_first");
    let (p, r) = review(&mut f, Kind::Clean, &[]);
    let result = r
        .execute(
            &p,
            "stop",
            r.revision(),
            &Temp::new().journal(),
            &mut f,
            None,
        )
        .unwrap();
    assert_eq!(states(&result), [State::Passed, State::Cancelled]);
    assert_eq!(f.actions, ["code"]);
}
