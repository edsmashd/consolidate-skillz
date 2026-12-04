---
name: repo-context-audit
description: Audit all unstructured agent-facing text in a repository (AGENTS.md, CLAUDE.md, GEMINI.md, cursor rules, skills, and spec docs), convert enforceable prose into code, lints, types, or tests, and prove remaining text earns its context via blinded ablation.
---

# Repo Context Audit

## When to invoke
Use when auditing a software repository (or multi-repo fleet) to strip bloated agent instructions, convert prose rules into executable code/lints/types/CI/tests, catch missing or broken nested CI, and prove empirically which instructions actually help agents rather than degrading them.

## When NOT to invoke
Do NOT invoke when merely consolidating standalone reusable skills across a personal skills folder with no target application codebase (use the core `consolidate-skillz` workflow directly).

---

## Core Principle: Replace Prose With Executable Code

Unstructured agent-facing markdown (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.cursorrules`, architecture specs, handoff docs, and inline skills) silently degrades execution when it restates code, drifts from reality, duplicates rules, or sits unopened in the prompt. Every surviving line of repo context must prove it beats a smaller context set.

---

## Five-Step Repo Audit Loop

### 1. Inventory all unstructured agent-facing text
Run the repo-audit scanner across the target repository first:
```bash
python scripts/inventory_skills.py <repo_root> --repo-audit --format md
```
Record:
- Every root/nested instruction file (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.cursorrules`, `.cursor/rules/*`), local skill, and non-README architecture/spec/plan/handoff markdown doc with its byte size and approx token footprint.
- Duplicate markdown files (`DUPLICATE_DOC`), bloated root instruction files (`BLOATED_ROOT_CONTEXT`, `> 200` lines), hardcoded user paths (`PATH_LEAK`), numeric constant drift (`THRESHOLD_DRIFT`), and CI gaps (`MISSING_ROOT_CI` or `NESTED_ONLY_CI`).

### 2. Classify every claim into three buckets
Read each inventoried file and assign every distinct rule or claim to exactly one bucket:

| Classification | Rule | Action |
|---|---|---|
| **1. Restates code, types, or defaults** | Repeats folder trees, function signatures, type definitions, or standard framework conventions the model reads directly from code | **Delete** |
| **2. Mechanically enforceable** | Naming rules, import boundaries, formatting, schema invariants, forbidden patterns, build/test commands, or constant bounds | **Convert** into a linter, type/compiler check, typed API, schema validator, hook, or test, then **delete the prose** |
| **3. Irreducible judgment call** | Non-obvious architectural trade-offs, domain invariants, release/safety boundaries, or gotchas no static check can express | **Candidate to keep**, only if concise and proven in Step 4 |

### 3. Prune and enforce in code first
1. Wire enforceable rules into linters, typechecks, hooks, unit/probe tests, and root `.github/workflows/` CI **before** deleting the matching prose.
2. Prove every new check fails on a known-bad commit or synthetic fixture before trusting an exit `0` pass.
3. Delete dead prose, duplicated specs, and stale handoff clutter (in a clean git branch or staging copy first; get explicit user approval before deleting tracked repo docs).
4. Shrink root `AGENTS.md` / `CLAUDE.md` / `GEMINI.md` strictly to irreducible project-wide facts that automated checks cannot catch (`<= 150` lines target).

### 4. Run a blinded 3-condition ablation before keeping remaining prose
Follow `references/ablation-and-proof.md` on the target repo:
1. Pick `1` to `2` representative real repo tasks with an objective rubric and deterministic probe tests.
2. **Pre-register a prune rule** before running (default: **drop the larger text set unless its median beats the smaller set by at least `2.0` points**).
3. Run `3` fresh isolated replicates per condition on clean commits that differ **only** in the text under test:
   - **Condition A (`original`):** Full current instructions, skills, and extra markdown docs.
   - **Condition B (`compiled`):** Pruned domain-only instructions plus newly extracted CI/lints/tests.
   - **Condition C (`zero_skill`):** Minimal root instructions only (`0` skills and `0` extra docs).
4. **Audit transcripts for leaks:** Verify which docs and skills were actually opened vs merely sitting in the system prompt or repo unread.
5. **Blind grade diffs and built artifacts only:** Strip branch names, SHAs, and notes; grade with a fresh separate judge model plus automated probe tests, then score deterministically:
   ```bash
   python scripts/score_ablation.py <results.json> --format md
   ```

### 5. Report scorecard, delete losers, and close the loop in code
Deliver a concise audit report listing:
- Before/after byte and token footprint of all agent-facing text.
- Every rule moved from prose into CI/lints/types/tests (with exact file paths and failing-then-passing proof).
- Full ablation scorecard, every doc/skill with `0%` open rate, and exact cases where extra text hurt vs helped.
- Delete everything that fails the pre-registered prune rule (after user approval).
- Turn any recurring failure mode discovered during ablation into a permanent test, type, or lint check, **never new defensive prose**.
