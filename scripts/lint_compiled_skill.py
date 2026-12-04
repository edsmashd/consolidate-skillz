#!/usr/bin/env python3
"""Deterministic linter for compiled skills and modular Meta-OS packages.

Checks hub and module YAML frontmatter, description length budgets, hub/module
line budgets, local relative link integrity (avoiding ghost modules or dead
links), positive and negative module boundary declarations, merge meta-residue
in operational SKILL.md files, concrete user path leaks, and optional em-dash
bans.
"""

import argparse
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple
from urllib.parse import unquote

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from inventory_skills import (  # noqa: E402
    SKIP_DIRS,
    find_path_leaks,
    mask_code_segments,
    parse_frontmatter,
    read_text_utf8,
)


LINT_SKIP_DIRS: Set[str] = SKIP_DIRS | {"tests", ".github"}

LINK_RE = re.compile(r'!?\[[^\]]*\]\(([^)]+)\)')

MERGE_RESIDUE_RE = re.compile(
    r'\b(?:'
    r'merged from|'
    r'consolidated from|'
    r'combined from|'
    r'upstream skills?|'
    r'previous version of this skill|'
    r'replaces the old|'
    r'from the original skills?'
    r')\b',
    re.IGNORECASE,
)

POSITIVE_BOUNDARY_RE = re.compile(
    r'(?:^|\n)\s*(?:#{1,4}\s*|\*\*)?(?:when\s+to\s+(?:invoke|use)|use\s+when)\b',
    re.IGNORECASE,
)

NEGATIVE_BOUNDARY_RE = re.compile(
    r'(?:^|\n)\s*(?:#{1,4}\s*|\*\*)?(?:when\s+not\s+to\s+(?:invoke|use)|do\s+not\s+(?:invoke|use)|skip\s+when)\b',
    re.IGNORECASE,
)


@dataclass
class LintIssue:
    """Single lint violation or warning."""

    severity: str
    code: str
    path: str
    message: str


def _is_external_target(raw_target: str) -> bool:
    lower = raw_target.lower()
    return (
        lower.startswith(("http://", "https://", "mailto:", "tel:", "data:", "file://"))
        or lower.startswith("#")
    )


def _check_markdown_links(
    md_path: Path,
    root: Path,
    text: str,
    issues: List[LintIssue],
    referenced_paths: Set[Path],
) -> None:
    """Verify every relative markdown link target exists on disk."""
    rel_display = md_path.relative_to(root).as_posix()
    masked = mask_code_segments(text)
    for lineno, line in enumerate(masked.splitlines(), start=1):
        for match in LINK_RE.finditer(line):
            raw_target = match.group(1).strip()
            if not raw_target:
                continue
            # Handle optional markdown link title: path "title"
            if raw_target.startswith("<") and ">" in raw_target:
                target = raw_target[1:raw_target.index(">")]
            else:
                target = raw_target.split()[0]

            if _is_external_target(target):
                continue

            clean_target = unquote(target.split("#", 1)[0].split("?", 1)[0])
            if not clean_target:
                continue

            resolved = (md_path.parent / clean_target).resolve()
            if not resolved.exists():
                issues.append(
                    LintIssue(
                        severity="ERROR",
                        code="BROKEN_LINK",
                        path=rel_display,
                        message=f"Line {lineno}: Relative link target does not exist: '{clean_target}'",
                    )
                )
            else:
                referenced_paths.add(resolved)


def _check_skill_file(
    skill_path: Path,
    root: Path,
    is_hub: bool,
    max_desc_chars: int,
    max_hub_lines: int,
    max_module_lines: int,
    seen_names: Dict[str, str],
    issues: List[LintIssue],
) -> None:
    """Validate YAML frontmatter, budgets, boundaries, and voice on a SKILL.md."""
    text = read_text_utf8(skill_path)
    rel = skill_path.relative_to(root).as_posix()
    total_lines = len(text.splitlines())

    fm = parse_frontmatter(text)
    if not fm.has_frontmatter:
        issues.append(
            LintIssue(
                severity="ERROR",
                code="MISSING_FRONTMATTER",
                path=rel,
                message="SKILL.md is missing YAML frontmatter",
            )
        )
        return

    for err in fm.errors:
        issues.append(LintIssue(severity="ERROR", code="BROKEN_YAML", path=rel, message=err))

    name = str(fm.data.get("name", "") or "").strip()
    desc = str(fm.data.get("description", "") or "").strip()

    if not name:
        issues.append(LintIssue(severity="ERROR", code="MISSING_FIELD", path=rel, message="Missing frontmatter 'name'"))
    else:
        if name in seen_names:
            issues.append(
                LintIssue(
                    severity="ERROR",
                    code="DUPLICATE_NAME",
                    path=rel,
                    message=f"Duplicate skill name '{name}' (already declared in {seen_names[name]})",
                )
            )
        else:
            seen_names[name] = rel

    if not desc:
        issues.append(LintIssue(severity="ERROR", code="MISSING_FIELD", path=rel, message="Missing frontmatter 'description'"))
    elif len(desc) > max_desc_chars:
        issues.append(
            LintIssue(
                severity="ERROR",
                code="OVERSIZED_DESCRIPTION",
                path=rel,
                message=f"Description length {len(desc)} exceeds {max_desc_chars} chars",
            )
        )

    if is_hub and total_lines > max_hub_lines:
        issues.append(
            LintIssue(
                severity="ERROR",
                code="HUB_OVER_BUDGET",
                path=rel,
                message=f"Hub SKILL.md is {total_lines} lines (budget <= {max_hub_lines})",
            )
        )
    elif not is_hub and total_lines > max_module_lines:
        issues.append(
            LintIssue(
                severity="WARNING",
                code="MODULE_OVER_BUDGET",
                path=rel,
                message=f"Module SKILL.md is {total_lines} lines (target <= {max_module_lines})",
            )
        )

    if not is_hub:
        body_masked = mask_code_segments(fm.body)
        if not POSITIVE_BOUNDARY_RE.search(body_masked):
            issues.append(
                LintIssue(
                    severity="ERROR",
                    code="MISSING_MODULE_BOUNDARY",
                    path=rel,
                    message="Module SKILL.md must declare 'When to invoke' or 'When to use'",
                )
            )
        if not NEGATIVE_BOUNDARY_RE.search(body_masked):
            issues.append(
                LintIssue(
                    severity="ERROR",
                    code="MISSING_MODULE_BOUNDARY",
                    path=rel,
                    message="Module SKILL.md must declare 'When NOT to invoke' or 'When NOT to use'",
                )
            )

    masked_full = mask_code_segments(text)
    for lineno, line in enumerate(masked_full.splitlines(), start=1):
        residue = MERGE_RESIDUE_RE.search(line)
        if residue:
            issues.append(
                LintIssue(
                    severity="ERROR",
                    code="MERGE_RESIDUE",
                    path=rel,
                    message=f"Line {lineno}: Merge meta-residue '{residue.group(0)}' belongs in provenance.md, not SKILL.md",
                )
            )


def lint_compiled_skill(
    target_dir: Path,
    max_desc_chars: int = 280,
    max_hub_lines: int = 200,
    max_module_lines: int = 180,
    no_em_dash: bool = False,
) -> Dict[str, Any]:
    """Audit a compiled skill package and return structured lint results."""
    root = target_dir.resolve()
    issues: List[LintIssue] = []
    hub_path = root / "SKILL.md"

    if not hub_path.is_file():
        issues.append(
            LintIssue(
                severity="ERROR",
                code="MISSING_HUB",
                path="SKILL.md",
                message="Compiled skill directory must contain root SKILL.md",
            )
        )
        return _build_report(root, 0, 0, issues)

    seen_names: Dict[str, str] = {}
    referenced_paths: Set[Path] = set()
    module_skills: List[Path] = []
    reference_docs: List[Path] = []
    markdown_files: List[Path] = []
    scanned_text_files: List[Path] = []

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in LINT_SKIP_DIRS)
        for fname in sorted(filenames):
            fpath = Path(dirpath) / fname
            rel_parts = [p.lower() for p in fpath.relative_to(root).parts]
            suffix = fpath.suffix.lower()
            if suffix == ".md":
                markdown_files.append(fpath)
                scanned_text_files.append(fpath)
                if fname == "SKILL.md" and rel_parts[0] == "modules":
                    module_skills.append(fpath)
                elif rel_parts[0] in ("references", "reference"):
                    reference_docs.append(fpath)
            elif suffix in (".py", ".sh", ".ps1", ".js", ".ts", ".json", ".yaml", ".yml"):
                scanned_text_files.append(fpath)

    _check_skill_file(
        hub_path,
        root,
        is_hub=True,
        max_desc_chars=max_desc_chars,
        max_hub_lines=max_hub_lines,
        max_module_lines=max_module_lines,
        seen_names=seen_names,
        issues=issues,
    )

    for mpath in module_skills:
        _check_skill_file(
            mpath,
            root,
            is_hub=False,
            max_desc_chars=max_desc_chars,
            max_hub_lines=max_hub_lines,
            max_module_lines=max_module_lines,
            seen_names=seen_names,
            issues=issues,
        )

    for md_path in markdown_files:
        text = read_text_utf8(md_path)
        _check_markdown_links(md_path, root, text, issues, referenced_paths)
        if no_em_dash:
            rel = md_path.relative_to(root).as_posix()
            for lineno, line in enumerate(text.splitlines(), start=1):
                if "\u2014" in line:
                    issues.append(
                        LintIssue(
                            severity="ERROR",
                            code="EM_DASH_FORBIDDEN",
                            path=rel,
                            message=f"Line {lineno}: Em dash (U+2014) found with --no-em-dash enabled",
                        )
                    )

    for tpath in scanned_text_files:
        text = read_text_utf8(tpath)
        rel = tpath.relative_to(root).as_posix()
        for leak in find_path_leaks(text, rel):
            issues.append(
                LintIssue(
                    severity="ERROR",
                    code=leak.code,
                    path=leak.path,
                    message=leak.message,
                )
            )

    # Check orphaned modules or reference files not linked anywhere
    for candidate in module_skills + reference_docs:
        resolved = candidate.resolve()
        if resolved not in referenced_paths:
            rel = candidate.relative_to(root).as_posix()
            issues.append(
                LintIssue(
                    severity="WARNING",
                    code="ORPHAN_FILE",
                    path=rel,
                    message="File is not linked from SKILL.md or any reference document",
                )
            )

    return _build_report(root, len(module_skills), len(reference_docs), issues)


def _build_report(
    root: Path,
    module_count: int,
    reference_count: int,
    issues: List[LintIssue],
) -> Dict[str, Any]:
    errors = sum(1 for i in issues if i.severity == "ERROR")
    warnings = sum(1 for i in issues if i.severity == "WARNING")
    return {
        "root": root.as_posix(),
        "passed": errors == 0,
        "summary": {
            "module_count": module_count,
            "reference_count": reference_count,
            "error_count": errors,
            "warning_count": warnings,
        },
        "issues": [asdict(i) for i in issues],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    """Format lint report as Markdown."""
    s = report["summary"]
    status = "PASS" if report["passed"] else "FAIL"
    lines = [
        f"# Compiled Skill Lint: {status}",
        "",
        f"- **Target:** `{report['root']}`",
        f"- **Modules:** {s['module_count']} | **References:** {s['reference_count']}",
        f"- **Errors:** {s['error_count']} | **Warnings:** {s['warning_count']}",
    ]
    if report["issues"]:
        lines.extend([
            "",
            "| Severity | Code | Path | Detail |",
            "|---|---|---|---|",
        ])
        for issue in report["issues"]:
            detail = issue["message"].replace("|", "\\|")
            lines.append(f"| {issue['severity']} | `{issue['code']}` | `{issue['path']}` | {detail} |")
    else:
        lines.extend(["", "All structural, link, budget, boundary, and hygiene checks passed."])
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Lint a compiled skill directory.")
    parser.add_argument("path", nargs="?", default=".", help="Path to compiled skill root directory")
    parser.add_argument("--strict", action="store_true", help="Exit 1 when any error-level lint issue exists")
    parser.add_argument("--fail-on-warnings", action="store_true", help="Also fail on warnings when --strict is set")
    parser.add_argument("--max-desc-chars", type=int, default=280, help="Max allowed description characters")
    parser.add_argument("--max-hub-lines", type=int, default=200, help="Max allowed lines for root SKILL.md")
    parser.add_argument("--max-module-lines", type=int, default=180, help="Target max lines for module SKILL.md")
    parser.add_argument("--no-em-dash", action="store_true", help="Error on U+2014 em dashes in Markdown files")
    parser.add_argument("--format", choices=("md", "json"), default="md", help="Output format")
    args = parser.parse_args(argv)

    target = Path(args.path)
    if not target.is_dir():
        print(f"Error: directory does not exist: {target}", file=sys.stderr)
        return 2

    report = lint_compiled_skill(
        target_dir=target,
        max_desc_chars=args.max_desc_chars,
        max_hub_lines=args.max_hub_lines,
        max_module_lines=args.max_module_lines,
        no_em_dash=args.no_em_dash,
    )

    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print(render_markdown(report))

    if args.strict:
        if report["summary"]["error_count"] > 0:
            return 1
        if args.fail_on_warnings and report["summary"]["warning_count"] > 0:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
