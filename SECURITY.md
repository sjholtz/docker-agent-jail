# Security status

## Phase 2: image construction, no runtime containment

Docker Agent Jail can prepare a reusable development image, but does
not yet manage running project containers or enforce a security boundary
against an AI agent. The accepted design in DESIGN.md specifies
the intended boundary, not a verified guarantee. No project-specific
container management, credential injection, network enforcement,
filesystem lock, trusted
baseline manifest, project registry or recovery utility exists yet.

Run the development commands only in a trusted source checkout. They
execute repository code and ordinary developer tools with the host
user's privileges. The repository checker is not an untrusted-tree
scanner, a secret scanner or a filesystem isolation mechanism. Avoid
running code from an agent-modified checkout on the host until reviewed.

## Development safeguards

- Git ignores common local credentials, certificate/key files, generated
  build context, histories, caches and jail metadata. Git ignore rules
  are not secret detection or protection for files already tracked.
- .dockerignore is a deny-by-default allowlist for the separately
  staged build context. Workspace import/export filters remain
  undecided.
- The native tool installer downloads named versions, verifies SHA-256
  digests before extraction, and does not require sudo. Release hashes
  checked against publisher metadata verify the expected bytes, but
  do not independently authenticate a compromised publisher.
- uv resolves explicitly pinned Python development packages with hashes
  recorded in uv.lock. Workflow actions use full commit SHAs and
  read-only repository permissions; checkout does not persist its
  credentials. The runner and Python patch release may change over time.
- Offline checks do not perform downloads. This is a development
  convention, not a kernel-enforced network deny policy.
- Whitespace checks skip symlinks, nested repositories and files marked
  -text. They are intended for a stable, trusted working tree and do
  not defend against concurrent path replacement, arbitrary Git config,
  or adversarial filesystem operations.

## Image construction safeguards and trust

- initialize.sh creates only private host application directories and
  does not read or write pre-existing credentials/configuration.
  It refuses final symlinks, non-owned or group/other accessible
  directories rather than silently repairing permissions. Existing
  XDG parent directories and checkout paths must be trusted and stable;
  this is not a defense against hostile concurrent path replacement,
  ACLs on existing ancestors, or a malicious Docker daemon/context.
- build.sh explicitly stages a small source-file allowlist into a
  private temporary directory, not the checkout, project or home.
  It accepts only one bounded, canonical public PEM CA certificate,
  checks the CA basic constraint, verifies validity and signature with
  OpenSSL, and rejects final symlinks and non-regular inputs. It never
  stages the CA key, host histories, credentials or configuration.
  These checks do not establish who controls the CA or guarantee that
  it is your intended mitmproxy CA; verify its provenance yourself.
- Installing a CA changes TLS trust, not network authorization.
  An absent CA is not silently ignored. --without-ca retains standard
  Ubuntu trust. No credential injection or MITM policy is configured.
  TLS client support is not integration-tested yet.
- Construction runs trusted Docker build instructions with network
  access. Review the checkout and trust your Docker daemon, client
  configuration (including proxy settings), registries, package
  repositories and release publishers. Docker access is privileged.
  Do not place secrets in Docker build/proxy configuration. Exact
  release tags may move and apt packages may update; the Codex
  archive digest detects changes to those specific package bytes.
- The recipe creates agent UID/GID 10001 and root-owned tools/defaults.
  Initial real smoke tests verified identity, ownership, permissions and
  tool startup; the corrected image requires a retest. Non-root USER is
  not by itself isolation.
  The agent can edit its user files and histories. Neither history nor
  leading-space exclusion is a secure audit or secret-handling mechanism.
- Build-time Codex version checks use a private disposable CODEX_HOME
  and remove it before the Docker layer is committed. The smoke test
  rejects unintended Codex home state before the first invocation.
  Users' runtime Codex state must not be deleted to repair an image.
- Build temporaries are scoped and cleaned up on normal exits and
  handled failures. Uncatchable termination may leave a temporary
  directory; inspect before deleting it. Docker layers/cache and old
  images are not automatically removed. Never prune unrelated resources.

## Future verification

DESIGN.md Sections 5–14 and MAP.md specify the required testing of
container/host isolation, persistence, shared-session risks, trusted
credential and authorization state, firewall restrictions, maintenance,
export and independent recovery. None has been implemented or tested
in Phase 2. Real Docker, firewall and live-provider tests must be
explicitly separated from ordinary offline CI. Do not grant privileges
or expose host credentials to make a future test pass.

No real credentials, private CA material, histories, generated contexts
or host project contents belong in this repository or its delivery ZIP.
