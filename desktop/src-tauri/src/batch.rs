use ai_devstation::{catalog::Catalog, inspect, Context, Local, Target};
use serde_json::{json, Value};
use std::{
    io::{BufRead, BufReader, Write},
    process::{Command, Stdio},
    sync::{atomic::Ordering, Mutex},
};
use tauri::ipc::Channel;

type Result<T> = std::result::Result<T, &'static str>;
static REVIEW: Mutex<Option<(Vec<String>, String)>> = Mutex::new(None);
pub(super) fn provider(request: Value, progress: Option<&Channel<Value>>) -> Result<Value> {
    // No code or URL is accepted from the webview.
    let sources = if request.get("updates").is_some() {
        include_str!("sources.py")
    } else {
        include_str!("oracle_upgrade.py")
    };
    let script = format!(
        "EDITOR={{'__name__':'signed_editor'}}\nexec({},EDITOR)\n{}",
        serde_json::to_string(include_str!("../../../src/editor/provider.py"))
            .map_err(|_| "provider")?,
        concat!(include_str!("shortcuts.py"),"\n",include_str!("install.py"))
    );
    // Keep each argv entry below Linux MAX_ARG_STRLEN. SQL is data, never Python source.
    let mut child = Command::new("/usr/bin/python3")
        .args(["-I", "-B", "-S", "-c", "import sys,types\nfor i,n in enumerate(('cloud_backup_policy','cloud_backup_crypto','cloud_backup_archive','cloud_backup_github','cloud_backup_service'),7):\n m=types.ModuleType(n);sys.modules[n]=m;exec(sys.argv[i],m.__dict__)\nexec(sys.argv[6]); HR_HELPER=sys.argv[5]; HR_BUNDLE=dict(zip(('hr_create','hr_populate'),sys.argv[3:5])); exec(sys.argv[1]+'\\n'+sys.argv[2])", sources, &script, include_str!("hr/hr_create.sql"), include_str!("hr/hr_populate.sql"), include_str!("hr_connect.py"), concat!(include_str!("workspace.py"),"\n",include_str!("model_providers.py"),"\n",include_str!("role_profiles.py"),"\n",include_str!("local_backup.py"),"\n",include_str!("cloud_backup_bridge.py")), include_str!("cloud_backup_policy.py"), include_str!("cloud_backup_crypto.py"), include_str!("cloud_backup_archive.py"), include_str!("cloud_backup_github.py"), include_str!("cloud_backup_service.py")])
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .spawn()
        .map_err(|_| "start")?;
    let mut input = child.stdin.take().ok_or("input")?;
    writeln!(input, "{request}").map_err(|_| "input")?;
    let mut answer = Err("unavailable");
    for line in BufReader::new(child.stdout.take().ok_or("output")?).lines() {
        if let Ok(msg) = serde_json::from_str::<Value>(&line.map_err(|_| "output")?) {
            if let Some(apt) = msg.get("aptRequest") {
                let result = super::apt::exchange(&request, apt, progress);
                writeln!(input,"{}",json!({"error":result.err()})).map_err(|_|"input")?;
            } else if let Some(data) = msg.get("progress") {
                if let Some(ch) = progress {
                    let _ = ch.send(data.clone());
                }
            } else if let Some(value) = msg.get("result") {
                answer = Ok(value.clone())
            } else if msg["error"] == "changed" {
                answer = Err("changed")
            } else if let Some(reason) = msg["error"].as_str() {
                for known in ["apt_clock","apt_dns","apt_network","apt_tls","apt_signature","apt_disk",
                              "apt_apply","apt_index","apt_auth","apt_lock","apt_stale","apt_dpkg","auth_missing","timeout","workspace_codex","workspace_model","workspace_config","workspace_existing","workspace_source","workspace_python","workspace_service","workspace_cli","workspace_gateway","workspace_bridge","workspace_room","workspace_terminal","provider_browser","provider_status","provider_method","provider_probe","profile_invalid","profile_model","profile_consent","profile_locked","profile_upgrade","workspace_missing","backup_busy","backup_layout","backup_failed","backup_private","backup_space","backup_reverted","backup_recovery","cloud_failed","cloud_copy_exists","cloud_destination","selection","cloud_auth","cloud_access","cloud_missing","cloud_exists",
                              "cloud_decrypt_failed","cloud_remote_mismatch","cloud_oversize","cloud_project","cloud_schedule","cloud_vault"] {
                    if reason == known { answer = Err(known); }
                }
            }
        }
    }
    if !child.wait().map_err(|_| "exit")?.success() {
        return Err("exit");
    }
    answer
}
pub fn history() -> Result<Value> {
    provider(json!({"history":true}), None)
}
#[tauri::command]
pub async fn guide(window: tauri::Window, id: String) -> Result<()> {
    if window.label() != "main" {
        return Err("window");
    }
    tauri::async_runtime::spawn_blocking(move || provider(json!({"guide":id}), None).map(|_| ()))
        .await
        .map_err(|_| "guide")?
}
fn stop_path(id: &str) -> Result<std::path::PathBuf> {
    if id.len()!=32 || !id.bytes().all(|b| b.is_ascii_hexdigit()) { return Err("job"); }
    let home=std::env::var_os("HOME").ok_or("home")?;
    Ok(std::path::PathBuf::from(home).join(".local/share/ai-devstation").join(format!("stop-{id}")))
}
#[tauri::command]
pub fn request_stop(window: tauri::Window, job_id:String) -> Result<()> {
    if window.label()!="main" {return Err("window");}
    let path=stop_path(&job_id)?;
    std::fs::create_dir_all(path.parent().ok_or("home")?).map_err(|_|"stop")?;
    std::fs::File::create_new(path).map_err(|_|"stop")?;
    Ok(())
}
#[tauri::command]
pub async fn batch(
    job_id: String,
    after_refresh: Option<bool>,
    window: tauri::Window,
    ids: Vec<String>,
    excluded: Option<Vec<String>>,
    revision: Option<String>,
    editor: bool,
    oracle: bool,
    terminal_links: Option<bool>,
    shortcuts: Option<bool>,
    profile: String,
    remove: bool,
    action: Option<String>,
    progress: Channel<Value>,
) -> Result<Value> {
    if window.label() != "main" || super::BUSY.swap(true, Ordering::AcqRel) {
        return Err("busy");
    }
    let result = tauri::async_runtime::spawn_blocking(move || {
        if inspect(&Local, &Context::current()).platform.target != Target::Planned {
            return Err("platform");
        }
        let action = action.as_deref().unwrap_or("install");
        if !matches!(action, "install"|"update"|"reinstall") || (action!="install" && (remove || profile!="single")) {
            return Err("selection");
        }
        let all = Catalog::builtin().choices().map_err(|_| "catalog")?;
        if ids.is_empty() || ids.len() > all.len() || profile.is_empty() || profile.len()>120 || ids.iter().collect::<std::collections::HashSet<_>>().len()!=ids.len() {
            return Err("selection");
        }
        let excluded=excluded.unwrap_or_default();
        if excluded.iter().any(|d| ids.contains(d) || !all.iter().any(|t| &t.id==d)) ||
            excluded.iter().collect::<std::collections::HashSet<_>>().len()!=excluded.len() ||
            ((remove || action!="install") && !excluded.is_empty()) {
            return Err("selection");
        }
        let mut deps = serde_json::Map::new();
        for id in &ids {
            let t = all.iter().find(|t| t.id == *id).ok_or("selection")?;
            if !remove && action=="install" && !t.dependencies.iter().all(|d| ids.contains(d) || excluded.contains(d)) {
                return Err("selection");
            }
            // Omitted catalog dependencies never enter the executor's ordered queue.
            let selected_deps: Vec<_> = t.dependencies.iter().filter(|d| ids.contains(d)).collect();
            deps.insert(id.clone(), json!(selected_deps));
        }
        if remove {
            for t in &all { deps.insert(t.id.clone(),json!(t.dependencies)); }
        }
        let signal=stop_path(&job_id)?;
        let mut intent = ids.clone();
        intent.push(format!("excluded:{}", excluded.join("|")));
        intent.push(job_id.clone());
        intent.push(after_refresh.unwrap_or(false).to_string());
        intent.push(profile.clone());
        intent.push(action.into());
        intent.push(remove.to_string());
        if let Some(key) = revision.as_ref() {
            if REVIEW.lock().map_err(|_| "busy")?.take() != Some((intent.clone(), key.clone())) {
                return Err("changed");
            }
        }
        let result = provider(
            json!({"afterRefresh":after_refresh.unwrap_or(false),"jobId":job_id,"action":action,"ids":ids,"remove":remove,"profile":profile,"dependencies":deps,"revision":revision,"editor":editor,"oracle":oracle,"shortcuts":shortcuts.unwrap_or(true),"terminalLinks":terminal_links.unwrap_or(false)}),
            Some(&progress),
        );
        let _=std::fs::remove_file(signal);
        let mut plan=result?;
        plan["live"]=super::live_session().into();
        if revision.is_none() {
            let key = plan["revision"].as_str().ok_or("plan")?.to_owned();
            *REVIEW.lock().map_err(|_| "busy")? = Some((intent, key));
        }
        Ok(plan)
    })
    .await;
    super::BUSY.store(false, Ordering::Release);
    result.map_err(|_| "unavailable")?
}

#[cfg(test)]
mod cloud_tests {
    #[test]
    fn embedded_profiles_check_workspace() {
        let result = super::provider(serde_json::json!({"roleProfiles":{"op":"invalid","data":{}}}), None);
        assert!(matches!(result, Err("profile_invalid" | "workspace_missing" | "workspace_existing")));
    }

    #[test]
    fn embedded_provider_rejects_unknown_operation() {
        let result = super::provider(serde_json::json!({"cloudBackup":{"op":"invalid"}}), None);
        assert!(matches!(result, Err("selection" | "cloud_failed")));
    }
}
