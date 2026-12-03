# EurKEY Next

A keyboard layout for Europeans, coders, and translators, for macOS, Linux, and Windows. This repo contains a **modified version** of the EurKEY base layout, bundling multiple versions so users can pick what they need.

> A keyboard layout is a map that tells your computer which character should appear on screen when you press a physical key. The same key can produce `y` on a US layout or `z` on a German layout — the layout, not the keycap, decides. EurKEY Next is one such map. Install it once, switch to it like any other input source, and your keys now produce accented characters (ä, é, ñ, č, …) and programmer symbols without reaching for a character palette.

## What is it good for?

You stay on **one** layout to write in English, German, French, Spanish, Czech, and most other European languages. English letters behave exactly as on a US layout; accents and special characters live on the Option layer (AltGr on Linux and Windows), one keystroke away.

**Example.** Your MacBook has a US-international (ISO) keyboard. You code in English, email in German, and chat in Spanish. Without EurKEY you flip between three input sources and dig through a popup for `ä`. With EurKEY you stay put: type `⌥a` → `ä`, write English code normally, reach `ñ` with `⌥n`. No input-source switching, no character palette.

EurKEY Next is **not** an app or a keymap plugin. On macOS it is a standard keyboard-layout bundle, installed the same way Apple's built-in layouts are. On Linux it is an XKB layout, on Windows a keyboard layout like Windows' own. Once added, it shows up next to your other layouts and works system-wide.

## What is a "dead key"?

A dead key is a key that produces nothing on its own — it waits for the next keystroke and combines with it. Type the dead key, release, then type the base letter; the combined character appears. For example, `⌥⇧'` (umlaut dead key) followed by `a` produces `ä`. This is how European layouts have worked for decades; EurKEY just makes the dead keys predictable and programmer-friendly.

## Installation

### macOS: Homebrew

```bash
brew install eurkey-next
```

Then log out and back in (or restart), open **System Settings → Keyboard → Input Sources**, click **+**, and select EurKEY Next.

### macOS: DMG

1. Download the latest `EurKEY-Next-YYYY.MM.DD.dmg` from [Releases](https://github.com/felixfoertsch/EurKEY-Next/releases).
2. Open the DMG and drag `EurKEY-Next.bundle` to the **Install Here (Keyboard Layouts)** folder.
3. Log out and back in (or restart).
4. **System Settings → Keyboard → Input Sources → +** → select EurKEY Next.

### Linux

1. Download `EurKEY-Next-linux-YYYY.MM.DD.tar.gz` from [Releases](https://github.com/felixfoertsch/EurKEY-Next/releases) and unpack it.
2. Run `./install.sh` (on X11: `./install.sh --system`).
3. Log out and back in, then choose **EurKEY Next** in your keyboard settings.

Sway, Hyprland, and X11 setup, uninstalling, and the differences from macOS: [Linux/README.md](Linux/README.md).

### Windows

1. Download `EurKEY-Next-windows-YYYY.MM.DD.zip` from [Releases](https://github.com/felixfoertsch/EurKEY-Next/releases) and unpack it.
2. In PowerShell as administrator, run `powershell -ExecutionPolicy Bypass -File install.ps1` in the unpacked folder.
3. **Settings → Time & language → Language & region → English (United States) → Language options → Add a keyboard** → select EurKEY Next.

Uninstalling and the differences from macOS: [Windows/README.md](Windows/README.md).

### Manual (macOS)

1. Clone this repo and run `bash macOS/scripts/build-bundle.sh`.
2. Copy `macOS/build/EurKEY-Next.bundle` to `/Library/Keyboard Layouts/` (system-wide) or `~/Library/Keyboard Layouts/` (user-only).
3. Log out and back in.
4. **System Settings → Keyboard → Input Sources → +** → select EurKEY Next.

On macOS, after installing, click the input source icon in the menu bar and switch to EurKEY Next.

<img src="eurkey-next.eu/img/1-input-sources.png" width="300" alt="System Settings showing the Edit button for input sources.">
<img src="eurkey-next.eu/img/2-add-layout.png" width="300" alt="Dialog to add a new input source.">
<img src="eurkey-next.eu/img/3-select-eurkey.png" width="300" alt="EurKEY Next in the input sources list.">
<img src="eurkey-next.eu/img/4-select-input-method.png" width="300" alt="Selecting EurKEY Next from the menu bar dropdown.">

## Versions

The bundle ships 4 layout versions:

| Version         | Description                                                                                                                                            |
| --------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **EurKEY Next** | Every key configured exactly as printed on the MacBook keyboard. Removes left/right modifier key distinction. Monochrome template icon. |
| **v1.4**        | The EurKEY 1.3 beta layout with swapped super/subscript numbers: `⌥m` `1`…`0` → subscript (₁…₀), `⌥m` `⇧1`…`⇧0` → superscript (¹…⁰). |
| **v1.3 rc1**    | Follows the official EurKEY 1.3 rc1 (2026-09-05), plus extra letters from the macOS port (such as ĉ, ĩ, ǽ). The rc1 characters for the extra ISO key are left out, because that key holds `` ` `` and ~ on Mac ISO keyboards. |
| **v1.2**        | Legacy version based on [Leonardo Schenkel's port](https://github.com/lbschenkel/EurKEY-Mac). Predates EurKEY 1.3 (no `⌥\` dead key, § instead of ẞ on `⌥⇧S`). |

On Linux and Windows the right Alt key (AltGr) takes the role of Option, and the left Alt key stays free for shortcuts.

EurKEY Next works with both ISO and ANSI keyboards. It targets the physical English International keyboard on European MacBooks (ISO) but is fully compatible with US ANSI keyboards. The ISO `§`/`±` key left of `1` does not exist on ANSI — these characters are reachable via the `⌥\` dead key: `⌥\` `s` → §, `⌥\` `S` → ±. Tested on the current tenkeyless MacBook keyboard (MacBook Air 2024); numpad keys are not guaranteed.

## Dead key compositions (EurKEY Next)

| Key combination | Dead key symbol |
| --------------- | --------------- |
| `` ⌥` ``        | `` ` ``         |
| `` ⌥⇧` ``       | ~               |
| `⌥'`            | ´               |
| `⌥⇧'`           | ¨               |
| `⌥6`            | ^               |
| `⌥⇧6`           | ˇ               |
| `⌥7`            | ˚               |
| `⌥⇧7`           | ¯               |
| `⌥m`            | α               |
| `⌥⇧m`           | ∏               |
| `⌥\`            | ¬               |

## Known issues

- **Icon not visible in keyboard switcher badge (macOS Sonoma/Sequoia):** the template icon (which adapts to light/dark mode) disappears in the input-source switching badge attached to text fields. This is a macOS bug affecting third-party template icons — Apple's built-in layouts are not affected. Non-template icons work correctly but lose dark-mode adaptation.

## Development

Each platform has its own folder: `macOS/` holds the layouts, icons, scripts, and specs. `Linux/` and `Windows/` generate their packages from the macOS layouts, see [Linux/README.md](Linux/README.md) and [Windows/README.md](Windows/README.md). Fonts, the official layout PDFs (`spec/`), docs, and the website are shared.

The repo includes build and validation scripts for maintainers — end users installing via Homebrew or DMG do **not** need to run them. They build the bundle, generate the DMG, and verify layouts against the committed specs.

```bash
bash macOS/scripts/validate-layouts.sh       # validate all layouts in macOS/src against macOS/spec
bash macOS/scripts/build-bundle.sh           # build the bundle (validates + generates Info.plist)
bash macOS/scripts/build-dmg.sh              # create a DMG installer
python3 macOS/scripts/parse_keylayout.py "macOS/src/keylayouts/EurKEY v1.3.keylayout" --summary
```

Ukelele's GUI checkbox for template icons does not save correctly — the `TISIconIsTemplate` flag must be set manually in `Info.plist` (`<key>TISIconIsTemplate</key><true/>`). `macOS/scripts/build-bundle.sh` generates `Info.plist` with this flag set for all layout versions.

## Attribution

The original EurKEY layout is by [Steffen Brüntjen](https://eurkey.steffen.bruentjen.eu/start.html). The macOS port is originally based on the work of [Leonardo Brondani Schenkel](https://github.com/lbschenkel/EurKEY-Mac).

## License

- The EurKEY Layout is licensed under [GPLv3](LICENSE). See: [eurkey.steffen.bruentjen.eu/license.html](https://eurkey.steffen.bruentjen.eu/license.html).
- The layout icons are drawn for this project and licensed under [GPLv3](LICENSE).
- The Iosevka font, used to generate the PDFs, has its own [license](fonts/iosevka/LICENSE.md).
