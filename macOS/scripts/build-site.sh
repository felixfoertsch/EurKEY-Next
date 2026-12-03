#!/usr/bin/env bash
# Builds eurkey-macos.eu into one folder: GitHub Pages publishes it, the private preview shows the same.
set -euo pipefail

main() {
	local out="${1:?usage: build-site.sh <new output directory>}"
	local root
	root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
	if [[ -e "$out" ]]; then
		echo "build-site.sh: $out exists; give a new directory" >&2
		exit 1
	fi
	python3 "$root/macOS/scripts/validate_layouts.py"
	mkdir -p "$out"
	cp -R "$root/eurkey-macos.eu/." "$out/"
	python3 "$root/macOS/scripts/generate_layout_pdf.py" -o "$out/pdf/"
	mkdir -p "$out/data"
	python3 "$root/macOS/scripts/parse_keylayout.py" "$root/macOS/src/keylayouts/EurKEY Next.keylayout" -o "$out/data/eurkey-next.json"
	local version
	for version in v1.2 v1.3 v1.4; do
		python3 "$root/macOS/scripts/parse_keylayout.py" "$root/macOS/src/keylayouts/EurKEY ${version}.keylayout" -o "$out/data/eurkey-${version}.json"
	done
}

main "$@"
