# Type every key and dead key composition through the Windows API.
#
# Runs on Windows after install.ps1, with the tests.json that
# Windows/scripts/generate_kbd.py wrote from the macOS layouts.
#
# Usage: powershell -ExecutionPolicy Bypass -File test_windows.ps1 <tests.json>
param([Parameter(Mandatory)][string]$Tests)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 3

Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
using System.Text;
public class Typist {
	[DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern IntPtr LoadKeyboardLayout(string klid, uint flags);
	[DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int ToUnicodeEx(uint vk, uint vsc, byte[] state, StringBuilder buffer, int size, uint flags, IntPtr layout);
	[DllImport("user32.dll")] static extern bool UnloadKeyboardLayout(IntPtr layout);
	IntPtr layout;
	public Typist(string klid) {
		layout = LoadKeyboardLayout(klid, 0x80); // KLF_NOTELLSHELL
		if (layout == IntPtr.Zero) throw new Exception("cannot load " + klid);
	}
	// level 1: Shift, 2: AltGr (Ctrl + right Alt), 3: both. Returns null while a dead key waits.
	public string Press(int vk, int vsc, int level) { return Press(vk, vsc, level, false); }
	public string Press(int vk, int vsc, int level, bool capsLock) {
		var state = new byte[256];
		if (capsLock) state[0x14] = 0x01;
		if ((level & 1) != 0) { state[0x10] = 0x80; state[0xA0] = 0x80; }
		if ((level & 2) != 0) { state[0x11] = 0x80; state[0xA2] = 0x80; state[0x12] = 0x80; state[0xA5] = 0x80; }
		var buffer = new StringBuilder(16);
		int n = ToUnicodeEx((uint)vk, (uint)vsc, state, buffer, buffer.Capacity, 0, layout);
		return n < 0 ? null : buffer.ToString(0, n);
	}
	// a space ends any dead key still waiting
	public void Reset() { Press(0x20, 0x39, 0); }
	// Windows keeps a loaded layout, and the tables it read, until it is unloaded
	public void Unload() { UnloadKeyboardLayout(layout); }
}
'@

$data = Get-Content -Raw -Encoding UTF8 $Tests | ConvertFrom-Json
$failed = $false
foreach ($layout in $data.PSObject.Properties.Value) {
	$typist = New-Object Typist $layout.klid
	$checks = 0
	$failures = New-Object System.Collections.Generic.List[string]
	foreach ($key in $layout.keys) {
		$typist.Reset()
		$got = $typist.Press($key.vk, $key.vsc, $key.level)
		$name = 'key {0:x2} level {1}' -f $key.vk, ($key.level + 1)
		$checks++
		if ($key.PSObject.Properties['dead']) {
			if ($null -ne $got) { $failures.Add("$($name): typed '$got' instead of starting a dead key") }
		} elseif ($got -cne $key.text) {
			$failures.Add("$($name): got '$got', expected '$($key.text)'")
		}
	}
	foreach ($key in $layout.capsLock) {
		$typist.Reset()
		$got = $typist.Press($key.vk, $key.vsc, $key.level, $true)
		$checks++
		if ($got -cne $key.text) { $failures.Add(('Caps Lock, key {0:x2} level {1}: got ''{2}'', expected ''{3}''' -f $key.vk, ($key.level + 1), $got, $key.text)) }
	}
	foreach ($composition in $layout.compositions) {
		$typist.Reset()
		$got = $null
		foreach ($press in $composition.keys) { $got = $typist.Press($press[0], $press[1], $press[2]) }
		$checks++
		if ($got -cne $composition.text) { $failures.Add("$($composition.name): got '$got', expected '$($composition.text)'") }
	}
	$typist.Reset()
	$typist.Unload()
	if ($failures.Count) { $failed = $true; $status = 'FAIL' } else { $status = 'PASS' }
	Write-Output "$status $($layout.name): $checks checks, $($failures.Count) failures"
	$failures | Select-Object -First 40 | ForEach-Object { Write-Output "  $_" }
}
if ($failed) { exit 1 }
