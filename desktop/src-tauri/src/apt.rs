// The privileged child is private to this process. Its pipe accepts one reviewed plan.
use serde_json::{json, Value};
use std::{
    io::{BufRead, BufReader, Read, Write},
    process::{Child, ChildStdout, Command, Stdio},
    sync::Mutex,
};
use tauri::ipc::Channel;

struct Session {
    job: String,
    child: Child,
    reader: BufReader<ChildStdout>,
}

static SESSION: Mutex<Option<Session>> = Mutex::new(None);

impl Drop for Session {
    fn drop(&mut self) {
        // EOF cancels a waiting helper. Never interrupt dpkg during a write.
        self.child.stdin.take();
        let _ = self.child.wait();
    }
}

impl Session {
    fn start(job: &str, prompt: &str) -> Result<Self, &'static str> {
        let mut child = Command::new("/usr/bin/pkexec")
            .args([
                "--disable-internal-agent",
                "/usr/lib/devstation/beta-2-20/apt-session",
                prompt,
            ])
            .current_dir("/")
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::null())
            .spawn()
            .map_err(|_| "auth_missing")?;
        let reader = BufReader::new(child.stdout.take().ok_or("apt_apply")?);
        Ok(Self {
            job: job.into(),
            child,
            reader,
        })
    }

    fn exchange(
        &mut self,
        msg: &Value,
        refresh: bool,
        progress: Option<&Channel<Value>>,
    ) -> Result<(), String> {
        let input = self.child.stdin.as_mut().ok_or("changed")?;
        writeln!(input, "{msg}").map_err(|_| "changed")?;
        for line in self.reader.by_ref().lines() {
            let mut data: Value =
                serde_json::from_str(&line.map_err(|_| "apt_apply")?).map_err(|_| "apt_apply")?;
            if data[if refresh { "ready" } else { "done" }] == true {
                return Ok(());
            }
            if let Some(reason) = data["error"].as_str() {
                return Err(reason.into());
            }
            if let (Some(ch), Some(row)) = (progress, data["progress"].as_object_mut()) {
                row.insert("phase".into(), json!(if refresh { "index" } else { "apt" }));
                let _ = ch.send(json!(row));
            }
        }
        match self.child.wait().ok().and_then(|s| s.code()) {
            Some(126 | 127) => Err("apt_auth".into()),
            _ => Err("apt_apply".into()),
        }
    }
}

pub fn exchange(
    request: &Value,
    msg: &Value,
    progress: Option<&Channel<Value>>,
) -> Result<(), String> {
    let job = request["jobId"].as_str().ok_or("changed")?;
    let mut slot = SESSION.lock().map_err(|_| "busy")?;
    if request["refreshApt"] == true {
        *slot = None;
        let language = request["language"].as_str().ok_or("changed")?;
        let action = request["action"].as_str().ok_or("changed")?;
        if !matches!(language, "pt" | "en")
            || !matches!(action, "install" | "update" | "reinstall")
            || msg["action"] != action
        {
            return Err("changed".into());
        }
        let mut session = Session::start(job, &format!("{language}-{action}"))?;
        session.exchange(msg, true, progress)?;
        *slot = Some(session);
        Ok(())
    } else {
        if !request["revision"].is_string()
            || request["afterRefresh"] != true
            || slot.as_ref().map(|s| s.job.as_str()) != Some(job)
        {
            return Err("changed".into());
        }
        slot.take().ok_or("changed")?.exchange(msg, false, progress)
    }
}

#[tauri::command]
pub async fn end_apt(job_id: String) {
    let _ = tauri::async_runtime::spawn_blocking(move || {
        if let Ok(mut slot) = SESSION.lock() {
            if slot.as_ref().map(|s| s.job.as_str()) == Some(&job_id) {
                *slot = None;
            }
        }
    })
    .await;
}
