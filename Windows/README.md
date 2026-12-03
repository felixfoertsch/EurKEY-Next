# EurKEY Next for Windows

The same four layouts as on macOS, generated from the same source: EurKEY Next, v1.4, v1.3 rc1, and v1.2. They have their own names, so they can sit next to the [official EurKEY for Windows](https://eurkey.steffen.bruentjen.eu/download.html).

## Installation

1. Download and unpack `EurKEY-Next-windows-YYYY.MM.DD.zip`.
2. Open PowerShell as administrator in the unpacked folder and run `powershell -ExecutionPolicy Bypass -File install.ps1`.
3. Open **Settings → Time & language → Language & region**, choose **…** next to English (United States) → **Language options → Add a keyboard**, and pick **EurKEY Next**. Without English (United States) in the list, add that language first.
4. Switch layouts with **⊞ + Space**.

Remove everything with `install.ps1 -Uninstall`. It takes the layouts out of your own list; other accounts on the PC remove them under Language options.

The layouts need 64-bit Windows on an Intel or AMD processor. Windows on ARM is not supported yet.

## Differences from macOS

- The right Alt key (AltGr) takes the role of Option; the left Alt key stays free for shortcuts.
- The key left of `1` types `` ` `` and ~. The extra ISO key next to left Shift types what the § key types on a Mac.
- Caps Lock only capitalizes letters. On macOS it acts like Shift on every key.
- A dead key followed by a key it does not combine with types the dead key's character and then that key.
- Windows identifies a dead key by one 16-bit character that no key composes with. EurKEY Next uses the same characters as on macOS and Linux. In the frozen versions the math dead key's character composes with it, so on Windows it uses a stand-in, which it also types when pressed twice or followed by a key it does not combine with: a no-break space instead of a space in v1.4 and v1.2, and ꞊ instead of = in v1.3 rc1.

## How it works

`scripts/generate_kbd.py` turns each macOS layout into the C tables of a Windows keyboard layout DLL, the format of Windows' own layouts such as `kbdus.dll`. zig cross-compiles them on any system. Windows loads a layout only in the shape of its own: code and tables in one section, file offsets equal to memory offsets, no entry point; `scripts/finish_dll.py` checks that. Each layout comes twice: `amd64` for Windows itself, `wow64` for 32-bit programs, which keeps the 64-bit table layout.

`install.ps1` copies the DLLs to `System32` and `SysWOW64` and registers them under `HKLM\SYSTEM\CurrentControlSet\Control\Keyboard Layouts` with the IDs `ae710409` (Next) to `ae740409` (v1.2). It refuses to touch IDs that belong to other layouts. A layout in use cannot be replaced; the installer renames it, and Windows deletes the old copy at the next restart.

## Development

```bash
mise install                                          # zig, pinned in .mise.toml
bash Windows/scripts/build.sh                         # build the package into Windows/build
bash Windows/scripts/test_remote.sh <ssh host>        # install on a Windows PC, type every key there
```

`test_remote.sh` needs OpenSSH with an administrator account on the PC, and that user signed in at the screen: Windows loads keyboard layouts only in a desktop session, so the test runs there as a scheduled task. It types every key on every level, with Caps Lock, and every dead key composition through `ToUnicodeEx`, in a 64-bit and a 32-bit process, and compares the result with the macOS layouts.
