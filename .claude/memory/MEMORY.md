# EurKEY-macOS Project Memory

## Project overview
macOS keyboard layout bundle with 4 layouts: EurKEY Next (main, recommended), v1.2, v1.3, v1.4. v1.3 is the spec baseline for validation. EurKEY Next (formerly v2.0) is the actively developed edition.

## Key architecture
- `.keylayout` files use XML 1.1 with control character references → Python's ElementTree needs preprocessing (downgrade to XML 1.0, replace `&#x000X;` references)
- Dead key state naming differs between versions: v1.3 uses `dead: α`, v1.4 uses numeric names (`6`), EurKEY Next uses key combo names (`⌥m`). Match by terminator character, not state name.
- Action IDs also differ: v1.3 uses character names (`a`, `A`), v1.4 uses numbered (`a61`, `a30`). Compare compositions by output values, not action IDs.
- Parser bug fix: keylayout `<layout>` elements only cover specific code ranges; the base keyMapSet contains ALL key codes. First-seen mapSet loads all keys; subsequent entries only override within their range.
- macOS swaps keycodes 10 and 50 on ISO keyboards: keycode 10 = left of `1`, keycode 50 = between Shift and Z. On ANSI, keycode 10 does not exist.

## Known version differences
- **v1.2 vs v1.3:** no ⌥\ dead key (has © dead key on Option+- instead); § instead of ẞ on ⌥⇧S; № instead of ✗ on ⌥⇧-
- **v1.4 vs v1.3:** swapped super/subscript numbers in α dead key; extra ¬ composition in negation dead key (Ukelele artifact)
- **EurKEY Next:** completely different, skipped in validation. § and ± accessible via ⌥\ dead key (⌥\ then s → §, ⌥\ then S → ±), ensuring ANSI compatibility.
- **All versions:** Greek dead key terminator is α (not Ω), matching official spec. Caps Lock = Shift everywhere, no special bindings.

## Important file paths
- Main layout: `src/keylayouts/EurKEY Next.keylayout`
- Legacy layouts: `src/keylayouts/EurKEY {version}.keylayout`
- Parser: `scripts/parse_keylayout.py`
- Validator: `scripts/validate_layouts.py`
- Build: `scripts/build-bundle.sh`
- DMG: `scripts/build-dmg.sh`
- PDF generator: `scripts/generate_layout_pdf.py` (requires fpdf2)
- Reference spec: `spec/eurkey-v1.3-reference.json`
- Windows spec reference: `spec/windows/` (binary .dll files, not parseable)

## GitHub issues status (as of 2026-03-22)
- #17 (ANSI layout) is open — addressed by adding §/± to ⌥\ dead key in EurKEY Next
- #5 (printable stickers) is open — labeled "enhancement", deferred
- All other issues closed
- GitHub remote uses `GH_REPO=felixfoertsch/EurKEY-macOS` env var (upstream remote conflicts with gh CLI)

## Conventions
- [Modifier key order](feedback_modifier_key_order.md) — Apple canonical: Fn, Control, Option, Shift, Command

## Release prep
- [Changelog draft](project_changelog_draft.md) — saved from README, ready for release notes
