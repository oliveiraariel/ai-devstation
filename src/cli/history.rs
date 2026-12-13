use ai_devstation::executor::{Error, Journal};
use serde_json::json;
use std::{env, fs::DirBuilder, os::unix::fs::DirBuilderExt, path::PathBuf, process::ExitCode};
fn journal() -> Result<Journal, Error> {
    let root = env::var_os("XDG_STATE_HOME")
        .map(PathBuf::from)
        .filter(|p| p.is_absolute())
        .or_else(|| {
            env::var_os("HOME")
                .map(PathBuf::from)
                .filter(|p| p.is_absolute())
                .map(|p| p.join(".local/state"))
        })
        .ok_or(Error::Storage)?;
    let dir = root.join("ai-devstation");
    DirBuilder::new()
        .recursive(true)
        .mode(0o700)
        .create(&dir)
        .map_err(|_| Error::Storage)?;
    Journal::open(&dir)
}
fn handle(args: &[String], structured: bool) -> Result<(), Error> {
    if let [cmd, id, tail @ ..] = args {
        if cmd == "cleanup" {
            let confirmation = match tail {
                [] => None,
                [flag, key] if flag == "--confirm" => Some(key.as_str()),
                _ => return Err(Error::Invalid),
            };
            let plan = journal()?.cleanup(id, confirmation)?;
            if structured {
                println!("{}", json!({"version":1,"cleanup":plan}))
            } else {
                println!(
                    "Relatório exportado · {} · {} bytes",
                    plan.execution, plan.report_bytes
                );
                println!(
                    "Cópias protegidas para recuperação. O diário e os recibos serão preservados."
                );
                for (key, size) in plan.protected_backups {
                    println!("{key} · {size} bytes")
                }
                if plan.removed {
                    println!("Exportação removida.")
                } else {
                    println!("Prévia · confirme com --confirm {}", plan.revision)
                }
            }
            return Ok(());
        }
    }
    let rows = match args {
        [cmd] if cmd == "list" => journal()?.history()?,
        [cmd] if cmd == "backup" => {
            let reference = journal()?.backup()?;
            if structured {
                println!("{}", json!({"version":1,"backup":reference}))
            } else {
                println!("Cópia criada. Guarde esta referência\n{reference}")
            }
            return Ok(());
        }
        [cmd, key] if cmd == "restore" => journal()?.restore(key)?,
        _ => return Err(Error::Invalid),
    };
    if structured {
        println!("{}", json!({"version":1,"historical":true,"entries":rows}))
    } else {
        if args[0] == "restore" {
            println!("Cópia recuperada em arquivo separado. Diário ativo preservado.")
        }
        println!("Histórico · horário Unix em segundos · verifique novamente a prontidão atual");
        if rows.is_empty() {
            println!("Nenhuma execução registrada.")
        }
        for row in rows {
            println!(
                "{} · {} · {} · {} · {:?}",
                row.started, row.execution, row.revision, row.status, row.outcomes
            )
        }
    }
    Ok(())
}
pub fn run(args: &[String], structured: bool) -> ExitCode {
    match handle(args, structured) {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) => {
            if structured {
                println!("{}", json!({"version":1,"error":format!("{e:?}")}))
            } else {
                eprintln!("Histórico indisponível ({e:?}). Confira os argumentos, permissões e a integridade da cópia.")
            }
            ExitCode::from(2)
        }
    }
}
