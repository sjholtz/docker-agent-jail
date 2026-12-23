#!/usr/bin/env bash
# Opt-in test of an already built image: no host mounts, keys or network.
set -euo pipefail

if [[ $# != 2 || ("$2" != --with-ca && "$2" != --without-ca) ]]; then
    printf 'Usage: %s IMAGE --with-ca|--without-ca\n' "$0" >&2
    exit 2
fi

docker run --rm --pull=never --network none -i "$1" \
    /bin/bash -s -- "$2" <<'CONTAINER'
set -euo pipefail
[[ "$(id -u)" == 10001 && "$(id -g)" == 10001 ]]
[[ "$HOME" == /home/agent && "$PWD" == /workspace ]]
[[ -w "$HOME" && -w /workspace ]]
[[ "$(stat -c '%u:%g:%a' "$HOME")" == 10001:10001:750 ]]
[[ "$(stat -c '%u:%g:%a' /workspace)" == 10001:10001:750 ]]
for seed in .bashrc .profile .gitconfig .bash_history .python_history; do
    [[ "$(stat -c '%u:%g' "$HOME/$seed")" == 10001:10001 ]]
    [[ -w "$HOME/$seed" ]]
done
[[ -r /etc/docker-agent/bashrc && ! -w /etc/docker-agent/bashrc ]]
[[ "$(stat -c '%u:%g' /etc/docker-agent/bashrc)" == 0:0 ]]
[[ ! -w /usr/local/bin/uv && ! -w /opt/codex/bin/codex ]]
[[ -f "$HOME/.bash_history" && ! -s "$HOME/.bash_history" ]]
[[ -f "$HOME/.python_history" && ! -s "$HOME/.python_history" ]]
[[ "$(stat -c '%a' "$HOME/.bash_history")" == 600 ]]
[[ "$(stat -c '%a' "$HOME/.python_history")" == 600 ]]
[[ "$UV_PYTHON_DOWNLOADS" == never && "$UV_LINK_MODE" == copy ]]
# Verify the default image distribution and interpreter.
. /etc/os-release
[[ "$VERSION_ID" == 26.04 ]]
python3 -c 'import sys; assert sys.version_info[:2] == (3, 14)'
python3 -m venv /tmp/smoke-venv
/tmp/smoke-venv/bin/python --version
uv --version
uvx --version
# The image must not seed Codex state, including temporary helper dirs.
if [[ -e "$HOME/.codex" || -L "$HOME/.codex" ]] ||
    compgen -G "$HOME/.codex-build-check.*" >/dev/null; then
    printf '%s\n' 'Unexpected build-time Codex state in home.' >&2
    exit 1
fi
# Preserve stderr; fail explicitly for the diagnosed cleanup warning.
codex_stderr="$(mktemp)"
codex_status=0
codex --version 2>"$codex_stderr" || codex_status=$?
cat "$codex_stderr" >&2
if ((codex_status != 0)); then
    exit "$codex_status"
fi
if grep -Fq 'failed to clean up stale arg0 temp dirs:' "$codex_stderr"; then
    printf '%s\n' 'Codex temporary directory cleanup failed.' >&2
    exit 1
fi
rm -f -- "$codex_stderr"
for tool in git gcc g++ make curl nano ps rg capsh ip ping bwrap \
    getfacl setfacl diff patch findmnt; do
    command -v "$tool"
done
[[ "$SSL_CERT_FILE" == /etc/ssl/certs/ca-certificates.crt ]]
[[ "$REQUESTS_CA_BUNDLE" == "$SSL_CERT_FILE" ]]
[[ "$CODEX_CA_CERTIFICATE" == "$SSL_CERT_FILE" ]]
[[ "$NODE_EXTRA_CA_CERTS" == "$SSL_CERT_FILE" ]]
[[ -r "$SSL_CERT_FILE" ]]
ca=/usr/local/share/ca-certificates/docker-agent-mitmproxy.crt
if [[ "$1" == --with-ca ]]; then
    openssl verify -CAfile "$SSL_CERT_FILE" "$ca"
else
    [[ ! -e "$ca" ]]
fi

# Force interactive Bash with piped inputs; the history file must be
# updated before exit, and a leading-space command must be excluded.
bash -i <<'HISTORY'
echo visible_history_probe
 echo private_history_probe
 grep -Fxq 'echo visible_history_probe' "$HISTFILE" && touch /tmp/prompt-appended
exit
HISTORY
[[ -f /tmp/prompt-appended ]]
grep -Fxq 'echo visible_history_probe' "$HOME/.bash_history"
if grep -Fq 'private_history_probe' "$HOME/.bash_history"; then
    exit 1
fi
printf '%s\n' 'Image smoke checks passed.'
CONTAINER
