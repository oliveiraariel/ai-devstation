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
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Origin {
    pub repository: String,
    pub suite_component: String,
    pub architecture: String,
    pub priority: i32,
}
#[derive(Debug, Clone, PartialEq, Eq)]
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
        let requested = self.offer(package)?;
        let raw = self
            .runner
            .simulate(&format!("{package}={}", requested.candidate))?;
        let effects = simulation(&raw)?;
        let mut changes = Vec::new();
        for (name, version) in effects {
            let offer = if name == package {
                requested.clone()
            } else {
                self.offer(&name)?
            };
            if offer.candidate != version || offer.freshness == Freshness::LocalNewer {
                return Err(Error::Changed);
            }
            changes.push(offer);
        }
        if (!changes.iter().any(|x| x.package == package) && requested.freshness != Freshness::Same)
            || self.offer(package)? != requested
        {
            return Err(Error::Changed);
        }
        Ok(Preview { requested, changes })
    }
}

#[cfg(test)]
mod tests;
