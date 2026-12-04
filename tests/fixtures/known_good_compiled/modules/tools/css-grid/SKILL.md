---
name: web-craft-css-grid
description: Apply CSS Grid tracks, subgrid alignment, and responsive area templates. Use for two-dimensional page grids; skip for simple single-axis flex rows.
license: MIT
---

# CSS Grid Module

## When to invoke
Use when building two-dimensional responsive CSS Grid layouts or aligning nested cards with `subgrid`.

## When NOT to invoke
Do NOT invoke for single-axis navigation bars, button rows, or general color/typography token questions handled in the hub.

## Delta rules

1. Prefer `minmax(0, 1fr)` over bare `1fr` to prevent long content overflow.
2. Use named `grid-template-areas` only when breakpoints reorder regions visually.
3. Verify keyboard tab order still matches visual reading order across breakpoints.
