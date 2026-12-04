# Decompile and Recompile Workflows

Use this guide in Step 1 (selecting topology and extracting the Decompile IR) and Step 4 (architecture racing and recompilation).

## Four workflow topologies

Select the lightest workflow that fits the target corpus.

### Topology 1: Surgical Prune (Scope 1)
- **Target:** A single bloated `AGENTS.md`, `CLAUDE.md`, `.cursorrules`, or standalone `SKILL.md`.
- **Pipeline:**
  1. Run `python scripts/inventory_skills.py <file_or_dir> --format md`.
  2. Delete code restatements, obvious defaults, outdated tool flags, and personal path leaks.
  3. Extract mechanical checks (naming, formatting, schema validation, build steps) into scripts, CI checks, or hooks; delete the corresponding prose.
  4. Compress surviving judgment calls into crisp bullets under 120 to 200 lines.
  5. Run `python scripts/lint_compiled_skill.py <dir> --strict` (for skills) and test before/after on 1 representative repo task.

### Topology 2: Domain Meta-Skill Consolidation (Scope 2)
- **Target:** 2 to 8 overlapping skills in a single domain (for example: UI design + Tailwind + accessibility + review, or research + fact-checking + synthesis).
- **Pipeline:**
  1. Full parallel read of every file in all source skills.
  2. Build the Decompile IR and run the 6-Disposition Triage Matrix.
  3. Reconcile conflicts into `references/conflict-log.md`; record sources in `references/provenance.md` and `LICENSE-NOTICE.md`.
  4. Race 2 to 3 candidate architectures (Delete-First Minimal vs Modular Hub-and-Spoke).
  5. Compile lean root `SKILL.md` (`<= 200` lines) + `references/` + typed `modules/` (`tools/`, `outcomes/`, `styles/`) + helper `scripts/`.
  6. Run `lint_compiled_skill.py --strict`, 3-lens stress test, and 3-condition blinded ablation (`score_ablation.py`).

### Topology 3: Multi-Tool Meta-OS Compilation (Scope 3)
- **Target:** 8+ skills spanning distinct tools, file formats, execution scripts, and verification gates.
- **Pipeline:**
  1. Inventory all skills, rules, hooks, scripts, and brand/user profiles.
  2. Separate cross-harness parity rules (Layer 0) and a deterministic shared kernel/IR (Layer 1) from universal cross-cutting capabilities (Layer 2) and specialized tool/format modules (Layers 3+).
  3. Preserve native specialized tools behind shared schemas and verification gates rather than flattening them.
  4. Isolate personal/brand overrides into `profiles/_template/` and detect machine specs dynamically.
  5. Verify cross-harness parity (Claude Code, Antigravity, Codex, Cursor, Gemini CLI), run constant-sync tests across docs and scripts, and ablate across 2 to 3 real workflows.

### Topology 4: Repo-Wide Context and Skill Audit (Scope 4)
- **Target:** An entire codebase containing root `AGENTS.md`, nested `CLAUDE.md` files, `.cursor/rules/`, `.agents/skills/`, hooks, and utility scripts.
- **Pipeline:**
  1. Run `python scripts/inventory_skills.py <repo_root> --format json > inventory.json`.
  2. Identify always-on token tax, pairwise trigger collisions, cross-harness drift, stale constants between markdown and scripts, and prose duplicating CI or typechecks.
  3. Prune root context files to irreducible project-wide facts; route domain rules into scoped path/module skills; enforce mechanical rules in CI/hooks.
  4. Run blinded ablation on 1 to 3 representative tasks in fresh checkouts to confirm pruned context maintains or beats baseline quality.

---

## Phase 1: Exhaustive Decompilation IR

Do not start drafting the compiled skill until every source file has been read.

1. **Batch reading strategy:**
   - When subagents are available and the corpus exceeds 10 files, launch parallel read-only subagents (one per skill directory or topic cluster) to extract structured IR entries.
   - In a single-context harness, read files in deterministic batches (entry `SKILL.md` files first, then `references/`, then `scripts/` and `hooks/`) without skipping helper scripts.
2. **Construct the Decompile IR table:**
   Record each extracted unit with these columns:
   - `ID`: `S1-01`, `S1-02` (source prefix + sequential index).
   - `Source`: exact relative file path and line range.
   - `Type`: `trigger | rule | threshold | workflow_step | script_check | template | profile_leak | license`.
   - `Claim`: verbatim or tightly quoted summary of what it demands.
   - `Verification`: how an automated check or human proves compliance today (or `none`).
   - `Triage`: pending disposition assigned in Step 2.
3. **Honest omission logging:**
   If a referenced binary, external API, missing script, or broken reference file is unavailable or opaque, record `[MISSING / UNVERIFIED: <path or symbol>]` in the Decompile IR. Never invent undocumented internals or reconstruct unseen flags from guesses.

---

## Phase 2: Architecture Racing and Recompilation

For Scope 2 and Scope 3 compilations, prevent lock-in to the source layout by racing orthogonal candidate designs before committing files to disk.

### Step A: Draft 2 to 3 orthogonal candidates
1. **Candidate A (Delete-First Minimal Bedrock):** Assumes 70%+ of upstream rules are restatements or heuristics; tests compiling everything into a single 120-line `SKILL.md` + 1 lint script with zero sub-modules.
2. **Candidate B (Modular Hub-and-Spoke):** Lean hub (`<= 160` lines) linking `references/` for deep rationale and `modules/tools|outcomes|styles/` loaded strictly on demand.
3. **Candidate C (Layered Meta-OS, Scope 3 only):** Adds Layer 0 cross-harness hooks, a Canonical IR + verification CLI kernel, Layer 2 universal craft modules, and `profiles/_template/`.

### Step B: Compare and recombine
Score each candidate against three concrete criteria:
- **Always-on token cost:** smaller wins unless capability drops.
- **Router clarity:** zero overlapping triggers; an impatient agent knows where to go in 10 seconds.
- **Failure-mode immunity:** eliminates all collisions, leaks, and constant drifts discovered in Step 1.

Pick the cleanest structural base (usually Candidate B for Scope 2, Candidate C for Scope 3, Candidate A when modules prove redundant) and graft the sharpest rules or tool guards from the other candidates.

### Step C: Safe staging and native authority synthesis
1. Create the compiled skill in a staging folder (for example `<staging>/<skill-name>/`) or a new git branch. Never mutate source skills in place without explicit user confirmation.
2. Write every operational file (`SKILL.md` and `modules/**/SKILL.md`) in a **single native authority voice**:
   - Use direct imperatives and clear conditions.
   - Zero historical narration ("previously", "consolidated from", "when we merged").
   - Place all attribution, kept/discarded tracking, and conflict rulings strictly inside `references/provenance.md`, `references/conflict-log.md`, and `LICENSE-NOTICE.md`.
3. Update all relative markdown links and script constants in lockstep, then run `lint_compiled_skill.py --strict`.

---

## Phase 3: Post-Consolidation Skills Folder Cleanup Protocol

Consolidation is incomplete until the active skills folders are cleaned up. Leaving superseded source skills beside a new meta-skill guarantees trigger collisions and doubles always-on prompt overhead.

### Pre-cleanup safety gates (all required)
1. Compiled skill passes `python scripts/lint_compiled_skill.py <staging_dir> --strict`.
2. Verification / ablation meets the scope proof bar.
3. User explicitly approves the **Cleanup Manifest** listing every folder, duplicate, and plugin cache slated for archival or removal.
4. Every removed skill is first moved to a timestamped archive folder (for example `<backup_dir>/skills-archive-YYYY-MM-DD/`) or confirmed tracked in a clean git commit.

### Four cleanup targets
1. **Superseded source skills:** Remove every source skill whose craft was merged into the new meta-skill or its `modules/` from active discovery folders.
2. **Cross-harness duplicate copies:** Keep one canonical copy of each skill and link or sync secondary harness roots (`~/.agents/skills`, `~/.claude/skills`, `~/.gemini/config/skills`, `~/.codex/skills`, `.cursor/skills`) rather than letting multiple copies accumulate and trigger duplicate-name collisions.
3. **Stale plugin caches and shadow installs:** Uninstall or purge older plugin cache versions that duplicate or shadow a newer standalone skill (and remove orphaned temp clone directories inside plugin cache folders).
4. **Unnecessary and dead-weight skills:** Archive skills that are obsolete, project-specific orphans no longer in active use, already covered by built-in agent capabilities, or proven `0%` open-rate dead weight.

### Post-cleanup verification
Run a final discovery pass across all active roots:
```bash
python scripts/inventory_skills.py <active_skill_roots> --format md
```
Confirm `DUPLICATE_NAME: 0`, zero trigger collisions against retired skills, and a lower always-on token total than the pre-consolidation baseline.
