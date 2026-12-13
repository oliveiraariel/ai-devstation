use ai_devstation::*;
use std::{
    collections::HashMap,
    fs,
    os::unix::fs::{symlink, PermissionsExt},
    path::{Path, PathBuf},
};

#[derive(Default)]
struct Fixture {
    files: HashMap<PathBuf, Result<String, Issue>>,
    bins: HashMap<PathBuf, Result<PathBuf, Issue>>,
    dirs: HashMap<PathBuf, Result<Vec<PathBuf>, Issue>>,
}
impl Fixture {
    fn file(&mut self, path: &str, value: &str) {
        self.files.insert(path.into(), Ok(value.into()));
    }
    fn bin(&mut self, path: &str) {
        self.bins.insert(path.into(), Ok(path.into()));
    }
}
impl Source for Fixture {
    fn text(&self, p: &Path, _: usize) -> Result<String, Issue> {
        self.files.get(p).cloned().unwrap_or(Err(Issue::Missing))
    }
    fn executable(&self, p: &Path) -> Result<PathBuf, Issue> {
        self.bins.get(p).cloned().unwrap_or(Err(Issue::Missing))
    }
    fn entries(&self, p: &Path) -> Result<Vec<PathBuf>, Issue> {
        self.dirs.get(p).cloned().unwrap_or(Err(Issue::Missing))
    }
}
fn context() -> Context {
    Context {
        arch: "x86_64".into(),
        desktop: Some("ubuntu:GNOME".into()),
        path: vec!["/local".into(), "/usr/bin".into()],
        nvm: Some("/nvm".into()),
        user_units: Some("/units".into()),
    }
}
fn tool<'a>(i: &'a Inventory, name: &str) -> &'a Tool {
    i.tools.iter().find(|t| t.name == name).unwrap()
}
#[test]
fn target_matrix() {
    let mut f = Fixture::default();
    let mut c = context();
    f.file("/etc/os-release", "ID=ubuntu\nVERSION_ID=\"24.04\"");
    assert_eq!(inspect(&f, &c).platform.target, Target::Planned);
    f.file("/etc/os-release", "ID='linuxmint'\nVERSION_ID=22.3");
    assert_eq!(inspect(&f, &c).platform.target, Target::Outside);
    c.desktop = Some("X-Cinnamon".into());
    assert_eq!(inspect(&f, &c).platform.target, Target::Planned);
    c.desktop = None;
    assert_eq!(inspect(&f, &c).platform.target, Target::Unknown);
    c.arch = "aarch64".into();
    assert_eq!(inspect(&f, &c).platform.target, Target::Outside);
}
#[test]
fn os_release_is_data() {
    let mut f = Fixture::default();
    f.file("/usr/lib/os-release", "ID=ubuntu\nVERSION_ID=24.04");
    assert_eq!(inspect(&f, &context()).platform.target, Target::Planned);
    for bad in [
        "ID=$(id)\nVERSION_ID=24.04",
        "ID=ubuntu\nID=ubuntu\nVERSION_ID=24.04",
        "ID=ubuntu",
    ] {
        f.file("/etc/os-release", bad);
        assert_eq!(inspect(&f, &context()).platform.target, Target::Unknown);
    }
    f.files.insert("/etc/os-release".into(), Err(Issue::Denied));
    assert_eq!(inspect(&f, &context()).platform.issue, Some(Issue::Denied));
}
#[test]
fn absence_is_scoped() {
    let mut f = Fixture::default();
    assert_eq!(
        tool(&inspect(&f, &context()), "code").presence,
        Presence::AbsentInScope
    );
    f.bins.insert("/local/code".into(), Err(Issue::Denied));
    assert_eq!(
        tool(&inspect(&f, &context()), "code").presence,
        Presence::Unknown
    );
    f.bin("/usr/bin/code");
    let i = inspect(&f, &context());
    assert_eq!(tool(&i, "code").presence, Presence::Present);
    assert_eq!(tool(&i, "code").selected, None);
}
#[test]
fn unresolved_path_and_partial_nvm() {
    let mut f = Fixture::default();
    f.dirs
        .insert("/nvm/versions/node".into(), Err(Issue::Denied));
    assert_eq!(
        tool(&inspect(&f, &context()), "node").presence,
        Presence::Unknown
    );
    let mut c = context();
    c.path.insert(0, ".".into());
    assert_eq!(tool(&inspect(&f, &c), "git").presence, Presence::Unknown);
}
#[test]
fn aliases_do_not_duplicate_installations() {
    let mut f = Fixture::default();
    f.bin("/usr/bin/git");
    f.bins
        .insert("/local/git".into(), Ok("/usr/bin/git".into()));
    let i = inspect(&f, &context());
    assert_eq!(tool(&i, "git").installations.len(), 1);
    assert_eq!(tool(&i, "git").selected, Some(0));
}
#[test]
fn package_version_requires_matching_file() {
    let mut f = Fixture::default();
    f.bin("/local/git");
    f.bin("/usr/bin/git");
    f.file(
        "/var/lib/dpkg/status",
        "Package: git\nStatus: install ok installed\nVersion: 1:2.44.0-1\n",
    );
    f.file("/var/lib/dpkg/info/git.list", "/usr/bin/git\n");
    let i = inspect(&f, &context());
    let installs = &tool(&i, "git").installations;
    assert_eq!(installs[0].version, Version::Unknown);
    assert_eq!(installs[1].version, Version::Package("1:2.44.0-1".into()));
}
#[test]
fn comparable_candidates_only() {
    assert_eq!(
        compare_stable("v24.9.1", Some("24.10.0")),
        Freshness::Outdated
    );
    assert_eq!(compare_stable("24.24.0", Some("24.24.0")), Freshness::Same);
    assert_eq!(
        compare_stable("24.24.0", Some("24.19.0")),
        Freshness::LocalNewer
    );
    for v in [
        None,
        Some("1:2.1.0-2"),
        Some("2.3.0-rc"),
        Some("24.04"),
        Some("01.0.1"),
        Some("v1.0.0.1"),
    ] {
        assert_eq!(compare_stable("1.0.0", v), Freshness::Unknown);
    }
}
#[test]
fn old_node_still_declared_after_gateway_migration() {
    let mut f = Fixture::default();
    let old = "/nvm/versions/node/v24.19.0/bin/node";
    let new = "/nvm/versions/node/v24.24.0/bin/node";
    f.bin(old);
    f.bin(new);
    f.bins.insert("/local/node".into(), Ok(new.into()));
    f.dirs.insert(
        "/nvm/versions/node".into(),
        Ok(vec![
            "/nvm/versions/node/v24.19.0".into(),
            "/nvm/versions/node/v24.24.0".into(),
        ]),
    );
    for unit in ["openclaw-gateway", "adaptive-control-room"] {
        f.file(&format!("/units/{unit}.service"),&format!("[Service]\nEnvironment=TOKEN=hidden\nExecStart={old} \"/project with spaces/server.js\" --token hidden"));
    }
    let override_path = "/units/openclaw-gateway.service.d/90.conf";
    f.dirs.insert(
        "/units/openclaw-gateway.service.d".into(),
        Ok(vec![override_path.into()]),
    );
    f.file(
        override_path,
        &format!("[Service]\nExecStart=\nExecStart={new} gateway"),
    );
    let i = inspect(&f, &context());
    assert_eq!(
        i.node_relation("openclaw-gateway.service"),
        RuntimeRelation::SameNode
    );
    assert_eq!(
        i.node_relation("adaptive-control-room.service"),
        RuntimeRelation::DifferentNode
    );
    assert_eq!(tool(&i, "node").installations.len(), 2);
    assert_eq!(
        tool(&i, "node").installations[1].version,
        Version::NvmLabel("v24.19.0".into())
    );
    assert!(!format!("{i:?}").contains("hidden"));
}
#[test]
fn ambiguous_units_are_not_resolved() {
    let mut f = Fixture::default();
    for line in [
        "ExecStart=/a/node\nExecStart=/b/node",
        "ExecStart=$HOME/bin/node",
        "ExecStart=\"/a b/node\"",
    ] {
        f.file(
            "/units/openclaw-gateway.service",
            &format!("[Service]\n{line}"),
        );
        assert_eq!(
            inspect(&f, &context()).services[0].declared,
            Err(Issue::Invalid)
        );
    }
    f.files
        .insert("/units/openclaw-gateway.service".into(), Err(Issue::Denied));
    assert_eq!(
        inspect(&f, &context()).services[0].declared,
        Err(Issue::Denied)
    );
}
#[test]
fn real_files_are_never_executed() {
    let root = std::env::temp_dir().join(format!("devstation-test-{}", std::process::id()));
    fs::create_dir(&root).unwrap();
    let code = root.join("code");
    let marker = root.join("executed");
    let script = format!("#!/bin/sh\ntouch '{}'\n", marker.display());
    fs::write(&code, &script).unwrap();
    fs::set_permissions(&code, fs::Permissions::from_mode(0o755)).unwrap();
    symlink(root.join("missing"), root.join("node")).unwrap();
    assert_eq!(Local.text(&code, 2), Err(Issue::TooLarge));
    assert_eq!(Local.executable(&root.join("node")), Err(Issue::Invalid));
    let c = Context {
        path: vec![root.clone()],
        ..Context::default()
    };
    let i = inspect(&Local, &c);
    assert_eq!(tool(&i, "code").selected, Some(0));
    assert!(!marker.exists());
    assert_eq!(fs::read_to_string(code).unwrap(), script);
    fs::remove_dir_all(root).unwrap();
}

#[test]
fn real_inventory_does_not_change_fixture_or_leak_arguments() {
    let root = std::env::temp_dir().join(format!("devstation-snapshot-{}", std::process::id()));
    fs::create_dir(&root).unwrap();
    let path = root.join("versions/node/v24.19.0/bin");
    fs::create_dir_all(&path).unwrap();
    let node = path.join("node");
    fs::write(&node, b"synthetic").unwrap();
    fs::set_permissions(&node, fs::Permissions::from_mode(0o755)).unwrap();
    fs::write(
        root.join("openclaw-gateway.service"),
        format!(
            "[Service]\nExecStart={} --token PRIVATE_MARKER",
            node.display()
        ),
    )
    .unwrap();
    let c = Context {
        path: vec![path],
        nvm: Some(root.clone()),
        user_units: Some(root.clone()),
        ..Context::default()
    };
    fn snapshot(root: &Path) -> Vec<(PathBuf, u32, Vec<u8>)> {
        let mut rows = Vec::new();
        for entry in fs::read_dir(root).unwrap() {
            let path = entry.unwrap().path();
            let mode = path.metadata().unwrap().permissions().mode();
            let mut bytes = vec![];
            if path.is_dir() {
                rows.extend(snapshot(&path))
            } else {
                bytes = fs::read(&path).unwrap()
            }
            rows.push((path, mode, bytes));
        }
        rows.sort();
        rows
    }
    let before = snapshot(&root);
    for _ in 0..2 {
        let i = inspect(&Local, &c);
        assert_eq!(
            i.node_relation("openclaw-gateway.service"),
            RuntimeRelation::SameNode
        );
        assert!(!format!("{i:?}").contains("PRIVATE_MARKER"));
        let installed = &tool(&i, "node").installations[0];
        assert_eq!(
            installed.compare_candidate(Some("24.24.0")),
            Freshness::Outdated
        );
        assert_eq!(installed.compare_candidate(None), Freshness::Unknown);
        assert_eq!(before, snapshot(&root));
    }
    fs::remove_dir_all(root).unwrap();
}

#[test]
fn no_interpretation_of_package_versions_as_upstream_releases() {
    let deb = Installation {
        path: "/usr/bin/node".into(),
        resolved: "/usr/bin/node".into(),
        version: Version::Package("1.0.0".into()),
    };
    assert_eq!(deb.compare_candidate(Some("2.0.0")), Freshness::Unknown);
}

#[test]
fn path_capacity_is_reported_instead_of_claiming_absence() {
    let mut c = context();
    c.path = vec!["/empty".into(); 129];
    let i = inspect(&Fixture::default(), &c);
    assert_eq!(tool(&i, "git").issue, Some(Issue::TooLarge));
    assert_eq!(tool(&i, "git").presence, Presence::Unknown);
}
