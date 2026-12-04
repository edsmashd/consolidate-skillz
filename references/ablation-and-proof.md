# Blinded Ablation, Anti-Reward-Hacking, and Pre-Mortem Proof

Never trust a skill refactor on visual inspection alone. Prove that pruning bloat and moving rules to code preserves or improves quality while cutting context cost.

---

## Part 1: Blinded Ablation Protocol

### 1. Select 1 to 3 representative tasks
Pick tasks that stress the rules you pruned or rewrote:
- **1 core happy-path task** where the original skill fired frequently.
- **1 conflict/edge-case task** where two old rules previously disagreed or triggered constant drift.
- **1 cross-boundary task** testing whether an on-demand module activates when needed and stays unloaded when irrelevant.

Write deterministic probe checks (unit tests, schema checks, build commands) plus a crisp 10-point rubric BEFORE generating any outputs.

### 2. Pre-register the prune rule
Write down the acceptance thresholds before seeing a single run. Default rule:
- **Beat zero-skill baseline:** `compiled_median - zero_skill_median >= 2.0` (on a 10-point rubric), proving the compiled skill earns its context cost.
- **No meaningful regression vs bloated originals:** `compiled_median >= original_median - 0.5` (ideally `>= original_median`).
- **Context efficiency:** measurable always-on token reduction (typically `>= 30%`) and zero dead files (`open_rate > 0%` across target tasks).
- **Prune tie-breaker:** Whenever a larger text set fails to beat the smaller text set by the pre-registered margin, keep the smaller text set.

### 3. Run 3 isolated conditions with fresh replicates
Use clean git checkouts and fresh agent sessions (default **3 replicates per task per condition**) that differ **only** in loaded instructions:
- **Condition A (`original`):** Bloated original skills, rules, and context files.
- **Condition B (`compiled`):** Compiled hub `SKILL.md` + on-demand `references/` and `modules/`.
- **Condition C (`zero_skill`):** Minimal or empty skill context (project code and standard tests only).

### 4. Transcript file-open leak audit
Inspect every replicate's tool-call log to verify which files the agent actually read (`read_file`, shell `cat`, etc.):
- Compute `open_rate = replicates_opened / total_compiled_replicates` per reference and module file.
- Any file with `0%` open rate across all tasks that supposedly needed it is **dead weight**: delete it, fold its core 3 lines into the calling step, or sharpen its link trigger in `SKILL.md`.

### 5. Blind grading and scoring
1. Strip branch names, commit SHAs, file paths revealing condition names, and author notes from diffs and generated artifacts. Label outputs neutrally (`Submission 1`, `Submission 2`, `Submission 3` in shuffled order).
2. Pass anonymized artifacts, task prompt, rubric, and deterministic test outputs to a fresh judge model with no prior conversation context (see Judge Brief template below).
3. Record scores, token counts, and opened files into JSON and score deterministically:
   ```bash
   python scripts/score_ablation.py results.json --format md
   ```
4. Convert recurring failures caught in ablation into **deterministic tests, schemas, or lints**, never into new defensive paragraphs in `SKILL.md`.

### Blind Judge Brief Template
```text
You are grading anonymized agent outputs for task: <TASK_ID>.
Do not guess which condition produced which output.

Inputs provided:
1. Task specification and deterministic test results per submission.
2. Diffs and output artifacts labeled Submission A, B, C (randomized).
3. Named reference bar: <CONCRETE REFERENCE EXAMPLE OR SPEC>.

Score each submission on a 0-10 scale across:
- Functional correctness and deterministic test pass rate (0-4)
- Adherence to architecture and domain constraints (0-3)
- Absence of defects, regressions, or wasted edits (0-3)

Return a JSON block with per-submission scores, one concrete strength, and at least one concrete weak point per submission.
```

### Expected JSON Schema for `scripts/score_ablation.py`
```json
{
  "ablation_id": "domain-consolidation-v1",
  "prune_rule": {
    "min_gain_over_zero": 2.0,
    "max_regression_vs_original": 0.5,
    "min_token_reduction_pct": 30.0
  },
  "expected_files": [
    "SKILL.md",
    "references/domain-rules.md",
    "modules/tools/stack-a/SKILL.md"
  ],
  "tasks": [
    {
      "task_id": "task-1",
      "max_score": 10,
      "replicates": {
        "original": [{"score": 7.5, "always_on_tokens": 3200, "total_tokens": 9800, "opened_files": []}],
        "compiled": [{"score": 8.5, "always_on_tokens": 140, "total_tokens": 4100, "opened_files": ["SKILL.md", "references/domain-rules.md"]}],
        "zero_skill": [{"score": 5.0, "always_on_tokens": 0, "total_tokens": 2500, "opened_files": []}]
      }
    }
  ]
}
```

---

## Part 2: Anti-Reward-Hacking Discipline

1. **Known-bad failure proof first:** Every linter or test written during compilation MUST fail on a concrete known-bad fixture (broken links, oversized frontmatter, leaked user path, missing module negative boundary) before you trust an exit 0 pass.
2. **Separate diffs:** Review test/eval diffs independently from skill/code diffs so a judge or test suite is never subtly relaxed to force a green run.
3. **Anchored grading:** Always score against a named reference bar and deterministic tests rather than unanchored self-grading.

---

## Part 3: 60-Second Hostile Pre-Mortem and 3-Lens Stress Test

Before declaring any compiled skill ready, review it rapidly through three adversarial lenses:

1. **Skeptical Ablation Reviewer:** Points at every remaining sentence in `SKILL.md` and asks: "Prove this sentence changes agent behavior over the zero-skill baseline, or cut it."
2. **Hostile Router and Maintainer:** Hunts for overlapping description keywords across modules, missing `When NOT to invoke` clauses, stale numeric constants between docs and scripts, concrete local path leaks, and harness parity gaps.
3. **Impatient First-Time Agent:** Opens `SKILL.md` cold for 10 seconds. If scope selection, next command, and module routing are not obvious immediately, compress the top layout until they are.
