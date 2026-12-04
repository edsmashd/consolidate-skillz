# Failure States in Agent Skills and Context Files

Audit compiled skills against all 18 failure states below before shipping. Each pattern comes from real multi-skill consolidations, cross-model ports, and context-file ablations.

---

### 1. Contradictory Defaults Across Files (Domain-Unscoped Conflicts)
- **Sign:** Skill A states "default to static shots" while Skill B states "keep continuous motion under 40 px/s", with neither stating its medium.
- **Why It Hurts Agents:** Agents pick whichever rule appeared later in context or oscillate randomly between steps.
- **Detection:** Build a Decompile IR table grouped by topic/verb and sort for opposing defaults; run `inventory_skills.py` for threshold clashes.
- **Fix:** Scope each rule explicitly to its domain or medium (for example, 3D scenes vs 2D flat artwork) and record the ruling in `references/conflict-log.md`.

### 2. Cross-File Duplication and Token Bloat
- **Sign:** Identical style guides, safety warnings, or formatting checklists copy-pasted across `AGENTS.md`, a hub skill, and four sub-skills.
- **Why It Hurts Agents:** Bloated context crowds working memory, degrades instruction following, and burns always-on system prompt budget.
- **Detection:** Measure bytes, line counts, and approximate tokens per file with `inventory_skills.py`; flag descriptions over 280 chars and hubs over 200 lines.
- **Fix:** Deduplicate into one canonical rule at the highest shared layer and push detail into on-demand `references/` or `modules/`.

### 3. Franken-Skill Concatenation (Merge Residue)
- **Sign:** Operational `SKILL.md` reads like pasted sections from five authors, with mixed voices, leftover step numbers, and phrases like "merged from upstream" or "replaces the old tool skill".
- **Why It Hurts Agents:** Conflicting voices and historical meta-chatter distract the agent from execution and inflate activation tokens.
- **Detection:** Run `lint_compiled_skill.py --strict` to catch merge meta-residue inside operational `SKILL.md` files.
- **Fix:** Rewrite operational files in a single authoritative native voice; store history in `references/provenance.md` and `LICENSE-NOTICE.md`.

### 4. Prose Where Deterministic Code Belongs
- **Sign:** Multi-paragraph rules asking the model to manually verify JSON schemas, frontmatter limits, line budgets, link existence, or numeric ranges.
- **Why It Hurts Agents:** LLMs drop mechanical checks under load and waste reasoning tokens simulating a deterministic validator.
- **Detection:** Ask for every rule: "Can a 30-line script, schema, linter, type signature, or pre-commit hook verify this with zero ambiguity?"
- **Fix:** Convert the rule into code, a schema, a hook, or a test, then delete the prose.

### 5. Dead-Weight References and Never-Opened Modules
- **Sign:** Reference files or sub-modules exist on disk (or sit linked in prose) yet agents never read them during real runs.
- **Why It Hurts Agents:** Unread docs create false confidence during maintenance, drift silently, and waste routing space in the hub table.
- **Detection:** Audit agent transcripts across ablation replicates with `score_ablation.py` to find files with `0%` open rate; check unlinked orphan files with `lint_compiled_skill.py`.
- **Fix:** Delete unused files, fold a 5-line essential point into the parent step, or move the link to the exact action step that needs it.

### 6. Router Trigger Collisions
- **Sign:** Two or more skills share almost identical keywords in `name` and `description` (for example, two skills both claiming "build and polish UI components and landing pages").
- **Why It Hurts Agents:** The harness router triggers the wrong skill, activates both and wastes tokens, or leaves the agent guessing which module owns the task.
- **Detection:** Run `inventory_skills.py` and inspect pairwise Jaccard overlap on trigger terms (`TRIGGER_COLLISION` findings).
- **Fix:** Merge near-clones or carve sharp `When to invoke` and `When NOT to invoke` boundaries on every hub and module.

### 7. Uncalibrated Ceremony (Missing Scope Tiers)
- **Sign:** A single 8-stage pipeline with multi-critic reviews and full planning contracts fires for a 3-line typo fix or single-utility lookup.
- **Why It Hurts Agents:** Excessive process delays simple tasks, encourages agents to skip rules wholesale when frustrated, and wastes compute.
- **Detection:** Check whether `SKILL.md` defines at least three execution scopes with distinct proof bars.
- **Fix:** Define Scope Calibration tiers (Full Production, Surgical Fast-Path, Single-Utility) at the top of the hub so ceremony scales to blast radius.

### 8. Example-vs-Rule Contradiction
- **Sign:** A reference template, starter snippet, or worked example violates a rule stated two sections earlier (for example, an example template exceeding the motion speed or line budget rule).
- **Why It Hurts Agents:** Models imitate concrete examples far more strongly than abstract constraints, silently reproducing the violation.
- **Detection:** Run the compiled skill's own validators and scripts against every template and example in the repo.
- **Fix:** Audit and repair all examples before shipping; wire example validation into CI tests.

### 9. Personal, Machine, and Hardware Leaks
- **Sign:** Hardcoded home directories (`C:\Users\<username>\...`, `/Users/<username>/...`, `/home/<username>/...`), private brand names, fixed drive letters, single-architecture flags (ARM64-only flags), or static worker counts tuned to one laptop.
- **Why It Hurts Agents:** Fails immediately on any contributor's machine, leaks private context into open-source repos, and throttles stronger hardware.
- **Detection:** Scan all files with `inventory_skills.py` and `lint_compiled_skill.py` for concrete user paths and machine-bound constants.
- **Fix:** Replace paths with relative paths, env vars, or dynamic runtime detection; move personal/brand presets into `profiles/_template/`.

### 10. Passive Opt-In Dead Rules
- **Sign:** Critical verification or safety steps phrased as `"optionally run"`, `"if the user wants"`, `"consider checking"`, or `"when convenient"`.
- **Why It Hurts Agents:** Agents interpret soft hedging as permission to skip verification whenever time or context gets tight.
- **Detection:** Run `inventory_skills.py` to flag passive opt-in wording in active instructions.
- **Fix:** Either make the step mandatory with a clear exit gate, bind it to an explicit scope tier, or delete it if truly unneeded.

### 11. Cross-Harness Parity Drift
- **Sign:** A mandatory rule lives only inside one harness's auto-loaded file (such as an editor-specific rules directory) while another harness (such as Claude Code plugins or Codex) ignores that file completely, or stale plugin caches keep serving old revisions.
- **Why It Hurts Agents:** Rules vanish silently across harnesses, creating unreproducible failures depending on which client runs the skill.
- **Detection:** Compare entrypoints loaded by Claude Code, Antigravity, Codex, Cursor, and Gemini CLI; verify plugin manifest versions and cache refresh behavior.
- **Fix:** Anchor every critical invariant in root `SKILL.md` and portable `hooks/hooks.json` or CLI preflight gates; verify parity across harnesses.

### 12. Outdated and Model-Handicapping Guidance
- **Sign:** Legacy workarounds for weak models ("think step by step inside `<scratch>`", micromanaged micro-steps, stale CLI flags, deprecated API models).
- **Why It Hurts Agents:** Rigid micro-management caps frontier model reasoning, causes tool-call errors on retired flags, and bloats prompts.
- **Detection:** Review every procedural constraint against current tool `--help` outputs and test whether removing it changes zero-skill vs compiled scores.
- **Fix:** Delete stale workarounds and micromanagement; specify crisp outcomes, constraints, and verification gates instead.

### 13. Mushy Conflict Averaging
- **Sign:** Two sources disagreed (`-14 LUFS` vs `-16 LUFS`, or strict TDD vs rapid spike), and the author compromised with vague prose ("aim for balanced levels or tests when appropriate").
- **Why It Hurts Agents:** Ambiguous ranges force arbitrary guesses and produce inconsistent outputs across runs.
- **Detection:** Look for hedge qualifiers ("around", "when appropriate", "balanced", "depends") in rules that govern measurable outputs.
- **Fix:** Pick the sharper, falsifiable default, scope the valid exception to its own module, and document both positions in `references/conflict-log.md`.

### 14. Speculative Empty Modules
- **Sign:** Placeholder `modules/tools/future-framework/SKILL.md` stubs or generic advice files invented without real source rules or workflows.
- **Why It Hurts Agents:** Bloats the directory map and tricks routers into loading thin, unhelpful instructions.
- **Detection:** Cross-check every module against `references/provenance.md` and check line/rule substance.
- **Fix:** Delete speculative modules; only ship modules backed by real source craft and distinct tool/outcome rules.

### 15. Stale Constant Drift Across Markdown and Scripts
- **Sign:** Updating a limit in `SKILL.md` (for example changing `-1.5 dBTP` to `-2.5 dBTP`, or `200 lines` to `180 lines`) while helper scripts, hooks, or sub-skills still hardcode the old number.
- **Why It Hurts Agents:** Scripts fail outputs that the markdown explicitly instructed, trapping the agent in retry loops.
- **Detection:** Run `inventory_skills.py` threshold-drift checks across BOTH markdown files and `scripts/` in a single sweep.
- **Fix:** Store shared thresholds in one config/constant source of truth read by scripts and cited consistently in docs; add a sync test in CI.

### 16. Unverified Self-Graded Compilation
- **Sign:** An author declares a compiled skill "cleaner and better" after reading it once, without testing whether lints fail on known-bad inputs or running blinded ablation against the original and zero-skill baselines.
- **Why It Hurts Agents:** Lossy pruning silently breaks edge cases while keeping placebo prose that scores identically to having no skill at all.
- **Detection:** Check for a missing ablation scorecard, missing known-bad test proof, or unanchored self-grading.
- **Fix:** Prove every check fails on a known-bad fixture first, then run 3-condition blinded ablation and score it with `score_ablation.py`.

### 17. Cross-Model Mismatch (Unported Model Quirks)
- **Sign:** A skill written for one model family is copied verbatim onto another (for example, Claude-style XML and ALL-CAPS rules on Gemini, Gemini native-audio instructions on Claude, or step-by-step `<scratchpad>` scripts on reasoning models like Codex/o-series).
- **Why It Hurts Agents:** Causes hallucinated sensory verdicts, over-caution or early stopping, wasted tokens on dead formatting syntax, or reasoning degradation on the target model.
- **Detection:** Audit for locked harness tool names, assumed modalities (hearing/vision/parallel subagents), chain-of-thought micromanagement, and screaming warnings; run a 2-task smoke ablation on the target agent.
- **Fix:** Keep one harness-neutral core `SKILL.md`, enforce invariants in code, apply subtle target-agent adjustments from `references/agent-model-tuning.md`, and verify on the target model.

### 18. Orphaned Source Skills Left Behind (Unfinished Cleanup)
- **Sign:** A newly compiled meta-skill is installed while the old fragmented skills it replaced, duplicate cross-harness copies, or older plugin cache versions remain active in discovery folders.
- **Why It Hurts Agents:** Doubles always-on system-prompt token tax, causes immediate router trigger collisions, and lets agents randomly invoke outdated skills instead of the compiled meta-skill.
- **Detection:** Run `inventory_skills.py` across all active skill roots and check for `DUPLICATE_NAME`, high `TRIGGER_COLLISION` scores, and duplicate standalone vs plugin installs.
- **Fix:** Execute Step 7 (archive originals with user approval, delete superseded sources and stale caches from active roots, unify canonical directories, and re-verify with `inventory_skills.py`).
