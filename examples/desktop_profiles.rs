//! Build-time snapshot. All dependency resolution belongs to the Rust catalog.
use ai_devstation::catalog::Catalog;
use serde_json::json;

fn main() {
    let catalog = Catalog::builtin();
    let profiles: Vec<_> = catalog
        .profiles()
        .iter()
        .map(|profile| {
            let tools: Vec<_> = catalog
                .members(&profile.id)
                .expect("valid profile")
                .iter()
                .map(|tool| {
                    json!({"id":tool.id,"name":tool.name,"pt":tool.pt,"en":tool.en,
                        "dependencies":tool.dependencies,
                        "dependency":!profile.items.contains(&tool.id)})
                })
                .collect();
            json!({"id":profile.id,"pt":profile.pt,"en":profile.en,"tools":tools})
        })
        .collect();
    println!(
        "{}",
        json!({"revision":catalog.revision(),"profiles":profiles,"presets":catalog.presets().expect("valid planning presets"),"choices":catalog.choices().expect("valid planning catalog")})
    );
}
