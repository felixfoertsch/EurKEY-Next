#!/usr/bin/env bash
# Validate all EurKEY keylayout files against the v1.3 reference spec.
# Exit code 0 if all pass, 1 if any unexpected mismatches.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RESOURCES_DIR="${SCRIPT_DIR}/../build/EurKEY-Next.bundle/Contents/Resources"

# The validator reads the built bundle, so build it on a fresh clone.
# ponytail: an existing bundle is trusted even if sources changed since; rerun build-bundle.sh (or rm -rf build) to refresh.
if [[ ! -d "$RESOURCES_DIR" ]]; then
	bash "${SCRIPT_DIR}/build-bundle.sh"
	# build-bundle.sh already ran the validator without arguments.
	[[ $# -eq 0 ]] && exit 0
fi

exec python3 "${SCRIPT_DIR}/validate_layouts.py" "$@"
