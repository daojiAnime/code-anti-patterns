<!-- COMPILED-REFERENCE: id=blindspot-evidence-trace-gate | kind=authored | origin=authored://references/blindspots/evidence-trace-gate.md | license=MIT | sha256=479ace9d2535778c17914d997e500f1220cd345624c1449ae025cfa985725b3b -->

# Evidence-Backed Input-Trace Gate

## Table of Contents

1. [Falsification Standard — No Speculative Warnings](#1-falsification-standard--no-speculative-warnings)
2. [Probe 1: External Mutations & Unknown Outcomes](#2-probe-1-external-mutations--unknown-outcomes)
3. [Probe 2: State Machine & Session Lifecycle Symmetry](#3-probe-2-state-machine--session-lifecycle-symmetry)
4. [Probe 3: Transaction Atomicity, Pool Safety & Tenant Scope](#4-probe-3-transaction-atomicity-pool-safety--tenant-scope)
5. [Probe 4: Concurrency, Cancellation & Wire Fidelity](#5-probe-4-concurrency-cancellation--wire-fidelity)

---

## 1. Falsification Standard — No Speculative Warnings

Vague review remarks like *"this might be risky under load"* or *"consider adding error handling"* create noise and encourage defensive slop.

Every `Blocker` or `Major` gate finding must supply an **Input-Trace Proof**:

1. **Concrete Trigger**: Specific input value, network failure point, or interleaving event (e.g., *"HTTP read timeout after TCP write completes on `POST /submit`"*).
2. **Code Path Trace**: Exact `file:line` sequence showing how the trigger propagates, which branch catches or masks it, and what state is mutated or leaked.
3. **Violated Invariant**: The concrete broken guarantee (duplicate external charge, split-brain DB status, leaked connection/lock, or protocol desync).

If tracing the code proves an upstream boundary already guarantees the invariant, drop the finding instead of hedging.

## 2. Probe 1: External Mutations & Unknown Outcomes

Audit any operation that mutates external state (payments, orders, bids, account credentials, third-party submissions, webhook dispatches):

- **Blind Retry on Write (`Blocker`)**: Wrapping non-idempotent external writes in generic retry decorators, or mapping network timeouts / connection resets into retryable cooldown states (e.g., masking a post-send timeout as `WAITING_RETRY`).
- **Required Pattern**: Persist intent or an idempotency key before dispatch; when transport fails after bytes leave the process, transition to an explicit `OUTCOME_UNKNOWN` / `RECONCILIATION_REQUIRED` state and verify remote state before re-sending. Keep read-only retry wrappers strictly off write paths.

## 3. Probe 2: State Machine & Session Lifecycle Symmetry

Audit long-lived sessions, connection pools, actors, and multi-stage workflows:

- **Premature or Asymmetric Teardown (`Blocker` / `Major`)**: Tearing down warm sessions during short yields or transient pauses, or failing to run full ordered logout/cleanup on terminal failure, cancellation, or peer eviction.
- **Residual Transient Metadata (`Major`)**: Allowing terminal states (`COMPLETED`, `FAILED`, `CANCELLED`) or active in-progress states to retain stale `retry_reason`, `cooldown_until`, or error banners from an earlier transient attempt.
- **Loose Boolean Soup (`Major`)**: Representing mutually exclusive lifecycle phases with 3+ independent booleans and nullable fields (`is_running`, `is_settling`, `is_failed`, `retry_token`) instead of an explicit tagged union / enum state machine.

## 4. Probe 3: Transaction Atomicity, Pool Safety & Tenant Scope

Audit persistence and multi-tenant data access paths:

- **Split-Brain State Updates (`Blocker`)**: Updating linked entity health/balance and task/ledger records across separate uncommitted transactions where a mid-way crash leaves inconsistent projections.
- **Single-Request Connection Pool Starvation (`Major`)**: Fanning out concurrent ORM/DB queries inside a single HTTP request or worker step (`asyncio.gather` / `Promise.all` acquiring multiple pooled connections simultaneously) when sequential or batched queries prevent pool deadlock under burst load.
- **Unscoped Multi-Tenant Writes/Reads (`Blocker`)**: Missing explicit `tenant_id` / `workspace_id` predicates on `UPDATE`, `DELETE`, or lookup queries, or falling back to process-global in-memory dicts when a tenant store lookup misses.

## 5. Probe 4: Concurrency, Cancellation & Wire Fidelity

Audit async runtimes, high-concurrency daemons, and protocol implementations:

- **Cancellation Swallowing (`Blocker`)**: Catching `BaseException` or `asyncio.CancelledError` without re-raising after cleanup, wedging task shutdown.
- **Runtime Blocking & Nesting (`Blocker` / `Major`)**: Running synchronous I/O, CPU-heavy crypto, or nested `block_on` directly on an async event loop thread instead of delegating through bounded blocking pools; holding a non-async `Mutex` or `RefCell` borrow across `.await`.
- **Unbounded Client & Session Growth (`Major`)**: Instantiating fresh HTTP/TLS clients per request without connection pool bounds (`pool_max_idle_per_host`, `idle_timeout`), or caching per-session state in maps without TTL / max-capacity eviction.
- **Wire & Protocol Drift (`Blocker` in protocol/driver code)**: Emitting extra messages, unaligned headers, or synthetic fallbacks that diverge from authoritative wire captures or RFC/retail state sequences.
