Implement Phase 2 host initialization and image construction

- Check host and Docker prerequisites and prepare private XDG
  directories without modifying existing configuration or credentials.
- Stage an explicit temporary build context with optional validated
  public CA and pass reviewed version options to Docker.
- Define the Ubuntu 26.04 image with distribution Python 3.14, pinned
  uv/uvx and verified standalone Codex release package.
- Establish stable non-root ownership and layered Bash/home defaults.
- Add offline regression coverage and opt-in real-image smoke checks;
  document the implementation, limitations and acceptance procedure.
- Explain the Phase 2 implementation top-down and require the same
  architecture-to-detail review approach in future walkthroughs.
- Isolate Codex's build-time version check from the runtime home;
  cover cleanup, failed version checks and unexpected seeded state.
