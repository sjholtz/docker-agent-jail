# Contributing to Docker Agent Jail

**Baseline:** Phase 0 — development standards, 2026-12-19.

These standards apply to human and AI-assisted development of Docker
Agent Jail. The primary objective is understandable, maintainable,
reviewable code, not merely a working implementation. Read `DESIGN.md`
and `MAP.md` before beginning a development increment.

## 1. Development methodology

Work in small, explicitly scoped increments tied to the development
phases. Do not silently implement unrelated features, resolve a major
open design choice, or weaken a security restriction for convenience.
When a choice is needed, explain its rationale, alternatives, and
consequences. Keep deferred features deferred unless an encountered
problem or a newly approved requirement justifies them.

The human should be able to understand all code proposed by the AI,
including tricky language constructs, external command options,
filesystem operations, security mechanisms, and error recovery. Code
that passes tests but cannot be explained adequately is not ready for
acceptance.

For every increment:

1. Identify the agreed baseline and inspect the actual current files.
2. Identify the phase/subphase and intended scope in `MAP.md`.
3. Implement the change while preserving existing accepted behavior,
   comments, tests, and locally developed modifications.
4. Add or update regression tests, including failures and security
   boundaries where relevant.
5. Run applicable formatters, linters, type checks and tests.
6. Update design, operational documentation, and phase status.
7. Explain the implementation in `DISCUSSION.md`, using accurate source
   links and line numbers from the final formatted files.
8. Provide `COMMIT.md` and a reviewable ZIP or Git patch. A Git patch is
   preferred when possible.
9. Have the human review, run additional tests, and accept or revise the
   increment. Incorporate returned changes before continuing.
10. Establish the next shared baseline only after synchronization.

Do not infer the current codebase from conversation memory. Use the
latest authoritative snapshot and all accepted patches. If the baseline
cannot be recovered or is uncertain, request a fresh complete archive
rather than reconstructing files by guesswork.

## 2. Required development documents

All of the following documents belong in the version-controlled project.
The initial Phase 0 delivery contains `DESIGN.md`, `MAP.md`, and this
file; add `DISCUSSION.md` and `COMMIT.md` with the first implementation.

| Document | Purpose | Update policy |
| --- | --- | --- |
| `DESIGN.md` | Architecture, requirements, rationale, security model, open choices | Maintain cumulatively |
| `MAP.md` | Phases, subphases, current scope, acceptance and remaining work | Every increment; cumulative |
| `DISCUSSION.md` | Detailed explanation of current changes and their tests | Replace/update each increment |
| `COMMIT.md` | Ready-to-use Git commit message for current changes | Replace/update each increment |
| `CONTRIBUTING.md` | Development and synchronization conventions | When procedures change |
| `README.md` | Installation, usage, options, troubleshooting | As functionality evolves |
| `SECURITY.md` | Actual guarantees, assumptions, limitations, recovery | As design and tests evolve |
| `TESTING.md` | Reproducible tests, expected results, manual procedures | As tests evolve |

Retain the previous versions of increment-specific documents in Git
history instead of appending every discussion to one growing file.
Do not erase a design requirement just because its implementation is
not yet available. Distinguish planned, implemented, tested, and human
accepted functionality.

### 2.1. MAP.md

For the current increment, record the phase/subphase, tasks completed,
remaining work, dependencies, relevant acceptance criteria, and any
approved deviations from the plan. Record partial completion honestly.
A passing unit test is not proof that a real Docker security boundary
works; specify where verification is outstanding.

### 2.2. DISCUSSION.md

This is an implementation walkthrough, not merely a changelog. Suggested
structure (adapt the headings to the scope):

```markdown
# Development Discussion

## 1. Objectives and phase/subphase
## 2. Baseline and changed files
## 3. Issues
## 4. Architectural overview, decisions and alternatives
## 5. Implementation walkthrough (module purpose, flow, then details)
## 6. Security considerations
## 7. Error handling, recovery and edge cases
## 8. Regression and integration tests
## 9. Commands executed and actual results
## 10. Known limitations and outstanding work
## 11. Instructions for review and acceptance
```

Include an Issues index after the baseline and changed-file summary.
List each substantive issue encountered during the increment in a
very short entry, with a clickable relative link to DISCUSSION.md
and the exact line number of its detailed treatment later in that
document. Keep the explanation, alternatives, resolution and remaining
limitations in the relevant walkthrough, not in the index. Refresh the
line references after final formatting. If no such issues arose, state
that briefly.

Walk through the implementation from the highest-level picture to the
details. The reading order must build the human's understanding, not
merely follow the order of definitions in the source files.

1. Project/phase overview: explain the functionality in the larger
   architecture, why it is needed, the participating modules, their
   relationships and the overall control and data flow. Identify the
   trust boundaries and the relevant design constraints. Use a simple
   diagram where that clarifies a workflow or a handoff.
2. Module overview: before the detailed walkthrough of each module,
   explain its responsibilities and why it exists. Identify whether it
   is a user-invoked executable, an imported implementation module,
   both, or a configuration/recipe consumed by another component.
   Explain who invokes or consumes it, how to invoke it (required
   arguments, options, defaults, prerequisites and outputs), what it
   calls or supplies, and the problems it must solve. Link to its
   entry points, callers and consumers.
3. Functional decomposition: describe how the module's major
   responsibilities are divided among its functions, classes and
   supporting utilities. Follow the logical execution order, even if
   the source defines helpers before their callers. Explain who calls
   each function, why it is needed, what it receives and produces, and
   where shared utilities are reused. Link both the function definitions
   and relevant call sites, using the final source line numbers.
4. Implementation details: only after establishing this conceptual map,
   explain the code blocks, language features, non-obvious choices,
   failure paths and security constraints. Relate them back to the
   responsibilities just described. For straightforward code, a short
   explanation is sufficient; for tricky code, provide a detailed
   walkthrough.

Apply the same top-down approach to tests: explain what assurance the
test module provides, its relationship to the real implementation, the
test entry points and fixtures, then the individual cases. Distinguish
real operations from simulated components. Avoid duplicating the same
overview for trivial files; group tightly related files when their
relationship is clearer that way. A list of descriptions of isolated
functions is not a substitute for the conceptual map.

Explain straightforward code by purpose and relationship to the rest of
the project. For tricky code, explain it line by line or by small logical
blocks. Cover why a construct was selected, how it works, how arguments
and data flow, which invariants it maintains, and how errors are handled.
Explain unfamiliar Bash, Python, Docker, Git, and OS features when they
are central to the change. Discuss alternatives when their trade-offs
matter. Security-sensitive paths deserve especially detailed treatment.

Include exact line numbers or ranges in clickable relative Markdown
links to the **resulting current source files**, not the baseline prior
to application. Use link text containing the filename and line number;
link to the actual file without requiring a special line-jump extension.
For example (illustrative only):

```markdown
See [scripts/registry.py:56](scripts/registry.py), `write_registry()`.

Lines [scripts/registry.py:56–62](scripts/registry.py) create the
staging file in the same directory as the registry. This placement ...

Lines [scripts/registry.py:64–79](scripts/registry.py) serialize,
flush, and replace the registry ...

The failure path is exercised by
[tests/test_registry.py:90–110](tests/test_registry.py).
```

Include function/class names alongside line references so the human can
still locate code after making local edits. Use the same convention for
regression tests, shell scripts, and relevant configuration. Verify all
links and line ranges after final formatting and before delivery.

In Emacs, the reader can open the linked file and use `M-g g` (or
`M-x goto-line`) to visit the specified line. No Emacs-specific link
syntax or editor dependency is required.

For tests, report the actual command, environment, outcome and count
where available. Distinguish executed, passed, failed, skipped, and not
run. Explain blockers and what the human should test locally. Do not
claim that CI ran successfully if only the workflow was written or
local commands were executed.

### 2.3. COMMIT.md

Use a plain Git commit message with a concise imperative subject, a
blank line, and an optional explanatory body. Do not wrap it in a
Markdown code fence or add a heading such as `# Commit message`.
Wrap prose at 75 characters or fewer where practical (a short subject
is preferred). Explain the actual changes, not planned work.

Illustrative content:

```text
Implement persistent project identity and registry

- Generate cryptographically secure 256-bit project identifiers.
- Validate full identifiers before reusing labeled Docker volumes.
- Detect project relocation and duplicate identities.
- Add regression tests for interrupted registry updates.
```

After review and staging, the human can use the file directly:

```bash
git commit -F COMMIT.md
```

Do not commit on the human's behalf as part of a normal patch delivery.
The supplied message is a proposal and may be edited locally.

## 3. Code readability and commenting

Comments are part of the codebase. Preserve existing comments unless
the code or behavior they document is removed; if a comment no longer
matches the code, revise it rather than casually deleting it. Preserve
relevant comments when moving or refactoring code. Avoid unrelated
comment cleanup in an otherwise focused patch.

Provide enough useful comments that, after reading `DISCUSSION.md`,
the human can recognize the important implementation details from
reading the code alone. Comments should explain intent, invariants,
non-obvious constructs, security implications, recovery ordering, and
workaround rationale. Do not simply restate each obvious statement.

For example:

```python
# Replace the registry atomically so readers cannot observe a
# partially written JSON document.
os.replace(temporary_path, registry_path)
```

The discussion should explain the limits of that guarantee: atomic
replacement is not the same as persistence after a power loss. The
comment should remain accurate if the implementation changes.

Document public functions and non-obvious internal interfaces. Name
variables and functions clearly. Prefer straightforward, typed code over
clever abstractions or unexplained shell pipelines. Avoid unnecessary
frameworks. Justify external dependencies and privileged operations.

Security-specific conventions:

- Explain the trust boundary and the failure mode being prevented.
- Do not use `eval`, shell interpolation, or unchecked paths to execute
  user/agent-supplied data. Use argument arrays or equivalent safe APIs.
- Validate externally supplied configuration, filesystem metadata,
  registry data, Docker inspection results and command return codes.
- Do not handle secrets as ordinary debug output or test fixtures.
- Document crash-recovery ordering, locking and durability assumptions.
- Prefer narrowly scoped operations and fail-closed behavior to broad
  fallback permissions. Never make a safety test pass by disabling the
  restriction that it is intended to verify.

## 4. Formatting and typing

### 4.1. Line length and editor conventions

Use a 75-character fill-column/formatting target. Wrap prose, comments,
and docstrings at approximately 75 characters. Do not introduce awkward
or incorrect code solely to fit unbreakable paths, URLs, generated data,
command syntax or long literals. Keep exceptions minimal and clear.

Ruff configuration in `pyproject.toml`:

```toml
[tool.ruff]
line-length = 75
```

Ruff formatting is a target, not an absolute length guarantee. It does
not reflow every comment, docstring or string. Configure lint rules
intentionally rather than assuming line-length enforcement is automatic.

Initial `.editorconfig` convention (refine as file types are added):

```ini
root = true

[*]
charset = utf-8
end_of_line = lf
insert_final_newline = true
trim_trailing_whitespace = true
max_line_length = 75

[*.py]
indent_style = space
indent_size = 4

[*.sh]
indent_style = space
indent_size = 4
```

Use four-space indentation for Python and Bash. Extensionless launchers,
`.bashrc`, YAML workflows and other special file types need appropriate
explicit formatting rules or documented exceptions. The final shfmt flags
and ShellCheck configuration should match CI exactly.

The following whitespace rules apply to all repository text files,
including source, documentation, configuration, tests and scripts:

- Remove trailing spaces and tabs from every line. Interior blank lines
  must contain no whitespace.
- End every text file with exactly one LF newline character. Remove all
  extra newlines and blank lines at the end of the file.
- Do not use trailing spaces for Markdown hard breaks. Use ordinary
  paragraphs or explicit Markdown hard-break syntax without trailing
  whitespace (a backslash at the end of the line).
- Do not normalize binary files or intentionally byte-exact test data
  as ordinary text. Generate Git patches from the normalized source;
  do not trim the patch itself, since whitespace can be part of its
  required context or deleted lines.

Apply these rules before generating patches or committing changes.
Preserve meaningful interior indentation and blank lines. If whitespace
cleanup of a shared baseline is needed, coordinate it before generating
subsequent patches rather than silently changing the baseline.

An optional Emacs setting is `(setq fill-column 75)`. Emacs, Magit, and
any particular editor setup are not dependencies of the project.

### 4.2. Python typing and quality

Target Python 3.14. Use explicit argument/return annotations, typed
collections, `pathlib.Path`, and type narrowing for optional or external
values. Use dataclasses and `TypedDict` when they clarify structured
interfaces. Validate JSON/TOML and subprocess results at the boundary;
annotations alone do not validate external data.

Avoid unjustified `Any`, casts, type-ignore comments, and disabling
checks to make a diagnostic disappear. Where a suppression is genuinely
required, scope it narrowly, explain why, and preserve the rationale in
the code or discussion. All new and changed Python code must pass the
configured `ty` checks.

When using `subprocess.run`, choose and handle `check` deliberately;
use argument lists instead of `shell=True` unless there is a documented
reason. Type and validate outputs before relying on them. Use meaningful
exceptions or error codes and test failure paths.

## 5. Development tools and CI

Use uv for host Python development environment and dependency management.
Pin Ruff and ty explicitly (e.g. `==` constraints once versions are
selected) and commit `uv.lock`. Keep local and CI versions synchronized;
do not install a different unpinned version in CI. Select actual tool
and GitHub Actions versions during Phase 1, verify pin references, and
record them. Prefer pinned action commit SHAs for reproducibility and
supply-chain review.

Initial tool responsibilities:

| Tool | Responsibility |
| --- | --- |
| uv | Locked Python environment and development dependencies |
| Ruff | Python lint and format |
| ty | Python static type checking |
| unittest | Offline regression and integration test harnesses |
| ShellCheck | Bash/static shell analysis |
| shfmt | Shell formatting |
| actionlint | GitHub Actions workflow validation |

Example local Python commands, once Phase 1 configuration exists:

```bash
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run ty check
uv run python -m unittest discover -s tests -v
```

These are intended acceptance commands; they have not been run against a
Phase 0 codebase. Phase 1 should specify shell-file discovery, formatter
flags, and exact CI-equivalent commands, including extensionless scripts.
Avoid overly broad lint exclusions; document necessary exceptions.
After provisioning dependencies, use offline operation for the offline
suite where practical (e.g. `uv run --offline --no-sync ...`). Dependency
provisioning itself may need network access and is a separate step.

Before delivery, run applicable formatters, then the static and regression
checks, and only then finalize `DISCUSSION.md` source line references.
Normalize whitespace in the final documentation as well, then verify
all delivered text files, including new files. Phase 1 must provide a
repository-wide whitespace check for local use and CI. It must detect
trailing whitespace, missing final LF and extra blank lines at EOF.
Use `git diff --check` and `git diff --cached --check` as supplementary
patch checks; neither enforces every whole-file rule above.
Report if a tool is not available, rather than silently skipping its
check or claiming it passed.

## 6. Test design and acceptance

Write offline regression tests with each implementation increment, using
`unittest`, temporary directories and appropriately scoped mocks. Cover
normal behavior, invalid input, interrupted operations, races that can
be simulated, and regression cases from previous failures. Test the
actual boundary behavior, not only whether a mocked command was called.

Separate offline tests from real-Docker integration tests. Offline test
execution must not require the daemon, root, internet or provider keys
once its dependencies are installed. Real Docker tests should use
isolated temporary projects, uniquely named and labeled resources,
controlled mock services and synthetic credentials. Use only targeted
cleanup of resources created by that test. Never globally prune Docker
resources as part of a test suite.

Host firewall and network-enforcement tests require an appropriate
Linux environment. Do not modify the developer's production firewall
without explicit authorization. Exercise negative IPv4/IPv6/DNS/host
service cases and revocation with real test connections. Live Ollama or
remote provider tests are opt-in; never incur API charges or use real
credentials as part of ordinary CI.

Be sure tests are well commented like any other part of the codebase.

For every increment, include in `DISCUSSION.md`:

- The tests added/changed and the behavior they verify, with source
  links and exact line numbers.
- Commands actually executed, tool versions/environment where relevant,
  results, failures, skips and blockers.
- Any manual acceptance instructions and expected results for the human.
- Security assumptions not yet verified in the actual target environment.
- Detailed description of how the test code works, why it is needed, how a
  testing harness supplies initial state and why that initial state is
  adequate.

No phase is accepted solely because the AI says it works. Human review
and the applicable checks must establish the new baseline.

## 7. Shared baseline and patch format

Use plain Git diff patches rather than mailbox patches (`git format-patch`)
for incremental development exchanges. They include file content changes,
additions/deletions, executable-bit changes, symlink representation,
and binary changes when generated with the appropriate options.
Git does not record all filesystem metadata (e.g. ACLs, ownership or
empty directories); add such details explicitly if a delivery needs them.

The codebase itself, not conversational memory, is the source of truth.
The initial Phase 1 delivery is a complete ZIP, since there is not yet a
shared repository. The first local commit becomes the starting baseline
once both sides agree on its contents. Later exchanges use patches.

Keep a local synchronization tag named `shared-baseline`. It represents
the last code tree known to be shared, not necessarily the newest local
commit. Commit IDs may differ between independently initialized repos;
identical content and paths are required for a patch to apply. Record
commit and tree identifiers when available; do not claim independently
created commits are identical just because their files are.

Create the tag after accepting the initial shared version:

```bash
git tag shared-baseline HEAD
```

Move it only after successful synchronization and agreement on the new
baseline (after committing the accepted changes locally):

```bash
git tag -f shared-baseline HEAD
```

Keep this tag local unless explicitly needed elsewhere. Do not move it
merely because an outgoing patch was generated. Do not force-update a
public release tag as part of this workflow.

### 7.1. Deliverable contents

Each incoming/outgoing implementation patch should carry all relevant
source, documentation, tests, configuration and lockfile changes,
including `MAP.md`, `DISCUSSION.md` and `COMMIT.md` for AI-delivered
increments. Include an explanation of the baseline, scope, tested and
untested behavior, special application instructions, and limitations.

Use descriptive increment-specific names, for example:

```text
docker-agent-jail-phase-01-01.patch
docker-agent-jail-phase-02-01.patch
docker-agent-jail-phase-02-02.patch
```
where the first pair of digits represents the phase number from the
`MAP.md` documentation, and the second pair of digits is the patch number
within that phase.

Store patch files outside the repository or in an explicitly ignored
location to avoid including them in future patches. Never transfer real
credentials, private CA material, user history, generated caches, or
unrelated host project files.

## 8. Git CLI patch exchange

All commands below assume the repository root and a patch stored in its
parent directory. Adjust the filename and path as needed.

### 8.1. Generating a patch to send to the collaborator

Inspect the current repository:

```bash
git status --short --untracked-files=all
git rev-parse shared-baseline
git rev-parse 'shared-baseline^{tree}'
```

For new files that should be included, add intent-to-add explicitly:

```bash
git add -N -- path/to/new-file
```

After verifying all untracked files are intended, `git add -N .` is a
convenient alternative. `-N` makes new files visible to `git diff`
without staging their contents. Do not add ignored secrets or unrelated
files, and do not force-add files simply to include everything.

Generate the cumulative difference between the shared baseline and
current working tree, including committed and uncommitted modifications:

```bash
git diff --binary --full-index shared-baseline -- \
    > ../docker-agent-jail.patch
```

`--binary` includes binary patch data; `--full-index` includes full
blob IDs. `--` terminates revision/options parsing before path arguments.
No second revision is given, so the comparison includes the current
working tree. Only files known to Git are included; intent-to-add or
staging is needed for intended new untracked files. Save any modified
editor buffers before generating the patch.

If changes are already committed and only committed changes should be
included, use:

```bash
git diff --binary --full-index shared-baseline HEAD -- \
    > ../docker-agent-jail.patch
```

For changes since the current commit rather than a shared tag, use
`HEAD` as the single baseline argument. Prefer the shared tag for
ongoing collaboration. If local diff drivers or external diff helpers
modify output, use Git's native patch output (e.g. `--no-ext-diff` and
`--no-textconv`) and verify applicability; do not send display-only diffs.

Inspect the resulting patch before uploading:

```bash
git apply --stat ../docker-agent-jail.patch
git apply --summary ../docker-agent-jail.patch
less ../docker-agent-jail.patch
```

A stat or summary is not a secret scan. Review actual content, including
binary additions and file metadata. Send the patch along with the
baseline identifier and relevant test results; mention any files or
changes intentionally excluded.

### 8.2. Receiving and applying a patch

Begin from the agreed baseline with a clean working tree and saved
editor buffers. Commit or otherwise safely preserve local work before
application; do not discard it just to make a patch apply.

```bash
git status --short
git rev-parse HEAD
git rev-parse 'HEAD^{tree}'
git apply --stat ../docker-agent-jail.patch
git apply --summary ../docker-agent-jail.patch
```

Read the incoming patch and verify it has the expected scope. Then:

```bash
git apply --check ../docker-agent-jail.patch
```

A successful check normally produces no output and exits zero. It
verifies applicability against the current working tree, not overall
code correctness, security, or baseline identity. If it fails, stop.

Apply the patch only after the check succeeds:

```bash
git apply ../docker-agent-jail.patch
```

Without `--index`, `--cached`, or `--3way`, the patch changes the working
tree without staging or committing the result. This allows independent
review and acceptance.

Review the resulting files:

```bash
git status --short --untracked-files=all
git diff
git diff --check
```

New untracked files are not shown by ordinary `git diff`. Inspect them
explicitly or use intent-to-add for the intended paths, then run the
diff checks again. Read `MAP.md` and `DISCUSSION.md`, follow their source
links, and run the documented tests. Review binary and permission
changes as well as text.

Stage only accepted changes. If all changes have been reviewed and are
intended, `git add -A` is appropriate; otherwise stage individual paths
or hunks. Before committing:

```bash
git diff --cached --stat
git diff --cached --check
git diff --cached
git commit -F COMMIT.md
```

Edit the supplied message if desired. Move `shared-baseline` only when
both collaborators agree on the synchronized contents. If only a subset
of an incoming patch was accepted, communicate the differences first.

### 8.3. If a patch does not apply

Do not use `--reject`, `--3way`, or force-like workarounds as a routine
response. Partial application and merging introduce a new baseline that
requires deliberate reconciliation.

Send the diagnostic output of:

```bash
git status --short --untracked-files=all
git rev-parse HEAD
git rev-parse 'HEAD^{tree}'
git apply --check ../docker-agent-jail.patch
```

Describe any local changes since the agreed baseline and provide their
patch. Do not delete local modifications. If the shared baseline cannot
be established reliably, exchange a complete reviewed ZIP archive,
including all intended tracked files, and explicitly establish a new
baseline. Do not include `.git/` history or secrets in a fallback archive
unless separately requested and reviewed.

### 8.4. Assistant delivery checks

Generate patches from the actual accepted starting tree, including
new files and mode changes. Test applicability against a clean copy of
that starting tree, then verify the resulting content and applicable
tests. Include the patch filename, expected baseline (commit/tree IDs
if known), and verification status in the delivery. Do not claim that
`git apply --check` passed unless it was actually executed.

The assistant may not have persistent access to earlier files or Git
objects in a new conversation. Supply a current authoritative archive
when necessary; do not assume all previous patch contents are available
through memory alone.

## 9. Optional Emacs/Magit workflow

This is an optional convenience for contributors who use Magit. The
original developer uses Magit v4.3.0-17-gae5f8b0b, Transient 0.8.4,
Git 2.53.0, Emacs 30.2, on GNU/Linux. The following key sequences reflect
the prior design discussion; local custom keymaps and future Magit
versions may differ. Inspect transient menus or invoke the corresponding
command by name if a binding differs. Git CLI examples remain normative.

From the Magit status buffer (`C-x g`):

| Operation | Key sequence |
| --- | --- |
| Refresh status | `g` |
| Expand file/hunk differences | `TAB` |
| Visit changed file | `RET` |
| Stage file/hunk at point | `s` |
| Stage all changes (review first) | `S` |
| Unstage at point | `u` |
| Create commit | `c c` |
| Finish editing commit message | `C-c C-c` |
| Create tag | `t t` |
| Apply plain patch | `w a a` |
| Save displayed diff as patch | `W s` |
| Invoke arbitrary Git command | `! !` |
| Invoke shell command at repo root | `! s` |
| Inspect process output | `$` |

### 9.1. Receive and apply

1. Save modified Emacs buffers using `C-x s !` (or `C-x s` and inspect each
   buffer independently), open Magit status, and confirm a clean tree at
   the expected baseline.
2. Use `! !` to invoke the Git command `git apply --check
   ../docker-agent-jail.patch` (enter it on one line). Inspect `$` for
   output and success/failure. Stop if the check fails.
3. Use `w a` for the plain-patch transient, then `a` to select the patch.
   Leave `--index`, `--cached`, and `--3way` disabled for ordinary
   reviewable working-tree application. Alternatively invoke `git apply`
   explicitly via `! !`.
4. Refresh status, expand hunks, inspect new files, and review the
   updated discussion and code. Run the documented tests.
5. Stage only accepted changes with `s` or, after full review, `S`.
6. Use `c c` to create the commit. In the message buffer, insert
   `COMMIT.md` with `C-x i` (`insert-file`), review/edit the message,
   and finish with `C-c C-c`. Alternatively invoke
   `git commit -F COMMIT.md` through `! !` after staging.

If Magit's arbitrary-Git prompt already supplies the `git` prefix,
enter only the arguments following `git`; use the displayed prompt as
an indication. Shell commands entered via `! s` use the full command.

### 9.2. Baseline tag

Use `t t`, enter `shared-baseline`, and select `HEAD`. To move it after
successful synchronization, use the tag transient's force argument
(`t -f t` in the discussed keymap) and select the new `HEAD`. The CLI
fallback is `git tag -f shared-baseline HEAD`.

### 9.3. Generate outgoing patch

Stage intended new files with `s`, or use `C-u s` intent-to-add via Git as
in §8.1. Then with point on the "Unstaged changes", "modified" file, create
a diff with `d d`. Then use Magit's `magit-patch-save` to save the
displayed diff as a patch using `W s` or `C-x C-w` in the diff-buffer (`c-x
C-w` is easier to use), but the result depends on the displayed revision
range and diff options.

For predictable synchronization, prefer an explicit shell command from
Magit status (`! s`, `magit-shell-command-topdir`):

```bash
git diff --binary --full-index shared-baseline -- \
    > ../docker-agent-jail.patch
```

The shell command, rather than an arbitrary Git invocation, is used here
because `>` is shell output redirection. Open the patch with `C-x C-f`
and review it (normally in `diff-mode`). Check the baseline and include
test results as in §8.1.

## 10. Initial repository handoff

After review of the Phase 0 documents, begin development in a dedicated
conversation titled, for example, **Docker Agent Jail — Development**.
Provide `DESIGN.md`, `MAP.md`, and `CONTRIBUTING.md` as the authoritative
design baseline. Request Phase 1, not all phases at once.

The initial ZIP will contain the actual repository skeleton, the reviewed
Phase 0 documents, initial operational documentation, current
`DISCUSSION.md` and `COMMIT.md`, tools/tests and applicable CI workflow.
Review it, initialize Git if needed, commit, and establish the shared
baseline. From then on, exchange incremental patches and periodically
refresh the complete snapshot when necessary.

The final acceptance principle is simple: the code must be understood,
maintainable, documented, and tested, with the human retaining control
of both project changes and security decisions.
