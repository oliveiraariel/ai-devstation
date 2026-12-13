use super::*;
use std::{
    os::unix::fs::{symlink, DirBuilderExt, PermissionsExt},
    sync::atomic::{AtomicUsize, Ordering},
};
use Decision::*;
use Setting::*;

struct Lab(Session);
impl Drop for Lab {
    fn drop(&mut self) {
        fs::remove_dir_all(&self.0.home).unwrap()
    }
}
impl Lab {
    fn new(mint: bool) -> Self {
        static NEXT: AtomicUsize = AtomicUsize::new(0);
        let home = env::temp_dir().join(format!(
            "devstation área-{}-{}",
            std::process::id(),
            NEXT.fetch_add(1, Ordering::Relaxed)
        ));
        fs::DirBuilder::new().mode(0o700).create(&home).unwrap();
        let config = home.join(".config");
        for sub in [".config/environment.d", ".local/bin", ".nvm"] {
            fs::DirBuilder::new()
                .recursive(true)
                .mode(0o700)
                .create(home.join(sub))
                .unwrap()
        }
        fs::write(home.join(".nvm/nvm.sh"), "not sourced").unwrap();
        let tool = home.join(".local/bin/openclaw");
        fs::write(&tool, "do not execute").unwrap();
        fs::set_permissions(tool, fs::Permissions::from_mode(0o700)).unwrap();
        let uid = fs::metadata(&home).unwrap().uid();
        let (d, v, desktop) = if mint {
            ("linuxmint", "22.3", "X-Cinnamon")
        } else {
            ("ubuntu", "24.04", "ubuntu:GNOME")
        };
        Self(Session {
            home,
            config,
            platform: Platform {
                distribution: Some(d.into()),
                version: Some(v.into()),
                architecture: "x86_64".into(),
                desktop: Some(desktop.into()),
                target: Target::Planned,
                issue: None,
            },
            path: "/opt/local-test:/usr/bin:/bin".into(),
            nvm: None,
            uid,
        })
    }
    fn file(&self, s: Setting) -> PathBuf {
        self.0.config.join("environment.d").join(s.file())
    }
    fn preview(&self, s: Setting, undo: bool) -> Review {
        self.0.review("adaptive", s, undo).unwrap()
    }
    fn apply(&self, s: Setting, undo: bool) -> Review {
        let review = self.preview(s, undo);
        self.0
            .commit("adaptive", s, undo, &review.revision)
            .unwrap()
    }
}

#[test]
fn real_generator_path_for_both_desktops() {
    for mint in [false, true] {
        let lab = Lab::new(mint);
        let other = lab.0.config.join("environment.d/10-existing.conf");
        fs::write(&other, "PATH=/opt/other:${PATH}\n").unwrap();
        let original = lab.0.generated(LocalBin).unwrap();
        assert!(original.starts_with("/opt/other:"));
        assert_eq!(lab.preview(LocalBin, false).decision, Add);
        assert!(!lab.file(LocalBin).exists());
        let review = lab.apply(LocalBin, false);
        assert!(review.new_session);
        let expected = format!("{}:{}", original, lab.0.target(LocalBin).display());
        assert_eq!(lab.0.generated(LocalBin).unwrap(), expected);
        assert_eq!(lab.apply(LocalBin, false).decision, AlreadyManaged);
        assert_eq!(lab.0.generated(LocalBin).unwrap(), expected);
        assert_eq!(lab.apply(LocalBin, true).decision, Undo);
        assert_eq!(lab.0.generated(LocalBin).unwrap(), original);
        assert_eq!(lab.apply(LocalBin, true).decision, NothingToUndo);
        assert_eq!(
            fs::read_to_string(&other).unwrap(),
            "PATH=/opt/other:${PATH}\n"
        );
    }
}
#[test]
fn nvm_is_optional_and_does_not_override_existing_values() {
    let mut lab = Lab::new(true);
    assert_eq!(
        lab.0.review("essential", NvmDir, false).unwrap().decision,
        NotRequired
    );
    assert_eq!(
        lab.0.review("openclaw", NvmDir, false).unwrap().decision,
        Add
    );
    lab.0.nvm = Some("/custom/nvm".into());
    assert_eq!(lab.preview(NvmDir, false).decision, Conflict);
    lab.0.nvm = None;
    lab.apply(NvmDir, false);
    assert_eq!(
        lab.0.generated(NvmDir).unwrap(),
        lab.0.target(NvmDir).to_str().unwrap()
    );
    assert_eq!(lab.apply(NvmDir, false).decision, AlreadyManaged);
    lab.apply(NvmDir, true);
    assert_eq!(lab.0.generated(NvmDir).unwrap(), "");
    fs::remove_file(lab.0.home.join(".nvm/nvm.sh")).unwrap();
    assert_eq!(lab.preview(NvmDir, false).decision, NotRequired);
}
#[test]
fn no_change_on_outside_or_unknown_platform() {
    let mut lab = Lab::new(false);
    for t in [Target::Unknown, Target::Outside] {
        lab.0.platform.target = t;
        let r = lab.preview(LocalBin, false);
        assert_eq!(r.decision, OutsideTarget);
        assert_eq!(
            lab.0.commit("adaptive", LocalBin, false, &r.revision),
            Err(Error::Denied)
        );
    }
    assert!(!lab.file(LocalBin).exists());
    assert!(lab.0.review("code", LocalBin, false).is_err());
}
#[test]
fn changed_input_invalidates_confirmation_and_json_hides_values() {
    let mut lab = Lab::new(true);
    let review = lab.preview(LocalBin, false);
    lab.0.path.push_str(":/secret-marker");
    assert_eq!(
        lab.0.commit("adaptive", LocalBin, false, &review.revision),
        Err(Error::Drift)
    );
    let json = serde_json::to_string(&lab.preview(LocalBin, false)).unwrap();
    assert!(!json.contains("secret-marker") && !json.contains("devstation área"));
    assert!(!lab.file(LocalBin).exists());
}
#[test]
fn existing_path_or_unrelated_profile_is_preserved() {
    let mut lab = Lab::new(false);
    assert_eq!(
        lab.0.review("essential", LocalBin, false).unwrap().decision,
        NotRequired
    );
    lab.0
        .path
        .push_str(&format!(":{}/", lab.0.target(LocalBin).display()));
    assert_eq!(lab.apply(LocalBin, false).decision, AlreadyPresent);
    assert_eq!(lab.apply(LocalBin, true).decision, NothingToUndo);
    assert!(!lab.file(LocalBin).exists());
}
#[test]
fn cannot_adopt_existing_file_or_remove_a_replacement() {
    let lab = Lab::new(true);
    let file = lab.file(LocalBin);
    fs::write(&file, LocalBin.content()).unwrap();
    assert_eq!(lab.preview(LocalBin, true).decision, Conflict);
    fs::remove_file(&file).unwrap();
    lab.apply(LocalBin, false);
    let undo = lab.preview(LocalBin, true);
    fs::remove_file(&file).unwrap();
    fs::write(&file, "PATH=/custom\n").unwrap();
    assert_eq!(
        lab.0.commit("adaptive", LocalBin, true, &undo.revision),
        Err(Error::Drift)
    );
    assert_eq!(fs::read_to_string(file).unwrap(), "PATH=/custom\n");
}
#[test]
fn symlinks_insecure_directories_and_relative_paths_are_rejected() {
    let mut lab = Lab::new(true);
    symlink(lab.0.home.join(".nvm/nvm.sh"), lab.file(LocalBin)).unwrap();
    assert_eq!(lab.preview(LocalBin, false).decision, Conflict);
    fs::remove_file(lab.file(LocalBin)).unwrap();
    fs::set_permissions(lab.0.target(LocalBin), fs::Permissions::from_mode(0o777)).unwrap();
    assert_eq!(lab.preview(LocalBin, false).decision, Unsafe);
    lab.0.path.push_str(":.");
    assert_eq!(lab.preview(NvmDir, false).decision, Unsafe);
}
#[test]
fn concurrent_writer_blocked_and_tampered_record_refused() {
    let lab = Lab::new(false);
    let files = Files::new(&lab.0, LocalBin);
    let lock = files.lock().unwrap();
    let r = lab.preview(LocalBin, false);
    assert_eq!(
        lab.0.commit("adaptive", LocalBin, false, &r.revision),
        Err(Error::Busy)
    );
    drop(lock);
    lab.apply(LocalBin, false);
    fs::write(lab.file(LocalBin), "personal change").unwrap();
    assert_eq!(lab.preview(LocalBin, true).decision, Conflict);
}
#[test]
fn no_automatic_application_for_unused_directories() {
    let lab = Lab::new(true);
    fs::remove_file(lab.0.target(LocalBin).join("openclaw")).unwrap();
    assert_eq!(lab.preview(LocalBin, false).decision, NotRequired);
}

#[test]
fn later_override_triggers_rollback_without_editing_user_config() {
    let lab = Lab::new(true);
    let override_file = lab.0.config.join("environment.d/99-other.conf");
    fs::write(&override_file, "PATH=/opt/explicit:/usr/bin\n").unwrap();
    let p = lab.preview(LocalBin, false);
    assert_eq!(p.decision, Add);
    assert_eq!(
        lab.0.commit("adaptive", LocalBin, false, &p.revision),
        Err(Error::Verification)
    );
    assert!(!lab.file(LocalBin).exists());
    assert_eq!(lab.0.generated(LocalBin).unwrap(), "/opt/explicit:/usr/bin");
}
#[test]
fn undo_does_not_depend_on_tool_still_being_installed() {
    let lab = Lab::new(true);
    lab.apply(LocalBin, false);
    let p = lab.preview(LocalBin, true);
    fs::remove_file(lab.0.target(LocalBin).join("openclaw")).unwrap();
    assert!(lab
        .0
        .commit("adaptive", LocalBin, true, &p.revision)
        .is_ok());
    assert!(!lab.file(LocalBin).exists());
}

#[test]
fn later_change_invalidates_undo_but_a_new_review_keeps_the_override() {
    let lab = Lab::new(false);
    lab.apply(LocalBin, false);
    let initial = lab.preview(LocalBin, true);
    let override_file = lab.0.config.join("environment.d/99-user.conf");
    fs::write(&override_file, "PATH=/opt/mine:/usr/bin\n").unwrap();
    assert_eq!(lab.preview(LocalBin, false).decision, Conflict);
    assert_eq!(
        lab.0.commit("adaptive", LocalBin, true, &initial.revision),
        Err(Error::Drift)
    );
    assert_eq!(lab.apply(LocalBin, true).decision, Undo);
    assert_eq!(lab.0.generated(LocalBin).unwrap(), "/opt/mine:/usr/bin");
}

#[test]
fn independent_adjustments_undo_one_at_a_time() {
    let lab = Lab::new(true);
    lab.apply(LocalBin, false);
    let path = lab.0.generated(LocalBin).unwrap();
    lab.apply(NvmDir, false);
    lab.apply(NvmDir, true);
    assert_eq!(path, lab.0.generated(LocalBin).unwrap());
    assert!(lab.file(LocalBin).is_file());
    assert!(!lab.file(NvmDir).exists());
}

#[test]
fn clean_home_preview_creates_nothing() {
    let lab = Lab::new(true);
    fs::remove_dir(lab.0.config.join("environment.d")).unwrap();
    fs::remove_dir(&lab.0.config).unwrap();
    let p = lab.preview(LocalBin, false);
    assert!(!lab.0.config.exists());
    lab.0
        .commit("adaptive", LocalBin, false, &p.revision)
        .unwrap();
    assert!(lab.file(LocalBin).is_file());
}
