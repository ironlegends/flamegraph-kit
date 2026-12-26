# Measurement and decisions

## Plan one comparison

Record A and B identifiers, hypothesis, expected affected fraction, fixture and seed, timer, versions, start and stop boundaries, resource limits, smallest useful difference and acceptable losses. Predefine exclusions, failure handling and stopping rule. A baseline with unrelated edits is a different experiment.

- Use representative small, typical, large and adverse cases, including empty, malformed and refused requests. Match offered load, concurrency and response content. A closed loop can hide queueing when the server slows down. For open-loop arrivals, measure from intended arrival and report dropped work.
- Use monotonic high-resolution elapsed time. Batch very short operations if needed and label batch averages. Do not infer single-request p95 from batch averages. Measure throughput at a given load and error rate. Keep CPU time, cycles, memory and bytes as separate series.
- Warm up both variants outside the timer for steady-state trials. For cold starts recreate equivalent state and include initialization. Avoid system-wide cache flushes. Reset mutable data between trials and check for carryover.
- Run adjacent matched A/B blocks, reversing order across blocks. Randomize balanced order when periodic load might align with it. Store block IDs, execution order, all samples, errors, timestamps and load observations. Use independent restarts or longer blocks for correlated observations. Repeat on another window when load shifts. Investigate timeouts as failures. Do not trim them to rescue a result.
- Verify outputs outside timing where possible. Compare values, ordering, errors, freshness, state transitions, persistence, accessibility, permissions and concurrent behavior. Exercise cache invalidation, cancellation and recovery. Keep existing gates intact. Add regression tests for retained behavior. Validate the integrated patch across supported targets and the full user path before generalizing.

## Optional paired comparison

Use Python 3.10+ with the standard library. From the resolved skill directory, run `python -I -B scripts/paired.py measurements.json`. Use a reviewed, bounded, local file. The script executes no benchmark. A minimal input looks like this.

```json
{
  "before": {"revision":"A","scenario":"search-100","platform":"lab-1","mode":"warm","metric":"latency","unit":"ms","better":"lower"},
  "after":  {"revision":"B","scenario":"search-100","platform":"lab-1","mode":"warm","metric":"latency","unit":"ms","better":"lower"},
  "pairs": [
    {"id":"1","order":"AB","a":[8,10],"b":[7,9]},
    {"id":"2","order":"BA","a":[10,12],"b":[8,9]}
  ]
}
```

One file per metric and cohort. Use nonempty strings for labels and unique pair IDs. Use positive finite observations and equal counts within each pair. Use `higher` for throughput. Add environment and fixture fields under both contexts to enforce equality. Only revision may differ. Record A in `a` even when it ran second. Keep legitimate zeros, failures and censored data in a separate suitable analysis. Substituting epsilon or discarding failures distorts the result.

The script checks declared labels and structure. It cannot verify actual conditions, functional parity, completeness, independence or guardrails. Counts, timings and memory from different scopes cannot be combined. Exit 2 denotes invalid input or file access failure. Successful execution only means the numbers were processed.

- Reports pooled median and nearest-rank p95, weighted by observations. Use equal block sizes for equal block weight. Raw delta and its interval always mean **B minus A**, in input units. Positive improvement percentage favors B. For lower-is-better use `100 × (A − B) / A`, reversing the sign for higher-is-better.
- The approximate central 95% percentile interval resamples complete pairs with replacement 2,000 times, seed 17. Each replicate recomputes both pooled quantiles and subtracts them. The script withholds intervals below eight blocks and p95 below eight blocks or 100 observations per side. These are display heuristics. Passing them does not establish precision. For large traces, use the project's statistical tools.
- If order is unbalanced, check for drift. Even balanced trials need scrutiny for thermal throttling, shared load, carryover and correlated blocks. If dependence persists, change the experimental unit. A narrow interval cannot repair a biased design. Confirm selected winners on a fresh run after screening many candidates.
- An interval crossing zero leaves direction unresolved. To claim a useful decrease of at least 2 ms, require the upper delta bound to be at most −2 ms under a defensible design. To rule out a p95 penalty above 1 ms, the upper p95 bound must be at most +1 ms. Equal point estimates alone cannot establish equivalence. Reverse inequalities for higher-is-better metrics.

## Review trade-offs

Check fast path and fallback, startup and resident memory, CPU and battery, throughput and tail, compression and fidelity, cache hit rate and invalidation, parallelism and contention, maintainability and observability. Reject changed semantics or breached hard guardrails. If a soft trade-off needs a product decision, state both costs, affected traffic and the break-even condition.

Example report form:

```text
Scope / A and B / platform / fixture / concurrency / cold or warm
Goal / minimum useful change / budgets / invariant / rollback trigger
Profile signal / attribution limits / ranked recoverable cost / owner
Metric and unit | A | B | B minus A and interval | blocks and N | limits
Equivalence evidence / failures / excluded paths / integrated retest
Verdict / confidence / counterexample / next check / rollback procedure
```

Roll back only the owned change through the project's approved path. Recheck A and the failed guardrail. Keep release actions separate from experimental approval.
