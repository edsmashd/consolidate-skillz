# Module Architecture, Budgets, and Cross-Harness Parity

Use this specification in Step 4 when structuring a compiled meta-skill or multi-tool Meta-OS.

---

## Target Directory Layout

Choose the simplest subset that fits the compiled scope. Omit empty directories and speculative modules.

```text
<compiled-skill>/
├── SKILL.md                        # Always-on entry hub (<= 200 lines; frontmatter <= 280 chars)
├── references/                     # Deep craft, read strictly at named workflow steps
│   ├── provenance.md               # Source attribution + kept/discarded ledger
│   └── conflict-log.md             # Reconciled contradictions and rulings
├── modules/                        # On-demand specialist sub-skills (each <= 180 lines)
│   ├── tools/<tool>/SKILL.md       # Stack/tool adapters without repeating core rules
│   ├── outcomes/<goal>/SKILL.md    # Outcome-driven procedures (or modules/workflows/)
│   └── styles/<style>/SKILL.md     # Domain/aesthetic grammars and presets
├── scripts/                        # Deterministic validators, IR compilers, and tests (0 prompt tokens)
├── hooks/                          # Portable enforcement hooks (PreToolUse/PostToolUse/Stop)
└── profiles/                       # User/brand overrides isolated from core logic
    └── _template/                  # Safe anonymized starter profile for open-source users
```

### Four-layer Meta-OS stack (Scope 3)
1. **Layer 0 (Cross-Harness Parity & Guards):** Runtime hooks (`hooks/hooks.json`), plugin manifests (`.claude-plugin/`), and parity checks ensuring critical constraints fire in every agent harness.
2. **Layer 1 (Core Hub + Deterministic Kernel):** Lean `SKILL.md`, on-demand `references/`, and deterministic CLI tools operating on a shared Canonical IR or schema.
3. **Layer 2 (Universal Capabilities):** Cross-cutting skills (for example, shared evaluation, verification, or QA scoring) sitting above tool-specific formats.
4. **Layers 3+ (Specialized Modules & Profiles):** Tool adapters, workflow outcomes, style languages, and `profiles/_template/` loaded strictly on demand.

---

## Native Tool Preservation

Compiling overlapping skills into a Meta-OS **never means deleting specialized native tools or forcing lowest-common-denominator wrappers**.

- Keep specialized tool scripts, format emitters, and domain modules intact inside `modules/tools/`.
- Unify **inputs, schemas, and verification gates** in Layer 1 (a Canonical IR or shared CLI validator) so the LLM never manually translates constants or schemas between incompatible dialects.
- Example: if three domain pipelines generate different output formats, unify pre-flight validation and final output verification in one CLI tool while letting each tool module emit its native format cleanly.

---

## Progressive Disclosure Token and Line Budgets

Every byte inside YAML `name` and `description` sits in the system prompt on **every turn across every unrelated conversation**. Treat frontmatter as scarce memory.

| Artifact | Hard Budget | Recommended Target | Loaded When |
|---|---|---|---|
| Frontmatter `description` | `<= 280` chars | 160 to 250 chars | Always on (system prompt router) |
| Hub `SKILL.md` | `<= 200` lines | 100 to 170 lines | On skill activation |
| Module `modules/**/SKILL.md` | `<= 180` lines | 60 to 140 lines | Explicitly routed from hub or direct match |
| Individual `references/*.md` | Focused single topic | 80 to 250 lines | Only at the workflow step naming it |
| `scripts/*` validators | 0 prompt tokens | Fast (< 2s lint) | Executed via shell, not pasted into context |

---

## Module Boundary Contract

Every file under `modules/**/SKILL.md` MUST obey three rules:

1. **Explicit positive and negative boundaries at the top:**
   ```markdown
   ## When to invoke
   Use when applying the core workflow specifically inside <Tool/Workflow X>.

   ## When NOT to invoke
   Do NOT invoke for general design, non-<Tool X> stacks, or tasks covered directly by the hub.
   ```
2. **Delta-only content:** Never repeat hub philosophy, safety rules, or shared checklists inside a module. State only tool commands, edge cases, and overrides unique to that module.
3. **Source-backed existence:** Every shipped module must map back to real rules in `references/provenance.md`. Omit empty or speculative stubs.

---

## Scope Calibration Contract

Every compiled skill serving both quick edits and full builds should define 3 explicit execution scopes near the top of `SKILL.md`:

| Execution Scope | Trigger Size | Ceremony | Verification Bar |
|---|---|---|---|
| **Scope A: Full Production** | Greenfield build or multi-file architecture change | Full planning, candidate comparison, and multi-stage checks | Full test suite + blind review / ablation |
| **Scope B: Surgical Fast-Path** | Local edit (`<= 25%` of scope), bugfix, or threshold tweak | Skip full divergence; modify only affected units | Targeted unit tests + fast lint |
| **Scope C: Single-Utility** | One-off lookup, extraction, or standalone CLI run | Run the specialist utility or module directly | Exit code 0 + direct output check |

---

## Cross-Harness Parity Checklist

Agent harnesses discover and enforce files differently. Never assume one harness's auto-load file protects all users.

| Harness | Primary Skill Entry | Auto-Loaded Workspace Rules | Known Parity Pitfall |
|---|---|---|---|
| **Claude Code** | `.claude-plugin/` + `SKILL.md` | `CLAUDE.md`, `.claude/hooks/` | Ignores third-party `rules/AGENTS.md` files inside plugins; stale plugin cache can serve old revisions |
| **Antigravity** | `.gemini/` skills + `SKILL.md` | `rules/AGENTS.md` | Auto-loads plugin `rules/AGENTS.md`; skills without explicit triggers may miss activation |
| **Codex** | `.agents/skills/*/SKILL.md` | `AGENTS.md` | Ignores `.claude-plugin/hooks` unless mirrored in CLI preflight or `AGENTS.md` |
| **Cursor** | `.cursor/rules/*.mdc` or skills | `.cursorrules`, `.cursor/rules/` | Glob-scoped `.mdc` rules can silently miss files outside matching globs |
| **Gemini CLI** | Workspace/extension skills | `GEMINI.md` | Ignores `.cursorrules` and Claude-specific hook configs |

**Parity Rule:**
1. Mirror every load-bearing invariant into the root `SKILL.md` (not solely into `rules/AGENTS.md` or `.cursorrules`).
2. Enforce non-negotiable gates inside deterministic CLI scripts (`scripts/`) and portable hooks (`hooks/hooks.json`), rather than trusting markdown memory alone.
3. Include explicit version numbers in `.claude-plugin/plugin.json` and `SKILL.md` metadata so stale caches are obvious on inspection.
