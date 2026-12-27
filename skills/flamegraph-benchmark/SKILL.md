---
name: flamegraph-benchmark
description: Use when designing repeatable performance experiments, measuring a baseline, comparing paired A/B runs, or estimating noise around latency or throughput changes.
---

# Benchmark a candidate

Read [measurement and decisions](references/measurement.md) before collecting observations. Lock the workload, revision pair, unit, direction, useful threshold and secondary budgets first. Separate cold from warm, operating environments and worker counts. Keep failures and timeouts in the evidence. Stop on incompatible runs.

Run unprofiled A/A when noise is unknown. Use adjacent A/B and B/A blocks, with equivalent state and output checks. Avoid competing builds. Plan for enough independent blocks and observations to cover the tail. Record the exact trial order.

From this skill directory, use Python 3.10+ to run the [comparator](scripts/paired.py) on reviewed local JSON. Choose fresh destination paths.

```sh
python -I -B scripts/paired.py measurements.json > summary.json
```

For a demonstration without production data, use the [measured examples](references/examples.md) and [synthetic workload](scripts/workload.py). The `batch` and `tiny` cases exercise identical code with opposite outcomes.

Report p50 and p95, number of pairs, observations per side, signed delta intervals, order and exclusions. Treat missing intervals as unknown. Use the project's own statistical tools for very large datasets or time-correlated experiments. The summary can be passed to flamegraph-regression and flamegraph-report when available.
