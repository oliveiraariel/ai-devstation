#![forbid(unsafe_code)]
mod batch;
use std::sync::atomic::{AtomicBool, Ordering};

static BUSY: AtomicBool = AtomicBool::new(false);

#[tauri::command]
async fn inventory() -> Result<serde_json::Value, &'static str> {
    if BUSY.swap(true, Ordering::AcqRel) {
        return Err("busy");
    }
    let result = tauri::async_runtime::spawn_blocking(ai_devstation::overview::overview).await;
    BUSY.store(false, Ordering::Release);
    result.map_err(|_| "unavailable")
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
    progress: tauri::ipc::Channel<String>,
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
            let outcome = editor::apply(&key, || {
                let _ = progress.send("ready".into());
            })?;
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
async fn study_lab() -> Result<String, &'static str> {
    if BUSY.swap(true, Ordering::AcqRel) {
        return Err("busy");
    }
    let result = tauri::async_runtime::spawn_blocking(|| {
        let out = std::process::Command::new("/usr/bin/python3")
            .args(["-I", "-B", "-c", include_str!("study.py")])
            .output()
            .map_err(|_| "unavailable")?;
        if !out.status.success() {
            return Err("unavailable");
        }
        Ok(String::from_utf8_lossy(&out.stdout).trim().to_owned())
    })
    .await;
    BUSY.store(false, Ordering::Release);
    result.map_err(|_| "unavailable")?
}
fn main() {
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![
            batch::batch,
            batch::guide,
            study_lab,
            interface_zoom,
            inventory,
            releases,
            local_history,
            editor
        ])
        .run(tauri::generate_context!())
        .expect("AI DevStation");
}
