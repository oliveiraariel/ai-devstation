//! A preview is a description of proposed effects, never an execution permit.
use crate::{
    apt::{self, Offer, Solver},
    catalog::{self, Catalog, Item},
    Freshness, Inventory, Target, Version,
};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::collections::HashSet;

#[derive(Debug, Copy, Clone, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Mode {
    Guided,
    Automatic,
}

pub enum Selection {
    Profile(String),
    Items(Vec<String>),
}

#[derive(Debug, PartialEq, Eq)]
pub enum Error {
    Selection(catalog::Error),
    Conflict(Vec<String>, apt::Error),
    Inconsistent(String),
    Drift,
}

#[derive(Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Effect {
    Install,
    Upgrade,
    Keep,
    Unknown,
}
#[derive(Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Block {
    Platform,
    Provider,
    SourceUnverified,
    InventoryMismatch,
    AdditionalImpact,
    Incomplete,
}
#[derive(Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Privilege {
    System,
    None,
    Undetermined,
}
#[derive(Debug, Serialize, Deserialize, PartialEq, Eq)]
pub enum Removal {
    None,
}

#[derive(Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Package {
    pub name: String,
    pub installed: Option<String>,
    pub candidate: String,
    pub fingerprint: String,
    pub bytes: u64,
    pub sha256: String,
}
#[derive(Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Step {
    pub id: String,
    pub item: String,
    pub origin: String,
    pub observed: Option<String>,
    pub package: Option<Package>,
    pub dependencies: Vec<String>,
    pub effect: Effect,
    pub privilege: Privilege,
    pub removal: Removal,
    pub check: String,
    pub blocked: Vec<Block>,
}
#[derive(Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Plan {
    pub version: u8,
    pub target: String,
    pub inventory: String,
    pub catalog: u64,
    pub mode: Mode,
    pub profile: Option<String>,
    pub items: Vec<String>,
    pub steps: Vec<Step>,
    /// Native solver order. Includes extra effects even when outside the selection.
    pub impacts: Vec<Package>,
}
#[derive(Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Preview {
    pub revision: String,
    pub plan: Plan,
}

pub(crate) fn hash(data: &impl Serialize) -> String {
    // Only fixed-order structs, tuples, strings, integers and sequences.
    format!(
        "{:x}",
        Sha256::digest(serde_json::to_vec(data).expect("serializable domain data"))
    )
}
impl Preview {
    /// Compare with a freshly computed preview. Never authorize from serialized input.
    pub fn compare(&self, current: &Self) -> Result<(), Error> {
        if self != current || self.revision != hash(&self.plan) {
            return Err(Error::Drift);
        }
        Ok(())
    }
}
fn native(item: &Item) -> Option<&str> {
    item.origin
        .strip_prefix("apt:")
        .or_else(|| item.origin.strip_prefix("microsoft:"))
}
fn package(o: &Offer) -> Package {
    // The archive identity must survive the transition from missing to installed.
    // Local version and proposed effect are bound separately by the plan digest.
    let mut source = o.clone();
    source.installed = None;
    source.freshness = Freshness::Unknown;
    Package {
        name: o.package.clone(),
        installed: o.installed.clone(),
        candidate: o.candidate.clone(),
        fingerprint: hash(&source),
        bytes: o.bytes,
        sha256: o.sha256.clone(),
    }
}
fn check(id: &str) -> &'static str {
    match id {
        "code" => "open_sample",
        "git" => "local_commit",
        "gh" => "github_status",
        "venv" => "isolated_python",
        "gateway" => "gateway_health",
        "adaptive" => "correlated_task",
        "bridge" => "bridge_health",
        "control-room" => "correlated_display",
        "skills" => "skills_loaded",
        _ => "runtime_version",
    }
}
fn verify_batch(names: &[&str], batch: &apt::Batch) -> Result<(), Error> {
    if batch.requested.len() != names.len() {
        return Err(Error::Inconsistent("apt".into()));
    }
    let mut seen = HashSet::new();
    for o in &batch.changes {
        if !seen.insert(&o.package)
            || o.freshness == Freshness::LocalNewer
            || (o.installed.is_some() && o.freshness != Freshness::Outdated)
        {
            return Err(Error::Inconsistent(o.package.clone()));
        }
    }
    for (name, o) in names.iter().zip(&batch.requested) {
        let change = batch.changes.iter().find(|c| c.package == *name);
        if *name != o.package
            || match o.freshness {
                Freshness::Same => change.is_some() || o.installed.as_ref() != Some(&o.candidate),
                Freshness::Outdated => change != Some(o) || o.installed.is_none(),
                Freshness::Unknown => change != Some(o) || o.installed.is_some(),
                Freshness::LocalNewer => true,
            }
        {
            return Err(Error::Inconsistent(name.to_string()));
        }
    }
    Ok(())
}

pub fn preview(
    catalog: &Catalog,
    inventory: &Inventory,
    selection: Selection,
    mode: Mode,
    solver: &dyn Solver,
) -> Result<Preview, Error> {
    let (profile, mut items) = match selection {
        Selection::Profile(id) => {
            let p = catalog
                .profiles()
                .iter()
                .find(|p| p.id == id)
                .ok_or_else(|| Error::Selection(catalog::Error::Unknown(id.clone())))?;
            (Some(id), p.items.clone())
        }
        Selection::Items(ids) => (None, ids),
    };
    items.sort();
    let ordered = catalog.resolve(&items).map_err(Error::Selection)?;
    let platform = &inventory.platform;
    let supported = platform.target == Target::Planned;
    let target = if supported {
        match platform.distribution.as_deref() {
            Some("linuxmint") => "linuxmint-22.3-cinnamon-x86_64",
            Some("ubuntu") => "ubuntu-24.04-gnome-x86_64",
            _ => return Err(Error::Inconsistent("platform".into())),
        }
    } else if platform.target == Target::Outside {
        "outside"
    } else {
        "unknown"
    };
    let names = ordered.iter().filter_map(|i| native(i)).collect::<Vec<_>>();
    let mut unavailable = false;
    let mut batch = None;
    if supported && !names.is_empty() {
        match solver.solve(&names) {
            Ok(b) => {
                verify_batch(&names, &b)?;
                batch = Some(b);
            }
            Err(
                apt::Error::NoCandidate
                | apt::Error::NotIndexed
                | apt::Error::NoRepository
                | apt::Error::Unavailable,
            ) => unavailable = true,
            Err(e) => {
                return Err(Error::Conflict(
                    names.iter().map(|n| n.to_string()).collect(),
                    e,
                ))
            }
        }
    }
    let impacts: Vec<_> = batch
        .as_ref()
        .map(|b| b.changes.iter().map(package).collect())
        .unwrap_or_default();
    let extra = impacts.iter().any(|p| !names.contains(&p.name.as_str()));
    let mut steps = Vec::new();
    let mut probes = Vec::new();
    for i in ordered {
        let tool = inventory.tools.iter().find(|t| t.name == i.id);
        let selected = tool.and_then(|t| t.selected.and_then(|n| t.installations.get(n)));
        let observed = selected.and_then(|x| match &x.version {
            Version::Package(v) | Version::NvmLabel(v) => Some(v.clone()),
            Version::Unknown => None,
        });
        // Paths participate in drift detection without being exported.
        let locations = tool
            .into_iter()
            .flat_map(|t| &t.installations)
            .map(|x| {
                (
                    x.path.as_os_str().as_encoded_bytes(),
                    x.resolved.as_os_str().as_encoded_bytes(),
                )
            })
            .collect::<Vec<_>>();
        probes.push(hash(&(
            &i.id,
            locations,
            tool.map(|t| {
                (
                    t.selected,
                    format!("{:?}", t.presence),
                    format!("{:?}", t.issue),
                )
            }),
            &observed,
        )));
        let offer = batch.as_ref().and_then(|b| {
            b.requested
                .iter()
                .find(|o| Some(o.package.as_str()) == native(i))
        });
        let mut blocked = Vec::new();
        if !supported {
            blocked.push(Block::Platform)
        }
        if native(i).is_none() {
            blocked.push(Block::Provider)
        } else if unavailable {
            blocked.push(Block::Incomplete)
        }
        let (effect, privilege) = if let Some(o) = offer {
            if extra {
                blocked.push(Block::AdditionalImpact)
            }
            if tool.is_some_and(|t| {
                t.issue.is_some()
                    || t.installations.len() > 1
                    || (t.presence == crate::Presence::Present
                        && (observed.is_none() || observed != o.installed))
                    || t.presence == crate::Presence::Unknown
                    || (t.presence == crate::Presence::AbsentInScope && o.installed.is_some())
            }) {
                blocked.push(Block::InventoryMismatch)
            }
            if o.freshness == Freshness::Same {
                (Effect::Keep, Privilege::None)
            } else {
                blocked.push(Block::SourceUnverified);
                (
                    if o.installed.is_some() {
                        Effect::Upgrade
                    } else {
                        Effect::Install
                    },
                    Privilege::System,
                )
            }
        } else {
            (Effect::Unknown, Privilege::Undetermined)
        };
        steps.push(Step {
            id: format!("step-{}", i.id),
            item: i.id.clone(),
            origin: i.origin.clone(),
            observed,
            package: offer.map(package),
            dependencies: i.dependencies.clone(),
            effect,
            privilege,
            removal: Removal::None,
            check: check(&i.id).into(),
            blocked,
        });
    }
    let inventory = hash(&(
        &platform.distribution,
        &platform.version,
        &platform.architecture,
        &platform.desktop,
        probes,
    ));
    let plan = Plan {
        version: 1,
        target: target.into(),
        inventory,
        catalog: catalog.revision(),
        mode,
        profile,
        items,
        steps,
        impacts,
    };
    Ok(Preview {
        revision: hash(&plan),
        plan,
    })
}
