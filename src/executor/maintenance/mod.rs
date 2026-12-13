//! Maintenance is opt-in and bound to a separate, reviewed revision.
pub mod settings;
use super::{Backend, Error, Journal, Report, Request, State};
use crate::{
    planner::{hash, Block, Effect, Preview, Step},
    Inventory, Issue, Presence,
};
use serde::Serialize;
use settings::{CopyInfo, Settings};
use std::{collections::HashSet, path::Path};

#[derive(Serialize, Debug, PartialEq, Eq, Copy, Clone)]
#[serde(rename_all = "snake_case")]
pub enum Kind {
    Update,
    Clean,
}
#[derive(Serialize, Debug, PartialEq, Eq, Copy, Clone)]
#[serde(rename_all = "snake_case")]
pub enum Ownership {
    Managed,
    External,
    Unknown,
}
#[derive(Serialize, Debug, PartialEq, Eq, Copy, Clone)]
pub struct Facts {
    pub ownership: Ownership,
    pub compatible_candidate: bool,
    pub consumers_clear: bool,
}
impl Default for Facts {
    fn default() -> Self {
        Self {
            ownership: Ownership::Unknown,
            compatible_candidate: false,
            consumers_clear: false,
        }
    }
}
#[derive(Serialize, Debug, PartialEq, Eq, Copy, Clone)]
#[serde(rename_all = "snake_case")]
pub enum Action {
    Keep,
    Upgrade,
    Reinstall,
    External,
    Protected,
    Unknown,
    InUse,
    Incompatible,
    Blocked,
}
#[derive(Serialize, Debug, PartialEq, Eq)]
pub struct Line {
    pub item: String,
    pub action: Action,
    pub facts: Facts,
    pub reset: Option<CopyInfo>,
}
#[derive(Serialize, Debug)]
pub struct Review {
    revision: String,
    kind: Kind,
    base: String,
    lines: Vec<Line>,
}
fn classify(s: &Step, kind: Kind, selected: bool, f: Facts) -> Action {
    if s.item == "python3" && s.effect != Effect::Keep {
        return Action::Protected;
    }
    if f.ownership == Ownership::External {
        return Action::External;
    }
    if s.blocked.iter().any(|b| *b != Block::SourceUnverified)
        || s.package
            .as_ref()
            .and_then(|o| o.installed.as_ref())
            .is_none()
    {
        return Action::Blocked;
    }
    if s.effect == Effect::Keep && (!selected || kind == Kind::Update || s.item == "python3") {
        return Action::Keep;
    }
    if !selected || !matches!(s.effect, Effect::Keep | Effect::Upgrade) {
        return Action::Blocked;
    }
    if f.ownership != Ownership::Managed {
        return Action::Unknown;
    }
    if !f.consumers_clear {
        return Action::InUse;
    }
    if !f.compatible_candidate {
        return Action::Incompatible;
    }
    if kind == Kind::Clean {
        Action::Reinstall
    } else {
        Action::Upgrade
    }
}
impl Review {
    pub fn build(
        p: &Preview,
        kind: Kind,
        mut facts: impl FnMut(&Step) -> Facts,
        resets: &[CopyInfo],
    ) -> Result<Self, Error> {
        p.compare(p).map_err(|_| Error::Drift)?;
        let mut lines = vec![];
        for s in &p.plan.steps {
            let f = facts(s);
            let selected = p.plan.profile.is_some() || p.plan.items.contains(&s.item);
            let action = classify(s, kind, selected, f);
            let reset = resets.iter().find(|c| c.item == s.item).cloned();
            if reset.is_some() && action != Action::Reinstall {
                return Err(Error::Invalid);
            }
            lines.push(Line {
                item: s.item.clone(),
                action,
                facts: f,
                reset,
            });
        }
        if lines.iter().filter(|l| l.reset.is_some()).count() != resets.len() {
            return Err(Error::Invalid);
        }
        let revision = hash(&("maintenance/v1", &p.revision, kind, &lines));
        Ok(Self {
            revision,
            kind,
            base: p.revision.clone(),
            lines,
        })
    }
    pub fn revision(&self) -> &str {
        &self.revision
    }
    pub fn lines(&self) -> &[Line] {
        &self.lines
    }
    pub fn execute(
        &self,
        p: &Preview,
        id: &str,
        approved: &str,
        journal: &Journal,
        b: &mut impl Backend,
        store: Option<&Settings>,
    ) -> Result<Report, Error> {
        if p.revision != self.base {
            return Err(Error::Drift);
        }
        super::run(p, id, approved, journal, b, Some((self, store)), false)
    }
}

/// Local-only consumer detail. Do not expose absolute paths in exported reports.
#[derive(Debug, PartialEq, Eq)]
pub struct Consumers {
    pub users: Vec<&'static str>,
    pub unknown: bool,
}
impl Consumers {
    pub fn may_offer_removal(&self, owner: Ownership, complete_and_retested: bool) -> bool {
        owner == Ownership::Managed
            && complete_and_retested
            && !self.unknown
            && self.users.is_empty()
    }
}
pub fn node_consumers(i: &Inventory, old: &Path) -> Consumers {
    let mut users = vec![];
    let mut unknown = !old.is_absolute()
        || old.file_name().is_none_or(|name| name != "node")
        || i.nvm_issue.is_some();
    let mut paths = HashSet::from([old]);
    if let Some(t) = i.tools.iter().find(|t| t.name == "node") {
        unknown |= t.issue.is_some() || t.presence == Presence::Unknown;
        if let Some(install) = t
            .installations
            .iter()
            .find(|x| x.resolved == old || x.path == old)
        {
            paths.insert(&install.resolved);
            paths.insert(&install.path);
        } else {
            unknown = true
        }
        match t.selected.and_then(|n| t.installations.get(n)) {
            Some(x) if paths.contains(x.resolved.as_path()) => users.push("PATH"),
            None => unknown = true,
            _ => {}
        }
    } else {
        unknown = true
    }
    for unit in ["openclaw-gateway.service", "adaptive-control-room.service"] {
        match i.services.iter().find(|s| s.unit == unit) {
            Some(s)
                if s.resolved
                    .as_ref()
                    .is_some_and(|p| paths.contains(p.as_path()))
                    || s.declared
                        .as_ref()
                        .is_ok_and(|p| paths.contains(p.as_path())) =>
            {
                users.push(unit)
            }
            Some(s) if s.declared == Err(Issue::Missing) => {}
            Some(s)
                if s.declared.is_ok()
                    && s.resolved
                        .as_ref()
                        .and_then(|p| p.file_name())
                        .is_some_and(|x| x == "node") => {}
            _ => unknown = true,
        }
    }
    Consumers { users, unknown }
}

/// Reset has a separate decision after the package receipt. A declined reset
/// keeps the settings and still permits a functional check of the package.
pub(super) fn reset_after_install(
    b: &mut dyn Backend,
    request: &Request,
    step: &Step,
    copy: &CopyInfo,
    store: &Settings,
    current: impl FnOnce(&mut dyn Backend) -> bool,
    record: impl FnOnce() -> Result<(), Error>,
) -> Result<Option<State>, Error> {
    if b.cancelled() {
        return Ok(Some(State::Cancelled));
    }
    if !b.authorize_reset(request, copy) {
        return Ok(Some(State::ResetDeclined));
    }
    if store.check(copy).is_err() {
        return Ok(Some(State::BackupBlocked));
    }
    if b.cancelled() {
        return Ok(Some(State::Cancelled));
    }
    if step.item != copy.item || !current(b) {
        return Ok(Some(State::Drift));
    }
    record()?;
    Ok(store.reset(copy).err().map(|_| State::Uncertain))
}
