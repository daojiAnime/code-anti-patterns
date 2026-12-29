---
name: code-anti-patterns
description: Audit code diffs, PRs, or source files for AI-generated slop, Vibe Coding failure modes, and language anti-patterns across Python, Rust, TypeScript, and React using progressive L1/L2/L3 disclosure. Covers silent fallbacks, over-defensive try/catch shims, swallowed errors, type escape hatches, test-suite bloat and verification theater, deletion-first dead-weight cleanup, evidence-backed input-trace merge gates, context-aware security reviews, and zero-dependency AST bidirectional ratchets. Use whenever reviewing code quality, pruning bloated tests or legacy shims, running pre-merge audits, checking security boundaries, or locking out recurring anti-patterns — even without saying "anti-pattern" explicitly.
license: MIT
metadata:
  version: "2.0.0"
---

# Code Anti-Patterns Audit (L1 / L2 / L3)

Single unified skill for auditing and hardening code against AI-generated slop, Vibe Coding failure modes, and language-specific anti-patterns. Load only the tier and reference packs required by the active task so context stays lean and signal stays sharp.

## Precedence & Boundary Ladder

Apply these rules in order before reporting findings:

1. **Repository standards win**: Whenever the target repo's `CODING_STANDARDS.md`, `AGENTS.md`, or linter config explicitly permits or mandates a convention (e.g., local `0600` diagnostic credential logs, intentional low-level FFI/unpacking code, or documented boundary casts), honor the repository contract and suppress conflicting generic rules.
2. **Protect archival & implicit surfaces**: Never propose deleting permanent knowledge bases (`docs/knowledge-base/`, `docs/adr/`), applied migrations, or reverse-engineering catalogs (`proto/recovered/`, decompiled dumps, offline `analysis/`/`tools/`, packet captures). Check framework/queue registries, cross-stack schemas, MCP/RPC/FFI exports, packaging entrypoints, and public APIs before flagging dead code.
3. **Semantic over cosmetic**: Skip formatting, import ordering, and mechanical nits already handled by project linters. Focus on silent fallbacks, fabricated defaults, error erasure, type escape hatches, self-justifying test loops, asymmetric lifecycles, and boundary leaks.
4. **Fix invariants at the source**: Scattered null checks, repeated `.clone()` calls, and `useEffect` sync loops are symptoms of unparsed boundary data, unclear ownership, or redundant state. Recommend the minimal root-cause replacement rather than trading one shim for another.

## Progressive Execution Tiers

### L1 — Quick Diff & Language Audit (Default)

Always start here:

1. **Scope target**: Identify explicit file paths or run `git status --short` and `git diff` to locate changed hunks, grouped by extension (`.py`, `.rs`, `.ts`, `.tsx`/`.jsx`).
2. **Optional hotspot radar**: When the diff spans `> 3` files or `> 200` changed lines, run `python3 scripts/scan_blindspots.py <repo_root> --diff` first to surface exact lines before reading full files.
3. **Load core + matching language packs in parallel** (relative to this skill directory):
   - Always load: `references/common/anti-defensive.md`, `references/common/karpathy-llm-pitfalls.md`, `references/common/code-simplification.md`, plus the target repo's `CODING_STANDARDS.md` / `AGENTS.md` if present.
   - `.py` → `references/python/ruff-anti-patterns.md`, `references/python/google-python-style.md`, `references/python/dignified-python.md`, `references/python/architecture-and-dataclasses.md`
   - `.rs` → `references/rust/clippy-anti-patterns.md`, `references/rust/microsoft-pragmatic-rust.md`, `references/rust/rust-design-anti-patterns.md`
   - `.ts` → `references/typescript/typescript-eslint-strict.md`, `references/typescript/google-ts-style.md`, `references/typescript/ts-anti-slop-rules.md`
   - `.tsx` / `.jsx` → all `.ts` packs above + `references/react/react-no-unnecessary-effects.md`, `references/react/react-purity-rules.md`, `references/react/eslint-react-rules.md`, `references/react/posthog-and-vercel-react.md`

### L2 — Blindspot Deep Audit (Branch-Triggered)

Load **only** the blindspot pack(s) matching the code or request under review:

- **Tests, fixtures, mocks, or "clean up bloated tests"** → `references/blindspots/test-and-verification-bloat.md` (mutual-support slop, verification theater, mock chains, golden-vector exemptions).
- **Refactors, legacy flags, shims, or "deslop / delete dead code"** → `references/blindspots/deletion-and-dead-weight.md` (4-step contraction law, 5 implicit entrypoints, protected zones).
- **Pre-merge gates, external writes, sessions, DB pools, async/concurrency, or wire protocols** → `references/blindspots/evidence-trace-gate.md` (mandatory Input-Trace proof, `OUTCOME_UNKNOWN`, lifecycle symmetry, pool starvation, cancellation).
- **Auth, secrets, logs, multi-tenancy, SQL/shell, TLS, or client fingerprints** → `references/blindspots/context-aware-security.md` (Profile A service/SaaS vs Profile B protocol/reverse-engineering workspace).

### L3 — Mechanical Ratchet & Guardrail (Repeat-Offender Lock-in)

Load `references/blindspots/mechanical-ratchets.md` when auditing a large legacy tree or locking out recurring anti-patterns in CI / pre-commit:

- Scan: `python3 scripts/scan_blindspots.py <target> --diff` (or `--format json`)
- Initialize baseline: `python3 scripts/scan_blindspots.py <target> --update-baseline .anti-patterns-baseline.json`
- Enforce bidirectional ratchet: `python3 scripts/scan_blindspots.py <target> --baseline .anti-patterns-baseline.json --strict-ratchet`

## Output Format

Group findings by severity (`Blocker` → `Major` → `Nit`):

- **Blocker**: Silent data corruption, swallowed exceptions, fabricated required values, blind retries on external writes, tenant/secret/TLS leaks, cancellation swallowing, or broken protocol invariants.
- **Major**: Type escape hatches, `useEffect` state-sync loops, nested component declarations, borrow-checker `.clone()`/`.unwrap()` hacks, mutual-support test slop, residual transient state, shallow pass-through wrappers, or pool starvation.
- **Nit**: Localized idiom, naming, or structural clarity improvements.

For each finding report:

- **Location & Rule**: `path/to/file:line` — `[pack: rule-id-or-section]` (or `[repo: CODING_STANDARDS.md §N]`)
- **Input-Trace / Hazard**: Concrete trigger input or failure path and the broken invariant or maintenance cost (drop speculative warnings disproven by upstream boundaries).
- **Root-Cause Fix**: Minimal idiomatic replacement at the proper boundary, state machine, or type definition.

End with a one-line summary reporting counts per severity, active tier(s) (`L1`, `L2`, `L3`), and the exact packs checked (or `Clean — no anti-patterns found` when zero issues remain).

## Integrity & Reference Compilation

- Verify all 22 packs (17 compiled + 5 authored): `python3 scripts/build_references.py --check`
- Rebuild upstream compiled packs from `SOURCES.toml`: `python3 scripts/build_references.py`
