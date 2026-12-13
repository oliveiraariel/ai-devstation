//! Rebuild only a verified prefix. Missing service receipts are never
//! interpreted as permission to send a second request.
use super::{journal::Reservation, *};

pub fn resume(
    execution: &str,
    approved: &str,
    journal: &Journal,
    b: &mut impl Backend,
) -> Result<Report, Error> {
    let p = {
        let guard = journal.reserve(execution)?;
        guard.read::<Preview>("preview")?.ok_or(Error::Uncertain)?
    };
    run(&p, execution, approved, journal, b, None, true)
}
pub(super) fn recover(
    p: &Preview,
    guard: &Reservation<'_>,
    b: &mut impl Backend,
    report: &mut Report,
    changed: &mut HashSet<String>,
    passed: &mut HashSet<String>,
) -> Result<(), Error> {
    guard.active(&report.revision)?;
    let fresh = b.current()?;
    let mut events = 1;
    let mut pending = None;
    for (i, s) in p.plan.steps.iter().enumerate() {
        let n = i + 1;
        let req = guard.read::<Request>(&format!("attempt-{n}"))?;
        let receipt = guard.read::<Receipt>(&format!("receipt-{n}"))?;
        let outcome = guard.read::<Outcome>(&format!("outcome-{n}"))?;
        if let Some(req) = req {
            if req
                != Request::new(
                    &report.execution,
                    &report.revision,
                    s,
                    n,
                    Operation::Install,
                )
                || s.effect != Effect::Install
                || !eligible(s, p, false)
            {
                return Err(Error::Storage);
            }
            let r = receipt.as_ref().ok_or(Error::Uncertain)?;
            if r.attempt != req.attempt
                || r.digest != req.digest
                || r.timestamp == 0
                || r.result != ResultCode::Completed
            {
                return Err(Error::Uncertain);
            }
            changed.insert(s.item.clone());
            events += 2;
        } else if receipt.is_some() {
            return Err(Error::Storage);
        }
        if let Some(out) = outcome {
            if out.step != s.id || out.receipt != receipt {
                return Err(Error::Storage);
            }
            if out.state != State::Passed {
                return Err(Error::Uncertain);
            }
            events += 1;
            report.outcomes.push(out);
        } else {
            pending = receipt;
            break;
        }
    }
    let count: usize = guard.db.query_row(
        "SELECT count(*) FROM ExecutionEvent WHERE execution=?",
        [&report.execution],
        |r| r.get(0),
    )?;
    if count != events {
        return Err(Error::Storage);
    }
    if !matches_remaining(p, &fresh, changed) {
        return Err(Error::Drift);
    }
    let confirmed = report.outcomes.len();
    if let Some(receipt) = pending {
        report.outcomes.push(Outcome {
            step: p.plan.steps[confirmed].id.clone(),
            state: State::Passed,
            receipt: Some(receipt),
            observed_version: None,
        });
    }
    for (s, out) in p.plan.steps.iter().zip(&mut report.outcomes) {
        if !eligible(s, p, false)
            || (s.effect == Effect::Install) != out.receipt.is_some()
            || !s.dependencies.iter().all(|d| passed.contains(d))
        {
            return Err(Error::Storage);
        }
        inspect(b, s, out);
        if out.state != State::Passed {
            return Err(Error::Drift);
        }
        passed.insert(s.item.clone());
    }
    if report.outcomes.len() > confirmed {
        guard.write(
            &format!("outcome-{}", confirmed + 1),
            &report.outcomes[confirmed],
        )?;
    }
    Ok(())
}
