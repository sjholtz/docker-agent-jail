# Docker Agent Jail

An understanding-oriented human–AI pair programming environment for
GNU/Linux, designed to keep agent changes separate from the authoritative
host project until reviewed and accepted by the human.

## Current status: Phase 1

This repository contains developer infrastructure only. There is no
Dockerfile, image, jail launcher, project locking, runtime isolation,
network controller, proxy or maintenance facility yet. Do not use this
repository as an AI sandbox. See [DESIGN.md](DESIGN.md) for the accepted
architecture and [MAP.md](MAP.md) for implementation status.

## Development prerequisites

- Linux x86_64 (initial native development tool installer).
- Bash, Git, curl, GNU coreutils, tar and xz.
- uv 0.13.15, installed on the host from its official distribution.
- Python 3.14, available locally or provisioned by uv.

Docker, root privileges and provider credentials are not required in
Phase 1. Provisioning downloads tools and dependencies; subsequent
checks require no network access. For uv installation, see
https://docs.astral.sh/uv/getting-started/installation/ (select the
pinned release, not an unspecified latest version).

## Initial checkout and verification

Extract the ZIP, enter the enclosed directory, and initialize Git:

```bash
cd docker-agent-jail
git init -b main
uv python install 3.14
uv sync --locked
bash scripts/install-dev-tools.sh
uv run --offline --no-sync python scripts/check.py
```

If a suitable Python 3.14 is already installed, the Python installation
step may be omitted. The checker uses Git to enumerate tracked and new
nonignored files, even before a first commit. It uses the working-tree
bytes, rather than the Git index, for whitespace checking.

After reviewing files and the workflow definition, stage and commit the
initial source tree:

```bash
git status --short --untracked-files=all
git add -A
git diff --cached --check
git diff --cached --stat
git diff --cached
git commit -F COMMIT.md
```

Inspect the staged content before committing. If using GitHub, push to
your chosen repository and verify the workflow there. Establish the tag
only after human acceptance and synchronization, not merely after
extracting the ZIP:

```bash
git tag shared-baseline HEAD
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for Magit and later patch
exchange procedures.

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
It does not install the future jail or change host Docker configuration.

The version 0.0.1 in project metadata is an infrastructure identifier,
not a released or installable jail package.
