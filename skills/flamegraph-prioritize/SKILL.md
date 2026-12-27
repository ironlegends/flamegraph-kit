---
name: flamegraph-prioritize
description: Use when ranking runtime hotspots, checking an ambitious speedup claim, or estimating recoverable time from affected workload volume and critical-path evidence.
---

# Rank recoverable costs

Choose an objective and a time window. Record observed mean time on the critical path, eligible calls in that window, expected local speedup, attribution quality, effort, risk and a counterexample for each candidate. Mark assumed volumes and factors explicitly. For missing evidence, prioritize the cheapest discriminating measurement.

The fastest removable cost may be a wait. CPU share alone cannot identify end-to-end impact. For a serial fraction f and local speedup s, the estimated total speedup is `1 / (1 − f + f / s)`. Check assumptions about overlap, queueing and throughput under load.

From this skill directory, run `python -I -B scripts/rank.py opportunities.json` with a reviewed UTF-8 array.

```json
[
  {"name":"sort","critical_ms":4,"calls":12000,"speedup":10},
  {"name":"fetch","critical_ms":24,"calls":10000,"speedup":2}
]
```

[The calculator](scripts/rank.py) returns saved milliseconds per call and cumulative seconds sorted by potential benefit. The example gives 120 seconds for fetch and 43.2 for sort. It assumes nonnegative mean costs and call counts and a speedup above one. Use measured means or totals, never percentiles, for aggregate claims.

Keep CPU-seconds, user delay, physical bytes and money separate. Do not sum overlapping paths. Recheck which costs remain after each integrated improvement. With similar projected benefit, prefer stronger evidence, smaller blast radius and cheaper reversal. If the plausible gain falls below the useful threshold, stop.

Return a short ordered list with owner, evidence, maximum plausible gain, risk, next experiment and stopping rule. Distinguish estimates from measurements.
