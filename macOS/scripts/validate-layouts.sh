#!/usr/bin/env bash
# Validate all EurKEY keylayout sources against the committed specs.
# Exit code 0 if all pass, 1 if any unexpected mismatches.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

exec python3 "${SCRIPT_DIR}/validate_layouts.py" "$@"
