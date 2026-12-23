# Login Bash should load the same settings as interactive non-login Bash.
if [ -n "${BASH_VERSION:-}" ] && [ -r "$HOME/.bashrc" ]; then
    # The persistent user's home is a runtime path.
    # shellcheck source=/dev/null
    . "$HOME/.bashrc"
fi
