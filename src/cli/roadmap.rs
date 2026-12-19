//! Read-only planning. Never invoke the package planner or a shell here.
use ai_devstation::catalog::{Catalog, Choice};
use serde_json::json;
use std::{collections::HashSet, process::ExitCode};

fn add<'a>(
    id: &str,
    all: &'a [Choice],
    seen: &mut HashSet<&'a str>,
    order: &mut Vec<&'a Choice>,
) -> Option<()> {
    let item = all.iter().find(|x| x.id == id)?;
    if seen.insert(&item.id) {
        for dep in &item.dependencies {
            add(dep, all, seen, order)?;
        }
        order.push(item)
    }
    Some(())
}

pub fn run(args: &[String], structured: bool) -> ExitCode {
    let en = args.windows(2).any(|pair| pair == ["--lang", "en"]);
    let tr = |pt: &'static str, eng: &'static str| if en { eng } else { pt };
    let invalid = || {
        let msg = tr(
            "Seleção inválida. Consulte devstation-beta-1-10 roadmap --help.",
            "Invalid selection. See devstation-beta-1-10 roadmap --help.",
        );
        if structured {
            println!("{}", json!({"version":1,"error":"INVALID","message":msg}))
        } else {
            eprintln!("{msg}")
        }
        ExitCode::from(2)
    };
    let catalog = Catalog::builtin();
    let (Ok(all), Ok(presets)) = (catalog.choices(), catalog.presets()) else {
        return invalid();
    };
    let mut ids = Vec::new();
    let mut profile = false;
    let mut lang = false;
    let mut args = args.iter();
    while let Some(flag) = args.next() {
        if flag == "--help" && !structured && ids.is_empty() && args.len() == 0 {
            println!(
                "{}",
                tr(
                    "Somente planejamento. Nenhuma alteração.",
                    "Planning only. No changes."
                )
            );
            println!("devstation-beta-1-10 roadmap (--profile essential|adaptive|back|front|education | --item ID ...) [--lang pt-BR|en] [--json]");
            return ExitCode::SUCCESS;
        }
        let Some(value) = args.next() else {
            return invalid();
        };
        match flag.as_str() {
            "--lang" if !lang && matches!(value.as_str(), "pt-BR" | "pt" | "en") => lang = true,
            "--profile" if ids.is_empty() => {
                let id = match value.as_str() {
                    "studies" | "beginner" => "education",
                    other => other,
                };
                let Some(p) = presets.iter().find(|p| p.id == id) else {
                    return invalid();
                };
                ids = p.items.clone();
                profile = true;
            }
            "--item" if !profile && !ids.contains(value) && ids.len() < all.len() => {
                ids.push(value.clone())
            }
            _ => return invalid(),
        }
    }
    if ids.is_empty() {
        return invalid();
    }
    let mut seen = HashSet::new();
    let mut order = Vec::new();
    for id in &ids {
        if add(id, &all, &mut seen, &mut order).is_none() {
            return invalid();
        }
    }
    let mut steps =
        vec![json!({"kind":"prepare","name":tr("Preparação do sistema","System preparation")})];
    let mut project = false;
    for t in order {
        if t.project && !project {
            project = true;
            steps.push(
                json!({"kind":"destination","name":tr("Destino do projeto","Project destination")}),
            );
        }
        steps.push(json!({"kind":"component","id":t.id,"name":t.name,"project":t.project,"dependency":!ids.contains(&t.id)}));
    }
    for (id, name) in [("gh", "GitHub"), ("openclaw", "OpenClaw")] {
        if seen.contains(id) {
            steps.push(json!({"kind":"login","name":name}));
        }
    }
    steps.push(json!({"kind":"check","name":tr("Verificação final","Final checks")}));
    if structured {
        println!(
            "{}",
            json!({"version":1,"simulation":true,"selection":ids,"steps":steps})
        );
    } else {
        println!(
            "{}",
            tr(
                "Roteiro simulado · nenhuma alteração",
                "Simulated roadmap · no changes"
            )
        );
        for (i, row) in steps.iter().enumerate() {
            let suffix = match row["kind"].as_str() {
                Some("login") => tr(" · login manual", " · manual sign-in"),
                Some("component") if row["dependency"] == true => {
                    tr(" · dependência", " · dependency")
                }
                _ => "",
            };
            println!(
                "{}. {}{}",
                i + 1,
                row["name"].as_str().unwrap_or_default(),
                suffix
            );
        }
    }
    ExitCode::SUCCESS
}
