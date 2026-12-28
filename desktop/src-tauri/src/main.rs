#![forbid(unsafe_code)]
mod batch;
mod apt;
use std::sync::atomic::{AtomicBool, Ordering};

static BUSY: AtomicBool = AtomicBool::new(false);

#[tauri::command]
async fn inventory() -> Result<serde_json::Value, &'static str> {
    if BUSY.swap(true, Ordering::AcqRel) {
        return Err("busy");
    }
    let result = tauri::async_runtime::spawn_blocking(|| {
        let mut current = ai_devstation::overview::overview();
        current["live"]=live_session().into();
        match batch::provider(serde_json::json!({"scan":current["tools"]}), None) {
            Ok(rows) if rows.is_array() => current["tools"] = rows,
            _ => current["limited"] = true.into(),
        }
        current
    })
    .await;
    BUSY.store(false, Ordering::Release);
    result.map_err(|_| "unavailable")
}

#[tauri::command]
async fn refresh_apt(job_id:String, ids:Vec<String>, action:String, window: tauri::Window, progress: tauri::ipc::Channel<serde_json::Value>) -> Result<serde_json::Value, &'static str> {
    if window.label() != "main" || BUSY.swap(true, Ordering::AcqRel) {
        return Err("busy");
    }
    let result = tauri::async_runtime::spawn_blocking(move || {
        if ai_devstation::inspect(&ai_devstation::Local, &ai_devstation::Context::current())
            .platform
            .target
            != ai_devstation::Target::Planned
        {
            return Err("platform");
        }
        if job_id.len()!=32 || !job_id.bytes().all(|b|b.is_ascii_hexdigit()) ||
            ids.is_empty() || ids.len()>200 || !matches!(action.as_str(),"install"|"update"|"reinstall") {
            return Err("selection");
        }
        batch::provider(serde_json::json!({"refreshApt":true,"jobId":job_id,"ids":ids,"action":action}), Some(&progress))
    })
    .await;
    BUSY.store(false, Ordering::Release);
    result.map_err(|_| "unavailable")?
}

static REGISTRY: AtomicBool = AtomicBool::new(false);
#[tauri::command]
async fn registry_updates(ids: Vec<String>) -> Result<serde_json::Value, &'static str> {
    if ids.len() > 145 || REGISTRY.swap(true, Ordering::AcqRel) {
        return Err("busy");
    }
    let result = tauri::async_runtime::spawn_blocking(move || {
        batch::provider(serde_json::json!({"updates":ids}), None)
    })
    .await;
    REGISTRY.store(false, Ordering::Release);
    result.map_err(|_| "unavailable")?
}

static FETCHING: AtomicBool = AtomicBool::new(false);
#[tauri::command]
async fn releases() -> Result<serde_json::Value, &'static str> {
    if FETCHING.swap(true, Ordering::AcqRel) {
        return Err("busy");
    }
    let result = tauri::async_runtime::spawn_blocking(ai_devstation::releases::releases).await;
    FETCHING.store(false, Ordering::Release);
    result.map_err(|_| "unavailable")
}
#[tauri::command]
async fn local_history() -> Result<serde_json::Value, &'static str> {
    use ai_devstation::executor::history::{recent, user_directory};
    tauri::async_runtime::spawn_blocking(|| {
        let old = user_directory()
            .and_then(|path| recent(&path))
            .map_err(|_| "history")?;
        let mut all = batch::history()?;
        let rows = all.as_array_mut().ok_or("history")?;
        rows.extend(old.into_iter().map(|r| serde_json::json!(r)));
        rows.sort_by_key(|row| std::cmp::Reverse(row["started"].as_i64()));
        rows.truncate(50);
        Ok(all)
    })
    .await
    .map_err(|_| "unavailable")?
}

#[tauri::command]
async fn editor(
    window: tauri::Window,
    revision: Option<String>,
    profile: String,
    progress: tauri::ipc::Channel<serde_json::Value>,
) -> Result<serde_json::Value, &'static str> {
    use ai_devstation::executor::editor;
    if window.label() != "main" || BUSY.swap(true, Ordering::AcqRel) {
        return Err("busy");
    }
    let result = tauri::async_runtime::spawn_blocking(move || match revision {
        None => editor::preview(),
        Some(key) => {
            let fresh = std::env::var_os("HOME").is_some_and(|home| {
                std::path::Path::new(&home)
                    .join(".local/share/ai-devstation/vscode")
                    .try_exists()
                    .ok()
                    == Some(false)
            });
            let outcome = editor::apply_with_progress(
                &key,
                || {
                    let _ = progress.send("ready".into());
                },
                |v| {
                    let _ = progress.send(v.clone());
                },
            )?;
            if outcome["installed"] == true {
                batch::provider(
                    serde_json::json!({"recordEditor":true, "fresh":fresh,"profile":profile}),
                    None,
                )?;
            }
            Ok(outcome)
        }
    })
    .await;
    BUSY.store(false, Ordering::Release);
    result.map_err(|_| "unavailable")?
}
#[tauri::command]
fn interface_zoom(webview: tauri::Webview, percent: u16) -> Result<(), &'static str> {
    if webview.label() != "main" || !(70..=200).contains(&percent) {
        return Err("invalid zoom");
    }
    webview
        .set_zoom(f64::from(percent) / 100.0)
        .map_err(|_| "zoom unavailable")
}

#[tauri::command]
async fn oracle_hr(window: tauri::Window, password: bool) -> Result<String, &'static str> {
    if window.label() != "main" || BUSY.swap(true, Ordering::AcqRel) {
        return Err("busy");
    }
    let result = tauri::async_runtime::spawn_blocking(move || {
        let output = std::process::Command::new("/usr/bin/python3")
            .args(["-I", "-B", "-c", include_str!("hr_connect.py"),
                   if password { "password" } else { "open" }])
            .output().map_err(|_| "unavailable")?;
        if !output.status.success() {
            return Err("unavailable");
        }
        Ok(String::from_utf8_lossy(&output.stdout).trim().to_owned())
    }).await;
    BUSY.store(false, Ordering::Release);
    result.map_err(|_| "unavailable")?
}

#[tauri::command]
async fn clock_check() -> Result<serde_json::Value, &'static str> {
    tauri::async_runtime::spawn_blocking(|| batch::provider(serde_json::json!({"clockCheck":true}),None)).await.map_err(|_|"clock")?
}

#[tauri::command]
fn native_remove(window: tauri::Window) -> Result<(), &'static str> {
    if window.label() != "main" || BUSY.load(Ordering::Acquire) { return Err("busy"); }
    std::process::Command::new("/usr/bin/python3")
        .args(["/usr/lib/devstation/beta-2-13/native-gui.py", "remove"])
        .spawn().map_err(|_| "unavailable")?;
    Ok(())
}
#[tauri::command]
async fn native_refresh(window: tauri::Window) -> Result<bool, &'static str> {
    if window.label() != "main" || BUSY.load(Ordering::Acquire) { return Err("busy"); }
    tauri::async_runtime::spawn_blocking(|| {
        std::process::Command::new("/usr/bin/python3")
            .args(["/usr/lib/devstation/beta-2-13/native-gui.py", "refresh"])
            .status().map(|status|status.success()).map_err(|_|"unavailable")
    }).await.map_err(|_|"unavailable")?
}
#[tauri::command]
async fn workspace(window: tauri::Window, action: String) -> Result<serde_json::Value, &'static str> {
    let backup = action.split_once(':').is_some_and(|(op, id)| {
        matches!(op, "backup-verify" | "backup-restore")
            && id.len() == 32 && id.bytes().all(|b| b.is_ascii_hexdigit())
    });
    let provider = action.split_once(':').is_some_and(|(op, name)| {
        matches!(op, "provider-login" | "provider-probe")
            && (1..=80).contains(&name.len())
            && name.as_bytes()[0].is_ascii_alphanumeric()
            && name.bytes().all(|b| b.is_ascii_lowercase() || b.is_ascii_digit() || b"_.-".contains(&b))
    });
    let project = action == "projects" || action.split_once(':').is_some_and(|(op, name)| {
        matches!(op, "project-create" | "project-new" | "project-resume")
            && (1..=120).contains(&name.chars().count())
            && name.chars().all(|c| c.is_alphanumeric() || " ._()-".contains(c))
    });
    let remote = action.starts_with("remote:") && action.len() <= 16384;
    if window.label() != "main" || !(backup || provider || project || remote || matches!(action.as_str(),
        "provider-sync"|"status"|"history"|"providers"|"repair"|"restart"|"open"|"room"|"backups"|"backup-create"|"backup-folder")) {
        return Err("selection");
    }
    tauri::async_runtime::spawn_blocking(move || batch::provider(serde_json::json!({"workspace":action}),None))
        .await.map_err(|_| "workspace_service")?
}

#[tauri::command]
async fn github_account(window: tauri::Window, op: String, arg: String) -> Result<serde_json::Value, &'static str> {
    if window.label() != "main" { return Err("selection"); }
    tauri::async_runtime::spawn_blocking(move || ai_devstation::integrations::github::action(&op, &arg))
        .await.map_err(|_| "github_cli")?
}

#[tauri::command]
async fn role_profiles(window: tauri::Window, op: String, data: serde_json::Value) -> Result<serde_json::Value, &'static str> {
    if window.label() != "main" || !matches!(op.as_str(), "list"|"save"|"delete"|"activate")
        || !data.is_object() || data.to_string().len() > 8192 {
        return Err("selection");
    }
    if BUSY.swap(true, Ordering::AcqRel) { return Err("busy"); }
    let result = tauri::async_runtime::spawn_blocking(move ||
        batch::provider(serde_json::json!({"roleProfiles":{"op":op,"data":data}}),None)).await;
    BUSY.store(false, Ordering::Release);
    result.map_err(|_| "workspace_service")?
}

#[tauri::command]
async fn cloud_backup(window: tauri::Window, op: String, repository: String, repo_id: Option<u64>, backup_id: String, tag: String, password: String, options: serde_json::Value) -> Result<serde_json::Value, &'static str> {
    if window.label() != "main" || !matches!(op.as_str(), "discover"|"create"|"list"|"upload"|"download"|"status"|"schedule"|"off"|"fresh"|"restore"|"project"|"projects")
        || (matches!(op.as_str(), "discover"|"create"|"list"|"upload"|"download"|"schedule"|"fresh")
            && options["login"].as_str().is_none_or(|login| login.is_empty() || login.len() > 39))
        || repository.len() > 140 || backup_id.len() > 32 || tag.len() > 80 || password.len() > 4096 {
        return Err("selection");
    }
    if BUSY.swap(true, Ordering::AcqRel) { return Err("busy"); }
    let result = tauri::async_runtime::spawn_blocking(move || batch::provider(serde_json::json!({"cloudBackup": {
        "op":op, "repository":repository, "repoId":repo_id, "backupId":backup_id,
        "tag":tag, "password":password, "useVault":options["useVault"], "days":options["days"], "keep":options["keep"],
        "index":options["index"], "login":options["login"], "expected":options["expected"]
    }}),None)).await;
    BUSY.store(false, Ordering::Release);
    result.map_err(|_| "cloud_failed")?
}

fn main() {
    if std::env::args_os().nth(1).is_some_and(|arg| arg == "--cloud-due") {
        let result = batch::provider(serde_json::json!({"cloudBackup":{"op":"due"}}), None);
        std::process::exit(if result.is_ok() { 0 } else { 1 });
    }
    tauri::Builder::default()
        .on_window_event(|window, event| {
            if window.label() == "main" && matches!(event, tauri::WindowEvent::Destroyed) {
                ai_devstation::integrations::github::shutdown();
            }
        })
        .invoke_handler(tauri::generate_handler![
            cloud_backup, role_profiles, github_account, workspace, native_remove, native_refresh, clock_check, batch::batch,
            batch::request_stop,
            batch::guide,
            oracle_hr,
            interface_zoom,
            inventory,
            releases,
            registry_updates,
            refresh_apt, apt::end_apt,
            local_history,
            editor
        ])
        .run(tauri::generate_context!())
        .expect("Devstation (Beta 2.13)");
}

fn live_session() -> bool {
    std::fs::read_to_string("/proc/cmdline").unwrap_or_default().split_whitespace()
        .any(|s| matches!(s, "boot=live" | "boot=casper"))
}
