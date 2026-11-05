#!/usr/bin/env bash
# Package only the committed release file list, never the working directory.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
exec python3 "${ROOT}/scripts/build-dist.py" "$@"
