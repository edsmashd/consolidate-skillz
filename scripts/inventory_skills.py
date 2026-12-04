#!/usr/bin/env python3
"""Inventory agent skills, context files, references, and scripts.

Discovers SKILL.md, AGENTS.md, CLAUDE.md, .cursorrules, .windsurfrules,
GEMINI.md, .mdc rules, reference docs, and helper scripts. Parses YAML
frontmatter without external dependencies, computes size/token budgets, and
detects broken YAML, oversized descriptions/bodies, duplicate names, trigger
collisions, hardcoded user path leaks, passive opt-in wording, and numeric
threshold drift across markdown and scripts.
"""

import argparse
import hashlib
import json
import math
import os
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple


SKIP_DIRS: Set[str] = {
    ".git",
    ".hg",
    ".svn",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    ".mypy_cache",
    ".pytest_cache",
    "dist",
    "build",
}

CONTEXT_FILENAMES: Set[str] = {
    "AGENTS.md",
    "CLAUDE.md",
    "GEMINI.md",
    ".cursorrules",
    ".windsurfrules",
}

SCRIPT_EXTENSIONS: Set[str] = {
    ".py",
    ".sh",
    ".ps1",
    ".js",
    ".ts",
    ".mjs",
    ".cjs",
}

STOPWORDS: Set[str] = {
    "about", "after", "agent", "agents", "all", "also", "and", "any", "are",
    "ask", "asks", "based", "best", "build", "can", "check", "code", "create",
    "doc", "docs", "each", "file", "files", "for", "from", "help", "helps",
    "into", "just", "like", "make", "may", "more", "most", "need", "needs",
    "new", "not", "only", "other", "our", "out", "over", "run", "runs",
    "should", "skill", "skills", "such", "task", "tasks", "than", "that",
    "the", "their", "them", "then", "there", "these", "this", "those",
    "through", "tool", "tools", "use", "used", "user", "users", "using",
    "when", "where", "which", "while", "with", "work", "works", "you", "your",
}

USER_PATH_PATTERNS: List[Tuple[str, re.Pattern]] = [
    (
        "windows_user_path",
        re.compile(r'(?<![A-Za-z0-9_])[A-Za-z]:(?:\\|/)Users(?:\\|/)([^\\/\s"\'<>`$%]+)'),
    ),
    (
        "macos_user_path",
        re.compile(r'(?:^|(?<=[\s"\'(=:`]))/Users/([^/\s"\'<>`$%]+)(?:/|\b)'),
    ),
    (
        "linux_home_path",
        re.compile(r'(?:^|(?<=[\s"\'(=:`]))/home/([^/\s"\'<>`$%]+)(?:/|\b)'),
    ),
]

PASSIVE_OPT_IN_RE = re.compile(
    r'\b(?:'
    r'if the user wants|'
    r'optionally\s+(?:run|use|check|invoke|read|verify|test)|'
    r'consider\s+(?:running|checking|using|invoking|adding|reading)|'
    r'if desired|'
    r'when convenient|'
    r'you may want to|'
    r'feel free to'
    r')\b',
    re.IGNORECASE,
)

UNIT_THRESHOLD_RE = re.compile(
    r'(?<![A-Za-z0-9_])(-?\d+(?:\.\d+)?)\s*(dBTP|LUFS|LRA|px/s|fps|kbps|kHz|Hz)\b',
    re.IGNORECASE,
)

SCRIPT_CONST_RE = re.compile(
    r'^\s*(?:export\s+|const\s+|let\s+|var\s+)?'
    r'([A-Z][A-Z0-9_]{3,}|max_[a-z0-9_]+|min_[a-z0-9_]+)\s*=\s*(-?\d+(?:\.\d+)?)\b'
)

QUALIFIED_LIMIT_PATTERNS: List[Tuple[str, re.Pattern]] = [
    (
        "description_max_chars",
        re.compile(r'\bdescription\s*(?:<=|<|max(?:imum)?|limit|under)\s*(\d+)\s*chars?\b', re.IGNORECASE),
    ),
    (
        "hub_max_lines",
        re.compile(r'\bhub(?:\s+SKILL\.md)?(?:\s+body)?\s*(?:<=|<|max(?:imum)?|limit|under)\s*(\d+)\s*lines?\b', re.IGNORECASE),
    ),
    (
        "module_max_lines",
        re.compile(r'\bmodule(?:\s+SKILL\.md)?\s*(?:<=|<|max(?:imum)?|limit|under)\s*(\d+)\s*lines?\b', re.IGNORECASE),
    ),
]


@dataclass
class FrontmatterResult:
    """Parsed YAML frontmatter plus structural syntax errors."""

    has_frontmatter: bool
    data: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    body: str = ""
    body_start_line: int = 1


@dataclass
class SkillRecord:
    """Measured inventory metadata for one skill or context entrypoint."""

    path: str
    kind: str
    name: str
    description: str
    desc_chars: int
    body_lines: int
    total_lines: int
    bytes: int
    words: int
    approx_tokens: int
    always_on_tokens: int
    yaml_errors: List[str] = field(default_factory=list)
    keywords: List[str] = field(default_factory=list)


@dataclass
class SupportingFileRecord:
    """Size metrics for a reference document or helper script."""

    path: str
    bytes: int
    lines: int
    words: int
    approx_tokens: int


@dataclass
class Finding:
    """A concrete issue or risk discovered during skill inventory."""

    severity: str
    code: str
    path: str
    message: str
    other_path: Optional[str] = None


def approx_tokens(text: str) -> int:
    """Estimate LLM token count using 4 characters per token."""
    if not text:
        return 0
    return max(1, math.ceil(len(text) / 4))


def read_text_utf8(path: Path) -> str:
    """Read UTF-8 text safely, replacing undecodable bytes and stripping BOM."""
    raw = path.read_text(encoding="utf-8", errors="replace")
    return raw.lstrip("\ufeff")


def mask_code_segments(text: str) -> str:
    """Mask fenced code blocks and inline code spans while preserving line numbers."""
    lines = text.splitlines(keepends=True)
    masked: List[str] = []
    fence_char: Optional[str] = None
    fence_len = 0

    for line in lines:
        stripped = line.lstrip()
        fence_match = re.match(r'^(`{3,}|~{3,})', stripped)
        if fence_char is None:
            if fence_match:
                marker = fence_match.group(1)
                fence_char = marker[0]
                fence_len = len(marker)
                masked.append("\n" if line.endswith("\n") else "")
                continue
            cleaned = re.sub(r'`[^`\n]*`', lambda m: " " * len(m.group(0)), line)
            masked.append(cleaned)
        else:
            if fence_match and fence_match.group(1)[0] == fence_char and len(fence_match.group(1)) >= fence_len:
                if stripped[len(fence_match.group(1)):].strip() == "":
                    fence_char = None
                    fence_len = 0
            masked.append("\n" if line.endswith("\n") else "")

    return "".join(masked)


def _strip_yaml_quotes(value: str) -> Tuple[str, Optional[str]]:
    """Strip matching single/double YAML quotes or report unclosed quotes."""
    if not value:
        return "", None
    if value[0] in ('"', "'"):
        quote = value[0]
        if len(value) >= 2 and value[-1] == quote:
            inner = value[1:-1]
            if quote == '"':
                inner = inner.replace('\\"', '"').replace("\\n", "\n")
            else:
                inner = inner.replace("''", "'")
            return inner, None
        return value, f"Unclosed {quote} quote in scalar value"
    return value, None


def _strip_inline_comment(value: str) -> str:
    """Remove unquoted trailing YAML comments."""
    in_single = False
    in_double = False
    for idx, ch in enumerate(value):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single and (idx == 0 or value[idx - 1] != "\\"):
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            if idx == 0 or value[idx - 1].isspace():
                return value[:idx].rstrip()
    return value.rstrip()


def _parse_inline_list(value: str) -> List[str]:
    """Parse a simple inline YAML array such as [a, b, c]."""
    inner = value[1:-1].strip()
    if not inner:
        return []
    items: List[str] = []
    for part in inner.split(","):
        cleaned, _ = _strip_yaml_quotes(part.strip())
        if cleaned:
            items.append(cleaned)
    return items


def _finalize_block_scalar(lines: List[str], style: str) -> str:
    """Join folded (>) or literal (|) YAML block scalar lines."""
    if not lines:
        return ""
    non_empty = [ln for ln in lines if ln.strip()]
    min_indent = min((len(ln) - len(ln.lstrip(" "))) for ln in non_empty) if non_empty else 0
    stripped = [ln[min_indent:] if len(ln) >= min_indent else "" for ln in lines]
    if style.startswith("|"):
        joined = "\n".join(stripped)
    else:
        paragraphs: List[str] = []
        current: List[str] = []
        for ln in stripped:
            if ln.strip() == "":
                if current:
                    paragraphs.append(" ".join(current))
                    current = []
                paragraphs.append("")
            else:
                current.append(ln.strip())
        if current:
            paragraphs.append(" ".join(current))
        joined = "\n".join(paragraphs)
    if style.endswith("-"):
        return joined.rstrip("\n")
    return joined.rstrip("\n")


def parse_frontmatter(text: str) -> FrontmatterResult:
    """Parse YAML frontmatter using stdlib only and detect common syntax errors."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return FrontmatterResult(has_frontmatter=False, body=text, body_start_line=1)

    end_idx: Optional[int] = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() in ("---", "..."):
            end_idx = idx
            break

    if end_idx is None:
        return FrontmatterResult(
            has_frontmatter=True,
            errors=["Missing closing '---' delimiter for YAML frontmatter"],
            body="",
            body_start_line=len(lines) + 1,
        )

    fm_lines = lines[1:end_idx]
    body = "\n".join(lines[end_idx + 1:])
    data: Dict[str, Any] = {}
    errors: List[str] = []

    i = 0
    current_map_key: Optional[str] = None
    while i < len(fm_lines):
        raw = fm_lines[i]
        line_no = i + 2
        if not raw.strip() or raw.lstrip().startswith("#"):
            i += 1
            continue
        if raw.startswith("\t") or re.match(r'^ +\t', raw):
            errors.append(f"Line {line_no}: Tab character in YAML indentation")
            i += 1
            continue

        indent = len(raw) - len(raw.lstrip(" "))
        content = raw.strip()

        if indent > 0:
            if current_map_key is None:
                errors.append(f"Line {line_no}: Unexpected indentation without parent key")
                i += 1
                continue
            if content.startswith("- "):
                item_raw = _strip_inline_comment(content[2:].strip())
                item_val, quote_err = _strip_yaml_quotes(item_raw)
                if quote_err:
                    errors.append(f"Line {line_no}: {quote_err}")
                if not isinstance(data.get(current_map_key), list):
                    data[current_map_key] = []
                data[current_map_key].append(item_val)
                i += 1
                continue
            nested_match = re.match(r'^([A-Za-z0-9_.-]+)\s*:\s*(.*)$', content)
            if not nested_match:
                errors.append(f"Line {line_no}: Invalid nested YAML entry '{content}'")
                i += 1
                continue
            n_key, n_raw = nested_match.group(1), _strip_inline_comment(nested_match.group(2).strip())
            if not isinstance(data.get(current_map_key), dict):
                data[current_map_key] = {}
            n_val, quote_err = _strip_yaml_quotes(n_raw)
            if quote_err:
                errors.append(f"Line {line_no}: {quote_err}")
            elif n_raw and not n_raw.startswith(('"', "'")) and re.search(r':(?:\s|$)', n_raw):
                errors.append(f"Line {line_no}: Unquoted colon in YAML value for '{n_key}'")
            data[current_map_key][n_key] = n_val
            i += 1
            continue

        current_map_key = None
        top_match = re.match(r'^([A-Za-z0-9_.-]+)\s*:\s*(.*)$', content)
        if not top_match:
            errors.append(f"Line {line_no}: Expected 'key: value' mapping, got '{content}'")
            i += 1
            continue

        key = top_match.group(1)
        val_raw = _strip_inline_comment(top_match.group(2).strip())
        if key in data:
            errors.append(f"Line {line_no}: Duplicate top-level key '{key}'")

        if val_raw in (">", ">-", "|", "|-"):
            style = val_raw
            block_lines: List[str] = []
            i += 1
            while i < len(fm_lines):
                nxt = fm_lines[i]
                if nxt.strip() == "":
                    block_lines.append("")
                    i += 1
                    continue
                if len(nxt) - len(nxt.lstrip(" ")) == 0:
                    break
                block_lines.append(nxt)
                i += 1
            data[key] = _finalize_block_scalar(block_lines, style)
            continue

        if val_raw == "":
            data[key] = {}
            current_map_key = key
            i += 1
            continue

        if val_raw.startswith("[") and val_raw.endswith("]"):
            data[key] = _parse_inline_list(val_raw)
            i += 1
            continue

        parsed_val, quote_err = _strip_yaml_quotes(val_raw)
        if quote_err:
            errors.append(f"Line {line_no}: {quote_err}")
        elif not val_raw.startswith(('"', "'")) and re.search(r':(?:\s|$)', val_raw):
            errors.append(f"Line {line_no}: Unquoted colon in YAML value for '{key}'")
        data[key] = parsed_val
        i += 1

    return FrontmatterResult(
        has_frontmatter=True,
        data=data,
        errors=errors,
        body=body,
        body_start_line=end_idx + 2,
    )


def extract_keywords(name: str, description: str) -> List[str]:
    """Extract normalized trigger keywords from a skill name and description."""
    tokens = re.findall(r'[a-z0-9]{3,}', f"{name} {description}".lower())
    return sorted({tok for tok in tokens if tok not in STOPWORDS and not tok.isdigit()})


def find_path_leaks(text: str, rel_path: str) -> List[Finding]:
    """Detect concrete user home paths that hurt portability or leak local details."""
    findings: List[Finding] = []
    seen: Set[Tuple[int, str]] = set()
    for lineno, line in enumerate(text.splitlines(), start=1):
        for leak_kind, pattern in USER_PATH_PATTERNS:
            for match in pattern.finditer(line):
                snippet = match.group(0)
                key = (lineno, snippet)
                if key in seen:
                    continue
                seen.add(key)
                findings.append(
                    Finding(
                        severity="ERROR",
                        code="PATH_LEAK",
                        path=rel_path,
                        message=f"Line {lineno}: Hardcoded {leak_kind} '{snippet}'",
                    )
                )
    return findings


def find_passive_opt_ins(text: str, rel_path: str) -> List[Finding]:
    """Detect passive opt-in wording in active instructions."""
    masked = mask_code_segments(text)
    findings: List[Finding] = []
    for lineno, line in enumerate(masked.splitlines(), start=1):
        match = PASSIVE_OPT_IN_RE.search(line)
        if match:
            findings.append(
                Finding(
                    severity="WARNING",
                    code="PASSIVE_OPT_IN",
                    path=rel_path,
                    message=f"Line {lineno}: Passive opt-in phrase '{match.group(0)}' lets agents skip rules",
                )
            )
    return findings


def collect_thresholds(text: str, rel_path: str, is_script: bool, buckets: Dict[str, List[Tuple[str, str, int]]]) -> None:
    """Collect numeric thresholds with units or constant names for cross-file drift checks."""
    for lineno, line in enumerate(text.splitlines(), start=1):
        for match in UNIT_THRESHOLD_RE.finditer(line):
            value_str = str(float(match.group(1)))
            unit = match.group(2).lower()
            buckets.setdefault(f"unit:{unit}", []).append((value_str, rel_path, lineno))

        if is_script:
            const_match = SCRIPT_CONST_RE.match(line)
            if const_match:
                name = const_match.group(1).lower()
                value_str = str(float(const_match.group(2)))
                buckets.setdefault(f"const:{name}", []).append((value_str, rel_path, lineno))
        else:
            for metric_name, pat in QUALIFIED_LIMIT_PATTERNS:
                for qmatch in pat.finditer(line):
                    value_str = str(float(qmatch.group(1)))
                    buckets.setdefault(f"limit:{metric_name}", []).append((value_str, rel_path, lineno))


def discover_files(targets: List[Path]) -> Tuple[List[Path], List[Path], List[Path]]:
    """Walk target paths and classify skill/context files, references, and scripts."""
    skill_files: List[Path] = []
    reference_files: List[Path] = []
    script_files: List[Path] = []
    seen: Set[Path] = set()

    for target in targets:
        resolved = target.resolve()
        if resolved.is_file():
            candidates = [resolved]
        else:
            candidates = []
            for dirpath, dirnames, filenames in os.walk(resolved):
                dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
                for fname in sorted(filenames):
                    candidates.append(Path(dirpath) / fname)

        for fpath in candidates:
            if fpath in seen:
                continue
            seen.add(fpath)
            name = fpath.name
            parts_lower = {p.lower() for p in fpath.parts}

            if name == "SKILL.md" or name in CONTEXT_FILENAMES or (fpath.suffix == ".mdc" and ".cursor" in parts_lower):
                skill_files.append(fpath)
            elif fpath.suffix.lower() in SCRIPT_EXTENSIONS and ("scripts" in parts_lower or "tools" in parts_lower):
                script_files.append(fpath)
            elif fpath.suffix.lower() == ".md" and (
                "references" in parts_lower or "reference" in parts_lower or "rules" in parts_lower
            ):
                reference_files.append(fpath)

    return sorted(skill_files), sorted(reference_files), sorted(script_files)


def rel_display(path: Path, roots: List[Path]) -> str:
    """Return a clean relative display path against the nearest target root."""
    for root in roots:
        base = root.resolve() if root.resolve().is_dir() else root.resolve().parent
        try:
            return path.relative_to(base).as_posix()
        except ValueError:
            continue
    return path.as_posix()


def analyze_corpus(
    targets: List[Path],
    max_desc_chars: int = 280,
    max_skill_lines: int = 220,
    collision_threshold: float = 0.30,
    repo_audit: bool = False,
) -> Dict[str, Any]:
    """Run full corpus inventory and return structured diagnostics."""
    skill_paths, ref_paths, script_paths = discover_files(targets)
    skills: List[SkillRecord] = []
    references: List[SupportingFileRecord] = []
    scripts: List[SupportingFileRecord] = []
    findings: List[Finding] = []
    thresholds: Dict[str, List[Tuple[str, str, int]]] = {}

    for spath in skill_paths:
        text = read_text_utf8(spath)
        rel = rel_display(spath, targets)
        total_lines = len(text.splitlines())
        byte_count = len(text.encode("utf-8"))
        words = len(text.split())
        total_tokens = approx_tokens(text)

        if spath.name == "SKILL.md":
            fm = parse_frontmatter(text)
            if not fm.has_frontmatter:
                findings.append(
                    Finding(
                        severity="ERROR",
                        code="MISSING_FRONTMATTER",
                        path=rel,
                        message="SKILL.md is missing YAML frontmatter delimited by '---'",
                    )
                )
            for err in fm.errors:
                findings.append(
                    Finding(
                        severity="ERROR",
                        code="BROKEN_YAML",
                        path=rel,
                        message=err,
                    )
                )

            skill_name = str(fm.data.get("name", "") or "").strip()
            desc = str(fm.data.get("description", "") or "").strip()
            if fm.has_frontmatter and not skill_name:
                findings.append(
                    Finding(
                        severity="ERROR",
                        code="MISSING_FIELD",
                        path=rel,
                        message="Frontmatter missing required 'name' field",
                    )
                )
            if fm.has_frontmatter and not desc:
                findings.append(
                    Finding(
                        severity="ERROR",
                        code="MISSING_FIELD",
                        path=rel,
                        message="Frontmatter missing required 'description' field",
                    )
                )
            if len(desc) > max_desc_chars:
                findings.append(
                    Finding(
                        severity="WARNING",
                        code="OVERSIZED_DESCRIPTION",
                        path=rel,
                        message=f"Description is {len(desc)} chars (limit {max_desc_chars}); burns always-on prompt budget",
                    )
                )

            body_lines = len(fm.body.splitlines()) if fm.has_frontmatter else total_lines
            if body_lines > max_skill_lines:
                findings.append(
                    Finding(
                        severity="WARNING",
                        code="OVERSIZED_SKILL",
                        path=rel,
                        message=f"SKILL.md body is {body_lines} lines (limit {max_skill_lines})",
                    )
                )

            always_on = approx_tokens(f"{skill_name}: {desc}") if (skill_name or desc) else 0
            keywords = extract_keywords(skill_name, desc)
            kind = "module_skill" if "modules" in {p.lower() for p in spath.parts} else "skill"
            skills.append(
                SkillRecord(
                    path=rel,
                    kind=kind,
                    name=skill_name,
                    description=desc,
                    desc_chars=len(desc),
                    body_lines=body_lines,
                    total_lines=total_lines,
                    bytes=byte_count,
                    words=words,
                    approx_tokens=total_tokens,
                    always_on_tokens=always_on,
                    yaml_errors=fm.errors,
                    keywords=keywords,
                )
            )
        else:
            if total_lines > max_skill_lines:
                findings.append(
                    Finding(
                        severity="WARNING",
                        code="OVERSIZED_CONTEXT_FILE",
                        path=rel,
                        message=f"Always-loaded context file is {total_lines} lines (limit {max_skill_lines})",
                    )
                )
            skills.append(
                SkillRecord(
                    path=rel,
                    kind="always_on_context",
                    name=spath.name,
                    description="",
                    desc_chars=0,
                    body_lines=total_lines,
                    total_lines=total_lines,
                    bytes=byte_count,
                    words=words,
                    approx_tokens=total_tokens,
                    always_on_tokens=total_tokens,
                    yaml_errors=[],
                    keywords=[],
                )
            )

        findings.extend(find_path_leaks(text, rel))
        findings.extend(find_passive_opt_ins(text, rel))
        collect_thresholds(text, rel, is_script=False, buckets=thresholds)

    for rpath in ref_paths:
        text = read_text_utf8(rpath)
        rel = rel_display(rpath, targets)
        references.append(
            SupportingFileRecord(
                path=rel,
                bytes=len(text.encode("utf-8")),
                lines=len(text.splitlines()),
                words=len(text.split()),
                approx_tokens=approx_tokens(text),
            )
        )
        findings.extend(find_path_leaks(text, rel))
        findings.extend(find_passive_opt_ins(text, rel))
        collect_thresholds(text, rel, is_script=False, buckets=thresholds)

    for scpath in script_paths:
        text = read_text_utf8(scpath)
        rel = rel_display(scpath, targets)
        scripts.append(
            SupportingFileRecord(
                path=rel,
                bytes=len(text.encode("utf-8")),
                lines=len(text.splitlines()),
                words=len(text.split()),
                approx_tokens=0,
            )
        )
        findings.extend(find_path_leaks(text, rel))
        collect_thresholds(text, rel, is_script=True, buckets=thresholds)

    # Duplicate names and pairwise trigger collisions among SKILL.md records
    named_skills = [s for s in skills if s.kind in ("skill", "module_skill") and s.name]
    by_name: Dict[str, List[SkillRecord]] = {}
    for rec in named_skills:
        by_name.setdefault(rec.name, []).append(rec)
    for dup_name, recs in by_name.items():
        if len(recs) > 1:
            paths_str = ", ".join(r.path for r in recs)
            findings.append(
                Finding(
                    severity="ERROR",
                    code="DUPLICATE_NAME",
                    path=recs[0].path,
                    other_path=recs[1].path,
                    message=f"Duplicate skill name '{dup_name}' across: {paths_str}",
                )
            )

    for i in range(len(named_skills)):
        for j in range(i + 1, len(named_skills)):
            a, b = named_skills[i], named_skills[j]
            set_a, set_b = set(a.keywords), set(b.keywords)
            if not set_a or not set_b:
                continue
            inter = sorted(set_a & set_b)
            union = set_a | set_b
            jaccard = len(inter) / len(union)
            if jaccard >= collision_threshold and len(inter) >= 3:
                findings.append(
                    Finding(
                        severity="WARNING",
                        code="TRIGGER_COLLISION",
                        path=a.path,
                        other_path=b.path,
                        message=(
                            f"Trigger Jaccard overlap {jaccard:.2f} with '{b.path}' "
                            f"(shared: {', '.join(inter[:6])})"
                        ),
                    )
                )

    # Numeric threshold drift across distinct files
    for metric_key, entries in sorted(thresholds.items()):
        distinct_vals = sorted({val for val, _, _ in entries})
        distinct_files = {p for _, p, _ in entries}
        if len(distinct_vals) > 1 and len(distinct_files) > 1:
            samples = "; ".join(f"{p}:{ln}={v}" for v, p, ln in entries[:6])
            findings.append(
                Finding(
                    severity="WARNING",
                    code="THRESHOLD_DRIFT",
                    path=entries[0][1],
                    message=f"Conflicting values for {metric_key} ({', '.join(distinct_vals)}): {samples}",
                )
            )

    repo_docs: List[SupportingFileRecord] = []
    if repo_audit:
        seen_known = {p.resolve() for p in skill_paths + ref_paths + script_paths}
        doc_hashes: Dict[str, List[str]] = {}
        for target in targets:
            root = target.resolve()
            if not root.is_dir():
                continue
            root_ci = list((root / ".github" / "workflows").glob("*.y*ml")) if (root / ".github" / "workflows").is_dir() else []
            nested_ci: List[str] = []
            for dirpath, dirnames, filenames in os.walk(root):
                dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
                dp = Path(dirpath)
                if dp.name == "workflows" and dp.parent.name == ".github" and dp.parent.parent != root:
                    for fn in filenames:
                        if fn.endswith((".yml", ".yaml")):
                            nested_ci.append(rel_display(dp / fn, targets))
                for fname in sorted(filenames):
                    fpath = dp / fname
                    if fpath.suffix.lower() != ".md" or fpath.name.lower() in ("readme.md", "license.md", "changelog.md", "credits.md"):
                        continue
                    if fpath.resolve() in seen_known:
                        continue
                    text = read_text_utf8(fpath)
                    rel = rel_display(fpath, targets)
                    repo_docs.append(
                        SupportingFileRecord(
                            path=rel,
                            bytes=len(text.encode("utf-8")),
                            lines=len(text.splitlines()),
                            words=len(text.split()),
                            approx_tokens=approx_tokens(text),
                        )
                    )
                    norm = re.sub(r"\s+", " ", text.strip())
                    if len(norm) >= 120:
                        digest = hashlib.sha256(norm.encode("utf-8")).hexdigest()[:16]
                        doc_hashes.setdefault(digest, []).append(rel)
            if not root_ci and nested_ci:
                findings.append(
                    Finding(
                        severity="ERROR",
                        code="NESTED_ONLY_CI",
                        path=rel_display(root, targets),
                        message=f"No root .github/workflows CI found, only nested workflow(s): {', '.join(nested_ci[:4])}",
                    )
                )
            elif not root_ci:
                findings.append(
                    Finding(
                        severity="WARNING",
                        code="MISSING_ROOT_CI",
                        path=rel_display(root, targets),
                        message="No root .github/workflows/*.yml CI found to enforce mechanical rules in code",
                    )
                )
        for s in skills:
            if s.kind == "always_on_context" and s.body_lines > 200:
                findings.append(
                    Finding(
                        severity="WARNING",
                        code="BLOATED_ROOT_CONTEXT",
                        path=s.path,
                        message=f"Always-on context file is {s.body_lines} lines (target <= 200); move enforceable rules into CI/lints",
                    )
                )
        for _, paths_list in sorted(doc_hashes.items()):
            if len(paths_list) > 1:
                findings.append(
                    Finding(
                        severity="WARNING",
                        code="DUPLICATE_DOC",
                        path=paths_list[0],
                        message=f"Duplicate markdown content across {len(paths_list)} files: {', '.join(paths_list[:5])}",
                    )
                )

    total_bytes = (
        sum(s.bytes for s in skills)
        + sum(r.bytes for r in references)
        + sum(sc.bytes for sc in scripts)
        + sum(d.bytes for d in repo_docs)
    )
    total_tokens = (
        sum(s.approx_tokens for s in skills)
        + sum(r.approx_tokens for r in references)
        + sum(d.approx_tokens for d in repo_docs)
    )
    always_on_tokens = sum(s.always_on_tokens for s in skills)
    error_count = sum(1 for f in findings if f.severity == "ERROR")
    warning_count = sum(1 for f in findings if f.severity == "WARNING")

    return {
        "summary": {
            "skill_count": len(skills),
            "reference_count": len(references),
            "script_count": len(scripts),
            "repo_doc_count": len(repo_docs),
            "always_on_approx_tokens": always_on_tokens,
            "total_markdown_approx_tokens": total_tokens,
            "total_bytes": total_bytes,
            "issue_count": len(findings),
            "error_count": error_count,
            "warning_count": warning_count,
        },
        "skills": [asdict(s) for s in skills],
        "references": [asdict(r) for r in references],
        "scripts": [asdict(sc) for sc in scripts],
        "repo_docs": [asdict(d) for d in repo_docs],
        "findings": [asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    """Format inventory report as clean Markdown tables."""
    s = report["summary"]
    lines = [
        "# Skill Corpus Inventory",
        "",
        f"- **Skills / context entrypoints:** {s['skill_count']}",
        f"- **Reference files:** {s['reference_count']}",
        f"- **Helper scripts:** {s['script_count']}",
        f"- **Always-on approx tokens:** {s['always_on_approx_tokens']}",
        f"- **Total markdown approx tokens:** {s['total_markdown_approx_tokens']}",
        f"- **Findings:** {s['issue_count']} ({s['error_count']} errors, {s['warning_count']} warnings)",
        "",
        "## Entrypoints",
        "",
        "| Path | Kind | Name | Desc chars | Body lines | Approx tokens | Always-on tokens |",
        "|---|---|---|---:|---:|---:|---:|",
    ]
    for item in report["skills"]:
        lines.append(
            f"| `{item['path']}` | {item['kind']} | `{item['name']}` | "
            f"{item['desc_chars']} | {item['body_lines']} | {item['approx_tokens']} | {item['always_on_tokens']} |"
        )

    if report["findings"]:
        lines.extend([
            "",
            "## Findings",
            "",
            "| Severity | Code | Path | Detail |",
            "|---|---|---|---|",
        ])
        for f in report["findings"]:
            detail = f["message"].replace("|", "\\|")
            lines.append(f"| {f['severity']} | `{f['code']}` | `{f['path']}` | {detail} |")
    else:
        lines.extend(["", "No structural issues or bloat signals detected."])

    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Inventory skills, rules, references, and scripts.")
    parser.add_argument("paths", nargs="*", default=["."], help="Target files or directories to scan")
    parser.add_argument("--format", choices=("md", "json"), default="md", help="Output format")
    parser.add_argument("--max-desc-chars", type=int, default=280, help="Max description length warning threshold")
    parser.add_argument("--max-skill-lines", type=int, default=220, help="Max skill body line warning threshold")
    parser.add_argument("--collision-threshold", type=float, default=0.30, help="Jaccard threshold for trigger collision warnings")
    parser.add_argument("--repo-audit", action="store_true", help="Also inventory non-README repo markdown docs, duplicate docs, bloated root context, and CI presence")
    parser.add_argument("--fail-on-errors", action="store_true", help="Exit 1 if any ERROR findings exist")
    args = parser.parse_args(argv)

    targets = [Path(p) for p in args.paths]
    missing = [str(t) for t in targets if not t.exists()]
    if missing:
        print(f"Error: target path does not exist: {', '.join(missing)}", file=sys.stderr)
        return 2

    report = analyze_corpus(
        targets=targets,
        max_desc_chars=args.max_desc_chars,
        max_skill_lines=args.max_skill_lines,
        collision_threshold=args.collision_threshold,
        repo_audit=args.repo_audit,
    )

    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print(render_markdown(report))

    if args.fail_on_errors and report["summary"]["error_count"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
