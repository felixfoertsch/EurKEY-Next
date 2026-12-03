#!/usr/bin/env bash
# Regenerate spec JSON files from source keylayout files.
# Run after modifying any .keylayout to keep the committed specs in sync.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
SRC_DIR="${PROJECT_DIR}/src/keylayouts"
SPEC_DIR="${PROJECT_DIR}/spec"

generate() {
	local src="${SRC_DIR}/$1.keylayout"
	local out="${SPEC_DIR}/$2"
	if [[ ! -f "$src" ]]; then
		echo "ERROR: $src not found" >&2
		exit 1
	fi
	python3 "${SCRIPT_DIR}/parse_keylayout.py" "$src" -o "$out"
}

# no associative array: macOS ships bash 3.2
generate "EurKEY Next" "eurkey-next-parsed.json"
generate "EurKEY v1.2" "eurkey-v1.2-parsed.json"
generate "EurKEY v1.3" "eurkey-v1.3-reference.json"
generate "EurKEY v1.4" "eurkey-v1.4-parsed.json"

echo "Spec files regenerated in ${SPEC_DIR}/"
