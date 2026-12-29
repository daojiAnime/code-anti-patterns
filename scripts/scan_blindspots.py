#!/usr/bin/env python3
"""Zero-dependency AST and pattern scanner for code anti-patterns and blindspots.

Supports git-diff scoping, JSON output, and per-file bidirectional ratchets
for Python, Rust, TypeScript, and React repositories.
"""

from __future__ import annotations

import argparse
import ast
import fnmatch
import json
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

DEFAULT_EXCLUDED_DIRS = frozenset(
    {
        ".git",
        ".hg",
        ".svn",
        "node_modules",
        "target",
        ".venv",
        "venv",
        "dist",
        "build",
        "out",
        "coverage",
        "vendor",
        "__pycache__",
        ".mypy_cache",
        ".ruff_cache",
        ".pytest_cache",
        ".next",
        ".turbo",
    }
)
SUPPORTED_EXTENSIONS = frozenset({".py", ".rs", ".ts", ".tsx", ".js", ".jsx"})
DYNAMIC_ATTR_FUNCS = frozenset({"getattr", "setattr", "hasattr"})
ERROR_LOG_METHODS = frozenset({"exception", "error", "critical", "warn", "warning"})
MOCK_TOKEN_RE = re.compile(r"\b(?:MagicMock|AsyncMock|monkeypatch|patch|vi\.mock|jest\.mock)\b")
PY_BARE_TYPE_IGNORE_RE = re.compile(r"#\s*type:\s*ignore\b(?!\s*\[)")
TS_ANY_RE = re.compile(r"(?::\s*any\b|\bas\s+any\b|<any>|\bas\s+unknown\s+as\b)")
RS_UNWRAP_RE = re.compile(r"\.unwrap\(\)")
RS_THREAD_SLEEP_RE = re.compile(r"\bthread::sleep\s*\(")
RS_CFG_TEST_RE = re.compile(r"#\[cfg\(\s*test\s*\)\]")
DEFAULT_MOCK_THRESHOLD = 30
DEFAULT_TEST_FILE_MAX_LINES = 1500
DEFAULT_TEST_FUNC_MAX_LINES = 200
DEFAULT_SLEEP_THRESHOLD_SECONDS = 0.2
BASELINE_VERSION = 1

@dataclass(frozen=True)
class ScanConfig:
    enabled_rules: set[str] | None = None
    max_test_file_lines: int = DEFAULT_TEST_FILE_MAX_LINES
    max_test_func_lines: int = DEFAULT_TEST_FUNC_MAX_LINES
    mock_threshold: int = DEFAULT_MOCK_THRESHOLD
    sleep_threshold: float = DEFAULT_SLEEP_THRESHOLD_SECONDS

@dataclass(frozen=True)
class Finding:
    rule: str
    path: str
    line: int
    message: str

def _write_line(message: str, *, err: bool = False) -> None:
    stream = sys.stderr if err else sys.stdout
    stream.write(f"{message}\n")

def _is_excluded_path(rel_posix: str, exclude_globs: tuple[str, ...]) -> bool:
    parts = Path(rel_posix).parts
    if any(part in DEFAULT_EXCLUDED_DIRS for part in parts):
        return True
    return any(fnmatch.fnmatch(rel_posix, pat) for pat in exclude_globs)

def _is_test_path(rel_posix: str) -> bool:
    path = Path(rel_posix)
    name = path.name
    if "tests" in path.parts or "test" in path.parts or "__tests__" in path.parts:
        return True
    if name.startswith("test_") and name.endswith(".py"):
        return True
    if name.endswith(("_test.py", "_test.rs", ".test.ts", ".test.tsx", ".spec.ts", ".spec.tsx")):
        return True
    return name.endswith((".test.js", ".test.jsx", ".spec.js", ".spec.jsx"))

def _resolve_root(raw_paths: list[str]) -> tuple[Path, list[Path]]:
    targets = [Path(p).resolve() for p in (raw_paths or ["."])]
    if len(targets) == 1 and targets[0].is_dir():
        return targets[0], targets
    base = targets[0] if targets[0].is_dir() else targets[0].parent
    return base, targets

def _git_diff_files(root: Path, base_ref: str) -> list[Path]:
    git_bin = shutil.which("git") or "git"
    diff_proc = subprocess.run(
        [git_bin, "-C", str(root), "diff", "--name-only", "--diff-filter=ACMRTUXB", base_ref],
        check=True,
        capture_output=True,
        text=True,
    )
    untracked_proc = subprocess.run(
        [git_bin, "-C", str(root), "ls-files", "--others", "--exclude-standard"],
        check=True,
        capture_output=True,
        text=True,
    )
    top_proc = subprocess.run(
        [git_bin, "-C", str(root), "rev-parse", "--show-toplevel"],
        check=True,
        capture_output=True,
        text=True,
    )
    repo_root = Path(top_proc.stdout.strip()).resolve()
    names = {line.strip() for line in diff_proc.stdout.splitlines() if line.strip()}
    names.update(line.strip() for line in untracked_proc.stdout.splitlines() if line.strip())
    resolved: list[Path] = []
    for name in sorted(names):
        candidate = (repo_root / name).resolve()
        if candidate.is_file() and candidate.suffix in SUPPORTED_EXTENSIONS:
            resolved.append(candidate)
    return resolved

def _collect_files(targets: list[Path], root: Path, exclude_globs: tuple[str, ...]) -> list[Path]:
    seen: dict[str, Path] = {}
    for target in targets:
        if target.is_file():
            rel = _rel_posix(target, root)
            if target.suffix in SUPPORTED_EXTENSIONS and not _is_excluded_path(rel, exclude_globs):
                seen[rel] = target
            continue
        if not target.is_dir():
            continue
        for candidate in sorted(target.rglob("*")):
            if not candidate.is_file() or candidate.suffix not in SUPPORTED_EXTENSIONS:
                continue
            rel = _rel_posix(candidate, root)
            if not _is_excluded_path(rel, exclude_globs):
                seen[rel] = candidate
    return [seen[k] for k in sorted(seen)]

def _rel_posix(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()

def _is_error_log_call(node: ast.Call) -> bool:
    func = node.func
    if not isinstance(func, ast.Attribute) or func.attr not in ERROR_LOG_METHODS:
        return False
    if isinstance(func.value, ast.Name):
        return func.value.id in {"logger", "log", "logging", "LOGGER", "_logger"}
    return isinstance(func.value, ast.Attribute) and func.value.attr in {"logger", "log", "_logger"}

def _is_non_none_return(stmt: ast.stmt) -> bool:
    if not isinstance(stmt, ast.Return) or stmt.value is None:
        return False
    return not (isinstance(stmt.value, ast.Constant) and stmt.value.value is None)

def _handler_has_escape(handler: ast.ExceptHandler) -> bool:
    for node in ast.walk(handler):
        if isinstance(node, ast.Raise):
            return True
        if isinstance(node, ast.Call) and _is_error_log_call(node):
            return True
        if isinstance(node, ast.stmt) and _is_non_none_return(node):
            return True
    return False

def _catches_attribute_error(handler: ast.ExceptHandler) -> bool:
    exc_type = handler.type
    if isinstance(exc_type, ast.Name):
        return exc_type.id == "AttributeError"
    if isinstance(exc_type, ast.Tuple):
        return any(isinstance(elt, ast.Name) and elt.id == "AttributeError" for elt in exc_type.elts)
    return False

def _is_dynamic_attr_call(node: ast.Call) -> tuple[bool, str]:
    func = node.func
    if isinstance(func, ast.Name) and func.id in DYNAMIC_ATTR_FUNCS:
        return True, f"{func.id}(...)"
    is_builtin_alias = (
        isinstance(func, ast.Attribute)
        and isinstance(func.value, ast.Name)
        and func.value.id == "builtins"
        and func.attr in DYNAMIC_ATTR_FUNCS
    )
    if is_builtin_alias and isinstance(func, ast.Attribute):
        return True, f"builtins.{func.attr}(...)"
    is_dict_get = (
        isinstance(func, ast.Attribute)
        and func.attr == "get"
        and isinstance(func.value, ast.Attribute)
        and func.value.attr == "__dict__"
    )
    if is_dict_get:
        return True, "__dict__.get(...)"
    return False, ""

def _extract_sleep_seconds(node: ast.Call) -> float | None:
    func = node.func
    if not isinstance(func, ast.Attribute) or func.attr != "sleep":
        return None
    if not isinstance(func.value, ast.Name) or func.value.id not in {"time", "asyncio"}:
        return None
    if not node.args:
        return None
    arg = node.args[0]
    if isinstance(arg, ast.Constant) and isinstance(arg.value, (int, float)) and not isinstance(arg.value, bool):
        return float(arg.value)
    return None

def _scan_python(
    rel: str,
    lines: list[str],
    text: str,
    *,
    is_test: bool,
    config: ScanConfig,
) -> list[Finding]:
    findings: list[Finding] = []
    if _rule_on("ANY-ESCAPE-HATCH", config.enabled_rules):
        for idx, line in enumerate(lines, start=1):
            if PY_BARE_TYPE_IGNORE_RE.search(line):
                findings.append(Finding("ANY-ESCAPE-HATCH", rel, idx, "unqualified '# type: ignore'"))
    try:
        tree = ast.parse(text, filename=rel)
    except SyntaxError:
        return findings
    findings.extend(_scan_python_ast(rel, tree, is_test=is_test, config=config))
    return findings

def _scan_python_ast(
    rel: str,
    tree: ast.AST,
    *,
    is_test: bool,
    config: ScanConfig,
) -> list[Finding]:
    findings: list[Finding] = []
    enabled = config.enabled_rules
    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler):
            findings.extend(_check_except_handler(rel, node, is_test=is_test, enabled_rules=enabled))
        elif not is_test and isinstance(node, ast.Call) and _rule_on("PY-DYNAMIC-ATTR", enabled):
            flagged, label = _is_dynamic_attr_call(node)
            if flagged:
                findings.append(Finding("PY-DYNAMIC-ATTR", rel, node.lineno, f"dynamic attribute access via {label}"))
        elif is_test and isinstance(node, ast.Call) and _rule_on("TEST-REAL-SLEEP", enabled):
            seconds = _extract_sleep_seconds(node)
            if seconds is not None and seconds > config.sleep_threshold:
                findings.append(Finding("TEST-REAL-SLEEP", rel, node.lineno, f"real sleep({seconds}s) in unit test"))
        elif is_test and isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            _check_test_func_size(rel, node, findings, config)
    return findings

def _check_except_handler(
    rel: str,
    node: ast.ExceptHandler,
    *,
    is_test: bool,
    enabled_rules: set[str] | None,
) -> list[Finding]:
    out: list[Finding] = []
    if not is_test and _rule_on("PY-ATTR-FALLBACK", enabled_rules) and _catches_attribute_error(node):
        out.append(Finding("PY-ATTR-FALLBACK", rel, node.lineno, "try/except AttributeError fallback shim"))
    if _rule_on("PY-SILENT-EXCEPT", enabled_rules) and not _handler_has_escape(node):
        out.append(Finding("PY-SILENT-EXCEPT", rel, node.lineno, "except block swallows error silently"))
    return out

def _check_test_func_size(
    rel: str,
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    findings: list[Finding],
    config: ScanConfig,
) -> None:
    if not _rule_on("TEST-FILE-BLOAT", config.enabled_rules) or not node.name.startswith("test_"):
        return
    end_line = node.end_lineno or node.lineno
    length = end_line - node.lineno + 1
    if length > config.max_test_func_lines:
        findings.append(
            Finding("TEST-FILE-BLOAT", rel, node.lineno, f"test function '{node.name}' is {length} lines (> {config.max_test_func_lines})")
        )

def _scan_rust(
    rel: str,
    lines: list[str],
    *,
    is_test: bool,
    enabled_rules: set[str] | None,
) -> list[Finding]:
    findings: list[Finding] = []
    in_cfg_test = False
    test_brace_depth = 0
    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("//"):
            continue
        if RS_CFG_TEST_RE.search(stripped):
            in_cfg_test = True
            test_brace_depth = 0
        if in_cfg_test:
            test_brace_depth += stripped.count("{") - stripped.count("}")
        effective_test = is_test or in_cfg_test
        if not effective_test and _rule_on("ANY-ESCAPE-HATCH", enabled_rules) and RS_UNWRAP_RE.search(stripped):
            findings.append(Finding("ANY-ESCAPE-HATCH", rel, idx, "non-test Rust .unwrap()"))
        if effective_test and _rule_on("TEST-REAL-SLEEP", enabled_rules) and RS_THREAD_SLEEP_RE.search(stripped):
            findings.append(Finding("TEST-REAL-SLEEP", rel, idx, "thread::sleep(...) in Rust test"))
        if in_cfg_test and test_brace_depth <= 0 and "}" in stripped:
            in_cfg_test = False
    return findings

def _scan_ts_js(
    rel: str,
    lines: list[str],
    *,
    enabled_rules: set[str] | None,
) -> list[Finding]:
    if rel.endswith(".d.ts") or not _rule_on("ANY-ESCAPE-HATCH", enabled_rules):
        return []
    findings: list[Finding] = []
    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith(("//", "*")):
            continue
        if TS_ANY_RE.search(line):
            findings.append(Finding("ANY-ESCAPE-HATCH", rel, idx, "TypeScript type escape hatch (any / double cast)"))
    return findings

def _scan_test_metrics(
    rel: str,
    lines: list[str],
    text: str,
    config: ScanConfig,
) -> list[Finding]:
    findings: list[Finding] = []
    if _rule_on("TEST-FILE-BLOAT", config.enabled_rules) and len(lines) > config.max_test_file_lines:
        findings.append(
            Finding("TEST-FILE-BLOAT", rel, 1, f"test file has {len(lines)} lines (> {config.max_test_file_lines})")
        )
    if _rule_on("TEST-MOCK-DENSITY", config.enabled_rules):
        count = len(MOCK_TOKEN_RE.findall(text))
        if count >= config.mock_threshold:
            findings.append(
                Finding("TEST-MOCK-DENSITY", rel, 1, f"high mock/patch density ({count} >= {config.mock_threshold})")
            )
    return findings

def _rule_on(rule_id: str, enabled_rules: set[str] | None) -> bool:
    return enabled_rules is None or rule_id in enabled_rules

def scan_files(
    files: list[Path],
    root: Path,
    config: ScanConfig | None = None,
) -> list[Finding]:
    cfg = config or ScanConfig()
    findings: list[Finding] = []
    for file_path in files:
        rel = _rel_posix(file_path, root)
        try:
            text = file_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        lines = text.splitlines()
        is_test = _is_test_path(rel)
        if file_path.suffix == ".py":
            findings.extend(_scan_python(rel, lines, text, is_test=is_test, config=cfg))
        elif file_path.suffix == ".rs":
            findings.extend(_scan_rust(rel, lines, is_test=is_test, enabled_rules=cfg.enabled_rules))
        elif file_path.suffix in {".ts", ".tsx", ".js", ".jsx"}:
            findings.extend(_scan_ts_js(rel, lines, enabled_rules=cfg.enabled_rules))
        if is_test:
            findings.extend(_scan_test_metrics(rel, lines, text, cfg))
    return sorted(findings, key=lambda f: (f.path, f.line, f.rule))

def aggregate_counts(findings: list[Finding]) -> dict[str, dict[str, int]]:
    counts: dict[str, dict[str, int]] = {}
    for item in findings:
        per_rule = counts.setdefault(item.path, {})
        per_rule[item.rule] = per_rule.get(item.rule, 0) + 1
    return {
        path: dict(sorted(per_rule.items()))
        for path, per_rule in sorted(counts.items())
    }

def _compare_ratchet(
    current: dict[str, dict[str, int]],
    baseline_files: dict[str, dict[str, int]],
) -> tuple[list[str], list[str]]:
    regressions: list[str] = []
    tightens: list[str] = []
    all_paths = sorted(set(current) | set(baseline_files))
    for path in all_paths:
        cur_rules = current.get(path, {})
        base_rules = baseline_files.get(path, {})
        for rule in sorted(set(cur_rules) | set(base_rules)):
            cur_n = cur_rules.get(rule, 0)
            base_n = base_rules.get(rule, 0)
            if cur_n > base_n:
                regressions.append(f"[RATCHET-REGRESSION] {path} [{rule}]: {base_n} -> {cur_n}")
            elif cur_n < base_n:
                tightens.append(f"[RATCHET-TIGHTEN] {path} [{rule}]: {base_n} -> {cur_n}")
    return regressions, tightens

def _load_baseline(path: Path) -> dict[str, dict[str, int]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("files"), dict):
        raise TypeError(f"Invalid baseline schema in {path}")
    parsed: dict[str, dict[str, int]] = {}
    for rel, rules in data["files"].items():
        if not isinstance(rel, str) or not isinstance(rules, dict):
            raise TypeError(f"Invalid baseline entry for {rel!r} in {path}")
        parsed[rel] = {str(k): int(v) for k, v in rules.items() if int(v) > 0}
    return parsed

def _write_baseline(path: Path, counts: dict[str, dict[str, int]]) -> None:
    payload = {"version": BASELINE_VERSION, "files": counts}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

def _emit_report(findings: list[Finding], fmt: str) -> None:
    if fmt == "json":
        payload = {
            "total": len(findings),
            "counts": aggregate_counts(findings),
            "findings": [
                {"rule": f.rule, "path": f.path, "line": f.line, "message": f.message}
                for f in findings
            ],
        }
        _write_line(json.dumps(payload, indent=2))
        return
    if not findings:
        _write_line("Clean — no mechanical blindspots found.")
        return
    for item in findings:
        _write_line(f"{item.path}:{item.line} [{item.rule}] {item.message}")
    _write_line(f"\nTotal findings: {len(findings)}")

def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", default=["."], help="Files or directories to scan.")
    parser.add_argument("--diff", nargs="?", const="HEAD", default=None, help="Scan git diff + untracked files.")
    parser.add_argument("--exclude", action="append", default=[], help="Extra POSIX glob pattern to exclude.")
    parser.add_argument("--rules", default="", help="Comma-separated rule IDs to enable.")
    parser.add_argument("--max-test-file-lines", type=int, default=DEFAULT_TEST_FILE_MAX_LINES, help="Test file size heuristic threshold.")
    parser.add_argument("--max-test-func-lines", type=int, default=DEFAULT_TEST_FUNC_MAX_LINES, help="Python test function size heuristic threshold.")
    parser.add_argument("--mock-threshold", type=int, default=DEFAULT_MOCK_THRESHOLD, help="Mock/patch density heuristic threshold per test file.")
    parser.add_argument("--sleep-threshold", type=float, default=DEFAULT_SLEEP_THRESHOLD_SECONDS, help="Real sleep heuristic threshold in seconds.")
    parser.add_argument("--format", choices=["text", "json"], default="text", dest="fmt")
    parser.add_argument("--update-baseline", type=Path, default=None, help="Write bidirectional ratchet baseline JSON.")
    parser.add_argument("--baseline", type=Path, default=None, help="Compare counts against baseline JSON.")
    parser.add_argument("--strict-ratchet", action="store_true", help="Exit 1 when stale baseline entries need tightening.")
    parser.add_argument("--fail-on-findings", action="store_true", help="Exit 1 when any finding is reported without baseline.")
    return parser.parse_args(argv)

def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    root, targets = _resolve_root(list(args.paths))
    excludes = tuple(args.exclude)
    enabled = {r.strip() for r in str(args.rules).split(",") if r.strip()} or None
    config = ScanConfig(
        enabled_rules=enabled,
        max_test_file_lines=int(args.max_test_file_lines),
        max_test_func_lines=int(args.max_test_func_lines),
        mock_threshold=int(args.mock_threshold),
        sleep_threshold=float(args.sleep_threshold),
    )

    if args.diff is not None:
        raw_files = _git_diff_files(root, str(args.diff))
        files = [f for f in raw_files if not _is_excluded_path(_rel_posix(f, root), excludes)]
    else:
        files = _collect_files(targets, root, excludes)

    findings = scan_files(files, root, config)
    counts = aggregate_counts(findings)

    if args.update_baseline is not None:
        _write_baseline(args.update_baseline, counts)
        _write_line(f"[BASELINE] wrote {len(counts)} file entries to {args.update_baseline}")
        return 0

    if args.baseline is not None:
        base_files = _load_baseline(args.baseline)
        regressions, tightens = _compare_ratchet(counts, base_files)
        for line in regressions:
            _write_line(line, err=True)
        for line in tightens:
            _write_line(line, err=bool(args.strict_ratchet))
        if not regressions and not tightens:
            _write_line("[RATCHET] Clean — current counts match baseline.")
        return 1 if (regressions or (args.strict_ratchet and tightens)) else 0

    _emit_report(findings, str(args.fmt))
    return 1 if (args.fail_on_findings and findings) else 0

if __name__ == "__main__":
    raise SystemExit(main())
