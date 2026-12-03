# EurKEY Next for Linux

The same four layouts as on macOS, generated from the same source: EurKEY Next, v1.4, v1.3 rc1, and v1.2.

## Installation

1. Download and unpack `EurKEY-Next-linux-YYYY.MM.DD.tar.gz`.
2. Run `./install.sh`. On X11, run `./install.sh --system` instead.
3. Log out and back in.
4. Choose **EurKEY Next** in your keyboard settings, or set it yourself:

| Session | Setting |
| --- | --- |
| X11 | `setxkbmap eurkey_next`, or `setxkbmap eurkey_next -variant v14` |
| Sway | `xkb_layout eurkey_next`, `xkb_variant v14` |
| Hyprland | `kb_layout = eurkey_next`, `kb_variant = v14` |

Variants: `next` (default), `v14`, `v13`, `v12`. Remove everything with `./install.sh --uninstall` (add `--system` if you installed with it).

## Differences from macOS

- The right Alt key (AltGr) takes the role of Option; the left Alt key stays free for shortcuts.
- The key left of `1` types `` ` `` and ~. The extra ISO key next to left Shift types what the § key types on a Mac.
- Caps Lock only capitalizes letters. On macOS it acts like Shift on every key.
- A dead key followed by a key it does not combine with types nothing. Press a dead key twice to get its own character.
- Two different dead keys in a row do not combine.

## How it works

XKB has no dead key states like macOS. Each dead key therefore sends a Hangul letter that European layouts never use, and a Compose file turns it and the next key into the result. `install.sh` includes that file in your `~/.XCompose`. GTK 3 ignores such includes, so it gets a copy in `~/.config/gtk-3.0/Compose`, together with your own sequences; run `install.sh` again after changing `~/.XCompose`. Your other layouts are not affected. Some apps show that letter until you press the second key. If it stays, the app does not read `~/.XCompose`.

## Development

```bash
bash Linux/scripts/build.sh                                # build the package into Linux/build
python3 Linux/scripts/test_xkb.py Linux/build/<package>    # type every key through libxkbcommon
bash Linux/scripts/test_install.sh Linux/build/<package>   # install and uninstall in a temporary home
```
