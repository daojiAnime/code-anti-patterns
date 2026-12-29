<!-- COMPILED-REFERENCE: id=blindspot-deletion-dead-weight | kind=authored | origin=authored://references/blindspots/deletion-and-dead-weight.md | license=MIT | sha256=70bb5d9cae91b8fde2c80b2da582678d5c06bf8f89bbe03cbccacd333d0b13eb -->

# Deletion-First Cleanup & Dead-Weight Removal

## Table of Contents

1. [End-to-End Migration Closure](#1-end-to-end-migration-closure)
2. [High-Signal Dead-Weight Candidates](#2-high-signal-dead-weight-candidates)
3. [Implicit Reachability Surfaces to Check First](#3-implicit-reachability-surfaces-to-check-first)
4. [Intentional Archives & Scope Restraint](#4-intentional-archives--scope-restraint)

---

## 1. End-to-End Migration Closure

Incremental refactors frequently stop as soon as the new path passes, leaving dual-track flags, legacy adapters, and orphaned helpers behind. When refactoring or migrating a mechanism, think through closure across four stages:

1. **Canonical Path**: Establish the single source of truth or boundary contract appropriate to the codebase.
2. **Caller Migration**: Move active internal and cross-boundary callers onto that canonical path.
3. **Residue Removal**: Clear obsolete branches, compatibility wrappers, dead fixtures, and tests that served only the retired path — within the scope of the task.
4. **Preventing Backslide**: Trim stale allowlist entries or baseline exceptions when they exist so retired patterns do not silently creep back.

If a staged migration is genuinely in flight (e.g., phased rollout or external consumers still transitioning), document the exit condition and leave the temporary bridge intact rather than ripping it out prematurely.

## 2. High-Signal Dead-Weight Candidates

Focus attention on structural bloat that obscures intent rather than cosmetic micro-tweaks:

- **Dual-Track Compatibility Shims**: Fallback branches catching attribute or schema mismatches to support an obsolete internal shape alongside its replacement.
- **Single-Value Feature Flags & Hooks**: Switches, configuration knobs, or strategy abstractions that no longer have more than one meaningful production path.
- **Pass-Through Wrappers (Shallow Modules)**: Functions or classes that forward calls unchanged without enforcing invariants, adapting boundaries, or managing resource lifecycles.
- **Speculative Recovery Code**: Retries, fallback caches, or secondary parsers guarding internal states already ruled out at the entry boundary.
- **Redundant Noise**: Commented-out code blocks and narration comments that restate what the next line clearly does.

## 3. Implicit Reachability Surfaces to Check First

Zero matches in a naive single-language text search do **not** prove a symbol or field is dead. Check these surfaces before recommending deletion:

1. **Framework & Scheduling Registries**: Task workers, cron jobs, dependency-injection containers, CLI subcommands, and event handlers wired by name or decorator.
2. **Cross-Service & Generated Schemas**: API models, RPC/IDL definitions, GraphQL types, and generated client code consumed outside the current package or repository.
3. **Dynamic, Plugin & FFI Boundaries**: Plugin manifests, tool schemas, reflection-based dispatch, foreign-function exports, and custom serialization hooks.
4. **Packaging, Build & Ops Entrypoints**: Package manifest scripts/exports, container definitions, task runners, CI workflows, and deployment tooling.
5. **External Public APIs**: Published library exports or versioned endpoints where consumers cannot be migrated in lockstep (confirm deprecation expectations before removal).

## 4. Intentional Archives & Scope Restraint

Not everything unreferenced by runtime code is dead weight:

- **Decision Records & Design Archives**: Architecture decision records, postmortems, and documented records of explored or rejected approaches that keep future contributors from repeating failed experiments.
- **Reference Corpora & Research Assets**: Generated or archived schema definitions, sample payloads, compatibility fixtures, and offline inspection/analysis scripts retained as documentation or regression anchors.
- **Applied Migrations**: Historical schema migration files already applied to deployed environments.
- **Scope Restraint**: Keep cleanup scoped to the requested change. Mention unrelated pre-existing dead code briefly instead of refactoring untouched subsystems without being asked.
