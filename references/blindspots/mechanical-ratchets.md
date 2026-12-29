<!-- COMPILED-REFERENCE: id=blindspot-mechanical-ratchets | kind=authored | origin=authored://references/blindspots/mechanical-ratchets.md | license=MIT | sha256=d115708217d19e1f4aa025ab42db50b2e8924c968e783947f2e90051b903d034 -->

# Mechanical Scans & Bidirectional Ratchets

## Table of Contents

1. [Role of Heuristic Tooling vs. Model Judgment](#1-role-of-heuristic-tooling-vs-model-judgment)
2. [Using Bundled `scripts/scan_blindspots.py`](#2-using-bundled-scriptsscan_blindspotspy)
3. [Per-File Bidirectional Ratchets for Legacy Codebases](#3-per-file-bidirectional-ratchets-for-legacy-codebases)
4. [Pairing Safely with External Static Analyzers](#4-pairing-safely-with-external-static-analyzers)

---

## 1. Role of Heuristic Tooling vs. Model Judgment

Pure manual reading misses scattered regressions in large diffs, while rigid static heuristics generate false positives when applied blindly. Use both where each is strongest:

- **Tooling excels at**: Fast hotspot discovery across multi-file diffs, consistent counting, and preventing repeat regressions via CI baselines.
- **Model judgment excels at**: Verifying whether a flagged line is a real bug or an intentional idiom, distinguishing trusted boundaries from untrusted inputs, and picking the right fix shape for the codebase.

Treat every scanner hit as a **candidate signal** to inspect in context, not an automatic mandate to refactor.

## 2. Using Bundled `scripts/scan_blindspots.py`

`scripts/scan_blindspots.py` is a zero-dependency Python 3.11+ AST and multi-language pattern scanner bundled with this skill.

### Quick Commands

```bash
# 1. Fast hotspot radar on changed/untracked files in current git worktree
python3 <skill_dir>/scripts/scan_blindspots.py <repo_root> --diff

# 2. Diff against a base branch with JSON output
python3 <skill_dir>/scripts/scan_blindspots.py <repo_root> --diff origin/master --format json

# 3. Tune thresholds to fit a repository's conventions
python3 <skill_dir>/scripts/scan_blindspots.py <repo_root> \
  --max-test-file-lines 2000 --mock-threshold 40 --sleep-threshold 0.5

# 4. Initialize or refresh a bidirectional ratchet baseline for a legacy repo
python3 <skill_dir>/scripts/scan_blindspots.py <repo_root> \
  --update-baseline <repo_root>/.anti-patterns-baseline.json

# 5. Enforce ratchet in CI / pre-commit (blocks new regressions, flags stale debt)
python3 <skill_dir>/scripts/scan_blindspots.py <repo_root> \
  --baseline <repo_root>/.anti-patterns-baseline.json --strict-ratchet
```

### Built-In Heuristic Rules

| Rule ID | Target | Candidate Signal |
|---|---|---|
| `PY-SILENT-EXCEPT` | `.py` (AST) | `except` blocks with no `raise`, explicit non-`None` return, or error-level log call |
| `PY-DYNAMIC-ATTR` | `.py` prod (AST) | `getattr`, `setattr`, `hasattr`, and `.__dict__.get` dynamic access |
| `PY-ATTR-FALLBACK` | `.py` prod (AST) | `try ... except AttributeError` compatibility fallback patterns |
| `ANY-ESCAPE-HATCH` | `.py`, `.rs`, `.ts`, `.tsx` | Bare `# type: ignore`, TypeScript `: any` / `as any` / `<any>` / `as unknown as`, and non-test Rust `.unwrap()` |
| `TEST-FILE-BLOAT` | test files | Files above `--max-test-file-lines` (default `1500`) or Python test functions above `--max-test-func-lines` (default `200`) |
| `TEST-MOCK-DENSITY` | test files | Mock/patch token counts at or above `--mock-threshold` (default `30`) |
| `TEST-REAL-SLEEP` | test files | Hardcoded sleeps above `--sleep-threshold` seconds (default `0.2s`) in unit tests |

Standard VCS, dependency, build, and cache directories (`.git`, `node_modules`, `target`, `.venv`, `dist`, `build`, `vendor`, caches) are excluded by default. Pass `--exclude "<glob>"` to skip generated code, migrations, archives, or other repo-specific directories.

## 3. Per-File Bidirectional Ratchets for Legacy Codebases

In large existing repositories, enabling a new check globally creates overwhelming noise, while exempting legacy code wholesale lets debt accumulate silently. A **bidirectional ratchet** balances both:

1. **Freeze Debt Per File**: Record `(file, rule) -> count` rather than a repo-wide total so cleanup in one module cannot subsidize regressions in another.
2. **Block Upward Drift**: Any new file with findings or existing file exceeding its recorded count fails CI.
3. **Tighten Downward**: When a file's count drops below its baseline (or reaches zero), tighten the baseline entry so retired debt stays retired.

## 4. Pairing Safely with External Static Analyzers

When supplementing this skill with external linters, dead-code detectors, or architectural scanners:

- **Scope Narrowly**: Run structural analyzers against focused source subdirectories rather than repo roots containing generated code, vendored trees, fixtures, or archival assets.
- **Prefer Read-Only Discovery Over Blind Rewrites**: Use automated scorecards and structural reports to inform human or model-guided decisions rather than running unattended multi-pass rewrites that chase metrics and risk breaking subtle contracts or concurrency guarantees.
