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
        "{sources}\nEDITOR={{'__name__':'signed_editor'}}\nexec({},EDITOR)\n{}",
        serde_json::to_string(include_str!("../../../src/editor/provider.py"))
            .map_err(|_| "provider")?,
        concat!(include_str!("shortcuts.py"),"\n",include_str!("install.py"))
    );
    let mut child = Command::new("/usr/bin/python3")
        .args(["-I", "-B", "-S", "-c", &script])
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .spawn()
        .map_err(|_| "start")?;
    child
        .stdin
        .take()
        .ok_or("input")?
        .write_all(request.to_string().as_bytes())
        .map_err(|_| "input")?;
    let mut answer = Err("unavailable");
    for line in BufReader::new(child.stdout.take().ok_or("output")?).lines() {
        if let Ok(msg) = serde_json::from_str::<Value>(&line.map_err(|_| "output")?) {
            if let Some(data) = msg.get("progress") {
                if let Some(ch) = progress {
                    let _ = ch.send(data.clone());
                }
            } else if let Some(value) = msg.get("result") {
                answer = Ok(value.clone())
            } else if msg["error"] == "changed" {
                answer = Err("changed")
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
#[tauri::command]
pub async fn batch(
    window: tauri::Window,
    ids: Vec<String>,
    revision: Option<String>,
    editor: bool,
    oracle: bool,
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
        let mut deps = serde_json::Map::new();
        for id in &ids {
            let t = all.iter().find(|t| t.id == *id).ok_or("selection")?;
            if !remove && action=="install" && !t.dependencies.iter().all(|d| ids.contains(d)) {
                return Err("selection");
            }
            deps.insert(id.clone(), json!(t.dependencies));
        }
        if remove {
            for t in &all { deps.insert(t.id.clone(),json!(t.dependencies)); }
        }
        let mut intent = ids.clone();
        intent.push(profile.clone());
        intent.push(action.into());
        intent.push(remove.to_string());
        if let Some(key) = revision.as_ref() {
            if REVIEW.lock().map_err(|_| "busy")?.take() != Some((intent.clone(), key.clone())) {
                return Err("changed");
            }
        }
        let plan = provider(
            json!({"action":action,"ids":ids,"remove":remove,"profile":profile,"dependencies":deps,"revision":revision,"editor":editor,"oracle":oracle,"shortcuts":shortcuts.unwrap_or(true)}),
            Some(&progress),
        )?;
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
