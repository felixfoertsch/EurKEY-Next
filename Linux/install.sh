#!/usr/bin/env bash
# Install or remove the EurKEY Next layouts for the current user.
#
# Usage: ./install.sh [--system] [--uninstall]
#
#   --system     also copy the layout to /usr/share/X11/xkb (needs sudo); X11
#                sessions only find layouts there
#   --uninstall  remove what this script installed
set -euo pipefail

LAYOUT="eurkey_next"
SOURCE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG_DIR="${XDG_CONFIG_HOME:-${HOME}/.config}"
DATA_DIR="${XDG_DATA_HOME:-${HOME}/.local/share}/eurkey-next"
SYMBOLS="${CONFIG_DIR}/xkb/symbols/${LAYOUT}"
REGISTRY="${CONFIG_DIR}/xkb/rules/evdev.xml"
SYSTEM_SYMBOLS="/usr/share/X11/xkb/symbols/${LAYOUT}"
INCLUDE_LINE="include \"${DATA_DIR}/Compose\""

# GTK 3 ignores include lines, so it gets a file of its own with everything in it
GTK3_COMPOSE="${CONFIG_DIR}/gtk-3.0/Compose"
GTK3_MARKER="# Written by the EurKEY Next installer"

# libxkbcommon prefers the first file, Xlib only reads the second
COMPOSE_FILES=("${CONFIG_DIR}/XCompose" "${HOME}/.XCompose")

# True if the registry file was written by this package and nothing else is in it.
registry_is_ours() {
	[[ "$(grep -c '<layout>' "${REGISTRY}")" == 1 ]] && grep -qF "<name>${LAYOUT}</name>" "${REGISTRY}"
}

gtk3_is_ours() {
	[[ "$(head -n 1 "${GTK3_COMPOSE}")" == "${GTK3_MARKER}" ]]
}

install_gtk3() {
	local file own=""
	if [[ -e "${GTK3_COMPOSE}" ]] && ! gtk3_is_ours; then
		echo "NOTE: ${GTK3_COMPOSE} exists, left unchanged."
		echo "      Add the content of ${DATA_DIR}/Compose to it for dead keys in GTK 3 apps."
		return
	fi
	# GTK 3 reads this file instead of .XCompose, so keep the user's own sequences
	for file in "${COMPOSE_FILES[@]}"; do
		if [[ -e "${file}" ]]; then
			own="$(grep -v '^[[:space:]]*include' "${file}" || true)"
			break
		fi
	done
	mkdir -p "$(dirname "${GTK3_COMPOSE}")"
	{
		printf '%s\n%s\n' "${GTK3_MARKER}" "${own}"
		cat "${SOURCE_DIR}/Compose"
	} > "${GTK3_COMPOSE}"
}

add_include() {
	local file="$1"
	if grep -qxF "${INCLUDE_LINE}" "${file}"; then
		# toolkits cache the parsed file until its date changes
		touch "${file}"
		return
	fi
	# the file may not end with a newline
	printf '\n%s\n' "${INCLUDE_LINE}" >> "${file}"
	echo "Added to ${file}"
}

remove_include() {
	local file="$1" rest
	if ! grep -qxF "${INCLUDE_LINE}" "${file}"; then
		return
	fi
	rest="$(grep -vxF "${INCLUDE_LINE}" "${file}" || true)"
	# write through symlinks instead of replacing them
	printf '%s\n' "${rest}" > "${file}"
	echo "Removed from ${file}"
}

install_layout() {
	local file found=false
	mkdir -p "$(dirname "${SYMBOLS}")" "$(dirname "${REGISTRY}")" "${DATA_DIR}"
	cp "${SOURCE_DIR}/xkb/symbols/${LAYOUT}" "${SYMBOLS}"
	cp "${SOURCE_DIR}/Compose" "${DATA_DIR}/Compose"

	if [[ ! -e "${REGISTRY}" ]] || registry_is_ours; then
		cp "${SOURCE_DIR}/xkb/rules/evdev.xml" "${REGISTRY}"
	else
		echo "NOTE: ${REGISTRY} exists, left unchanged."
		echo "      Copy the <layout> block from xkb/rules/evdev.xml into it to see EurKEY Next in layout pickers."
	fi

	for file in "${COMPOSE_FILES[@]}"; do
		if [[ -e "${file}" ]]; then
			found=true
			add_include "${file}"
		fi
	done
	if [[ "${found}" == false ]]; then
		# keep the compose sequences of the locale
		printf 'include "%%L"\n%s\n' "${INCLUDE_LINE}" > "${HOME}/.XCompose"
		echo "Created ${HOME}/.XCompose"
	fi

	install_gtk3

	if [[ "${SYSTEM}" == true ]]; then
		sudo install -m 644 "${SOURCE_DIR}/xkb/symbols/${LAYOUT}" "${SYSTEM_SYMBOLS}"
	fi
	echo "Installed. Log out and back in, then choose EurKEY Next in your keyboard settings."
}

uninstall_layout() {
	local file
	rm -f "${SYMBOLS}" "${DATA_DIR}/Compose"
	if [[ -d "${DATA_DIR}" ]]; then
		rmdir "${DATA_DIR}" || true
	fi
	if [[ -e "${REGISTRY}" ]] && registry_is_ours; then
		rm "${REGISTRY}"
	fi
	if [[ -e "${GTK3_COMPOSE}" ]] && gtk3_is_ours; then
		rm "${GTK3_COMPOSE}"
	fi
	for file in "${COMPOSE_FILES[@]}"; do
		if [[ -e "${file}" ]]; then
			remove_include "${file}"
		fi
	done
	if [[ "${SYSTEM}" == true ]]; then
		sudo rm -f "${SYSTEM_SYMBOLS}"
	fi
	echo "Uninstalled."
}

SYSTEM=false
ACTION=install_layout
for arg in "$@"; do
	case "${arg}" in
		--system) SYSTEM=true ;;
		--uninstall) ACTION=uninstall_layout ;;
		*)
			echo "Usage: ./install.sh [--system] [--uninstall]" >&2
			exit 2
			;;
	esac
done

if [[ "$(id -u)" == 0 && "${EURKEY_ALLOW_ROOT:-}" != 1 ]]; then
	echo "ERROR: run this as your own user; --system asks for sudo itself." >&2
	exit 1
fi

"${ACTION}"
