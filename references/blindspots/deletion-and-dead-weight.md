<!-- COMPILED-REFERENCE: id=blindspot-deletion-dead-weight | kind=authored | origin=authored://references/blindspots/deletion-and-dead-weight.md | license=MIT | sha256=271512185ae767369495d55ab4b4247b41e192006f271eedc0d187d9ea0762a7 -->

# Deletion-First Cleanup & Dead-Weight Removal

## Table of Contents

1. [The Four-Step Contraction Law](#1-the-four-step-contraction-law)
2. [High-Priority Dead-Weight Targets](#2-high-priority-dead-weight-targets)
3. [Five Implicit-Entrypoint Checks Before Deleting](#3-five-implicit-entrypoint-checks-before-deleting)
4. [Protected Zones — Never Sweep Blindly](#4-protected-zones--never-sweep-blindly)

---

## 1. The Four-Step Contraction Law

Iterative AI refactors commonly stop as soon as "the new path passes," leaving dual-track boolean flags, legacy parameter adapters, and dead helper trees behind. Every migration or refactor must finish all four steps:

1. **Establish Single Source of Truth**: Define the canonical typed boundary, enum state machine, or shared primitive.
2. **Migrate All Callers**: Move every internal and cross-stack caller onto the canonical path.
3. **Zero-Out Legacy Residue**: Delete the old branch, compatibility wrapper, deprecated flag, orphaned fixtures, and dedicated legacy tests in the same change.
4. **Tighten the Ratchet**: Remove stale entries from linter allowlists, baseline files, or size exception tables so the deleted pattern cannot silently return.

## 2. High-Priority Dead-Weight Targets

Prioritize deleting semantic bloat over cosmetic micro-edits:

- **Dual-Track Fallback Shims**: `try: new_method() except AttributeError: old_method()`, `getattr(obj, "new_field", None) or getattr(obj, "old_field", "")`, or union arguments accepting both raw dicts and typed models inside internal layers.
- **Speculative Configuration & Flags**: Feature switches, `enable_legacy_*` booleans, or strategy hooks with only one active production value.
- **Pass-Through Wrappers (Shallow Modules)**: Helper functions or wrapper classes that forward arguments unchanged without adding domain invariants, boundary translation, or resource lifecycle control.
- **Phantom Recovery Machinery**: Retry loops, fallback caches, or secondary parsers guarding internal invariants that cannot fail once boundary input is validated.
- **Commented-Out Code & AI Narration**: Delete commented-out implementations and step-by-step narration comments (`# Step 1: validate input`) that restate the code.

## 3. Five Implicit-Entrypoint Checks Before Deleting

Zero direct matches in a single-language `grep` does **not** prove a symbol is dead. Verify all five implicit surfaces before deleting any public symbol, model field, or route:

1. **Framework & Queue Registries**: Task workers, cron schedulers, dependency-injection containers, CLI subcommand decorators, and event subscribers wired by name or decorator.
2. **Cross-Stack Schemas & Contracts**: Pydantic/OpenAPI models, Protobuf `.proto` fields, GraphQL types, and generated TypeScript/client artifacts consumed by another repo or submodule.
3. **Plugin, MCP & Dynamic Dispatch Surfaces**: Tool schemas, RPC handlers, FFI exports (`#[no_mangle]`, PyO3 bindings), and serialization hooks (`__getstate__`, serde `deserialize_with`).
4. **Packaging & Deployment Entrypoints**: `pyproject.toml` `[project.scripts]`, `package.json` `bin`/`exports`, `Dockerfile` / `justfile` / CI workflow targets, and database migration scripts.
5. **External Public API Guarantees**: Published library exports or versioned HTTP endpoints with external consumers (require explicit deprecation approval before removal).

## 4. Protected Zones — Never Sweep Blindly

Exclude intentional archival and research directories from dead-code deletion:

- **Permanent Knowledge Bases & ADRs**: Architecture decision records (`docs/adr/`), falsified design archives (`docs/knowledge-base/`), and postmortem ledgers intentionally retained so agents do not repeat failed experiments.
- **Reverse-Engineering & Protocol Catalogs**: Recovered wire definitions (`proto/recovered/`), retail reference structs, decompiled reference trees (`ida_annotated/`), offline extraction scripts (`analysis/`, `tools/`), and packet capture fixtures. Unreferenced fields in recovered protocol definitions serve as wire documentation and future update anchors.
- **Immutable Migrations**: Historical SQL/Alembic/Diesel migration files already applied to environments.
