# Development Discussion — Phase 2, patches 01–03

## 1. Objectives and baseline

This increment implements host initialization and reusable image
construction as specified by DESIGN.md Section 3 and MAP.md Section 5.
The human accepted Phase 1 without changes, established a local
shared-baseline tag and pushed the repository to GitHub.

Baseline verification (2026-12-21):

- Repository: https://github.com/sjholtz/docker-agent-jail/
- Commit: c4f2c883eabef2ddfab67cbf4574d4004f46ec93
- Tree: 0d6f38734196ee81b323075a08fb96ac5dedb787
- Retrieved main and compared the contents of all 22 tracked files to
  the accepted Phase 1 delivery, including the CI correction. The
  contents were identical. The user's local tag need not be pushed.
- Patch 02-01 was generated from this tree, not from the original ZIP or
  an approximation of the cumulative patches.

Patch 02-02 (2026-12-22) follows the human's review of the initial
walkthrough. It is documentation-only and is applied after 02-01.
For this correction, the delivered Phase 1 ZIP, patches 01-01 and
01-02, and patch 02-01 were reconstructed in order. The Phase 1
tree ID matched the recorded GitHub tree exactly; 02-01 applied
without conflicts. Its resulting tree ID is
10fcc2609e52bd6c5c178385f030cf904779fe90, the expected pre-02-02 tree.
No new implementation or test code was introduced in 02-02.

Patch 02-03 (2026-12-22) addresses an issue revealed by the human's
actual image tests. The starting tree was reconstructed by cloning
the recorded Phase 1 commit and applying the saved 02-01 and 02-02
patches in order. Both applied cleanly; the reconstructed tree ID
is cd31df7de913dccc38ec90382c9cf53ecdf8afcc. The human's reported
test checkout includes both patches. No other changes were supplied.

Phase 3 and later remain explicitly out of scope. In particular,
initialize.sh is host initialization, not the future per-project
initialization command. There is no project ID, registry, volume
creation, project import, launcher, locking, network profile or
maintenance implementation. The image alone is not an agent jail.

## 2. Delivered files and decision summary

| File | Purpose |
| --- | --- |
| initialize.sh | Host prerequisite and XDG initialization entry point |
| build.sh | Image build entry point |
| scripts/image_setup.py | Typed host implementation, no dependencies beyond the standard library and host prerequisites |
| Dockerfile | Ubuntu development image, software, CA trust, stable user |
| .dockerignore | Explicit build-context allowlist |
| defaults/system/bashrc | Root-managed interactive Bash settings |
| defaults/home/.bashrc | User-owned seed startup file |
| defaults/home/.profile | Seed login-shell configuration |
| defaults/home/.gitconfig | Seed Git settings without identity |
| tests/test_image_setup.py | Offline host-script and Bash regressions |
| tests/integration/smoke-image.sh | Opt-in real-image smoke test |
| tests/integration/README.md | Integration-test boundary and invocation |
| DESIGN.md, MAP.md | Record Phase 2 decisions and outstanding work |
| README.md, SECURITY.md, TESTING.md | Usage, limitations, manual acceptance |
| DISCUSSION.md, COMMIT.md | Review walkthrough and proposed Phase 2 commit |
| CONTRIBUTING.md | Require top-down walkthroughs (02-02) |

Unchanged from Phase 1: .gitignore, .gitattributes, developer tool
pins, uv.lock, check driver, existing tests and CI workflow. The new
tests and shell sources are picked up by the existing checker.
Patch 02-02 changes only CONTRIBUTING.md, DISCUSSION.md, MAP.md and
COMMIT.md; the implementation and acceptance criteria were unchanged
in that patch. Patch 02-03 changes the Dockerfile's final version
check, adds four offline tests and strengthens the existing real
smoke test. It updates this discussion, map, design, README,
security/testing documentation, integration README and commit
message. It does not change the host scripts, versions, package
installation, user identity, CA policy, Bash settings or CI workflow.

Principal choices for human review:

- Initially support Linux amd64, consistent with Phase 1 tooling.
- Use host Bash wrappers and a typed Python 3.14 standard-library
  implementation for path, certificate, and subprocess operations.
- Create only XDG application directories, not provisional schemas.
- Default to an explicit local image tag docker-agent-jail:dev.
- Use the selected Docker context; no arbitrary Docker flags accepted.
- Use Ubuntu 26.04, distro Python 3.14, uv/uvx 0.13.15 and Codex 0.179.0.
- Use the full official standalone Codex package, verified by SHA-256.
- Choose stable agent UID/GID 10001, independent of host account IDs.
- Require a valid public CA by default; --without-ca is explicit.
- Generate empty histories at image build time; no history fixtures.

## 3. Issues

- Build-time Codex helper state causes EXDEV at runtime:
  [DISCUSSION.md:696](DISCUSSION.md).
- Scripted Bash lacks a controlling terminal:
  [DISCUSSION.md:947](DISCUSSION.md).
- Attestation changes exported image index without changing config:
  [DISCUSSION.md:610](DISCUSSION.md).
- Walkthrough lacked a top-down conceptual map of the implementation:
  [DISCUSSION.md:115](DISCUSSION.md).
- Real Docker build and container checks unavailable:
  [DISCUSSION.md:1000](DISCUSSION.md).
- Codex standalone package has companion resources:
  [DISCUSSION.md:218](DISCUSSION.md).
- Versioned tags are mutable, unlike the Codex artifact hash:
  [DISCUSSION.md:205](DISCUSSION.md).
- Public CA files require more than an OpenSSL parse:
  [DISCUSSION.md:256](DISCUSSION.md).
- Build result digest versus local image ID:
  [DISCUSSION.md:601](DISCUSSION.md).

## 4. Architectural overview, decisions and alternatives

### 4.1 Phase 2's place in the larger system

**Issue: review order.** The initial walkthrough explained definitions
in source order without first describing their larger responsibilities.
The human requested the system picture, then each module's role and
relationships, then the functional decomposition, before individual
implementation details. This is now required by CONTRIBUTING.md
Section 2.2. Sections 4.1 and 5 below establish that picture before
examining the code. The underlying implementation has not changed.

DESIGN.md Section 2 separates trusted host operations, the reusable
image, replaceable execution containers and persistent project state.
Phase 2 provides two foundations for that architecture:

- Trusted host application directories, in which subsequent phases
  can keep their configuration and state separate from the agent's
  filesystem. The initializer does not yet populate either directory.
- A reusable Docker image with the software, user identity, and seed
  configuration that later phases will use to create working
  containers. Building an image does not start a working jail.

The human performs these operations on the trusted host. The paths
created by initialization are not a source for the image build.
The two operations are independent; building does not require prior
initialization. Both must first establish that their host and selected
Docker daemon meet the initial platform requirements.

```text
Trusted host (human-operated checkout)
  initialize.sh -> image_setup.py initialize
                   |-- check host and Docker access
                   `-- prepare private XDG config/state directories

  build.sh ------> image_setup.py build
                   |-- validate versions and check host
                   |-- stage Dockerfile, .dockerignore, defaults/
                   |   + optional validated public CA
                   `-- docker build -> inspect loaded image ID
                              |
                              v
                     Reusable Docker image
                       Ubuntu, tools, CA trust, agent account
                       /etc/docker-agent/bashrc (system defaults)
                       /home/agent (user seeds)
                       /workspace (initial directory)

Future phases: image -> working container + project-specific volumes
               trusted XDG state -> registry, configuration, etc.
```

The entry points are intentionally thin; Python handles the shared
host workflow, while Dockerfile describes image contents. Keeping
these roles separate means that changing image software does not
require rewriting filesystem setup or the trust boundary, and
changing the host lifecycle later does not require baking per-project
data into the image. The build context is the explicit handoff between
host Python and Docker. The defaults are inputs to the image, not
configuration read from the human's home. Phase 3 will establish the
project identity and durable volume arrangement; no Phase 3 task is
performed by the current code.

The trust boundary matters: the host script can legitimately access
the checkout and the human's selected public certificate. Docker
should receive only the approved input files. At runtime, the agent
will start with the image's non-root account and separate seed files,
not inherit the host user or host credentials. Actual enforcement
of runtime isolation and controlled network access is deferred.

### 4.2 Image availability and version pinning

The official Ubuntu 26.04 image is available. The amd64 platform
matches the initial host tooling. Ubuntu's python3 package for this
release is Python 3.14, so install distribution Python and venv rather
than adding a separate Python installer or another apt repository.
References consulted:

- https://hub.docker.com/_/ubuntu
- https://packages.ubuntu.com/resolute/python3
- https://packages.ubuntu.com/resolute/python3-venv
- https://docs.astral.sh/uv/guides/integration/docker/
- https://github.com/astral-sh/uv/releases/tag/0.13.15

Registry metadata for the actual release tags was retrieved. Observed
digest values (2026-12-21; not claims about subsequent resolutions):

| Reference | Digest type | SHA-256 (without prefix) |
| --- | --- | --- |
| ubuntu:26.04 | Index | a8417def3fc37c2d8cf513fe69ef871d415a45a27847779fae461c5047710edd |
| ubuntu:26.04 | amd64 manifest | 59ece4bf6b7ecc5850550e13c2703fd252715fa4b0108bddb402651f68274c4c |
| ghcr.io/astral-sh/uv:0.13.15 | Index | 9e1afff0fa28872489c48436636abdb8b81f1a7cb4ad2052e73cb28b834f0027 |
| ghcr.io/astral-sh/uv:0.13.15 | amd64 manifest | ab9d52c317b0d865ba3b5a267641157938b68aa057ac775dc952d40bd3ecd9d5 |

**Issue: version pins versus content pins.** Use exact release tags for
Ubuntu and uv instead of latest; allow explicit version arguments as
requested by DESIGN.md. Tags may move, and apt repositories change.
The builder uses --pull to resolve the requested base images rather
than silently assuming old local copies are current. A digest pin
would give greater control of the base layers, but a tag plus digest
mapping would also need updating on each deliberate base upgrade; apt
would still be mutable. Record the observed digests for review rather
than imply that the image is fully reproducible. The Codex archive,
by contrast, is directly hashed and its bytes must match the pin.

### 4.3 Standalone Codex

**Issue: standalone package layout.** The official release API returned
rust-v0.179.0, published December 17, 2026. The full amd64 Linux musl
package is named codex-package-x86_64-unknown-linux-musl.tar.gz; its
published SHA-256 is:

```text
415bdd1152999b6d54c36986fb8f0b6fcf0ed6dfd1fdeab6f3137273cf1eb3cf
```

Source: https://github.com/openai/codex/releases/tag/rust-v0.179.0
and https://api.github.com/repos/openai/codex/releases/tags/rust-v0.179.0.

Downloaded the archive to a scratch directory outside the checkout,
verified the digest and inspected its layout. It contains bin/codex,
bin/codex-code-mode-host, bin/codex-exec-server, codex-package.json,
codex-path/rg, codex-resources/bwrap and voice libraries. Extracted this
package outside the repo and invoked codex --version using a symlink
to its bin/codex; it reported codex-cli 0.179.0. This was a host-side
version check, not a Docker test or an inference call.

Prefer the complete package to a bare CLI executable because the
latter may be missing companion resources. Preserve the release's
layout in /opt/codex, and provide an absolute symlink in /usr/local/bin.
This avoids Node/npm and npm install scripts solely to install Codex.
The bundled resources and distro bubblewrap are both present for
future compatibility testing; choosing actual sandbox/approval flags
and proving sandbox behavior are intentionally deferred to Phase 8.

### 4.4 Public CA and certificate-free image

The mitmproxy public certificate path normally ends in
mitmproxy-ca-cert.pem; mitmproxy-ca.pem includes sensitive key
material. A file extension cannot establish what a file contains.
The default build expects the former path; a missing certificate is
an error unless --without-ca is explicitly supplied. This allows one
image recipe and two build configurations without silently producing
a different trust environment than the caller requested.

**Issue: validating public CA material.** OpenSSL can successfully
parse the first certificate from input that contains an appended
private key or extra objects. Merely running openssl x509 -noout is
not sufficient. The host code accepts exactly one PEM block, decodes
it strictly, compares the DER bytes to OpenSSL's re-encoding,
requires CA:TRUE, then verifies the CA using its own trust anchor.
Only reconstructed public certificate bytes go into the context.
The source may not be a symlink or a special file. Structural
validation cannot prove certificate provenance, nor rule out
deliberate sensitive data encoded in a certificate extension.
The human must select a trusted public CA.

The image installs the certificate in Ubuntu's CA directory and runs
update-ca-certificates. Standard public trust remains in both variants.
Set SSL_CERT_FILE, REQUESTS_CA_BUNDLE, NODE_EXTRA_CA_CERTS and
CODEX_CA_CERTIFICATE to the combined bundle. Codex's custom CA support
is documented in upstream source:
https://github.com/openai/codex/blob/rust-v0.179.0/codex-rs/http-client/src/custom_ca.rs

This config is not a certificate pin for specific remote destinations.
Actual proxy interception, client TLS behavior, credential injection,
and authorization belong to later network phases. The certificate
is installed after apt and Codex downloads; a host that requires a
special CA to fetch the build dependencies must configure trusted
build access separately. Do not disable verification.

## 5. Implementation walkthrough

### 5.1 Entry points: what the human executes

[initialize.sh:1–5](initialize.sh) and [build.sh:1–5](build.sh) are
independent host commands. Their purpose is a simple, stable command
interface to one implementation, rather than two separate programs
with duplicated prerequisite and error-handling code. They run
before any agent container exists, under the human's host account.

```bash
./initialize.sh
./build.sh --without-ca
./build.sh --help
```

The initializer has no required or optional application arguments;
it uses the host environment for XDG paths. The builder has no
required positional arguments, but needs a valid public CA unless
the certificate-free mode is selected. Its options are described
in Section 5.2 below. Both have argparse's normal help support.
They use the host's Python 3.14, or the Python 3.14 executable on
PATH in an activated uv environment. Neither installs host software
nor invokes uv sync. Building requires a usable Docker build
environment and network access to the external software sources.

Both wrappers enable strict Bash error handling, resolve the script's
own checkout directory rather than the current working directory,
and exec host python3 with the appropriate subcommand and the
original argument vector. This is why a user need not be in the
checkout when calling either script by its path. The quoted "$@"
preserves distinct argument values (including paths with spaces);
exec replaces the wrapper process, so Python's exit status reaches
the caller directly. Neither wrapper accepts arbitrary Docker flags.

### 5.2 scripts/image_setup.py: shared host application

[scripts/image_setup.py:293–331](scripts/image_setup.py) is the
Python application's entry point. This is a Python script executed
by both wrappers, not a library required inside the image. Its
functions are also importable without running the CLI because of the
__main__ guard. Currently, the offline test module
imports its constants to check expected build inputs
([tests/test_image_setup.py:13–19](tests/test_image_setup.py)); no
other production module imports it.

The Python script has two distinct jobs: initialize trusted host
directories, or stage inputs and construct the reusable image.
The wrapper scripts pass the subcommands to main(), which parses
arguments and dispatches to initialize() or build(). Both workflows
share prerequisite checks and error handling. Keeping the
implementation in Python makes filesystem/byte validation, argument
lists, subprocess results and cleanup explicit and testable without
embedding the logic in a complex shell script.

The script can also be run directly using its .py filename:

```bash
uv run python scripts/image_setup.py initialize
uv run python scripts/image_setup.py build --without-ca
```

These examples assume a suitable uv development environment and
execution from the repository root. The wrappers themselves do not
require uv.

The build CLI accepts the following named arguments. main() defines
these at [scripts/image_setup.py:300–311](scripts/image_setup.py).

| Option | Purpose and default |
| --- | --- |
| --tag | Local image tag (docker-agent-jail:dev) |
| --ubuntu-version | Ubuntu release (26.04) |
| --uv-version | uv/uvx release (0.13.15) |
| --codex-version | Codex release (0.179.0) |
| --codex-sha256 | Reviewed archive digest; mandatory for a changed Codex release |
| --ca-cert | Explicit path to the public CA; default is ~/.mitmproxy/mitmproxy-ca-cert.pem |
| --without-ca | Build without the extra CA; mutually exclusive with --ca-cert |

A supplied relative certificate path is resolved relative to the
caller's current directory, unlike the checkout-relative recipe
files. The default digest is selected by validate_versions(), not
by argparse. Options select build inputs, not runtime policies.

The functional decomposition, in call order, is:

```text
main()
  initialize()
    check_host()
    xdg_path()           (twice: configuration and state)
    private_directory()  (once for each resulting path)

  build(args)
    validate_versions(args)
    check_host()         (same prerequisite routine)
    choose CA and create temporary staging
    stage_context()
      read_regular()     (each allowlisted source file)
      stage_certificate()   (only if a CA is selected)
        read_regular()      (bounded certificate read)
        openssl()           (DER, constraints, signature/validity)
    invoke docker build; read result digest
    docker image inspect; report local ID
    clean staging on exit
```

The helpers called by each branch are discussed below in that
sequence; the source defines them before their callers. A
SetupError, an OS error or a failed checked subprocess is converted
to a human-readable failure at the CLI boundary. No helper creates
a container, grants privileges or configures an agent network.

#### 5.2.1 Shared configuration and command dispatch

[scripts/image_setup.py:17–35](scripts/image_setup.py) defines the
checkout root, application directory, defaults, exact context paths,
CA destination and 128 KiB input bound. The duplicate version defaults
in Dockerfile are tested for agreement.

[scripts/image_setup.py:38–39](scripts/image_setup.py) defines
SetupError, the expected-failure exception used by the application
helpers. The exception carries the reason for refusing an operation;
the CLI, not the individual utilities, chooses the process exit
status.

[scripts/image_setup.py:293–331](scripts/image_setup.py) defines
the CLI and mutually exclusive certificate options. The umask 077
at line 315 restricts newly created files and directories in this
process without chmodding existing paths. main() dispatches at
lines 317–320. Known validation, OS and subprocess errors return
nonzero with a diagnostic; Ctrl-C returns 130 after context
unwinding. sys.exit(main()) (331) conveys the status to the shell.
Forced termination may leave a temporary directory or Docker build
cache, not invoke unsafe global cleanup.

#### 5.2.2 Host initialization: initialize() and its utilities

[scripts/image_setup.py:100–108](scripts/image_setup.py) has the task
of establishing trusted, private application directories on the host
for later configuration and state. Configuration may contain
credentials in later phases; state will support the host-managed
lifecycle. Keeping these directories separate from the agent's
home and workspace is part of the design. The only outputs here
are the prepared directories and their printed paths.

main() calls initialize() at
[scripts/image_setup.py:317–318](scripts/image_setup.py) in response
to the initialize subcommand. initialize() delegates three distinct
responsibilities rather than doing all the work itself:

- check_host() ([scripts/image_setup.py:42–66](scripts/image_setup.py))
  ensures the prerequisites are suitable before creating directories
  (call at [scripts/image_setup.py:102](scripts/image_setup.py)).
  build() uses it too at
  [scripts/image_setup.py:238](scripts/image_setup.py), since building
  needs the same host and daemon assumptions.
- xdg_path() ([scripts/image_setup.py:69–75](scripts/image_setup.py))
  determines both application paths from environment variables or
  fallbacks (calls at
  [scripts/image_setup.py:104–105](scripts/image_setup.py)).
  It computes paths only; it does not create them.
- private_directory()
  ([scripts/image_setup.py:78–97](scripts/image_setup.py)) makes or
  validates each computed path (call at
  [scripts/image_setup.py:107](scripts/image_setup.py)), without rewriting
  credentials, configuration or existing permissions.

The detailed implementation follows:

[scripts/image_setup.py:42–66](scripts/image_setup.py) checks Linux
x86_64 and Python's exact major/minor version (3.14), and checks
Docker and OpenSSL executable availability on PATH with shutil.which.
It does not check their exact version numbers; the documented
OpenSSL 3 and modern Docker/Buildx prerequisites still apply.
Docker info proves the selected daemon responds and has Linux amd64
architecture. Failure is explicit; no sudo, group changes or fallback.
A responding daemon is not necessarily a local or intended daemon;
its durable association with projects is deliberately a Phase 3 task.

[scripts/image_setup.py:69–75](scripts/image_setup.py) handles
XDG_CONFIG_HOME or $HOME/.config, and XDG_STATE_HOME or
$HOME/.local/state, using the fallback when the variable is unset
or empty. It requires an absolute base path and appends APP_DIR
(line 18). Reject relative values instead of creating unexpected
paths in the caller's CWD.

[scripts/image_setup.py:78–97](scripts/image_setup.py) creates the
parent/tree as needed, then checks the leaf with lstat, rejecting
symlinks, non-directories, other owners and inappropriate permissions.
New application directories have mode 0700; existing directories
are inspected rather than chmodded. The owner must have rwx and
others no access. The parent's mkdir
uses parents=True and exist_ok=True to create missing ancestors
without changing existing ones. The leaf's mkdir catches only
FileExistsError, then lstat examines the leaf itself rather than
following its final symlink. The stat.S_ISDIR, st_uid and bitmask
checks ensure the leaf is a directory owned by the effective user
with all owner permission bits and no group/other permission bits.
They do not audit ACLs or every ancestor for trustworthiness.

[scripts/image_setup.py:100–108](scripts/image_setup.py) reports
the two application paths. It does not enumerate credential files,
write a placeholder config, touch files, or perform migration. A
failure preparing the second path may leave a newly created empty
first directory; a repeated safe invocation completes setup.

#### 5.2.3 Image construction: build() and its utilities

[scripts/image_setup.py:235–290](scripts/image_setup.py) is the
workflow orchestrator for the second subcommand. main() calls it
with the parsed argparse namespace at
[scripts/image_setup.py:319–320](scripts/image_setup.py). Its task
is not to install software directly on the host; it delivers clean,
validated inputs to Docker, asks Docker to execute the Dockerfile,
reports the image identity, and removes the generated staging files.

The main problem is to construct the image without making the
host repository, home, credentials or authoritative project a
general-purpose Docker build context. We therefore validate before
invoking Docker, construct a narrow context, and separate the
temporary image-ID record from the context itself. An optional
certificate passes through a specialized validation pipeline; all
other inputs come from the explicit approved source list.

Follow the work in call order:

1. validate_versions()
   ([scripts/image_setup.py:212–232](scripts/image_setup.py))
   resolves the required Codex archive digest and rejects malformed
   or inconsistent version arguments. Shared check_host() follows
   ([scripts/image_setup.py:237–238](scripts/image_setup.py)).
2. build() ([scripts/image_setup.py:239–253](scripts/image_setup.py))
   selects the certificate mode and creates a private temporary
   staging area, then hands its context path and optional certificate
   path to stage_context() at line 253.
3. stage_context()
   ([scripts/image_setup.py:198–209](scripts/image_setup.py))
   copies the allowlisted recipe and defaults using read_regular()
   at [scripts/image_setup.py:204](scripts/image_setup.py), and
   calls stage_certificate() only when a CA is selected at
   [scripts/image_setup.py:208–209](scripts/image_setup.py).
4. stage_certificate()
   ([scripts/image_setup.py:136–195](scripts/image_setup.py))
   uses read_regular() at
   [scripts/image_setup.py:139](scripts/image_setup.py) for a bounded
   source read, then openssl() for DER/constraint checks
   ([scripts/image_setup.py:165–177](scripts/image_setup.py)) and
   signature/validity verification
   ([scripts/image_setup.py:185–195](scripts/image_setup.py)).
   These utilities do not start Docker; the staged result is
   canonical public PEM.
5. build() ([scripts/image_setup.py:254–290](scripts/image_setup.py))
   hands the prepared context and version arguments to Docker,
   then validates its reported identifiers. The temporary directory
   is cleaned up on scope exit.

The detailed implementation below follows that flow, with the
certificate helpers described at their point of use.

[scripts/image_setup.py:212–232](scripts/image_setup.py) restricts
supported versions to release numbers; if Codex differs from the
default, require an explicitly supplied 64-digit lowercase SHA-256.
The default cannot be overridden with an inconsistent digest.
Use official metadata and verify downloaded bytes before upgrading,
rather than copying an untrusted hash.

[scripts/image_setup.py:235–253](scripts/image_setup.py) selects the
certificate or certificate-free mode and makes a fresh private staging
directory, including the image-ID output outside the context.

[scripts/image_setup.py:198–209](scripts/image_setup.py) explicitly
copies only the Dockerfile, .dockerignore and four approved defaults.
It creates certificates/.keep so one unconditional Dockerfile COPY
works in both variants. The source checkout, project, HOME and XDG
trees are not recursively copied. [.dockerignore:1–15](.dockerignore)
is a second deny-first filter; negations include each parent needed
by the allowlist. Never conflate this with project import filters.
Direct docker build against the source tree is not the supported
interface; the wrapper prepares the certificate directory.

[scripts/image_setup.py:111–121](scripts/image_setup.py) opens a file
with O_NOFOLLOW and O_NONBLOCK, then checks fstat for a regular file.
The final symlink cannot be substituted between a separate existence
check and the actual open, and a FIFO cannot hang the reader. The
directory ancestors must still be stable and trusted. The byte-size
check prevents accepting an arbitrarily large CA file.

[scripts/image_setup.py:124–133](scripts/image_setup.py) runs OpenSSL
as an argument vector and captures output, with a diagnostic naming
the failed operation without dumping certificate/key input. At
[scripts/image_setup.py:136–177](scripts/image_setup.py), the strict
PEM shape, base64, DER and CA checks described above are performed.
[scripts/image_setup.py:179–195](scripts/image_setup.py) constructs
canonical PEM, verifies the CA's validity and self-signature without
ambient CA paths/stores, and raises on failed verification. This
occurs entirely before docker build. A file containing private key
markers or additional input is rejected, not cleaned up and reused.

[scripts/image_setup.py:254–268](scripts/image_setup.py) constructs
the Docker CLI arguments as separate strings, no eval or shell.
The host script assembles these Docker arguments:

- --pull asks Docker to resolve the base image tags for the build.
- --load (modern BuildKit/Buildx) loads the result into the local
  image store rather than leaving it only in the builder's cache.
- --platform=linux/amd64 restricts the image target architecture.
- --tag names the result; --iidfile asks the builder to write its
  result identifier to the separate staging file.
- --build-arg transfers the four validated version/digest values
  to Dockerfile's ARG declarations, not to a runtime shell command.
- The final argument is the new context path, never the checkout
  or the caller's CWD.

The user can specify known
version fields and a local tag, not arbitrary mount, secret or
network arguments. Building the image is a trusted networked host
operation, distinct from future offline project execution.

**Issue: image digest identity.** BuildKit's result digest may be a
manifest digest rather than the local image configuration ID.
[scripts/image_setup.py:269–290](scripts/image_setup.py) checks the
iidfile and inspects the loaded tag to report both identifiers. The
actual local loaded tag ID is the second value. The operation assumes
no concurrent trusted user retags the same name between build and
inspect. No image or volume is automatically removed; only the
unique temporary directory is cleaned on context exit.

**Issue: image index changes on a cached rebuild.** The human's
02-02 test transcript (lines 208–215 and 275–282) shows the same
platform manifest and image config digest for both synthetic-CA
builds, but different attestation manifests and exported image
index digests. On that Docker version, inspect's Id is the index
digest; it matched the reported build result. This is not a build
failure or proof that software changed. Record the index, platform
manifest and configuration digest distinctly when needed. Do not
require identical IDs on repeat builds or rely on tag identity
alone. Durable daemon/image identity and project reconciliation
remain Phase 3 questions.

### 5.3 Dockerfile and .dockerignore: image recipe and context rules

Dockerfile is a build recipe consumed by Docker, not an executable
user command or a Python package. The build() function supplies its
arguments and staged context at
[scripts/image_setup.py:253–268](scripts/image_setup.py). Its task
is to turn those inputs into a reusable software image, independent
of the human's current project. .dockerignore is a second layer
of input selection, consumed automatically by Docker from that
same context. Its allowlist must agree with stage_context() and
with Dockerfile's COPY sources.

The recipe's major steps are: choose base images and software
versions, install system tools and uv/Codex, install an optional
public CA, create the stable agent account and seed directories,
then set runtime defaults and check tool startup as the non-root
user. The resulting image is the input for future container creation,
not a container lifecycle manager. All software installation happens
during construction, not on every agent launch. Later phases can
replace the execution container while retaining project state in
separate volumes.

The Dockerfile's build-time ARG values come from build(), while
ENV values are retained in the constructed image. The temporary
context contains no actual project files. The recipe uses the
agent account only after completing root-owned installation; it
does not by itself prohibit a future Docker caller from overriding
the runtime user. Actual enforcement is a later phase.

[Dockerfile:1–15](Dockerfile) defines the versioned uv source stage
and Ubuntu target with metadata labels; the Codex archive pin is
a separate argument. [Dockerfile:17–25](Dockerfile) installs the
distribution interpreter and venv, compilers/Make, Git and
shell/development utilities. procps provides ps, libcap2-bin
provides capsh, iproute2 provides ip, iputils-ping provides ping,
util-linux provides findmnt, acl provides file ACL utilities, and
diffutils/patch support later human-reviewed changes. Bubblewrap
is for later compatibility testing. No sudo, Docker CLI or npm
is explicitly installed. DEBIAN_FRONTEND is scoped to apt; remove
apt lists in the same layer.

[Dockerfile:27](Dockerfile) copies /uv and /uvx from Astral's image
with root ownership and executable mode rather than using a pip
or shell installer. [Dockerfile:29–44](Dockerfile) downloads the
standalone Codex package over HTTPS, validates the SHA-256 before
extraction, preserves its layout under /opt/codex, removes group
and other write bits, exposes the symlink, and removes the archive
in the same layer. Restrict package architecture to amd64.

[Dockerfile:46–54](Dockerfile) copies only the staged certificate
directory and installs the optional PEM with a .crt suffix and mode
0644. update-ca-certificates integrates it with distribution roots.
No actual CA private key is built into any layer by this recipe.

[Dockerfile:56–70](Dockerfile) creates group and user agent with a
stable 10001:10001 ID, avoiding Ubuntu's conventional UID/GID 1000.
The home and initial workspace directories are owned by agent and
have mode 0750. The system Bash file is root-owned and mode 0644;
user startup defaults are agent-owned. Generate intentionally empty
history files using install from /dev/null with mode 0600. Keeping
them out of Git avoids weakening the repository's final-LF rule.
The human confirmed ownership and permissions in initial smoke tests;
the corrected image requires a retest.

[Dockerfile:72–81](Dockerfile) sets the approved uv variables, CA
trust and HOME, then selects USER agent:agent and WORKDIR /workspace.
The final RUN ([Dockerfile:82–97](Dockerfile)) checks distribution
Python major/minor, uv's version, uvx startup and exact Codex version
under the agent account. The default command is /bin/bash (99).
This does not configure runtime security flags or keep the container
alive.

#### 5.3.1 Clean image state: Codex version check (02-03)

**Issue: Codex stale helper cleanup fails with EXDEV.** The intended
division of responsibilities is that the image supplies installed
software and clean seed files, while each project's home volume
will contain runtime state (Phase 3). The original final RUN called
codex --version as agent with HOME=/home/agent. Codex initializes
its helper alias machinery even when only its version is requested.
Temporary state consequently survived that RUN and entered the image.

The human observed the warning in all four initial smoke tests:

```text
WARNING: failed to clean up stale arg0 temp dirs:
Cross-device link (os error 18)
```

The human's follow-up diagnostic confirmed that before the first
Codex invocation in a disposable container, /home/agent/.codex/tmp/
arg0-linux already contained codex-arg0IAEmjy with .lock, applypatch,
codex-linux-sandbox and apply_patch. The normal invocation emitted
the warning but returned codex-cli 0.179.0; a second invocation with
a fresh CODEX_HOME returned the same version without the warning.
These observations directly establish inherited state and isolate
the failure to that state.

The exact pinned upstream source was consulted:
https://github.com/openai/codex/blob/rust-v0.179.0/codex-rs/arg0/src/lib.rs

At lines 373–381 it rejects a CODEX_HOME below the system temporary
directory; lines 391–438 initialize and clean helper directories,
and lines 517–563 implement the janitor. At line 541 it renames a
stale directory to a retirement path under the same root. Linux
OverlayFS can return EXDEV for a rename of a lower-layer directory
(see https://docs.kernel.org/filesystems/overlayfs.html, the section
on renaming directories). This explains why a freshly started
container could nevertheless report a cross-device rename failure.
The storage driver's actual mount options were not collected, so
the exact filesystem mechanism is inferred from the source and
observations, not directly measured with a syscall trace.

Correction: keep version checks within the construction process,
but arrange for Codex to use an isolated home and then remove the
entire build-check directory before that layer is committed. Leave
normal runtime CODEX_HOME resolution untouched, rather than change
the container's storage driver, suppress the warning, or delete
real runtime state. Separate operation in the same layer matters:
removing a directory in a later RUN hides it but does not prevent
it from being present in an earlier layer.

- [Dockerfile:82–89](Dockerfile): document the reason and use set -eu
  to stop on failure or unset variables. Preserve the original
  Python and uv/uvx checks.
- [Dockerfile:90–91](Dockerfile): mktemp -d creates a private unique
  directory inside the agent home, outside the system temporary
  directory. An EXIT trap cleans that exact directory on failure.
- [Dockerfile:92–93](Dockerfile): set CODEX_HOME for the Codex
  invocation only; capture its version separately so a nonzero
  exit fails the RUN, even if the tool prints the expected version.
- [Dockerfile:94–97](Dockerfile): explicitly remove the generated
  directory (and fail if cleanup fails), cancel the trap, and
  reject any existing .codex path including a dangling symlink.
  Never delete or overwrite ordinary .codex state.

The changed check runs under the existing non-root USER. It
creates no host mounts, credentials or new runtime configuration.
The image remains one recipe with optional public CA. This is
a Phase 2 correction, not implementation of persistent homes.

### 5.4 Bash and seed home: cooperating runtime configuration

The defaults directory contains configuration inputs to the image,
not programs the human runs independently. Dockerfile copies them
at [Dockerfile:64–65](Dockerfile), after creating the agent account.
The root-owned system file provides common behavior for every
project; the agent-owned home files provide a starting point for
project-specific changes. Keeping them separate serves the later
named-volume design: replacing the image can update root-managed
defaults without intentionally overwriting an existing project home.
Actual persistent-volume initialization remains Phase 3 work.

The runtime relationship is:

```text
Bash login session:      /home/agent/.profile
                                  |
                                  v
Bash interactive shell:  /home/agent/.bashrc
                                  |
                                  v
                         /etc/docker-agent/bashrc
                         common editor, PATH and history
                                  |
                                  v
                         return to .bashrc for local customization

Git reads /home/agent/.gitconfig independently.
```

An interactive login Bash reaches .bashrc through .profile when
Bash selects that login profile; an interactive non-login Bash
reads .bashrc directly. The seeded profile and rc file establish
this relationship; neither forces non-interactive shells to use
interactive settings. Both system and home rc files check for
interactive mode. No real host shell or Git configuration is read.

The system file also needs to preserve pre-existing prompt hooks
and support repeated sourcing; prompt-time history append is
important for later independent sessions sharing a home. These
are convenience features for human/agent development, not a secure
audit mechanism.

[defaults/system/bashrc:1–13](defaults/system/bashrc) returns
early for non-interactive shells and sets EDITOR/VISUAL=nano.
Prepend ~/.local/bin only if not already on PATH, avoiding
duplicate entries with subsequent sourcing.

[defaults/system/bashrc:15–32](defaults/system/bashrc) implements
unlimited Bash history, leading-space exclusion, and histappend.
The helper inserts history -a as a PROMPT_COMMAND array element,
rather than replacing an existing hook. It detects an existing exact
history -a element and avoids adding another. Then remove the helper
function. This is prompt-time append, not real-time multi-session
history synchronization or secure auditing.

[defaults/home/.bashrc:1–13](defaults/home/.bashrc) sources the
image-managed Bash settings first and leaves room for project-specific
customizations. [defaults/home/.profile:1–6](defaults/home/.profile)
loads .bashrc for Bash login sessions.
[defaults/home/.gitconfig:1–4](defaults/home/.gitconfig) sets initial
branch main and editor nano but deliberately does not set user.name,
user.email, signing keys, credentials or a host Git configuration.
The narrowly scoped ShellCheck source directives concern absolute
runtime image paths; the repository's actual source files are linted
independently. No special PYTHON_HISTORY override is added.

Future named-volume seeding, preserving user's edits across image
replacement, shared session handling, and Python history persistence
are not implemented here.

## 6. Security considerations and edge cases

See SECURITY.md. No actual project or home is mounted into the build
or smoke test. The trusted host may have Docker proxy, credential
helper or remote context settings; they are outside this script's
control. Do not pass private material via Docker configuration. The
script is designed for a reviewed stable checkout, not an agent's
untrusted modifications or adversarial simultaneous filesystem
changes. The private application directory rules do not audit all
ancestors or existing files. Rootful Docker access is privileged.

The host does not silently fix a permissive config directory or
recreate lost configuration, and does not write credentials. Invalid
versions, missing prerequisites, daemon denial, wrong architecture,
relative XDG paths, malformed CA inputs and failed builds fail
without unsafe fallback. Non-atomic multi-directory initialization
is intentionally harmless and repeatable. A build failure may leave
Docker cache/layers; it need not undo a prior valid local image tag.
The human can inspect Docker state without global pruning.

## 7. Regression and integration tests

The tests help establish two distinct layers of assurance. The
offline test module verifies trust-boundary decisions and host
orchestration without requiring Docker; the opt-in smoke test
exercises a constructed image using a real Docker daemon. Neither
one alone proves future project isolation. The existing Phase 1
check driver ([scripts/check.py:180–217](scripts/check.py)) invokes
unittest discovery in tests/ along with the static checks; it does
not automatically execute the smoke script.

tests/test_image_setup.py is a unittest module, not production code.
ImageSetupTests
([tests/test_image_setup.py:70–103](tests/test_image_setup.py))
uses setUp() to make a separate temporary test environment, placing
a stand-in Docker command first on PATH. run_script()
([tests/test_image_setup.py:105–115](tests/test_image_setup.py))
then invokes the real Bash wrappers in a different working directory.
read_build()
([tests/test_image_setup.py:117–120](tests/test_image_setup.py))
reads the fake Docker observation; make_certificate()
([tests/test_image_setup.py:122–151](tests/test_image_setup.py))
generates disposable test material using real OpenSSL. The assertion
helpers ([tests/test_image_setup.py:153–162](tests/test_image_setup.py))
verify clean staging and failed validation before any build.
BashDefaultsTests
([tests/test_image_setup.py:433–504](tests/test_image_setup.py))
independently sources the real system defaults in interactive Bash,
avoiding any need to construct an image for those two tests.

The fake Docker CLI in
[tests/test_image_setup.py:27–60](tests/test_image_setup.py) records
the invocation and exact staged file bytes, acts as a controlled daemon
response, and deliberately fails builds when requested. The wrappers,
Python subprocess/path logic, filesystem and OpenSSL are real.
Every host test uses a temporary HOME, CWD, XDG configuration and
staging area, and synthetic certificate/key material where needed.
No real host CA or credentials are accessed.

- [tests/test_image_setup.py:164–257](tests/test_image_setup.py):
  XDG defaults/overrides, repeat initialization and preservation,
  invalid directories, relative paths, denial/missing/wrong-platform
  Docker.
- [tests/test_image_setup.py:258–364](tests/test_image_setup.py):
  exact context, staged public cert bytes, exclusion of synthetic
  host key/history/config, certificate-free repeated builds, spaces
  in paths, missing CA, reject key/bundle/non-CA/symlink/extra DER.
- [tests/test_image_setup.py:365–432](tests/test_image_setup.py):
  pinned and changed arguments, reject invalid version/hash options,
  failure cleanup and consistency of host and Dockerfile defaults.
- [tests/test_image_setup.py:433–504](tests/test_image_setup.py):
  interactive Bash settings, repeated sourcing, preservation of an
  existing prompt hook, prompt-time append and leading-space omission.

DockerfileVersionCheckTests
([tests/test_image_setup.py:507–593](tests/test_image_setup.py))
exercises the actual final RUN shell body independently of Docker.
setUp() (510–557) makes an isolated home and PATH, inserts fake uv,
uvx and Codex commands, and extracts the final RUN from Dockerfile.
The fake Codex intentionally leaves helper state behind and can
return a wrong version or a nonzero exit while printing the right
version. run_version_check() (559–566) runs this exact command using
/bin/sh, not a rewritten approximation. The four tests (568–593)
prove successful cleanup, cleanup on a wrong version and a failed
invocation, and rejection/preservation of unexpected seeded state.
They test the shell recipe and real filesystem effects, not the
Codex binary or an image layer.

[tests/integration/smoke-image.sh:1–87](tests/integration/smoke-image.sh)
is the independent opt-in real image smoke test. The human invokes
it after build.sh, supplying the built image tag and exactly one
of --with-ca or --without-ca to state the expected image variant:

```bash
bash tests/integration/smoke-image.sh docker-agent-jail:dev --without-ca
```

The host portion validates those arguments (5–8), starts Docker
(10–11) with --pull=never so the tested image is local, --rm so the
test container is removed when it exits, and --network none to
avoid network access. A quoted here-document supplies the script
to Bash inside the container; the argument sets the expected CA
variant. The container-side checks (13–37 and 57–71) verify
installed software, permissions, environment and CA trust.
At [tests/integration/smoke-image.sh:38–43](tests/integration/smoke-image.sh)
the test refuses either preseeded .codex or .codex-build-check.*
before the first Codex invocation. Lines 44–56 run Codex normally
and capture its stderr in a temporary file, replay stderr unchanged,
retain a failing exit status, and fail on the specific stale-helper
warning even when Codex returns zero. The script does not suppress
other diagnostics. Lines 73–86 exercise real interactive startup
and history behavior.

**Issue: scripted Bash has no controlling terminal.** The human's
smoke runs reported cannot set terminal process group and no job
control because Docker uses -i without -t to feed the script, which
then forces bash -i for its prompts and history. That is expected
for scripted input; it is not a failure of the image Bash settings.
The actual interactive docker run -it at transcript lines 512–587
did not emit those warnings. Keep the test as designed and document
them instead of ignoring unrelated errors or requiring a terminal
from an automated runner.

The disposable container has no mounts, network or provider keys.
The test does not assert project isolation or live client behavior.
TESTING.md provides both
real builds, repeated builds, synthetic CA generation, inspection,
interactive Python history review and safe targeted cleanup.

## 8. Commands executed and actual results

### 8.1 Phase 02-01 implementation verification

The results below belong to the implementation delivery (02-01).
They are retained because patch 02-02 changes no code, tests or
runtime configuration; they are not a claim of a new full test run.

Execution environment: Debian GNU/Linux 13, Linux x86_64, Python
3.14.11, uv 0.13.15, Bash 5.2.37, OpenSSL 3.5.10, Git 2.56.1.
Existing pinned dev tools: Ruff 0.16.10, ty 0.0.109, ShellCheck
0.12.0, shfmt 3.15.0, actionlint 1.7.12. Repository provisioning
used the accepted lock and native-tool pins.

```bash
uv sync --locked
uv run --offline --no-sync ruff format .
uv run --offline --no-sync python scripts/check.py --format-shell
uv run --offline --no-sync python scripts/check.py
git diff --check
```

| Check | Actual result |
| --- | --- |
| Repository whitespace | Pass |
| Ruff lint and format | Pass |
| ty | Pass |
| unittest discovery | Pass, 38 tests (18 added) |
| ShellCheck | Pass |
| shfmt | Pass |
| actionlint | Pass |
| Git diff whitespace | Pass |
| Registry and release availability | Verified; observed tags/digests above |
| Standalone Codex archive SHA-256 / host version | Pass |
| Actual Docker build, rebuild and runtime smoke tests | Not run |
| Hosted GitHub Actions | Not run by assistant |

**Issue: no Docker CLI/daemon available.** The execution environment
does not include the Docker executable. No real Docker build, runtime
permission or CA-store test could be executed. The fake CLI tests
exercise the implemented host workflow, not BuildKit, Dockerfile
execution or the distribution/daemon itself. This was the main
remaining verification gap at delivery 02-01. The patch delivers the image
recipe and smoke test for human review, not a prebuilt or verified
image. Do not interpret the offline pass as the Phase 2 exit criterion.

### 8.2 Phase 02-02 documentation verification

The reconstructed starting tree contains the complete 02-01 patch.
Only the four identified Markdown files change in 02-02.
Verification uses a clean temporary Git checkout of that reconstructed
tree. The current environment has Python 3.13 and uv 0.13.15, but
not the required Python 3.14 or the provisioned native lint tools.
For this documentation-only correction, the full pinned-code suite
was not rerun; the 38-test result in Section 8.1 remains historical.

| Check | Result for 02-02 |
| --- | --- |
| git diff --check | Pass |
| Repository text whitespace and final LF (check.py byte rules) | Pass |
| Relative source links, ranges and Issues index targets | Pass |
| git apply --check and application to a clean 02-01 tree | Pass |
| Resulting files/modes identical to reviewed tree | Pass |
| Implementation, tests and runtime configuration unchanged | Pass |
| Full pinned-code suite | Not rerun (documentation only) |

At 02-02, real Docker and hosted CI verification remained outstanding.

### 8.3 Human testing of 02-01 and 02-02 (2026-12-22)

Source: the human-supplied phase2-testing-out.txt (587 lines) and
the subsequent diagnostic output in the conversation. These are
actual human-host runs, not assistant Docker execution.

| Result | Transcript evidence |
| --- | --- |
| initialize.sh twice; private XDG leaf modes 0700; Linux x86_64 daemon | 1–28 |
| Certificate-free build and two smoke tests (one build, not two) | 29–134 |
| Synthetic CA build and cached rebuild; two smoke passes | 163–315 |
| Python 3.14.4, uv/uvx 0.13.15, Codex 0.179.0 and utilities | 70–91, 216–237 |
| CA verification succeeded in both CA smoke tests | 238, 305 |
| Image configuration, amd64, agent user and CA environment | 316–471 |
| Inspected CA image history; no visible credentials in transcript | 472–511 |
| Interactive Bash history, prompt hook and leading-space exclusion | 512–576 |
| Python REPL history appeared at default location | 577–584 |
| Codex stale arg0 cleanup warning | 73, 106, 219, 286 |
| Scripted non-TTY Bash job-control warnings | 92–93, 125–126, 239–240, 306–307 |

The smoke test includes assertions for user/group ownership, home
and workspace writability and root-owned defaults. All four runs
reached their success marker. The separate diagnostic confirmed
the stale build-time directory and absence of the warning with a
fresh CODEX_HOME. This justifies the focused 02-03 correction.
History and config inspection is not an exhaustive layer scan.
No live proxy/TLS requests or persistent volume tests were run.
The certificate-free repeat build remains outstanding.

### 8.4 Phase 02-03 corrective patch verification

The assistant provisioned Python 3.14.11 and the pinned native and
Python tools from the unchanged lock and installer, then ran:

```bash
uv run --offline --no-sync ruff format .
uv run --offline --no-sync python scripts/check.py --format-shell
uv run --offline --no-sync python scripts/check.py
git diff --check
```

| Check | Result |
| --- | --- |
| Repository whitespace and final LF | Pass |
| Ruff lint and format; ty | Pass |
| unittest discovery | Pass, 42 tests (four added) |
| ShellCheck, shfmt and actionlint | Pass |
| Git diff whitespace | Pass |
| Patch check and application to clean reconstructed 02-02 tree | Pass |
| Actual Docker build/ownership/CA/smoke of corrected image | Not run |
| Hosted CI | Not run by assistant |

The four new tests run the exact final RUN shell logic against fake
tools. Real Docker is unavailable to the assistant. Before accepting
Phase 2 the human must rebuild and retest both variants, including the
certificate-free repeat build, and confirm the clean-home assertion
and absence of Codex's warning. The initial successful real checks
remain useful evidence for unchanged functionality but do not verify
the corrected build. No Phase 3 tasks have been started.

## 9. Instructions for review and acceptance

If 02-01 and 02-02 are already applied, inspect and apply only
the incremental 02-03 patch:

```bash
git apply --stat ../docker-agent-jail-phase-02-03.patch
git apply --check ../docker-agent-jail-phase-02-03.patch
git apply ../docker-agent-jail-phase-02-03.patch
```

If starting from the accepted Phase 1 tree, apply 02-01, 02-02 and
02-03 in that order. Commits between the patches are not required.

Read the changes in Magit, including the version pins, CA handling and
Bash/home settings. Run the offline checker and both the real Docker
build/smoke sequences in TESTING.md. Inspect actual results and record
any issues. Git tracks executable modes for the two new entry points
and smoke script. Do not change the existing shared-baseline tag or
accept the phase merely because the patch applied. Follow
CONTRIBUTING.md for staging, review, proposed COMMIT.md and mutually
agreed baseline update. No subsequent phases are implemented.
