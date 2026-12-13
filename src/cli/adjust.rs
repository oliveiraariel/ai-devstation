use ai_devstation::adjustments::{adjust, Decision, Error, Setting};
use serde_json::json;
use std::process::ExitCode;

fn message(d: Decision) -> &'static str {
    match d {
        Decision::Add => "Adicionar configuração do usuário",
        Decision::Undo => "Retirar apenas a configuração do AI DevStation",
        Decision::AlreadyManaged => "A configuração já está registrada",
        Decision::AlreadyPresent => "O valor já existe e será preservado",
        Decision::NothingToUndo => "Nenhum ajuste próprio para desfazer",
        Decision::OutsideTarget => {
            "Distribuição ou desktop fora do alvo, ou identificação incompleta"
        }
        Decision::NotRequired => "Ajuste desnecessário para o perfil ou ferramenta ausente",
        Decision::Conflict => "Configuração externa ou modificada. Preservar e revisar",
        Decision::Unsafe => "Verifique a conta, os caminhos e as permissões dos diretórios",
        Decision::Unavailable => "Não foi possível validar o ambiente com o gerador do systemd",
    }
}
fn failure(err: Error, structured: bool) -> ExitCode {
    let (code, text) = match err {
        Error::Invalid => (
            "INVALID",
            "Confira o perfil, o ajuste e os argumentos com --help.",
        ),
        Error::Drift => ("DRIFT", "A revisão divergiu. Gere uma nova prévia."),
        Error::Busy => (
            "BUSY",
            "Há uma reserva de ajuste. Confira a operação em andamento.",
        ),
        Error::Unsafe | Error::Denied => (
            "DENIED",
            "Ajuste bloqueado. Revise a prévia e as permissões.",
        ),
        Error::Storage => (
            "STORAGE",
            "Falha de armazenamento. Confira espaço e permissões.",
        ),
        Error::Verification => (
            "UNVERIFIED",
            "O gerador não confirmou o efeito. Revise as definições de ambiente.",
        ),
        Error::Recovery => (
            "RECOVERY",
            "Estado incerto. Confira o arquivo e o ambiente antes de repetir.",
        ),
    };
    if structured {
        println!("{}", json!({"version":1,"error":code,"message":text}));
    } else {
        eprintln!("{text}")
    }
    ExitCode::from(2)
}
pub fn run(args: &[String], structured: bool) -> ExitCode {
    let [action, flag, profile, id, rest @ ..] = args else {
        return failure(Error::Invalid, structured);
    };
    let undo = match action.as_str() {
        "add" => false,
        "undo" => true,
        _ => return failure(Error::Invalid, structured),
    };
    if flag != "--profile" {
        return failure(Error::Invalid, structured);
    }
    let setting = match id.as_str() {
        "local-bin" => Setting::LocalBin,
        "nvm-dir" => Setting::NvmDir,
        _ => return failure(Error::Invalid, structured),
    };
    let approval = match rest {
        [] => None,
        [confirm, rev] if confirm == "--confirm" => Some(rev.as_str()),
        _ => return failure(Error::Invalid, structured),
    };
    let r = match adjust(profile, setting, undo, approval) {
        Ok(r) => r,
        Err(e) => return failure(e, structured),
    };
    let change = matches!(r.decision, Decision::Add | Decision::Undo);
    let changed = approval.is_some() && change;
    if structured {
        println!("{}", json!({"version":1,"changed":changed,"review":r}));
    } else {
        let label = if changed {
            "Alteração verificada"
        } else if approval.is_some() {
            "Sem alteração"
        } else {
            "Prévia"
        };
        println!("{label} · {} · {}", r.variable, message(r.decision));
        println!("environment.d/{} · {} bytes", r.file, r.bytes);
        if change {
            println!(
                "{}",
                match setting {
                    Setting::LocalBin =>
                        "Escopo · entrada $HOME/.local/bin ao fim do PATH dos serviços do usuário.",
                    Setting::NvmDir =>
                        "Escopo · NVM_DIR com valor padrão $HOME/.nvm, sem trocar a versão do Node.",
                }
            );
            println!("A reversão retira apenas o arquivo próprio. O registro local é mantido.");
            if !changed {
                println!(
                    "Para confirmar, repita o comando com --confirm {}",
                    r.revision
                );
            }
        }
        if r.new_session {
            println!("Após a mudança, encerre a sessão e entre novamente. Confira o ambiente do processo de destino.");
        }
    }
    ExitCode::SUCCESS
}
