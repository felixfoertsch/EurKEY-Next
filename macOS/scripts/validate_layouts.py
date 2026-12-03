#!/usr/bin/env python3
"""Validate the .keylayout sources against the committed specs.

Every version is compared with its own committed spec in spec/. After an
intentional layout change, run generate-specs.sh and review the spec diff.

Every layout is also checked for undefined actions and dead key states
without a terminator.

Usage:
	python3 macOS/scripts/validate_layouts.py

Exit code 0 if all layouts pass validation, 1 if any unexpected mismatches.
"""

import json
import sys
from pathlib import Path

# import the parser
sys.path.insert(0, str(Path(__file__).parent))
from parse_keylayout import parse_keylayout, TYPING_KEY_CODES, MODIFIER_LABELS, KEY_CODE_NAMES

PROJECT_DIR = Path(__file__).parent.parent
LAYOUT_DIR = PROJECT_DIR / "src" / "keylayouts"
SPEC_DIR = PROJECT_DIR / "spec"

# keyboard types covering both mapSets (0 = ANSI/ISO, 18 = JIS)
KEYBOARD_TYPES = (0, 18)

# modifier indices that contain meaningful typing output
# (exclude index 6 = Option+Command and 7 = Control — these are system shortcuts)
VALIDATED_MODIFIER_INDICES = {"0", "1", "2", "3", "4", "5"}


def load_layout(version, keyboard_type=0):
	"""Parse the source keylayout file for the given version string."""
	path = LAYOUT_DIR / f"EurKEY {version}.keylayout"
	if not path.exists():
		print(f"ERROR: {path} not found")
		sys.exit(2)
	return parse_keylayout(str(path), keyboard_type=keyboard_type)


def load_spec(name):
	"""Load a committed spec file."""
	with open(SPEC_DIR / name, encoding="utf-8") as f:
		return json.load(f)


def check_structure(version):
	"""Return a list of internal errors in a layout (undefined references)."""
	errors = set()
	for keyboard_type in KEYBOARD_TYPES:
		data = load_layout(version, keyboard_type)
		for key_map in data["keyMaps"].values():
			for code, key in key_map["keys"].items():
				if "action" in key and key["action"] not in data["actions"]:
					errors.add(f"{key_map['label']} code {code}: undefined action {key['action']!r}")
		for action_id, states in data["actions"].items():
			for state, value in states.items():
				if state == "next":
					next_state = value
				elif state != "none" and len(value) > 1 and value.startswith("→"):
					# the parser marks chained dead keys as "→state"
					next_state = value[1:]
				else:
					continue
				if next_state not in data["terminators"]:
					errors.add(f"action {action_id!r}: state {next_state!r} has no terminator")
	return sorted(errors)


def compare_key_maps(reference, target):
	"""Compare key maps between reference and target layouts.

	Returns a list of (modifier_label, key_name, code, ref_output, target_output) tuples
	for each mismatch.
	"""
	mismatches = []

	# build terminator→state name maps for dead key comparison
	# build state_name→terminator for both versions
	ref_state_to_term = {name: dk["terminator"] for name, dk in reference["deadKeys"].items()}
	tgt_state_to_term = {name: dk["terminator"] for name, dk in target["deadKeys"].items()}

	for idx_str in sorted(VALIDATED_MODIFIER_INDICES):
		ref_km = reference["keyMaps"].get(idx_str, {}).get("keys", {})
		tgt_km = target["keyMaps"].get(idx_str, {}).get("keys", {})
		mod_label = MODIFIER_LABELS.get(int(idx_str), f"Index {idx_str}")

		for code_str in sorted(ref_km.keys() | tgt_km.keys(), key=int):
			code = int(code_str)
			if code not in TYPING_KEY_CODES:
				continue

			ref_key = ref_km.get(code_str, {})
			tgt_key = tgt_km.get(code_str, {})

			ref_output = ref_key.get("output", "")
			tgt_output = tgt_key.get("output", "")
			ref_dead = ref_key.get("deadKey", "")
			tgt_dead = tgt_key.get("deadKey", "")

			key_name = KEY_CODE_NAMES.get(code, f"code{code}")

			# compare dead keys by terminator (state names may differ)
			if ref_dead or tgt_dead:
				ref_term = ref_state_to_term.get(ref_dead, ref_dead)
				tgt_term = tgt_state_to_term.get(tgt_dead, tgt_dead)
				if ref_term == tgt_term:
					continue  # same dead key, different name
				# dead keys differ
				ref_display = f"[dead: {ref_dead} → {ref_term}]"
				tgt_display = f"[dead: {tgt_dead} → {tgt_term}]" if tgt_dead else tgt_output or "[missing]"
				mismatches.append((mod_label, key_name, code, ref_display, tgt_display))
				continue

			# compare regular outputs
			if ref_output != tgt_output:
				if not tgt_output and not tgt_dead:
					tgt_display = "[missing]"
				else:
					tgt_display = tgt_output
				mismatches.append((mod_label, key_name, code, ref_output, tgt_display))

	return mismatches


def _build_terminator_map(data):
	"""Build a mapping from terminator character → dead key data.

	Different layout versions may use different state names (e.g., "dead: ^" vs "7")
	but the same terminator character. This allows matching by terminator.
	"""
	return {dk["terminator"]: (name, dk) for name, dk in data["deadKeys"].items()}


def _compositions_by_base(data, dead_key):
	"""Map the typed character to the composed character for a dead key.

	Action IDs differ between versions (e.g., "a" vs "a61"), so compositions
	are keyed by what the action outputs on its own.
	"""
	result = {}
	for action_id, composed in dead_key["compositions"].items():
		action = data["actions"][action_id]
		if "none" in action:
			base = action["none"]
		else:
			# a dead key action: identify it by its terminator
			base = f"dead {data['terminators'].get(action.get('next'), action_id)}"
		result[base] = composed
	return result


def compare_dead_keys(reference, target):
	"""Compare dead key compositions between reference and target.

	Matches dead key states by their terminator character (since state names
	may differ between versions), then compares what each typed character
	composes to.

	Returns a list of (dead_key, detail, ref_value, target_value) tuples.
	"""
	mismatches = []

	ref_by_term = _build_terminator_map(reference)
	tgt_by_term = _build_terminator_map(target)

	for terminator in sorted(ref_by_term.keys() | tgt_by_term.keys()):
		if terminator not in tgt_by_term:
			mismatches.append((terminator, "*", "present", "missing"))
			continue
		if terminator not in ref_by_term:
			mismatches.append((terminator, "*", "missing", "present"))
			continue

		ref_comps = _compositions_by_base(reference, ref_by_term[terminator][1])
		tgt_comps = _compositions_by_base(target, tgt_by_term[terminator][1])

		for base in sorted(ref_comps.keys() | tgt_comps.keys()):
			want, got = ref_comps.get(base), tgt_comps.get(base)
			if want != got:
				mismatches.append((terminator, format_char_display(base), want or "missing", got or "missing"))

	return mismatches


def format_char_display(c):
	"""Format a character for display."""
	if not c or c in ("[missing]", "missing", "present"):
		return c
	if len(c) == 1:
		cp = ord(c)
		if cp < 0x20 or cp == 0x7F:
			return f"U+{cp:04X}"
	return c


VERSIONS = {
	"v1.2": "eurkey-v1.2-parsed.json",
	"v1.3": "eurkey-v1.3-reference.json",
	"v1.4": "eurkey-v1.4-parsed.json",
	"Next": "eurkey-next-parsed.json",
}


def validate_version(version):
	"""Validate a single version. Returns (pass, problem_count)."""
	target = load_layout(version)

	print(f"\n{'='*60}")
	print(f"  Validating EurKEY {version} against {VERSIONS[version]}")
	print(f"{'='*60}")

	errors = check_structure(version)
	reference = load_spec(VERSIONS[version])
	key_mismatches = compare_key_maps(reference, target)
	dk_mismatches = compare_dead_keys(reference, target)

	total = len(errors) + len(key_mismatches) + len(dk_mismatches)

	if errors:
		print(f"\n  Structural errors ({len(errors)}):")
		for error in errors:
			print(f"    {error}")

	if key_mismatches:
		print(f"\n  Key mapping mismatches ({len(key_mismatches)}):")
		for mod_label, key_name, code, ref_out, tgt_out in key_mismatches:
			print(f"    {mod_label:>14s} | {key_name:>12s} (code {code:>3d}): "
				f"ref={format_char_display(ref_out)} got={format_char_display(tgt_out)}")

	if dk_mismatches:
		print(f"\n  Dead key mismatches ({len(dk_mismatches)}):")
		for state, action_id, ref_out, tgt_out in dk_mismatches:
			print(f"    {state:>12s} + {action_id}: "
				f"ref={format_char_display(ref_out)} got={format_char_display(tgt_out)}")

	if total == 0:
		print(f"\n  PASS — no unexpected mismatches")
	else:
		print(f"\n  FAIL — {total} unexpected mismatch(es)")

	return total == 0, total


def main():
	print("EurKEY Next Layout Validation")

	all_pass = True
	total_mismatches = 0

	for version in VERSIONS:
		passed, count = validate_version(version)
		if not passed:
			all_pass = False
		total_mismatches += count

	print(f"\n{'='*60}")
	if all_pass:
		print("  ALL LAYOUTS PASS ✓")
	else:
		print(f"  VALIDATION FAILED — {total_mismatches} total mismatch(es)")
	print(f"{'='*60}")

	sys.exit(0 if all_pass else 1)


if __name__ == "__main__":
	main()
