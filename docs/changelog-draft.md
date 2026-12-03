# EurKEY Next changelog draft

Content removed from the README, for the next release notes.

### EurKEY Next

#### Layout

- Configure every key exactly as printed on the MacBook keyboard (ISO, English International).
- Full ANSI compatibility: § and ± accessible via ⌥\ dead key (⌥\ then s → §, ⌥\ then S → ±).
- Normalize Caps Lock across all versions: Caps Lock = Shift, no special bindings.
- Remove distinction between left/right modifier keys.
- Rename all dead key states to their initializing key combination for easier identification.
- Fix Greek dead key terminator (Ω → α) to match official EurKEY spec.
- Fix modifier key order to Apple canonical: Option+Shift (not Shift+Option).
- Remove duplicate compositions: § from Navigators, ± from ⌥⇧§, ± from Mathematicians on -, terminator duplicates on 5.
- Change Mathematicians (⌥⇧m) dead key terminator from invisible space to ∏, which macOS, Linux, and Windows can all show as the dead key.

#### v1.3 rc1

- Adopt the official EurKEY 1.3 rc1: ≠ and ≈ on ⌥= and ⌥⇧=, reworked math dead key, superscripts on ⌥6 and subscripts on ⌥⇧6 instead of ⌥m, new Hungarian, Romanian, Turkish, and Latvian letters, a dead key pressed twice gives its character once.
- Remove ⌥\ with C, P, R, S; ⌥\ Space gives ¬ instead of ©.

#### Windows

- Build all four layouts for Windows from the macOS sources, with an installer and a test that types every key through the Windows API in 64-bit and 32-bit programs.

#### Website

- Replace Hugo with lightweight static website.
- Add interactive keyboard viewer with modifier layer preview, dead key compositions.
- Support multiple dead keys per key with click cycling (e.g., key 6: circumflex → háček → exit).
- Add layout PDF downloads.
- Add EU badge template icons for v1.2, v1.3, v1.4 matching Apple's built-in keyboard layout icon style.
- Add SVG feature card icons (dead keys, ISO enter, versions, install).

#### DevOps

- Use `*.bundle` format to group layout versions.
- Restructure project: track `src/`, `fonts/` as source, generate bundle at build time.
- Add `build-bundle.sh`, `build-dmg.sh`, `build-icons.sh`, `validate_layouts.py`, `parse_keylayout.py`.
- Add GitHub Actions workflows for build, release, website deployment.
- Add new monochrome macOS template icon that switches color with the system theme.
