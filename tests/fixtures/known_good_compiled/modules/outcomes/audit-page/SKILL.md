---
name: web-craft-audit-page
description: Audit an existing web page for accessibility, layout regressions, and token drift. Use for structured page reviews; skip for greenfield component creation.
license: MIT
---

# Page Audit Outcome Module

## When to invoke
Use when reviewing an existing web page for layout shifts, contrast defects, and keyboard traps.

## When NOT to invoke
Do NOT invoke when scaffolding a brand-new component from scratch or choosing initial brand palettes.

## Audit sequence

1. Inspect heading hierarchy (`h1` to `h3` continuity) and interactive element roles.
2. Check mobile (`375px`) and desktop (`1280px`) viewports for horizontal overflow.
3. Report concrete selector-level defects and fixes with before/after verification.
