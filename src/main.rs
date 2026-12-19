//! Planning, verification and per-user environment CLI. Do not forward raw subprocess errors or arbitrary argument values.
mod cli;
use ai_devstation::{
    apt::Apt,
    catalog::Catalog,
    executor::maintenance::{self, Action, Facts, Kind, Review},
    inspect,
    planner::{self, Block, Effect, Mode, Privilege, Selection},
    Context, Local,
};
use serde_json::json;
use std::{env, process::ExitCode};

const HELP:&str="Devstation (Beta 1.10) · consulta local
  devstation-beta-1-10 history cleanup ID [--confirm REV] [--json]
  devstation-beta-1-10 integrations --profile essential|openclaw|adaptive [--github DONO/REPO] [--json]
  devstation-beta-1-10 history list|backup|restore REFERÊNCIA [--json]
  devstation-beta-1-10 adjust add|undo --profile ID local-bin|nvm-dir [--confirm REV] [--json]
  devstation-beta-1-10 maintenance update|clean (--profile ID | --item ID ...) [--json]
  devstation-beta-1-10 editor [--confirm REV] [--json]
  devstation-beta-1-10 verify --item git [--json]
  devstation-beta-1-10 catalog [--json]
  devstation-beta-1-10 roadmap (--profile essential|adaptive|back|front|education | --item ID ...) [--lang pt-BR|en] [--json]
  devstation-beta-1-10 preview (--profile ID | --item ID [--item ID ...]) [--mode guided|automatic] [--json]
  devstation-beta-1-10 --help | --version
Os modos guided e automatic apenas simulam pacotes. Somente editor --confirm pode instalar o VS Code para o usuário.
O comando adjust só altera arquivos do usuário com --confirm e a revisão exibida.
Exemplo    devstation-beta-1-10 preview --item code";

fn parse(args: &[String]) -> Option<(Selection, Mode)> {
    let mut items = Vec::new();
    let mut profile = None;
    let mut mode = None;
    let mut chunks = args.chunks_exact(2);
    for pair in &mut chunks {
        let v = &pair[1];
        match pair[0].as_str() {
            "--item" => items.push(v.clone()),
            "--profile" if profile.is_none() => profile = Some(v.clone()),
            "--mode" if mode.is_none() => {
                mode = Some(match v.as_str() {
                    "guided" => Mode::Guided,
                    "automatic" => Mode::Automatic,
                    _ => return None,
                })
            }
            _ => return None,
        }
    }
    if !chunks.remainder().is_empty() {
        return None;
    }
    let selection = match (profile, items.is_empty()) {
        (Some(p), true) => Selection::Profile(p),
        (None, false) => Selection::Items(items),
        _ => return None,
    };
    Some((selection, mode.unwrap_or(Mode::Guided)))
}
fn render(p: &planner::Preview, c: &Catalog) {
    let mode = match p.plan.mode {
        Mode::Guided => "guiado",
        Mode::Automatic => "automático",
    };
    let target = match p.plan.target.as_str() {
        "outside" => "fora do alvo",
        "unknown" => "alvo desconhecido",
        other => other,
    };
    println!(
        "Prévia local · modo {} · {}\nRevisão {}\nSem instalação ou remoção.",
        mode, target, p.revision
    );
    for (n, s) in p.plan.steps.iter().enumerate() {
        let effect = match s.effect {
            Effect::Keep => "preservar",
            Effect::Install => "instalar",
            Effect::Upgrade => "atualizar",
            Effect::Unknown => "a avaliar",
        };
        let level = match s.privilege {
            Privilege::System => "sistema",
            Privilege::None => "nenhum",
            Privilege::Undetermined => "indefinido",
        };
        println!(
            "{}. {} · {} · {} · privilégio {}",
            n + 1,
            c.item(&s.item).map_or(s.item.as_str(), |i| i.name.as_str()),
            effect,
            s.origin,
            level
        );
        if !s.dependencies.is_empty() {
            println!("   Requer {}", s.dependencies.join(", "));
        }
        if let Some(pkg) = &s.package {
            println!(
                "   APT {} → {}",
                pkg.installed.as_deref().unwrap_or("ausente"),
                pkg.candidate
            );
        } else if let Some(v) = &s.observed {
            println!("   Versão observada {}", v.escape_default());
        }
        let test = match s.check.as_str() {
            "open_sample" => "abrir um arquivo de exemplo",
            "local_commit" => "criar um commit local de teste",
            "github_status" => "consultar o estado de autenticação",
            "isolated_python" => "testar um ambiente Python isolado",
            "gateway_health" => "consultar a saúde do Gateway",
            "correlated_task" => "identificar a tarefa de teste no Adaptive",
            "bridge_health" => "verificar comunicação da ponte",
            "correlated_display" => "identificar a mesma tarefa no painel",
            "skills_loaded" => "conferir carregamento das skills",
            _ => "conferir a versão do componente",
        };
        println!("   Verificação prevista · {test}");
        for b in &s.blocked {
            println!(
                "   Pendente · {}",
                match b {
                    Block::Platform => "plataforma fora do alvo ou identificação incompleta",
                    Block::Provider => "integração ainda indisponível",
                    Block::SourceUnverified => "validar procedência e integridade do pacote",
                    Block::InventoryMismatch => "conferir divergência entre inventário e APT",
                    Block::AdditionalImpact => "revisar pacotes adicionais antes de prosseguir",
                    Block::Incomplete => "conferir índices, candidatos e disponibilidade do APT",
                }
            )
        }
    }
    if !p.plan.impacts.is_empty() {
        println!("Impacto simulado pelo APT em ordem nativa");
        for o in &p.plan.impacts {
            println!(
                "  {} · {} → {} · {} B",
                o.name,
                o.installed.as_deref().unwrap_or("ausente"),
                o.candidate,
                o.bytes
            );
        }
    }
}
fn main() -> ExitCode {
    let mut args: Vec<_> = env::args_os()
        .skip(1)
        .map(|x| x.to_string_lossy().into_owned())
        .collect();
    let structured = args.iter().any(|x| x == "--json");
    let fail = |code: &str, message: &str| {
        if structured {
            println!("{}", json!({"version":1,"error":code,"message":message}));
        } else {
            eprintln!("{message}");
        }
        ExitCode::from(2)
    };
    let bad = || fail("INVALID", "Confira a seleção e os parâmetros com --help.");
    if structured {
        let len = args.len();
        args.retain(|a| a != "--json");
        if args.len() + 1 != len {
            return bad();
        }
    }
    let cmd = args.first().map(String::as_str).unwrap_or("--help");
    let c = Catalog::builtin();
    match cmd {
        "editor" => {
            use ai_devstation::executor::editor;
            let result = match &args[1..] {
                [] => editor::preview(),
                [flag, key] if flag == "--confirm" => editor::apply(key, || {
                    if !structured {
                        eprintln!("Verificação automática em andamento. Aguarde o fechamento da janela de teste.")
                    }
                }),
                _ => return bad(),
            };
            match result{
             Err(reason)=>return fail(reason,"VS Code · instalação ou verificação indisponível. Confira o alvo, a rede e as permissões."),
             Ok(value)=>{
              if structured {println!("{value}")}
              else if let Some(revision)=value["revision"].as_str(){
               println!("VS Code {} · {} bytes · SHA-256 {} · {}",value["version"],value["size"],value["digest"],if value["existing"]==true{"preservar instalação e testar"}else{"instalar em ~/.local/share/ai-devstation/vscode, criar ~/.local/bin/code e entrada do menu"});
               println!("Confirmar · devstation-beta-1-10 editor --confirm {revision}");
              }else {println!("VS Code · {value}")}
              if value["verified"]==false{return ExitCode::from(1)}
             }
            }
        }
        "roadmap" => return cli::roadmap::run(&args[1..], structured),
        "integrations" => return cli::integrations::run(&args[1..], structured),
        "history" => return cli::history::run(&args[1..], structured),
        "adjust" => return cli::adjust::run(&args[1..], structured),
        "--help" | "-h" if args.len() <= 1 && !structured => println!("{HELP}"),
        "--version" | "-V" if args.len() == 1 && !structured => {
            println!("devstation-beta-1-10 {}", env!("CARGO_PKG_VERSION"))
        }
        "catalog" if args.len() == 1 => {
            let cards = c
                .search("", None, None, &Default::default())
                .into_iter()
                .map(|x| (x.item.id.clone(), x.item.name.clone()))
                .collect::<Vec<_>>();
            let profiles = c
                .profiles()
                .iter()
                .map(|p| (&p.id, &p.pt))
                .collect::<Vec<_>>();
            if structured {
                println!(
                    "{}",
                    json!({"version":1,"catalog":c.revision(),"items":cards,"profiles":profiles})
                );
            } else {
                println!("Perfis");
                for (id, name) in profiles {
                    println!("  {id:14} {name}");
                }
                println!("Componentes");
                for (id, name) in cards {
                    println!("  {id:14} {name}");
                }
            }
        }
        "verify" if args[1..] == ["--item", "git"] => {
            let Ok(version) = ai_devstation::executor::verify::git_commit() else {
                return fail(
                    "UNSUPPORTED",
                    "Não foi possível validar o Git local com um commit descartável.",
                );
            };
            if structured {
                let report = json!({
                    "version": 1, "item": "git", "observed": version,
                    "check": "local_commit", "passed": true
                });
                println!("{report}");
            } else {
                println!("Git {version} · commit local criado e conteúdo conferido em repositório descartável.");
            }
        }
        "preview" | "maintenance" => {
            let (kind, start) = if cmd == "maintenance" {
                match args.get(1).map(String::as_str) {
                    Some("update") => (Some(Kind::Update), 2),
                    Some("clean") => (Some(Kind::Clean), 2),
                    _ => return bad(),
                }
            } else {
                (None, 1)
            };
            let Some((selection, mode)) = parse(&args[start..]) else {
                return bad();
            };
            let Ok(apt) = Apt::local() else {
                return fail(
                    "UNSUPPORTED",
                    "Adaptador disponível apenas em Linux x86-64.",
                );
            };
            let inventory = inspect(&Local, &Context::current());
            let result = planner::preview(&c, &inventory, selection, mode, &apt);
            match result {
                Ok(p) if kind.is_some() => {
                    // Local discovery cannot attest ownership. No install receipts
                    // from a production service are available to this CLI yet.
                    let Ok(review) = Review::build(&p, kind.unwrap(), |_| Facts::default(), &[])
                    else {
                        return bad();
                    };
                    if structured {
                        #[derive(serde::Serialize)]
                        struct ResultView<'a> {
                            maintenance: &'a Review,
                            preview: &'a planner::Preview,
                        }
                        println!(
                            "{}",
                            serde_json::to_string(&ResultView {
                                maintenance: &review,
                                preview: &p
                            })
                            .unwrap()
                        );
                    } else {
                        println!("Prévia de manutenção · {}", review.revision());
                        println!("Nenhum pacote ou preferência será removido.");
                        for (line, step) in review.lines().iter().zip(&p.plan.steps) {
                            let reason = match line.action {
                                Action::Keep => "preservar",
                                Action::Upgrade => "atualização proposta",
                                Action::Reinstall => "reinstalação proposta",
                                Action::Protected => "protegido pelo sistema",
                                Action::External => "externo, consultar somente",
                                Action::Unknown => "gestão não comprovada, consultar somente",
                                Action::Blocked => {
                                    "plataforma, instalação ou impacto não confirmado"
                                }
                                Action::InUse => "vínculos ativos ou incertos",
                                Action::Incompatible => "compatibilidade não confirmada",
                            };
                            println!("{} · {}", line.item, reason);
                            if let Some(pkg) = &step.package {
                                println!(
                                    "  APT {} → {}",
                                    pkg.installed.as_deref().unwrap_or("ausente"),
                                    pkg.candidate
                                );
                            }
                            if line.item == "node" {
                                if let Some(t) = inventory.tools.iter().find(|t| t.name == "node") {
                                    for x in &t.installations {
                                        let links =
                                            maintenance::node_consumers(&inventory, &x.resolved);
                                        println!(
                                            "  {} · vínculos {:?} · incerteza {}",
                                            x.resolved.display().to_string().escape_default(),
                                            links.users,
                                            if links.unknown { "sim" } else { "não" }
                                        );
                                    }
                                }
                            }
                        }
                    }
                }
                Ok(p) if structured => println!("{}", serde_json::to_string(&p).unwrap()),
                Ok(p) => render(&p, &c),
                Err(planner::Error::Selection(_)) => return fail(
                    "INVALID",
                    "Use IDs de catalog sem repetição e escolha apenas um perfil ou itens avulsos.",
                ),
                Err(planner::Error::Conflict(names, e)) => {
                    return fail(
                        "CONFLICT",
                        &format!(
                            "APT · {} · {e:?}. Revise as versões e dependências.",
                            names.join(", ")
                        ),
                    )
                }
                Err(_) => return fail("DRIFT", "Prévia inconsistente. Repita o inventário."),
            }
        }
        _ => return bad(),
    }
    ExitCode::SUCCESS
}
