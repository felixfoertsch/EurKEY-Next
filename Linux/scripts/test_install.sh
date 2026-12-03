#!/usr/bin/env bash
# Install and uninstall in temporary home directories and check the result.
#
# Usage: bash Linux/scripts/test_install.sh <package directory>
set -euo pipefail

PACKAGE="$(cd "${1:?missing package directory}" && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "${TMP}"' EXIT

run() {
	local home="$1"
	shift
	env -u XDG_CONFIG_HOME -u XDG_DATA_HOME HOME="${home}" EURKEY_ALLOW_ROOT=1 "${PACKAGE}/install.sh" "$@" > /dev/null
}

check() {
	local what="$1"
	shift
	if ! "$@"; then
		echo "FAIL ${what}"
		exit 1
	fi
	echo "PASS ${what}"
}

count() {
	[[ "$(grep -c 'eurkey-next/Compose' "$1")" == "$2" ]]
}

# fresh home
FRESH="${TMP}/fresh home"
mkdir -p "${FRESH}"
run "${FRESH}"
run "${FRESH}"
check "symbols installed" cmp -s "${PACKAGE}/xkb/symbols/eurkey_next" "${FRESH}/.config/xkb/symbols/eurkey_next"
check "registry installed" test -f "${FRESH}/.config/xkb/rules/evdev.xml"
check "locale compose kept" grep -qxF 'include "%L"' "${FRESH}/.XCompose"
check "installing twice includes once" count "${FRESH}/.XCompose" 1
check "gtk 3 sequences installed" grep -qF "$(tail -n 1 "${PACKAGE}/Compose")" "${FRESH}/.config/gtk-3.0/Compose"
run "${FRESH}" --uninstall
check "gtk 3 sequences removed" test ! -e "${FRESH}/.config/gtk-3.0/Compose"
check "symbols removed" test ! -e "${FRESH}/.config/xkb/symbols/eurkey_next"
check "registry removed" test ! -e "${FRESH}/.config/xkb/rules/evdev.xml"
check "include removed" count "${FRESH}/.XCompose" 0

# home with existing files, the compose file being a symlink without final newline
USED="${TMP}/used"
mkdir -p "${USED}/.config/xkb/rules" "${USED}/dotfiles"
echo '<layout><name>mine</name></layout>' > "${USED}/.config/xkb/rules/evdev.xml"
printf '<Multi_key> <x> : "y"' > "${USED}/dotfiles/XCompose"
ln -s "${USED}/dotfiles/XCompose" "${USED}/.XCompose"
run "${USED}"
check "foreign registry untouched" grep -qF mine "${USED}/.config/xkb/rules/evdev.xml"
check "own sequences kept" grep -qxF '<Multi_key> <x> : "y"' "${USED}/.XCompose"
check "include added" count "${USED}/.XCompose" 1
check "own sequences in gtk 3" grep -qxF '<Multi_key> <x> : "y"' "${USED}/.config/gtk-3.0/Compose"
echo mine > "${USED}/.config/gtk-3.0/Compose"
run "${USED}"
check "foreign gtk 3 file untouched" grep -qxF mine "${USED}/.config/gtk-3.0/Compose"
run "${USED}" --uninstall
check "foreign gtk 3 file kept" grep -qxF mine "${USED}/.config/gtk-3.0/Compose"
check "foreign registry kept" test -f "${USED}/.config/xkb/rules/evdev.xml"
check "symlink kept" test -L "${USED}/.XCompose"
check "own sequences still there" grep -qxF '<Multi_key> <x> : "y"' "${USED}/.XCompose"
