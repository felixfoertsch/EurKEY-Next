---
name: modifier-key-order
description: Apple's canonical modifier key order must be used everywhere — Fn, Control, Option, Shift, Command — both words and glyphs
type: feedback
---

Always use Apple's canonical modifier key order: Fn → Control → Option → Shift → Command.
This applies to both written words ("Option+Shift") and glyph form ("⌥⇧").

**Why:** Per Apple's Style Guide and Daring Fireball (2026-03), this is the correct order regardless of context. The project was previously inconsistent ("Shift+Option" in some places, "⌥⇧" in others).

**How to apply:** When writing modifier key combinations in labels, comments, CSS classes, JS identifiers, or documentation — always put Option before Shift, and Command last. No hyphens between glyphs (⌘C not ⌘-C). Hyphens between words (Command-R).
