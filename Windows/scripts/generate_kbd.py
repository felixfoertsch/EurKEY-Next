#!/usr/bin/env python3
"""Generate the Windows layouts from the macOS .keylayout sources.

Writes one C source per EurKEY version that compiles into a keyboard layout
DLL, and tests.json with what every key and dead key has to type, taken from
the macOS layouts for Windows/scripts/test_windows.ps1.

The tables follow the layout of the system's own kbdus.dll and kbdusx.dll. The
pointer type is a macro, so the same source also builds the 32-bit copy for
32-bit programs on 64-bit Windows, which keeps 64-bit pointers.

Usage:
	python3 Windows/scripts/generate_kbd.py <output directory>
"""

import json
import sys
import unicodedata
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_DIR / "macOS" / "scripts"))
from parse_keylayout import parse_keylayout

# file stem → (macOS layout name, name in Windows, number). The number makes the
# KLID a<number>0409 (custom layouts start with a, all four are English (US))
# and the layout ID 0<number>, which Windows needs unique among all layouts.
LAYOUTS = {
	"kbdeurkeynext": ("EurKEY Next", "EurKEY Next", "e71"),
	"kbdeurkey14": ("EurKEY v1.4", "EurKEY v1.4", "e72"),
	"kbdeurkey13": ("EurKEY v1.3", "EurKEY v1.3 rc1", "e73"),
	"kbdeurkey12": ("EurKEY v1.2", "EurKEY v1.2", "e74"),
}

# (virtual key, scan code, macOS key code) of every key the layouts change. The
# virtual keys stay those of the US layout, so shortcuts keep their places.
KEYS = [
	(0xC0, 0x29, 50), (0x31, 0x02, 18), (0x32, 0x03, 19), (0x33, 0x04, 20), (0x34, 0x05, 21),
	(0x35, 0x06, 23), (0x36, 0x07, 22), (0x37, 0x08, 26), (0x38, 0x09, 28), (0x39, 0x0A, 25),
	(0x30, 0x0B, 29), (0xBD, 0x0C, 27), (0xBB, 0x0D, 24),
	(0x51, 0x10, 12), (0x57, 0x11, 13), (0x45, 0x12, 14), (0x52, 0x13, 15), (0x54, 0x14, 17),
	(0x59, 0x15, 16), (0x55, 0x16, 32), (0x49, 0x17, 34), (0x4F, 0x18, 31), (0x50, 0x19, 35),
	(0xDB, 0x1A, 33), (0xDD, 0x1B, 30),
	(0x41, 0x1E, 0), (0x53, 0x1F, 1), (0x44, 0x20, 2), (0x46, 0x21, 3), (0x47, 0x22, 5),
	(0x48, 0x23, 4), (0x4A, 0x24, 38), (0x4B, 0x25, 40), (0x4C, 0x26, 37), (0xBA, 0x27, 41),
	(0xDE, 0x28, 39), (0xDC, 0x2B, 42),
	# PC keyboards have the grave accent key left of 1 and the extra ISO key next to left Shift
	(0xE2, 0x56, 10),
	(0x5A, 0x2C, 6), (0x58, 0x2D, 7), (0x43, 0x2E, 8), (0x56, 0x2F, 9), (0x42, 0x30, 11),
	(0x4E, 0x31, 45), (0x4D, 0x32, 46), (0xBC, 0x33, 43), (0xBE, 0x34, 47), (0xBF, 0x35, 44),
	(0x20, 0x39, 49),
]

# macOS modifier index per column: base, Shift, AltGr, Shift+AltGr
LEVELS = ("0", "1", "3", "4")

# Columns 4 and 5 (Ctrl, Shift+Ctrl) and the keys that type nothing printable,
# as in kbdusx.dll.
NONE, DEAD = 0xF000, 0xF001
CONTROL = {
	0xDB: (0x1B, NONE), 0xDD: (0x1D, NONE), 0xDC: (0x1C, NONE), 0xE2: (0x1C, NONE),
	0x20: (0x20, NONE), 0x32: (NONE, 0x00), 0x36: (NONE, 0x1E), 0xBD: (NONE, 0x1F),
}
SYSTEM_KEYS = [
	(0x08, [0x08, 0x08, NONE, NONE, 0x7F, NONE]),
	(0x1B, [0x1B, 0x1B, NONE, NONE, 0x1B, NONE]),
	(0x0D, [0x0D, 0x0D, NONE, NONE, 0x0A, NONE]),
	(0x03, [0x03, 0x03, NONE, NONE, 0x03, NONE]),
	(0x09, [0x09, 0x09, NONE, NONE, NONE, NONE]),
	(0x6E, [0x2E, 0x2E, NONE, NONE, NONE, NONE]),
	(0x6B, [0x2B, 0x2B, NONE, NONE, NONE, NONE]),
	(0x6F, [0x2F, 0x2F, NONE, NONE, NONE, NONE]),
	(0x6A, [0x2A, 0x2A, NONE, NONE, NONE, NONE]),
	(0x6D, [0x2D, 0x2D, NONE, NONE, NONE, NONE]),
]
CAPLOK, CAPLOKALTGR = 0x01, 0x04

# Windows identifies a dead key by its character, and a second press of the
# dead key composes with that character. Where the macOS character does not
# fit, the math dead key of the frozen versions gets a stand-in: the space and =
# compose with it. EurKEY Next uses ∏, which works everywhere.
DEAD_CHAR_STAND_INS = {" ": "\u00a0", "=": "\ua78a"}

# Scan code → virtual key, and the key names, copied from kbdus.dll
VSC_TO_VK = [
	0xFF, 0x1B, 0x31, 0x32, 0x33, 0x34, 0x35, 0x36, 0x37, 0x38, 0x39, 0x30, 0xBD, 0xBB, 0x08, 0x09,
	0x51, 0x57, 0x45, 0x52, 0x54, 0x59, 0x55, 0x49, 0x4F, 0x50, 0xDB, 0xDD, 0x0D, 0xA2, 0x41, 0x53,
	0x44, 0x46, 0x47, 0x48, 0x4A, 0x4B, 0x4C, 0xBA, 0xDE, 0xC0, 0xA0, 0xDC, 0x5A, 0x58, 0x43, 0x56,
	0x42, 0x4E, 0x4D, 0xBC, 0xBE, 0xBF, 0x1A1, 0x26A, 0xA4, 0x20, 0x14, 0x70, 0x71, 0x72, 0x73, 0x74,
	0x75, 0x76, 0x77, 0x78, 0x79, 0x390, 0x291, 0xC24, 0xC26, 0xC21, 0x6D, 0xC25, 0xC0C, 0xC27, 0x6B, 0xC23,
	0xC28, 0xC22, 0xC2D, 0xC2E, 0x2C, 0xFF, 0xE2, 0x7A, 0x7B, 0x0C, 0xEE, 0xF1, 0xEA, 0xF9, 0xF5, 0xF3,
	0xFF, 0xFF, 0xFB, 0x2F, 0x7C, 0x7D, 0x7E, 0x7F, 0x80, 0x81, 0x82, 0x83, 0x84, 0x85, 0x86, 0xED,
	0xFF, 0xE9, 0xFF, 0xC1, 0xFF, 0xFF, 0x87, 0xFF, 0xFF, 0xFF, 0xFF, 0xEB, 0x09, 0xFF, 0xC2,
]
VSC_TO_VK_E0 = [
	(0x10, 0x1B1), (0x19, 0x1B0), (0x1D, 0x1A3), (0x20, 0x1AD), (0x21, 0x1B7), (0x22, 0x1B3),
	(0x24, 0x1B2), (0x2E, 0x1AE), (0x30, 0x1AF), (0x32, 0x1AC), (0x35, 0x16F), (0x37, 0x12C),
	(0x38, 0x1A5), (0x47, 0x124), (0x48, 0x126), (0x49, 0x121), (0x4B, 0x125), (0x4D, 0x127),
	(0x4F, 0x123), (0x50, 0x128), (0x51, 0x122), (0x52, 0x12D), (0x53, 0x12E), (0x5B, 0x15B),
	(0x5C, 0x15C), (0x5D, 0x15D), (0x5F, 0x15F), (0x65, 0x1AA), (0x66, 0x1AB), (0x67, 0x1A8),
	(0x68, 0x1A9), (0x69, 0x1A7), (0x6A, 0x1A6), (0x6B, 0x1B6), (0x6C, 0x1B4), (0x6D, 0x1B5),
	(0x1C, 0x10D), (0x46, 0x103),
]
VSC_TO_VK_E1 = [(0x1D, 0x13)]
KEY_NAMES = [
	(0x01, "Esc"), (0x0E, "Backspace"), (0x0F, "Tab"), (0x1C, "Enter"), (0x1D, "Ctrl"), (0x2A, "Shift"),
	(0x36, "Right Shift"), (0x37, "Num *"), (0x38, "Alt"), (0x39, "Space"), (0x3A, "Caps Lock"),
	(0x3B, "F1"), (0x3C, "F2"), (0x3D, "F3"), (0x3E, "F4"), (0x3F, "F5"), (0x40, "F6"), (0x41, "F7"),
	(0x42, "F8"), (0x43, "F9"), (0x44, "F10"), (0x45, "Pause"), (0x46, "Scroll Lock"), (0x47, "Num 7"),
	(0x48, "Num 8"), (0x49, "Num 9"), (0x4A, "Num -"), (0x4B, "Num 4"), (0x4C, "Num 5"), (0x4D, "Num 6"),
	(0x4E, "Num +"), (0x4F, "Num 1"), (0x50, "Num 2"), (0x51, "Num 3"), (0x52, "Num 0"), (0x53, "Num Del"),
	(0x54, "Sys Req"), (0x57, "F11"), (0x58, "F12"), (0x7C, "F13"), (0x7D, "F14"), (0x7E, "F15"),
	(0x7F, "F16"), (0x80, "F17"), (0x81, "F18"), (0x82, "F19"), (0x83, "F20"), (0x84, "F21"),
	(0x85, "F22"), (0x86, "F23"), (0x87, "F24"),
]
KEY_NAMES_EXT = [
	(0x1C, "Num Enter"), (0x1D, "Right Ctrl"), (0x35, "Num /"), (0x37, "Prnt Scrn"), (0x38, "Right Alt"),
	(0x45, "Num Lock"), (0x46, "Break"), (0x47, "Home"), (0x48, "Up"), (0x49, "Page Up"), (0x4B, "Left"),
	(0x4D, "Right"), (0x4F, "End"), (0x50, "Down"), (0x51, "Page Down"), (0x52, "Insert"), (0x53, "Delete"),
	(0x54, "<00>"), (0x56, "Help"), (0x5B, "Left Windows"), (0x5C, "Right Windows"), (0x5D, "Application"),
]

HEADER = """// Generated by Windows/scripts/generate_kbd.py from the macOS layouts. Do not edit.
#include <stdint.h>

// The 32-bit copy for 32-bit programs keeps the 64-bit layout of the tables
#ifdef EURKEY_WOW64
typedef struct { const void *p; uint32_t high; } __attribute__((aligned(8))) kptr;
#define P(x) { (const void *)(x), 0 }
#else
typedef const void *kptr;
#define P(x) ((const void *)(x))
#endif

typedef struct { uint8_t vk, bits; } vk_to_bit;
typedef struct { kptr vk_to_bit; uint16_t max_bits; uint8_t mod_number[8]; } modifiers;
typedef struct { uint8_t vk, attributes; uint16_t wch[6]; } vk_to_wchars6;
typedef struct { uint8_t vk, attributes; uint16_t wch[1]; } vk_to_wchars1;
typedef struct { kptr rows; uint8_t columns, row_size; } vk_to_wchar_table;
typedef struct { uint32_t both; uint16_t composed, flags; } dead_key;
typedef struct { uint8_t vsc; kptr name; } vsc_name;
typedef struct { uint8_t vsc; uint16_t vk; } vsc_vk;
typedef struct {
	kptr modifiers, vk_to_wchar_tables, dead_keys, key_names, key_names_ext, key_names_dead, vsc_to_vk;
	uint8_t max_vsc_to_vk;
	kptr vsc_to_vk_e0, vsc_to_vk_e1;
	uint32_t locale_flags;
	uint8_t max_ligature, ligature_size;
	kptr ligatures;
	uint32_t type, subtype;
} kbd_tables;
"""


def char_code(char, what):
	"""Return the UTF-16 code of a single character."""
	if len(char) != 1 or ord(char) > 0xFFFF or ord(char) < 0x20 or ord(char) == 0x7F:
		raise ValueError(f"{what}: Windows cannot type {char!r} from a key")
	return ord(char)


def dead_char(terminator):
	return DEAD_CHAR_STAND_INS.get(terminator, terminator)


def load_layouts():
	"""Parse all layouts. Returns stem → (name, number, data)."""
	result = {}
	for stem, (source, name, number) in LAYOUTS.items():
		data = parse_keylayout(str(PROJECT_DIR / "macOS" / "src" / "keylayouts" / f"{source}.keylayout"))
		chars = [dead_char(info["terminator"]) for info in data["deadKeys"].values()]
		if len(set(chars)) != len(chars):
			raise ValueError(f"{source}: two dead keys share a character")
		result[stem] = (name, number, data)
	return result


def key_entry(data, code, index):
	return data["keyMaps"][index]["keys"].get(str(code), {})


def compositions(data, state):
	"""Return typed character → composed text for a dead key."""
	result = {}
	for action_id, composed in data["deadKeys"][state]["compositions"].items():
		base = data["actions"][action_id].get("none")
		if base is None:
			continue  # the dead key itself
		if composed.startswith("→") and len(composed) > 1:
			raise ValueError(f"chained dead key not supported: {state!r} {base!r}")
		result[base] = composed
	return result


# macOS modifier index with Caps Lock per base column: base, AltGr
CAPS_LEVELS = {"0": "2", "3": "5"}


def caps_lock(data, code, index):
	"""Return what Caps Lock types on a level, or None where it changes nothing.

	On macOS Caps Lock acts like Shift on every key. Windows layouts, like the
	Linux build, keep that to letters, so a number row stays a number row.
	"""
	plain = key_entry(data, code, index).get("output", "")
	caps = key_entry(data, code, CAPS_LEVELS[index]).get("output", "")
	if not plain.isalpha() or not caps or caps == plain:
		return None
	return caps


def wchars_rows(data):
	"""Return the rows of the six-column table as (vk, attributes, six codes)."""
	rows = []
	for vk, _, code in KEYS:
		columns, dead = [], []
		for index in LEVELS:
			entry = key_entry(data, code, index)
			if "deadKey" in entry:
				columns.append(DEAD)
				dead.append(char_code(dead_char(data["deadKeys"][entry["deadKey"]]["terminator"]), f"dead key on {vk:#x}"))
			else:
				output = entry.get("output", "")
				columns.append(char_code(output, f"key {vk:#x} level {index}") if output else NONE)
				dead.append(NONE)
		columns += CONTROL.get(vk, (NONE, NONE))
		# Windows types the Shift column with Caps Lock, so that has to match macOS
		attributes = 0
		for flag, index, shifted in ((CAPLOK, "0", columns[1]), (CAPLOKALTGR, "3", columns[3])):
			caps = caps_lock(data, code, index)
			if caps is not None:
				if shifted in (NONE, DEAD) or chr(shifted) != caps:
					raise ValueError(f"key {vk:#x}: Caps Lock types {caps!r}, Shift something else")
				attributes |= flag
		rows.append((vk, attributes, columns))
		if DEAD in columns:
			# the character of each dead key follows its row
			rows.append((0xFF, 0, dead + [NONE, NONE]))
	rows += [(vk, 0, columns) for vk, columns in SYSTEM_KEYS]
	return rows


def dead_key_entries(data):
	"""Return (dead character, typed character, composed character) for every composition."""
	entries = {}
	for state, info in data["deadKeys"].items():
		accent = ord(dead_char(info["terminator"]))
		for base, composed in compositions(data, state).items():
			entries[(accent, char_code(base, f"{state!r} + {base!r}"))] = char_code(composed, f"{state!r} + {base!r}")
		# pressed twice, a dead key types its own character, or its stand-in
		terminator = info["terminator"]
		own = ord(terminator) if len(terminator) == 1 and ord(terminator) <= 0xFFFF else accent
		if entries.setdefault((accent, accent), own) != own:
			raise ValueError(f"{state!r}: its character {chr(accent)!r} composes with the dead key")
	return [(accent, base, composed) for (accent, base), composed in entries.items()]


def c_string(text):
	return 'u"' + "".join(c if 0x20 <= ord(c) < 0x7F and c not in '"\\' else f'\\x{ord(c):04x}""' for c in text) + '"'


def generate_source(name, data):
	lines = [HEADER, f"// {name}", ""]
	lines += [
		"static const vk_to_bit vk_to_bits[] = { { 0x10, 1 }, { 0x11, 2 }, { 0x12, 4 }, { 0, 0 } };",
		"// none, Shift, Ctrl, Shift+Ctrl, Alt, Shift+Alt, AltGr, Shift+AltGr",
		"static const modifiers char_modifiers = { P(vk_to_bits), 7, { 0, 1, 4, 5, 15, 15, 2, 3 } };",
		"",
		"static const vk_to_wchars6 wchars6[] = {",
	]
	for vk, attributes, columns in wchars_rows(data):
		lines.append(f"\t{{ 0x{vk:02x}, {attributes}, {{ {', '.join(f'0x{c:04x}' for c in columns)} }} }},")
	lines += ["\t{ 0, 0, { 0 } },", "};", "", "static const vk_to_wchars1 wchars1[] = {"]
	lines += [f"\t{{ 0x{0x60 + n:02x}, 0, {{ 0x{0x30 + n:04x} }} }}," for n in range(10)]
	lines += [
		"\t{ 0, 0, { 0 } },", "};", "",
		"static const vk_to_wchar_table wchar_tables[] = {",
		"\t{ P(wchars6), 6, sizeof(vk_to_wchars6) },",
		"\t{ P(wchars1), 1, sizeof(vk_to_wchars1) },",
		"\t{ P(0), 0, 0 },", "};", "", "static const dead_key dead_keys[] = {",
	]
	for accent, base, composed in dead_key_entries(data):
		lines.append(f"\t{{ 0x{accent:04x}{base:04x}, 0x{composed:04x}, 0 }},")
	lines += ["\t{ 0, 0, 0 },", "};", ""]
	for table, names in (("key_names", KEY_NAMES), ("key_names_ext", KEY_NAMES_EXT)):
		lines.append(f"static const vsc_name {table}[] = {{")
		lines += [f"\t{{ 0x{vsc:02x}, P({c_string(text)}) }}," for vsc, text in names]
		lines += ["\t{ 0, P(0) },", "};", ""]
	lines.append("static const kptr key_names_dead[] = {")
	for info in data["deadKeys"].values():
		terminator = info["terminator"]
		label = unicodedata.name(terminator[0], "DEAD KEY") if terminator.strip() else "MATH"
		lines.append(f"\tP({c_string(dead_char(terminator) + label)}),")
	lines += ["\tP(0),", "};", ""]
	lines.append(f"static const uint16_t vsc_to_vk[] = {{ {', '.join(f'0x{v:03x}' for v in VSC_TO_VK)} }};")
	for table, pairs in (("vsc_to_vk_e0", VSC_TO_VK_E0), ("vsc_to_vk_e1", VSC_TO_VK_E1)):
		lines.append(f"static const vsc_vk {table}[] = {{ {' '.join(f'{{ 0x{s:02x}, 0x{v:03x} }},' for s, v in pairs)} {{ 0, 0 }} }};")
	lines += [
		"",
		"static const kbd_tables tables = {",
		"\tP(&char_modifiers), P(wchar_tables), P(dead_keys), P(key_names), P(key_names_ext), P(key_names_dead), P(vsc_to_vk),",
		f"\t{len(VSC_TO_VK)},",
		"\tP(vsc_to_vk_e0), P(vsc_to_vk_e1),",
		"\t0x00010001, // AltGr, table version 1",
		"\t0, 0, P(0),",
		"\t0, 0,",
		"};",
		"",
		"const kbd_tables *KbdLayerDescriptor(void) { return &tables; }",
		"",
	]
	return "\n".join(lines)


def expectations(data):
	"""What the macOS layout types, for the test on Windows."""
	keys, dead, positions, caps = [], {}, {}, []
	for vk, vsc, code in KEYS:
		for level, index in ((0, "0"), (2, "3")):
			if "deadKey" not in key_entry(data, code, index):
				text = caps_lock(data, code, index) or key_entry(data, code, index).get("output", "")
				caps.append({"vk": vk, "vsc": vsc, "level": level, "text": text})
		for level, index in enumerate(LEVELS):
			entry = key_entry(data, code, index)
			if "deadKey" in entry:
				dead[entry["deadKey"]] = [vk, vsc, level]
				keys.append({"vk": vk, "vsc": vsc, "level": level, "dead": True})
			else:
				output = entry.get("output", "")
				keys.append({"vk": vk, "vsc": vsc, "level": level, "text": output})
				positions.setdefault(output, [vk, vsc, level])
	result = []
	for state, info in data["deadKeys"].items():
		press = dead[state]
		twice = {"name": f"{info['terminator']} twice", "keys": [press, press], "text": info["terminator"]}
		if len(info["terminator"]) > 1 or ord(info["terminator"]) > 0xFFFF:
			# a known difference, see Windows/README.md
			twice["text"] = dead_char(info["terminator"])
		result.append(twice)
		for base, composed in compositions(data, state).items():
			result.append({"name": f"{info['terminator']} + {base}", "keys": [press, positions[base]], "text": composed})
	return {"keys": keys, "compositions": result, "capsLock": caps}


def main():
	if len(sys.argv) != 2:
		sys.exit(__doc__)
	out = Path(sys.argv[1])
	out.mkdir(parents=True, exist_ok=True)
	layouts, tests = [], {}
	for stem, (name, number, data) in load_layouts().items():
		path = out / f"{stem}.c"
		path.write_text(generate_source(name, data), encoding="utf-8")
		print(f"Written: {path}")
		layout = {"file": f"{stem}.dll", "klid": f"a{number}0409", "layoutId": f"0{number}", "name": name}
		layouts.append(layout)
		tests[stem] = {**layout, **expectations(data)}
	for path, content in ((out / "layouts.json", layouts), (out / "tests.json", tests)):
		path.write_text(json.dumps(content, ensure_ascii=False, indent="\t") + "\n", encoding="utf-8")
		print(f"Written: {path}")


if __name__ == "__main__":
	main()
