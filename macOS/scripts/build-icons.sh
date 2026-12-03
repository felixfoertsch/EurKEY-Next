#!/usr/bin/env bash
# Generate .icns icon files from SVG sources.
#
# Requires: rsvg-convert (librsvg), iconutil (macOS built-in)
#
# The v1.2/v1.3/v1.4 icon is a template badge with "EU" text.
# The EurKEY Next icon (twelve stars) is managed separately: its source is
# macOS/icon/icon.afdesign, exported to src/icons/EurKEY Next.icns.
#
# Usage: bash macOS/scripts/build-icons.sh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
ICON_DIR="${PROJECT_DIR}/src/icons"
SVG_DIR="${PROJECT_DIR}/icon"

if ! command -v rsvg-convert &> /dev/null; then
	echo "SKIP: rsvg-convert not found (install librsvg for icon generation)"
	echo "Using existing .icns files from src/icons/"
	exit 0
fi

# Render one SVG at all iconset sizes and write it as .icns.
build_icon() {
	local svg="$1" icns="$2" tmp iconset size
	if [[ ! -f "${svg}" ]]; then
		echo "ERROR: ${svg} not found" >&2
		exit 1
	fi
	tmp="$(mktemp -d)"
	iconset="${tmp}/icon.iconset"
	mkdir -p "${iconset}"
	for size in 16 32 128 256 512; do
		rsvg-convert -w "${size}" -h "${size}" "${svg}" -o "${iconset}/icon_${size}x${size}.png"
		rsvg-convert -w "$((size * 2))" -h "$((size * 2))" "${svg}" -o "${iconset}/icon_${size}x${size}@2x.png"
	done
	iconutil --convert icns --output "${icns}" "${iconset}"
	rm -rf "${tmp}"
}

for version in v1.2 v1.3 v1.4; do
	build_icon "${SVG_DIR}/badge-eu-template.svg" "${ICON_DIR}/EurKEY ${version}.icns"
done

echo "Icons generated for v1.2, v1.3, v1.4"
