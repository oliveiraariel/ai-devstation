//! Local Debian package policy and simulated impact. Never an installation permit.
mod parse;
mod process;
use crate::Freshness;
use parse::{metadata, policy, simulation};
use process::Runner;

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Error {
    InvalidPackage,
    UnsupportedArchitecture,
    NotIndexed,
    NoCandidate,
    NoRepository,
    AmbiguousOrigin,
    IncompleteMetadata,
    InvalidResponse,
    Changed,
    RemovalRequired,
    SolverFailed,
    Unavailable,
    TimedOut,
    OutputLimit,
}

/// A location reported by local APT policy. Does not authenticate its publisher.
#[derive(Clone, Debug, PartialEq, Eq, serde::Serialize)]
pub struct Origin {
    pub repository: String,
    pub suite_component: String,
    pub architecture: String,
    pub priority: i32,
}
#[derive(Debug, Clone, PartialEq, Eq, serde::Serialize)]
pub struct Offer {
    pub package: String,
    pub installed: Option<String>,
    pub candidate: String,
    pub freshness: Freshness,
    pub origin: Origin,
    pub architecture: String,
    pub sha256: String,
    pub bytes: u64,
    /// Preserve alternatives and version operators. The native solver chooses the closure.
    pub depends: Option<String>,
    pub pre_depends: Option<String>,
    pub conflicts: Option<String>,
    pub breaks: Option<String>,
}

#[derive(Debug, PartialEq, Eq)]
pub struct Preview {
    pub requested: Offer,
    /// Installs and upgrades in solver order, including the requested item if changed.
    pub changes: Vec<Offer>,
}

/// The caller must first authorize the catalog ID and select the target platform.
pub trait PackageSource {
    fn offer(&self, package: &str) -> Result<Offer, Error>;
    fn preview(&self, package: &str) -> Result<Preview, Error>;

    /// A new candidate, origin, archive or dependency set invalidates the old preview.
    /// Equality is not a lock or an authorization to apply the plan.
    fn revalidate(&self, previous: &Preview) -> Result<(), Error> {
        if &self.preview(&previous.requested.package)? != previous {
            return Err(Error::Changed);
        }
        Ok(())
    }
}

pub struct Apt {
    runner: Runner,
}
impl Apt {
    /// Initial adapter is limited to the x86-64 Debian package ABI.
    pub fn local() -> Result<Self, Error> {
        if !cfg!(all(target_os = "linux", target_arch = "x86_64")) {
            return Err(Error::UnsupportedArchitecture);
        }
        Ok(Self {
            runner: Runner::default(),
        })
    }
}

fn valid_name(s: &str) -> bool {
    (2..=128).contains(&s.len())
        && s.as_bytes()[0].is_ascii_alphanumeric()
        && s.bytes()
            .all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || b"+.-".contains(&c))
}
fn valid_version(s: &str) -> bool {
    !s.is_empty()
        && s.len() <= 256
        && s.as_bytes()[0].is_ascii_digit()
        && s.bytes()
            .all(|c| c.is_ascii_alphanumeric() || b".+:~-".contains(&c))
}

impl PackageSource for Apt {
    fn offer(&self, package: &str) -> Result<Offer, Error> {
        if !valid_name(package) {
            return Err(Error::InvalidPackage);
        }
        let raw = self.runner.cache("policy", package)?;
        let (installed, candidate, origin) = policy(&raw, package)?;
        let raw = self
            .runner
            .cache("show", &format!("{package}={candidate}"))?;
        let mut offer = metadata(&raw, package, &candidate, origin)?;
        if let Some(v) = &installed {
            offer.freshness = self.runner.compare(v, &candidate)?;
        }
        offer.installed = installed;
        Ok(offer)
    }

    fn preview(&self, package: &str) -> Result<Preview, Error> {
        let Batch {
            mut requested,
            changes,
        } = self.solve(&[package])?;
        Ok(Preview {
            requested: requested.remove(0),
            changes,
        })
    }
}

pub struct Batch {
    pub requested: Vec<Offer>,
    pub changes: Vec<Offer>,
}
/// Resolve exact versions together. Independent simulations cannot detect
/// conflicts between packages that are both absent on the host.
pub trait Solver {
    fn solve(&self, packages: &[&str]) -> Result<Batch, Error>;
}
impl Solver for Apt {
    fn solve(&self, packages: &[&str]) -> Result<Batch, Error> {
        if packages.is_empty()
            || packages.len() > 256
            || packages
                .iter()
                .enumerate()
                .any(|(i, p)| packages[..i].contains(p))
        {
            return Err(Error::InvalidPackage);
        }
        let requested = packages
            .iter()
            .map(|p| self.offer(p))
            .collect::<Result<Vec<_>, _>>()?;
        let exact = requested
            .iter()
            .map(|o| format!("{}={}", o.package, o.candidate))
            .collect::<Vec<_>>();
        let effects = simulation(&self.runner.simulate(&exact, false)?)?;
        let mut changes = Vec::new();
        for (name, version) in effects {
            let offer = match requested.iter().find(|o| o.package == name) {
                Some(o) => o.clone(),
                None => self.offer(&name)?,
            };
            if offer.candidate != version || offer.freshness == Freshness::LocalNewer {
                return Err(Error::Changed);
            }
            changes.push(offer);
        }
        for o in &requested {
            if (!changes.iter().any(|x| x.package == o.package) && o.freshness != Freshness::Same)
                || self.offer(&o.package)? != *o
            {
                return Err(Error::Changed);
            }
        }
        Ok(Batch { requested, changes })
    }
}

#[cfg(test)]
mod tests;

impl Apt {
    /// Rehearse one existing package. A separate action cannot introduce
    /// unreviewed native changes, even when the joint plan was acceptable.
    pub fn maintenance_preview(&self, expected: &Offer, reinstall: bool) -> Result<(), Error> {
        let current = self.offer(&expected.package)?;
        if &current != expected
            || current.installed.is_none()
            || !(current.freshness == Freshness::Outdated
                || (reinstall && current.freshness == Freshness::Same))
        {
            return Err(Error::Changed);
        }
        let exact = format!("{}={}", current.package, current.candidate);
        let changes = simulation(&self.runner.simulate(&[exact], reinstall)?)?;
        if changes != [(current.package, current.candidate)]
            || self.offer(&expected.package)? != *expected
        {
            return Err(Error::Changed);
        }
        Ok(())
    }
}
