//! Read-only catalog for the graphical planner. Does not extend executor policy.
use super::{Catalog, Error, Result};
use serde::{Deserialize, Serialize};
use std::collections::{HashMap, HashSet};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Group {
    group: String,
    pt: String,
    en: String,
    project: bool,
    dependencies: Vec<String>,
    names: Vec<String>,
}
#[derive(Serialize)]
pub struct Choice {
    pub id: String,
    pub name: String,
    pub group: String,
    pub pt: String,
    pub en: String,
    pub project: bool,
    pub dependencies: Vec<String>,
    pub origin: Option<String>,
}

impl Catalog {
    pub fn choices(&self) -> Result<Vec<Choice>> {
        let mut all: Vec<_> = self
            .0
            .items
            .iter()
            .map(|t| {
                let group = match t.id.as_str() {
                    "git" | "python3" | "venv" => "Base",
                    "node" | "npm" => "Node.js",
                    "code" => "IDE",
                    _ => "OpenClaw",
                };
                Choice {
                    id: t.id.clone(),
                    name: if t.id == "code" {
                        "VS Code".into()
                    } else {
                        t.name.clone()
                    },
                    group: group.into(),
                    pt: t.pt.clone(),
                    en: t.en.clone(),
                    project: false,
                    dependencies: t.dependencies.clone(),
                    origin: Some(t.origin.clone()),
                }
            })
            .collect();
        let groups: Vec<Group> =
            serde_json::from_str(include_str!("planning.json")).map_err(|_| Error::Format)?;
        for g in groups {
            for name in g.names {
                all.push(Choice {
                    id: name.clone(),
                    name,
                    group: g.group.clone(),
                    pt: g.pt.clone(),
                    en: g.en.clone(),
                    project: g.project,
                    dependencies: g.dependencies.clone(),
                    origin: None,
                });
            }
        }
        let mut index = HashMap::new();
        for c in &all {
            if c.id.trim().is_empty()
                || c.name.trim().is_empty()
                || c.group.trim().is_empty()
                || c.pt.is_empty()
                || c.en.is_empty()
            {
                return Err(Error::Format);
            }
            if index.insert(c.id.as_str(), c).is_some() {
                return Err(Error::Duplicate(c.id.clone()));
            }
            super::unique(c.dependencies.iter())?;
        }
        fn visit<'a>(
            id: &'a str,
            index: &HashMap<&str, &'a Choice>,
            path: &mut HashSet<&'a str>,
        ) -> Result<()> {
            if !path.insert(id) {
                return Err(Error::Cycle(id.into()));
            }
            let item = index.get(id).ok_or_else(|| Error::Unknown(id.into()))?;
            for dep in &item.dependencies {
                visit(dep, index, path)?
            }
            path.remove(id);
            Ok(())
        }
        for c in &all {
            visit(&c.id, &index, &mut HashSet::new())?
        }
        Ok(all)
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn planning_is_complete_and_separate() {
        let c = Catalog::builtin();
        let all = c.choices().unwrap();
        assert_eq!(all.len(), 142);
        assert_eq!(all.iter().filter(|x| x.origin.is_some()).count(), 13);
        for t in all {
            if let Some(source) = t.origin {
                let policy = c.item(&t.id).unwrap();
                assert_eq!(source, policy.origin);
                assert_eq!(t.dependencies, policy.dependencies);
            } else {
                assert!(c.item(&t.id).is_none());
            }
        }
        assert!(c.resolve(&["Laravel".to_owned()]).is_err());
    }
}

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Preset {
    pub id: String,
    pub pt: String,
    pub en: String,
    pub description: String,
    pub english: String,
    pub items: Vec<String>,
}
impl Catalog {
    pub fn presets(&self) -> Result<Vec<Preset>> {
        let p: Vec<Preset> =
            serde_json::from_str(include_str!("presets.json")).map_err(|_| Error::Format)?;
        let choices = self.choices()?;
        super::unique(p.iter().map(|x| &x.id))?;
        for row in &p {
            super::unique(row.items.iter())?;
            if row.items.is_empty()
                || row
                    .items
                    .iter()
                    .any(|id| !choices.iter().any(|c| &c.id == id))
            {
                return Err(Error::Format);
            }
        }
        Ok(p)
    }
}
