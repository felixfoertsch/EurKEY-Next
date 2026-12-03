#!/usr/bin/env bash
# Install a Windows package on a Windows PC over SSH and type every key there.
#
# The PC needs OpenSSH with an administrator account, and that user signed in
# at the screen: Windows loads keyboard layouts only in a desktop session.
#
# Usage: bash Windows/scripts/test_remote.sh <ssh host> [package directory]
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUILD_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)/build"
HOST="${1:?usage: test_remote.sh <ssh host> [package directory]}"
PACKAGE="${2:-$(ls -d "${BUILD_DIR}"/EurKEY-Next-windows-*/ | tail -1)}"
PACKAGE="${PACKAGE%/}"
TESTS="${BUILD_DIR}/source/tests.json"
[[ -f "${PACKAGE}/install.ps1" && -f "${TESTS}" ]] || { echo "ERROR: build first: bash Windows/scripts/build.sh" >&2; exit 1; }

remote() {
	ssh -n -o BatchMode=yes "${HOST}" "powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass $1"
}

temp="$(remote '-Command "Write-Output $env:TEMP"' | tr -d '\r' | tail -1)\\eurkey-next-test"
remote "-Command \"Remove-Item -Recurse -Force '${temp}' -ErrorAction SilentlyContinue; New-Item -ItemType Directory '${temp}' | Out-Null\""
cleanup() {
	remote "-Command \"Remove-Item -Recurse -Force '${temp}'\"" || true
}
trap cleanup EXIT
scp -q -r "${PACKAGE}" "${TESTS}" "${SCRIPT_DIR}/test_windows.ps1" "${SCRIPT_DIR}/run_in_session.ps1" "${HOST}:${temp//\\//}/"

remote "-File \"${temp}\\$(basename "${PACKAGE}")\\install.ps1\""
status=0
for wow64 in "" "-Wow64"; do
	if [[ -n "${wow64}" ]]; then echo "--- 32-bit programs"; else echo "--- 64-bit programs"; fi
	remote "-File \"${temp}\\run_in_session.ps1\" \"${temp}\\test_windows.ps1\" \"'${temp}\\tests.json'\" ${wow64}" || status=1
done
exit "${status}"
