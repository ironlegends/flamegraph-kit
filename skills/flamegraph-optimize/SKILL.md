---
name: flamegraph-optimize
description: Use when a measured bottleneck needs a small, reversible change with equivalent results. Covers hot loops, allocation churn, waits, redundant transfers, contention and cache trade-offs.
---

# Optimize one path

State the exact cost, measurement boundary and symptom. If attribution is missing, collect a trace or use flamegraph-profile first. For build and CI work alone use a workflow specialist such as engineering-optimizer, if available. For an audit stop at the proposed experiment.

1. Identify the smallest reproducible case and a counterexample where the change might hurt. Write a test for the observable invariant before editing. Keep the original revision available.
2. Write a testable prediction in units. For example, if a request spends 4 ms sorting and 196 ms waiting, even free sorting saves at most 4 ms in this serial model. A claim of 10× overall speed needs another explanation.
3. Choose one mechanism, isolate the patch and document the reversal. Respect ownership, permission checks, timeouts and safety constraints. Share no raw traces outside the authorized environment.

| Evidence | Candidate | Cost to test |
| --- | --- | --- |
| Repeated scans of unchanged keys | Build an index per batch | Construction, small batches, peak bytes, duplicates |
| Identical requests on one critical path | Reuse one immutable result | Invalidations, cancellation, changed permissions |
| Many tiny writes | Batch or buffer | Durability and partial failure |
| Long waits on independent I/O | Bound concurrency | Queue saturation, ordering, rate limits and p95 |
| Large transfer | Compress or request only needed fields | CPU, fidelity and callers relying on omitted fields |
| Retained objects after recovery | Release obsolete ownership | Reuse after disposal and churn on the next burst |

For concurrency changes test contention, cancellation, resource limits and shutdown. For cached data change the source between two successful calls. Re-run refusal and failure paths as well as the fast path. A stale answer is a failure even with a perfect median.

Measure A and B in balanced blocks outside the profiler, including startup, adverse inputs and the user journey. Track failures, p50, p95 and the relevant secondary costs. Stop on changed semantics. If a fast path helps only a subset, measure its frequency and break-even point before adding a branch. Re-profile after integration.

Return the patch, evidence for and against, remaining risks, tests run, exact rollback action and a recommendation restricted to this workload. No release follows from a benchmark alone.
