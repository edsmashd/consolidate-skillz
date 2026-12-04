# Claim Triage Rubric, Conflict Resolution, and Provenance

Use this rubric in Step 2 and Step 3 to strip bloat ruthlessly without losing load-bearing engineering knowledge.

---

## Phase 0: Delete First and Three-Bucket Assumption Audit

Before optimizing phrasing, question whether each inherited skill or rule should exist at all. Sort every Decompile IR item into three buckets:

1. **Hard Truths:** Real API constraints, file formats, compiler/type invariants, physics/audio/render limits, irreversible safety boundaries. *Default: enforce in code or retain concisely.*
2. **Soft Conventions:** Stylistic formatting preferences, arbitrary naming habits, inherited step ordering, "how an earlier author structured their workflow". *Default: merge into one clean convention or drop if neutral.*
3. **Unverified Beliefs:** Cargo-cult prompting ("ALWAYS think carefully", "NEVER make mistakes"), unmeasured heuristics, rigid bans written after a one-off bad run on an older model. *Default: delete unless ablation proves a `>= 2` point drop without it.*

### Anti-mode-collapse checks
- **Boundary inversion:** Challenge inherited file boundaries. Two small overlapping skills rarely justify two separate triggers; merge or demote one into an on-demand module.
- **Cross-domain mechanism transfer:** When five paragraphs warn an agent not to forget a field, stop adding warnings. Replace the warnings with a JSON Schema validator, typed dataclass, pre-flight script, or commit hook.

---

## Six-Disposition Triage Matrix

Assign every Decompile IR claim exactly one disposition:

| # | Disposition | Criteria | Action |
|---|---|---|---|
| **1** | **Delete (Restatement)** | Restates repo code, types, directory tree, standard library behavior, or obvious frontier-model defaults ("write clean code", "check edge cases"). | Remove completely. |
| **2** | **Delete (Stale / Handicapping)** | Outdated CLI flags, deprecated models, micromanaged multi-step templates that cap reasoning, or workarounds for weak legacy models. | Remove completely; verify current CLI `--help` if tool commands remain. |
| **3** | **Convert to Code** | Mechanically verifiable rule: naming rules, link checks, YAML syntax, line/token limits, threshold sync, schema checks, safety pre-checks. | Write a script, linter, type guard, hook, or unit test; **then delete the prose**. |
| **4** | **Dedupe and Sharpen** | Valid rule repeated across files or weakened by passive wording (`optionally run`, `if desired`). | Collapse to one falsifiable rule with explicit trigger conditions or an unconditional gate. |
| **5** | **Isolate to Profile** | Personal names, local home directories, hardware/GPU specs, private brand voice, or machine-specific worker counts. | Move into `profiles/_template/` or dynamic runtime probing (`os`, `platform`, hardware probes). |
| **6** | **Keep or Route** | Irreducible domain judgment call or multi-step strategy that demonstrably shifts output quality. | Keep in hub if universal (`<= 3` lines); otherwise route to `references/` or a scoped `modules/` sub-skill. |

---

## Conflict Resolution Protocol

When two source files disagree, **never average them** into vague compromise language. Apply this resolution hierarchy in order:

1. **Domain or medium scoping:** Both rules are right in different contexts (for example, `static camera` for 3D renders vs `continuous subtle pan` for 2D archival stills). Keep both with explicit medium tags.
2. **Live state qualification:** Rules clash because one assumes an idle machine and another assumes contention (for example, max concurrency). Qualify the rule dynamically based on runtime resource checks.
3. **Sharper falsifiable default:** Pick the stricter, measurable threshold when one rule is concrete (`<= 280 chars`) and the other is vague (`keep descriptions short`).
4. **Exception routing:** Make the general rule the hub default and push narrower valid exceptions into the specific `modules/tools/` or `modules/styles/` file that needs them.
5. **Script-doc synchronization:** When markdown prose and helper scripts state different numeric thresholds, verify which threshold is current and patch both docs and scripts together.

### Template: `references/conflict-log.md`

```markdown
# Conflict Log

| ID | Topic | Source A | Source B | Resolution | Rationale |
|---|---|---|---|---|---|
| C-01 | Description limit | `skill-a/SKILL.md:4` (no limit) | `skill-b/SKILL.md:3` (`<= 280 chars`) | `<= 280 chars` enforced in `lint.py` | Prevents system-prompt router bloat |
| C-02 | Concurrency mode | `runner/SKILL.md:22` (max 2 workers) | `batch/SKILL.md:14` (4 workers) | Dynamic: 4 when idle, 2 when contended | Avoids throttling uncontended machines |
```

---

## Provenance and License Ledger

Respect upstream authors and licenses:
- **Never copy-paste large prose blocks verbatim** from third-party skills into compiled prose unless required by an explicit attribution rule; synthesize rules freshly in your own words.
- Keep upstream copyright notices intact in `LICENSE-NOTICE.md` when adapting MIT/Apache/BSD skills.
- Log every kept, compressed, code-extracted, and discarded theme in `references/provenance.md`.

### Template: `references/provenance.md`

```markdown
# Provenance Ledger

| Source File | Kept / Synthesized Into | Disposition Summary |
|---|---|---|
| `upstream-a/SKILL.md` | `SKILL.md`, `scripts/check.py` | Core steps compressed; schema rules moved to `check.py` |
| `upstream-b/SKILL.md` | `modules/tools/stack-x/SKILL.md` | Stack-specific guidance routed to tool module; generic filler deleted |
| `upstream-c/AGENTS.md` | Discarded | Duplicated repo typecheck and obvious frontier-model defaults |
```

### Template: `LICENSE-NOTICE.md`

```markdown
# Third-Party Notices

This compiled skill synthesizes original workflows and lessons adapted from the following open-source works (attribution does not imply endorsement):

- `<skill-name>` (`<repo-url>`) - `<License>` - Copyright (c) `<Year> <Author>`
```

---

## Post-Compile 3-Tier Maintenance Protocol

Once shipped, keep the compiled skill lean by handling new bugs and feedback through three tiers:

- **Tier 1 (Local Fix):** Fix the immediate bug in the task workspace or single shot.
- **Tier 2 (Sibling Sweep):** Search sibling modules, templates, and scripts for the same pattern or constant and update them in one batch.
- **Tier 3 (Anti-Bloat Promotion):** Only promote a durable lesson upward in this strict priority order:
  1. **Deterministic code, schema, hook, or test** (0 prompt tokens).
  2. **Local or brand profile entry** (`profiles/`).
  3. **Regression test fixture** in `tests/fixtures/`.
  4. **Concise 1 to 2 line deduplicated rule** in the narrowest module or hub section.
