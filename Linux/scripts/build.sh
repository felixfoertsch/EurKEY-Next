#!/usr/bin/env bash
# Build the Linux package from the macOS layouts.
#
# Usage: bash Linux/scripts/build.sh [--version YYYY.MM.DD]
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LINUX_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
BUILD_DIR="${LINUX_DIR}/build"

VERSION="$(date +%Y.%m.%d)"
if [[ "${1:-}" == "--version" ]]; then
	VERSION="${2:?missing version argument}"
elif [[ $# -gt 0 ]]; then
	echo "Usage: bash Linux/scripts/build.sh [--version YYYY.MM.DD]" >&2
	exit 2
fi

NAME="EurKEY-Next-linux-${VERSION}"
PACKAGE_DIR="${BUILD_DIR}/${NAME}"

rm -rf "${PACKAGE_DIR}"
mkdir -p "${PACKAGE_DIR}"
python3 "${SCRIPT_DIR}/generate_xkb.py" "${PACKAGE_DIR}"
cp "${LINUX_DIR}/install.sh" "${LINUX_DIR}/README.md" "${LINUX_DIR}/../LICENSE" "${PACKAGE_DIR}/"
chmod +x "${PACKAGE_DIR}/install.sh"
tar -czf "${BUILD_DIR}/${NAME}.tar.gz" -C "${BUILD_DIR}" "${NAME}"

echo "Package created: ${BUILD_DIR}/${NAME}.tar.gz"
