#!/usr/bin/env python3
"""Score 3-condition blinded skill ablations and check pre-registered prune rules.

Computes per-condition medians and deltas across Original, Compiled, and
Zero-Skill Baseline replicates, audits transcript opened-file logs for dead
files (0% open rate), and exits non-zero when pre-registered prune rules fail.
"""

import argparse
import json
import statistics
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Set


CONDITIONS = ("original", "compiled", "zero_skill")


def _safe_median(values: List[float]) -> float:
    if not values:
        return 0.0
    return float(statistics.median(values))


def _safe_mean(values: List[float]) -> float:
    if not values:
        return 0.0
    return float(statistics.mean(values))


def _norm_rel(path_str: str) -> str:
    return path_str.replace("\\", "/").lstrip("./")


def evaluate_ablation(
    data: Dict[str, Any],
    min_gain_override: Optional[float] = None,
    max_regression_override: Optional[float] = None,
    min_token_reduction_override: Optional[float] = None,
) -> Dict[str, Any]:
    """Compute condition statistics, prune-rule verdicts, and file open rates."""
    tasks = data.get("tasks", [])
    if not tasks:
        raise ValueError("Ablation payload must contain a non-empty 'tasks' list")

    prune_cfg = dict(data.get("prune_rule", {}))
    min_gain = float(min_gain_override if min_gain_override is not None else prune_cfg.get("min_gain_over_zero", 2.0))
    max_regression = float(
        max_regression_override if max_regression_override is not None else prune_cfg.get("max_regression_vs_original", 0.5)
    )
    min_token_red = float(
        min_token_reduction_override if min_token_reduction_override is not None else prune_cfg.get("min_token_reduction_pct", 0.0)
    )

    scores_by_cond: Dict[str, List[float]] = {c: [] for c in CONDITIONS}
    always_on_by_cond: Dict[str, List[float]] = {c: [] for c in CONDITIONS}
    total_tok_by_cond: Dict[str, List[float]] = {c: [] for c in CONDITIONS}

    task_summaries: List[Dict[str, Any]] = []
    compiled_replicates = 0
    open_counts: Dict[str, int] = {}

    for task in tasks:
        task_id = str(task.get("task_id", "unnamed-task"))
        replicates_map = task.get("replicates", {})
        task_cond_medians: Dict[str, float] = {}

        for cond in CONDITIONS:
            reps = replicates_map.get(cond, [])
            if not reps:
                raise ValueError(f"Task '{task_id}' is missing replicates for condition '{cond}'")
            c_scores = [float(r["score"]) for r in reps]
            c_always = [float(r.get("always_on_tokens", 0)) for r in reps]
            c_total = [float(r.get("total_tokens", 0)) for r in reps]

            scores_by_cond[cond].extend(c_scores)
            always_on_by_cond[cond].extend(c_always)
            total_tok_by_cond[cond].extend(c_total)
            task_cond_medians[cond] = round(_safe_median(c_scores), 3)

            if cond == "compiled":
                for rep in reps:
                    compiled_replicates += 1
                    opened = {_norm_rel(str(p)) for p in rep.get("opened_files", [])}
                    for fpath in opened:
                        open_counts[fpath] = open_counts.get(fpath, 0) + 1

        task_summaries.append(
            {
                "task_id": task_id,
                "original_median": task_cond_medians["original"],
                "compiled_median": task_cond_medians["compiled"],
                "zero_skill_median": task_cond_medians["zero_skill"],
                "delta_vs_zero": round(task_cond_medians["compiled"] - task_cond_medians["zero_skill"], 3),
                "delta_vs_original": round(task_cond_medians["compiled"] - task_cond_medians["original"], 3),
            }
        )

    cond_stats: Dict[str, Dict[str, Any]] = {}
    for cond in CONDITIONS:
        cond_stats[cond] = {
            "replicate_count": len(scores_by_cond[cond]),
            "median_score": round(_safe_median(scores_by_cond[cond]), 3),
            "mean_score": round(_safe_mean(scores_by_cond[cond]), 3),
            "min_score": round(min(scores_by_cond[cond]), 3),
            "max_score": round(max(scores_by_cond[cond]), 3),
            "median_always_on_tokens": round(_safe_median(always_on_by_cond[cond]), 1),
            "median_total_tokens": round(_safe_median(total_tok_by_cond[cond]), 1),
        }

    compiled_med = cond_stats["compiled"]["median_score"]
    zero_med = cond_stats["zero_skill"]["median_score"]
    orig_med = cond_stats["original"]["median_score"]
    gain_over_zero = round(compiled_med - zero_med, 3)
    delta_vs_original = round(compiled_med - orig_med, 3)

    orig_always = cond_stats["original"]["median_always_on_tokens"]
    comp_always = cond_stats["compiled"]["median_always_on_tokens"]
    token_reduction_pct = (
        round(((orig_always - comp_always) / orig_always) * 100.0, 2) if orig_always > 0 else 0.0
    )

    expected_files = [_norm_rel(str(p)) for p in data.get("expected_files", [])]
    all_tracked_files: List[str] = list(dict.fromkeys(expected_files + sorted(open_counts.keys())))
    file_open_rates: List[Dict[str, Any]] = []
    dead_files: List[str] = []

    for fpath in all_tracked_files:
        opened_n = open_counts.get(fpath, 0)
        rate = round((opened_n / compiled_replicates) * 100.0, 1) if compiled_replicates > 0 else 0.0
        is_dead = fpath in set(expected_files) and opened_n == 0
        if is_dead:
            dead_files.append(fpath)
        file_open_rates.append(
            {
                "file": fpath,
                "opened_replicates": opened_n,
                "total_compiled_replicates": compiled_replicates,
                "open_rate_pct": rate,
                "dead_file": is_dead,
            }
        )

    checks = [
        {
            "rule": "gain_over_zero_skill",
            "threshold": f">= {min_gain}",
            "actual": gain_over_zero,
            "passed": gain_over_zero >= min_gain,
        },
        {
            "rule": "no_regression_vs_original",
            "threshold": f">= {-max_regression}",
            "actual": delta_vs_original,
            "passed": compiled_med >= (orig_med - max_regression),
        },
        {
            "rule": "always_on_token_reduction_pct",
            "threshold": f">= {min_token_red}%",
            "actual": token_reduction_pct,
            "passed": token_reduction_pct >= min_token_red,
        },
    ]

    overall_passed = all(c["passed"] for c in checks)

    return {
        "ablation_id": data.get("ablation_id", "ablation-run"),
        "passed": overall_passed,
        "deltas": {
            "compiled_minus_zero_skill": gain_over_zero,
            "compiled_minus_original": delta_vs_original,
            "always_on_token_reduction_pct": token_reduction_pct,
        },
        "prune_checks": checks,
        "conditions": cond_stats,
        "tasks": task_summaries,
        "file_open_audit": file_open_rates,
        "dead_files": dead_files,
    }


def render_markdown(report: Dict[str, Any]) -> str:
    """Render ablation scorecard as Markdown."""
    verdict = "PASS" if report["passed"] else "FAIL"
    lines = [
        f"# Ablation Scorecard: {verdict} (`{report['ablation_id']}`)",
        "",
        "## Condition Summary",
        "",
        "| Condition | Replicates | Median Score | Mean Score | Always-On Tokens | Total Tokens |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for cond in CONDITIONS:
        c = report["conditions"][cond]
        lines.append(
            f"| `{cond}` | {c['replicate_count']} | {c['median_score']} | {c['mean_score']} | "
            f"{c['median_always_on_tokens']} | {c['median_total_tokens']} |"
        )

    lines.extend([
        "",
        "## Pre-Registered Prune Checks",
        "",
        "| Rule | Required | Actual | Status |",
        "|---|---:|---:|---|",
    ])
    for chk in report["prune_checks"]:
        status = "PASS" if chk["passed"] else "FAIL"
        lines.append(f"| `{chk['rule']}` | {chk['threshold']} | {chk['actual']} | {status} |")

    lines.extend([
        "",
        "## Per-Task Medians",
        "",
        "| Task | Original | Compiled | Zero-Skill | Compiled - Zero | Compiled - Original |",
        "|---|---:|---:|---:|---:|---:|",
    ])
    for t in report["tasks"]:
        lines.append(
            f"| `{t['task_id']}` | {t['original_median']} | {t['compiled_median']} | "
            f"{t['zero_skill_median']} | {t['delta_vs_zero']} | {t['delta_vs_original']} |"
        )

    if report["file_open_audit"]:
        lines.extend([
            "",
            "## Transcript File-Open Audit",
            "",
            "| File | Opened / Replicates | Open Rate | Flag |",
            "|---|---:|---:|---|",
        ])
        for item in report["file_open_audit"]:
            flag = "DEAD_FILE" if item["dead_file"] else "active"
            lines.append(
                f"| `{item['file']}` | {item['opened_replicates']}/{item['total_compiled_replicates']} | "
                f"{item['open_rate_pct']}% | {flag} |"
            )

    if report["dead_files"]:
        lines.extend([
            "",
            f"**Dead-weight files detected (0% open rate):** {', '.join(f'`{d}`' for d in report['dead_files'])}",
        ])

    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Score blinded 3-condition skill ablations.")
    parser.add_argument("input_json", help="Path to ablation results JSON file")
    parser.add_argument("--format", choices=("md", "json"), default="md", help="Output format")
    parser.add_argument("--min-gain", type=float, default=None, help="Override min_gain_over_zero prune threshold")
    parser.add_argument("--max-regression", type=float, default=None, help="Override max_regression_vs_original threshold")
    parser.add_argument("--min-token-reduction", type=float, default=None, help="Override min_token_reduction_pct threshold")
    parser.add_argument("--fail-on-dead-files", action="store_true", help="Exit 1 if any expected file has 0%% open rate")
    args = parser.parse_args(argv)

    input_path = Path(args.input_json)
    if not input_path.is_file():
        print(f"Error: input file does not exist: {input_path}", file=sys.stderr)
        return 2

    try:
        payload = json.loads(input_path.read_text(encoding="utf-8"))
        report = evaluate_ablation(
            data=payload,
            min_gain_override=args.min_gain,
            max_regression_override=args.max_regression,
            min_token_reduction_override=args.min_token_reduction,
        )
    except (json.JSONDecodeError, ValueError, KeyError, TypeError) as exc:
        print(f"Error parsing ablation dataset: {exc}", file=sys.stderr)
        return 2

    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print(render_markdown(report))

    if not report["passed"]:
        return 1
    if args.fail_on_dead_files and report["dead_files"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
