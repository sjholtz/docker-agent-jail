# Docker Agent Jail — Architecture and Design

**Baseline:** Phase 0 — revised design, 2026-12-20

**Status:** Phase 0 and Phase 1 accepted; Phase 2 image construction
implemented and smoke-tested on the human's host; correction 02-03
awaits real-Docker retest. Project runtime implementation remains planned.

This document defines the architecture for Docker Agent Jail. It records
agreed requirements, preferred approaches that require validation, and
open design questions. `MAP.md` defines the implementation sequence;
`CONTRIBUTING.md` defines the development and review process.

## 1. Purpose and scope

Docker Agent Jail provides an isolated, reproducible environment for
human–AI pair programming on GNU/Linux. The human should be able to
understand, review, test, and explicitly accept changes before they are
incorporated into the authoritative host project.

The project builds on lessons from `guix-terminal-jail`, but should use
Docker-native mechanisms where they simplify lifecycle management,
storage, networking, and isolation. It should be suitable for other users,
not just the original developer's workstation.

### 1.1. Design principles

- Protect the authoritative host project from agent modifications.
- Keep actual API credentials and policy authority on the trusted host.
- Use one reusable, version-controlled development image.
- Preserve project-specific user configuration, work, and application
  state across sessions and container replacement.
- Support multiple independent execution sessions in one working
  container per project, without coupling container lifetime to any
  individual terminal or agent process.
- Enforce containment outside the AI agent, not merely through prompts
  or agent-specific approval policies.
- Make offline operation the default; authorize other network access
  deliberately and narrowly, by service rather than by inference location.
- Separate execution program, inference selection and tool-service access.
  Keep service definitions and authorization on the trusted host.
- Permit convenient, human-authorized dependency maintenance without
  forcing the user to reconstruct an ongoing development session.
- Prefer simple, inspectable mechanisms and recoverable transactions.
- Keep host-specific state small. Do not expose broad host directories
  merely to preserve histories or application state.
- Avoid requiring Emacs or Magit; they are optional contributor tools.

### 1.2. Initial target and exclusions

The initial target is native Linux Docker Engine on Ubuntu 26.04 LTS,
using an ordinary rootful Docker daemon and a non-root container user.
Python 3.14 is the intended distribution-provided interpreter. The
actual base image, interpreter, and required packages must be verified
when Phase 2 is implemented.

Rootless Docker, Docker Desktop, other host platforms, GPU passthrough,
Compose, custom Seccomp/AppArmor profiles, and a read-only root filesystem
are deferred. Investigate them only when an encountered problem or a
clear requirement warrants doing so. Do not weaken existing containment
merely to accommodate a tool.

Docker shares the host kernel and is not equivalent to a virtual machine.
Access to a rootful Docker daemon is highly privileged. The container
must not receive the Docker socket, daemon credentials, or general host
administration capabilities.

## 2. Architectural overview

```text
Trusted host
  Authoritative project (normally locked during jail development)
  docker-jail and convenience entry points
  Project registry, lock journal, baseline manifest, configuration
  Host network controller / firewall
  Host service registry, profiles and temporary authorization leases
  Restricted local gateway -> Ollama, SearXNG, approved local APIs
  Host mitmdump -> approved remote inference and tool APIs
  Optional controlled web/document retrieval service
  Actual service API credentials and mitmproxy CA private key
                       |
                       | controlled copy, export, network access
                       v
  Replaceable Docker execution container (one per project)
    Independent Bash, Python agent and Codex sessions via docker exec
    Image: Ubuntu, Python, uv, Codex, development tools
    Non-root agent user, reduced privileges, resource limits
    /home/agent  -> project-specific home volume
    /workspace   -> project-specific workspace volume
```

The image defines the software environment. The container provides
execution. The volumes preserve work and user state. The host authorizes
access. The human controls acceptance of modifications.

The host project is not bind-mounted into the working container. It is
copied into the workspace volume using a controlled import operation.
The home volume is also Docker-managed, not a bind mount of the human's
home or configuration directories.

## 3. Image construction and initialization

### 3.1. Reusable development image

Use `ubuntu:26.04` as the initial base image, with Python 3.14 from the
distribution. Use one image for offline, local or remote inference,
external tool services, and maintenance operation. Network authorization
is a runtime policy rather than an image variant.

The initial image should contain Bash, Python and its venv support,
`uv`, `uvx`, Codex, Git, C/C++ build tools, Make, CA certificates, curl,
nano, procps, ripgrep, and tools needed to inspect capabilities and test
isolation. Bubblewrap may be installed for Codex compatibility testing.
The exact package list is in Dockerfile. Install bubblewrap and the
inspection utilities iproute2, iputils-ping, libcap2-bin, util-linux
and acl, and diffutils/patch for future comparison work. Node.js and
npm are unnecessary for the chosen Codex installation; they may be
useful independently.

Pin `uv` and Codex to explicitly selected versions. Prefer copying the
`uv` and `uvx` executables from a versioned official Astral image with a
multi-stage build. Investigate an official standalone Codex release
before using a pinned npm installation. Verify architecture compatibility
and available integrity information. Phase 2 selects uv/uvx 0.13.15
and the official Codex 0.179.0 Linux x86_64 musl standalone package
with its SHA-256 verified before extraction. Preserve the complete Codex package layout; no Node/npm
is needed for the chosen installation. Initially target Linux amd64.

Expose build arguments such as `UBUNTU_VERSION`, `UV_VERSION`, and
`CODEX_VERSION`. Versions remain unchanged until deliberately updated.
Image tags and package repositories may be mutable; a versioned build is
not necessarily bit-for-bit reproducible. Consider digest pinning and
record actual image IDs and resolved tool versions. Phase 2 uses exact
release tags for Ubuntu and uv rather than digest pinning, to allow
explicit version arguments without a separate digest mapping. Distro
packages are not frozen. The Codex release digest is pinned; a changed
Codex version requires a reviewed digest. Build-time version checks
must not initialize Codex's persistent home: use a disposable
CODEX_HOME outside the system temporary directory and remove it in
the same image layer. The initial agent home contains no Codex state.

### 3.2. Host initialization and build script

`initialize.sh` should check Docker availability and permissions, host
prerequisites, and configuration/state directories. Repeated invocation
must preserve existing configuration and credentials. It must not
silently grant Docker access or install privileged host firewall rules.
The initializer creates only private, owned XDG application directories
(mode 0700 for new directories) and checks Linux amd64 daemon access,
host Python 3.14 and OpenSSL. Schemas and credentials creation are
deferred to the phases that use them. The selected Docker context and
host paths are trusted inputs; durable daemon identity is Phase 3.

`build.sh` should assemble a clean, preferably temporary build context
containing only the Dockerfile, intended defaults, and required public
certificate material. Pass supported Docker build arguments through,
clean up generated files safely, and report the resulting image ID.
Do not use a project directory or the whole host home as a build context.
Maintain `.dockerignore` and `.gitignore` as separate safeguards.
Phase 2 stages the explicit allowlist in a private temporary directory,
passes only supported version/tag options as separate arguments, and
reports the loaded image ID. No custom staging directory or unrestricted
Docker argument forwarding is provided.

For remote/proxy support, use only the public mitmproxy CA certificate
(e.g. `mitmproxy-ca-cert.pem`, copied with a `.crt` suffix for the
Ubuntu trust-store installation). Never copy `mitmproxy-ca.pem` or other
private key material, provider credentials, or real host shell histories.
Validate the certificate and install it with the distribution trust-store
mechanism. Require one valid, self-signed public CA in PEM format;
reject keys, bundles, trailing data, non-CA certificates and final
symlinks. Default
to the mitmproxy public CA path; absence is an error unless the human
explicitly requests --without-ca. Both use the same image recipe.

Evaluate the following trust configuration for the pinned clients:

```dockerfile
ENV SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt \
    REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt \
    NODE_EXTRA_CA_CERTS=/etc/ssl/certs/ca-certificates.crt \
    CODEX_CA_CERTIFICATE=/etc/ssl/certs/ca-certificates.crt
```

Phase 2 sets all four variables; the Codex-specific variable is
supported in the pinned release. Actual client TLS behavior must be
tested in the appropriate networking phases; certificate verification
must not be disabled to make a client work. Installing a trusted CA has
security implications and is intentional for approved proxy traffic.

### 3.3. Container user and Bash defaults

Create a non-root `agent` user with a stable UID/GID across image builds.
Phase 2 selects UID/GID 10001, independent of host IDs and avoiding
the common Ubuntu first-user UID/GID 1000. `/home/agent` and the
initial `/workspace` must have appropriate ownership. The image's tools
and system-level defaults must not be writable by the agent.

Use two Bash configuration layers:

- `/etc/docker-agent/bashrc`: image-managed, root-owned system defaults.
- `/home/agent/.bashrc`: initially seeded from the image; persistent,
  human-editable project-specific configuration.

The initial user `.bashrc` sources the system defaults before its local
customizations:

```bash
if [[ -r /etc/docker-agent/bashrc ]]; then
    source /etc/docker-agent/bashrc
fi
```

The initial system configuration is expected to include:

```bash
export EDITOR=nano
export VISUAL=nano
export PATH="$HOME/.local/bin:$PATH"
HISTSIZE=-1
HISTFILESIZE=-1
HISTCONTROL=ignorespace
shopt -s histappend
PROMPT_COMMAND='history -a'
```

The actual Phase 2 root-owned file implements these defaults for
interactive Bash, with an idempotent local PATH addition and
PROMPT_COMMAND array insertion to preserve existing hooks. Human
review remains pending. Test the history behavior in interactive
shells. Leading-space commands are omitted from ordinary Bash history,
but may appear in other logs. History is not a
security audit record and may be changed or deleted by the agent.

Seed `.bash_history` and `.python_history` as empty files, not copies of
host histories. Include useful initial `.profile` and `.gitconfig`
without importing real host identities or secrets. Python 3.14's default
history location is sufficient; do not add Python 3.12 compatibility or
a special `PYTHON_HISTORY` setting without a new requirement.

Named-volume initialization must preserve the user's edits on subsequent
launches. Rebuilding the image can update system defaults outside the
home volume, but should not overwrite an existing user's `.bashrc`.

## 4. Persistent project identity and registry

### 4.1. Project identity

Each initialized host project contains a hidden metadata directory:

```text
my-project/
    .docker-agent-jail/
        project-id
```

Generate the project ID only during explicit initialization or an
approved project duplication. Use cryptographically secure random
bytes, not a path hash:

```bash
project_id="$(openssl rand -hex 32)"
short_id="${project_id:0:16}"
```

The full ID is exactly 64 hexadecimal characters (256 bits). The first
16 hexadecimal characters (64 bits) form the resource-name suffix.
This supersedes the earlier eight-character proposal. The abbreviation
reduces collision probability but does not eliminate the need to check
full IDs.

Use the following naming convention:

```text
docker-agent-jail-<short-id>-home
docker-agent-jail-<short-id>-workspace
docker-agent-jail-<short-id>-container
```

Label every project resource with the full ID and resource role, e.g.
`org.docker-agent-jail.project-id` and `org.docker-agent-jail.role`.
Validate the full ID and expected role before attaching, copying,
removing, or otherwise trusting an existing resource. Refuse mismatches,
including deliberately simulated shortened-ID collisions. Do not adopt
unlabeled resources merely because their names match.

### 4.2. Metadata protection

- Set the ID file to mode `0444` to discourage accidental edits.
- Preserve a valid existing ID on repeated initialization.
- Validate the ID file's type and contents before using it. Reject
  unexpected symbolic links, malformed contents, and unsafe paths.
- Exclude `.docker-agent-jail/` and the launcher-owned `LOCKED` marker
  from workspace import/export and from Git by default. Do not silently
  overwrite an unrelated existing file named `LOCKED`.
- Never treat file mode `0444` as immutability: the host directory owner
  can still replace or remove the file. Detect inconsistencies and
  provide explicit recovery rather than silently creating a new identity.

### 4.3. Host-side registry

Maintain a small machine-managed JSON registry (JSON was preferred over
YAML for its standard-library support). Store the full ID, current
canonical host path, resource names and relevant lifecycle information.
Scope or validate the associated Docker daemon/context so that a volume
on one daemon is not mistaken for a volume on another.

Illustrative schema, not a frozen implementation format:

```json
{
    "schema_version": 1,
    "projects": {
        "<full-project-id>": {
            "path": "/home/user/projects/example",
            "home_volume": "docker-agent-jail-<short-id>-home",
            "workspace_volume": "docker-agent-jail-<short-id>-workspace"
        }
    }
}
```

Use locking (e.g. `flock`) to serialize conflicting launcher operations,
atomic replacement for registry writes, and recoverable transaction
metadata for multi-step operations. Atomic replacement alone does not
guarantee crash durability; consider file and directory synchronization
and test failure points. Do not store secrets in the registry.

### 4.4. Relocation and duplication

Resolve the project path canonically. On a registry path mismatch:

| Situation at registered path | Expected action |
| --- | --- |
| Same project at same path | Continue normally. |
| Old location genuinely absent; safe relocation established | Update registry automatically; no prompt. |
| Old path still has the same ID | Prompt to confirm independent duplication or abort. |
| Old path has a different/missing ID | Investigate; do not silently adopt another project. |
| Old path inaccessible or ambiguous | Fail safely or request clarification. |

Do not confuse an inaccessible or unmounted filesystem with a moved
project. A disconnected mount can also look nonexistent; design
conservative checks and abort when relocation cannot be established
safely. No automatic move should occur when the original directory still
claims the same ID.

An ordinary move preserves the ID, both volumes, container association,
and lock/baseline state. Update the current path; historical paths are
not needed in the main registry. A transaction journal may retain the
old path temporarily, and a diagnostic log may record the relocation.

When a copied directory contains the same ID as the original, prompt the
user to create an independent identity and duplicate the associated
volumes. Default to abort; do not silently share storage. Noninteractive
ambiguous operations must fail with a useful diagnostic. Normal move/copy
operations need no dedicated CLI flags; exceptional recovery may have
an explicit interface.

A project duplication must copy the home volume rather than reinitialize
it. With the two-volume design, the normal intention is also to duplicate
the workspace volume so work is independent. Explain any unexported
workspace changes and the difference between copying the host tree and
copying the active workspace; confirm the intended contents rather than
silently losing or including pending work. The detailed duplication
semantics for a locked or dirty workspace are still open.

Use a trusted temporary helper container, not direct traversal of
Docker's internal storage directories, for volume copies. Require a
quiescent source and preserve expected file types, modes, ownership,
and links. Validate source and destination labels, report storage needs
where practical, handle insufficient space, and ensure the original
project and volumes remain unchanged on failure.

Generate a new ID, create labeled volumes, copy and verify their contents,
replace the copied ID, and register the new project as a recoverable
transaction. Record enough state to resume or roll back safely after
interruption. Never delete the only surviving copy of data as cleanup.

Project IDs may survive relocation to another machine, but Docker volumes
do not move with the project directory. Missing resources, lost IDs,
registry loss, and cross-daemon migration require explicit recovery or
new initialization. Never silently recreate a previously registered
missing volume or overwrite a valid ID.

## 5. Storage and container lifecycle

### 5.1. Two named volumes per project

| Volume role | Container mount | Contents |
| --- | --- | --- |
| Home | `/home/agent` | Bash/Python histories, user configuration, uv cache and tools, Codex state, application caches. |
| Workspace | `/workspace` | Independent project copy, source changes, project virtual environment, build/test outputs. |

Both volumes survive stopping or removing the container, rebuilding the
image, and changing execution programs or network policies. They are
independent across projects. A project move preserves both; duplication
creates independent storage. Persistent histories are intentionally
unlimited, but caches, tools, and environments may consume substantially
more space. Document disk usage inspection and safe cleanup; never use
indiscriminate Docker pruning as an application lifecycle mechanism.

An empty home volume is initialized using the image's default home
contents. Workspace initialization must explicitly import the project and
normalize ownership so the non-root agent can edit it. Investigate a
controlled helper or archive-based import; ordinary `docker cp` does not
automatically guarantee the required ownership. Verify exact semantics
rather than granting privileges to the working container.

### 5.2. Workspace import and exclusions

Copy recursively, including intended hidden files, without following
links out of the project or crossing unapproved filesystem boundaries.
Validate file types, link targets, and ownership. Preserve relevant
permissions for files such as executable scripts. A controlled import
must not expose host credentials or special files.

Initial exclusion candidates include:

```text
.docker-agent-jail/
LOCKED
.env
.env.*
.venv/
__pycache__/
.pytest_cache/
.ruff_cache/
```

The final import/export filtering policy is to be designed and tested.
For example, a harmless `.env.example` may deserve an explicit exception.
Default exclusions are not a guarantee that arbitrary project files lack
secrets; users must review the material they share. Build context
exclusions, Git ignore rules, and workspace filters have different
purposes and must not be conflated.

The `.git/` inclusion policy is open. Options include excluding it,
copying the full repository, creating an independent baseline repository,
or creating a sanitized repository. A full copy can expose history,
remotes, hooks, config, worktree references, and sensitive information.
An independent baseline offers local Git operations without exposing
host repository history, but may omit useful branch context. Decide in
Phase 4; do not make Git a prerequisite for using a non-Git project.

### 5.3. Lifecycle operations

The execution container is replaceable. Removing it is not equivalent
to discarding unaccepted workspace modifications. Avoid automatic
container removal where it would interfere with review, debugging, or
lifecycle management, but disposable helper containers are appropriate.

| Operation | Home | Workspace | Host project lock |
| --- | --- | --- | --- |
| Open or exit an individual session | Preserve | Preserve | Retain |
| Stop or resume | Preserve | Preserve | Retain |
| Remove/replace container | Preserve | Preserve | Retain |
| Rebuild image | Preserve | Preserve | Retain |
| Change network policy | Preserve | Preserve | Retain |
| Move project | Preserve | Preserve | Retain if active |
| Duplicate project | Copy | Independent copy | Explicitly resolve state |
| Export for review only | Preserve | Preserve | Retain |
| Accepted export/finalization | Preserve | Preserve or mark stale | Release when finalized |
| Discard workspace changes | Preserve | Reset/remove as specified | Release |
| Permanently purge | Explicit deletion | Explicit deletion | Restore before cleanup |

Workspace reset, purge, and loss of unaccepted work require confirmation.
A workspace retained after finalization must be reconciled or reimported
before it becomes an active checkout again if the host has changed.
Do not silently reuse stale files. Image updates may also invalidate a
persisted virtual environment or executable; detect or document this.

### 5.4. Multiple independent execution sessions

Use one working container per project, with multiple independent
interactive terminals and, in Phase 8, Python agent and Codex sessions.
Repeated invocations of `docker-terminal-jail` for the same project open
additional shells in the existing running container; no extra flag is
required. Do not create a second ordinary working container or use
`docker attach` to share the original process's terminal. Specialized
maintenance and volume-copy helpers remain separate cases.

Decouple the working container's lifetime from its execution sessions.
Start it detached with `--init` and a long-running non-root process
such as `/usr/bin/sleep infinity`. This is the preferred implementation
candidate, to be verified in Phase 4. The first shell and subsequent
shells alike use host-controlled `docker exec`, for example:

```bash
docker exec -it \
    --user agent:agent \
    --workdir /workspace \
    "$container_name" \
    /bin/bash
```

The example assumes an already validated, running container. Use the
approved runtime user, mounts, capabilities and security configuration;
never use privileged exec or expose Docker control inside the jail.
Provide appropriate stdin/TTY behavior, signal handling and exit-status
propagation for interactive and noninteractive execution.

| Existing working container | Launcher behavior |
| --- | --- |
| Absent | Create, start, then open a session. |
| Stopped | Validate and start, then open a session. |
| Running | Validate and reuse; open an independent session. |
| Wrong identity or incompatible configuration | Refuse reuse; explain resolution. |
| Exclusive lifecycle operation in progress | Refuse or wait safely; do not race the operation. |

Sessions share the workspace, home, container filesystem, process and
network namespaces, localhost, resource limits and network policy.
Each has its own shell state, working directory, environment changes
and terminal job control. A service bound to container loopback can be
used by another session even with `--network none`; no published host
port is needed. Sessions are not security boundaries from one another:
the shared UID permits interference with other processes and files.
Concurrent edits and package operations require user coordination.

Exiting any session, including the first or last one, must not stop the
container, revoke another session's resources, reset the workspace or
unlock the host project. An idle container remains running until
explicitly stopped (candidate `docker-jail --stop`). Before stopping,
report active sessions/processes where detectable and warn that all
remaining container processes will terminate. Do not assume that no
open terminal means no active background process. Stop/restart retains
both volumes and the host project lock, but not running processes.
No automatic container restart after host reboot is required.

### 5.5. Concurrent access and lifecycle operations

Serialize validation, creation/start, session admission, network-policy
changes and exclusive operations as needed. Distinguish short-lived
registry/lifecycle advisory locks from the persistent host checkout
lock (Section 6). An interactive session must not hold an exclusive
advisory lock for its entire lifetime and thereby block another shell.
Use a race-safe admission protocol: an operation requiring quiescence
must prevent new sessions from starting until it completes, not merely
check that no sessions are present. Exact synchronization and active
process detection are implementation choices for Phase 4.

Require a consistent, quiescent workspace for duplication, export,
finalization, reset, container replacement and higher-assurance
maintenance. Stop or otherwise prevent writes from all relevant
sessions, background processes and helpers as appropriate; closing a
shell is insufficient. Do not silently terminate ongoing work or allow
new writers to race a consistent export. Specialized maintenance
helpers need explicit shared-volume concurrency rules.

Multiple shells share persistent histories. Test Bash history appending
and document visibility/ordering across shells and any Python history
concurrency limitations. A terminal multiplexer such as `tmux` is an
optional convenience, not a dependency or substitute for independent
execution sessions.

## 6. Host project locking and recovery

### 6.1. Lock ownership and lifecycle

A logical project lock is an agreed requirement. A safe, reversible
filesystem write-permission lock is also agreed, with its implementation
subject to testing. Its purpose is to discourage accidental host changes,
not to create a security boundary against the host owner or root.

The lock belongs to the workspace development lifecycle, not the life of
a Bash process. After a consistent initial checkout, lock the original
host project before allowing agent development. Keep it locked across
container stops, restarts, maintenance, and image replacement. Unlock
when the user finalizes accepted exports or discards pending changes.
Exporting merely a review copy does not finalize work. A partial export
must not implicitly release protection for pending changes.

Explicit recovery unlocking is possible, with a warning about divergence
and unexported work. Filesystem permission protection may be configurable
for users who deliberately allow simultaneous host editing; the logical
lock and baseline validation still apply.

### 6.2. Human-readable marker

Create a launcher-owned file named `LOCKED` in the host project. It
should state why the project is locked, identify the project, give a
lock timestamp, and explain how to inspect, finalize/export, discard,
and recover/unlock it. Explain that merely stopping the container does
not unlock a persistent working copy. Include commands matching the
actual implemented interface, not obsolete examples.

The marker and private recovery metadata must never be copied into the
workspace. The marker is explanatory; its presence alone is not proof
that all permissions were changed successfully.

### 6.3. Reversible permissions

Do not implement locking as a blind `chmod -R a-w` followed by
`chmod -R u+w`. That would destroy pre-existing permission distinctions.

Before making changes, persist a complete trusted recovery manifest of
original file/directory modes and, where applicable, ACLs and identity
information sufficient to restore the correct objects. Record original
read-only files, executable bits, group/other write permissions, and
root directory state. Preserve ACL semantics, including default ACLs.
Store the recovery manifest outside agent-accessible volumes, and make
it durable before the first permission modification.

Implementation must account for:

- Symbolic links, hard links (including external aliases), mount
  boundaries, unsupported file types, and unsafe path replacement.
- Existing ACLs, ownership, unreadable entries, and permissions that
  cannot be changed without elevated access. Do not use blanket sudo
  as a workaround; fail safely on unsupported trees.
- Directories needed for marker creation/removal, metadata updates,
  import, export, and restoration. Restore in a safe order.
- Processes holding existing writable descriptors or accessing files
  through another path; a host owner can also override permissions.
- Renames, new/deleted/replaced files, and partially completed lock or
  unlock operations. Do not apply old permissions blindly to a new
  object occupying the same path.
- Consistent capture of the baseline and import while host applications
  could still write. Use serialization, pre/post validation, and report
  changes detected during the operation.

Use advisory locks to serialize cooperating launcher operations. They
are not a replacement for filesystem protection. Separate registry
updates and container lifecycle/session-admission operations from the
persistent checkout lock. Do not hold an exclusive advisory lock for
the lifetime of an interactive session; coordinate exclusive operations
and active writers as described in Section 5.5. Read-only host bind
mounts are deferred because of host privileges and mount complexity.

### 6.4. Independent recovery utility

Provide a small host-side `docker-jail-unlock` utility (a Bash entry point
with a trusted helper if needed). It must be usable after an unexpected
reboot or when Docker is unavailable. It must not depend on a running
container or execute agent-controlled startup scripts.

Locate and validate the project and its recovery manifest; check for
active launcher operations where possible; warn if Docker state cannot
be verified; restore original permissions safely; report unresolved
entries; remove the marker only after successful restoration; record
recovery; and make repeated invocation safe. Preserve the baseline and
pending-work records. A recovery unlock must not discard workspace data.
Document manual recovery if the utility cannot complete restoration.

## 7. Export, review, and baseline validation

### 7.1. Purpose

Export transfers approved changes made in `/workspace` back to the
original host project, including additions, modifications, and deletions.
A review-only export first extracts files to a separate, safe location.
Never silently overwrite the original project or automatically apply an
agent-generated patch. Human approval is the acceptance boundary.

### 7.2. Trusted baseline

Even with filesystem locking, retain a host-managed SHA-256 baseline
manifest. The host owner may override locking or modify the project
between sessions. The agent must not be able to change this manifest.

Record imported file paths, types, hashes of regular-file contents,
symlink targets where supported, and relevant permissions. Capture the
baseline before altering original modes, and account for lock-induced
mode differences during comparison. Record additions and deletions via
path presence; include the agreed exclusion policy and identity.

For each path, distinguish the baseline (B), current host (H), and
workspace (W). Compare content, presence, type, and relevant metadata.

| Condition | Expected action |
| --- | --- |
| H = B and W = B | No change. |
| H = B and W differs | Offer workspace change for review. |
| W = B and H differs | Preserve host change. |
| H = W and both differ | Already aligned; validate before advancing baseline. |
| H and W differ from B and each other | Report conflict; no automatic overwrite. |

A manifest detects divergence but cannot reconstruct original contents.
Full baseline snapshots or Git baseline commits and automatic three-way
merges are deferred unless needed. GNU `diff3` is a possible later tool.

Example: initial `timeout = 30` and `retries = 3`; host changes timeout
to 60, workspace changes retries to 5. A direct host-to-workspace diff
would reverse the host timeout change. The baseline detects that both
copies changed and prevents an unintended overwrite. A later three-way
merge could reconcile the two modifications.

### 7.3. Review and application

Use GNU `diff` and `patch` as the initial editor-independent textual
review mechanism. For validated staging directories, illustrative
commands are:

```bash
diff -ruN --no-dereference baseline/ modified/ > changes.patch
patch --dry-run --forward -p1 < /path/to/changes.patch
```

These are examples, not a complete secure application procedure. `diff`
exit status 1 means differences; it is not necessarily an error.
`patch --dry-run` is not a containment or conflict-detection guarantee.
If only hashes are retained, use the validated unchanged host files as
baseline content for non-conflicting changes; report conflicts instead
of reconstructing unavailable originals.

Generate diffs on the trusted host from validated extracted files.
Report added/modified/deleted paths, excluded files, conflicts, and
metadata-only changes. Text patches do not reliably represent binary
files, empty files/directories, symlink changes, or executable modes.
Use a separate validated change manifest and explicit handling; do not
silently omit such changes. Git-compatible patches may be explored for
richer metadata and binary support. Emacs/Ediff remains optional.

Before actual application, validate destination paths and file types,
reject traversal and link escapes, recheck the host against the reviewed
state, and require explicit human approval. Stage the approved result
safely, handle locked permissions through the trusted launcher, preserve
backups or journal information as needed, and make interrupted operations
recoverable. No arbitrary host command from the agent may be executed.

After successful acceptance, advance baseline records only for changes
that have actually been reconciled. Do not mark a host-only change as a
shared baseline while the workspace still differs; that could cause a
later export to undo it. Preserve pending conflicts and unaccepted work,
and reconcile or invalidate the workspace on finalization. Unlock only
when finalized or when pending work is deliberately discarded, unless
the human explicitly invokes recovery. Test repeated and partial exports.

## 8. Runtime security and networking

### 8.1. Containment policy

Initial runtime settings to evaluate and test:

```bash
--pull=never \
--network none \
--cap-drop ALL \
--security-opt no-new-privileges=true \
--memory 4g \
--cpus 2 \
--pids-limit 256 \
--init
```

The resource values are illustrative configurable defaults. Retain
Docker's default Seccomp and host MAC protections where available;
verify the actual security state. Do not grant `--privileged`, host
PID/network namespaces, arbitrary devices, `SYS_ADMIN`, unconfined
Seccomp, or the Docker daemon socket to the agent. Test non-root identity,
zero capabilities, no-new-privileges, raw socket restrictions, host
filesystem isolation, inter-project isolation, and resource limits.

Use an existing locally built image rather than implicitly pulling an
image at launch. Image construction is a separate trusted operation.

### 8.2. Service-based network policies

Separate three concerns: the execution program (terminal, Python agent,
Codex), the inference configuration (none, local or remote), and the
network services authorized for that program's project. Choosing an
inference provider does not automatically authorize web tools, and
selecting a network profile does not itself configure the agent's model.

| Service category | Examples |
| --- | --- |
| Local inference | Host Ollama or other configured inference API |
| Remote inference | OpenAI, Anthropic or other configured provider |
| Search | Host SearXNG, remote Tavily or Brave Search API |
| Retrieval | Public web pages, PDFs and documentation |
| Tool APIs | Documentation search, scoped MCP, custom APIs |
| Maintenance | Approved package repositories under a temporary lease |

Keep `--offline`, `--local` and `--remote` as convenient candidate
shortcuts, not mutually exclusive classes of all permitted traffic.
Offline means no external services; local and remote are minimal
inference profiles with only explicitly configured providers. Users may
define other profiles, such as local inference with remote search or
remote inference with host-local search. A profile is an explicit set
of registered services, not permission to access a class of arbitrary
destinations. Reserve offline as an empty service set; reject any
request that combines explicit offline operation with external services.
Maintenance is a temporary authorization, not an implicit
part of an inference or research profile. See Sections 8.4 and 10.

Begin with `--network none` for the offline terminal jail. A container
with no network cannot ordinarily contact host Ollama, SearXNG or
mitmdump. Investigate internal bridge networks plus host firewall
restrictions in the networking phases. Internal Docker networks alone
are not sufficient host-service allowlists. Block direct egress,
unintended DNS and IPv6 paths, unrelated host services, other projects,
and arbitrary tunnels. Host firewall implementation must account for
the actual Docker backend and host INPUT/forwarding paths. Do not assume
that one Docker firewall chain handles all traffic.

Network policy applies to the entire working container, not to an
individual execution session. Offline is the default for a newly
started environment. A session joining an already running container
without an explicit network option inherits its verified active policy;
report that policy. An explicit conflicting profile or service request
must not silently change permissions for existing sessions: report the
mismatch and require an authorized host-side transition. Before starting
a stopped container, establish the requested policy (offline if omitted)
or refuse startup if it cannot be enforced. Do not silently restore a
previously elevated policy or fall back to broader access.

### 8.3. Dynamic policy transitions (preferred investigation)

Avoid restarting the working container simply to change network access.
Docker network attachment changes and a persistent internal network with
host-enforced dynamic authorization are candidates; neither is selected
as a proven implementation. The latter may enable simple policy changes
but adds a trusted host controller and firewall dependency. Do not call
it equivalent to `--network none` without evidence.

Preserve workspace and home state across every transition. Test actual
support for connecting/disconnecting a running container, including
containers started with the `none` network, instead of assuming it works.
If replacement is required, the two volumes preserve filesystem state
but not running shell sessions or processes.

Policy changes must be authorized on the host. Container-controlled
proxy variables are routing hints, not an enforcement mechanism. Revocation
must handle existing TCP connections, streaming requests, tunnels, DNS,
and controller/proxy failures. Fail closed if policy cannot be verified.
Do not expose broad connectivity as a fallback.

### 8.4. Host service registry and profiles

Maintain service definitions and profiles in a trusted host-only TOML
configuration, initially `network-policy.toml`. Keep actual credentials
in the separate host-only credentials file. Users should be able to
register services and edit profiles without rebuilding the image.
Prefer applying them without restarting the working container, subject
to the verified transition mechanism in Section 8.3. The controller must validate and
apply an authorized policy before granting access; editing a file alone
must not silently expand an active policy. Prefer reading and validating
configuration on activation or explicit reauthorization. Existing
policy snapshots require explicit replacement or revocation; malformed
configuration must fail closed for a requested authorization.

The following schema is illustrative, not a frozen interface. Exact
host, port, scheme, path, method, protocol, credential binding and
project identity semantics must be defined and tested before use.
Omitted restrictions in an example are not permission to allow all
requests. The credential value names a host-side secret, not the secret
itself.

```toml
[services.ollama]
type = "local"
category = "inference"
upstream = "http://127.0.0.1:11434"

[services.searxng]
type = "local"
category = "search"
upstream = "http://127.0.0.1:8080"
methods = ["GET", "POST"]
paths = ["/search"]

[services.openai]
type = "remote"
category = "inference"
host = "api.openai.com"
port = 443
credential = "OPENAI_API_KEY"

[services.tavily]
type = "remote"
category = "search"
host = "api.tavily.com"
port = 443
methods = ["POST"]
paths = ["/search", "/extract"]
credential = "TAVILY_API_KEY"

[profiles.offline]
services = []

[profiles.local]
services = ["ollama"]

[profiles.remote]
services = ["openai"]

[profiles.local_research]
services = ["ollama", "tavily"]

[profiles.remote_research]
services = ["openai", "searxng"]
```

Endpoint values are examples; validate actual services and client
requirements. Reject unknown services, malformed profiles, unauthorized
project associations and unapproved destinations. A profile name or
container-supplied identifier is not proof of authority. Service
selection and permission changes must be controlled by the host, with
no ability for a container to register arbitrary upstreams or approve
its own request. Keep policy enforcement independent of environment
variables and agent configuration.

### 8.5. Restricted host-local services

Investigate a general-purpose local service gateway or fixed relays for
explicitly registered host services. Use Ollama and SearXNG as reference
services. Keep their original listeners on host loopback where feasible;
container `localhost` is not host `localhost`. Expose only approved
service endpoints on a restricted gateway reachable by the authorized
project, rather than granting host networking or exposing every host
port. The relay must not become an arbitrary host or internet proxy.

Consider limiting inference management/download operations and SearXNG
access to its search API. Account for outbound activity initiated by the
host services themselves: the container firewall cannot constrain their
behavior. Verify permitted endpoints and reject other paths/operations
where appropriate. Test controlled mock services before real inference
or search. Exact gateway implementation, network names, addresses,
service discovery and rules remain open. An agent may receive a service
URL (e.g. `SEARXNG_URL=http://jail-gateway:18080`); this is a proposed
routing convention, not a security boundary or a host localhost alias.

## 9. Remote APIs, mitmproxy and external tool services

### 9.1. Remote service authorization and credential handling

Use host-side mitmdump API-key injection, drawing on the Guix project's
approach after reviewing its code. Keep real keys in a host-only
configuration/credentials file. Generalize authorization and injection
to registered remote tool APIs as well as inference providers (e.g.
Tavily and documentation services). Use placeholder keys in containers if
SDKs require a nonempty value. Never copy real keys into images, Docker
configuration or build arguments, container environments, project volumes,
logs, or command history. Do not expose the CA private key.

Credential injection and authorization are separate responsibilities.
Proposed host-side modules/addons:

```text
scripts/
    proxy.py
    addons/
        network_policy.py
        inject_keys.py
        audit_log.py
```

Mitmdump may load multiple addons. Coordinate them explicitly so that no
credential is injected before authorization. Verify behavior at both
connection/CONNECT and HTTP request stages; reject unapproved hosts,
ports, methods, paths, and arbitrary TCP tunnels. Validate upstream TLS.
Account for redirects, streaming/WebSockets, and error responses. The
proxy must not reflect injected credentials to the container or logs.
Bind credentials to the exact authorized service and request context;
never reuse them for unrelated destinations or redirects. Different
services may need different authentication schemes or adapters. Do not
assume arbitrary OAuth, certificate-pinned clients or MCP transports
will work with TLS interception; fail closed and document unsupported
clients rather than bypassing authorization.

Proxy policy should use deny-by-default destination authorization; the
host firewall must prevent bypass. Use per-project policy association
that cannot be forged by an untrusted container. Prevent credentials or
permissions crossing project boundaries. Exact proxy lifecycle and
project-identification mechanism are open implementation decisions.

Use one append-mode host `mitmdump.log` with full timestamps and sanitized
activity, plus a separate launcher log as needed. Do not log authorization
headers, provider keys, or full sensitive payloads by default. Logs
observe only their respective activities, not every agent action.
Authorized APIs can still be misused to incur costs or disclose project
data; API-key isolation does not eliminate these risks.

### 9.2. Search and controlled document retrieval

Search and retrieval are distinct capabilities. SearXNG can return
search results with URLs without granting the container permission to
fetch those URLs. The same distinction applies to remote search APIs;
an extraction endpoint may itself retrieve documents as a delegated
capability. A Python agent with a page/PDF reader needs explicit
retrieval authorization in addition to search where appropriate.

Investigate domain allowlists, search-result URL authorization,
individual host approval and a controlled document retrieval service.
Prefer evaluating a narrowly scoped retrieval service over a general
internet proxy. It may reuse reviewed page/PDF reader code, but must
apply its own trusted policy. An existing agent tool is not by itself
a host-enforced security boundary. A retrieval service can be an
isolated helper or a host-side component; do not give it broad access
to host files or secrets merely because it runs outside the jail.

Requirements for any public URL retrieval mechanism:

- Permit only approved HTTP/HTTPS requests, ports and destinations;
  avoid arbitrary methods, credentials, tunnels and protocol upgrades.
- Reject private, loopback, link-local, reserved and host-only addresses
  (including IPv6 and cloud metadata). Validate DNS answers, the actual
  connection destination and every redirect; prevent SSRF, DNS rebinding
  and indirect access to other services.
- Bound request duration, redirects, download/decompression sizes,
  concurrency and rates. Treat documents as untrusted; do not execute
  retrieved scripts or active content. Isolate parsing as appropriate.
- Do not forward host credentials to arbitrary sites; sanitize logs and
  avoid leaking secrets in errors, URLs or returned metadata.

Search queries, URL paths and query strings can disclose data even when
requests are read-only. Returned documents can contain prompt injection.
An authorized retrieval service is a wider capability than an endpoint
allowlist and not equivalent to offline isolation. Full unrestricted web
access remains deferred. The initial retrieval scope, service protocol
and implementation choice are Phase 7.2 decisions.

### 9.3. MCP and other tool services

MCP (Model Context Protocol) can use local `stdio` or network transports
such as Streamable HTTP. A server started inside the working container
via `stdio` or loopback remains under the existing jail policy; any
outbound calls it makes still require authorization. Host-local HTTP
servers require a registered local service; remote HTTP servers require
an approved remote service. A separate container requires an explicitly
authorized connection, not general inter-container access.

An allowed server endpoint does not imply that all of its tools are
safe. Tools sharing an HTTP endpoint and method may have entirely
different effects, including remote writes, host-file access or command
execution. Host or remote MCP servers execute outside the working
container's restrictions. Scope their credentials, permissions and
available operations independently; do not expose unrestricted host
command execution, host filesystem access or a generic network relay.
Document the capabilities and downstream access of each approved server.

Initially investigate explicitly scoped servers and supported transports.
If finer-grained tool authorization is required, evaluate protocol-aware
MCP authorization or separately restricted server configurations. An
HTTP method/path allowlist alone is not a read-only MCP guarantee.
Remote authentication, sessions and streaming need validation with the
actual clients. Full MCP security-gateway functionality is not an initial
requirement. Apply the same capability analysis to other tool APIs.

## 10. Controlled software maintenance

Maintenance is a required capability, not an optional future convenience.
It must allow the human to populate uv caches and install project
packages without unnecessarily exiting and restarting a work session.

### 10.1. Candidate workflows

A host-authorized one-command interface is preferred initially:

```bash
docker-jail-maintenance uv add requests
```

This proposed command identifies the current project, grants narrowly
scoped repository access, executes the command, revokes permission on
completion/failure/interruption, and returns the command's exit status.
Maintenance authorization is a temporary service lease over the verified
base profile, or a separately scoped helper policy; it does not replace
the base profile or grant other services implicitly. Restore only the
still-authorized base policy, never a concurrently revoked permission.
The name and exact interface will be finalized during Phase 7.1.

Evaluate these mechanisms:

1. Manual host policy switch, install in existing shell, restore policy.
2. Host command using `docker exec` in the running working container,
   temporarily granting that container maintenance access.
3. Temporary maintenance container sharing the two project volumes;
   working container keeps its original network policy and shell.
4. Container-originated maintenance request with host-side approval,
   eventually fronting mechanism 2 or 3 if justified.

Mechanisms 2 and 3 are the preferred first candidates. The separate
maintenance container benefits from the two-volume design and could
preserve a working container's `--network none` isolation. It must not
blindly execute agent-modified startup files, build scripts, configuration,
or executable state; shared writable volumes are not a full trust
boundary. Quiesce relevant agent activity and design concurrency rules.
A higher-assurance workflow may require staged inputs and controlled
transfer of results, not concurrent unrestricted access to shared state.

With in-place authorization, all processes in that container may gain
access, not only the human's `uv` command. Both human and AI use the same
container UID. Ending the visible agent session does not prove it left
no background processes. Document this limitation and do not advertise
command-scoped lifetime as process-specific network enforcement.

### 10.2. Host approval and leases

If a container-side `docker-jail-maintenance` request is supported, it
may request permission but must not grant it. Approval must occur in a
trusted host-side interface. A narrowly scoped request endpoint or Unix
socket is a candidate; never expose the Docker socket or accept
arbitrary privileged commands. Validate requests, restrict operations,
and prevent spoofed approvals and uncontrolled request flooding.

Prefer command-scoped authorization with a maximum host-enforced lease
as a failsafe. Revoke the lease on command completion, error, Ctrl-C,
or timeout, preserving only still-authorized base services. Handle
launcher/controller crashes and existing
connections. A fixed time window is an optional workflow but creates
unnecessary access after an installation finishes. No lease may depend
solely on a container-side timer.

### 10.3. Host-side policy configuration

The maintenance allowlist is part of the host-only service policy (see
Section 8.4); editing it requires neither an image rebuild nor container
restart. Prefer reading and validating it at each authorization, using
a consistent in-memory policy for the lease. Provide explicit revocation of existing authorizations.
Malformed configuration must fail closed.

Illustrative extension of the service registry (lease-only entries):

```toml
[services.python_packages]
type = "remote"
category = "maintenance"
hosts = ["pypi.org", "files.pythonhosted.org"]
methods = ["GET", "HEAD"]
port = 443

[services.node_packages]
type = "remote"
category = "maintenance"
hosts = ["registry.npmjs.org"]
methods = ["GET", "HEAD"]
port = 443
```

The final schema must distinguish lease-only services from ordinary
profile permissions. Git access is not enabled by default.

Validate the actual endpoints needed by selected tools; approve additional
repositories explicitly. General web/Git access is not implicit. Restrict
methods, ports and paths where feasible, and never inject LLM API keys
into repository requests. Even GET-only repository access may disclose
data or download malicious packages; package builds can execute code.
Use mock servers and synthetic credentials for routine tests.

## 11. uv and Codex integration

### 11.1. uv

Install `uv` and `uvx` during Phase 2. Initial image environment defaults:

```dockerfile
ENV UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy
```

The first avoids automatic interpreter downloads; the second avoids
cross-filesystem linking issues between home cache and workspace venv.
The defaults can be explicitly revisited for projects needing a different
Python interpreter. They are configuration defaults, not security
controls; actual network access is enforced externally.

Use the distribution Python 3.14 initially. The uv cache, managed Python
installations (if later permitted), user tool installations, and user
configuration normally live under `/home/agent`. Project `.venv` lives
under `/workspace`; both persist across container replacement. A new
workspace should not import an arbitrary host virtual environment.

Support offline execution and synchronization where the required packages
and metadata are available (e.g. `uv sync --locked --offline`). Missing
cached dependencies should fail clearly. Populate caches through approved
maintenance access rather than implicitly allowing package downloads in
LLM modes. Test persistence, isolation, and pinned software versions.

### 11.2. Codex

Install the pinned Codex CLI inside the image during Phase 2. Do not bind
mount the host installation, global npm tree, or host `~/.codex`.
Project-specific Codex configuration and sessions persist in the home
volume, including `$HOME/.codex/`. A resumed conversation does not
restore discarded workspace files.

Docker is intended to provide primary containment. Investigate running
Codex without its own filesystem sandbox once Docker containment is
verified. Also test supported nested sandbox modes and approval policies.
Disabling Codex's internal sandbox removes protection within the allowed
container environment and must not be confused with user approval policy.
Do not loosen Docker privileges to make nested sandboxing work. Select
actual flags only after reviewing the pinned Codex version and testing.

Use host mitmdump API-key injection for the initial remote authentication
approach. Do not assume ChatGPT subscription login tokens or real API
keys stored inside the container satisfy the credential-isolation goal.
Test model discovery, authentication, streaming, WebSockets, certificate
trust and auxiliary requests. API-key billing is separate from ordinary
ChatGPT subscription use. Local Codex/Ollama integration is exploratory
and model-dependent, not a release blocker unless later agreed.

## 12. Launcher architecture and host configuration

Use one common implementation named `docker-jail`, with three required
convenience entry points:

```text
docker-terminal-jail  -> docker-jail --terminal ...
docker-agent-jail     -> docker-jail --agent ...
docker-codex-jail     -> docker-jail --codex ...
```

Implement the terminal jail first, then agent execution, following the
Guix project's progression. Thin Bash wrappers using `exec` are preferred
initially for clarity. Keep shared project, volume, security, networking,
and lifecycle operations in the common implementation. The shell/Python
module split is a design choice to review during implementation.

Project directory defaults to CWD; accept an explicit directory. Offline
is the default for a newly started environment; joining an existing
running container follows the network-policy rules in Section 8.2.
Separate execution program from container lifetime, inference selection
and service authorization. A network profile authorizes access; model
selection and tool configuration remain explicit client settings.
The convenience entry points open independent execution sessions in the
same validated working container (Sections 5.4 and 5.5). Forward agent
arguments deliberately (e.g. after `--`) and preserve terminal behavior,
signals, and exit status. Do not use `eval` or unsafe shell interpolation
for untrusted arguments.

Candidate management interface (names are not yet frozen):

| Operation | Candidate interface |
| --- | --- |
| Initialize project | `docker-jail --init` |
| Inspect configuration/resources | `--status`, `--paths` |
| Select execution program | `--terminal`, `--agent`, `--codex` |
| Select network policy | `--offline`, `--local`, `--remote`, `--profile NAME` (candidate) |
| Add a registered service | `--allow-service NAME` (candidate; host-authorized) |
| Resume working environment | `--resume` |
| Stop all execution sessions and container processes | `--stop` |
| Review/export changes | `--export` (review destination as needed) |
| Accept and complete checkout | `--finalize` |
| Remove execution container | `--remove-container` |
| Discard working changes | `--reset-workspace` or explicit discard |
| Permanently remove resources | `--purge` |
| Recovery | `docker-jail-unlock` and exceptional recovery interface |
| Maintenance | `docker-jail-maintenance` or common launcher operation |
| Diagnostics | `--debug`, `--help` |

Normal moves and copies are handled by registry detection, not additional
required CLI options. Define exact semantics before implementation;
particularly distinguish review-only export, acceptance, discard, purge,
and stop. Exiting an execution session is not the same as stopping the
container. `--status` should report container state and active network
policy/profile and authorized services (including active leases), plus
session/process information where detectable. `--paths` should be
useful before launch where possible.

Use XDG host directories for small trusted configuration/state, with
standard defaults when variables are unset:

```text
${XDG_CONFIG_HOME:-$HOME/.config}/docker-agent-jail/
    config.toml
    network-policy.toml
    credentials.env
${XDG_STATE_HOME:-$HOME/.local/state}/docker-agent-jail/
    projects.json
    projects.lock
    transactions/       (recovery journals)
    baselines/          (trusted per-project manifests)
    locks/              (permission restoration records)
    docker-jail.log
    mitmdump.log
```

Names and schema are proposed. Protect host secrets and recovery state
with appropriate ownership and permissions. Do not mount these trees
into the working container. Keep host data limited to configuration,
registry, validation/recovery state, and logs; histories and working
files live in Docker-managed volumes.

## 13. Security guarantees, limitations, and documentation

Document the following explicitly in `SECURITY.md`, `README.md`, and
`TESTING.md` as appropriate:

- Host project isolation relies on a controlled copy, not a shared bind
  mount. The host lock is an accidental-edit safeguard; the baseline
  detects divergence even if the lock is overridden.
- Human and agent share a container UID. Persistent shell startup files,
  user tools, Git config, Codex state and histories can be modified by
  either. History is not tamper-proof; leading spaces are not a complete
  secrecy mechanism. Unlimited history and caches consume disk space.
- Persistent state crosses execution and network profiles and can contain
  executable code. Changing modes does not create a clean environment.
- Sessions in one container share privileges, processes, files and
  network policy; they are not mutually isolated. Exiting a session
  does not stop the container or necessarily end background activity.
  Explain explicit stop, shared resource limits and quiescent export.
- API credentials remain host-side, but authorized APIs, search queries,
  retrieval URLs and repositories can disclose data or consume resources.
  Proxy logs have limited scope. No provider access is inherently
  cost-free. Retrieved content can contain prompt injection.
- Network profiles authorize services, not an agent's intentions. A
  host-side or remote tool can act outside Docker restrictions; scope
  its privileges and downstream access. MCP endpoint authorization
  does not imply read-only tools. Document each supported capability,
  any unsupported transport/authentication, and how access is revoked.
- Rootful Docker is privileged on the host; shared-kernel containment has
  limits. Container and host security updates matter.
- Recovery must work without Docker where possible. Project ID files,
  registry records, lock journals, and volumes must not be deleted
  casually. Host migration requires separate volume transfer.
- Explicitly document destructive operations, safe targeted cleanup,
  network profile transitions, service registration, software maintenance,
  and image updates.
- Distinguish expected design properties from verified behavior. Report
  failed or skipped checks and known gaps; do not claim security solely
  from a successful happy-path run.

## 14. Open decisions and deferred work

The following are intentionally not settled implementation details:

| Topic | Work still required |
| --- | --- |
| Image | Initial real builds and smoke checks passed; retest clean Codex home and both build configurations after correction 02-03. |
| Registry | Select schema, daemon/context identity, safe relocation checks and transaction durability. |
| Duplication | Resolve copied lock/baseline and pending workspace changes; test consistent volume copies. |
| Import/export | Define filters, Git policy, ownership normalization, safe staging, metadata changes and repeated export semantics. |
| Locking | Choose robust mode/ACL restoration, unsupported-tree handling, recovery interface and configuration. |
| Execution sessions | Verify detached keeper/init, session admission, signal handling, process detection and safe exclusive lifecycle operations. |
| Networking | Validate dynamic transitions versus `none`, firewall backend, project isolation, service registry/profile schema, local gateway and fail-closed revocation. |
| Remote APIs | Define per-service authorization, credential binding, transport support and proxy integration. |
| External tools | Select controlled retrieval mechanism, SSRF defenses, scoped MCP/tool services and any protocol-aware controls in Phase 7.2. |
| Maintenance | Select in-place versus temporary-container execution, safe shared-state handling and optional request/approval service. |
| Codex | Standalone package selected in Phase 2; actual sandbox/approval flags, proxy authentication and optional local inference remain open. |
| CLI | Freeze command names, argument precedence, exit codes, and destructive-operation behavior. |

Deferred features include full three-way merge automation, automated
project synchronization, unattended patch application, custom sandbox
profiles, rootless/desktop portability, multiple image variants, GPU
access, Compose, dedicated volume backup/restore tools, and unrestricted
web access. Revisit only to solve a concrete problem or an explicitly
approved requirement. Recoverable transactions and documentation of
volume backup/migration limitations are not deferred.

## 15. Reference material for implementation

Consult the current documentation for the pinned versions before
implementing behavior dependent on Docker, uv, Codex or mitmproxy:

- Docker Engine: https://docs.docker.com/engine/
- Docker storage: https://docs.docker.com/engine/storage/volumes/
- Docker exec: https://docs.docker.com/reference/cli/docker/container/exec/
- Docker networking: https://docs.docker.com/engine/network/
- uv Docker integration: https://docs.astral.sh/uv/guides/integration/docker/
- Codex CLI and releases: https://github.com/openai/codex
- Mitmproxy addons: https://docs.mitmproxy.org/stable/addons/overview/
- GNU Diffutils: https://www.gnu.org/software/diffutils/manual/

These are implementation references, not evidence that this design has
already been tested. No Docker image, launcher, or network policy has
been implemented or validated as part of Phase 0.
