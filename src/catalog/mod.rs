//! Declarative options only. An origin is a policy ID, never a command.
use serde::Deserialize;
use std::collections::{HashMap, HashSet};
mod planning;
pub use planning::{Choice, Preset};
mod update;
pub use update::{Cache, Snapshot};
#[cfg(test)]
mod tests;

#[derive(Debug, PartialEq, Eq)]
pub enum Error {
    Format,
    Policy(String),
    Duplicate(String),
    Unknown(String),
    Cycle(String),
    Key,
    Digest,
    Signature,
    Time,
    Revision,
    Storage,
    Busy,
    Empty,
}
type Result<T> = std::result::Result<T, Error>;

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Item {
    pub id: String,
    pub name: String,
    pub category: String,
    pub icon: String,
    pub origin: String,
    pub pt: String,
    pub en: String,
    pub dependencies: Vec<String>,
}
#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Profile {
    pub id: String,
    pub pt: String,
    pub en: String,
    pub items: Vec<String>,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Data {
    format: u32,
    revision: u64,
    platforms: Vec<String>,
    items: Vec<Item>,
    profiles: Vec<Profile>,
}
pub struct Catalog(Data);

#[derive(Debug, Default, PartialEq, Eq)]
pub struct Observation {
    pub installed: Option<bool>,
    pub local: Option<String>,
    pub candidate: Option<String>,
    pub checked_at: Option<u64>,
    pub last_test: Option<(u64, bool)>,
}
pub struct Card<'a> {
    pub item: &'a Item,
    pub observation: Option<&'a Observation>,
}

fn unique<'a>(values: impl Iterator<Item = &'a String>) -> Result<()> {
    let mut seen = HashSet::new();
    for id in values {
        if !seen.insert(id) {
            return Err(Error::Duplicate(id.clone()));
        }
    }
    Ok(())
}
fn label(s: &str) -> bool {
    !s.trim().is_empty()
        && s.len() <= 160
        && !s
            .chars()
            .any(|c| c.is_control() || matches!(c,'\u{202a}'..='\u{202e}'|'\u{2066}'..='\u{2069}'))
}
impl Catalog {
    pub fn builtin() -> Self {
        Self(serde_json::from_str(include_str!("builtin.json")).expect("tested built-in catalog"))
    }
    pub fn revision(&self) -> u64 {
        self.0.revision
    }
    pub fn platforms(&self) -> &[String] {
        &self.0.platforms
    }
    pub fn profiles(&self) -> &[Profile] {
        &self.0.profiles
    }
    pub fn item(&self, id: &str) -> Option<&Item> {
        self.0.items.iter().find(|i| i.id == id)
    }
    pub fn search<'a>(
        &'a self,
        query: &str,
        category: Option<&str>,
        installed: Option<bool>,
        facts: &'a HashMap<String, Observation>,
    ) -> Vec<Card<'a>> {
        let q = query.trim().to_lowercase();
        self.0
            .items
            .iter()
            .filter_map(|item| {
                let observation = facts.get(&item.id);
                (category.is_none_or(|c| c == item.category)
                    && installed.is_none_or(|b| observation.and_then(|o| o.installed) == Some(b))
                    && [&item.id, &item.name, &item.pt, &item.en]
                        .iter()
                        .any(|s| s.to_lowercase().contains(&q)))
                .then_some(Card { item, observation })
            })
            .collect()
    }
    pub fn members(&self, id: &str) -> Result<Vec<&Item>> {
        let profile = self
            .profiles()
            .iter()
            .find(|p| p.id == id)
            .ok_or_else(|| Error::Unknown(id.into()))?;
        self.resolve(&profile.items)
    }
    pub fn resolve(&self, roots: &[String]) -> Result<Vec<&Item>> {
        if roots.is_empty() || roots.len() > 256 {
            return Err(Error::Empty);
        }
        unique(roots.iter())?;
        let mut result = Vec::new();
        for root in roots {
            self.visit(root, &mut HashSet::new(), &mut result)?;
        }
        Ok(result)
    }
    fn visit<'a>(
        &'a self,
        id: &str,
        path: &mut HashSet<String>,
        out: &mut Vec<&'a Item>,
    ) -> Result<()> {
        if out.iter().any(|i| i.id == id) {
            return Ok(());
        }
        let item = self.item(id).ok_or_else(|| Error::Unknown(id.into()))?;
        if !path.insert(id.into()) {
            return Err(Error::Cycle(id.into()));
        }
        for dep in &item.dependencies {
            self.visit(dep, path, out)?;
        }
        path.remove(id);
        out.push(item);
        Ok(())
    }
    fn validate(&self) -> Result<()> {
        let base = Self::builtin();
        let d = &self.0;
        if d.format != 1
            || d.revision == 0
            || d.platforms != base.0.platforms
            || d.items.len() != base.0.items.len()
            || d.profiles.len() != base.0.profiles.len()
        {
            return Err(Error::Format);
        }
        unique(d.items.iter().map(|i| &i.id))?;
        unique(d.profiles.iter().map(|p| &p.id))?;
        for i in &d.items {
            unique(i.dependencies.iter())?;
            self.visit(&i.id, &mut HashSet::new(), &mut Vec::new())?;
            let allowed = base
                .item(&i.id)
                .ok_or_else(|| Error::Unknown(i.id.clone()))?;
            if i.origin != allowed.origin
                || i.icon != allowed.icon
                || i.category != allowed.category
                || i.name != allowed.name
                || !label(&i.pt)
                || !label(&i.en)
                || i.dependencies != allowed.dependencies
            {
                return Err(Error::Policy(i.id.clone()));
            }
        }
        for p in &d.profiles {
            unique(p.items.iter())?;
            let required = base.members(&p.id)?;
            let actual = self.members(&p.id)?;
            if !label(&p.pt)
                || !label(&p.en)
                || required
                    .iter()
                    .any(|r| !actual.iter().any(|i| i.id == r.id))
                || actual.iter().any(|i| {
                    i.id == "code" || (i.category == "ai" && !required.iter().any(|r| r.id == i.id))
                })
            {
                return Err(Error::Policy(p.id.clone()));
            }
        }
        Ok(())
    }
}
