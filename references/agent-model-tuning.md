# Cross-Model Porting and Agent Tuning

Use this guide in Step 4 when compiling or adapting skills originally authored for one model family (Claude, Gemini, or ChatGPT/Codex) so they perform at their peak on another target agent without duplicating the core skill.

---

## Core Rule: One Portable Core, Thin Model Overlays

Never maintain three separate copies of a skill (`SKILL-claude.md`, `SKILL-gemini.md`, `SKILL-gpt.md`). Forked copies drift within days.

Instead:
1. **Write the core `SKILL.md` harness-neutral and model-neutral:** state outcomes, hard invariants, scope tiers, and exact CLI verification commands using capability verbs (`"read the file"`, `"run in shell"`, `"launch a fresh read-only subagent if available"`) rather than locked internal tool names (`Bash`, `MultiEdit`, `invoke_subagent`).
2. **Replace model-specific nudges with deterministic code:** a linter, schema validator, hook, or test behaves identically on Claude, Gemini, and ChatGPT.
3. **Add thin target-specific tuning only where real behavior differs:** put short target notes in a concise section or `profiles/agents/<target>.md` overlay, and prove each change helps via target-model ablation.

---

## Universal Cleanup Before Porting Any Skill

Strip these legacy artifacts before tuning for any target model:

- **Locked harness tool names:** Replace `Read`, `Edit`, `Write`, `Bash`, `mcp__*`, or custom agent tool names with plain capability actions (keep exact tool names only inside dedicated `modules/tools/` adapters).
- **Legacy prompting cargo cult:** Delete `"take a deep breath"`, `"you are a 10x world-class expert"`, `"I will tip you $200"`, and forced `<scratchpad>` / `"think step by step"` blocks that handicap modern reasoning models.
- **Aggressive ALL-CAPS shouting:** Replace `CRITICAL!!! YOU MUST NEVER...` with calm, falsifiable conditional rules paired with executable checks or hooks.
- **Assumed sensory powers:** Never assume the target agent can hear audio, render live webviews, or spawn parallel subagents unless verified; declare an explicit fallback tool or clean sequential pass.

---

## Porting Matrix: Adapting Across Claude, Gemini, and ChatGPT / Codex

### 1. Porting ChatGPT or Claude Skills -> Gemini (Antigravity / Gemini CLI)

Skills authored for Claude or ChatGPT often underperform on Gemini because they carry Claude-centric XML wrappers, chatty roleplay preambles, or single-threaded assumptions.

| Pattern in Source Skill | What Happens on Gemini | Subtle Adaptation for Peak Gemini Performance |
|---|---|---|
| Long philosophical preambles or persona framing | Dilutes focus and triggers verbose narration instead of action | Lead with a crisp scope table, numbered steps, and exact CLI commands; cut motivational prose |
| Heavy Claude-style custom XML (`<thinking>`, `<antml_...>`, deeply nested tags) | Creates structural noise and unnecessary formatting overhead | Convert to clean Markdown headings, compact tables, and fenced command blocks |
| Soft completion phrasing (`"verify it looks good"`, `"make sure tests pass"`) | Risks declaring completion or summarizing edits before holding fresh tool output | Put hard stop-and-prove gates at step boundaries: `"Claim pass only after holding command exit code 0"` |
| Text-only workarounds for visual or audio checks (written for blind/text-only runs) | Wastes tokens on crude proxies when Gemini can inspect images, video, and audio natively | Keep deterministic scripts as the objective floor, and pair them with direct multimodal inspection of rendered screenshots, frames, or audio |
| Single-threaded sequential loops | Underuses Gemini/Antigravity's parallel tool calling and subagent/workflow fan-out | Explicitly mark read-only extraction, research, and variant builds as parallelizable (`"fan out in parallel when subagents are available; otherwise run clean sequential passes"`) |
| Harness-specific hook assumptions (`.claude/hooks` only) | Claude hooks will not fire in Antigravity or Gemini CLI | Mirror non-negotiable invariants into root `SKILL.md` (and `rules/AGENTS.md` or CLI preflight scripts) |

### 2. Porting Gemini or ChatGPT Skills -> Claude (Claude Code / Opus / Sonnet)

Skills authored for Gemini or ChatGPT often stumble on Claude due to sensory mismatches, aggressive imperative shouting, missing rationale behind strict rules, or harness discovery gaps.

| Pattern in Source Skill | What Happens on Claude | Subtle Adaptation for Peak Claude Performance |
|---|---|---|
| Instructions that assume native audio hearing (`"listen to the mix and check sync"`) | Claude cannot hear raw audio and will guess or hallucinate verdicts | Mandate deterministic audio-inspection tools (waveform/RMS metrics, loudness checks, visual spectrogram sheets) before any audio judgment |
| Screamed ALL-CAPS bans (`"NEVER DO X UNDER ANY CIRCUMSTANCES"`) | Triggers over-caution, rule-attachment, or premature refusals on edge cases | Replace shouting with calm conditional constraints plus a 1-line **WHY** so Claude generalizes accurately instead of over-triggering |
| Open-ended optimization prompts without a hard quality floor | Can lead to polite sandbagging, early stopping, or quiet fallbacks on long tasks | Pair every goal with a named reference bar, known-bad test proof, explicit anti-sandbagging checks, and strict diff separation for tests |
| Giant undifferentiated multi-stage workflows | Claude may apply full ceremony to tiny edits or burn budget re-planning | Add an explicit 3-tier Scope Calibration table at the top of `SKILL.md` (Full vs Surgical vs Single-Utility) |
| Rules placed only in `rules/AGENTS.md` or `.cursorrules` | Claude Code plugins ignore third-party `rules/AGENTS.md` silently | Anchor load-bearing invariants directly in root `SKILL.md` and enforce hard gates with `.claude-plugin` + `hooks/hooks.json` |
| Unbounded wall-of-text checklists | Competes with working context and lowers precision | Group into numbered phases with explicit `When to invoke` / `When NOT to invoke` module tables; use light XML tags only when delimiting raw nested payloads or templates |

### 3. Porting Claude or Gemini Skills -> ChatGPT / Codex (GPT-5 / o-Series)

Skills authored for Claude or Gemini often over-script reasoning steps or leave output contracts implicit, which fights how OpenAI reasoning and Codex models operate best.

| Pattern in Source Skill | What Happens on ChatGPT / Codex | Subtle Adaptation for Peak ChatGPT / Codex Performance |
|---|---|---|
| Step-by-step thinking scripts (`"first brainstorm 3 ideas, then reflect..."`) | Actively degrades reasoning models by constraining native internal search | Delete reasoning micromanagement; specify the target end-state, hard invariants, edge cases, and objective pass criteria |
| Implicit file/output expectations (`"leave clean notes and update docs"`) | Produces inconsistent file shapes or skips unspoken conventions | Define exact output file paths, JSON/Markdown schemas, and exact verification commands (`pytest`, `npm test`, linter flags) |
| Ambiguous fallback behavior when a dependency or file is missing | Model may either stall or fabricate missing interfaces | Add explicit fallback rules (`"if X is absent, report MISSING and stop; do not invent fields"`) |
| Heavy multi-file plugin hooks and slash-command routing | Codex CLI/cloud sandboxes rely primarily on `AGENTS.md` + `.agents/skills/*/SKILL.md` + shell scripts | Keep critical checks runnable via a single self-contained CLI command referenced in `SKILL.md` and `AGENTS.md` |
| Narrative style rules (`"write cleanly and thoughtfully"`) | Too vague to constrain literal execution | Convert into concrete mechanical constraints (line budgets, banned patterns, exact test fixtures, exit codes) |

---

## Cross-Model Porting Checklist (Prove It on the Target Model)

A rule that raised quality on Model A can silently regress Model B. Never assume a port works without testing on the destination agent:

1. **Audit capabilities:** Check modality support (vision, audio, video), parallel subagent availability, shell/network sandbox limits, and which files the target harness auto-loads.
2. **Normalize core prose:** Strip source-model quirks, locked tool names, screaming caps, and legacy chain-of-thought hacks.
3. **Move checks into code:** Any invariant that failed during initial porting belongs in `scripts/` or `hooks/`, not in a stronger wording paragraph.
4. **Run a 2-task target-model smoke ablation:** On the target agent, compare:
   - `[Raw unported skill]`
   - `[Tuned compiled skill]`
   - `[Zero-skill baseline on the target agent]`
5. **Prune model-specific tweaks that do not clear the margin:** Keep only target-specific guidance that measurably improves median score or eliminates a repeatable failure mode on that agent.
