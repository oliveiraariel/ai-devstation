//! Development probe. No raw paths, environment values or unit arguments in output.
use ai_devstation::{inspect, Context, Local, Version};
fn main() {
    let inventory = inspect(&Local, &Context::current());
    let p = &inventory.platform;
    println!(
        "Linux {:?} {:?} · {} · {:?}",
        p.distribution, p.version, p.architecture, p.target
    );
    for t in &inventory.tools {
        let version = t
            .selected
            .and_then(|n| t.installations.get(n))
            .map(|i| &i.version)
            .unwrap_or(&Version::Unknown);
        println!(
            "{} {:?} count={} version={:?} issue={:?}",
            t.name,
            t.presence,
            t.installations.len(),
            version,
            t.issue
        );
    }
    for s in &inventory.services {
        println!(
            "{} declaration={:?} node={:?}",
            s.unit,
            s.declared.as_ref().map(|_| "found"),
            inventory.node_relation(s.unit)
        );
    }
}
