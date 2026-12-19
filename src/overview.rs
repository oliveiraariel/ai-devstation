//! Read-only projection for the desktop. Never expose paths, unit contents or environment values.
use crate::{
    apt::{Apt, PackageSource},
    *,
};
use serde_json::{json, Value};

fn local_version(id: &str, inst: &Installation) -> Option<(String, &'static str)> {
    use std::os::unix::fs::MetadataExt;
    let path = &inst.resolved;
    match &inst.version {
        Version::Package(s)
            if s.len() <= 128
                && s.starts_with(|c: char| c.is_ascii_digit())
                && s.bytes()
                    .all(|c| c.is_ascii_alphanumeric() || b".+:~-".contains(&c)) =>
        {
            return Some((s.clone(), "dpkg"))
        }
        Version::NvmLabel(s) if tools::triplet(s).is_some() => return Some((s.clone(), "NVM")),
        _ => (),
    }
    if matches!(id, "npm" | "openclaw" | "code") {
        let parent = path.parent()?;
        let file = match id {
            "code" => parent.join("../resources/app/package.json"),
            "npm" => parent.parent()?.join("package.json"),
            _ => parent.join("package.json"),
        };
        let raw = Local.text(&file, 1024 * 1024).ok()?;
        let obj: Value = serde_json::from_str(&raw).ok()?;
        let v = obj["version"].as_str()?;
        if (obj["name"] == id
            || (id == "code" && (obj["name"] == "code-oss" || obj["name"] == "Code")))
            && tools::triplet(v).is_some()
        {
            return Some((v.into(), "package.json"));
        }
        return None;
    }
    // Never execute a workspace binary, shim or user-supplied PATH command.
    let dir = path.parent()?;
    let file = path.file_name()?.to_str()?;
    let trusted = path.ancestors().all(|p| {
        std::fs::symlink_metadata(p)
            .is_ok_and(|m| m.uid() == 0 && m.mode() & 0o022 == 0 && !m.is_symlink())
    });
    if !trusted
        || !(dir == std::path::Path::new("/usr/bin")
            || dir == std::path::Path::new("/usr/local/bin"))
    {
        return None;
    }
    let python = id == "python3"
        && file
            .strip_prefix("python3.")?
            .bytes()
            .all(|c| c.is_ascii_digit());
    if !python && (!matches!(id, "git" | "gh" | "node") || file != id) {
        return None;
    }
    let mut cmd = std::process::Command::new("/usr/bin/timeout");
    cmd.args(["--kill-after=1s", "2s"]).arg(path);
    if python {
        cmd.args(["-I", "-S"]);
    }
    let out = cmd
        .env_clear()
        .current_dir("/")
        .env("PATH", "/usr/bin:/bin")
        .env("HOME", "/nonexistent")
        .arg("--version")
        .output()
        .ok()?;
    if !out.status.success() {
        return None;
    }
    let text = std::str::from_utf8(&out.stdout).ok()?;
    let v = text
        .lines()
        .next()?
        .split_whitespace()
        .find(|v| tools::triplet(v).is_some())?;
    Some((v.into(), "--version"))
}
fn row(t: &Tool, apt: Option<&dyn PackageSource>) -> Value {
    let versions: Vec<_> = t
        .installations
        .iter()
        .enumerate()
        .map(|(i, inst)| {
            let value = local_version(t.name, inst);
            json!({
                "active": Some(i) == t.selected,
                "version": value.as_ref().map(|x| &x.0),
                "source": value.map(|x| x.1)
            })
        })
        .collect();
    let active = t.selected.and_then(|i| versions.get(i)).or_else(|| {
        if t.name == "code" && versions.len() == 1 {
            versions.first()
        } else {
            None
        }
    });
    let version = active.and_then(|a| a["version"].as_str());
    let source = active
        .and_then(|a| a["source"].as_str())
        .unwrap_or("unknown");
    let pkg = match t.name {
        "node" => "nodejs",
        name => name,
    };
    let python = t
        .selected
        .and_then(|i| t.installations.get(i))
        .filter(|i| {
            t.name == "python3" && i.resolved.parent() == Some(std::path::Path::new("/usr/bin"))
        })
        .and_then(|i| i.resolved.file_name()?.to_str())
        .filter(|n| {
            n.strip_prefix("python3.")
                .is_some_and(|s| !s.is_empty() && s.bytes().all(|b| b.is_ascii_digit()))
        });
    let pkg = python.unwrap_or(pkg);
    let available = apt
        .and_then(|a| a.offer(pkg).ok())
        .filter(|o| o.package == pkg);
    let system = python.is_some()
        && version.is_some_and(|v| {
            available
                .as_ref()
                .and_then(|o| o.installed.as_deref())
                .is_some_and(|s| s.split('-').next() == v.split('-').next())
        });
    let (version, source) = if system {
        (
            available.as_ref().and_then(|o| o.installed.as_deref()),
            "dpkg",
        )
    } else {
        (version, source)
    };
    let offer = version.filter(|_| source == "dpkg").and_then(|v| {
        available
            .as_ref()
            .filter(|o| o.package == pkg && o.installed.as_deref() == Some(v))
    });
    json!({"systemPython":python.is_some(),"id":t.name,"presence":format!("{:?}",t.presence),"copies":t.installations.len(),"versions":versions,
        "download":available.as_ref().map(|o|o.bytes),"version":version,"source":source,"candidate":offer.as_ref().map(|o|&o.candidate),
        "freshness":offer.map_or(Freshness::Unknown,|o|o.freshness.clone()),"partial":t.issue.is_some()})
}
pub fn overview() -> Value {
    let mut inv = inspect(&Local, &Context::current());
    // A running desktop may predate the creation of ~/.local/bin.
    if let Some(home) = std::env::var_os("HOME")
        .map(std::path::PathBuf::from)
        .filter(|h| h.is_absolute())
    {
        let path = home.join(".local/bin/code");
        if let Ok(resolved) = Local.executable(&path) {
            if resolved == home.join(".local/share/ai-devstation/vscode/bin/code") {
                if let Some(t) = inv
                    .tools
                    .iter_mut()
                    .find(|t| t.name == "code" && t.installations.is_empty())
                {
                    t.installations.push(Installation {
                        path,
                        resolved,
                        version: Version::Unknown,
                    });
                    t.presence = Presence::Present;
                }
            }
        }
    }
    let p = &inv.platform;
    let desktop = p.desktop.as_deref().and_then(|s| {
        s.split(':')
            .find_map(|v| match v.to_ascii_lowercase().as_str() {
                "gnome" => Some("GNOME"),
                "cinnamon" | "x-cinnamon" => Some("Cinnamon"),
                "kde" => Some("KDE"),
                "xfce" => Some("Xfce"),
                _ => None,
            })
    });
    let rows = std::thread::scope(|scope| {
        let handles: Vec<_> = inv
            .tools
            .iter()
            .map(|t| {
                scope.spawn(move || {
                    row(
                        t,
                        Apt::local().ok().as_ref().map(|a| a as &dyn PackageSource),
                    )
                })
            })
            .collect();
        handles
            .into_iter()
            .map(|h| h.join().expect("inventory worker"))
            .collect::<Vec<_>>()
    });
    let services: Vec<_> = inv
        .services
        .iter()
        .map(|s| json!({"unit":s.unit,"relation":format!("{:?}",inv.node_relation(s.unit))}))
        .collect();
    let on_path = |name: &str| {
        std::env::var_os("PATH").is_some_and(|path| {
            std::env::split_paths(&path)
                .any(|dir| dir.is_absolute() && Local.executable(&dir.join(name)).is_ok())
        })
    };
    let mut environment = serde_json::Map::new();
    for name in [
        "git", "python3", "code", "sqlite3", "podman", "node", "npm", "openclaw", "gh", "curl",
        "unzip", "java", "javac", "php", "composer", "go", "rustc", "cargo", "gcc", "docker",
        "dotnet", "ruby",
    ] {
        environment.insert(name.into(), json!(on_path(name)));
    }
    environment.insert(
        "JAVA_HOME".into(),
        json!(std::env::var_os("JAVA_HOME").is_some_and(|p| {
            let path = std::path::PathBuf::from(p);
            path.is_absolute() && Local.executable(&path.join("bin/java")).is_ok()
        })),
    );
    environment.insert(
        "ca-certificates".into(),
        json!(std::path::Path::new("/etc/ssl/certs/ca-certificates.crt").is_file()),
    );
    json!({"environment":environment,"time":inv.observed_at.duration_since(SystemTime::UNIX_EPOCH).unwrap_or_default().as_secs(),
    "os":p.distribution,"release":p.version,"arch":p.architecture,"desktop":desktop,
    "target":format!("{:?}",p.target),"tools":rows,"services":services})
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn multiple_node_versions_use_selected_only() {
        let installs = ["v22.0.0", "v24.1.0"].map(|v| Installation {
            path: "/private".into(),
            resolved: "/private".into(),
            version: Version::NvmLabel(v.into()),
        });
        let t = Tool {
            name: "node",
            presence: Presence::Present,
            installations: Vec::from(installs),
            selected: Some(1),
            issue: None,
        };
        let view = row(&t, None);
        assert_eq!(view["versions"][0]["active"], false);
        assert_eq!(view["versions"][1]["active"], true);
        assert_eq!(view["version"], "v24.1.0");
        assert!(!view.to_string().contains("private"));
    }
    #[test]
    fn no_paths_or_unverified_updates() {
        let mut t = Tool {
            name: "node",
            presence: Presence::Present,
            installations: vec![Installation {
                path: "/secret".into(),
                resolved: "/secret".into(),
                version: Version::NvmLabel("v24.0.0".into()),
            }],
            selected: Some(0),
            issue: None,
        };
        let v = row(&t, None);
        assert_eq!(v["version"], "v24.0.0");
        assert_eq!(v["freshness"], "Unknown");
        assert!(!v.to_string().contains("secret"));
        t.selected = None;
        assert!(row(&t, None)["version"].is_null());
        t.installations.clear();
        t.presence = Presence::Unknown;
        assert_eq!(row(&t, None)["presence"], "Unknown");
    }
}
