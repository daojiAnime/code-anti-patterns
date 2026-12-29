<!-- COMPILED-REFERENCE: id=blindspot-test-bloat | kind=authored | origin=authored://references/blindspots/test-and-verification-bloat.md | license=MIT | sha256=29192bae5f4779f0f8679f2230a7e1014a44da9db1e0e2c6b7cc31707205217d -->

# Test-Suite Bloat & Verification Theater

## Table of Contents

1. [Mutual-Support Slop (Closed Justification Loops)](#1-mutual-support-slop-closed-justification-loops)
2. [Verification Theater](#2-verification-theater)
3. [Implementation-Locked Mock Chains](#3-implementation-locked-mock-chains)
4. [Test Consolidation Gate](#4-test-consolidation-gate)
5. [Hard Exemptions — Tests You Must Preserve](#5-hard-exemptions--tests-you-must-preserve)

---

## 1. Mutual-Support Slop (Closed Justification Loops)

Repeated AI implementation and bug-fix cycles frequently leave behind a speculative fallback branch in production code paired with unit tests written solely to exercise that branch. Coverage tools and linters report both as "active," yet neither serves any real caller or domain contract.

- **Detection**: Trace from the test assertion → production branch → external caller, API contract, or persistence invariant. If the only caller of a compatibility shim or fallback path is its dedicated unit test, classify the entire pair (`production branch + dedicated test + single-use fixture`) as a closed justification loop.
- **Root-Cause Fix**: Delete the speculative production branch and its dedicated test together after verifying git history and cross-stack callers.

## 2. Verification Theater

Verification theater occurs when a check appears to validate correctness while sharing the exact same data source and failure domain as the code under test.

- **Tautological Assertions**: Mocking a repository or service method to return `X`, invoking a thin pass-through wrapper, and asserting the output equals `X` (or asserting `mock.assert_called_once()` without verifying observable state transitions).
- **Self-Referential Receipts**: Computing a hash, summary, or envelope using the same in-memory helper in both producer and test oracle, proving only that `f(x) == f(x)`.
- **Weak Existence Checks**: Asserting `result is not None`, `len(items) >= 0`, or `"error" not in str(resp)` instead of asserting the exact domain state, status code, or persisted record.
- **Root-Cause Fix**: Replace mock-echo assertions with typed in-memory fakes or boundary contract assertions that fail deterministically when business logic breaks.

## 3. Implementation-Locked Mock Chains

Deeply nested `MagicMock` / `AsyncMock` / `jest.mock` chains freeze private call sequences and block legitimate internal refactoring.

```python
# BAD — Coupled to internal private helper order and ORM chaining details
mock_session.execute.return_value.scalars.return_value.first.return_value = fake_row
with patch.object(service, "_normalize_payload", return_value={"ok": True}):
    res = await service.run(ctx)
    service._normalize_payload.assert_called_once()

# GOOD — Exercise real parsing and domain logic against a typed fake boundary
repo = InMemoryAccountRepo(seed=[AccountRecord(id="acc-1", status=Status.ACTIVE)])
res = await UserService(repo=repo).run(OperationInput(account_id="acc-1"))
assert res == OperationResult(status=Status.COMPLETED, updated_count=1)
```

- **Rule**: Mock or fake only true external I/O boundaries (network transports, third-party gateways, system clocks, databases). Never mock private methods of the unit under test.
- **Shared Fakes Over Local Duplicates**: Reuse project-wide typed fakes (`_fakes.py`, test builders) instead of copy-pasting ad-hoc `_DummyCtx` or `_FakePool` classes across test files.
- **Deterministic Time**: Eliminate real `sleep()` calls in unit tests; inject controllable clocks, fake timers, or event barriers.

## 4. Test Consolidation Gate

Before merging or deleting seemingly redundant tests, apply the **Independent Failure Domain Test**:

1. Name the specific production bug each candidate test catches.
2. Ask: *If I delete test B, does surviving test A still go red when that specific bug is introduced?*
   - **Consolidate**: Test A asserts `names == ["alpha", "beta"]`; Test B asserts `len(names) == 2` and `bool(names) is True` on the same fixture. Test A strictly dominates Test B.
   - **Preserve**: Endpoint `/bid` and Endpoint `/list` both reject negative prices via a shared validator. Because either route handler could independently omit the validator call, both entrypoints require a boundary test (while trimming duplicate invalid-price permutations inside each route).

## 5. Hard Exemptions — Tests You Must Preserve

Never apply generic test deduplication to the following high-value suites:

- **Protocol & Binary Golden Vectors**: Packet captures, byte-level serialization frames, bitflag edge cases (e.g., sequence wrap-around, ACK/NAK bitmasks, cipher test vectors), and parser corpus regressions. Ten visually similar byte-array tests often guard ten distinct wire flags.
- **Idempotency & Unknown-Outcome Matrices**: Tests distinguishing single-dispatch external writes (`OUTCOME_UNKNOWN` on timeout, no blind retry) from retryable read probes.
- **Lifecycle & Teardown Boundaries**: State-machine matrix tests verifying which intermediate yields keep sessions alive versus which terminal states trigger full teardown.
- **Concurrency & Circuit-Breaker Stress Suites**: High-concurrency storm, backpressure, lock-contention, and ramp-up tests purposefully exercising race windows.
