use super::{Error, Freshness};
use std::{
    io::Read,
    process::{Command, Stdio},
    thread,
    time::{Duration, Instant},
};

#[derive(Default)]
pub(super) struct Runner {
    #[cfg(test)]
    pub(super) config: Option<std::path::PathBuf>,
}

const MAX: u64 = 2 * 1024 * 1024;
impl Runner {
    fn run(&self, exe: &str, args: &[&str]) -> Result<(i32, String), Error> {
        let mut cmd = Command::new(exe);
        cmd.env_clear()
            .env("PATH", "/usr/bin:/bin")
            .env("LC_ALL", "C")
            .stdin(Stdio::null())
            .stderr(Stdio::null())
            .stdout(Stdio::piped());
        if exe != "/usr/bin/dpkg" {
            cmd.args([
                "-o",
                "Dir::Cache::pkgcache=",
                "-o",
                "Dir::Cache::srcpkgcache=",
                "-o",
                "Dir::Log::Planner=",
            ]);
            #[cfg(test)]
            if let Some(path) = &self.config {
                cmd.env("APT_CONFIG", path);
            }
        }
        let mut child = cmd.args(args).spawn().map_err(|_| Error::Unavailable)?;
        let stdout = child.stdout.take().ok_or(Error::Unavailable)?;
        let reader = thread::spawn(move || {
            let mut buf = Vec::new();
            stdout
                .take(MAX + 1)
                .read_to_end(&mut buf)
                .map_err(|_| Error::Unavailable)?;
            if buf.len() as u64 > MAX {
                return Err(Error::OutputLimit);
            }
            String::from_utf8(buf).map_err(|_| Error::InvalidResponse)
        });
        let start = Instant::now();
        let status = loop {
            match child.try_wait() {
                Ok(Some(status)) => break status,
                Ok(None) if start.elapsed() < Duration::from_secs(15) => {
                    thread::sleep(Duration::from_millis(5))
                }
                other => {
                    let _ = child.kill();
                    let _ = child.wait();
                    return Err(if other.is_err() {
                        Error::Unavailable
                    } else {
                        Error::TimedOut
                    });
                }
            }
        };
        let output = reader.join().map_err(|_| Error::Unavailable)??;
        Ok((status.code().ok_or(Error::Unavailable)?, output))
    }

    pub(super) fn cache(&self, action: &str, item: &str) -> Result<String, Error> {
        match self.run("/usr/bin/apt-cache", &[action, item])? {
            (0, text) => Ok(text),
            _ => Err(Error::Unavailable),
        }
    }
    pub(super) fn simulate(&self, exact: &[String], reinstall: bool) -> Result<String, Error> {
        let mut args = vec![
            "--simulate",
            "--no-install-recommends",
            "-qq",
            "-o",
            "APT::Get::Show-User-Simulation-Note=false",
            "install",
        ];
        if reinstall {
            args.push("--reinstall");
        }
        args.extend(exact.iter().map(String::as_str));
        match self.run("/usr/bin/apt-get", &args)? {
            (0, text) => Ok(text),
            _ => Err(Error::SolverFailed),
        }
    }
    pub(super) fn compare(&self, local: &str, candidate: &str) -> Result<Freshness, Error> {
        if local == candidate {
            return Ok(Freshness::Same);
        }
        let test = |op| match self.run(
            "/usr/bin/dpkg",
            &["--compare-versions", local, op, candidate],
        )? {
            (0, _) => Ok(true),
            (1, _) => Ok(false),
            _ => Err(Error::InvalidResponse),
        };
        if test("lt")? {
            Ok(Freshness::Outdated)
        } else if test("gt")? {
            Ok(Freshness::LocalNewer)
        } else {
            Ok(Freshness::Same)
        }
    }
}
