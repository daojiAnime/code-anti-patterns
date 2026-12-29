---
name: code-anti-patterns
description: Progressive L1/L2/L3 framework, diagnostic guidance, and heuristic AST/ratchet tooling for auditing AI-generated slop, Vibe Coding failure modes, and language anti-patterns across Python, Rust, TypeScript, and React. Covers silent fallbacks, over-defensive shims, swallowed errors, type escape hatches, test-suite bloat and verification theater, dead-weight cleanup, evidence-traced gates, context-calibrated security reviews, and bidirectional legacy ratchets. Use whenever reviewing code quality, pruning bloated tests or legacy shims, running pre-merge audits, checking trust boundaries, or locking out recurring anti-patterns — even without saying "anti-pattern" explicitly.
license: MIT
metadata:
  version: "2.0.1"
---

# Code Anti-Patterns Audit (L1 / L2 / L3)

A progressive framework of reference lenses and lightweight tooling for auditing AI-generated slop, Vibe Coding failure modes, and language-specific anti-patterns. Load only the tier and packs relevant to the task so context stays lean and engineering judgment stays sharp.

## Guiding Principles & Restraint

1. **Repository context wins**: Project conventions (`AGENTS.md`, `CODING_STANDARDS.md`, existing architecture, and linter configs) take precedence over generic community defaults.
2. **Lenses over dogma**: Treat every rule pack and scanner hit as a hypothesis to verify against surrounding call paths and requirements. If an implementation is intentional, proportional, or harmless in its context, leave it alone rather than forcing churn.
3. **Respect intentional artifacts & implicit entrypoints**: Account for design archives, applied migrations, generated schemas, reference/test corpora, and dynamic registration surfaces (framework, RPC, plugin, FFI, CLI) before flagging code as unused.
4. **Framework over micro-prescription**: Name the broken invariant, failure mode, or boundary gap and suggest a direction sized to the codebase. Leave concrete implementation choices — types, helper boundaries, state modeling, or simple deletion — to contextual judgment.

## Progressive Execution Tiers

### L1 — Core & Language Lens (Default)

Start here for ordinary code, diff, or PR reviews:

1. **Scope the target**: Identify explicit paths or inspect `git status --short` and `git diff` to locate changed hunks, grouped by extension (`.py`, `.rs`, `.ts`, `.tsx`/`.jsx`).
2. **Optional hotspot radar**: On broader multi-file changes, optionally run `python3 scripts/scan_blindspots.py <repo_root> --diff` as a fast signal radar before inspecting files in context.
3. **Load core + matching language packs in parallel** (relative to this skill directory):
   - Always load: `references/common/anti-defensive.md`, `references/common/karpathy-llm-pitfalls.md`, `references/common/code-simplification.md`, plus the target repo's `CODING_STANDARDS.md` / `AGENTS.md` if present.
   - `.py` → `references/python/ruff-anti-patterns.md`, `references/python/google-python-style.md`, `references/python/dignified-python.md`, `references/python/architecture-and-dataclasses.md`
   - `.rs` → `references/rust/clippy-anti-patterns.md`, `references/rust/microsoft-pragmatic-rust.md`, `references/rust/rust-design-anti-patterns.md`
   - `.ts` → `references/typescript/typescript-eslint-strict.md`, `references/typescript/google-ts-style.md`, `references/typescript/ts-anti-slop-rules.md`
   - `.tsx` / `.jsx` → all `.ts` packs above + `references/react/react-no-unnecessary-effects.md`, `references/react/react-purity-rules.md`, `references/react/eslint-react-rules.md`, `references/react/posthog-and-vercel-react.md`

### L2 — Blindspot Deep Lenses (On-Demand by Signal)

Load **only** the blindspot pack(s) matching the task or code under review:

- **Tests, fixtures, mocks, or test-suite cleanup** → `references/blindspots/test-and-verification-bloat.md` (closed justification loops, verification theater, fragile mocks, failure-domain checks, and suites where repetition is intentional).
- **Refactors, legacy flags, shims, or dead-weight cleanup** → `references/blindspots/deletion-and-dead-weight.md` (migration closure, dead-weight signals, implicit reachability checks, archival restraint).
- **Pre-merge gates, external side effects, lifecycles, pools, concurrency, or wire contracts** → `references/blindspots/evidence-trace-gate.md` (evidence/input-trace standard, ambiguous external mutations, lifecycle symmetry, resource safety, cancellation).
- **Auth, secrets, telemetry, multi-tenancy, untrusted input, or transport/crypto** → `references/blindspots/context-aware-security.md` (threat-model calibration, trust boundaries, isolation, and universal crypto/input hygiene).

### L3 — Heuristic Scanner & Bidirectional Ratchet

Load `references/blindspots/mechanical-ratchets.md` when surveying legacy hotspots or locking out recurring regressions with CI/pre-commit baselines:

- Radar scan: `python3 scripts/scan_blindspots.py <target> --diff` (or `--format json`)
- Initialize baseline: `python3 scripts/scan_blindspots.py <target> --update-baseline .anti-patterns-baseline.json`
- Check bidirectional ratchet: `python3 scripts/scan_blindspots.py <target> --baseline .anti-patterns-baseline.json --strict-ratchet`

## Output Guidance

Group confirmed findings by severity (`Blocker` → `Major` → `Nit`), dropping speculative warnings that do not survive tracing against upstream boundaries:

- **Blocker**: Silent data corruption, swallowed critical errors, unsafe retries on non-idempotent side effects, trust-boundary or isolation leaks, swallowed cancellation, or broken contract invariants.
- **Major**: Type escape hatches hiding real mismatches, unnecessary effect/state-sync loops, self-justifying test loops, stale transient state, shallow pass-through wrappers, fragile mocks, or resource-pool hazards.
- **Nit**: Localized idiom, naming, or clarity improvements worth mentioning without blocking.

For each confirmed finding include:

- **Location & Lens**: `path/to/file:line` — `[pack: rule-or-section]` (or `[repo: standard]`)
- **Context & Impact Trace**: Concrete trigger or failure path and the invariant or maintenance cost affected.
- **Suggested Direction**: Proportional root-cause direction; choose exact implementation shapes to match the surrounding codebase.

End with a concise one-line summary listing counts per severity, active tier(s) (`L1`, `L2`, `L3`), and the packs consulted (or `Clean — no actionable anti-patterns found`).

## Integrity & Reference Compilation

- Verify all 22 packs (17 compiled + 5 authored): `python3 scripts/build_references.py --check`
- Rebuild upstream compiled packs from `SOURCES.toml`: `python3 scripts/build_references.py`
