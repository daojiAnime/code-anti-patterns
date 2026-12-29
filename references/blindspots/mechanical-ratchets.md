<!-- COMPILED-REFERENCE: id=blindspot-mechanical-ratchets | kind=authored | origin=authored://references/blindspots/mechanical-ratchets.md | license=MIT | sha256=199ed2ba30a3a5ff4bda3c234af287f95254dbb73d2663cc3f2b657f3dd74933 -->

# Mechanical Scans & Bidirectional Ratchets

## Table of Contents

1. [When to Escalate to Tier 3 (Mechanical Scan)](#1-when-to-escalate-to-tier-3-mechanical-scan)
2. [Using Bundled `scripts/scan_blindspots.py`](#2-using-bundled-scriptsscan_blindspotspy)
3. [Designing Bidirectional Ratchets for Legacy Repos](#3-designing-bidirectional-ratchets-for-legacy-repos)
4. [Safe Usage of External Harnesses (`deslop-please` / `desloppify`)](#4-safe-usage-of-external-harnesses-deslop-please--desloppify)

---

## 1. When to Escalate to Tier 3 (Mechanical Scan)

Pure LLM eyeball reviews miss scattered regressions across large diffs and waste tokens scanning clean files. Escalate to Tier 3 when:

- **Scoping a multi-file diff or module audit**: Run the deterministic scanner first so LLM context goes directly to exact `file:line` hotspots.
- **Locking out repeat offenders**: An anti-pattern (e.g., `getattr` shims, `try/except AttributeError`, silent `except Exception`, `: any` casts, or 2,000-line mock-heavy test files) has recurred more than once and needs a CI / pre-commit gate.

## 2. Using Bundled `scripts/scan_blindspots.py`

`scripts/scan_blindspots.py` is a zero-dependency Python 3.11+ AST and multi-language pattern scanner bundled with this skill.

### Quick Commands

```bash
# 1. Fast pre-review radar on changed/untracked files in current git worktree
python3 <skill_dir>/scripts/scan_blindspots.py <repo_root> --diff

# 2. Diff against a base branch (e.g., origin/master or origin/main)
python3 <skill_dir>/scripts/scan_blindspots.py <repo_root> --diff origin/master

# 3. Targeted directory scan with JSON output
python3 <skill_dir>/scripts/scan_blindspots.py <repo_root>/src --format json

# 4. Initialize or refresh a bidirectional ratchet baseline for a legacy repo
python3 <skill_dir>/scripts/scan_blindspots.py <repo_root> \
  --update-baseline <repo_root>/.anti-patterns-baseline.json

# 5. Enforce ratchet in CI / pre-commit (blocks new regressions, flags stale debt)
python3 <skill_dir>/scripts/scan_blindspots.py <repo_root> \
  --baseline <repo_root>/.anti-patterns-baseline.json --strict-ratchet
```

### Built-In Mechanical Rules

| Rule ID | Target | What It Detects |
|---|---|---|
| `PY-SILENT-EXCEPT` | `.py` (AST) | `except` blocks that swallow errors without `raise`, explicit error `return`, or `logger.exception` / `logger.error` |
| `PY-DYNAMIC-ATTR` | `.py` prod (AST) | `getattr`, `setattr`, `hasattr`, and `.__dict__.get` dynamic escape hatches (allowlisting `sys.frozen` & platform checks) |
| `PY-ATTR-FALLBACK` | `.py` prod (AST) | `try ... except AttributeError` duck-typing compatibility shims |
| `ANY-ESCAPE-HATCH` | `.py`, `.rs`, `.ts`, `.tsx` | Unqualified `# type: ignore`, TypeScript `as any` / `: any` / `as unknown as`, and non-test Rust `.unwrap()` |
| `TEST-FILE-BLOAT` | `test*` / `*spec*` | Test files exceeding 1,200 lines or single test functions exceeding 250 lines |
| `TEST-MOCK-DENSITY` | `test*` / `*spec*` | Test files with `>= 25` mock/patch occurrences (`MagicMock`, `AsyncMock`, `monkeypatch`, `patch(`, `vi.mock`, `jest.mock`) |
| `TEST-REAL-SLEEP` | `test*` / `*spec*` | Hardcoded blocking or async sleeps (`> 0.1s`) inside unit tests |

Generated, vendor, build, migration, knowledge-base, and reverse-engineering dump directories (`node_modules`, `target`, `.venv`, `vendor`, `migrations`, `knowledge-base`, `recovered`, `ida_annotated`, `unpacked`) are automatically excluded. Pass `--exclude "<glob>"` for custom exclusions.

## 3. Designing Bidirectional Ratchets for Legacy Repos

In 100k–500k LOC codebases, turning on a new rule globally fails hundreds of legacy lines, while ignoring legacy files lets debt grow unchecked. Use a **bidirectional ratchet**:

1. **Freeze Current Debt Per File**: Record exact `(file, rule) -> count` baselines rather than repo-wide totals so cleaning file A cannot subsidize new slop in file B.
2. **Block Upward Drift**: Any new file with count `> 0` or existing file exceeding its recorded count fails CI immediately.
3. **Ratchet Downward Automatically**: When a developer cleans up legacy violations and a file's count drops below its recorded baseline (or hits zero), require updating the baseline entry downward so debt can never creep back up.

## 4. Safe Usage of External Harnesses (`deslop-please` / `desloppify`)

When pairing this skill with external static analyzers:

- **Scope Narrowly**: Point `deslop-please --lang <rust|py|ts>` at a specific core source subdirectory (`src/`, `app/domain/`) to inspect cross-module `field-leak` (shallow module encapsulation leaks). Never run repo-root sweeps across decompiled C/H dumps, generated protobufs, or vendored trees.
- **Read-Only Discovery Over Unattended Loops**: Use external harnesses as read-only hotspot radars or `--allow` ratchets. Never unleash unattended multi-pass "score-chasing" auto-rewrites across stateful production workflows where moving abstractions can silently break idempotency, transaction boundaries, or wire contracts.
