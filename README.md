# Docker Agent Jail

An understanding-oriented human–AI pair programming environment for
GNU/Linux, designed to keep agent changes separate from the authoritative
host project until reviewed and accepted by the human.

## Current status: Phase 2

The development infrastructure, host initialization and reusable image
recipe are implemented. Initial real Docker builds and smoke tests
passed on the human's host; correction 02-03 prevents build-time Codex
state from being included in the image and awaits a Docker retest.
There is no jail launcher, project registry, persistent
volume management, locking, runtime isolation policy, network controller,
proxy or maintenance facility yet. Do not use the image as an AI sandbox.
See [DESIGN.md](DESIGN.md) and [MAP.md](MAP.md) for the architecture and
implementation status.

## Host initialization and image construction

The initial target is Linux x86_64 (Ubuntu 26.04 recommended). Install
Bash, Python 3.14, OpenSSL 3, Docker Engine and a recent Docker CLI with
BuildKit/Buildx. Configure access to your intended trusted Linux amd64
Docker daemon before starting. These scripts do not install Docker,
change permissions, invoke sudo or configure networking.

From the trusted repository checkout:

```bash
./initialize.sh
./build.sh --without-ca
```

The initializer prepares the following host application directories:
`${XDG_CONFIG_HOME:-$HOME/.config}/docker-agent-jail` and
`${XDG_STATE_HOME:-$HOME/.local/state}/docker-agent-jail`.
Existing files are preserved. Configuration and credentials schemas
are deferred. Building does not require the directories to exist.

The example builds docker-agent-jail:dev without an additional CA.
Alternatively, for future proxy support, run:

```bash
./build.sh
# Or specify the reviewed public certificate explicitly:
./build.sh --ca-cert "$HOME/.mitmproxy/mitmproxy-ca-cert.pem"
```

The default looks for that exact public PEM certificate. Missing,
invalid or non-CA material fails the build before Docker receives the
context. Do not supply mitmproxy-ca.pem or any private key or API key.
Installing a public inspection CA authorizes the image's TLS clients
to trust that CA; do so only if you independently trust its origin.

Both configurations use the same Dockerfile. The local tag defaults
to docker-agent-jail:dev; rebuilding that tag replaces its association
with the prior image. Use a distinct tag to keep both configurations:

```bash
./build.sh --help
./build.sh --without-ca --tag docker-agent-jail:offline
```

The supported version options are --ubuntu-version, --uv-version and
--codex-version; changing Codex also requires --codex-sha256 with its
reviewed official archive digest. The image deliberately requires
Python 3.14 and Linux amd64 even with overrides. Construction needs
network access to image registries, Ubuntu packages and GitHub releases.
It uses a temporary context containing only the approved source files
and optional public CA, and reports the build result and loaded image ID.

For actual image validation, follow [TESTING.md](TESTING.md). Offline
runtime/network enforcement and persistent homes are not yet implemented.

## Development prerequisites

- Linux x86_64 (initial native development tool installer).
- Bash, Git, curl, GNU coreutils, tar, xz and OpenSSL 3.
- uv 0.13.15 and Python 3.14 (available locally or provisioned by uv).

The offline checks do not require Docker, root privileges or provider
credentials. Provisioning downloads tools and dependencies; subsequent
checks require no network access. For uv installation, see
https://docs.astral.sh/uv/getting-started/installation/ (select the
pinned release, not an unspecified latest version).

## Checkout and verification

From a Git checkout of this repository:

```bash
uv python install 3.14
uv sync --locked
bash scripts/install-dev-tools.sh
uv run --offline --no-sync python scripts/check.py
```

If a suitable Python 3.14 is already installed, the Python installation
step may be omitted. The checker uses Git to enumerate tracked and new
nonignored files, using working-tree bytes for whitespace checking.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the shared-baseline process,
Git diff inspection/application, Magit, staging, review and commit
procedures. Do not move the shared-baseline tag until mutual acceptance.

## Development commands

See [TESTING.md](TESTING.md) for the full CI-equivalent procedure, tool
pins, formatting commands and expected results. See
[DISCUSSION.md](DISCUSSION.md) for this increment's implementation
walkthrough and [SECURITY.md](SECURITY.md) for limitations.

If uv reports a version or Python mismatch, install the pinned uv and
a Python 3.14 interpreter instead of editing project requirements.
If a tool is missing, repeat its provisioning step with network access;
do not disable its check. The native installer writes only to the
checkout's ignored .dev-tools/bin directory and a temporary directory.
It does not change host Docker configuration.

The version 0.0.1 in project metadata is an infrastructure identifier,
not a released or installable jail package.
