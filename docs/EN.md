# Devstation · English project guide

**Beta 2.13 · Stage 8 under validation** · [Candidate build and checks](engineering/beta-2-13.md#integração-e-instalador-candidato). The graphical installer now detects Betas 2.9 to 2.12 and leaves removal unchecked. The amd64 package was tested in isolated APT environments with a virtual display. Full Mint and Ubuntu desktop sessions and live account checks are still pending. This is a private test build.

**Beta 2.13 · Stage 7 under review** · Open Overview → OpenClaw Workspace → Execution profiles. Use Repair to update an existing managed runtime. Duplicate Equilíbrio or create a profile, choose the model and supported thinking level per role, then save. Review potential API charges before activating. Activation restarts the Gateway and sets defaults for new chats and projects. Resume uses the previously approved local revision. Export and import transfer JSON without credentials or billing authorization. Commercial accounts and Mint and Ubuntu qualification remain pending. [Technical notes](engineering/beta-2-13.md#perfis-de-execução).

**Beta 2.13 · Stage 6 under review** · Open Overview → OpenClaw Workspace → Providers and models. Select a provider to see methods advertised by the local Gateway. Finish authentication for agent main in the official browser panel and return to refresh. A cached listing or configured credential cannot establish successful inference. Tests require confirmation and may consume quota or incur API charges. [Verification and limitations](engineering/beta-2-13.md#provedores-e-modelos).

**Beta 2.13 · Stage 5 under review** · Open Overview → OpenClaw Workspace → Cloud backup. Confirm the GitHub account and the private destination. Keep a separate copy of your recovery password. Local backups remain readable and may contain credentials. Enabling a daily or weekly schedule stores the password in the Linux keyring. Retention defaults to keeping all copies. Recover into a managed profile running the same OpenClaw version. Only published GitHub revisions can be recovered for external projects. See the [validation notes](engineering/beta-2-13.md#backup-criptografado-em-nuvem). No 2.13 installer has been published.

**Historical baseline · Beta 2.9** · Use a disposable VM and the [release notes](engineering/beta-2-9.md) for recorded checksums. Extract Devstation-Beta-2.9.zip on Linux and launch the included installer. The native desktop runs batches and combines two SQLite histories. Browser preview remains read-only for package changes. Five presets cover 145 catalog choices. Account login, service health and task completion are separate checks. Qualification on Mint and Ubuntu is still open. Earlier milestones below are historical.

[Home](../README.md) · [Current checkpoint](../STATUS.md) · [Product brief](PRODUTO.md) · [Stage plan](ETAPAS.md) · [Handoff protocol](CONTINUIDADE.md)

Devstation is a planned Linux desktop and command-line tool for conventional and AI-assisted development. The repository includes isolated SQLite migrations and database tests. Check STATUS.md for the current stage and permission to proceed.

## Intended workflow

Inspect the environment without modifying it. Show installed and candidate versions, sources, missing dependencies and uncertainty. Let users install one app, select several, or prepare a whole profile through a manual guide or automated execution. Show the proposed changes before applying them. Verify each outcome and retain enough state to resume after interruptions. Do not count failed checks as successful installations.

Preserve compatible components by default. A clean reinstall targets selected managed tools only. Removing settings requires separate consent. Protect system Python, personal files, credentials, projects and unpushed commits. Authenticate through official flows when needed. Keep secrets out of logs and exported profiles.

The planned UI includes searchable cards, icons, a timeline, category bars, overall readiness, accessible status labels, light and dark themes, Brazilian Portuguese and English. Include development profiles, tweaks, diagnostics, backups and optional OpenClaw and Adaptive integration. General office applications are outside scope.

Prioritize Linux Mint with Cinnamon and Ubuntu with GNOME. Validate additional distributions and desktops individually. The proposed direction includes Rust, Tauri, React, TypeScript, SQLite and a validated catalog. Review these choices at the architecture stage. Packages and supported platforms require evidence.

## Accepted first-release scope

[Stage 1 vision](engineering/V.md) defines two outcomes on Mint/Cinnamon and Ubuntu/GNOME. Prepare a working OpenClaw and Adaptive station with a local Git commit and a verified task visible in Control Room, or install VS Code alone without triggering AI setup. Test both guided and automated paths. Require all mandatory checks to pass, no unapproved changes, no protected data loss and no redundant reinstalls on resume. Automated setup should require no typed commands after launch. Account sign-in and consent remain manual. Broader platform and catalog coverage, automatic GitHub synchronization and VPS provisioning are deferred. The owner accepted this scope on 13 December 2026. Its targets still require product testing.

## Requirements discovery

[Stage 3, Adaptive ID 02](engineering/02.md) proposes 12 rules, 20 functional requirements and 9 quality requirements. Check service dependencies before removing runtimes, distinguish completed work from verified readiness and preserve independent workflows when an account is unavailable. Four decisions were carried into specification. End-to-end application tests are pending.

## Requirements specification

[Stage 4](engineering/03.md) maps 20 functional and 10 quality requirements to [49 acceptance criteria](engineering/trace.json). The specification identifies Mint 22.3 Cinnamon and Ubuntu Desktop 24.04 LTS GNOME on x86-64 as test targets, read-only handling of external installations until explicit migration, manual deletion of eligible records and performance budgets under defined conditions. Review the [security controls](engineering/seguranca.md) and [test plan](engineering/testes.md) before acceptance. These targets still require product testing.

## Use cases

[Stage 5](engineering/04.md) covers 14 user workflows. The [case index](engineering/uc-trace.json) links them to the original acceptance criteria without modifying the specification matrix. The owner should review successful editor setup, denied access and recovery after a service failure. These are walkthroughs, not live tests.

## Domain model

[Stage 6](engineering/05.md) distinguishes local installations, service bindings, plan revisions, execution attempts and verification evidence. Readiness counts distinct mandatory checks with valid evidence against all mandatory checks in the confirmed plan. An empty set has no assessment. Reconcile interrupted work before retrying. The proposed recovery path after completed cancellation requires a new preview. Storage design is deferred.

## Conceptual data model

[Stage 7](engineering/06.md) presents six views of the same conceptual model. The draft distinguishes a fresh installation after removal from an in-place update and separates disposable reports from evidence required for recovery. Each relationship has minimum and maximum participation in both directions.

## Logical data model

[Stage 8](engineering/07.md) maps 19 entities and five many-to-many associations into 24 relations. Its dictionary identifies keys, optional fields, uniqueness and the division of responsibility between database constraints, transactions and external checks. See the physical model for migration checks.

## Physical storage

[Stage 9](engineering/08.md) adds a SQLite schema, two transactional migration steps and recovery tests. Run `python3 -B -m unittest discover -s tests -v` from the repository root. The suite uses disposable files. The Python helper is for database evaluation. Desktop implementation and target platform qualification remain pending.

## Architecture

[Stage 10](engineering/09.md) proposes a shared Rust core, standalone CLI, Tauri 2 desktop with React and TypeScript, SQLite and a restricted system service for authorized changes. The [local contracts](engineering/contracts/README.md) include a versioned schema and validation examples. Real privilege isolation, cross-user locking, provider integration and package tests remain pending.

## Linux inventory

[Stage 11, batch 10.1](engineering/10.md) introduces the Rust library. On a Linux development machine with Cargo, fetch dependencies once with `cargo fetch --locked --target x86_64-unknown-linux-gnu` on x86-64. Then run `cargo test --locked --offline --all-targets` and `cargo run --locked --offline --example inventory`. The probe reads metadata without running detected programs. Service declarations are not proof of health. Missing evidence remains unknown. Online candidate resolution and real Mint and Ubuntu qualification are pending.

## APT adapter

[Batch 10.2](../src/apt/mod.rs) queries local APT policy and simulates one exact candidate, rejecting ambiguous sources, unexpected removals and changed previews. It never refreshes repository indexes or performs installations. Native tests require apt-cache, apt-get and dpkg in /usr/bin and use temporary synthetic indexes. [Test evidence](engineering/10-2-evidencias.txt) covers Debian 13. Deployment on Mint and Ubuntu remains unverified.

## Delivery control

The [stage 2 governance plan](engineering/P.md) maps 20 artifacts to owners, evidence and review stages. The owner approves changes to scope, cost and risk. Stage approval and permission to start the next stage are separate. Consult [the decision history](../STATUS.md) for the accepted revision. Stage 3 uses Adaptive ID 02.

The 15 Adaptive phases cover vision, governance, requirements, specification, use cases, domain, conceptual, logical and physical models, architecture, core, UI, qualification, delivery and operations. Core and UI are further split into separately authorized batches. The owner authorizes one stage at a time. Stop at review, even after a successful merge.

For a new session, inspect main, open pull requests, the last checkpoint and any engineering manifest. Report discrepancies before writing. Save verified work in small commits, update STATUS.md with decisions, evidence, remaining risks and the next safe action. Confirm remote delivery. Never claim an unverified test or approval. Keep private data out of the public repository.

## Catalog and profiles

[Batch 10.3](../src/catalog/mod.rs) includes 13 components and Essential, OpenClaw and Adaptive profiles. VS Code remains optional. Search accepts English and Portuguese descriptions. Unknown installation status stays distinct from absence. [Tests](engineering/10-3-evidencias.txt) exercise signed revisions, rejection and offline recovery. Cached data is for display only. Production signing, transport and installation are pending.

## Preview commands

[Batch 10.4](../src/planner.rs) adds deterministic previews and a joint APT simulation. Run from the project root on x86-64 Linux with Rust and APT.

```sh
cargo run --locked -- catalog
cargo run --locked -- preview --item code
cargo run --locked -- preview --item git --item gh
cargo run --locked -- preview --profile adaptive --mode automatic --json
```

Human output is currently in Brazilian Portuguese. Both modes only preview. Exit code 0 means a preview was produced, including any blocked steps. Exit code 2 means a rejected request or planning error. Unverified origins and additional native effects require review. [Evidence](engineering/10-4-evidencias.txt) covers simulated targets and isolated APT indexes. No packages are installed.

## Execution and verification

[Batch 10.5](../src/executor/mod.rs) implements step sequencing, refusal, independent failure handling, receipt checks and replay protection. Run `cargo run --locked -- verify --item git --json` to exercise /usr/bin/git in a temporary repository with no remote. The development tests build a scriptless Git package and install it with dpkg in a private test root. The host package manager is never targeted. The D-Bus binary contract was tested in memory. Live Polkit, system service integration, editor launch and target distribution qualification remain pending. See [test evidence](engineering/10-5-evidencias.txt).

## Selective maintenance

[Batch 10.6](../src/executor/maintenance/mod.rs) separates upgrades, reinstalls and per-item preference removal. Try `cargo run --locked -- maintenance update --item git` or `cargo run --locked -- maintenance clean --item code --json`. These commands only preview. The CLI cannot establish ownership from package presence alone. Local Node output may show personal paths. Only AI DevStation preferences can be reset with separate consent and a verified copy. Restore refuses to overwrite newer data. Package rollback, host execution and general backup are outside this batch. See [test evidence](engineering/10-6-evidencias.txt).

## User environment adjustments

[Batch 10.7](../src/adjustments/mod.rs) adds two reversible user settings. Preview with `cargo run --locked -- adjust add --profile adaptive local-bin` or `cargo run --locked -- adjust add --profile openclaw nvm-dir`. Replace `add` with `undo` to preview removal. Review the proposed effect before repeating the command with `--confirm` and its revision. Confirmation writes to the user's environment.d directory on eligible targets. Never run as root.

The profile filters the suggestion. The environment applies to user services inheriting it from systemd. Sign out and back in and check the target process. Explicit service paths and environment overrides remain unchanged. NVM_DIR does not select a Node version. Existing third-party files are left alone. [Evidence](engineering/10-7-evidencias.txt) covers a real systemd generator with simulated desktop identification and temporary homes. Desktop qualification is pending.

## Batch 10.8 · History and recovery

Run `cargo run --locked -- history list` to inspect dated executor records. The initial list is empty. Package previews and user adjustments do not populate this ledger. Use `history backup` and retain the printed reference. Use `history restore REFERENCE` to validate the checksum and recover a separate archive. Live receipts remain intact. Use `history cleanup ID` to preview removal of one redundant closed report, then repeat with `--confirm REV` after reviewing the bytes and protected backups. All four commands accept `--json`.

The [Rust API](../src/executor/recovery.rs) resumes a verified installation prefix using the original execution ID, approved revision and trusted backend. Uncertain actions and interrupted resets require investigation. No privileged host installer is exposed. [Tests](engineering/10-8-evidencias.txt) cover child process termination, isolated dpkg, SQLite migration and archive recovery. Desktop and multi-user acceptance are pending.

## Batch 10.9 · Optional integrations

Use `cargo run --locked -- integrations --profile essential` to check a disposable Git commit and isolated Python environment. Profiles `openclaw` and `adaptive` add local service probes. Append `--json` for structured results. With those two profiles, explicitly adding `--github OWNER/REPO` asks the installed GitHub CLI to check read access. Sign in separately through `gh auth login`. Skip this option to stay local. No credentials are accepted on the AI DevStation command line.

The [demo contract](../src/executor/demo.rs) binds a dedicated account-holder approval to the plan, records its digest before dispatch, and only queries the existing request on retry. [Evidence](engineering/10-9-evidencias.txt) covers a simulated bridge and the Control Room event projection. Production worker dispatch, authenticated end-to-end validation and desktop acceptance are pending. All nine core batches are now available for review.

## Batch 11.1 · Desktop preview

With Rust, Cargo, Node.js 24 and npm installed, enter the desktop directory, run `npm ci` followed by `npm run preview`, and open `AI-DevStation.html`. Select English in the header. Batch 11.1 was approved on 2026-12-13 after 14 passing Chromium tests. The offline preview combines Rust catalog data with local planning options. Editing the selection leaves the saved profile intact. Built-in profiles support factory reset. Choose a profile, search with Ctrl + K, filter the included tools and review direct items and dependencies. No packages are installed. Profiles, visual style, theme, menu size and language persist where local storage is available.

The [desktop guide](../desktop/README.md) also covers the Tauri build and Playwright checks. Batch 11.2 opens the overview first. The native Linux app reads seven executables and two service definitions. The HTML alternates between an illustrative dashboard and a recorded Debian snapshot. The native app queries seven fixed HTTPS feeds with curl when online. Live provider validation is pending. Missing version data does not imply current software. See [evidence](engineering/11-2-evidencias.txt).

Batch 11.3 separates standalone tool selection from temporary profile changes. Open Tools to select VS Code alone, or enter through Preparation to adjust a profile. The 137 planning options include 13 policy entries. Only seven tools have inventory checks. Additional planning entries grant no execution privileges. See [catalog checks](engineering/11-3-evidencias.txt).

Batch 11.4 adds a preparation walkthrough after plan review. Manual mode advances one step at a time. Automatic mode pauses for simulated folder and sign-in decisions. The progress bar counts completed steps. Closing discards simulation progress. No packages are installed and no credentials are collected. See [checks](engineering/11-4-evidencias.txt).

Batch 11.5 adds simulated network failure, interrupted verification and uncertain outcomes. Select VS Code, advance one manual step, then choose Simulate failure. History retains the most recent 300 events until reload. A separate in-memory restore requires confirmation and never replaces current history. Closing the dialog discards the simulated backups. See [checks](engineering/11-5-evidencias.txt).

## Checking the desktop selection in a terminal

In Installation plan, expand **View roadmap in terminal**. Select and copy the command. From the project root, replace the initial `ai-devstation` with `cargo run --locked --` if the binary is not on PATH. Try `cargo run --locked -- roadmap --profile front --lang en` or `cargo run --locked -- roadmap --item 'Spring Boot' --lang en --json`. The planning presets are essential, adaptive, back and front. Only the roadmap uses these four presets. Older operational commands retain their own catalog and Portuguese messages. [Integration checks](engineering/11-6-evidencias.txt).

## Qualification in progress

The Linux Overview can read the 50 most recent local executor summaries on request. The read-only query does not initialize or migrate SQLite. HTML simulation events remain separate. No target desktop has been qualified. See [evidence and gaps](engineering/12.md).

## Experimental user-scoped VS Code operation

On a disposable target desktop, select only VS Code, finish review and choose Check real installation. The CLI equivalent is `ai-devstation editor`. Verify the preview before confirming. The application can deploy the Microsoft editor in the current user's home without changing APT. Type OK on line three of the disposable file and save within three minutes. The isolated Debian test verified the package and version, but a socket error prevented the real file test. [Qualification notes](engineering/12-editor.md).

## Historical desktop test · Alpha 1 and Beta 1.8

The [Beta 1.8 native amd64 package](engineering/beta-1-8.md) bundles the CLI and desktop without an administrative service. Use a disposable Mint 22.x Cinnamon or Ubuntu 24.04 GNOME VM with a snapshot. Verify its checksum, then install with `sudo apt install ./Devstation-Beta-1.8.deb`. Open Devstation (Beta 1.8) from the menu as a regular user. Close it before removing the version-specific package through your package manager or `sudo apt remove devstation-beta-1-8`. User data and installed tools remain. Mint Software Manager rendering and real target qualification remain pending.
