#!/usr/bin/env bash
# Run the trusted host initializer, regardless of the caller's directory.
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$root/scripts/image_setup.py" initialize "$@"
