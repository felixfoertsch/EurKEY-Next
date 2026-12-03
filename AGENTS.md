# EurKEY Next
macOS keyboard layout bundle: EurKEY Next (main, actively developed), v1.2, v1.3, v1.4. Draft release notes: `docs/changelog-draft.md`.

## Structure
- `macOS/`: everything macOS-only (`src`, `scripts`, `spec` JSON, `icon`); builds go to `macOS/build`. `Linux/` and `Windows/`: generator, installer, and tests each; they have no layout data of their own.
- Shared at the root: `fonts/`, `spec/` (official layout PDFs), `docs/`, `eurkey-macos.eu/`, `.github/`.

## Commands
- `macOS/scripts/validate-layouts.sh` validates the layouts in `macOS/src/` against the committed specs (`macOS/scripts/validate_layouts.py`). After an intentional layout change, run `macOS/scripts/generate-specs.sh` and review the spec diff.
- `macOS/scripts/build-bundle.sh`, `macOS/scripts/build-dmg.sh`, `macOS/scripts/build-icons.sh`, `macOS/scripts/build-pdf.sh` build artifacts. `macOS/scripts/generate_layout_pdf.py` needs `fpdf2`.
- Layout sources: `macOS/src/keylayouts/EurKEY {Next,v1.2,v1.3,v1.4}.keylayout`. Parser: `macOS/scripts/parse_keylayout.py`.
- `Linux/scripts/build.sh` builds the Linux package from `macOS/src/keylayouts`. `Linux/scripts/test_xkb.py` types every key and composition through libxkbcommon, `Linux/scripts/test_install.sh` tests the installer.
- `Windows/scripts/build.sh` builds the Windows package with zig (`mise install`). `Windows/scripts/test_remote.sh <ssh host>` installs it on a Windows PC and types every key there; CI has no Windows runner, so run it before pushing a change to the Windows build or the layouts.

## Project rules
- The `.keylayout` files are the only layout source. Never edit generated Linux or Windows files; change the layout or the generator. Linux dead keys use Hangul letter keysyms, separate per variant, because the same dead key composes differently per version. Private-use characters do not work: GTK ignores Compose keys above 16 bits. `Linux/scripts/test_toolkits.py` checks GTK, Qt, and Tk.
- deploy: staged. Private first, then public: the private forge (remote `gitea`) is staging. Pushes to its `main` run `.gitea/workflows/edge.yml`, which publishes an edge release; the maintainer's own macOS and Linux machines install that. Push to GitHub (`origin`) only after it works there and Felix approves: pushes to `main` on GitHub that touch the website or layouts deploy eurkey-macos.eu directly. Everything committed becomes public later, so keep private host names out of this repository.
- `.keylayout` files declare XML 1.1 with control character references. Python's ElementTree needs preprocessing: downgrade to XML 1.0, replace `&#x000X;` references (see `parse_keylayout.py`).
- Dead key state names differ per version (v1.3 `dead: α`, v1.4 numeric, EurKEY Next key combos like `⌥m`). Match dead keys by terminator character, not state name.
- Action IDs differ per version (v1.3 `a`, `A`; v1.4 `a61`). Compare compositions by output values, not action IDs.
- `<layout>` elements cover only specific code ranges. The base keyMapSet holds all key codes; the first-seen mapSet loads all keys, later entries override only within their range.
- macOS swaps keycodes 10 and 50 on ISO keyboards: 10 is left of `1`, 50 is between Shift and Z. Keycode 10 does not exist on ANSI.
- Greek dead key terminator is α, not Ω, matching the official layout. Caps Lock = Shift in every version.
- Each version is validated against its own committed spec. EurKEY Next provides § and ± via the ⌥\ dead key for ANSI compatibility.
- v1.3 is labelled "v1.3 rc1" wherever users see it; the layout name, file names and input source ID stay "EurKEY v1.3", so existing installations keep their selected layout. It follows the official EurKEY 1.3 rc1 Windows package (2026-09-05), with two exceptions: letters that only the macOS port had are kept, and the rc1 characters for the extra ISO key are left out. v1.2 and v1.4 stay frozen on earlier states; do not port v1.3 changes to them.
- v1.2 has no ⌥\ dead key (© dead key on ⌥-). v1.4 has super/subscript numbers swapped in the α dead key compared with the 1.3 beta.
- Icons are drawn for this project (GPLv3); `macOS/scripts/build-icons.sh` renders the v1.x badge from SVG; the EurKEY Next twelve-star icon comes from `macOS/icon/icon.afdesign`. Do not add icons under other licenses.
- Windows layout DLLs only load in the shape of Windows' own: one read + execute section, file offsets equal to memory offsets, no entry point, no imports; `Windows/scripts/finish_dll.py` enforces it. Windows needs a 16-bit character per dead key that no key composes with; the math dead keys get stand-ins (`DEAD_CHAR_STAND_INS`), listed in `Windows/README.md`.
- Commits in this repository are authored, committed and signed as Felix Förtsch <mail@felixfoertsch.de>, also when an agent writes them; the clone's local Git config sets that identity and signs with his SSH key.
- Set `GH_REPO=felixfoertsch/EurKEY-Next` for `gh`: the repository is a fork, and `gh` may otherwise pick its parent.
