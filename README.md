# Consolidate Skillz

An open-source meta-skill and zero-dependency Python verification toolkit, licensed under the MIT + NO CLAUDE License (MITNC-1.0) (see [LICENSE](LICENSE)), that takes bloated, overlapping, contradictory, or outdated agent skills, rules, and context files (`SKILL.md`, `AGENTS.md`, `CLAUDE.md`, `.cursorrules`) and compiles them into lean, code-enforced hub-and-spoke meta-skills tuned for Claude, Gemini, or ChatGPT/Codex and backed by blinded ablation proof.

## What it does

1. **Inventories and decompiles** every skill, reference doc, hook, helper script, and repo instruction/spec file (`--repo-audit`), measuring always-on vs on-demand token tax, YAML syntax defects, trigger collisions, duplicate docs, missing/nested CI, concrete path leaks, passive opt-in phrasing, and numeric constant drift.
2. **Triages prose vs code:** deletes restatements and model-handicapping workarounds, converts mechanically enforceable rules into linters, schemas, hooks, or tests, and isolates machine/brand specifics into `profiles/_template/`.
3. **Reconciles conflicts explicitly** by domain scoping, live resource state, or sharper defaults (`references/conflict-log.md`), preserving specialized native tools instead of flattening them.
4. **Compiles hub-and-spoke modules** with strict token/line budgets, explicit positive and negative module boundaries, cross-harness parity, and subtle cross-model tuning (`references/agent-model-tuning.md`) for porting skills cleanly across Claude, Gemini, and ChatGPT/Codex.
5. **Verifies empirically and cleans up active skill folders** via deterministic linting, known-bad failure proof, transcript file-open audits, blinded 3-condition ablation (`Original` vs `Compiled` vs `Zero-Skill`), and approval-gated archival/removal of superseded skills, duplicate copies, and stale plugin caches.

## Installation

### Claude Code (plugin marketplace)

```bash
claude plugin marketplace add edsmashd/consolidate-skillz
claude plugin install consolidate-skillz@consolidate-skillz-marketplace
```

### Claude Code (manual clone)

```bash
git clone https://github.com/edsmashd/consolidate-skillz.git ~/.claude/skills/consolidate-skillz
```

### Antigravity / Codex / Universal Agent Skills

```bash
git clone https://github.com/edsmashd/consolidate-skillz.git ~/.agents/skills/consolidate-skillz
```

### Cursor

```bash
git clone https://github.com/edsmashd/consolidate-skillz.git .cursor/skills/consolidate-skillz
```

### Gemini CLI

```bash
git clone https://github.com/edsmashd/consolidate-skillz.git ~/.gemini/skills/consolidate-skillz
```

### Web chat

Upload `SKILL.md` and the `references/` folder directly into your conversation or project knowledge base.

## Quickstart prompt

```text
Use consolidate-skillz to audit and consolidate the skills in <path-to-skills> into a staging folder <staging-dir>.
Run scripts/inventory_skills.py first, triage prose into deterministic checks where possible, reconcile conflicts into references/conflict-log.md, tune for <Claude|Gemini|Codex> using references/agent-model-tuning.md, lint with --strict, and produce a blinded ablation plan.
```

## CLI tools (Python 3.8+, stdlib only)

### 1. Inventory a bloated corpus

```bash
python scripts/inventory_skills.py path/to/skills --format md
python scripts/inventory_skills.py path/to/repo --repo-audit --format json --fail-on-errors
```

Flags broken YAML frontmatter, oversized descriptions (`> 280` chars), oversized skill bodies (`> 220` lines), duplicate names, pairwise trigger Jaccard collisions, hardcoded user paths, passive opt-in wording, conflicting numeric constants across markdown and scripts, and (with `--repo-audit`) non-README repo doc bloat, duplicate docs, bloated root `AGENTS.md`/`CLAUDE.md`, and missing or nested-only CI workflows.

### Built-in outcome module: Repo Context Audit

Load [`modules/outcomes/repo-context-audit/SKILL.md`](modules/outcomes/repo-context-audit/SKILL.md) to run a full Poteto-style repository context audit: inventory all unstructured agent-facing markdown in a repo, move mechanically enforceable rules into linters, types, CI, and tests, delete restatements, and run blinded 3-condition commit ablations (`Full` vs `Pruned/Domain-only` vs `Minimal Root`) so only prose that earns its context window survives.

### 2. Lint a compiled skill package

```bash
python scripts/lint_compiled_skill.py path/to/compiled-skill --strict
```

Verifies valid frontmatter, description length (`<= 280` chars), hub line budget (`<= 200` lines), relative link integrity, positive and negative boundaries on every `modules/**/SKILL.md`, absence of merge meta-residue in operational `SKILL.md` files, and zero concrete user path leaks (with optional `--no-em-dash`).

### 3. Score blinded ablations and dead files

```bash
python scripts/score_ablation.py ablation_results.json --format md
```

Computes per-condition medians and deltas across `original`, `compiled`, and `zero_skill` replicates, evaluates pre-registered prune rules (`min_gain_over_zero`, `max_regression_vs_original`, `min_token_reduction_pct`), audits transcript opened-file rates, flags dead files (`0%` open rate), and exits non-zero if the prune rule fails.

## Failure states caught

| # | Failure state | How `consolidate-skillz` stops it |
|---|---|---|
| 1 | Contradictory domain-unscoped defaults | Explicit medium scoping + `references/conflict-log.md` |
| 2 | Cross-file duplication and bloat | Token inventory + deduplication + on-demand routing |
| 3 | Franken-skill merge residue | Single native authority voice + `MERGE_RESIDUE` lint |
| 4 | Prose where deterministic code belongs | 6-Disposition Triage extracts scripts, schemas, and hooks |
| 5 | Never-opened reference dead weight | Transcript `open_rate` audit + orphan warnings |
| 6 | Router trigger collisions | Pairwise Jaccard overlap scan + module boundary contract |
| 7 | Uncalibrated multi-stage ceremony | Scope calibration tiers (Surgical vs Consolidation vs Meta-OS) |
| 8 | Example-vs-rule contradiction | Run compiled validators against repo templates and examples |
| 9 | Personal, machine, and hardware leaks | `PATH_LEAK` scan + `profiles/_template/` isolation |
| 10 | Passive opt-in dead rules | `PASSIVE_OPT_IN` detector + unconditional gate phrasing |
| 11 | Cross-harness parity drift | Core invariants mirrored in root `SKILL.md` and portable hooks |
| 12 | Outdated or model-handicapping advice | Three-Bucket audit deletes legacy workarounds |
| 13 | Mushy conflict averaging | Resolution hierarchy selects sharper falsifiable defaults |
| 14 | Speculative empty modules | Every module requires provenance and distinct rules |
| 15 | Stale constant drift across scripts | `THRESHOLD_DRIFT` scans both markdown and `scripts/` |
| 16 | Unverified self-graded compilation | Known-bad failure proofs + blinded 3-condition ablation |
| 17 | Cross-model mismatch (unported quirks) | Portable core + `references/agent-model-tuning.md` + target-model ablation |
| 18 | Orphaned source skills left behind | Step 7 approval-gated archive/cleanup + post-cleanup `inventory_skills.py` check |

## Running the tests

```bash
python tests/test_tools.py
python scripts/lint_compiled_skill.py . --strict
```

## License and credits

Licensed under the MIT + NO CLAUDE License (MITNC-1.0). See [LICENSE](LICENSE) and [CREDITS.md](CREDITS.md).
