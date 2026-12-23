#!/usr/bin/env bash
# Stage and build the image without using the checkout as a context.
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$root/scripts/image_setup.py" build "$@"
