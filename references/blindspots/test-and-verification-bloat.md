<!-- COMPILED-REFERENCE: id=blindspot-test-bloat | kind=authored | origin=authored://references/blindspots/test-and-verification-bloat.md | license=MIT | sha256=2d7185905f71daae98a8815b65cdd90789f096647d96864673491f8b3263fa79 -->

# Test-Suite Bloat & Verification Theater

## Table of Contents

1. [Mutual-Support Slop (Closed Justification Loops)](#1-mutual-support-slop-closed-justification-loops)
2. [Verification Theater](#2-verification-theater)
3. [Fragile Implementation-Coupled Mocks](#3-fragile-implementation-coupled-mocks)
4. [Independent Failure-Domain Evaluation](#4-independent-failure-domain-evaluation)
5. [Intentional Suites Where Repetition Earns Its Keep](#5-intentional-suites-where-repetition-earns-its-keep)

---

## 1. Mutual-Support Slop (Closed Justification Loops)

Repeated AI implementation and fix cycles often leave behind a speculative fallback branch paired with unit tests written solely to exercise that branch. Coverage metrics report both as active even though neither protects a real caller or contract.

- **Diagnostic Lens**: Trace from the test assertion to the production branch and onward to a real caller, public API, or domain invariant. If a compatibility shim or fallback exists only to satisfy its dedicated test, the pair forms a closed justification loop.
- **Judgment & Direction**: When git history and cross-module callers confirm the branch is unused, remove the speculative branch, its dedicated tests, and single-use fixtures together. When uncertainty remains about an external contract, preserve the test and surface the question rather than deleting silently.

## 2. Verification Theater

Verification theater occurs when a check looks reassuring while sharing the exact same assumptions, helpers, or failure domain as the code under test.

- **Tautological Echoes**: Stubbing a dependency to return `X`, running a thin wrapper, and asserting `X` comes back — or asserting only that a mock was called without checking observable outcomes.
- **Self-Referential Oracles**: Recomputing expected output, digests, or summaries with the same internal helper used by production code, proving only consistency with itself.
- **Weak Existence Checks**: Checking only that a value is non-null, a collection is non-negative in length, or a serialized message omits a generic word, instead of checking the meaningful state transition or rejection reason.
- **When It Is Legitimate**: Smoke tests and contract-wiring tests intentionally assert coarse reachability ("app boots", "route responds 200"). Keep them labeled as smoke checks rather than treating them as behavioral proof.

## 3. Fragile Implementation-Coupled Mocks

Deeply chained mocks or patches targeting private methods freeze internal structure and break harmless refactors without catching real bugs.

```python
# Fragile — locks onto internal chaining and a private helper name
mock_store.query.return_value.filter.return_value.first.return_value = row
with patch.object(service, "_normalize", return_value=normalized):
    result = await service.execute(request)
    service._normalize.assert_called_once()

# Stronger direction — exercise real logic against a boundary fake
gateway = FakePaymentGateway(behavior=ChargeResult.APPROVED)
result = await OrderService(gateway=gateway).place(order_request)
assert result.status == OrderStatus.CONFIRMED
```

- **Judgment & Direction**: Prefer faking true external I/O boundaries (network transports, third-party services, clocks, persistence) and reusing existing project test helpers where convenient. Choose lightweight inline mocks when they are genuinely clearer for a narrow interaction; avoid building heavy mock frameworks for simple unit tests.
- **Time Control**: Flag real wall-clock sleeps in unit tests only when they slow suites or introduce flakiness; prefer injectable clocks, fake timers, or synchronization primitives when practical.

## 4. Independent Failure-Domain Evaluation

Before merging or pruning tests that look similar, evaluate whether they protect independent failure modes:

1. Name the concrete mistake each test would catch.
2. Ask: *If test B is removed, does surviving test A still fail when that mistake happens through the same entrypoint?*
   - **Consolidation candidate**: Test A asserts an exact ordered list `["alpha", "beta"]`, while test B asserts only length `2` or non-emptiness on the same fixture.
   - **Keep separate**: Two independent API routes (for instance, creating an order and updating a price) both rely on the same shared validator. Either route can accidentally drop the validator call independently, so keeping a boundary test on each entrypoint is sound.

## 5. Intentional Suites Where Repetition Earns Its Keep

Exercise strong restraint before deduplicating these suites — visually similar cases frequently guard distinct invariants:

- **Protocol & Binary Test Vectors**: Wire frames, serialization round-trips, bitflag combinations, encoding edge cases, and parser regression corpora where each seemingly repetitive vector pins a distinct edge condition.
- **Idempotency & Ambiguous-Failure Matrices**: Tests distinguishing non-idempotent side-effect handling on ambiguous failures from retryable read operations.
- **Lifecycle Transition Tables**: Matrices verifying which intermediate states preserve active resources versus which terminal transitions trigger teardown.
- **Concurrency & Resilience Stress Suites**: Contention, backpressure, rate-limit, and race-window tests whose timing, scale, or repetition is the property under test.
