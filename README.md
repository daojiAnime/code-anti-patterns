# code-anti-patterns

[![Release](https://github.com/daojiAnime/code-anti-patterns/actions/workflows/release.yml/badge.svg?branch=master)](https://github.com/daojiAnime/code-anti-patterns/actions/workflows/release.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![skills.sh](https://skills.sh/b/daojiAnime/code-anti-patterns)](https://skills.sh/daojiAnime/code-anti-patterns)

English | [简体中文](README.zh-CN.md)

**One progressive Agent Skill for auditing AI-generated slop, Vibe Coding failure modes, and language-specific anti-patterns** across Python, Rust, TypeScript, and React.

Instead of dumping dozens of checklists into every prompt, `code-anti-patterns` uses a **3-tier progressive disclosure architecture (L1 / L2 / L3)** backed by **22 SHA-256-verified reference packs** (17 compiled from authoritative upstream sources + 5 authored blindspot packs) and a **zero-dependency AST scanner with per-file bidirectional ratchets**.

---

## Install via `npx skills`

Requires Node.js >= 22.20. Works with Claude Code, Codex, Cursor, Antigravity, OpenCode, and other Agent Skills-compatible tools.

```bash
# Install into the current project
npx skills add daojiAnime/code-anti-patterns

# Install globally for all projects
npx skills add -g daojiAnime/code-anti-patterns

# Target specific agents (non-interactive copy mode)
npx skills add daojiAnime/code-anti-patterns --skill code-anti-patterns -a claude-code -a codex -y --copy

# Run once without installing
npx skills use daojiAnime/code-anti-patterns@code-anti-patterns

# Check for updates or upgrade installed copies
npx skills check
npx skills update code-anti-patterns
```

Or declare it in your project's `package.json` for team sync:

```json
{
  "skills": ["daojiAnime/code-anti-patterns@code-anti-patterns"]
}
```

```bash
npx skills sync -y
```

---

## Progressive Architecture (L1 / L2 / L3)

```text
Request / git diff
  │
  ├─► L1 (Default)         Common AI-slop rules + ONLY matching language pack(s)
  │                        (.py / .rs / .ts / .tsx / .jsx) + optional diff radar
  │
  ├─► L2 (Branch-Triggered) Disclosed ONLY when the task touches a blindspot:
  │                        • Test bloat & verification theater
  │                        • Deletion-first dead-weight cleanup
  │                        • Evidence-backed Input-Trace merge gate
  │                        • Context-aware security (Profile A vs Profile B)
  │
  └─► L3 (Repeat-Offender) Deterministic AST scan + per-file bidirectional ratchet
                           (scripts/scan_blindspots.py) for CI / pre-commit
```

### Precedence & Hard Boundaries

1. **Repository standards win**: `CODING_STANDARDS.md`, `AGENTS.md`, and linter configs override generic community rules.
2. **Protected zones**: Permanent knowledge bases (`docs/knowledge-base/`, `docs/adr/`), applied migrations, and reverse-engineering catalogs (`proto/recovered/`, decompiled dumps, packet captures) are never swept blindly.
3. **Golden-vector exemptions**: Protocol/binary byte vectors, idempotency / `OUTCOME_UNKNOWN` matrices, lifecycle teardown matrices, and concurrency stress suites are never deduplicated away.
4. **Input-Trace proof required**: `Blocker` and `Major` gate findings require a concrete trigger, exact `file:line` path, and broken invariant — no speculative hedging.

---

## Rule Pack Catalog (22 Packs)

### Common (3 compiled)

- `references/common/anti-defensive.md` — Anti-defensive programming & fail-fast rules
- `references/common/karpathy-llm-pitfalls.md` — LLM coding pitfalls (Karpathy guidelines)
- `references/common/code-simplification.md` — Anti-complexity & code simplification rules

### Languages (14 compiled)

| Language | Packs |
|---|---|
| **Python (4)** | `ruff-anti-patterns.md`, `google-python-style.md`, `dignified-python.md`, `architecture-and-dataclasses.md` |
| **Rust (3)** | `clippy-anti-patterns.md`, `microsoft-pragmatic-rust.md`, `rust-design-anti-patterns.md` |
| **TypeScript (3)** | `typescript-eslint-strict.md`, `google-ts-style.md`, `ts-anti-slop-rules.md` |
| **React (4)** | `react-no-unnecessary-effects.md`, `react-purity-rules.md`, `eslint-react-rules.md`, `posthog-and-vercel-react.md` |

### Blindspots (5 authored)

| Pack | Focus |
|---|---|
| `references/blindspots/test-and-verification-bloat.md` | Closed justification loops, verification theater, mock chains, golden-vector exemptions |
| `references/blindspots/deletion-and-dead-weight.md` | 4-step contraction law, 5 implicit-entrypoint checks, protected archival/RE zones |
| `references/blindspots/evidence-trace-gate.md` | Mandatory Input-Trace proof, `OUTCOME_UNKNOWN` writes, lifecycle symmetry, pool safety, cancellation |
| `references/blindspots/context-aware-security.md` | Profile A (multi-tenant SaaS/API/Web) vs Profile B (protocol engines / RE workspaces) + universal crypto/deserialization |
| `references/blindspots/mechanical-ratchets.md` | `scan_blindspots.py` CLI usage, bidirectional per-file ratchets, safe external harness scoping |

---

## Bundled Zero-Dependency Scanner (`scripts/scan_blindspots.py`)

Runs on Python 3.11+ standard library with zero external packages:

```bash
# Fast hotspot radar on current git diff + untracked files
python3 scripts/scan_blindspots.py . --diff

# Compare against a base branch and output JSON
python3 scripts/scan_blindspots.py . --diff origin/master --format json

# Initialize a per-file bidirectional ratchet baseline on a legacy repo
python3 scripts/scan_blindspots.py . --update-baseline .anti-patterns-baseline.json

# Enforce ratchet in CI / pre-commit (blocks regressions, flags stale debt)
python3 scripts/scan_blindspots.py . --baseline .anti-patterns-baseline.json --strict-ratchet
```

Built-in rules: `PY-SILENT-EXCEPT`, `PY-DYNAMIC-ATTR`, `PY-ATTR-FALLBACK`, `ANY-ESCAPE-HATCH`, `TEST-FILE-BLOAT`, `TEST-MOCK-DENSITY`, `TEST-REAL-SLEEP`.

---

## Verification & Automated Releases

All pushes and pull requests to `master` run `.github/workflows/release.yml`:

- `uvx ruff check scripts/ tests/`
- `uvx mypy --strict scripts/ tests/`
- `python3 scripts/build_references.py --check` (verifies SHA-256 digests for all 22 packs)
- `python3 -m unittest discover -s tests -v`
- `npx skills` discovery and copy-install smoke test

On pushes to `master`, when `metadata.version` in `SKILL.md` (and `package.json`) advances to an untagged version, GitHub Actions automatically builds reproducible Agent Skills Discovery `0.2.0` artifacts (`code-anti-patterns.tar.gz`, `code-anti-patterns.zip`, `index.json`, `SHA256SUMS.txt`) and publishes a GitHub Release. If an `NPM_TOKEN` repository secret is configured, the workflow also publishes the package to npm.

## License

[MIT License](LICENSE) © 2026 daojiAnime
