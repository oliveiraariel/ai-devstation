//! Explicit GitHub.com operations. The desktop never receives CLI output or tokens.
use serde_json::{json, Value};
use std::{
    io::{BufRead, BufReader, Read},
    process::{Child, Command, Stdio},
    sync::{Arc, Mutex},
    thread,
    time::{Duration, Instant},
};

type Result<T> = std::result::Result<T, &'static str>;
const GH: &str = "/usr/bin/gh";
const DEVICE: &str = "https://github.com/login/device";
const LIMIT: Duration = Duration::from_secs(900);
static FLOW: Mutex<Option<Login>> = Mutex::new(None);

fn command() -> Command {
    let mut c = Command::new(GH);
    for k in [
        "GH_TOKEN",
        "GITHUB_TOKEN",
        "GH_ENTERPRISE_TOKEN",
        "GITHUB_ENTERPRISE_TOKEN",
        "GH_DEBUG",
        "GH_FORCE_TTY",
        "CLICOLOR_FORCE",
        "GH_HOST",
    ] {
        c.env_remove(k);
    }
    c.env("PATH", "/usr/bin:/bin")
        .env("GH_NO_UPDATE_NOTIFIER", "1")
        .env("GH_NO_EXTENSION_UPDATE_NOTIFIER", "1")
        .env("GH_PROMPT_DISABLED", "1")
        .env("GH_BROWSER", "/usr/bin/true")
        .env("GH_PAGER", "cat")
        .env("NO_COLOR", "1")
        .env("LC_ALL", "C.UTF-8")
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped());
    c
}

fn run(cmd: &mut Command) -> Result<(bool, String, String)> {
    let mut child = cmd.spawn().map_err(|_| "github_cli")?;
    let drain = |mut pipe: Box<dyn Read + Send>| {
        thread::spawn(move || {
            let mut bytes = Vec::new();
            let _ = pipe.read_to_end(&mut bytes);
            String::from_utf8_lossy(&bytes).into_owned()
        })
    };
    let stdout = drain(Box::new(child.stdout.take().ok_or("github_cli")?));
    let stderr = drain(Box::new(child.stderr.take().ok_or("github_cli")?));
    let start = Instant::now();
    loop {
        if let Some(status) = child.try_wait().map_err(|_| "github_cli")? {
            return Ok((
                status.success(),
                stdout.join().unwrap_or_default(),
                stderr.join().unwrap_or_default(),
            ));
        }
        if start.elapsed() > Duration::from_secs(35) {
            let _ = child.kill();
            let _ = child.wait();
            return Err("github_network");
        }
        thread::sleep(Duration::from_millis(60));
    }
}

fn username(name: &str) -> bool {
    !name.is_empty()
        && name.len() <= 100
        && name.as_bytes()[0].is_ascii_alphanumeric()
        && name
            .bytes()
            .all(|b| b.is_ascii_alphanumeric() || b"-_".contains(&b))
}

fn accounts(status: &str) -> Vec<String> {
    let mut names = Vec::new();
    for line in status.lines() {
        let Some((_, s)) = line
            .split_once("github.com account ")
            .or_else(|| line.split_once("github.com as "))
        else {
            continue;
        };
        let name = s.split_ascii_whitespace().next().unwrap_or_default();
        if username(name) && !names.iter().any(|n| n == name) {
            names.push(name.to_owned())
        }
    }
    names
}

fn classify(raw: &str) -> &'static str {
    let s = raw.to_ascii_lowercase();
    if s.contains("expired_token")
        || s.contains("token expired")
        || s.contains("device code has expired")
        || s.contains("code expired")
        || s.contains("code has expired")
    {
        "expired"
    } else if s.contains("access_denied") || s.contains("access denied") {
        "denied"
    } else if s.contains("401")
        || s.contains("bad credentials")
        || s.contains("token") && s.contains("invalid")
    {
        "revoked"
    } else if s.contains("rate limit") || s.contains("429") {
        "limited"
    } else if s.contains("403") {
        "forbidden"
    } else if s.contains("404") {
        "missing"
    } else if s.contains("not logged") || s.contains("gh auth login") {
        "disconnected"
    } else {
        "network"
    }
}

fn api(endpoint: &str) -> Result<Value> {
    let (ok, out, err) = run(command().args([
        "api",
        "--hostname",
        "github.com",
        "--method",
        "GET",
        endpoint,
    ]))?;
    if !ok {
        return Err(classify(&err));
    }
    serde_json::from_str(&out).map_err(|_| "network")
}

fn inspect() -> Result<Value> {
    let (_, out, err) = run(command().args(["auth", "status", "--hostname", "github.com"]))?;
    let status = format!("{out}\n{err}");
    let names = accounts(&status);
    let mut value = json!({"accounts":names,
        "plain":status.lines().any(|l|l.contains("hosts.yml") && l.contains("github.com"))});
    if names.is_empty() && classify(&status) == "disconnected" {
        value["state"] = json!("disconnected");
        return Ok(value);
    }
    match api("user") {
        Ok(user) => {
            let name = user["login"]
                .as_str()
                .filter(|s| username(s))
                .ok_or("network")?;
            value["login"] = json!(name);
            value["state"] = json!("connected");
            if !names.iter().any(|n| n == name) {
                value["accounts"].as_array_mut().unwrap().push(json!(name))
            }
        }
        Err(reason) => value["state"] = json!(reason),
    }
    Ok(value)
}

fn repo_access(repo: &str, result: Result<Value>) -> Value {
    match result {
        Ok(info) => {
            json!({"repository":repo,"state":"found","read":info["permissions"]["pull"].as_bool(),
            "write":info["permissions"]["push"].as_bool(),"private":info["private"].as_bool(),
            "archived":info["archived"].as_bool()})
        }
        Err(reason) => json!({"repository":repo,"state":reason}),
    }
}

#[derive(Default)]
struct Output {
    code: Option<String>,
    failure: Option<&'static str>,
    plain: bool,
}
impl Output {
    fn line(&mut self, line: &str) {
        if let Some((_, word)) = line.split_once("one-time code:") {
            let code = word.trim();
            if code.len() == 9
                && code.as_bytes()[4] == b'-'
                && code
                    .bytes()
                    .enumerate()
                    .all(|(i, b)| i == 4 || b.is_ascii_uppercase() || b.is_ascii_digit())
            {
                self.code = Some(code.to_owned())
            }
        }
        if line.contains("plain text") || line.contains("plaintext") {
            self.plain = true
        }
        let err = classify(line);
        if matches!(err, "expired" | "denied" | "limited" | "forbidden") {
            self.failure = Some(err)
        }
    }
}

struct Login {
    child: Child,
    start: Instant,
    output: Arc<Mutex<Output>>,
    readers: Vec<thread::JoinHandle<()>>,
}
impl Drop for Login {
    fn drop(&mut self) {
        let _ = self.child.kill();
        let _ = self.child.wait();
    }
}
// Check the standard Secret Service collection without reading any entry.
fn keyring_ready() -> bool {
    let call = |path: &str, args: &[&str]| {
        let mut dbus = Command::new("/usr/bin/gdbus");
        dbus.args([
            "call",
            "--session",
            "--timeout",
            "5",
            "--dest",
            "org.freedesktop.secrets",
            "--object-path",
            path,
            "--method",
        ])
        .args(args)
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped());
        run(&mut dbus)
    };
    let Ok((true, answer, _)) = call(
        "/org/freedesktop/secrets",
        &["org.freedesktop.Secret.Service.ReadAlias", "default"],
    ) else {
        return false;
    };
    let Some(path) = answer.split('\'').nth(1) else {
        return false;
    };
    if !path.starts_with("/org/freedesktop/secrets/collection/") {
        return false;
    }
    matches!(call(path,&["org.freedesktop.DBus.Properties.Get","org.freedesktop.Secret.Collection","Locked"]),
        Ok((true,reply,_)) if reply.trim()=="(<false>,)")
}

pub fn shutdown() {
    if let Ok(mut flow) = FLOW.try_lock() {
        *flow = None;
    }
}

fn begin() -> Result<Login> {
    if !std::path::Path::new(GH).is_file() {
        return Err("github_cli");
    }
    if !keyring_ready() {
        return Err("github_keyring");
    }
    let child = command()
        .args([
            "auth",
            "login",
            "--hostname",
            "github.com",
            "--git-protocol",
            "https",
            "--web",
        ])
        .spawn()
        .map_err(|_| "github_cli")?;
    monitor(child)
}
fn monitor(mut child: Child) -> Result<Login> {
    let output = Arc::new(Mutex::new(Output::default()));
    let mut readers = Vec::new();
    let pipes: [Box<dyn Read + Send>; 2] = [
        Box::new(child.stdout.take().ok_or("github_cli")?),
        Box::new(child.stderr.take().ok_or("github_cli")?),
    ];
    for pipe in pipes {
        let shared = output.clone();
        readers.push(thread::spawn(move || {
            for line in BufReader::new(pipe)
                .lines()
                .map_while(std::result::Result::ok)
            {
                if let Ok(mut state) = shared.lock() {
                    state.line(&line)
                }
            }
        }))
    }
    Ok(Login {
        child,
        start: Instant::now(),
        readers,
        output,
    })
}

fn poll(flow: &mut Option<Login>, cancel: bool) -> Result<Value> {
    let login = flow.as_mut().ok_or("github_idle")?;
    if let Some(exit) = login.child.try_wait().map_err(|_| "github_cli")? {
        let mut done = flow.take().unwrap();
        for handle in done.readers.drain(..) {
            let _ = handle.join();
        }
        let state = done.output.lock().map_err(|_| "github_cli")?;
        if !exit.success() {
            return Ok(json!({"event":state.failure.unwrap_or("network")}));
        }
        let mut value = inspect()?;
        if state.plain {
            value["plain"] = json!(true)
        }
        value["event"] = json!("login");
        return Ok(value);
    }
    if cancel || login.start.elapsed() >= LIMIT {
        *flow = None;
        return Ok(json!({"event":if cancel{"cancelled"}else{"expired"}}));
    }
    let state = login.output.lock().map_err(|_| "github_cli")?;
    Ok(json!({"event":"pending","code":state.code}))
}

// Newer gh versions revoke some credentials by default. Never infer a safe
// default when a CLI build has unrecognized logout semantics.
fn local_logout_flag(help: &str) -> Result<Option<&'static str>> {
    if help.contains("--no-revoke") {
        Ok(Some("--no-revoke"))
    } else if help.contains("does not invalidate authentication tokens")
        || help.contains("will not revoke the authentication token")
    {
        Ok(None)
    } else {
        Err("github_account")
    }
}

/// Called only from the main window. No arbitrary CLI options, hosts or URLs.
pub fn action(op: &str, arg: &str) -> Result<Value> {
    let mut guard = FLOW.try_lock().map_err(|_| "github_busy")?;
    if op == "cancel" || op == "poll" {
        if guard.is_none() && op == "poll" {
            return Ok(json!({"event":"expired"}));
        }
        return poll(&mut guard, op == "cancel");
    }
    if op == "browser" {
        let flow = guard.as_ref().ok_or("github_idle")?;
        if flow.start.elapsed() >= LIMIT
            || flow.output.lock().map_err(|_| "github_cli")?.code.is_none()
        {
            return Err("github_idle");
        }
        thread::spawn(|| {
            let _ = Command::new("/usr/bin/xdg-open")
                .arg(DEVICE)
                .stdin(Stdio::null())
                .stdout(Stdio::null())
                .stderr(Stdio::null())
                .status();
        });
        return Ok(json!({"event":"opened"}));
    }
    if guard.is_some() {
        return poll(&mut guard, false);
    }
    match op {
        "status" => inspect(),
        "login" => {
            let session = begin()?;
            let started = session.start;
            *guard = Some(session);
            // A closed dialog must not keep a code or an orphan CLI indefinitely.
            thread::spawn(move || {
                thread::sleep(LIMIT + Duration::from_secs(3));
                if let Ok(mut slot) = FLOW.lock() {
                    if slot.as_ref().is_some_and(|login| login.start == started) {
                        *slot = None;
                    }
                }
            });
            poll(&mut guard, false)
        }
        "switch" | "logout" if username(arg) => {
            let info = inspect()?;
            if !info["accounts"]
                .as_array()
                .is_some_and(|a| a.iter().any(|v| v == arg))
            {
                return Err("selection");
            }
            let mut cmd = command();
            cmd.args(["auth", op, "--hostname", "github.com", "--user", arg]);
            if op == "logout" {
                let (valid, help, _) = run(command().args(["auth", "logout", "--help"]))?;
                if !valid {
                    return Err("github_account");
                }
                if let Some(flag) = local_logout_flag(&help)? {
                    cmd.arg(flag);
                }
            }
            let (ok, _, _) = run(&mut cmd)?;
            if !ok {
                return Err("github_account");
            }
            let mut value = inspect()?;
            value["event"] = json!(op);
            Ok(value)
        }
        "repository"
            if super::repository(arg)
                && arg
                    .split_once('/')
                    .is_some_and(|(owner, _)| username(owner)) =>
        {
            Ok(repo_access(arg, api(&format!("repos/{arg}"))))
        }
        _ => Err("selection"),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn local_logout_is_version_aware() {
        assert_eq!(
            local_logout_flag("Use --no-revoke for local-only logout"),
            Ok(Some("--no-revoke"))
        );
        assert_eq!(
            local_logout_flag("This command does not invalidate authentication tokens."),
            Ok(None)
        );
        assert!(local_logout_flag("unknown version").is_err());
    }

    #[test]
    fn status_never_returns_the_cli_log() {
        let raw="  ✓ Logged in to github.com account alice (keyring)\n - Token: hidden_test_value\n  X Failed to log in to github.com account bob-2 (default)\n  ✓ Logged in to github.com as alice\n";
        assert_eq!(accounts(raw), vec!["alice", "bob-2"]);
        assert!(accounts("github.com account --help").is_empty());
    }

    #[test]
    fn only_the_device_code_reaches_the_panel() {
        let mut out = Output::default();
        out.line("Token: fake-not-a-device-code");
        out.line("one-time code: 1234-5678 and unexpected data");
        assert_eq!(out.code, None);
        out.line("! First copy your one-time code: A123-BC45");
        assert_eq!(out.code.as_deref(), Some("A123-BC45"));
        out.line("Credentials saved in plain text");
        assert!(out.plain);
    }

    #[test]
    fn no_environment_token_or_implicit_browser() {
        let cmd = command();
        let env = cmd.get_envs().collect::<std::collections::HashMap<_, _>>();
        for key in ["GH_TOKEN", "GITHUB_TOKEN", "GH_DEBUG", "GH_HOST"] {
            assert_eq!(env[std::ffi::OsStr::new(key)], None);
        }
        assert_eq!(
            env[std::ffi::OsStr::new("GH_BROWSER")].unwrap(),
            "/usr/bin/true"
        );
    }

    #[test]
    fn rejects_unknown_calls_and_unsafe_repositories() {
        for value in [
            "../repo",
            "-h/x",
            "org/..",
            "org/r?token=x",
            "org/r;cmd",
            "org/sub/r",
            "org/r#x",
            "https://github.com/org/r",
        ] {
            assert_eq!(action("repository", value), Err("selection"));
        }
        assert_eq!(action("switch", "--help"), Err("selection"));
        assert_eq!(action("create", ""), Err("selection"));
    }

    #[test]
    fn permissions_and_private_repository_are_independent() {
        let v = repo_access(
            "org/r",
            Ok(
                json!({"private":true,"permissions":{"pull":true,"push":false},"unrelated":"private data"}),
            ),
        );
        assert_eq!(v["read"], true);
        assert_eq!(v["write"], false);
        assert_eq!(v["private"], true);
        assert!(!v.to_string().contains("private data"));
        assert!(repo_access("org/r", Ok(json!({})))["write"].is_null());
        assert_eq!(repo_access("org/r", Err("missing"))["state"], "missing");
    }

    #[test]
    fn handles_auth_errors() {
        for (message, expected) in [
            ("HTTP 401: Bad credentials", "revoked"),
            ("HTTP 403", "forbidden"),
            ("HTTP 404", "missing"),
            ("HTTP 403 rate limit exceeded", "limited"),
            ("expired_token", "expired"),
            ("access_denied", "denied"),
            ("not logged in", "disconnected"),
            ("connection refused", "network"),
        ] {
            assert_eq!(classify(message), expected);
        }
    }
    fn sleeping_cli() -> Login {
        monitor(
            Command::new("/usr/bin/sleep")
                .arg("30")
                .stdout(Stdio::piped())
                .stderr(Stdio::piped())
                .spawn()
                .unwrap(),
        )
        .unwrap()
    }
    #[test]
    fn cancel_destroys_pending_login() {
        let mut slot = Some(sleeping_cli());
        assert_eq!(poll(&mut slot, true).unwrap()["event"], "cancelled");
        assert!(slot.is_none());
    }
    #[test]
    fn deadline_expires_without_connecting() {
        let mut slot = Some(sleeping_cli());
        slot.as_mut().unwrap().start -= LIMIT;
        assert_eq!(poll(&mut slot, false).unwrap()["event"], "expired");
        assert!(slot.is_none());
    }
}
