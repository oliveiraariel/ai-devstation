use ai_devstation::{
    apt::{self, Batch, Offer, Origin, Solver},
    catalog::Catalog,
    planner::*,
    *,
};
use std::time::UNIX_EPOCH;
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
struct Fake(fn(&mut Batch) -> Result<(), apt::Error>);
impl Solver for Fake {
    fn solve(&self, names: &[&str]) -> Result<Batch, apt::Error> {
        let requested = names.iter().map(|n| offer(n)).collect::<Vec<_>>();
        let mut batch = Batch {
            changes: requested.clone(),
            requested,
        };
        (self.0)(&mut batch)?;
        Ok(batch)
    }
}
const NORMAL: Fake = Fake(|_| Ok(()));
const NEVER: Fake = Fake(|_| panic!("unnecessary solver call"));
fn items(ids: &[&str]) -> Selection {
    Selection::Items(ids.iter().map(|x| x.to_string()).collect())
}
fn plan(selection: Selection, solver: &dyn Solver) -> Result<Preview, Error> {
    preview(
        &Catalog::builtin(),
        &inventory(),
        selection,
        Mode::Guided,
        solver,
    )
}
#[test]
fn editor_has_no_unrelated_effects() {
    let p = plan(items(&["code"]), &NORMAL).unwrap();
    assert_eq!(p.plan.steps.len(), 1);
    assert_eq!(p.plan.impacts.len(), 1);
    let step = &p.plan.steps[0];
    assert_eq!(step.effect, Effect::Install);
    assert_eq!(step.blocked, [Block::SourceUnverified]);
    assert_eq!(step.check, "open_sample");
    assert_eq!(step.removal, Removal::None);
    assert!(p.plan.profile.is_none());
}
#[test]
fn dependencies_are_unique_and_recomputed() {
    let both = plan(items(&["gh", "skills"]), &NORMAL).unwrap();
    let one = plan(items(&["gh"]), &NORMAL).unwrap();
    assert_eq!(both, plan(items(&["skills", "gh"]), &NORMAL).unwrap());
    assert_eq!(
        both.plan.steps.iter().filter(|s| s.item == "git").count(),
        1
    );
    assert_eq!(
        one.plan
            .steps
            .iter()
            .map(|s| s.item.as_str())
            .collect::<Vec<_>>(),
        ["git", "gh"]
    );
    assert_eq!(one.compare(&both), Err(Error::Drift));
}
#[test]
fn adaptive_orders_and_marks_unimplemented_providers() {
    let p = plan(Selection::Profile("adaptive".into()), &NORMAL).unwrap();
    assert_eq!(p.plan.steps.len(), 12);
    let mut done = std::collections::HashSet::new();
    for s in p.plan.steps {
        assert!(s.dependencies.iter().all(|d| done.contains(d)));
        assert_ne!(s.item, "code");
        if s.item == "gateway" {
            assert_eq!(s.blocked, [Block::Provider]);
        }
        assert!(done.insert(s.item));
    }
}
#[test]
fn invalid_selection_never_calls_solver() {
    for s in [
        items(&[]),
        items(&["git", "git"]),
        items(&["git", "bogus"]),
        Selection::Profile("bogus".into()),
    ] {
        assert!(matches!(plan(s, &NEVER), Err(Error::Selection(_))));
    }
}
#[test]
fn conflicts_removal_and_inconsistent_response_fail_closed() {
    for f in [
        Fake(|_| Err(apt::Error::SolverFailed)),
        Fake(|_| Err(apt::Error::RemovalRequired)),
        Fake(|b| {
            b.changes.clear();
            Ok(())
        }),
        Fake(|b| {
            b.changes[0].candidate = "1".into();
            Ok(())
        }),
        Fake(|b| {
            b.changes.push(b.changes[0].clone());
            Ok(())
        }),
    ] {
        assert!(plan(items(&["git", "gh"]), &f).is_err());
    }
}
#[test]
fn extra_effect_is_visible_and_blocks() {
    let p = plan(
        items(&["git"]),
        &Fake(|b| {
            b.changes.insert(0, offer("libextra"));
            Ok(())
        }),
    )
    .unwrap();
    assert_eq!(p.plan.impacts[0].name, "libextra");
    assert!(p.plan.steps[0].blocked.contains(&Block::AdditionalImpact));
}
#[test]
fn keep_and_upgrade_are_distinct() {
    let p = plan(
        items(&["git", "code"]),
        &Fake(|b| {
            b.requested[0].installed = Some("2".into());
            b.requested[0].freshness = Freshness::Same;
            b.requested[1].installed = Some("1".into());
            b.requested[1].freshness = Freshness::Outdated;
            b.changes = vec![b.requested[1].clone()];
            Ok(())
        }),
    )
    .unwrap();
    assert_eq!(p.plan.steps[0].effect, Effect::Keep);
    assert_eq!(p.plan.steps[1].effect, Effect::Upgrade);
}
#[test]
fn drift_in_source_version_metadata_and_mode() {
    let p = plan(items(&["git"]), &NORMAL).unwrap();
    for f in [
        Fake(|b| {
            b.requested[0].origin.priority += 1;
            b.changes = b.requested.clone();
            Ok(())
        }),
        Fake(|b| {
            b.requested[0].candidate = "3".into();
            b.changes = b.requested.clone();
            Ok(())
        }),
        Fake(|b| {
            b.requested[0].depends = Some("extra".into());
            b.changes = b.requested.clone();
            Ok(())
        }),
    ] {
        assert_ne!(p.revision, plan(items(&["git"]), &f).unwrap().revision);
    }
    let other = preview(
        &Catalog::builtin(),
        &inventory(),
        items(&["git"]),
        Mode::Automatic,
        &NORMAL,
    )
    .unwrap();
    assert_ne!(p.revision, other.revision);
}
#[test]
fn unknown_platform_and_missing_repository_are_not_installations() {
    let mut i = inventory();
    i.platform.target = Target::Unknown;
    let p = preview(
        &Catalog::builtin(),
        &i,
        items(&["git"]),
        Mode::Guided,
        &NEVER,
    )
    .unwrap();
    assert_eq!(p.plan.steps[0].blocked, [Block::Platform]);
    let p = plan(items(&["code"]), &Fake(|_| Err(apt::Error::NotIndexed))).unwrap();
    assert_eq!(p.plan.steps[0].effect, Effect::Unknown);
    assert_eq!(p.plan.steps[0].blocked, [Block::Incomplete]);
}
#[test]
fn inventory_mismatch_has_no_raw_paths() {
    let mut i = inventory();
    i.tools.push(Tool {
        name: "git",
        presence: Presence::Present,
        selected: Some(0),
        issue: None,
        installations: vec![Installation {
            path: "/private/git".into(),
            resolved: "/private/git".into(),
            version: Version::Package("9".into()),
        }],
    });
    let p = preview(
        &Catalog::builtin(),
        &i,
        items(&["git"]),
        Mode::Guided,
        &NORMAL,
    )
    .unwrap();
    assert!(p.plan.steps[0].blocked.contains(&Block::InventoryMismatch));
    assert!(!serde_json::to_string(&p).unwrap().contains("private"));
}
#[test]
fn typed_roundtrip_rejects_extra_actions_and_detects_tampering() {
    let p = plan(items(&["code"]), &NORMAL).unwrap();
    let bytes = serde_json::to_vec(&p).unwrap();
    let mut back: Preview = serde_json::from_slice(&bytes).unwrap();
    p.compare(&back).unwrap();
    back.plan.steps[0].check.clear();
    assert_eq!(back.compare(&p), Err(Error::Drift));
    let mut json = serde_json::to_value(&p).unwrap();
    json["plan"]["steps"][0]["command"] = serde_json::json!("ignored");
    assert!(serde_json::from_value::<Preview>(json).is_err());
}
