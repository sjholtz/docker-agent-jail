# Docker Agent Jail — Development Map

**Baseline:** Accepted Phase 1 (2026-12-21), shared-baseline

**Current work:** Phase 2 — host initialization and image construction.
**Next increment:** Phase 3, only after Phase 2 acceptance.

This is a cumulative roadmap, not a changelog. Keep it current in every
increment. `DESIGN.md` contains the architecture and decision rationale;
`CONTRIBUTING.md` contains the development and exchange procedures.
`DISCUSSION.md` and `COMMIT.md` document the current implementation
increment and are updated with each subsequent delivery.

## 1. Status conventions

A checked implementation task means its stated acceptance criteria have
been met, not simply that code exists. Track implementation, testing,
and human acceptance separately. Suggested phase states:

- Planned: no implementation delivered.
- In progress: implementation underway or delivered in part.
- Implemented: the scoped code exists; verification may be incomplete.
- Verified: specified checks have passed; identify any exclusions.
- Accepted: the human has reviewed and accepted the increment.

Do not mark a phase verified on the strength of mocked tests alone when
real Docker or host network behavior is part of its acceptance criteria.
Record the environment and results of actual tests in `DISCUSSION.md`.
A phase may be split across multiple independently reviewable patches.

## 2. Milestones

| Milestone | Phases | Deliverable | Current status |
| --- | --- | --- | --- |
| Phase 0 | 0 | Architecture and development standards | Accepted |
| v0.1 | 1–2 | Development infrastructure and reusable image | Phase 1 accepted; Phase 2 correction, Docker retest pending |
| v0.2 | 3–5 | Persistent offline terminal jail and host project lifecycle | Planned |
| v0.3 | 6 | Restricted host-local services and network profiles | Planned |
| v0.4 | 7–7.2 | Restricted remote APIs, maintenance and external tool services | Planned |
| v1.0 | 8–9 | Agent interfaces, full acceptance testing and documentation | Planned |

Release numbers are planning labels, not existing releases. Prefer small,
well-tested increments over attempting all tasks in one patch.

## 3. Phase 0 — Architecture and development standards

**Status:** Accepted; Phase 1 authorized by the human on 2026-12-21.

### Deliverables

- [x] `DESIGN.md`: consolidate architecture, requirements, security
  limitations, proposed approaches, and open decisions.
- [x] `MAP.md`: consolidate revised phases and acceptance criteria.
- [x] `CONTRIBUTING.md`: record understanding-oriented development,
  documentation, formatting, typing, and patch exchange procedures.
- [x] Incorporate the approved multiple-session design into DESIGN.md
  and this roadmap; implementation and tests remain planned.
- [x] Incorporate service-based network authorization, host profiles,
  external tool services and Phase 7.2; implementation remains planned.
- [x] Human review of all three documents.
- [x] Establish reviewed documents as the authoritative design baseline
  for the new development thread.

The Phase 0 archive supplied with the Phase 1 request is authoritative.
Phase 0 itself contained no implementation or integration tests.

**Exit criterion:** The human accepts the design baseline and authorizes
Phase 1. Unresolved implementation choices are explicitly retained.

## 4. Phase 1 — Repository and development infrastructure

**Status:** Accepted by the human; shared baseline established.
**Depends on:** Phase 0 acceptance.

### 4.1. Repository structure

Start with a coherent skeleton, not a set of empty implementation
modules. The following is the intended shape as the project grows:

```text
docker-agent-jail/
    .dockerignore
    .gitignore
    .editorconfig
    .github/workflows/ci.yaml
    Dockerfile
    README.md
    SECURITY.md
    TESTING.md
    DESIGN.md
    MAP.md
    CONTRIBUTING.md
    DISCUSSION.md
    COMMIT.md
    initialize.sh
    build.sh
    pyproject.toml
    uv.lock
    defaults/
        system/bashrc
        home/.bashrc
        home/.bash_history
        home/.python_history
        home/.profile
        home/.gitconfig
    scripts/                  # common implementation and helpers
        addons/               # later proxy addons
    tests/
        integration/
    build-context/            # only if needed; generated, ignored
```

Later add `docker-jail`, `docker-terminal-jail`, `docker-agent-jail`,
`docker-codex-jail`, the independent unlock utility, and maintenance
entry point when their functions are implemented. Choose the actual
module layout incrementally; the common implementation may be Python,
Bash, or a carefully justified combination. Avoid speculative modules.

The Phase 1 skeleton contained infrastructure only. Phase 2 adds the
Dockerfile, initialize/build scripts and defaults, and replaces the
deny-all .dockerignore with a build allowlist. Empty histories are
generated in the image rather than tracked as files. Actual launcher
modules remain deferred.

### 4.2. Implementation tasks

- [x] Establish Git repository conventions and safe ignore patterns.
- [x] Preserve the three Phase 0 documents in the initial repository.
- [x] Add initial `README.md`, `SECURITY.md`, and `TESTING.md` with
  explicit implementation status; do not advertise unbuilt features.
- [x] Add the increment-specific `DISCUSSION.md` and `COMMIT.md`.
- [x] Configure Python 3.14-compatible host development tooling using uv.
- [x] Pin Ruff and ty explicitly; generate and deliver `uv.lock` for
  the initial human-reviewed commit.
- [x] Configure Ruff line length 75 and editor formatting conventions.
- [x] Establish typed Python style and static checking from the start.
- [x] Configure `unittest` discovery and meaningful offline tests.
- [x] Configure ShellCheck, shfmt, actionlint, and GitHub Actions CI.
- [x] Keep local checks and CI consistent, with pinned tools/actions and
  locked Python dependencies; document verification of versions.
- [x] Establish the initial ZIP delivery and shared Git baseline process.

### 4.3. Acceptance criteria

- [x] Initial repository is complete and inspectable as a ZIP archive.
- [x] No credentials, private CA material, generated contexts, caches,
  or host project data are included.
- [x] Applicable offline tests and static checks pass without Docker or
  provider credentials. Tests do not contact the network once tools and
  dependencies have been provisioned.
- [x] Local CI-equivalent commands are documented and reproducible.
- [x] GitHub Actions execution is explicitly left for the human to
  verify; actionlint and equivalent local checks passed.
- [x] Human reviews and accepts the increment and establishes
  `shared-baseline`. Hosted CI results were not independently verified.

### 4.4. Verification and remaining work

- Python 3.14.11, uv 0.13.15, Ruff 0.16.10, ty 0.0.109,
  ShellCheck 0.12.0, shfmt 3.15.0 and actionlint 1.7.12 were used
  on Debian 13 (Linux x86_64); see TESTING.md and DISCUSSION.md.
- All 20 offline regression tests passed, as did the static checks.
  The repository whitespace checker validates tracked and nonignored
  new regular text files, not generated directories.
- Native development tool provisioning is initially Linux x86_64;
  the hosted runner uses Ubuntu 26.04 with uv-managed Python 3.14,
  aligning with the intended host and jail image distribution. This
  runner selection supersedes the initial Ubuntu 24.04 choice.
  The target jail image remains to be tested in Phase 2.
  actionlint 1.7.12 requires temporary registration of the exact
  hosted runner label in its custom-label configuration. See
  TESTING.md and the Phase 1 discussion in the accepted baseline.
- In Phase 1 the assistant performed no hosted CI or Docker tests.
  The human accepted all files unchanged, committed, tagged locally,
  and pushed to GitHub. The Phase 2 patch is based on commit
  c4f2c883eabef2ddfab67cbf4574d4004f46ec93, cross-checked against
  the accepted Phase 1 tree.

## 5. Phase 2 — Host initialization and image construction

**Status:** Implemented; initial real builds and smoke checks passed.
Correction 02-03 passes offline checks; Docker retest and human
acceptance pending.
**Depends on:** Phase 1 acceptance.

Patch 02-02 improves the implementation walkthrough for human review
and establishes the top-down documentation requirement in
CONTRIBUTING.md Section 2.2. It is documentation-only, applied after
02-01. No implementation, test code or acceptance criteria changed.
Patch 02-03 follows the human's real testing and confirmed Codex
cleanup warning; isolate the build-time version check and require
a clean seed home. See DISCUSSION.md and TESTING.md.

### 5.1. Host initialization and build context

The following host-script tasks were exercised with real filesystem,
OpenSSL and Bash operations, and a simulated Docker CLI. Actual Docker
access/build/output behavior still requires the checks in Section 5.4.

- [x] Implement `initialize.sh` with Docker and prerequisite checks.
- [x] Create minimal XDG configuration/state directories safely; preserve
  existing configuration and credentials on repeated initialization.
- [x] Implement `build.sh` with a clean temporary build context and
  explicit file selection.
- [x] Validate and stage only the public mitmproxy CA certificate.
- [x] Define behavior when the certificate is absent (remote-ready build
  versus explicit certificate-free build, if supported).
- [x] Pass through build arguments without unsafe shell evaluation.
- [x] Report the built image identity; clean only generated context files.

### 5.2. Dockerfile and development software

- [x] Verify availability of `ubuntu:26.04` and Python 3.14 packages
  using registry/package metadata and real image construction.
- [x] Install essential development tools, process utilities, CA trust,
  and capability inspection tools.
- [x] Create non-root `agent` with stable UID/GID and owned directories.
- [x] Install pinned `uv` and `uvx` using official multi-stage source.
- [x] Set `UV_PYTHON_DOWNLOADS=never` and `UV_LINK_MODE=copy`.
- [x] Install pinned Codex CLI; evaluate standalone versus npm method.
- [ ] Configure applicable CA trust variables and verify client support.
- [x] Review version and digest pinning; document explicit upgrades.

The Dockerfile implements the installation and user settings above,
with Ubuntu 26.04, uv/uvx 0.13.15, Codex 0.179.0, and agent
UID/GID 10001. The human's four initial smoke tests verified these
items on 2026-12-22. Live TLS client support remains deferred to the
networking phases. The corrected image still needs a retest.

### 5.3. Bash and home defaults

- [x] Install root-owned `/etc/docker-agent/bashrc`.
- [x] Seed `/home/agent/.bashrc` to source system defaults before local
  customization; include empty histories and other approved defaults.
- [x] Configure unlimited histories, `histappend`, leading-space
  exclusion, prompt-time history appending, editor and local tool PATH.
- [ ] Review system Bash configuration with the human before finalizing.
- [x] Use default Python 3.14 history behavior; no old-version workaround
  in the configuration; the human confirmed interactive Python history.

The human's smoke tests and manual interactive Bash/Python session
verified the installed files, history and prompts. Final human
acceptance of the corrected image remains open.

### 5.4. Tests and acceptance criteria

- [ ] Clean build and repeated build succeed; arguments pass correctly.
- [x] Image has expected OS, Python, uv, uvx, Codex, and utilities.
- [x] Runtime identity is non-root; agent cannot write system defaults.
- [x] Seed home is correctly owned and writable by agent.
- [x] Interactive Bash startup and history behavior work as intended.
- [ ] CA trust is installed as intended; no private key or real provider
  secret appears in context, image layers, configuration or history.
- [x] Missing prerequisites and invalid certificates fail clearly
  in offline host-script tests.
- [x] Repeated initialization preserves existing credentials/config
  in offline host-script tests.
- [x] Offline script tests pass; real Docker smoke tests are documented
  and their actual execution status recorded.
- [ ] Corrected image seeds no Codex state or build-check directory;
  Codex startup produces no stale-helper cleanup warning for either
  CA variant; rerun both complete build/rebuild/smoke sequences.

The checked runtime criteria above were verified for patches 02-01
and 02-02 by the human. The synthetic-CA build and rebuild passed; the
certificate-free image was built once and smoke-tested twice. CA
verification succeeded and image history/configuration showed no
secret material; history inspection is not a full layer scan. Real
Docker was unavailable to the assistant for 02-03. The 42 offline
tests passed, but the corrected image has not been built or tested.
See TESTING.md for the remaining review and retest.

**Milestone v0.1:** Reproducible development environment, before project
identity, persistent volumes, or real agent networking are introduced.

## 6. Phase 3 — Project identity, registry and persistent volumes

**Status:** Planned.
**Depends on:** Phase 2 image and user ownership conventions.

### 6.1. Identity and registry

- [ ] Generate 256-bit random IDs using `openssl rand -hex 32`.
- [ ] Use 16-hex-character abbreviated resource names and full-ID labels.
- [ ] Validate project ID files, protect with mode `0444`, and preserve
  on repeated initialization; exclude metadata from the jail and Git.
- [ ] Implement canonical path detection and host-side JSON registry.
- [ ] Validate Docker daemon/context association and resource role labels.
- [ ] Implement locking, atomic updates, and recoverable transactions.
- [ ] Implement status/path reporting without unnecessary resource
  creation.

### 6.2. Two named volumes

- [ ] Create and label per-project home and workspace volumes.
- [ ] Seed empty home from image defaults and preserve existing homes.
- [ ] Establish workspace-volume ownership and initialization interface;
  actual project import/export is Phase 4.
- [ ] Define missing-volume recovery rather than silent reinitialization.
- [ ] Verify no unrelated resource can be adopted on a name collision.

### 6.3. Relocation, duplication, recovery

- [ ] Automatically update registry for safely established moves; keep
  only the current path in the registry.
- [ ] Detect copies with duplicate IDs; prompt for new identity and
  independent volumes, default abort. No ordinary move/copy CLI flags.
- [ ] Distinguish nonexistent, inaccessible, and ambiguous old paths,
  including unavailable mounts. Fail safely on ambiguity.
- [ ] Implement a recoverable volume-copy transaction with consistent
  source, verified labels, ownership, disk space and failure handling.
- [ ] Resolve missing/corrupt ID, lost registry, and daemon migration
  cases.
- [ ] Define interaction with copied locked/dirty workspaces in Phase 4;
  do not assume copied host files include unexported workspace changes.

### 6.4. Tests and acceptance criteria

- [ ] Distinct projects (including same directory basename) get distinct
  IDs and volumes; deliberately simulated short-ID collision is rejected.
- [ ] Repeated initialization preserves IDs, user files and resource
  labels.
- [ ] `.bashrc`, Bash/Python history, uv cache and representative Codex
  state survive container removal and image rebuild.
- [ ] System Bash updates do not overwrite persistent customizations.
- [ ] Move preserves identity and both volumes without ordinary prompt;
  copy creates new identity and independent volume contents.
- [ ] Changes in copied volumes do not affect the original.
- [ ] Interrupted copy or registry updates are recoverable; no data loss
  or unrelated cleanup on failure.
- [ ] Missing resources, malformed metadata and noninteractive ambiguity
  fail safely; concurrent initialization is serialized.

## 7. Phase 4 — Offline terminal jail and host project lifecycle

**Status:** Planned.
**Depends on:** Phase 3.
**Design dependencies:** Lock, baseline, and import must be implemented as
one consistent checkout transaction even if developed in subincrements.

### 7.0. Common launcher and workspace import

- [ ] Implement `docker-jail` and `docker-terminal-jail` convenience
  wrapper first; agent and Codex wrappers arrive in Phase 8.
- [ ] Default to CWD and offline networking for a newly started
  environment; accept an explicit project path. A session joining a
  running container inherits its verified active policy if no profile is
  specified; report that policy. Reject silent conflicting changes.
- [ ] Create/restart/remove the working container without losing either
  volume; distinguish removal from workspace reset.
- [ ] Use existing local image; no implicit pull at launch.
- [ ] Define workspace copy exclusions and `.git/` inclusion policy.
- [ ] Safely import recursive content, including intended hidden files,
  ownership, relevant permissions, and permitted link types.
- [ ] Validate symbolic/hard links, special files and mount boundaries;
  prevent access to unrelated host files or metadata.
- [ ] Start one working container per project in detached mode using
  `--init` and a long-running non-root keeper (candidate: `sleep
  infinity`); verify lifecycle and security behavior.
- [ ] Open the first and all additional Bash sessions via host-side
  `docker exec`, with non-root identity and `/workspace` as initial CWD.
  Repeated launcher calls reuse the validated running container.
- [ ] Preserve independent terminal I/O, signals and command exit
  status; handle interactive and noninteractive invocations safely.
- [ ] Leave the container running when any or all sessions exit. Add
  explicit stop (candidate `--stop`) with warnings for active processes;
  retain both volumes and checkout lock when stopping.
- [ ] Implement diagnostics and status/path reporting, including active
  container network policy and detectable sessions/processes.

### Phase 4.1 — Logical project locking

- [ ] Define checkout state and launcher-owned `LOCKED` marker contents.
- [ ] Reject an unrelated pre-existing `LOCKED` path without overwriting.
- [ ] Serialize registry and container lifecycle operations with
  short-lived advisory locks; never hold an exclusive lock throughout
  an interactive session. Keep session admission race-safe against
  exclusive operations requiring a quiescent workspace.
- [ ] Coordinate active/background writers and specialized helpers;
  require quiescence for duplication, export/finalization, reset and
  replacement. Do not rely on open-terminal counts alone.
- [ ] Keep project lock across individual session exits, container
  stop/restart and replacement.
- [ ] Define review-only export, finalization, discard, and reset behavior.

### Phase 4.2 — Trusted baseline manifest

- [ ] Capture SHA-256 hashes, paths, types, and relevant file metadata.
- [ ] Store manifest on trusted host, not in the workspace/home volume.
- [ ] Validate consistency of baseline and imported files, including
  changes during import and locking.
- [ ] Classify host-only, workspace-only, identical concurrent, and
  conflicting changes; handle additions, deletions and type changes.
- [ ] Account for lock-induced mode changes and excluded files.

### Phase 4.3 — Reversible filesystem protection

- [ ] Design safe write-permission removal with exact restoration.
- [ ] Persist durable permission/ACL recovery manifest before mutation.
- [ ] Handle symbolic/hard links, external aliases, mount boundaries,
  ACLs, special modes, unsupported ownership and changed path identity.
- [ ] Avoid touching unrelated files and blanket privileged commands.
- [ ] Implement lock/unlock as recoverable operations with safe ordering.
- [ ] Make filesystem protection configurable if appropriate; logical
  lock and baseline checks remain in force.

### Phase 4.4 — Independent recovery

- [ ] Implement `docker-jail-unlock` or equivalent trusted host utility.
- [ ] Restore exact original permissions without requiring Docker.
- [ ] Warn about active or unverified jail state and unexported work.
- [ ] Preserve pending workspace data and baseline metadata.
- [ ] Report incomplete recovery; remove marker only after success.
- [ ] Make recovery idempotent and document manual recovery procedure.

### Phase 4.5 — Export and finalization

- [ ] Export to a safe separate review directory, not over host files.
- [ ] Generate added/modified/deleted file manifest, including relevant
  metadata changes and exclusions.
- [ ] Generate trusted GNU `diff` unified text patches for reviewable
  non-conflicting changes, and report conflicts from baseline checks.
- [ ] Define binary, empty file/directory, symlink and mode handling;
  reject unsupported changes clearly rather than silently dropping them.
- [ ] Revalidate host state before explicit acceptance and application.
- [ ] Implement validated, recoverable incorporation using `patch` and
  controlled file operations where appropriate; dry-run alone is not
  sufficient. Complete at least a safe manual workflow in Phase 4 and
  close remaining automated acceptance gaps by Phase 9.
- [ ] Advance baseline only for reconciled changes; retain pending work
  and conflicts, and reconcile/invalidate workspace after finalization.
- [ ] Unlock on accepted finalization or deliberate discard, not stop or
  review-only export. Require confirmation for destructive operations.
- [ ] Document optional Ediff/other editors without requiring Emacs.

### 7.6. Phase 4 tests and acceptance criteria

- [ ] CWD and explicit project paths (including spaces) work correctly.
- [ ] Host original not exposed as writable mount; ordinary workspace
  edits and deletions do not alter original host contents.
- [ ] Correct ownership and import filtering; hidden files handled;
  external links and unsafe file types do not escape containment.
- [ ] First terminal creates/starts a container; second and later
  terminals reuse it. Simultaneous first launches create only one
  working container, without reinitializing either volume.
- [ ] Sessions have independent shell state, terminal input and working
  directories; workspace/home edits and running processes are shared.
- [ ] A server bound to container loopback in one session is reachable
  from another in `--network none` mode without host port publication;
  external connectivity remains blocked.
- [ ] Exiting the first, another, or the last terminal leaves the
  container and unrelated sessions running. Reopening reuses it.
- [ ] Ctrl-C and command exit status apply to the intended session,
  without terminating unrelated sessions or the container.
- [ ] Explicit stop terminates remaining container processes and warns
  about active work; restart retains both volumes and checkout lock.
- [ ] Stop/restart/remove/replace preserves work and home state.
- [ ] Joining a running container without a network flag inherits and
  reports its verified policy; a conflicting explicit request cannot
  silently change it. Stopped-container startup defaults to offline.
- [ ] Advisory locks allow concurrent sessions but prevent conflicting
  creation/start/stop and exclusive lifecycle operations. Test races
  between session admission and export, reset or replacement.
- [ ] Export/finalization/duplication cannot proceed with active writers;
  include background processes and maintenance helpers in tests.
- [ ] Concurrent Bash history appending works as intended; document
  history visibility and Python history concurrency limitations.
- [ ] Workspace reset does not delete the home volume.
- [ ] Lock marker and recovery records persist across stopped containers
  and reboot simulation; finalization/discard release lock.
- [ ] Exact permission restoration, including originally read-only files,
  executable bits, ACLs and directories; outside files unaffected.
- [ ] Unsupported trees or partially completed operations fail safely;
  independent recovery works while Docker is unavailable.
- [ ] Lock override and host edits are detected via baseline even if
  normal filesystem protection is bypassed.
- [ ] Host-only changes preserved; simultaneous differences flagged;
  new/deleted/binary/empty files and mode changes handled or reported.
- [ ] Review/export does not overwrite originals; explicit acceptance
  cannot escape project paths; revalidation detects review-time races.
- [ ] Partial/repeated exports do not advance incorrect baseline records
  or erase unaccepted changes; recovery preserves data.
- [ ] Copying/moving locked projects has documented, tested behavior.

## 8. Phase 5 — Container hardening and offline isolation verification

**Status:** Planned.
**Depends on:** Phase 4 basic terminal lifecycle.

### Implementation

- [ ] Enforce non-root `agent`, `--cap-drop ALL`, no-new-privileges,
  default Seccomp and supported host security protections.
- [ ] Configure adjustable memory, CPU and process limits plus `--init`.
- [ ] Ensure Docker socket, unrelated host paths, devices and privileged
  namespaces are unavailable.
- [ ] Keep initial offline mode at `--network none`.
- [ ] Assess Codex nested sandbox compatibility without relaxing Docker
  containment (full integration in Phase 8).

### Acceptance criteria

- [ ] Actual container reports nonzero UID, zero effective/permitted/
  bounding capabilities, no-new-privileges and Seccomp filtering.
- [ ] Agent cannot write root-owned system configuration, access original
  host project, host home, daemon socket or another project's volumes.
- [ ] Raw network sockets and ordinary offline connections are blocked.
- [ ] Resource limits work in bounded, dedicated tests.
- [ ] Missing or incompatible security settings yield explicit errors.
- [ ] Record actual environment, checks performed, and limitations in
  `SECURITY.md`, `TESTING.md` and current `DISCUSSION.md`.

**Milestone v0.2:** Verified offline terminal jail with persistent work
and home, project registry, host locking/recovery, and initial export.

## 9. Phase 6 — Restricted host-local services and network profiles

**Status:** Planned.
**Depends on:** Verified offline containment.

### Implementation

- [ ] Investigate internal bridge network plus host firewall controls.
- [ ] Define trusted host-only service registry and network profiles
  (candidate TOML schema in DESIGN.md Section 8.4); separate execution
  program, inference configuration and service authorization.
- [ ] Retain offline default and minimal local/remote shortcuts. Define
  explicit profile selection and optional additive service authorization;
  reject unknown or unauthorized services and conflicting requests.
  Offline remains an empty service set; reject conflicting additions.
- [ ] Validate policy at activation/reauthorization; no image rebuild.
  Apply changes only through trusted host operations; fail closed on
  invalid configuration and provide explicit revocation.
- [ ] Choose restricted host gateway or fixed relays for registered
  services; use Ollama and SearXNG as reference implementations.
  Consider limiting inference management and search API operations.
- [ ] Preserve host loopback listeners where feasible; supply documented
  container-reachable endpoint configuration without host networking.
- [ ] Test actual Docker backend, host INPUT and forwarded traffic,
  IPv4/IPv6, DNS and inter-project reachability.
- [ ] Investigate changing network attachments versus a persistent
  internal network with dynamic host authorization.
- [ ] Preserve both volumes across transitions; prefer keeping all
  running sessions where safe. Retain strongest offline mode if needed.
- [ ] Enforce container-wide network policy; joining sessions cannot
  silently alter it. Authorize conflicting profile transitions on host.
- [ ] Implement fail-closed startup and useful service diagnostics,
  including the active profile and authorized services.

### Acceptance criteria

- [ ] Approved mock inference and search endpoints independently
  reachable only when their corresponding service is authorized; both
  can be enabled in one profile. Search is denied in inference-only
  profiles; offline denies both.
- [ ] A service/profile change can be applied through trusted host
  authorization without an image rebuild. Invalid configuration or
  unknown services cannot grant access; edits alone do not elevate it.
- [ ] Other host services, external IPs, unintended DNS paths, remote
  proxy when not authorized, and other projects are inaccessible.
- [ ] Local gateway cannot be used as a generic relay; unapproved paths,
  ports and operations are blocked within the implemented service scope.
- [ ] Agent cannot reconfigure interfaces/routes or grant itself access.
- [ ] Service/controller failure does not open unrestricted networking.
- [ ] Switching policy preserves work, and revocation is tested for
  established connections. Document any process restart requirement.
- [ ] Optional explicit real Ollama and SearXNG smoke tests succeed or
  their unverified status is recorded. Document actual endpoints.

**Milestone v0.3:** Restricted host-local inference and search, reusable
service profile foundation, and tested containment.

## 10. Phase 7 — Restricted remote APIs and host-side proxy

**Status:** Planned.
**Depends on:** Phase 6 network enforcement foundation.

### Implementation

- [ ] Review existing Guix credential-injection code before reuse.
- [ ] Manage mitmdump lifecycle and host-only credentials/configuration.
- [ ] Extend the service registry and profiles to remote inference and
  tool APIs, independently of host-local service access. Use inference
  and search APIs as reference services (e.g. OpenAI and Tavily).
- [ ] Implement separate authorization, injection and audit
  responsibilities (coordinated addons or equivalent trusted
  implementation).
- [ ] Deny by default at connection and request layers; verify host,
  port, method, path, TLS, redirects, tunnels and relevant streaming.
- [ ] Associate permissions and credentials with the correct project
  and exact service/request; validate service-specific authentication
  and redirects. Document unsupported transports and auth schemes.
- [ ] Set proxy environment variables and placeholder credentials without
  treating these variables as the security enforcement mechanism.
- [ ] Prevent direct network bypass with host firewall/controller.
- [ ] Append sanitized timestamped records to one `mitmdump.log`.

### Acceptance criteria

- [ ] Controlled mock HTTPS service receives synthetic injected key only
  for an approved request; agent cannot obtain real or synthetic key
  through reflection, errors, configuration, logs or image metadata.
- [ ] Unapproved hosts, ports, paths and methods are rejected; arbitrary
  CONNECT/TCP tunnels and invalid upstream TLS are rejected.
- [ ] Direct egress and proxy-variable removal cannot bypass policy.
- [ ] Test combinations: local inference + remote search, remote
  inference + local search, inference without search, search without
  inference, and offline. Unlisted services remain denied.
- [ ] Concurrent projects remain separated; no cross-project or
  cross-service key usage, including on redirects and error responses.
- [ ] Proxy/controller failure and missing firewall policy fail closed.
- [ ] Logs have full timestamps and do not disclose sensitive headers or
  full payloads by default.
- [ ] Real provider smoke tests are opt-in and report billing/credential
  limitations; no actual credentials needed by routine CI.

### Phase 7.1 — Controlled software maintenance

**Status:** Planned; required functionality.
**Depends on:** Host network authorization and two-volume architecture.

- [ ] Define lease-only repository services in the host TOML registry,
  read and validate at authorization time; malformed policy fails
  closed, no image rebuild. Ordinary profiles do not grant maintenance.
- [ ] Evaluate host `docker exec` versus temporary maintenance container
  sharing volumes. Prefer a one-command interface with original shell
  intact; document the actual chosen mechanism and why.
- [ ] Separate maintenance access from other service credentials and
  endpoints. Grant a temporary service lease over the active base
  profile or use a separately scoped helper; revoke only the lease and
  preserve still-authorized base services, never restore revoked access.
- [ ] Implement host-authorized, command-scoped access with maximum lease,
  revocation on success/failure/Ctrl-C/timeout, and crash recovery.
- [ ] Verify revocation terminates or blocks unauthorized existing flows.
- [ ] Address concurrent agent activity and executable/configuration
  state in shared volumes; document any required quiescence/staging.
- [ ] Initially restrict authorization to host operations. Investigate
  container request/host HITL approval only if useful; never mount
  Docker socket or permit arbitrary host commands.
- [ ] Test uv dependency installation and offline cache reuse, permitted
  repositories only, denied direct/unapproved requests, and isolation
  between projects and maintenance/working containers.
- [ ] Verify original working state persists and document whether all
  container processes share temporary authorization.
- [ ] Test lease expiry, controller failure, invalid configuration,
  revoked permissions, and command exit-status/signal handling.

### Phase 7.2 — External tool services and controlled retrieval

**Status:** Planned; mechanisms and initial supported scope open.

**Depends on:** Phase 6–7 service authorization foundation; coordinate
with Phase 7.1 for temporary authorization and revocation.

- [ ] Treat search and document retrieval as distinct permissions.
  Investigate domain allowlists, search-result URL authorization,
  host approval and a controlled host-side/helper retrieval service.
  Prefer evaluating a scoped retrieval service over a general proxy.
- [ ] Select and document the initial supported web/PDF/documentation
  retrieval capabilities; review reusable reader code before reuse.
  Enforce trusted destination policy, DNS/connection and redirect
  validation, SSRF/rebinding protection, bounded resources and safe
  handling of untrusted content. Do not expose host files or secrets.
- [ ] Investigate documentation APIs, custom APIs and MCP transports:
  in-container stdio/loopback, registered host-local HTTP, and approved
  remote HTTP. Separate-container services need explicit authorization.
- [ ] Evaluate downstream privileges, server credentials and operation
  scope. Distinguish endpoint permission from tool permission; use
  scoped servers or protocol-aware restrictions where necessary.
  Do not grant unrestricted host execution or filesystem access.
- [ ] Test search-only access (URLs returned, direct retrieval blocked),
  authorized retrieval, and rejection of private/loopback/link-local
  targets, unsafe redirects, DNS rebinding and oversized responses.
  Use controlled mock services; verify no unauthorized credential use.
- [ ] Test supported MCP/tool-service combinations and transports;
  deny unregistered endpoints, unauthorized outbound connections from
  in-container tools, and disallowed operations within the declared
  tool scope. Verify downstream restrictions for host-side services.
- [ ] Test independent service revocation and project separation;
  verify established flows and controller failure remain fail closed.
- [ ] Document residual disclosure through queries/URLs, prompt
  injection, remote write capabilities, unsupported authentication and
  transport, and the limits of HTTP endpoint authorization. Full MCP
  security-gateway functionality and unrestricted web access are not
  required initial features. Record the chosen scope and any deferred
  functionality explicitly before accepting this phase.

**Milestone v0.4:** Approved remote API and external tool access within
an explicitly documented initial scope, practical controlled maintenance,
host-held credentials and verified enforcement.

## 11. Phase 8 — Python agent and Codex integration

**Status:** Planned.
**Depends on:** Verified execution and networking policies.

### Implementation

- [ ] Add `docker-agent-jail` wrapper using common `docker-jail` code.
- [ ] Add `docker-codex-jail` wrapper using the same common code.
- [ ] Define Python/uv entry command and argument forwarding after `--`.
- [ ] Use the common independent-session lifecycle for Bash, Python
  agents and Codex in the same validated working container. Preserve
  interactive terminal behavior, signals and exit status.
- [ ] Integrate project-specific Codex config/sessions without exposing
  host Codex directory or real credentials.
- [ ] Validate Codex host API-key injection, TLS, model discovery and
  streaming/auxiliary connections with the pinned version.
- [ ] Evaluate running Codex with no internal filesystem sandbox while
  Docker provides containment; test nested sandbox alternatives.
- [ ] Keep Docker security intact; explicitly distinguish Codex approval
  policy from sandbox selection. Document loss of in-container limits.
- [ ] Explore local Codex/Ollama support only as justified; not a required
  release blocker. Evaluate optional in-container maintenance request.

### Acceptance criteria

- [ ] All three convenience entry points use one common implementation
  and select the intended execution program and network policy.
- [ ] Bash, Python agent and Codex sessions can coexist in a single
  working container; exiting one does not stop the others. They share
  both volumes and a single verified network policy; no per-session
  privilege or network expansion is introduced.
- [ ] Python agent executes via uv; local and remote approved inference
  works as applicable; offline dependency failures are clear.
- [ ] Exercise representative agent workflows with independently
  selected inference and search/retrieval or scoped MCP/tool services
  from the implemented Phase 7.2 scope. Verify that unauthorized tools
  fail clearly rather than falling back to unrestricted networking.
- [ ] Codex starts, resumes project-specific sessions and handles
  interactive terminal signals. Actual version is pinned and reported.
- [ ] Actual keys and private CA material remain unavailable to agents.
- [ ] Agents cannot access original host project, other projects, Docker
  socket, or unauthorized network services even when running generated
  commands. Test explicitly rather than assuming agent sandboxing.
- [ ] Configuration/session and workspace persistence works across
  container replacement, with limitations documented.
- [ ] No automatic relaxation of Docker privileges for Codex.

## 12. Phase 9 — Documentation, recovery and release acceptance

**Status:** Planned.
**Depends on:** All required earlier phases.

- [ ] Complete README installation, commands, usage and troubleshooting,
  including multiple sessions, explicit stop and shared network policy.
  Document how to register services, define profiles, configure agent
  endpoints, authorize and revoke access without rebuilding the image.
- [ ] Complete SECURITY.md with actual guarantees, failure modes,
  histories, persistent executable state, credentials, Docker privileges,
  maintenance risks and unsupported configurations. Explain delegated
  tool privileges, search versus retrieval, SSRF defenses, MCP endpoint
  versus operation authorization, and residual data disclosure risks.
- [ ] Complete TESTING.md with reproducible local, Docker, network,
  recovery, and opt-in live-provider tests and expected results.
- [ ] Complete export/finalization workflow, including any deferred
  validated application steps, recoverability, and host divergence.
- [ ] Document relocation, duplication, missing metadata, volume backup
  limitations, disk usage, reset/purge, and independent unlock recovery.
- [ ] Reconcile DESIGN.md and MAP.md with implemented decisions; retain
  unresolved limitations explicitly instead of silently removing them.
- [ ] Execute all applicable static, offline and real Docker tests on
  the supported target. Record environment and exact test outcomes.
- [ ] Perform manual acceptance from clean initialization through
  offline work, maintenance, local/remote inference, authorized external
  tools, profile transitions, export, finalization, duplication, and
  recovery. Live providers remain explicit opt-in.
- [ ] Human reviews and accepts release scope. No unverified capability
  is presented as a tested security guarantee.

**Milestone v1.0:** Integrated Docker Agent Jail with documented,
reviewable implementation and verified supported workflows.

## 13. Testing strategy across phases

| Level | Scope | Execution policy |
| --- | --- | --- |
| 1 | Ruff, formatting, ty, ShellCheck, shfmt, actionlint | Every increment and CI run |
| 2 | Offline regression, mocked commands, filesystem/transaction failures | Every increment and CI run |
| 3 | Real images, containers, volumes, isolation, mock network/proxy | Dedicated Docker integration job/environment |
| 4 | Live Ollama/provider requests, manual acceptance | Explicit opt-in, recorded separately |

The offline suite must not require Docker, network, root or provider
credentials once test dependencies are installed. Real Docker tests use
dedicated temporary projects, uniquely named and labeled resources, and
synthetic credentials. Clean up only resources created by that test.
Never use global `docker system prune -a --volumes` as test cleanup.
Host firewall/security integration should first run in a dedicated Linux
test environment rather than assume hosted CI matches the workstation.

Every phase must test negative cases and interruption/failure paths as
well as expected successful behavior. Particularly important invariants:
no loss of existing project data, no cross-project attachment, no silent
unlock or baseline advancement, no credential disclosure, and no
network authorization fallback to unrestricted access.

## 14. Deferred work and decision tracking

Open decisions are documented in DESIGN.md §14. Resolve them at their
associated phases and record the decision, rationale and evidence in
`DISCUSSION.md`, then update the design and this map.

Do not bring in rootless Docker, custom MAC/Seccomp profiles, read-only
root filesystem, GPUs, Compose, multiple image variants, automated
three-way merges, unrestricted web access, or other deferred features
merely because they are available. Revisit them when an encountered
problem or newly approved requirement justifies the added complexity.

## 15. Current increment and next handoff

**Current:** Phase 2 host initialization and image recipe, with initial
real image validation on the human's host. Correction 02-03 isolates
build-time Codex state; local checks passed (42 tests). The corrected
image and both build/rebuild sequences require Docker retesting.
Project-specific runtime behavior is not implemented.

**Next:** Apply 02-03 on top of 02-01 and 02-02. Review the patch,
run offline checks and both Docker build/rebuild/smoke sequences,
then accept or revise the increment. Commit and advance the shared
baseline only after agreement. Phase 3 starts only after acceptance.
Later architectural questions in DESIGN.md Section 14 remain open.
