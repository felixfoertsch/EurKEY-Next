#!/usr/bin/env bash
# Build the Windows package from the macOS layouts.
#
# Needs zig (pinned in .mise.toml) to cross-compile the layout DLLs.
#
# Usage: bash Windows/scripts/build.sh [--version YYYY.MM.DD]
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WINDOWS_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
BUILD_DIR="${WINDOWS_DIR}/build"

VERSION="$(date +%Y.%m.%d)"
if [[ "${1:-}" == "--version" ]]; then
	VERSION="${2:?missing version argument}"
elif [[ $# -gt 0 ]]; then
	echo "Usage: bash Windows/scripts/build.sh [--version YYYY.MM.DD]" >&2
	exit 2
fi

if ! command -v zig > /dev/null; then
	echo "ERROR: zig not found; run mise install" >&2
	exit 1
fi

NAME="EurKEY-Next-windows-${VERSION}"
PACKAGE_DIR="${BUILD_DIR}/${NAME}"
SOURCE_DIR="${BUILD_DIR}/source"

rm -rf "${PACKAGE_DIR}" "${SOURCE_DIR}"
mkdir -p "${PACKAGE_DIR}/amd64" "${PACKAGE_DIR}/wow64"
python3 "${SCRIPT_DIR}/generate_kbd.py" "${SOURCE_DIR}"

# Link like Windows' own layouts: code and tables in one section, file offsets
# equal to memory offsets, no entry point. amd64 is what Windows uses; wow64 is
# the copy for 32-bit programs.
link_flags=(/dll /noentry /nodefaultlib /brepro "/subsystem:native,10.0" /filealign:0x1000 /align:0x1000
	/merge:.rdata=.data /merge:.text=.data /merge:.pdata=.data /section:.data,RE /export:KbdLayerDescriptor)
for source in "${SOURCE_DIR}"/*.c; do
	stem="$(basename "${source}" .c)"
	for arch in amd64 wow64; do
		if [[ "${arch}" == amd64 ]]; then
			target=(-target x86_64-windows-gnu) machine=x64
		else
			target=(-target x86-windows-gnu -DEURKEY_WOW64) machine=x86
		fi
		zig cc "${target[@]}" -O2 -c -o "${SOURCE_DIR}/${stem}-${arch}.obj" "${source}"
		# /align without /driver works for layouts, see above
		zig lld-link "${link_flags[@]}" /machine:"${machine}" /out:"${PACKAGE_DIR}/${arch}/${stem}.dll" \
			"${SOURCE_DIR}/${stem}-${arch}.obj" 2>&1 | { grep -v "/align specified without /driver" || true; }
	done
done
rm -f "${PACKAGE_DIR}"/*/*.lib "${PACKAGE_DIR}"/*/*.pdb
python3 "${SCRIPT_DIR}/finish_dll.py" "${PACKAGE_DIR}"/*/*.dll

cp "${SOURCE_DIR}/layouts.json" "${WINDOWS_DIR}/install.ps1" "${WINDOWS_DIR}/README.md" "${WINDOWS_DIR}/../LICENSE" "${PACKAGE_DIR}/"
python3 - "${BUILD_DIR}" "${NAME}" <<'EOF'
import sys
import zipfile
from pathlib import Path

build, name = Path(sys.argv[1]), sys.argv[2]
with zipfile.ZipFile(build / f"{name}.zip", "w", zipfile.ZIP_DEFLATED) as archive:
	for path in sorted((build / name).rglob("*")):
		archive.write(path, path.relative_to(build))
EOF

echo "Package created: ${BUILD_DIR}/${NAME}.zip"
