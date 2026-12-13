//! Read-only projection for the desktop. Never expose paths, unit contents or environment values.
use crate::{
    apt::{Apt, PackageSource},
    *,
};
use serde_json::{json, Value};

fn row(t: &Tool, apt: Option<&dyn PackageSource>) -> Value {
    let active = t.selected.and_then(|i| t.installations.get(i));
    let (version, source) = match active.map(|a| &a.version) {
        Some(Version::Package(s)) => (Some(s), "dpkg"),
        Some(Version::NvmLabel(s)) => (Some(s), "NVM"),
        _ => (None, "unknown"),
    };
    let version = version.filter(|s| {
        s.len() <= 128
            && s.starts_with(|c: char| c.is_ascii_digit() || c == 'v')
            && s.bytes()
                .all(|c| c.is_ascii_alphanumeric() || b".+:~-".contains(&c))
    });
    let pkg = match t.name {
        "node" => "nodejs",
        name => name,
    };
    let offer = version.filter(|_| source == "dpkg").and_then(|v| {
        apt?.offer(pkg)
            .ok()
            .filter(|o| o.package == pkg && o.installed.as_ref() == Some(v))
    });
    json!({"id":t.name,"presence":format!("{:?}",t.presence),"copies":t.installations.len(),
        "version":version,"source":source,"candidate":offer.as_ref().map(|o|&o.candidate),
        "freshness":offer.map_or(Freshness::Unknown,|o|o.freshness),"partial":t.issue.is_some()})
}
pub fn overview() -> Value {
    let inv = inspect(&Local, &Context::current());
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
    json!({"time":inv.observed_at.duration_since(SystemTime::UNIX_EPOCH).unwrap_or_default().as_secs(),
    "os":p.distribution,"release":p.version,"arch":p.architecture,"desktop":desktop,
    "target":format!("{:?}",p.target),"tools":rows,"services":services})
}

#[cfg(test)]
mod tests {
    use super::*;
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
