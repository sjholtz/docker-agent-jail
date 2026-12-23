# Real Docker integration tests

smoke-image.sh is an explicit Phase 2 test of an already built image.
It starts one disposable container with no host mounts, no network,
and no provider credentials. It checks image tools, ownership, seed
files, environment, CA trust and interactive Bash history behavior.
The corrected image must have no build-time Codex state before its
first invocation, and the smoke test fails on the known cleanup warning.
Scripted interactive Bash job-control warnings are expected.

```bash
bash tests/integration/smoke-image.sh docker-agent-jail:dev --without-ca
# Use --with-ca if the image includes the optional public CA.
```

See TESTING.md for building both test variants using a synthetic
certificate, rebuilding, additional manual checks, and cleanup.
Ordinary unittest discovery starts in the parent tests directory;
keep this directory out of that suite (no package initializer).
The human passed all four initial real smoke tests before 02-03.
Retest the corrected image; no real Docker smoke test of 02-03 has
yet been executed.
