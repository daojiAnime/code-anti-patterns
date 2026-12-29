<!-- COMPILED-REFERENCE: id=blindspot-evidence-trace-gate | kind=authored | origin=authored://references/blindspots/evidence-trace-gate.md | license=MIT | sha256=8a27403164432d27e70edb09429550a58725b4634ab772d7ee42cda2a69c3be0 -->

# Evidence-Backed Input-Trace Gate

## Table of Contents

1. [Evidence & Input-Trace Standard](#1-evidence--input-trace-standard)
2. [Lens 1: External Side Effects & Ambiguous Outcomes](#2-lens-1-external-side-effects--ambiguous-outcomes)
3. [Lens 2: State & Resource Lifecycle Symmetry](#3-lens-2-state--resource-lifecycle-symmetry)
4. [Lens 3: Data Consistency, Resource Pools & Isolation Scope](#4-lens-3-data-consistency-resource-pools--isolation-scope)
5. [Lens 4: Concurrency, Cancellation & Contract Fidelity](#5-lens-4-concurrency-cancellation--contract-fidelity)

---

## 1. Evidence & Input-Trace Standard

Generic warnings like *"this might fail under load"* or *"consider adding more error handling"* generate noise and encourage defensive bloat. Ground every high-severity review finding in concrete evidence:

1. **Concrete Trigger**: Identify a realistic input, fault point, or event interleaving (e.g., a timeout occurring after an outbound write leaves the process).
2. **Propagation Trace**: Follow the actual `file:line` path showing where the condition flows, whether anything catches or normalizes it, and what state changes or leaks.
3. **Affected Invariant**: Name the tangible consequence (duplicate side effect, inconsistent persisted state, exhausted resource pool, or contract mismatch).

If tracing reveals that an upstream boundary or runtime guarantee already prevents the trigger, drop the finding. Choose the simplest remediation that restores the invariant in that codebase.

## 2. Lens 1: External Side Effects & Ambiguous Outcomes

Examine operations that mutate state outside the local transaction boundary (charges, external orders, emails/webhooks, credential or account changes, remote submissions):

- **What to watch for**: Wrapping non-idempotent mutations in generic retry logic, or collapsing post-dispatch timeouts and disconnects into retryable transient errors.
- **Why it matters**: A transport failure after request transmission leaves the remote outcome ambiguous — blind retries risk duplicate side effects.
- **Direction & restraint**: Separate read-only retries from side-effecting writes. Favor durable intent tracking, idempotency keys, or explicit ambiguous-outcome/reconciliation states sized to the operation's real risk; simple idempotent `PUT`/`DELETE` calls or local dev scripts rarely need heavy orchestration.

## 3. Lens 2: State & Resource Lifecycle Symmetry

Examine long-lived sessions, connections, background actors, and multi-stage workflows:

- **Asymmetric Acquisition / Teardown**: Resources opened on start, retry, or handoff that miss ordered cleanup on terminal failure, cancellation, or eviction — or warm resources torn down unnecessarily during brief pauses when reuse is expected.
- **Stale Transient Metadata**: Terminal or healthy active states retaining outdated retry reasons, error flags, or expiry timestamps from an earlier transient failure.
- **Fragile State Modeling**: Mutually exclusive phases encoded as multiple loose booleans and nullable fields when an explicit state representation (enum, tagged union, or clear state table) would make invalid combinations unrepresentable.

## 4. Lens 3: Data Consistency, Resource Pools & Isolation Scope

Examine persistence updates, connection/thread usage, and multi-scope data access:

- **Partial / Split-Brain Updates**: Coupled records (such as entity status and an associated ledger or job row) updated across separate uncommitted transactions where a mid-way crash leaves contradictory views.
- **Pool & Resource Starvation**: Fanning out concurrent queries or handles inside a single request/task when sequential or batched access avoids deadlocking a bounded pool under burst load.
- **Missing Scope Predicates**: Queries or mutations on shared/multi-tenant stores that omit ownership or tenant scoping, or silently fall back to process-global memory when a scoped lookup misses.

## 5. Lens 4: Concurrency, Cancellation & Contract Fidelity

Examine async tasks, concurrent services, and wire/protocol boundaries:

- **Swallowed Cancellation**: Catching base/cancellation exceptions during cleanup without propagating them, stalling graceful shutdown.
- **Blocking or Nested Runtimes**: Running synchronous I/O, heavy CPU work, or nested blocking waits directly on an event-loop thread, or holding synchronous locks across suspension points (`.await`).
- **Unbounded Growth**: Creating unpooled clients per call or storing per-session entries in unbounded maps without lifecycle eviction or capacity limits.
- **Contract / Wire Fidelity**: Emitting extra messages, altered headers, or synthetic fallback payloads that diverge from the authoritative protocol, API specification, or captured trace.
