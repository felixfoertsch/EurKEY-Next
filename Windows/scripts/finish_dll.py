#!/usr/bin/env python3
"""Check a keyboard layout DLL and write its checksum.

Windows loads a layout only in the shape of its own layout DLLs: one section
that holds code and tables, the same offsets in the file as in memory, no
imports, and KbdLayerDescriptor as its only export. The checksum is set like
in those DLLs.

Usage:
	python3 Windows/scripts/finish_dll.py <dll>...
"""

import struct
import sys
from pathlib import Path


def sections(image, header):
	count = struct.unpack_from("<H", image, header + 6)[0]
	table = header + 24 + struct.unpack_from("<H", image, header + 20)[0]
	for i in range(count):
		entry = table + 40 * i
		name = image[entry:entry + 8].rstrip(b"\0").decode()
		size, address, raw_size, raw_offset = struct.unpack_from("<IIII", image, entry + 8)
		yield name, address, size, raw_offset


def check(image):
	"""Raise ValueError if Windows would not load the DLL as a layout."""
	header = struct.unpack_from("<I", image, 0x3C)[0]
	optional = header + 24
	directories = optional + (112 if struct.unpack_from("<H", image, optional)[0] == 0x20B else 96)
	if struct.unpack_from("<I", image, optional + 16)[0]:
		raise ValueError("has an entry point")
	export_address, export_size, _, import_size = struct.unpack_from("<IIII", image, directories)
	if import_size:
		raise ValueError("imports functions")
	found = list(sections(image, header))
	if [name for name, *_ in found] != [".data", ".reloc"]:
		raise ValueError(f"has sections {[name for name, *_ in found]}, expected .data and .reloc")
	for name, address, _, raw_offset in found:
		if address != raw_offset:
			raise ValueError(f"{name} is at {raw_offset:#x} in the file but {address:#x} in memory")
	exports = export_address  # the file offset equals the address, checked above
	names, name_table = struct.unpack_from("<I", image, exports + 24)[0], struct.unpack_from("<I", image, exports + 32)[0]
	if names != 1:
		raise ValueError(f"exports {names} names")
	name = struct.unpack_from("<I", image, name_table)[0]
	if image[name:image.index(b"\0", name)] != b"KbdLayerDescriptor":
		raise ValueError("does not export KbdLayerDescriptor")


def write_checksum(image):
	header = struct.unpack_from("<I", image, 0x3C)[0]
	field = header + 24 + 64
	struct.pack_into("<I", image, field, 0)
	total = 0
	for (word,) in struct.iter_unpack("<H", image[:len(image) & ~1]):
		total += word
		total = (total & 0xFFFF) + (total >> 16)
	if len(image) & 1:
		total += image[-1]
		total = (total & 0xFFFF) + (total >> 16)
	struct.pack_into("<I", image, field, ((total & 0xFFFF) + (total >> 16)) + len(image))


def main():
	if len(sys.argv) < 2:
		sys.exit(__doc__)
	for argument in sys.argv[1:]:
		path = Path(argument)
		image = bytearray(path.read_bytes())
		try:
			check(image)
		except ValueError as error:
			sys.exit(f"ERROR: {path}: {error}")
		write_checksum(image)
		path.write_bytes(image)


if __name__ == "__main__":
	main()
