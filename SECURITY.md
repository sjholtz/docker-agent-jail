# Security status

## Phase 1: no runtime containment

Docker Agent Jail does not yet run containers or enforce any security
boundary against an AI agent. The accepted design in DESIGN.md specifies
the intended boundary, not a verified guarantee. No Docker image,
credentials injection, network enforcement, filesystem lock, trusted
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
- The deny-all .dockerignore is a temporary development safeguard.
  Phase 2 must supply an explicitly staged build context and its
  separate policy. Workspace import/export filters remain undecided.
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

## Future verification

DESIGN.md Sections 5–14 and MAP.md specify the required testing of
container/host isolation, persistence, shared-session risks, trusted
credential and authorization state, firewall restrictions, maintenance,
export and independent recovery. None has been implemented or tested
in Phase 1. Real Docker, firewall and live-provider tests must be
explicitly separated from ordinary offline CI. Do not grant privileges
or expose host credentials to make a future test pass.

No real credentials, private CA material, histories, generated contexts
or host project contents belong in this repository or its delivery ZIP.
