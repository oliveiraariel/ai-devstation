//! Optional checks. No transport is contacted by inventory or package planning.
pub use crate::executor::demo;
pub mod local;
pub mod github;
use crate::catalog::Catalog;
use serde::Serialize;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum State {
    Passed,
    Unavailable,
    Deferred,
    CheckLogin,
    ProviderLogin,
    ProcessOnly,
    ReviewVersions,
    NeedsBridge,
    NeedsConsent,
    Waiting,
    Disagreement,
    Failed,
}
impl State {
    pub fn guidance(self) -> &'static str {
        match self{
            Self::Passed=>"Verificação concluída.",
            Self::Unavailable=>"Confira instalação, serviço e conectividade e teste novamente.",
            Self::Deferred=>"Acesso adiado. Use Conectar com GitHub na Visão geral para verificar um repositório.",
            Self::ProviderLogin=>"Conecte a conta no fluxo oficial do provedor de IA e confira o acesso novamente.",
            Self::CheckLogin=>"Confira conectividade e permissão de leitura. Verifique a conta em Conectar com GitHub e repita a consulta.",
            Self::ProcessOnly=>"Processo ativo sem resposta pronta. Confira openclaw gateway status --deep.",
            Self::ReviewVersions=>"Confirme as versões efetivas de Node e OpenClaw no plano e no Gateway.",
            Self::NeedsBridge=>"Conecte o adaptador autorizado e confira skills e ponte.",
            Self::NeedsConsent=>"A demonstração depende de autorização separada para uso de cota.",
            Self::Waiting=>"Consulte a mesma tarefa. Não reenvie a operação.",
            Self::Disagreement=>"Confira a sessão, a tarefa e o resultado atual no Control Room.",
            Self::Failed=>"A tarefa falhou. Revise o resultado antes de planejar outra execução."
        }
    }
}
#[derive(Debug, Serialize)]
pub struct Check {
    pub item: &'static str,
    pub state: State,
    pub guidance: &'static str,
}
#[derive(Debug, Serialize)]
pub struct Report {
    pub version: u8,
    pub profile: String,
    pub base_local: bool,
    pub checks: Vec<Check>,
}
#[derive(Default)]
pub struct Gateway {
    pub running: bool,
    pub ready: bool,
    /// Only a trusted backend comparing both effective versions to the approved plan may set this.
    pub versions_match: bool,
}
impl Gateway {
    pub fn state(&self) -> State {
        match (self.running, self.ready, self.versions_match) {
            (true, false, _) => State::ProcessOnly,
            (_, false, _) => State::Unavailable,
            (_, true, false) => State::ReviewVersions,
            (true, true, true) => State::Passed,
            _ => State::Unavailable,
        }
    }
}
pub trait Probes {
    fn git(&mut self) -> bool;
    fn python(&mut self) -> bool;
    fn gateway(&mut self) -> Gateway;
    fn github(&mut self, repo: &str) -> bool;
    fn room(&mut self) -> bool;
}
fn repository(value: &str) -> bool {
    let mut parts = value.split('/');
    parts.clone().count() == 2
        && parts.all(|p| {
            !p.is_empty()
                && p.len() <= 100
                && p != "."
                && p != ".."
                && p.bytes()
                    .all(|b| b.is_ascii_alphanumeric() || b"._-".contains(&b))
        })
}
pub fn check(profile: &str, github: Option<&str>, p: &mut impl Probes) -> Option<Report> {
    let c = Catalog::builtin();
    let items = c.members(profile).ok()?;
    let has = |id: &str| items.iter().any(|i| i.id == id);
    if github.is_some_and(|repo| !has("gh") || !repository(repo)) {
        return None;
    }
    let mut checks = vec![];
    let mut add = |item, state: State| {
        checks.push(Check {
            item,
            state,
            guidance: state.guidance(),
        })
    };
    let state = |ok| {
        if ok {
            State::Passed
        } else {
            State::Unavailable
        }
    };
    let git = p.git();
    let python = p.python();
    add("git", state(git));
    add("venv", state(python));
    if has("gh") {
        add(
            "github",
            match github {
                None => State::Deferred,
                Some(repo) if p.github(repo) => State::Passed,
                _ => State::CheckLogin,
            },
        );
    }
    if has("gateway") {
        let g = p.gateway();
        add("gateway", state(g.ready));
        add("runtime", g.state());
    }
    if has("control-room") {
        add("control-room", state(p.room()));
        add("adaptive", State::NeedsBridge);
    }
    Some(Report {
        version: 1,
        profile: profile.into(),
        base_local: git && python,
        checks,
    })
}
#[cfg(test)]
mod tests;
