#!/usr/bin/env python3
"""Type into real toolkit windows on an X display and compare the text.

Every toolkit reads Compose files with its own code. For each variant, this
types plain AltGr characters and one composition per dead key into a text field.

Usage (inside an X session):
	xvfb-run -a -s "-screen 0 1280x1024x24 -noreset" python3 Linux/scripts/test_toolkits.py <package directory> [tk gtk3 gtk4 qt5 qt6]

Without -noreset, the X server drops the keymap as soon as no program is connected.

Needs xdotool, setxkbmap, xkbcomp, and the Python bindings of the toolkits. The
package must be installed in HOME, so that the Compose file is included.
"""

import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from generate_xkb import KEYS, LAYOUT, LEVELS, compositions, load_variants

TOOLKITS = ("tk", "gtk3", "gtk4", "qt5", "qt6")
TITLE = "eurkey-test"
SHIFT, ALTGR = "50", "108"

# XKB key name → X keycode (evdev)
ROWS = (("AE", 10, 12), ("AD", 24, 12), ("AC", 38, 11), ("AB", 52, 10))
KEYCODES = {f"{row}{i + 1:02d}": first + i for row, first, count in ROWS for i in range(count)}
KEYCODES |= {"TLDE": 49, "BKSL": 51, "SPCE": 65, "LSGT": 94}


def run_tk(path):
	import tkinter
	root = tkinter.Tk()
	root.title(TITLE)
	text = tkinter.StringVar()
	text.trace_add("write", lambda *_: path.write_text(text.get(), encoding="utf-8"))
	entry = tkinter.Entry(root, textvariable=text, width=60)
	entry.pack()
	entry.focus_force()
	root.mainloop()


def run_gtk(path, version):
	import gi
	gi.require_version("Gtk", version)
	from gi.repository import GLib, Gtk
	entry = Gtk.Entry()
	entry.connect("changed", lambda e: path.write_text(e.get_text(), encoding="utf-8"))
	window = Gtk.Window(title=TITLE)
	if version == "3.0":
		window.add(entry)
		window.show_all()
	else:
		window.set_child(entry)
		window.present()
	entry.grab_focus()
	GLib.MainLoop().run()


def run_qt(path, module):
	widgets = __import__(f"{module}.QtWidgets", fromlist=["QtWidgets"])
	app = widgets.QApplication([])
	entry = widgets.QLineEdit()
	entry.setWindowTitle(TITLE)
	entry.textChanged.connect(lambda text: path.write_text(text, encoding="utf-8"))
	entry.show()
	entry.setFocus()
	getattr(app, "exec", None)() if hasattr(app, "exec") else app.exec_()


def run_app(toolkit, path):
	if toolkit == "tk":
		run_tk(path)
	elif toolkit.startswith("gtk"):
		run_gtk(path, f"{toolkit[3]}.0")
	else:
		run_qt(path, f"PyQt{toolkit[2]}")


def use_variant(package, variant):
	include = f"-I{package / 'xkb'}"
	keymap = subprocess.run(["setxkbmap", include, "-rules", "evdev", "-model", "pc105", "-layout", LAYOUT, "-variant", variant, "-print"],
		check=True, capture_output=True).stdout
	subprocess.run(["xkbcomp", "-w0", include, "-", os.environ["DISPLAY"]], input=keymap, check=True)


def press_arguments(key, level):
	modifiers = ([SHIFT] if level & 1 else []) + ([ALTGR] if level & 2 else [])
	arguments = []
	for modifier in modifiers:
		arguments += ["keydown", modifier]
	arguments += ["key", str(KEYCODES[key])]
	for modifier in reversed(modifiers):
		arguments += ["keyup", modifier]
	return arguments


def samples(data):
	"""Return a list of (presses, expected text) for a variant."""
	positions, dead, result = {}, {}, []
	for key, code in KEYS.items():
		for level, index in enumerate(LEVELS):
			entry = data["keyMaps"][index]["keys"].get(str(code), {})
			if "deadKey" in entry:
				dead[entry["deadKey"]] = (key, level)
			elif entry.get("output"):
				positions.setdefault(entry["output"], (key, level))
	for char in "aäÄßđ€œ“…":
		if char in positions:
			result.append(([positions[char]], char))
	for state, trigger in dead.items():
		options = compositions(data, state)
		base = next(b for b in options if b in positions and b.isalnum())
		result.append(([trigger, positions[base]], options[base]))
		# second key on the AltGr level, for example ` then ä
		extra = next((b for b in options if positions.get(b, ("", 0))[1] >= 2 and b.isalpha()), None)
		if extra:
			result.append(([trigger, positions[extra]], options[extra]))
		result.append(([trigger, trigger], data["deadKeys"][state]["terminator"]))
	return result


def check(toolkit, package, variant, data, path):
	use_variant(package, variant)
	path.write_text("", encoding="utf-8")
	app = subprocess.Popen([sys.executable, __file__, "--app", toolkit, str(path)])
	try:
		window = subprocess.run(["timeout", "20", "xdotool", "search", "--sync", "--onlyvisible", "--name", f"^{TITLE}$"],
			check=True, capture_output=True, text=True).stdout.split()[0]
		time.sleep(0.7)
		subprocess.run(["xdotool", "windowfocus", "--sync", window], check=True)
		time.sleep(0.3)
		failures = []
		cases = samples(data)
		typed = ""
		for presses, expected in cases:
			arguments = [argument for press in presses for argument in press_arguments(*press)]
			subprocess.run(["xdotool", *arguments], check=True)
			deadline = time.monotonic() + 1.5
			while True:
				text = path.read_text(encoding="utf-8")
				if text == typed + expected or time.monotonic() > deadline:
					break
				time.sleep(0.02)
			if text != typed + expected:
				failures.append(f"{presses}: got {text[len(typed):]!r}, expected {expected!r}")
			typed = text
		return len(cases), failures
	finally:
		app.terminate()
		app.wait()


def main():
	if len(sys.argv) == 4 and sys.argv[1] == "--app":
		run_app(sys.argv[2], Path(sys.argv[3]))
		return
	if len(sys.argv) < 2:
		sys.exit(__doc__)
	package = Path(sys.argv[1]).resolve()
	toolkits = sys.argv[2:] or TOOLKITS
	path = Path(os.environ.get("TMPDIR", "/tmp")) / "eurkey-test.txt"
	failed = False
	for toolkit in toolkits:
		for variant, (description, data, _) in load_variants().items():
			try:
				count, failures = check(toolkit, package, variant, data, path)
			except (subprocess.CalledProcessError, IndexError) as error:
				count, failures = 0, [f"window did not open: {error}"]
			print(f"{'FAIL' if failures else 'PASS'} {toolkit} {description}: {count} samples, {len(failures)} failures", flush=True)
			for failure in failures[:40]:
				print(f"  {failure}")
			failed = failed or bool(failures)
	sys.exit(1 if failed else 0)


if __name__ == "__main__":
	main()
