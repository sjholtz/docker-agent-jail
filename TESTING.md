# Development testing

## Phase 1 scope

All current tests and static checks run on the host without Docker,
provider keys, elevated privileges or runtime network access after
provisioning. The integration directory is reserved for explicit
real-Docker tests in later phases. No test currently asserts container
isolation or production network behavior.

## Tool versions

| Tool | Pin / target | Provisioning |
| --- | --- | --- |
| Python | 3.14.x (tested 3.14.11) | uv or installed interpreter |
| uv | 0.13.15 | host / setup-uv |
| Ruff | 0.16.10 | uv.lock |
| ty | 0.0.109 | uv.lock |
| ShellCheck | 0.12.0 | native installer |
| shfmt | 3.15.0 | native installer |
| actionlint | 1.7.12 | native installer |

The native script installs official Linux x86_64 release artifacts into
.dev-tools/bin; it requires Bash, curl, GNU coreutils, tar and xz.
Other platform artifacts are not selected implicitly. The CI runner
uses the explicit ubuntu-26.04 x86_64 runner label and uv-managed
Python 3.14. This aligns its distribution with the intended host and
jail image, but the runner VM is not the jail image itself. Local
verification was on Debian 13; hosted CI remains unverified.

The pinned actionlint 1.7.12 predates the Ubuntu 26.04 runner label.
.github/actionlint.yaml registers ubuntu-26.04 as an exact custom
label using self-hosted-runner.labels. This is an actionlint setting,
not a change to GitHub runner selection. No diagnostic filter is
needed. Other unknown labels, including ubuntu-26.04-arm, remain
rejected because the native installer supports only Linux x86_64.
Remove the workaround when a reviewed actionlint upgrade recognizes
the runner label natively. See DISCUSSION.md for the limitations.

Action references were verified against the GitHub tag refs API. Both
are direct commit refs, not annotated tag objects:

- actions/checkout v7.0.1:
  `3d3c42e5aac5ba805825da76410c181273ba90b1`
  (https://api.github.com/repos/actions/checkout/git/ref/tags/v7.0.1)
- astral-sh/setup-uv v7.6.0:
  `37802adc94f370d6bfd71619e3f0bf239e1f3b78`
  (https://api.github.com/repos/astral-sh/setup-uv/git/ref/tags/v7.6.0)

Native asset SHA-256 values in the installer were checked against the
publisher release API asset digests and the downloaded bytes:

- https://api.github.com/repos/koalaman/shellcheck/releases/latest
  (returned tag v0.12.0)
- https://api.github.com/repos/mvdan/sh/releases/latest
  (returned tag v3.15.0)
- https://api.github.com/repos/rhysd/actionlint/releases/latest
  (returned tag v1.7.12)

The latest endpoints may subsequently change; the installer uses exact
versioned download URLs and hashes, not those endpoints at runtime.

## Provisioning (network access permitted)

From the repository root (initialize Git first for a ZIP checkout):

```bash
uv --version
uv python install 3.14
uv sync --locked
bash scripts/install-dev-tools.sh
```

Use uv 0.13.15. An existing Python 3.14 can be used instead; uv's
required-version setting rejects a mismatched uv version.
The native installer prints checksums and installed versions. Repeat
provisioning when dependencies change; do not run it as part of offline
checks. It is not an atomic upgrade transaction; if interrupted during
installation, rerun the installer before checks.

## Formatting (explicit writes)

```bash
uv run --offline --no-sync ruff format .
uv run --offline --no-sync python scripts/check.py --format-shell
```

Ruff uses 75 characters and py314 syntax. Shell formatting always uses
Bash dialect, four spaces and indented case bodies (shfmt -ln bash -i 4
-ci). ShellCheck uses --shell=bash with no excluded diagnostics.
Shell discovery includes .sh, .bash, named project launchers and Bash
configuration defaults, and shebangs for sh/bash or env [optional -S]
sh/bash, whether or not a file has an extension. Add an explicit
discovery rule if a future script uses a different convention.

EditorConfig supports those shell names, four-space Python/Bash
indentation, two-space YAML/TOML and a 75-character target. Long
unbreakable release URLs, action SHAs and generated lock data remain
intentional exceptions. Whitespace is checked separately.

## CI-equivalent checks (no provisioning)

```bash
uv run --offline --no-sync python scripts/check.py
```

The driver runs the following checks, printing the exact argument
vectors, and exits nonzero if any fail:

- Whole-file whitespace check.
- `python -m ruff check .` and `python -m ruff format --check .`.
- `python -m ty check`.
- `python -m unittest discover -s tests -v`.
- `shellcheck --shell=bash` on discovered shell files.
- `shfmt -ln bash -i 4 -ci -d` on those same files.
- `actionlint -shellcheck .dev-tools/bin/shellcheck` on the workflow,
  including its inline shell scripts.

Native tools come from .dev-tools/bin, not whichever versions happen
to be installed in PATH. The Python commands come from uv's locked
environment. No shell check is needed when no shell files exist;
the driver reports that case. Missing applicable tools fail checks.

For quick independent whitespace and test runs:

```bash
uv run --offline --no-sync python scripts/check.py --whitespace-only
uv run --offline --no-sync python -m unittest discover -s tests -v
git diff --check
git diff --cached --check
```

The whitespace checker reads the current bytes of tracked and
nonignored untracked regular files (including dotfiles). It rejects
non-UTF-8 text, CR/CRLF, trailing tabs/spaces, missing final LF and
extra final LF. It never fixes files. Git's ignore rules apply only
to untracked discovery; tracked files are checked even if ignored.
Git symlinks and submodule entries are not traversed, and only an
explicit -text Git attribute exempts byte-exact data. Document future
binary/fixture exceptions in .gitattributes. An intentionally empty
seed history in Phase 2 will need a narrowly scoped byte-exact
exception; ordinary empty text files fail the final-LF rule.

## Expected and observed results

On Debian 13 Linux x86_64, Python 3.14.11, Git 2.56.1 and the pins
above, the offline suite passed 20 tests. Ruff lint and format, ty,
ShellCheck, shfmt, actionlint and repository whitespace passed.
DISCUSSION.md records the detailed execution and fixture coverage.

The workflow has been validated locally by actionlint; no GitHub Actions
job has been executed by the assistant. Verify the job in GitHub before
accepting the phase. No containers, networks, proxy, firewall changes,
or live inference requests were used.

## Future integration

Add explicitly invoked tests under tests/integration as phases acquire
real Docker behavior. Use isolated projects, unique labels, synthetic
credentials and targeted cleanup only. Keep ordinary unittest discovery
from recursing into integration tests. Host firewall and live provider
tests require separate authorization and an appropriate Linux
environment. See MAP.md for phase-specific acceptance criteria.
