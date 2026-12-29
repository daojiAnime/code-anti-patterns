# code-anti-patterns

[![Release](https://github.com/daojiAnime/code-anti-patterns/actions/workflows/release.yml/badge.svg?branch=master)](https://github.com/daojiAnime/code-anti-patterns/actions/workflows/release.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![skills.sh](https://skills.sh/b/daojiAnime/code-anti-patterns)](https://skills.sh/daojiAnime/code-anti-patterns)

English | [简体中文](README.zh-CN.md)

**A progressive Agent Skill providing framework, diagnostic lenses, and heuristic tooling for auditing AI-generated slop, Vibe Coding failure modes, and language-specific anti-patterns** across Python, Rust, TypeScript, and React.

Designed around **Framework + Guidance + Tooling (Model-Driven Judgment)**: rules and scanner hits act as calibrated hypotheses to verify in context, leaving concrete implementation choices and trade-offs to the model and repository conventions. Backed by **22 SHA-256-verified reference packs** (17 compiled from upstream standards + 5 authored blindspot packs) and a **zero-dependency AST scanner with configurable bidirectional ratchets**.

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
  ├─► L1 (Default)          Common AI-slop rules + ONLY matching language pack(s)
  │                         (.py / .rs / .ts / .tsx / .jsx) + optional diff radar
  │
  ├─► L2 (On-Demand)        Disclosed ONLY when relevant blindspot signals appear:
  │                         • Test bloat & verification theater
  │                         • Deletion-first dead-weight cleanup
  │                         • Evidence-backed Input-Trace merge gate
  │                         • Context-calibrated security & trust boundaries
  │
  └─► L3 (Legacy Lock-In)   Heuristic AST scan + configurable per-file ratchet
                            (scripts/scan_blindspots.py) for CI / pre-commit
```

### Guiding Principles & Restraint

1. **Repository context wins**: `AGENTS.md`, `CODING_STANDARDS.md`, architecture, and linter configs take precedence over generic community defaults.
2. **Lenses over dogma**: Treat packs and scanner output as candidate signals; leave intentional, proportional, or harmless patterns untouched.
3. **Respect intentional artifacts**: Check design archives, applied migrations, generated schemas, reference corpora, and implicit entrypoints (framework, RPC, plugin, FFI, CLI) before flagging unused code.
4. **Framework over micro-prescription**: Ground high-severity findings in concrete input/failure traces and suggest proportional directions — concrete implementation details stay with the model.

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
| `references/blindspots/test-and-verification-bloat.md` | Closed justification loops, verification theater, fragile mocks, failure-domain checks, intentional test suites |
| `references/blindspots/deletion-and-dead-weight.md` | End-to-end migration closure, dead-weight candidates, implicit reachability checks, archival restraint |
| `references/blindspots/evidence-trace-gate.md` | Evidence/Input-Trace standard, ambiguous external mutations, lifecycle symmetry, resource safety, cancellation |
| `references/blindspots/context-aware-security.md` | Threat-model calibration, identity/scope isolation, untrusted input/SSRF, secrets/transport/crypto hygiene |
| `references/blindspots/mechanical-ratchets.md` | Tooling vs. judgment, `scan_blindspots.py` CLI & thresholds, per-file bidirectional ratchets, external analyzers |

---

## Bundled Zero-Dependency Scanner (`scripts/scan_blindspots.py`)

Runs on Python 3.11+ standard library with zero external packages:

```bash
# Fast hotspot radar on current git diff + untracked files
python3 scripts/scan_blindspots.py . --diff

# Compare against a base branch and output JSON
python3 scripts/scan_blindspots.py . --diff origin/master --format json

# Tune thresholds to match repository conventions
python3 scripts/scan_blindspots.py . --max-test-file-lines 2000 --mock-threshold 40 --sleep-threshold 0.5

# Initialize a per-file bidirectional ratchet baseline on a legacy repo
python3 scripts/scan_blindspots.py . --update-baseline .anti-patterns-baseline.json

# Enforce ratchet in CI / pre-commit (blocks regressions, flags stale debt)
python3 scripts/scan_blindspots.py . --baseline .anti-patterns-baseline.json --strict-ratchet
```

Heuristic rules: `PY-SILENT-EXCEPT`, `PY-DYNAMIC-ATTR`, `PY-ATTR-FALLBACK`, `ANY-ESCAPE-HATCH`, `TEST-FILE-BLOAT`, `TEST-MOCK-DENSITY`, `TEST-REAL-SLEEP`.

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
