#!/usr/bin/env python3
"""Unit and CLI integration tests for consolidate-skillz verification tools."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"

sys.path.insert(0, str(SCRIPTS_DIR))
import inventory_skills  # noqa: E402
import lint_compiled_skill  # noqa: E402
import score_ablation  # noqa: E402


def run_cli(script_name: str, args: list) -> subprocess.CompletedProcess:
    """Execute a bundled CLI script via Python subprocess."""
    cmd = [sys.executable, str(SCRIPTS_DIR / script_name)] + args
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


class TestInventorySkills(unittest.TestCase):
    def test_detects_all_planted_defects_in_known_bad_corpus(self) -> None:
        bad_dir = FIXTURES_DIR / "known_bad_corpus"
        proc = run_cli("inventory_skills.py", [str(bad_dir), "--format", "json"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        report = json.loads(proc.stdout)
        codes = {f["code"] for f in report["findings"]}

        expected_codes = {
            "BROKEN_YAML",
            "OVERSIZED_DESCRIPTION",
            "OVERSIZED_SKILL",
            "TRIGGER_COLLISION",
            "DUPLICATE_NAME",
            "PATH_LEAK",
            "PASSIVE_OPT_IN",
            "THRESHOLD_DRIFT",
        }
        missing = expected_codes - codes
        self.assertFalse(missing, f"Missed expected findings: {missing}; got {codes}")

        # Verify --fail-on-errors exits non-zero on errors
        err_proc = run_cli("inventory_skills.py", [str(bad_dir), "--fail-on-errors"])
        self.assertEqual(err_proc.returncode, 1)

    def test_clean_on_known_good_compiled(self) -> None:
        good_dir = FIXTURES_DIR / "known_good_compiled"
        proc = run_cli("inventory_skills.py", [str(good_dir), "--format", "json", "--fail-on-errors"])
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report["summary"]["error_count"], 0)
        self.assertEqual(report["summary"]["warning_count"], 0)

    def test_yaml_block_scalars_and_urls(self) -> None:
        text = (
            "---\n"
            "name: sample-skill\n"
            "description: >-\n"
            "  First line of description\n"
            "  continued here.\n"
            "homepage: https://example.com/docs\n"
            "tags:\n"
            "  - alpha\n"
            "  - beta\n"
            "---\n\n"
            "# Body\n"
        )
        fm = inventory_skills.parse_frontmatter(text)
        self.assertTrue(fm.has_frontmatter)
        self.assertEqual(fm.errors, [])
        self.assertEqual(fm.data["name"], "sample-skill")
        self.assertEqual(fm.data["description"], "First line of description continued here.")
        self.assertEqual(fm.data["homepage"], "https://example.com/docs")
        self.assertEqual(fm.data["tags"], ["alpha", "beta"])

    def test_repo_audit_detects_nested_ci_bloated_root_and_duplicate_docs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "AGENTS.md").write_text("\n".join(f"Rule line {i}" for i in range(215)), encoding="utf-8")
            (root / "docs").mkdir()
            dup_body = "Shared architecture specification prose repeated verbatim across docs. " * 4
            (root / "docs" / "spec-a.md").write_text(dup_body, encoding="utf-8")
            (root / "docs" / "spec-b.md").write_text(dup_body, encoding="utf-8")
            nested_ci = root / "subapp" / ".github" / "workflows"
            nested_ci.mkdir(parents=True)
            (nested_ci / "ci.yml").write_text("name: nested\n", encoding="utf-8")

            proc = run_cli("inventory_skills.py", [str(root), "--repo-audit", "--format", "json"])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            report = json.loads(proc.stdout)
            codes = {f["code"] for f in report["findings"]}
            self.assertIn("NESTED_ONLY_CI", codes)
            self.assertIn("BLOATED_ROOT_CONTEXT", codes)
            self.assertIn("DUPLICATE_DOC", codes)
            self.assertEqual(report["summary"]["repo_doc_count"], 2)


class TestLintCompiledSkill(unittest.TestCase):
    def test_strict_fails_on_known_bad_compiled(self) -> None:
        bad_compiled = FIXTURES_DIR / "known_bad_compiled"
        proc = run_cli("lint_compiled_skill.py", [str(bad_compiled), "--strict", "--format", "json"])
        self.assertEqual(proc.returncode, 1)
        report = json.loads(proc.stdout)
        self.assertFalse(report["passed"])
        codes = {i["code"] for i in report["issues"]}

        expected_codes = {
            "BROKEN_LINK",
            "HUB_OVER_BUDGET",
            "MERGE_RESIDUE",
            "PATH_LEAK",
            "MISSING_MODULE_BOUNDARY",
        }
        missing = expected_codes - codes
        self.assertFalse(missing, f"Missed expected lint errors: {missing}; got {codes}")

    def test_strict_passes_on_known_good_compiled(self) -> None:
        good_compiled = FIXTURES_DIR / "known_good_compiled"
        proc = run_cli(
            "lint_compiled_skill.py",
            [str(good_compiled), "--strict", "--fail-on-warnings", "--no-em-dash", "--format", "json"],
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        report = json.loads(proc.stdout)
        self.assertTrue(report["passed"])
        self.assertEqual(report["summary"]["error_count"], 0)
        self.assertEqual(report["summary"]["warning_count"], 0)

    def test_dogfood_repo_root_passes_strict_and_no_em_dash(self) -> None:
        proc = run_cli(
            "lint_compiled_skill.py",
            [str(REPO_ROOT), "--strict", "--fail-on-warnings", "--no-em-dash", "--format", "json"],
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        report = json.loads(proc.stdout)
        self.assertTrue(report["passed"])
        self.assertEqual(report["summary"]["error_count"], 0)
        self.assertEqual(report["summary"]["warning_count"], 0)

    def test_no_em_dash_catches_em_dash_when_enabled(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "SKILL.md").write_text(
                "---\nname: em-dash-test\ndescription: Short valid description.\n---\n\nText \u2014 dash.\n",
                encoding="utf-8",
            )
            default_proc = run_cli("lint_compiled_skill.py", [str(root), "--strict"])
            self.assertEqual(default_proc.returncode, 0)

            strict_em_proc = run_cli("lint_compiled_skill.py", [str(root), "--strict", "--no-em-dash"])
            self.assertEqual(strict_em_proc.returncode, 1)


class TestScoreAblation(unittest.TestCase):
    def test_winning_ablation_passes_and_flags_dead_file(self) -> None:
        sample = FIXTURES_DIR / "sample_ablation.json"
        proc = run_cli("score_ablation.py", [str(sample), "--format", "json"])
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        report = json.loads(proc.stdout)
        self.assertTrue(report["passed"])
        self.assertGreaterEqual(report["deltas"]["compiled_minus_zero_skill"], 2.0)
        self.assertGreater(report["deltas"]["always_on_token_reduction_pct"], 50.0)
        self.assertEqual(report["dead_files"], ["references/unused-checklist.md"])

        dead_proc = run_cli("score_ablation.py", [str(sample), "--fail-on-dead-files"])
        self.assertEqual(dead_proc.returncode, 1)

    def test_fails_when_gain_over_zero_misses_threshold(self) -> None:
        sample = FIXTURES_DIR / "sample_ablation.json"
        proc = run_cli("score_ablation.py", [str(sample), "--min-gain", "5.0", "--format", "json"])
        self.assertEqual(proc.returncode, 1)
        report = json.loads(proc.stdout)
        self.assertFalse(report["passed"])

    def test_fails_when_compiled_regresses_against_original(self) -> None:
        payload = json.loads((FIXTURES_DIR / "sample_ablation.json").read_text(encoding="utf-8"))
        for task in payload["tasks"]:
            for rep in task["replicates"]["compiled"]:
                rep["score"] = 6.0  # drops 2.0 below original median (8.0)

        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as handle:
            json.dump(payload, handle)
            tmp_path = Path(handle.name)

        try:
            proc = run_cli("score_ablation.py", [str(tmp_path), "--format", "json"])
            self.assertEqual(proc.returncode, 1)
            report = json.loads(proc.stdout)
            self.assertFalse(report["passed"])
            reg_check = [c for c in report["prune_checks"] if c["rule"] == "no_regression_vs_original"][0]
            self.assertFalse(reg_check["passed"])
        finally:
            tmp_path.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
