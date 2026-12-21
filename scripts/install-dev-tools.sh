#!/usr/bin/env bash
# Provision pinned native tools, separately from the offline checks.
set -euo pipefail

root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ "$(uname -s)" != Linux || "$(uname -m)" != x86_64 ]]; then
    printf '%s\n' 'Native tooling installer requires Linux x86_64.' >&2
    exit 1
fi

# Download into a private temporary directory and verify before extraction.
stage="$(mktemp -d)"
trap 'rm -rf -- "$stage"' EXIT
cd -- "$stage"

download() {
    local url="$1" digest="$2" file="$3"
    curl --fail --silent --show-error --location --retry 2 \
        --output "$file" "$url"
    printf '%s  %s\n' "$digest" "$file" | sha256sum --check
}

download \
    https://github.com/koalaman/shellcheck/releases/download/v0.12.0/shellcheck-v0.12.0.linux.x86_64.tar.xz \
    28827970d4166f58329182a0593f506ea54b40e34f18414ff43392baff9dc754 \
    shellcheck.tar.xz
download \
    https://github.com/mvdan/sh/releases/download/v3.15.0/shfmt_v3.15.0_linux_amd64 \
    f2492d84c0608cccadabf7b1f94f0b669352f17c5d19ecac5f1418b6835f5e41 \
    shfmt
download \
    https://github.com/rhysd/actionlint/releases/download/v1.7.12/actionlint_1.7.12_linux_amd64.tar.gz \
    8aca8db96f1b94770f1b0d72b6dddcb1ebb8123cb3712530b08cc387b349a3d8 \
    actionlint.tar.gz

# Extract only the verified executables, not arbitrary archive members.
tar -xJf shellcheck.tar.xz shellcheck-v0.12.0/shellcheck
tar -xzf actionlint.tar.gz actionlint
bin="$root/.dev-tools/bin"
mkdir -p -- "$bin"
install -m 0755 shellcheck-v0.12.0/shellcheck "$bin/shellcheck"
install -m 0755 shfmt "$bin/shfmt"
install -m 0755 actionlint "$bin/actionlint"
"$bin/shellcheck" --version
"$bin/shfmt" --version
"$bin/actionlint" --version
