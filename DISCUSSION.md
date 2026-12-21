# Development Discussion — Phase 1

## 1. Objectives and baseline

This is the initial repository delivery (2026-12-21). The authoritative
input is the archive attached to the Phase 1 request, phase0(1).zip,
containing DESIGN.md (1328 lines), MAP.md (751 lines) and CONTRIBUTING.md
(718 lines). All three documents were read in full before coding.
Earlier snapshots and conversation history were not used to reconstruct
the baseline.

Phase 1 implements repository and development infrastructure only, as
specified in MAP.md Sections 4.1–4.3 and CONTRIBUTING.md Sections 4–6.
There is no implementation of the image, launchers, project registry,
locking, workspace import/export, network, maintenance, or AI runtime.
The architecture and future acceptance criteria remain unchanged.

CONTRIBUTING.md preserves the Phase 0 standards and now adds the
user-approved Issues index convention. DESIGN.md changes only its
status line to acknowledge Phase 1; no architectural decision is
altered. MAP.md records Phase 0 acceptance, Phase 1 status,
work performed and pending review; subsequent phase sections are
unchanged. The growing-tree illustration remains a future layout, not
a claim that Phase 2 files exist.

## 2. Delivered files and decision summary

The archive has one top-level docker-agent-jail directory. It is an
initial source tree without .git metadata, commits or tags. In addition
to the three baseline documents it contains:

| File | Purpose |
| --- | --- |
| README.md | Scope, setup, development and initial Git handoff |
| SECURITY.md | Actual Phase 1 safeguards and limits |
| TESTING.md | Reproduction, pins, commands and results |
| DISCUSSION.md | Current review walkthrough |
| COMMIT.md | Proposed initial commit |
| .gitignore | Exclude local artifacts, metadata and common secrets |
| .dockerignore | Deny-all until Phase 2 defines a build context |
| .gitattributes | LF normalization and explicit byte-exact exemptions |
| .editorconfig | Editor-independent formatting defaults |
| .python-version | Select Python 3.14 |
| pyproject.toml, uv.lock | Development environment and locked dependencies |
| scripts/check.py | Shared local/CI checks and shell-file discovery |
| scripts/install-dev-tools.sh | Verified native-tool provisioning |
| tests/test_check.py | Whitespace, Git discovery and command regressions |
| tests/test_install_dev_tools.py | Offline installer failure regressions |
| tests/integration/README.md | Intentional future integration-suite boundary |
| .github/workflows/ci.yaml | Hosted local-equivalent workflow |
| .github/actionlint.yaml | Temporary exact custom runner label |

Decisions made within Phase 1:

- Use uv-managed host Python 3.14, with Python patch updates allowed,
  and explicitly pin uv, Ruff, ty and native tools. The version 0.0.1 is
  internal project metadata, not a release or installable jail package.
- Use a single Python check driver instead of duplicating shell
  pipelines in local documentation and GitHub Actions. It can handle
  arbitrary Git filenames using NUL delimiting and typed paths.
- Use a small Bash provisioning script to download fixed native
  binaries. No extra Python dependencies or third-party tool
  installation actions are needed for these tools.
- Support Linux x86_64 first for development tool provisioning. Other
  Linux architectures require verified additional release artifacts;
  the installer rejects them explicitly. Use Ubuntu 26.04 on hosted
  CI with Python 3.14 from uv, matching the intended Ubuntu 26.04
  host and jail distribution. This supersedes the initial conservative
  Ubuntu 24.04 runner selection following Phase 1 review.
- Do not include empty future implementation modules or misleading
  launchers. The integration README documents a future test boundary
  rather than pretending an integration test exists.

## 3. Issues

- actionlint 1.7.12 does not recognize Ubuntu 26.04:
  [DISCUSSION.md:327](DISCUSSION.md).

## 4. Configuration walkthrough

### 4.1 Git, editor and Python configuration

[.gitignore:1–16](.gitignore) excludes local virtual environments,
development binaries, caches, build output, generated contexts and
patch files. Patches are preferably stored outside the repository.
[.gitignore:18–26](.gitignore) excludes editor scratch files and future
launcher metadata, not the actual host project. At
[.gitignore:28–41](.gitignore), common key/certificate/history patterns
are excluded. The negated .env.example pattern permits reviewed sample
configuration, not real secrets. Git does not ignore already tracked
files; the rules neither scan secrets nor define future workspace
import or export policy.

[.dockerignore:1–3](.dockerignore) deliberately excludes everything.
No Dockerfile or actual build context is defined in Phase 1. Phase 2
must replace or refine this safeguard alongside its explicit staging
mechanism. Do not confuse this file with .gitignore.

[.gitattributes:1–3](.gitattributes) sets text and eol=lf repository-wide.
Git normalizes text in the index and checks it out with LF; the
whitespace check reads the actual working-tree bytes independently.
A future binary or byte-exact fixture needs a specific -text rule.
The deliberate empty history seed files are not yet present; Phase 2
must add a narrow exception to both ignore and text rules for them.

[.editorconfig:1–24](.editorconfig) defines UTF-8, LF, final newline,
no trailing spaces, a 75-character target, four-space indentation for
Python and Bash (including named extensionless launchers), and
two-space YAML/TOML. EditorConfig alone cannot enforce exactly one
final LF; the checker supplies that missing validation.

[pyproject.toml:1–16](pyproject.toml) defines a virtual uv project:
requires-python restricts the interpreter to the 3.14 series without
freezing a Python patch. Empty runtime dependencies and package=false
mean uv manages the environment, but does not install a speculative
jail package. The dev dependency group pins Ruff and ty; uv's
required-version prevents silent tool version substitution.
[pyproject.toml:18–23](pyproject.toml) specifies py314 syntax and
75-column formatting. E4/E7/E9 catch import and syntax/statement
problems; F catches undefined/unused names, I sorts imports, and UP
checks modernization. Line length is a formatter target rather than
an E501 lint gate, in accordance with CONTRIBUTING.md. No ty
diagnostics are suppressed.

[uv.lock:1–22](uv.lock) records the generated lock schema, interpreter
range and exact dependency requirements. The subsequent package records
contain resolved source and wheel hashes. uv generated this file;
it was not constructed by hand. Use uv sync --locked so dependency
changes cannot silently rewrite the lock. See TESTING.md for pins.

### 4.2 Native development tool provisioning

The script is reviewed host-side code, not a component of the eventual
jail image. It installs three official executables in the ignored
.dev-tools/bin directory, independently of the offline check stage.

[scripts/install-dev-tools.sh:1–9](scripts/install-dev-tools.sh):

- The env shebang locates Bash. set -e exits on a failing simple
  command in the normal execution paths of this script, -u rejects
  use of unset variables, and pipefail makes pipeline failure visible
  even if its last command would otherwise succeed. These switches
  are not a substitute for explicit checks in more complex shell code.
- BASH_SOURCE[0] locates the script, dirname strips its filename and
  cd/pwd obtain the checkout root before switching to a staging
  directory. Quoting preserves paths with spaces; -- ends options.
- uname -s and -m check Linux and x86_64; unsupported platforms fail
  before any download or temporary directory is created.

[scripts/install-dev-tools.sh:11–21](scripts/install-dev-tools.sh):

- mktemp -d creates a private, randomly named temporary directory.
  The EXIT trap is registered immediately after creation. Its single
  quotes defer expansion of the quoted stage variable until trap
  execution. rm -rf targets only that generated directory, with --
  terminating options. The script never deletes the checkout or
  globally prunes anything. An uncatchable kill can leave this
  temporary directory behind; it may be cleaned up manually.
- download() takes a version-specific URL, expected digest and local
  destination name from the script itself. local scopes the variables.
  curl follows redirects, fails on HTTP errors, shows errors, retries
  transient failures twice and saves the result to the named file.
- printf emits the checksum format expected by sha256sum --check.
  A wrong digest exits nonzero; with -e and pipefail the script
  stops before extraction or installation. HTTPS verification is
  not disabled. No provider key is passed anywhere.

[scripts/install-dev-tools.sh:23–34](scripts/install-dev-tools.sh)
contains exact official release URLs and published SHA-256 values.
These were verified from GitHub API release asset digest fields, and
the actual downloaded bytes passed all three digest checks. The
URLs and hex digests are deliberately not wrapped inside tokens.

[scripts/install-dev-tools.sh:36–46](scripts/install-dev-tools.sh)
extracts only the expected executable members from the verified
xz/gzip archives (-x extract, -J xz, -z gzip, -f filename). The shfmt
release is the executable itself. Only after downloads, verification
and extraction does mkdir create the local bin path. install -m 0755
copies each executable with explicit executable permissions, without
sudo, overwriting prior versions in this dedicated path. The three
version commands display the actual installed binaries.

This is a trusted-checkout provisioning script, not an adversarial
filesystem transaction. An install failure after successful downloads
may leave mixed versions; rerun before checks. A separate package
manager or Go build would add toolchain/version differences or more
dependencies; fixed release binaries keep the initial CI/local paths
identical. Host provisioning network access is intentional and separate
from offline tests. Phase 2 will select image tools independently.

## 5. Python check driver walkthrough

### 5.1 Discover the current source tree

[scripts/check.py:10–23](scripts/check.py) resolves the script's own
path and identifies the project root and native tool location. Known
future extensionless Bash names are listed for formatting coverage;
this does not create those launchers. A set makes membership tests
straightforward.

The typed git() helper at
[scripts/check.py:26–34](scripts/check.py) uses subprocess.run with
an argument list, root as CWD, optional byte input, captured stdout,
and check=True. *args expands positional strings as separate argv
elements; no shell is created and filenames cannot become shell
commands. Nonzero Git status raises CalledProcessError, so missing
or invalid Git metadata is not silently interpreted as an empty tree.

The repository_files() function
([scripts/check.py:37–63](scripts/check.py)) uses Git itself:

- Lines [scripts/check.py:39–46](scripts/check.py): git ls-files --cached enumerates
  index entries (even before a first commit); --others lists
  untracked files; --exclude-standard excludes ignored untracked
  files. -z uses NUL rather than newline/quoted output. Filenames
  may contain tabs, spaces and even newlines, but not NUL.
- Lines [scripts/check.py:47–50](scripts/check.py): split the byte result at NUL,
  remove the empty terminator, deduplicate and sort for stable
  output. os.fsdecode uses the OS filename encoding; Path gives
  a relative path joined to the checkout root.
- Lines [scripts/check.py:51–62](scripts/check.py): reject symlink ancestors of
  tracked paths before lstat. lstat examines the entry itself rather
  than following a symlink. Skip removed index entries (including
  paths whose parent is now a regular file), symlinks, submodule
  directories and other nonregular entries. Unexpected OS failures
  propagate to the caller. This is a normal developer checkout,
  not a race-proof boundary against an adversarial process.

text_files() at [scripts/check.py:66–82](scripts/check.py) asks Git
for attributes of the entire list. It encodes paths back into the
filesystem byte representation and passes NUL-terminated input to
git check-attr -z --stdin text, avoiding shell quoting and an
oversized command line. The output consists of triples (filename,
attribute name, attribute value). Slice strides of three select
the respective columns; zip(strict=True) ensures equal lengths.
Only the literal value unset (Git -text) exempts content. Unspecified
or set text is checked, so new binary data cannot silently escape
the policy by having unusual contents or a filename extension.

### 5.2 Validate file contents, not just added lines

whitespace_errors() ([scripts/check.py:85–103](scripts/check.py))
operates on bytes read in binary mode. Opening with text-mode universal
newline handling would hide CRLF, which is itself a violation.

- Lines [scripts/check.py:87–95](scripts/check.py): attempt UTF-8 decoding for
  validation and accumulate an error on UnicodeDecodeError. Reject
  carriage returns (including CRLF).
- Lines [scripts/check.py:96–98](scripts/check.py): split raw bytes at LF, number
  from one with enumerate, and reject lines ending in ASCII space
  or tab. This catches both ordinary and whitespace-only lines.
  It does not strip useful leading indentation.
- Lines [scripts/check.py:99–103](scripts/check.py): require an LF at EOF and reject
  two consecutive final LFs. Interior blank lines are allowed.
  A zero-byte ordinary text file fails; byte-exact exceptions are
  explicit. Return diagnostic strings rather than altering data.

check_whitespace() ([scripts/check.py:106–116](scripts/check.py))
iterates all selected text paths, obtains actual bytes and emits every
violation with a safely represented filename to stderr. The boolean
result indicates success; a clean run reports the number of examined
files. This detects old and new violations that a diff-only check
would miss. It does not normalize automatically, mutate files or
follow an ignored generated directory.

### 5.3 Discover shell files and run tools

is_shell_file() ([scripts/check.py:119–134](scripts/check.py))
recognizes .sh and .bash as well as named defaults/launchers, then
looks for a conventional #! interpreter in the first line.
rsplit(b"/", 1)[-1] extracts the basename of the interpreter. A
direct bash/sh interpreter or an env invocation with optional -S
is recognized; a Python shebang or ordinary prose is not. The
project initially uses Bash as its shell dialect. If an unusual
shebang or a different dialect is introduced, update the discovery
and formatting policy rather than assuming that every possible
env option combination is recognized.

shell_files() at [scripts/check.py:137–145](scripts/check.py) reads
only up to 4096 bytes of the first line of each selected file and
returns ./-prefixed relative names. The prefix protects filenames
such as -launcher from being interpreted as tool options. Both
ShellCheck and shfmt receive identical lists as argument arrays.

run() at [scripts/check.py:148–155](scripts/check.py) prints each
actual argv and calls subprocess.run with check=False: expected
tool failures are converted to a boolean rather than exceptions
flowing out and stopping all checks. An OS error (such as a missing
tool) also produces a diagnostic and false result. This helper is
intended for trusted repository tools, with no credential arguments.

main() at [scripts/check.py:158–224](scripts/check.py) parses two
mutually exclusive modes with argparse. The whitespace-only mode is
nonmutating and requires no native tools. The format-shell mode is
the only writing mode; shfmt -w updates discovered files. The normal
path uses -d (diff/check) instead. The -ln bash, -i 4 and -ci flags
specify Bash syntax, four-space indentation and case indentation.

Lines [scripts/check.py:180–208](scripts/check.py) build the check list. sys.executable
uses the executing uv environment for Ruff, ty and unittest modules,
rather than locating an unrelated copy on PATH. Native executables
have checkout-specific absolute paths. If no shell file exists,
print that fact; otherwise both native shell tools are required.
Lines [scripts/check.py:209–217](scripts/check.py) run actionlint with the pinned
ShellCheck path to also validate inline shell steps. The generator
passed to results.extend executes each command, even if a previous
command failed. all(results) determines the final exit code after
all attempts. OS and Git errors abort selection with exit 1;
sys.exit(main()) propagates that result to Bash and CI.

## 6. CI workflow

[.github/workflows/ci.yaml:1–13](.github/workflows/ci.yaml) runs on
push and pull_request, with read-only repository permissions, a
Linux Ubuntu 26.04 runner and a bounded job timeout. Line 12 uses
the explicit ubuntu-26.04 label rather than ubuntu-latest, avoiding
an implicit future distribution upgrade. GitHub documents this
generally available x64 runner at:
https://docs.github.com/en/actions/reference/runners/github-hosted-runners

Matching the intended host distribution reduces environment
differences for future integration tests. The runner is a GitHub VM,
not the Ubuntu 26.04 jail container. Its kernel, Docker version and
security configuration may differ from the target workstation.
The runner label is not a frozen OS image.

### 6.1. Issue: actionlint compatibility with Ubuntu 26.04

The pinned actionlint 1.7.12 rejects ubuntu-26.04 because its built-in
runner label list predates the generally available runner. An initial
check reproduced this diagnostic. As of the Phase 1 review the related
upstream issue and proposed fix remain open:
https://github.com/rhysd/actionlint/issues/682
https://github.com/rhysd/actionlint/pull/743

The first review patch used a path-specific regular-expression filter
for that diagnostic. After discussion, the human approved replacing
the filter with an explicit additional label instead.

[.github/actionlint.yaml:1–7](.github/actionlint.yaml) registers the
exact ubuntu-26.04 label via self-hosted-runner.labels, documented at:
https://github.com/rhysd/actionlint/blob/v1.7.12/docs/config.md

Lines 1–4 explain the temporary compatibility workaround. At lines
5–7 the YAML mapping configures actionlint's custom label list. This
does not declare a self-hosted GitHub runner: GitHub still uses the
runs-on setting in the workflow. The registered label is accepted
repository-wide, rather than filtering a named error in one file.
Unknown labels remain checked. The custom label does not acquire the
built-in OS and architecture compatibility knowledge of a natively
recognized label. This is adequate for our single-label workflow.

Only ubuntu-26.04 is registered; ubuntu-26.04-arm is intentionally
omitted because native tool provisioning is Linux x86_64 only.

An actively maintained alternative fork, kjanat/actionlint, supports
the new runner natively and published v1.17.1 on 2026-11-09:
https://github.com/kjanat/actionlint/releases/tag/v1.17.1
Switching publishers and lint behavior requires a separate deliberate
toolchain review, including release integrity and regression checks.
Retain official actionlint 1.7.12 for this increment, and remove the
temporary registration when a reviewed version recognizes the label.
No version pins or workflow runner settings changed in this correction.

### 6.2. Workflow actions and provisioning

[.github/workflows/ci.yaml:14–23](.github/workflows/ci.yaml) pins
checkout and setup-uv by full commit SHA. GitHub API tag ref queries
confirmed both direct commit values; the setup-uv action metadata
was also read at its pinned revision. Checkout's persist-credentials
false avoids leaving the checkout token configured for later Git
commands; setup-uv supplies exact uv 0.13.15 and disables caching.
See TESTING.md for the API references and native tool version evidence.

[.github/workflows/ci.yaml:24–31](.github/workflows/ci.yaml) first
provisions Python and locked environment, then the native tools,
then invokes the same offline check driver as the local instructions.
No Docker daemon, secret, privileged setup or provider endpoint is
needed. The workflow's provisioning steps are network-dependent.
No GitHub-hosted job was executed in this session.

## 7. Regression tests and fixture design

The tests use unittest (stdlib), no network, no actual Docker calls
and no developer credentials. The following behavior groups are covered. Test code is not merely a collection of mocked assertions.

### 7.1 Byte-level whitespace

WhitespaceTests at [tests/test_check.py:22–60](tests/test_check.py)
supplies byte literals (and UTF-8 encoding of an accented character).
It checks:

- Correct UTF-8 and normal interior whitespace (25–29).
- Exact line-number diagnostics for trailing spaces, tabs and a
  whitespace-only line (31–39).
- Missing LF, including a zero-byte file (41–44), and excess final
  blank lines (46–49).
- CRLF and standalone CR (51–57); malformed UTF-8 (59–60).

These cases exercise the byte validator directly and use subTest
to preserve diagnosis for individual related inputs.

### 7.2 Git metadata and file selection

RepositoryTests.setUp() at
[tests/test_check.py:63–88](tests/test_check.py) creates a disposable
real Git directory with git init -q --template=, so no commit,
identity or hook template is required. addCleanup registers automatic
removal. The fixture explicitly ignores an ignored directory and
marks fixture.bin -text. The helper write() creates parent directories
and writes exact bytes, without newline transformations.

- [tests/test_check.py:90–106](tests/test_check.py): stage one file,
  create a second without staging, force-stage an ignored file,
  and leave another ignored file untracked. The exact result must
  include tracked ignored content and new nonignored content, but
  not the untracked ignored one. This catches the common mistake
  of relying only on git diff or only on file globbing.
- [tests/test_check.py:108–115](tests/test_check.py): create a real
  filename with newline, tab and space, then pass through Git
  attribute discovery. This exercises NUL delimiters instead of
  assuming visually simple filenames.
- [tests/test_check.py:117–121](tests/test_check.py): stage then
  delete a file; it must no longer be inspected.
- [tests/test_check.py:123–137](tests/test_check.py): stage a file
  and replace its parent directory with a symlink to a separate
  temporary directory. A direct symlink is also created. Both must
  be absent from discovery even though Git has a stale index entry.
- [tests/test_check.py:139–156](tests/test_check.py): create a
  byte-exact excluded fixture and invalid ordinary text. Capture
  stderr, assert failure and correct attribution, and verify both
  files retain exact original bytes. Fix only the ordinary test
  file and confirm the result becomes successful.
- [tests/test_check.py:158–176](tests/test_check.py): verify
  extensionless and hidden shell files, a name beginning with a
  dash and a conventional .sh file. Python and ignored shell
  files must not be included. All discovered arguments have ./.

### 7.3 Shell recognition and process error propagation

ShellAndCommandTests at [tests/test_check.py:179–221](tests/test_check.py)
checks direct Bash/sh and env shebangs (182–190), non-shell content
(192–195) and explicit extensionless names (197–200). A real Python
subprocess exits with success and status 7 (202–211), verifying
run() reports process outcomes. A nonexistent executable (213–221)
must return false with a diagnostic rather than falsely pass.

### 7.4 Native installer failure paths

InstallerTests at [tests/test_install_dev_tools.py:17–90](tests/test_install_dev_tools.py)
executes the real Bash provisioning code in a temporary stand-in
checkout. The fixture (20–41) copies the script, creates a fake
command directory and private TMPDIR, and prepends those commands to
PATH. Fake uname selects a deterministic Linux x86_64 branch. The
fake commands contain synthetic data only.

At [tests/test_install_dev_tools.py:43–60](tests/test_install_dev_tools.py),
fake_command writes an executable shell script; invoke starts Bash
with the scoped environment, captures diagnostics and preserves
return status. assert_no_installation checks both the absence of
.dev-tools and the empty temporary staging parent after failure.

- [tests/test_install_dev_tools.py:62–66](tests/test_install_dev_tools.py):
  fake curl returns 22 (HTTP error). The failure propagates and
  the staging directory is removed.
- [tests/test_install_dev_tools.py:68–79](tests/test_install_dev_tools.py):
  fake curl recognizes the --output argument and writes deliberately
  corrupted bytes. The *real* sha256sum validates and rejects the
  artifact. The test asserts failure and cleanup, establishing that
  extraction/installation was not attempted.
- [tests/test_install_dev_tools.py:81–90](tests/test_install_dev_tools.py):
  fake uname reports aarch64; the platform guard returns its expected
  failure before fake curl (which would return 99) is invoked.

The successful path was additionally exercised during actual developer
tool provisioning; no network is required by these routine tests.

## 8. Commands executed and outcomes

Environment: Debian GNU/Linux 13, Linux x86_64, Git 2.56.1, initially
Python 3.12/3.13 available. Installed uv-managed CPython 3.14.11.
uv 0.13.15 was already available. This is not the future target
Docker Engine environment.

| Command | Actual result |
| --- | --- |
| uv lock --python 3.14 --no-python-downloads | Initially failed: 3.14 absent |
| uv python install 3.14 | Passed; installed 3.14.11 |
| uv lock --python 3.14 | Passed; resolved three packages including the virtual project |
| uv sync --locked | Passed; installed Ruff 0.16.10 and ty 0.0.109 |
| uv lock --check --offline | Passed; lockfile current |
| uv sync --locked --offline | Passed; already synchronized |
| bash scripts/install-dev-tools.sh | Passed; all three SHA-256 checks and version commands |
| uv run --offline --no-sync ruff check --fix . | Passed after import order fix |
| uv run --offline --no-sync ruff format . | Passed; reformatted source files |
| uv run --offline --no-sync python scripts/check.py --format-shell | Passed |
| uv run --offline --no-sync python scripts/check.py | Passed: 20 tests, all static and whitespace checks |

uv reported a harmless hardlink-to-copy fallback because its cache
and environment are on different filesystems; installation succeeded.
Native versions printed ShellCheck 0.12.0, shfmt 3.15.0 and actionlint
1.7.12. Verified Python, Ruff and ty with their version commands.
GitHub release metadata verified direct action refs and asset hashes;
the lockfile came from uv's resolver and PyPI, not assumed versions.

The full check run uses the offline/no-sync switches and makes no
provisioning requests. Its Ruff lint, Ruff formatting, ty, unittest,
ShellCheck, shfmt and actionlint checks all returned zero. No tests
were skipped or failed in the final run. The suite contains 20 tests;
some tests use multiple subtests. The hosted workflow was not run.
No kernel-level network isolation is claimed for the test environment.
No actual Docker or live service tests apply to this increment.
The final archive was checked for exact file contents and executable
mode, extracted into a fresh directory, and its Git staging checks and
full offline checks were repeated using the locked environment and
previously verified native binaries.

First Phase 1 review correction (2026-12-21): changed the workflow runner,
added the narrow actionlint configuration and updated MAP.md,
TESTING.md and this document. The prior scratch environment's
managed Python interpreter was missing; reprovisioned Python 3.14.11
and synchronized the locked dependencies. The initial checker run
passed every check except actionlint's stale runner-label diagnostic.
After adding the configuration, repeated the full local offline
checker successfully (20 tests). A deliberate invalid runner label
still fails actionlint.
Verified the unified diff with GNU patch against a fresh extraction
of the original Phase 1 ZIP. The modified hosted runner remains
untested on GitHub Actions. COMMIT.md remains the proposed initial
repository commit, including this correction.

Second Phase 1 review correction (2026-12-21): replaced the diagnostic
filter with exact custom-label registration and added the Issues
index convention in CONTRIBUTING.md. Reprovisioned Python 3.14.11
with uv python install 3.14 and synchronized via uv sync --locked.
The full local offline checker passed all 20 tests and static checks.
In a temporary Git repository, actionlint 1.7.12 accepted the unchanged
ubuntu-26.04 workflow and rejected both ubuntu-26.04-arm and the
nonexistent ubuntu-26.99 runner labels. Verified the unified diff
with GNU patch against the Phase 1 tree after the first review patch.
Hosted CI remains unverified. COMMIT.md still describes the proposed
initial repository commit.

## 9. Security, limitations and future decisions

The only delivered safeguards are ordinary repository hygiene and
developer tool verification. Read SECURITY.md before running code.
In particular, Git ignore is not a secret scanner, whitespace checking
is not a security boundary, and provisioning requires trusted release
publishers and host-side tools. The check driver assumes a stable
checkout and has no concurrent path-swap defenses. The initial
installer supports Linux x86_64 only; it does not guarantee an atomic
replacement of all native tools if interrupted during installation.

No runtime choices from DESIGN.md Section 14 have been resolved by
this increment, including actual image software and UID/GID, copied
workspace semantics, registry durability, permission/ACL restoration,
session admission, dynamic network policy, service authorization,
retrieval, maintenance and Codex flags. The project's Bash-vs-Python
runtime architecture remains undecided. Phase 1 uses both solely for
development infrastructure.

## 10. Review and acceptance

1. Extract into a new directory and review the source and this file.
   Compare DESIGN.md and CONTRIBUTING.md to the authoritative Phase 0
   documents, and review the scoped MAP.md changes.
2. Initialize Git as described in README.md and provision the pinned
   tools. Run the exact full checker command in TESTING.md. Expect
   20 passing tests, no diagnostic failures, and a zero exit status.
3. Run git diff --check and git diff --cached --check after staging
   reviewed files. Inspect the staged tree; nothing generated or
   secret should be included.
4. Review COMMIT.md and create the first commit locally. Verify the
   GitHub Actions workflow on the intended repository. The hosted
   CI execution and target workstation review remain unverified.
5. Establish shared-baseline only after agreement on the initial
   reviewed tree. Send any review modifications as a patch or
   updated authoritative snapshot. Do not start Phase 2 until
   Phase 1 is accepted.

The archive is an initial source delivery, not a Git patch. There is
no shared commit or tree ID yet; the human creates the initial commit.
