use ai_devstation::integrations::{check, local::Local};
use std::process::ExitCode;
pub fn run(args: &[String], structured: bool) -> ExitCode {
    let report = match args {
        [flag, id] if flag == "--profile" => check(id, None, &mut Local),
        [flag, id, opt, repo] if flag == "--profile" && opt == "--github" => {
            check(id, Some(repo), &mut Local)
        }
        _ => None,
    };
    let Some(report) = report else {
        if structured {
            println!("{}", serde_json::json!({"version":1,"error":"INVALID"}))
        } else {
            eprintln!("Confira o perfil e os parâmetros com --help.")
        }
        return ExitCode::from(2);
    };
    if structured {
        println!("{}", serde_json::to_string(&report).unwrap())
    } else {
        println!(
            "Diagnóstico de integrações · {} · sem instalação ou chamada de IA",
            report.profile
        );
        for c in report.checks {
            println!("{} · {}", c.item, c.guidance)
        }
        println!(
            "Base local Git e Python · {}",
            if report.base_local {
                "validada"
            } else {
                "pendente"
            }
        );
    }
    ExitCode::SUCCESS
}
