# EurKEY-macOS
macOS keyboard layout bundle: EurKEY Next (main, actively developed), v1.2, v1.3, v1.4. v1.3 is the validation baseline (`spec/eurkey-v1.3-reference.json`). Draft release notes: `docs/changelog-draft.md`.

## Commands
- `scripts/validate-layouts.sh` validates layouts against the v1.3 reference (`scripts/validate_layouts.py`).
- `scripts/build-bundle.sh`, `scripts/build-dmg.sh`, `scripts/build-icons.sh`, `scripts/build-pdf.sh` build artifacts. `scripts/generate_layout_pdf.py` needs `fpdf2`.
- Layout sources: `src/keylayouts/EurKEY {Next,v1.2,v1.3,v1.4}.keylayout`. Parser: `scripts/parse_keylayout.py`.

## Project rules
- `.keylayout` files declare XML 1.1 with control character references. Python's ElementTree needs preprocessing: downgrade to XML 1.0, replace `&#x000X;` references (see `parse_keylayout.py`).
- Dead key state names differ per version (v1.3 `dead: α`, v1.4 numeric, EurKEY Next key combos like `⌥m`). Match dead keys by terminator character, not state name.
- Action IDs differ per version (v1.3 `a`, `A`; v1.4 `a61`). Compare compositions by output values, not action IDs.
- `<layout>` elements cover only specific code ranges. The base keyMapSet holds all key codes; the first-seen mapSet loads all keys, later entries override only within their range.
- macOS swaps keycodes 10 and 50 on ISO keyboards: 10 is left of `1`, 50 is between Shift and Z. Keycode 10 does not exist on ANSI.
- Greek dead key terminator is α, not Ω, matching the official spec. Caps Lock = Shift in every version.
- EurKEY Next is skipped in validation. It provides § and ± via the ⌥\ dead key for ANSI compatibility.
- Known intentional differences from v1.3:
	- v1.2: no ⌥\ dead key (© dead key on ⌥-); § on ⌥⇧S instead of ẞ; № on ⌥⇧- instead of ✗.
	- v1.4: swapped super/subscript numbers in the α dead key; extra ¬ composition in the negation dead key (Ukelele artifact).
- `gh` needs `GH_REPO=felixfoertsch/EurKEY-macOS` because the `upstream` remote conflicts.
