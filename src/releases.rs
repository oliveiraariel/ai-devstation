//! Fixed public feeds. No local inventory, paths or user-supplied URLs go to the network.
use crate::tools::triplet;
use serde_json::{json, Value};
use std::{
    process::{Command, Stdio},
    time::SystemTime,
};
const FEEDS: [(&str, &str); 7] = [
    ("git", "https://www.kernel.org/pub/software/scm/git/"),
    ("gh", "https://api.github.com/repos/cli/cli/releases/latest"),
    (
        "code",
        "https://update.code.visualstudio.com/api/releases/stable",
    ),
    ("python3", "https://www.python.org/downloads/source/"),
    ("node", "https://nodejs.org/dist/index.json"),
    ("npm", "https://registry.npmjs.org/npm/latest"),
    ("openclaw", "https://registry.npmjs.org/openclaw/latest"),
];

fn parse(id: &str, body: &str) -> Option<Value> {
    let mut versions = vec![];
    let mut add = |v: &str, lts: bool| {
        if let Some(n) = triplet(v) {
            versions.push((n, lts))
        }
    };
    match id {
        "git" | "python3" => {
            for link in body.split("href=\"").skip(1) {
                let file = link.split('"').next()?;
                let v = if id == "git" {
                    file.strip_prefix("git-")
                        .and_then(|s| s.strip_suffix(".tar.xz"))
                } else {
                    file.rsplit('/')
                        .next()?
                        .strip_prefix("Python-")
                        .and_then(|v| v.strip_suffix(".tgz").or_else(|| v.strip_suffix(".tar.xz")))
                };
                if let Some(v) = v {
                    add(v, false)
                }
            }
        }
        _ => {
            let data: Value = serde_json::from_str(body).ok()?;
            match id {
                "node" => {
                    for row in data.as_array()? {
                        if let Some(v) = row["version"].as_str() {
                            add(v, row["lts"].is_string())
                        }
                    }
                }
                "code" => {
                    for row in data.as_array()? {
                        add(row.as_str()?, false)
                    }
                }
                "gh" if data["draft"] == false && data["prerelease"] == false => {
                    add(data["tag_name"].as_str()?, false)
                }
                "npm" | "openclaw" if data["name"] == id => add(data["version"].as_str()?, false),
                _ => return None,
            }
        }
    }
    versions.sort_unstable();
    versions.reverse();
    let label = |v: &[u64; 3]| format!("{}.{}.{}", v[0], v[1], v[2]);
    let latest = label(&versions.first()?.0);
    let mut lines = std::collections::BTreeMap::new();
    for (v, lts) in versions {
        if id == "python3" || lts {
            let key = if lts {
                v[0].to_string()
            } else {
                format!("{}.{}", v[0], v[1])
            };
            lines.entry(key).or_insert_with(|| label(&v));
        }
    }
    Some(json!({"latest":latest,"lines":lines}))
}
fn fetch(id: &str, url: &str) -> Option<Value> {
    let out = Command::new("/usr/bin/curl")
        .env_clear()
        .current_dir("/")
        .stdin(Stdio::null())
        .stderr(Stdio::null())
        .args([
            "--disable",
            "--proto",
            "=https",
            "--fail",
            "--silent",
            "--connect-timeout",
            "4",
            "--max-time",
            "10",
            "--max-filesize",
            "2097152",
            "--user-agent",
            "AI-DevStation/0.1",
            url,
        ])
        .output()
        .ok()?;
    if !out.status.success() || out.stdout.len() > 2097152 {
        return None;
    }
    parse(id, std::str::from_utf8(&out.stdout).ok()?)
}
pub fn releases() -> Value {
    let mut result = json!({});
    std::thread::scope(|s| {
        let jobs: Vec<_> = FEEDS
            .iter()
            .map(|&(id, url)| (id, s.spawn(move || fetch(id, url))))
            .collect();
        for (id, job) in jobs {
            result[id] = json!(job.join().ok().flatten())
        }
    });
    result["time"] = json!(SystemTime::now()
        .duration_since(SystemTime::UNIX_EPOCH)
        .unwrap_or_default()
        .as_secs());
    result
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn channels() {
        assert_eq!(parse("git",r#"<a href="git-2.9.4.tar.xz"><a href="git-2.10.0.tar.xz"><a href="git-2.11.0-rc1.tar.xz">"#).unwrap()["latest"],"2.10.0");
        assert_eq!(
            parse(
                "python3",
                r#"<a href="Python-3.13.2.tgz"><a href="Python-3.14.1.tar.xz">"#
            )
            .unwrap()["lines"]["3.13"],
            "3.13.2"
        );
        let n = parse(
            "node",
            r#"[{"version":"v26.1.0","lts":false},{"version":"v24.8.0","lts":"x"}]"#,
        )
        .unwrap();
        assert_eq!(n["latest"], "26.1.0");
        assert_eq!(n["lines"]["24"], "24.8.0");
        assert!(n["lines"]["26"].is_null());
        assert_eq!(
            parse("code", r#"["1.3.2","1.2.0"]"#).unwrap()["latest"],
            "1.3.2"
        );
        assert_eq!(
            parse(
                "gh",
                r#"{"tag_name":"v2.1.3","draft":false,"prerelease":false}"#
            )
            .unwrap()["latest"],
            "2.1.3"
        );
        for id in ["npm", "openclaw"] {
            assert!(parse(id, &json!({"name":id,"version":"2.2.1"}).to_string()).is_some());
            assert!(parse(id, r#"{"name":"npm","version":"1.0.0-beta"}"#).is_none());
        }
        for (id, _) in FEEDS {
            assert!(parse(id, "bad data").is_none())
        }
    }
}
