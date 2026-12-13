use super::*;
use std::{
    fs,
    path::{Path, PathBuf},
    sync::atomic::{AtomicUsize, Ordering},
};

const RELEASE: &str = "1:2.0~rc1-2";
const INDEX: &str = "lists/packages.example.invalid_debian_dists_stable_main_binary-amd64_Packages";
const URL: &str = "https://packages.example.invalid/debian";
const POLICY:&str="demo:\n  Installed: (none)\n  Candidate: 1.1\n  Version table:\n     1.1 500\n        500 https://packages.example.invalid/debian stable/main amd64 Packages\n";

/// Local metadata only. No update, download, repository registration or package archive.
struct Sandbox {
    dir: PathBuf,
    apt: Apt,
}
impl Drop for Sandbox {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.dir);
    }
}
fn entry(pkg: &str, extra: &str) -> String {
    format!("Package: {pkg}\nVersion: {RELEASE}\nArchitecture: amd64\nFilename: pool/{pkg}.deb\nSize: 100\nSHA256: {:064x}\nDescription: example\n{extra}\n",1)
}
impl Sandbox {
    fn new(extra: &str) -> Self {
        static NEXT: AtomicUsize = AtomicUsize::new(0);
        let dir = std::env::temp_dir().join(format!(
            "devstation-apt-{}-{}",
            std::process::id(),
            NEXT.fetch_add(1, Ordering::Relaxed)
        ));
        assert!(
            dir.is_absolute()
                && dir
                    .to_str()
                    .unwrap()
                    .chars()
                    .all(|c| c.is_ascii_alphanumeric() || "/._-".contains(c))
        );
        fs::create_dir(&dir).unwrap();
        for d in ["lists/partial", "empty", "archives/partial"] {
            fs::create_dir_all(dir.join(d)).unwrap()
        }
        let config = dir.join("apt.conf");
        fs::write(
            &config,
            format!(
                r#"
Dir::Etc "{d}";
Dir::Etc::main "none.conf";
Dir::Etc::parts "empty";
Dir::Etc::sourcelist "sources.list";
Dir::Etc::sourceparts "empty";
Dir::Etc::preferencesparts "empty";
Dir::State "{d}";
Dir::State::status "{d}/status";
Dir::State::lists "{d}/lists";
Dir::Cache "{d}";
Dir::Cache::archives "{d}/archives";
Dir::Log "{d}";
APT::Architecture "amd64";
APT::Architectures {{ "amd64"; }};
"#,
                d = dir.display()
            ),
        )
        .unwrap();
        fs::write(dir.join("sources.list"), format!("deb {URL} stable main\n")).unwrap();
        fs::write(dir.join("status"),"Package: station-demo\nStatus: install ok installed\nArchitecture: amd64\nVersion: 1.0-1\nDescription: old\n\n").unwrap();
        fs::write(
            dir.join(INDEX),
            entry("station-demo", extra) + &entry("demo-lib", ""),
        )
        .unwrap();
        Self {
            dir,
            apt: Apt {
                runner: Runner {
                    config: Some(config),
                },
            },
        }
    }
}
fn snapshot(dir: &Path) -> Vec<(PathBuf, Vec<u8>)> {
    let mut out = vec![];
    for child in fs::read_dir(dir).unwrap() {
        let p = child.unwrap().path();
        if p.is_dir() {
            out.extend(snapshot(&p));
            out.push((p, vec![]))
        } else {
            let data = fs::read(&p).unwrap();
            out.push((p, data))
        }
    }
    out.sort();
    out
}

#[test]
fn native_policy_solver_and_read_only_repetition() {
    let f = Sandbox::new("Depends: demo-lib (>= 1.0) | alternative\n");
    let before = snapshot(&f.dir);
    let result = f.apt.preview("station-demo").unwrap();
    assert_eq!(result.requested.installed.as_deref(), Some("1.0-1"));
    assert_eq!(result.requested.candidate, RELEASE);
    assert_eq!(result.requested.freshness, Freshness::Outdated);
    assert_eq!(result.requested.origin.repository, URL);
    assert_eq!(result.requested.origin.suite_component, "stable/main");
    assert_eq!(
        result.requested.depends.as_deref(),
        Some("demo-lib (>= 1.0) | alternative")
    );
    assert_eq!(result.changes.len(), 2);
    assert_eq!(result.changes[0].package, "demo-lib");
    assert!(result.changes[0].installed.is_none());
    assert_eq!(result, f.apt.preview("station-demo").unwrap());
    assert_eq!(before, snapshot(&f.dir));
}
#[test]
fn no_index_is_not_an_absent_installation() {
    let f = Sandbox::new("");
    assert_eq!(f.apt.offer("not-in-index"), Err(Error::NotIndexed));
    fs::remove_file(f.dir.join(INDEX)).unwrap();
    assert_eq!(f.apt.offer("station-demo"), Err(Error::NoRepository));
}
#[test]
fn unsatisfied_dependency_blocks_preview() {
    let f = Sandbox::new("Depends: absent-package (>= 9)\n");
    assert_eq!(f.apt.preview("station-demo"), Err(Error::SolverFailed));
}
#[test]
fn solver_removal_is_rejected() {
    let f = Sandbox::new("");
    fs::write(
        f.dir.join(INDEX),
        entry("station-demo", "") + &entry("demo-lib", "Conflicts: station-demo\n"),
    )
    .unwrap();
    assert_eq!(f.apt.preview("demo-lib"), Err(Error::RemovalRequired));
}
#[test]
fn native_debian_order() {
    let r = Runner::default();
    assert_eq!(r.compare("1.0~rc1", "1.0"), Ok(Freshness::Outdated));
    assert_eq!(r.compare("1:1.0", "9.0"), Ok(Freshness::LocalNewer));
    assert_eq!(r.compare("1.0-9", "1.0-10"), Ok(Freshness::Outdated));
    assert_eq!(r.compare("1.0", "1.0-0"), Ok(Freshness::Same));
}
#[test]
fn exact_names_only() {
    for name in [
        "",
        "-o",
        "--help",
        "pkg:arm64",
        "pkg=1.0",
        "../demo",
        "x y",
        "pkg*",
        "pkg;id",
        "Foo",
        "foo\n",
    ] {
        assert_eq!(
            Apt {
                runner: Runner::default()
            }
            .offer(name),
            Err(Error::InvalidPackage)
        )
    }
    assert!(valid_name("libstdc++6"));
}
#[test]
fn source_ambiguity_or_missing_candidate() {
    let more = format!("{POLICY}        500 https://other.invalid stable/main amd64 Packages\n");
    assert_eq!(policy(&more, "demo"), Err(Error::AmbiguousOrigin));
    assert_eq!(
        policy(
            &POLICY.replace("Candidate: 1.1", "Candidate: (none)"),
            "demo"
        ),
        Err(Error::NoCandidate)
    );
    assert_eq!(
        policy(&POLICY.replace("amd64", "arm64"), "demo"),
        Err(Error::UnsupportedArchitecture)
    );
    assert_eq!(
        policy(&POLICY.replace("packages.", "user@packages."), "demo"),
        Err(Error::InvalidResponse)
    );
}
#[test]
fn fail_closed_on_bad_metadata() {
    let (_, _, o) = policy(POLICY, "demo").unwrap();
    let meta = entry("demo", "Pre-Depends: aa,\n bb\n");
    assert_eq!(
        metadata(&meta, "demo", RELEASE, o.clone())
            .unwrap()
            .pre_depends
            .as_deref(),
        Some("aa, bb")
    );
    assert_eq!(metadata(&meta, "demo", "9", o.clone()), Err(Error::Changed));
    assert_eq!(
        metadata(&meta.replace("amd64", "arm64"), "demo", RELEASE, o.clone()),
        Err(Error::UnsupportedArchitecture)
    );
    assert_eq!(
        metadata(&meta.replace("SHA256:", "Other:"), "demo", RELEASE, o),
        Err(Error::IncompleteMetadata)
    );
}
#[test]
fn unknown_effects_are_not_silently_dropped() {
    for raw in [
        "Inst demo (1.0 local [amd64])",
        "Conf stray (1.0 local [amd64])",
        "Mystery demo (1.0)",
        "Inst demo (1.0)\nConf demo (2.0)",
    ] {
        assert_eq!(simulation(raw), Err(Error::InvalidResponse));
    }
    assert_eq!(simulation("Purg demo [1.0]"), Err(Error::RemovalRequired));
}

#[test]
fn changed_dependency_and_origin_invalidate_previous_preview() {
    let f = Sandbox::new("Depends: demo-lib\n");
    let preview = f.apt.preview("station-demo").unwrap();
    f.apt.revalidate(&preview).unwrap();
    let changed = entry("station-demo", "Depends: demo-lib\n")
        + &entry("demo-lib", "").replace("Size: 100", "Size: 110");
    fs::write(f.dir.join(INDEX), changed).unwrap();
    assert_eq!(f.apt.revalidate(&preview), Err(Error::Changed));
    let current = f.apt.preview("station-demo").unwrap();
    fs::write(
        f.dir.join("sources.list"),
        "deb https://another.example.invalid/debian stable main\n",
    )
    .unwrap();
    fs::rename(
        f.dir.join(INDEX),
        f.dir.join(INDEX.replace("packages.", "another.")),
    )
    .unwrap();
    assert_eq!(f.apt.revalidate(&current), Err(Error::Changed));
}
#[test]
fn source_matches_only_selected_version() {
    let raw = format!(
        "{}     1.0 500\n        500 https://elsewhere.invalid stable/main amd64 Packages\n",
        POLICY
    );
    let (_, candidate, origin) = policy(&raw, "demo").unwrap();
    assert_eq!(candidate, "1.1");
    assert_eq!(origin.repository, URL);
}
#[test]
fn first_install_can_use_an_architecture_independent_package() {
    let f = Sandbox::new("");
    fs::write(
        f.dir.join(INDEX),
        entry("demo-lib", "").replace("Architecture: amd64", "Architecture: all"),
    )
    .unwrap();
    let p = f.apt.preview("demo-lib").unwrap();
    assert_eq!(p.requested.architecture, "all");
    assert_eq!(p.requested.installed, None);
    assert_eq!(p.changes.len(), 1);
}

#[test]
fn joint_solver_checks_conflicts_and_avoids_recommendations() {
    let f = Sandbox::new("Conflicts: demo-lib\n");
    assert!(f.apt.solve(&["station-demo", "demo-lib"]).is_err());
    let f = Sandbox::new("Recommends: demo-lib\n");
    assert_eq!(f.apt.preview("station-demo").unwrap().changes.len(), 1);
    let batch = f.apt.solve(&["station-demo", "demo-lib"]).unwrap();
    assert_eq!(batch.changes.len(), 2);
}

#[test]
fn isolated_maintenance_simulates_only_exact_reviewed_package() {
    let f = Sandbox::new("");
    let o = f.apt.offer("station-demo").unwrap();
    f.apt.maintenance_preview(&o, false).unwrap();
    let status = f.dir.join("status");
    fs::write(
        &status,
        fs::read_to_string(&status)
            .unwrap()
            .replace("1.0-1", RELEASE),
    )
    .unwrap();
    let before = snapshot(&f.dir);
    let same = f.apt.offer("station-demo").unwrap();
    assert_eq!(f.apt.maintenance_preview(&o, false), Err(Error::Changed));
    assert_eq!(f.apt.maintenance_preview(&same, false), Err(Error::Changed));
    f.apt.maintenance_preview(&same, true).unwrap();
    assert_eq!(before, snapshot(&f.dir));
    let f = Sandbox::new("Depends: demo-lib\n");
    let o = f.apt.offer("station-demo").unwrap();
    assert_eq!(f.apt.maintenance_preview(&o, false), Err(Error::Changed));
}
