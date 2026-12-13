use std::process::{Command, Output};
fn run(args: &[&str]) -> Output {
    Command::new(env!("CARGO_BIN_EXE_ai-devstation"))
        .args(args)
        .env("XDG_CURRENT_DESKTOP", "test-outside")
        .output()
        .unwrap()
}
#[test]
fn help_version_catalog() {
    for cmd in ["--help", "--version", "catalog"] {
        assert!(run(&[cmd]).status.success());
    }
    let output = run(&["catalog", "--json"]);
    let v: serde_json::Value = serde_json::from_slice(&output.stdout).unwrap();
    assert_eq!(v["items"].as_array().unwrap().len(), 13);
}
#[test]
fn machine_readable_preview_and_text_agree() {
    let out = run(&["preview", "--item", "code", "--json"]);
    let p: ai_devstation::planner::Preview = serde_json::from_slice(&out.stdout).unwrap();
    let text = String::from_utf8(run(&["preview", "--item", "code"]).stdout).unwrap();
    assert!(text.contains(&p.revision));
    assert_eq!(p.plan.steps.len(), 1);
    let out = run(&[
        "preview",
        "--profile",
        "adaptive",
        "--mode",
        "automatic",
        "--json",
    ]);
    let p: ai_devstation::planner::Preview = serde_json::from_slice(&out.stdout).unwrap();
    assert_eq!(p.plan.steps.len(), 12);
    assert!(p.plan.impacts.is_empty());
}
#[test]
fn cli_refuses_mixed_selections_and_execution() {
    for input in [
        "preview",
        "preview --item code --profile adaptive",
        "preview --mode invalid --item code",
        "preview --item secret_arg",
        "preview --item git --item git",
        "apply",
        "preview --item code --execute",
    ] {
        let out = run(&format!("{input} --json")
            .split_whitespace()
            .collect::<Vec<_>>());
        assert_eq!(out.status.code(), Some(2));
        let v: serde_json::Value = serde_json::from_slice(&out.stdout).unwrap();
        assert_eq!(v["error"], "INVALID");
        assert!(!v.to_string().contains("secret_arg"));
    }
}

#[test]
fn isolated_git_check_and_unknown_verifiers() {
    let out = run(&["verify", "--item", "git", "--json"]);
    assert!(out.status.success());
    let result: serde_json::Value = serde_json::from_slice(&out.stdout).unwrap();
    assert_eq!(result["check"], "local_commit");
    assert_eq!(result["passed"], true);
    assert_eq!(run(&["verify", "--item", "code"]).status.code(), Some(2));
}

#[test]
fn maintenance_cli_only_previews_preservation() {
    for kind in ["update", "clean"] {
        let out = run(&["maintenance", kind, "--item", "git", "--json"]);
        assert!(out.status.success());
        let v: serde_json::Value = serde_json::from_slice(&out.stdout).unwrap();
        assert_eq!(v["maintenance"]["kind"], kind);
        assert_eq!(v["maintenance"]["lines"][0]["action"], "blocked");
        assert!(v["maintenance"]["lines"][0]["reset"].is_null());
        assert_ne!(v["maintenance"]["revision"], v["preview"]["revision"]);
    }
    assert_eq!(
        run(&["maintenance", "clean", "--item", "git", "--purge"])
            .status
            .code(),
        Some(2)
    );
}

#[test]
fn adjustments_outside_target_are_diagnostic_only() {
    let out = run(&[
        "adjust",
        "add",
        "--profile",
        "adaptive",
        "local-bin",
        "--json",
    ]);
    assert!(out.status.success());
    let v: serde_json::Value = serde_json::from_slice(&out.stdout).unwrap();
    assert_eq!(v["review"]["decision"], "outside_target");
    assert_eq!(v["changed"], false);
    let revision = v["review"]["revision"].as_str().unwrap();
    assert_eq!(
        run(&[
            "adjust",
            "add",
            "--profile",
            "adaptive",
            "local-bin",
            "--confirm",
            revision
        ])
        .status
        .code(),
        Some(2)
    );
    for args in [
        "add --profile essential custom",
        "add --profile fake local-bin",
        "undo --profile openclaw nvm-dir --confirm",
        "apply --profile adaptive local-bin",
    ] {
        let mut argv = vec!["adjust"];
        argv.extend(args.split_whitespace());
        assert_eq!(run(&argv).status.code(), Some(2));
    }
}

#[test]
fn history_private_archive_roundtrip_and_invalid_parameters() {
    use std::{fs, os::unix::fs::PermissionsExt};
    let root = std::env::temp_dir().join(format!("ai-devstation-xdg-{}", std::process::id()));
    fs::create_dir(&root).unwrap();
    let history = |args: &[&str]| {
        Command::new(env!("CARGO_BIN_EXE_ai-devstation"))
            .arg("history")
            .args(args)
            .arg("--json")
            .env("XDG_STATE_HOME", &root)
            .output()
            .unwrap()
    };
    let json = |out: Output| {
        assert!(out.status.success(), "{out:?}");
        serde_json::from_slice::<serde_json::Value>(&out.stdout).unwrap()
    };
    assert!(!history(&["list", "bad"]).status.success());
    assert!(!root.join("ai-devstation").exists());
    assert_eq!(json(history(&["list"]))["historical"], true);
    let backup = json(history(&["backup"]));
    let key = backup["backup"].as_str().unwrap();
    assert_eq!(
        json(history(&["restore", key]))["entries"],
        serde_json::json!([])
    );
    assert!(!history(&["restore", key]).status.success());
    let dir = root.join("ai-devstation");
    assert_eq!(
        fs::metadata(&dir).unwrap().permissions().mode() & 0o777,
        0o700
    );
    fs::set_permissions(&dir, fs::Permissions::from_mode(0o755)).unwrap();
    assert!(!history(&["list"]).status.success());
    fs::remove_dir_all(root).unwrap();
}

#[test]
fn essential_smoke_no_login_and_no_secret_output() {
    let out = Command::new(env!("CARGO_BIN_EXE_ai-devstation"))
        .args(["integrations", "--profile", "essential", "--json"])
        .env("GH_TOKEN", "secret-canary")
        .env("HOME", "/invalid-canary")
        .output()
        .unwrap();
    assert!(out.status.success());
    let data: serde_json::Value = serde_json::from_slice(&out.stdout).unwrap();
    assert_eq!(data["base_local"], true);
    assert_eq!(data["checks"].as_array().unwrap().len(), 2);
    assert!(!data.to_string().contains("canary"));
    assert!(out.stderr.is_empty());
    for args in [
        vec![
            "integrations",
            "--profile",
            "essential",
            "--github",
            "org/repo",
        ],
        vec![
            "integrations",
            "--profile",
            "adaptive",
            "--token",
            "secret-canary",
        ],
        vec![
            "integrations",
            "--profile",
            "openclaw",
            "--github",
            "org/../repo",
        ],
    ] {
        let output = run(&args);
        assert!(!output.status.success());
        assert!(!String::from_utf8_lossy(&output.stderr).contains("canary"));
    }
}

#[test]
fn roadmap_is_bilingual_and_does_not_extend_execution_policy() {
    for lang in ["pt-BR", "en"] {
        for id in ["essential", "adaptive", "back", "front"] {
            let out = run(&["roadmap", "--profile", id, "--lang", lang, "--json"]);
            assert!(out.status.success());
            let v: serde_json::Value = serde_json::from_slice(&out.stdout).unwrap();
            assert_eq!(v["simulation"], true);
            assert_eq!(
                v["steps"][0]["name"],
                if lang == "en" {
                    "System preparation"
                } else {
                    "Preparação do sistema"
                }
            );
        }
    }
    let text = run(&[
        "roadmap", "--item", "Laravel", "--item", "Symfony", "--lang", "en",
    ]);
    let s = String::from_utf8(text.stdout).unwrap();
    assert_eq!(s.matches("Composer").count(), 1);
    assert_eq!(s.matches("Project destination").count(), 1);
    assert!(s.find("PHP").unwrap() < s.find("Laravel").unwrap());
    assert!(!run(&["preview", "--item", "Laravel"]).status.success());
}
#[test]
fn roadmap_rejects_unknown_or_duplicate_arguments_without_echo() {
    for pair in [
        ["--item", "private-test"],
        ["--lang", "fr"],
        ["--profile", "back"],
        ["--item", "git"],
        ["--confirm", "private-test"],
    ] {
        let o = run(&[
            "roadmap", "--lang", "en", "--item", "git", pair[0], pair[1], "--json",
        ]);
        assert!(!o.status.success());
        let v: serde_json::Value = serde_json::from_slice(&o.stdout).unwrap();
        assert_eq!(v["error"], "INVALID");
        assert!(!v.to_string().contains("private-test"));
    }
}
