# Development testing

## Phase 2 scope

Ordinary tests and static checks run on the host without Docker,
provider keys, elevated privileges or runtime network access after
provisioning. Phase 2 adds simulated Docker commands, genuine OpenSSL 3
certificate validation and interactive Bash tests. The real-Docker
smoke test is opt-in. No test currently asserts project containment
or production network behavior.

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
the runner label natively. The accepted Phase 1 DISCUSSION.md records
the original issue.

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
binary/fixture exceptions in .gitattributes. An intentionally
empty seed history is generated in the image rather than tracked;
ordinary empty text files fail the final-LF rule.

## Expected and observed results

On Debian 13 Linux x86_64, Python 3.14.11 and the pinned development
tools above, Phase 1 passed 20 offline tests. Phase 2 passed 38 offline
tests, Ruff lint and format, ty, ShellCheck, shfmt, actionlint and
repository whitespace. Correction 02-03 reran the full suite with
42 tests, including four final Dockerfile RUN shell-recipe tests,
and all static checks passed. DISCUSSION.md records the detailed
execution and fixture coverage. OpenSSL 3 and Bash are used by the new offline
tests, including synthetic certificates. No provider keys are needed.

The GitHub Actions workflow remains unchanged. It runs the same offline
checker and new tests. Phase 1 was accepted by the human; hosted CI
results were not independently verified by the assistant. Docker was
not available to the assistant. On 2026-12-22 the human built both
variants, rebuilt the CA variant, and passed all four smoke tests
and manual history checks. The Codex cleanup warning was reproduced
and isolated using a fresh CODEX_HOME. The correction requires
retesting on the human's Docker host; offline tests do not prove
image or container success.

## Phase 2: real image build and smoke tests (opt-in)

Run on a trusted Linux amd64 Docker host with BuildKit/Buildx, Python
3.14 and OpenSSL 3. Building needs network access; the smoke container
uses --network none, with no host mounts or provider credentials.
The test tags below are examples dedicated to this review. Choose
unused tags if these already exist in your daemon.

From the repository root, check the host and repeat initialization:

```bash
./initialize.sh
./initialize.sh
docker info --format '{{.OSType}} {{.Architecture}}'
```

Inspect the reported XDG directories, ownership and permissions.
Confirm existing config and credentials are unchanged; do not print
real credentials. If testing preservation from scratch, use dedicated
temporary XDG directories and synthetic files.

Build and test without the optional inspection CA, then repeat:

```bash
./build.sh --without-ca --tag docker-agent-jail:phase2-smoke-offline
bash tests/integration/smoke-image.sh \
    docker-agent-jail:phase2-smoke-offline --without-ca
./build.sh --without-ca --tag docker-agent-jail:phase2-smoke-offline
bash tests/integration/smoke-image.sh \
    docker-agent-jail:phase2-smoke-offline --without-ca
```

Expect the builder to report a build result and local image ID, and the
smoke script to print Image smoke checks passed. The second build may
use cached layers; identical IDs are not required because base tags
and apt repositories can move; attestations can also change the
exported image index digest even when the platform manifest and
configuration are identical. A fresh tag does not disable the
Docker cache. To verify a cold build, use a dedicated fresh Docker
environment rather than pruning a shared daemon.

Build the same recipe with a temporary synthetic public CA (the private
key is generated separately and is never passed to the builder):

```bash
(
    set -eu
    umask 077
    tmp="$(mktemp -d)"
    trap 'rm -rf -- "$tmp"' EXIT
    openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 \
        -noenc -days 2 -subj '/CN=Phase 2 synthetic CA' \
        -addext 'basicConstraints=critical,CA:TRUE' \
        -keyout "$tmp/private.pem" -out "$tmp/public.pem"
    ./build.sh --ca-cert "$tmp/public.pem" \
        --tag docker-agent-jail:phase2-smoke-ca
    bash tests/integration/smoke-image.sh \
        docker-agent-jail:phase2-smoke-ca --with-ca
    ./build.sh --ca-cert "$tmp/public.pem" \
        --tag docker-agent-jail:phase2-smoke-ca
    bash tests/integration/smoke-image.sh \
        docker-agent-jail:phase2-smoke-ca --with-ca
)
```

Inspect image configuration, IDs, layer instructions and actual versions:

```bash
docker image inspect docker-agent-jail:phase2-smoke-offline
docker image inspect docker-agent-jail:phase2-smoke-ca
docker history --no-trunc docker-agent-jail:phase2-smoke-ca
```

The image should have the expected labels and USER agent:agent, the
specified environment, and no secret configuration. The exact staged
file set and contents are independently asserted offline. Inspecting
history is not a scan of filesystem layer contents, nor a guarantee
against secrets from a user's own Docker configuration.

The smoke script checks OS and Python, creates a venv, runs the versions
of uv/uvx and Codex, checks required tools, home and workspace
ownership/writability, root-managed defaults, trust variables and
the optional public CA in the system bundle. The Dockerfile checks
the exact uv and Codex versions at build time. The smoke script now
rejects pre-existing ~/.codex or .codex-build-check.* before invoking
Codex and fails if Codex reports stale arg0 directory cleanup failure.
Bash history is also tested across prompts in an interactive subshell.
The scripted bash -i has no controlling terminal; its messages about
terminal process groups and unavailable job control are expected.
They should not occur in the manual -it session below. Do not silence
all stderr to remove them. No live client TLS
request is made; test proxy/client behavior in later networking phases.

For an interactive review of the default shell and Python history, use
a disposable container with no mounts:

```bash
docker run --rm --pull=never --network none -it \
    docker-agent-jail:phase2-smoke-offline /bin/bash
```

In the container, check id, pwd, echo "$HOME", the contents of
/etc/docker-agent/bashrc, declare -p PROMPT_COMMAND, the relevant history
variables and shopt histappend. Type a harmless command with and
without a leading space, and inspect .bash_history before exit. Run
python3, enter an expression such as 1 + 1, exit its REPL, and inspect
$HOME/.python_history. There is deliberately no PYTHON_HISTORY
override. Log out; this disposable container's changes will be lost.
Persistent history across containers is a Phase 3 requirement.

After applying correction 02-03, repeat both full build/rebuild/smoke
sequences above. The new test must report success without either the
Codex pre-existing-state diagnostic or stale arg0 cleanup warning.
If a smoke test is run against an old image, it should fail the new
clean-home check; rebuild that tag first. Do not remove Codex state
from an existing persistent agent home as a workaround.

Record build and smoke results, IDs, versions, errors and the human
review before accepting Phase 2. If desired, remove only the two test
tags that you created for this review:

```bash
docker image rm docker-agent-jail:phase2-smoke-offline \
    docker-agent-jail:phase2-smoke-ca
```

Do not run a global prune. Do not use real credentials or an actual
project for these tests. Future real Docker lifecycle, host firewall
and live provider tests require separate explicit invocation and an
appropriate Linux environment.
