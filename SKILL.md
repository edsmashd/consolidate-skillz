---
name: consolidate-skillz
description: Decompile, prune, reconcile, and recompile bloated agent skills and repo context docs (AGENTS.md, CLAUDE.md, specs) into code-enforced checks and lean meta-skills tuned for Claude, Gemini, or ChatGPT/Codex with blinded ablation proof.
license: LicenseRef-MITNC-1.0
metadata:
  author: edsmashd
  version: "1.3.0"
---

# Consolidate Skillz

Agent-facing prose degrades execution when it grows bloated, duplicated, stale, or contradictory. Compile unstructured instructions into the smallest irreducible set of rules, convert enforceable rules into code, load specialization on demand, and prove the result through deterministic lints and blinded ablation.

## Permission and safety rule

Never delete or overwrite the user's original skills, rules, or configuration files in place without explicit approval. Write compiled outputs into a staging directory or a clean git branch first, run verification there, and present a clear diff and cleanup manifest before replacing or removing existing files. Once verified and approved, cleaning up superseded skills and duplicates from the active skills folder is a required final step so old skills never collide with the compiled skill.

## Reference map

Read each reference only at the step that requires it.

| File | Read when |
|---|---|
| [references/decompile-recompile-workflows.md](references/decompile-recompile-workflows.md) | Step 1 or Step 4, to select a workflow topology, build the Decompile IR, and race candidate architectures |
| [references/claim-triage-rubric.md](references/claim-triage-rubric.md) | Step 2 or Step 3, to triage claims into code vs prose, log conflicts, and track provenance and licenses |
| [references/module-architecture.md](references/module-architecture.md) | Step 4, to design the Hub + On-Demand Modules layout, scope tiers, budgets, and cross-harness parity |
| [references/agent-model-tuning.md](references/agent-model-tuning.md) | Step 4, when porting or subtly tuning skills across Claude, Gemini, and ChatGPT/Codex |
| [references/failure-states.md](references/failure-states.md) | Step 5, to run the pre-ship audit and 3-lens stress test against known skill pathologies |
| [references/ablation-and-proof.md](references/ablation-and-proof.md) | Step 6, to run blinded 3-condition ablation, file-open leak audits, and anti-reward-hacking checks |
| [modules/outcomes/repo-context-audit/SKILL.md](modules/outcomes/repo-context-audit/SKILL.md) | Scope 4, when auditing a software repo's `AGENTS.md`, `CLAUDE.md`, rules, specs, and CI to replace prose with code |

## Scope calibration

Match compilation effort to the size of the target corpus. Do not bury a single-file cleanup under multi-week ceremony.

| Scope | Target corpus | Required steps | Proof bar |
|---|---|---|---|
| **1. Surgical Prune** | 1 bloated `AGENTS.md`, `CLAUDE.md`, `.cursorrules`, or single `SKILL.md` | Inventory, delete restatements/dead advice, extract lints, lint | `lint_compiled_skill.py --strict` + diff review |
| **2. Domain Consolidation** | 2 to 8 overlapping skills in one craft or workflow | Full 7-step loop: IR, triage, conflict log, hub + modules, lint, ablation, folder cleanup | Lint + 1 to 2 task blinded ablation + clean post-cleanup inventory |
| **3. Multi-Tool Meta-OS** | 8+ skills across tools, formats, and shared verification | 4-layer OS (harness hooks, lean hub + IR/CLI kernel, cross-cutting layer, modules + profiles) | Lint + known-bad checks + 2 to 3 task ablation |
| **4. Repo Context Audit** | Software repo instructions (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, specs, skills, CI) | Load [modules/outcomes/repo-context-audit/SKILL.md](modules/outcomes/repo-context-audit/SKILL.md): `--repo-audit`, code/CI extraction, blinded commit ablation | Lint + CI/probe checks + ablation scorecard |

## Seven-step compilation loop

### Step 1: Inventory and exhaustive decompile

1. Run the discovery script first to measure token budgets, broken YAML, trigger collisions, path leaks, passive opt-in wording, and numeric threshold drift across markdown and scripts:
   ```bash
   python scripts/inventory_skills.py <target_paths> --format md
   ```
2. Read [references/decompile-recompile-workflows.md](references/decompile-recompile-workflows.md) and choose the matching scope topology.
3. Read every file in scope (`SKILL.md`, `references/`, `scripts/`, `hooks/`, `AGENTS.md`, `CLAUDE.md`, `.cursorrules`, licenses) in parallel subagent batches or clean sequential passes.
4. Build the Decompile IR table recording every rule, constant, script invariant, trigger keyword, and gap. Log undocumented internals honestly instead of guessing.

### Step 2: Delete-first triage and code extraction

Read [references/claim-triage-rubric.md](references/claim-triage-rubric.md). Audit every item from Step 1 through the Three-Bucket filter (Hard Truths, Soft Conventions, Unverified Beliefs) and assign one of six dispositions:

1. **Delete (Restatement):** repeats code, type signatures, schemas, or obvious frontier-model defaults.
2. **Delete (Handicapping/Stale):** legacy workarounds for weak models, rigid micro-management, or obsolete flags.
3. **Convert to Code:** any rule verifiable mechanically becomes a linter, compiler/type check, schema, hook, or test; then delete the prose.
4. **Dedupe and Sharpen:** collapse overlapping prose into one falsifiable constraint; rewrite passive opt-in phrasing (such as `optionally run` or `if desired`) as an explicit trigger or remove it.
5. **Isolate to Profile:** move personal names, local paths, machine/GPU specs, and brand rules into `profiles/_template/` or dynamic runtime detection.
6. **Keep or Route:** retain only irreducible judgment calls that change real outputs.

### Step 3: Reconcile conflicts and preserve native tools

1. Never average conflicting defaults into mushy advice. Resolve disagreements by explicit domain/medium scoping, live machine/resource state, or the sharper falsifiable default. Record every non-trivial decision in `references/conflict-log.md`.
2. Audit scripts alongside markdown so updated constants (timeouts, limits, thresholds) cannot drift across files.
3. Preserve specialized native tools and format adapters. Unify verification, schemas, or a Canonical IR without forcing lowest-common-denominator replacements.

### Step 4: Architect and recompile

Read [references/module-architecture.md](references/module-architecture.md).

1. For Scope 2+, draft 2 to 3 orthogonal candidate architectures before writing files. Always include a **Delete-First Minimal Bedrock** candidate alongside a **Modular Hub-and-Spoke** candidate; compare against a concrete reference bar and graft the sharpest structure.
2. Write the root `SKILL.md` as a lean map (`<= 200` lines, frontmatter `description <= 280` chars) in a single authoritative voice. Never narrate the consolidation history inside operational `SKILL.md` files; place history in `references/provenance.md` and `LICENSE-NOTICE.md`.
3. Route optional depth into typed sub-skill modules (`modules/tools/<name>/SKILL.md`, `modules/outcomes/<name>/SKILL.md` or `modules/workflows/`, `modules/styles/<name>/SKILL.md`), each `<= 180` lines and declaring explicit **When to invoke** and **When NOT to invoke** boundaries at the top. Omit speculative modules with no real source support.
4. Ensure cross-harness parity across Claude Code, Antigravity, Codex, Cursor, and Gemini CLI by anchoring critical invariants in hub `SKILL.md` and `hooks/hooks.json`, never solely in harness-specific files.
5. When porting skills across model families (for example ChatGPT/Claude -> Gemini, or Gemini/ChatGPT -> Claude), read [references/agent-model-tuning.md](references/agent-model-tuning.md) to strip source-model quirks, handle sensory/tool asymmetries, and keep one portable core with thin target-agent adjustments.

### Step 5: Stress-test and deterministic lint

Read [references/failure-states.md](references/failure-states.md).

1. Verify every template and example in the compiled skill passes its own rules.
2. Run a 60-second hostile pre-mortem and 3-lens stress test: **Skeptical Ablation Reviewer**, **Hostile Router/Maintainer**, and **Impatient First-Time Agent** (routing and next command clear within 10 seconds).
3. Run the deterministic linter and verify checks fail on known-bad inputs before trusting a pass:
   ```bash
   python scripts/lint_compiled_skill.py <compiled_dir> --strict
   ```

### Step 6: Blinded ablation and proof

Read [references/ablation-and-proof.md](references/ablation-and-proof.md) for Scope 2 to 4 (and any high-stakes prune).

1. Pre-register a prune rule before running evaluations (for example: require `compiled_median - zero_skill_median >= 2.0` and `compiled_median >= original_median - 0.5`).
2. Run 3 isolated fresh replicates per task across three conditions differing only in loaded context: **Original**, **Compiled**, and **Zero-Skill Baseline**.
3. Audit transcript file-open logs to detect dead modules or reference files (`open_rate == 0%`).
4. Grade built artifacts and diffs blind (strip branch names, SHAs, and skill labels), then score with:
   ```bash
   python scripts/score_ablation.py <results.json> --format md
   ```
5. Turn recurring failure modes into tests or lints, never new prose. Deliver the compiled package, `provenance.md`, `conflict-log.md`, lint output, and ablation scorecard.

### Step 7: Clean up the skills folder (after verification and approval)

Leaving old source skills next to a newly compiled meta-skill causes router collisions, stale activations, and double token cost. Follow Phase 3 in [references/decompile-recompile-workflows.md](references/decompile-recompile-workflows.md):

1. Present the exact **Cleanup Manifest** (superseded source skills to archive/remove, duplicate copies across harness folders, stale plugin caches or orphan temp folders, and dead zero-value skills) and get explicit user approval before modifying active folders.
2. Archive superseded originals into a timestamped backup folder (or verify a clean git commit/tag) before deleting them from active discovery roots.
3. Install the compiled skill into the canonical skills directory (using symlinks or explicit sync rather than drifting manual copies across `.agents/skills`, `.claude/skills`, `.gemini/config/skills`, `.codex/skills`, and `.cursor/skills`), and purge stale plugin cache versions that shadow newer installs.
4. Re-run `python scripts/inventory_skills.py <active_skill_roots> --format md` to verify zero duplicate names, zero superseded trigger collisions, and lower always-on token cost.

## Anti-bloat maintenance ladder

When maintaining a compiled skill after release, promote durable fixes in strict priority order:
1. Deterministic code, linter, schema, hook, or test (0 prompt tokens).
2. Local or brand profile entry (`profiles/`).
3. Structured regression fixture or telemetry check.
4. Concise 1 to 2 line deduplicated rule amendment (only when 1 to 3 cannot capture the judgment).
