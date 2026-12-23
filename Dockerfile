ARG UBUNTU_VERSION=26.04
ARG UV_VERSION=0.13.15

FROM ghcr.io/astral-sh/uv:${UV_VERSION} AS uv
FROM ubuntu:${UBUNTU_VERSION}

ARG UBUNTU_VERSION
ARG UV_VERSION
ARG CODEX_VERSION=0.179.0
ARG CODEX_SHA256=415bdd1152999b6d54c36986fb8f0b6fcf0ed6dfd1fdeab6f3137273cf1eb3cf

LABEL org.opencontainers.image.title="Docker Agent Jail" \
    org.docker-agent-jail.ubuntu-version="${UBUNTU_VERSION}" \
    org.docker-agent-jail.uv-version="${UV_VERSION}" \
    org.docker-agent-jail.codex-version="${CODEX_VERSION}"

# Distribution Python and development/inspection tools. Do not persist
# DEBIAN_FRONTEND in the runtime environment.
RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        bash python3 python3-venv build-essential git make \
        ca-certificates curl openssl nano procps ripgrep \
        libcap2-bin iproute2 iputils-ping util-linux acl bubblewrap \
        diffutils patch \
    && rm -rf /var/lib/apt/lists/*

COPY --from=uv --chown=0:0 --chmod=0755 /uv /uvx /usr/local/bin/

# The official standalone package includes the CLI and its companion
# executables/resources. Keep its directory layout; no Node/npm needed.
# Verify the published archive digest before extracting or executing it.
RUN set -eu; \
    test "$(dpkg --print-architecture)" = amd64; \
    archive="$(mktemp)"; \
    curl --fail --silent --show-error --location --retry 2 \
        --proto '=https' --proto-redir '=https' \
        --output "$archive" \
        "https://github.com/openai/codex/releases/download/rust-v${CODEX_VERSION}/codex-package-x86_64-unknown-linux-musl.tar.gz"; \
    printf '%s  %s\n' "$CODEX_SHA256" "$archive" | sha256sum --check; \
    mkdir -p /opt/codex; \
    tar -xzf "$archive" --no-same-owner --no-same-permissions -C /opt/codex; \
    chmod -R go-w /opt/codex; \
    ln -s /opt/codex/bin/codex /usr/local/bin/codex; \
    rm -f "$archive"

# Context staging has already validated the optional single public CA.
# .keep makes the certificate-free build use the same COPY instruction.
COPY certificates/ /tmp/docker-agent-certificates/
RUN if [ -f /tmp/docker-agent-certificates/mitmproxy.crt ]; then \
        install -m 0644 /tmp/docker-agent-certificates/mitmproxy.crt \
            /usr/local/share/ca-certificates/docker-agent-mitmproxy.crt \
        && update-ca-certificates; \
    fi \
    && rm -rf /tmp/docker-agent-certificates

# 10001 avoids the common distribution-created UID/GID 1000. The IDs
# are stable across builds and are not derived from the host account.
RUN groupadd --gid 10001 agent \
    && useradd --uid 10001 --gid 10001 --home-dir /home/agent \
        --no-create-home --no-log-init --shell /bin/bash agent \
    && install -d -m 0750 -o agent -g agent /home/agent /workspace \
    && install -d -m 0755 /etc/docker-agent

COPY --chmod=0644 defaults/system/bashrc /etc/docker-agent/bashrc
COPY --chown=agent:agent --chmod=0644 defaults/home/ /home/agent/
# Generate deliberately empty histories instead of versioning empty
# files or importing real histories. Keep the home directory private.
RUN chmod 0750 /home/agent /workspace \
    && install -m 0600 -o agent -g agent /dev/null /home/agent/.bash_history \
    && install -m 0600 -o agent -g agent /dev/null /home/agent/.python_history

ENV HOME=/home/agent \
    UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy \
    SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt \
    REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt \
    NODE_EXTRA_CA_CERTS=/etc/ssl/certs/ca-certificates.crt \
    CODEX_CA_CERTIFICATE=/etc/ssl/certs/ca-certificates.crt

USER agent:agent
WORKDIR /workspace
# Fail during construction if a tool cannot start as the runtime user.
# Codex creates helper state even for --version. Use a disposable
# directory instead of ~/.codex and remove it in this same layer.
# CODEX_HOME must be outside the system temporary directory.
RUN set -eu; \
    test "$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')" = 3.14; \
    test "$(uv --version | cut -d " " -f 2)" = "${UV_VERSION}"; \
    uvx --version; \
    test_home="$(mktemp -d "$HOME/.codex-build-check.XXXXXXXX")"; \
    trap 'rm -rf -- "$test_home"' EXIT; \
    version="$(CODEX_HOME="$test_home" codex --version)"; \
    test "$version" = "codex-cli ${CODEX_VERSION}"; \
    rm -rf -- "$test_home"; \
    trap - EXIT; \
    test ! -e "$HOME/.codex"; \
    test ! -L "$HOME/.codex"

CMD ["/bin/bash"]
