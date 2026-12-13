//! Per-user environment.d changes only. No shell evaluation, sudo or service restarts.
mod files;
#[cfg(test)]
mod tests;
use crate::{catalog::Catalog, planner::hash, platform, Context, Local, Platform, Source, Target};
use files::{Files, Ownership};
use serde::Serialize;
use std::{
    env, fs,
    os::unix::fs::MetadataExt,
    path::PathBuf,
    process::{Command, Stdio},
};

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "kebab-case")]
pub enum Setting {
    LocalBin,
    NvmDir,
}
impl Setting {
    fn file(self) -> &'static str {
        match self {
            Self::LocalBin => "80-ai-devstation-local-bin.conf",
            Self::NvmDir => "81-ai-devstation-nvm-dir.conf",
        }
    }
    fn content(self) -> &'static str {
        match self {
            Self::LocalBin => "PATH=${PATH:-/usr/local/bin:/usr/bin:/bin}:${HOME}/.local/bin\n",
            Self::NvmDir => "NVM_DIR=${NVM_DIR:-${HOME}/.nvm}\n",
        }
    }
    fn key(self) -> &'static str {
        match self {
            Self::LocalBin => "PATH",
            Self::NvmDir => "NVM_DIR",
        }
    }
}
#[derive(Debug, Serialize, PartialEq, Eq, Copy, Clone)]
#[serde(rename_all = "snake_case")]
pub enum Decision {
    Add,
    Undo,
    AlreadyManaged,
    AlreadyPresent,
    NothingToUndo,
    OutsideTarget,
    NotRequired,
    Conflict,
    Unsafe,
    Unavailable,
}
#[derive(Debug, Serialize, PartialEq, Eq)]
pub struct Review {
    pub profile: String,
    pub setting: Setting,
    pub decision: Decision,
    pub revision: String,
    pub file: &'static str,
    pub variable: &'static str,
    pub bytes: usize,
    pub scope: &'static str,
    pub template: &'static str,
    pub new_session: bool,
    pub active_in_process: bool,
    #[serde(skip)]
    generated_digest: String,
}
#[derive(Debug, PartialEq, Eq)]
pub enum Error {
    Invalid,
    Denied,
    Drift,
    Busy,
    Unsafe,
    Storage,
    Verification,
    Recovery,
}
type Result<T> = std::result::Result<T, Error>;

struct Session {
    home: PathBuf,
    config: PathBuf,
    platform: Platform,
    path: String,
    nvm: Option<String>,
    uid: u32,
}
impl Session {
    fn local() -> Result<Self> {
        let home = env::var_os("HOME")
            .map(PathBuf::from)
            .ok_or(Error::Unsafe)?;
        let config = env::var_os("XDG_CONFIG_HOME")
            .filter(|x| !x.is_empty())
            .map(PathBuf::from)
            .unwrap_or_else(|| home.join(".config"));
        let platform = platform::detect(&Local, &Context::current());
        let uid = fs::metadata("/proc/self").map_err(|_| Error::Unsafe)?.uid();
        let nvm = env::var_os("NVM_DIR")
            .map(|s| s.into_string().map_err(|_| Error::Unsafe))
            .transpose()?;
        Ok(Self {
            home,
            config,
            platform,
            path: env::var("PATH").map_err(|_| Error::Unsafe)?,
            nvm,
            uid,
        })
    }
    fn target(&self, setting: Setting) -> PathBuf {
        self.home.join(match setting {
            Setting::LocalBin => ".local/bin",
            Setting::NvmDir => ".nvm",
        })
    }
    fn contains(&self, setting: Setting, value: &str) -> bool {
        match setting {
            Setting::NvmDir => std::path::Path::new(value) == self.target(setting),
            Setting::LocalBin => env::split_paths(value).any(|p| p == self.target(setting)),
        }
    }
    fn required(&self, profile: &str, setting: Setting) -> bool {
        let target = self.target(setting);
        match setting {
            Setting::NvmDir => {
                profile != "essential"
                    && fs::symlink_metadata(target.join("nvm.sh"))
                        .is_ok_and(|m| m.is_file() && m.uid() == self.uid && m.mode() & 0o022 == 0)
            }
            Setting::LocalBin => {
                let commands = match profile {
                    "essential" => &["git", "python3"][..],
                    _ => &["git", "gh", "python3", "node", "npm", "openclaw"][..],
                };
                commands.iter().any(|cmd| {
                    Local.executable(&target.join(cmd)).is_ok()
                        && !env::split_paths(&self.path)
                            .any(|dir| Local.executable(&dir.join(cmd)).is_ok())
                })
            }
        }
    }
    /// Inspect just one generated variable. Never log, evaluate or persist
    /// other environment values. Use a clean process seed for verification.
    fn generated(&self, setting: Setting) -> Result<String> {
        let out = Command::new("/usr/bin/timeout")
            .args([
                "-k",
                "1",
                "5",
                "/usr/lib/systemd/user-environment-generators/30-systemd-environment-d-generator",
            ])
            .env_clear()
            .env("HOME", &self.home)
            .env("XDG_CONFIG_HOME", &self.config)
            .env("PATH", &self.path)
            .stdin(Stdio::null())
            .stderr(Stdio::null())
            .output()
            .map_err(|_| Error::Verification)?;
        if !out.status.success() || out.stdout.len() > 1024 * 1024 {
            return Err(Error::Verification);
        }
        let key = format!("{}=", setting.key());
        let raw = std::str::from_utf8(&out.stdout).map_err(|_| Error::Verification)?;
        let mut values = raw.lines().filter_map(|l| l.strip_prefix(&key));
        let Some(value) = values.next() else {
            return Ok(if setting == Setting::LocalBin {
                self.path.clone()
            } else {
                String::new()
            });
        };
        let value = value
            .strip_prefix('"')
            .and_then(|s| s.strip_suffix('"'))
            .unwrap_or(value);
        if values.next().is_some() || value.contains(['\\', '"', '\'', '\n', '\r']) {
            return Err(Error::Verification);
        }
        Ok(value.into())
    }
    fn review(&self, profile: &str, setting: Setting, undo: bool) -> Result<Review> {
        if !Catalog::builtin()
            .profiles()
            .iter()
            .any(|p| p.id == profile)
        {
            return Err(Error::Invalid);
        }
        let target = self.target(setting);
        let current = if setting == Setting::LocalBin {
            self.path.as_str()
        } else {
            self.nvm.as_deref().unwrap_or("")
        };
        let active = self.contains(setting, current);
        let mut baseline = String::new();
        let mut identity = None;
        let decision = if self.platform.target != Target::Planned {
            Decision::OutsideTarget
        } else if profile == "essential" && setting == Setting::NvmDir {
            Decision::NotRequired
        } else if self.uid == 0
            || !self.home.is_absolute()
            || !self.config.is_absolute()
            || self
                .config
                .to_str()
                .is_none_or(|s| s.contains([':', '\n', '\r']))
            || self
                .home
                .to_str()
                .is_none_or(|s| s.contains([':', '\n', '\r', '"', '\\']))
            || env::split_paths(&self.path).any(|p| !p.is_absolute())
        {
            Decision::Unsafe
        } else {
            let files = Files::new(self, setting);
            match files.status() {
                Err(_) => Decision::Unsafe,
                Ok(Ownership::Conflict) => Decision::Conflict,
                Ok(Ownership::Managed(id)) => {
                    identity = Some(id);
                    match self.generated(setting) {
                        Ok(value) => {
                            baseline = value;
                            if undo {
                                Decision::Undo
                            } else if self.contains(setting, &baseline) {
                                Decision::AlreadyManaged
                            } else {
                                Decision::Conflict
                            }
                        }
                        Err(_) => Decision::Unavailable,
                    }
                }
                Ok(Ownership::Absent) if undo => Decision::NothingToUndo,
                Ok(Ownership::Absent) if active => Decision::AlreadyPresent,
                Ok(Ownership::Absent) if setting == Setting::NvmDir && self.nvm.is_some() => {
                    Decision::Conflict
                }
                Ok(Ownership::Absent) if !self.required(profile, setting) => Decision::NotRequired,
                Ok(Ownership::Absent) if !files.safe_target(&target) => Decision::Unsafe,
                Ok(Ownership::Absent) => match self.generated(setting) {
                    Err(_) => Decision::Unavailable,
                    Ok(value) => {
                        baseline = value;
                        if self.contains(setting, &baseline) {
                            Decision::AlreadyPresent
                        } else if (setting == Setting::NvmDir && !baseline.is_empty())
                            || (setting == Setting::LocalBin
                                && env::split_paths(&baseline).any(|p| !p.is_absolute()))
                        {
                            Decision::Conflict
                        } else {
                            Decision::Add
                        }
                    }
                },
            }
        };
        let scope = hash(&(
            &self.platform.distribution,
            &self.platform.version,
            &self.platform.architecture,
            &self.platform.desktop,
            self.uid,
            self.home.as_os_str().as_encoded_bytes(),
            self.config.as_os_str().as_encoded_bytes(),
        ));
        let revision = hash(&(
            "adjust/v1",
            scope,
            profile,
            setting,
            undo,
            decision,
            identity,
            current,
            &baseline,
            setting.content(),
        ));
        Ok(Review {
            profile: profile.into(),
            setting,
            decision,
            revision,
            file: setting.file(),
            variable: setting.key(),
            bytes: setting.content().len(),
            scope: "systemd-user",
            template: setting.content().trim_end(),
            new_session: matches!(decision, Decision::Add | Decision::Undo)
                || (decision == Decision::AlreadyManaged && !active),
            active_in_process: active,
            generated_digest: hash(&baseline),
        })
    }
    fn commit(
        &self,
        profile: &str,
        setting: Setting,
        undo: bool,
        approved: &str,
    ) -> Result<Review> {
        let review = self.review(profile, setting, undo)?;
        if approved != review.revision {
            return Err(Error::Drift);
        }
        match review.decision {
            Decision::AlreadyManaged | Decision::AlreadyPresent | Decision::NothingToUndo => {
                return Ok(review)
            }
            Decision::Add | Decision::Undo => {}
            _ => return Err(Error::Denied),
        }
        let files = Files::new(self, setting);
        let _lock = files.lock()?;
        if self.review(profile, setting, undo)? != review {
            return Err(Error::Drift);
        }
        let base = self.generated(setting)?;
        if hash(&base) != review.generated_digest {
            return Err(Error::Drift);
        }
        let target = self.target(setting);
        let value = target.to_str().ok_or(Error::Unsafe)?;
        if undo {
            files.undo()?;
            if files.status()? != Ownership::Absent {
                return Err(Error::Recovery);
            }
            let after = self.generated(setting).map_err(|_| Error::Recovery)?;
            // Later user overrides may mask the managed setting. Never replace them.
            if after != base {
                let valid = match setting {
                    Setting::LocalBin => base == format!("{after}:{value}"),
                    Setting::NvmDir => base == value && after.is_empty(),
                };
                if !valid {
                    return Err(Error::Recovery);
                }
            }
        } else {
            let expected = if setting == Setting::LocalBin {
                format!("{base}:{value}")
            } else {
                value.into()
            };
            files.add()?;
            if self.generated(setting).as_deref() != Ok(expected.as_str()) {
                files.undo().map_err(|_| Error::Recovery)?;
                if self.generated(setting).as_deref() != Ok(base.as_str()) {
                    return Err(Error::Recovery);
                }
                return Err(Error::Verification);
            }
        }
        Ok(review)
    }
}

/// Without a revision the operation is read-only. Re-read all inputs at confirmation.
pub fn adjust(
    profile: &str,
    setting: Setting,
    undo: bool,
    approved: Option<&str>,
) -> Result<Review> {
    let session = Session::local()?;
    match approved {
        Some(revision) => session.commit(profile, setting, undo, revision),
        None => session.review(profile, setting, undo),
    }
}
