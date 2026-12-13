#![forbid(unsafe_code)]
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
fn main() {
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![inventory, releases])
        .run(tauri::generate_context!())
        .expect("AI DevStation");
}
