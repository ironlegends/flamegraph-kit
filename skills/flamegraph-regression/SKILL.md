---
name: flamegraph-regression
description: Use when deciding whether a measured change preserves behavior and meets explicit latency, throughput, tail and memory budgets, or when investigating a regression.
---

# Check the performance budget

Start with the predeclared thresholds and the contract tests. Check the actual diff, revisions, load, cache state, equivalence results, errors, censored requests and excluded paths. Reproduce suspicious results on A as well as B. A changed contract or failed required check blocks adoption. Keep the failed trials.

The [gate](scripts/gate.py) screens one trusted summary from Flamegraph Kit's paired comparator. Thresholds are **absolute amounts in the summary's own units**. Convert percentage budgets first. A 5% p95 allowance from 200 ms is 10 ms. Use Python 3.10+ from this skill directory.

```sh
python -I -B scripts/gate.py summary.json --min-gain 2 --max-tail 1 --correct unknown
```

- `--correct` is `unknown` by default. Set `yes` only after verifying equivalence. Use `no` for a regression.
- `--min-gain` is the smallest useful p50 improvement. The whole interval must support it and exclude zero.
- `--max-tail` is the largest tolerated p95 degradation. Check that p95 is the meaningful tail. For throughput, lower percentiles may be more important and need their own check.
- `--max-peak-bytes` compares the optional candidate `peak_bytes.B` to a ceiling. Validate scope first. A traced allocation peak is different from resident memory.

Exit 0 means PASS for the supplied metrics. Exit 1 means REJECT for a breach, 2 means invalid input and 3 means HOLD for missing or inconclusive evidence. A numerical pass cannot authorize a release. Missing external checks, hidden failures or biased trials still require a hold. Require each critical workload to pass independently.

If the cause is uncertain, repeat an A/A control and a balanced A/B trial in a fresh window. Investigate small cases, cold starts and tail events independently. For a confirmed failure revert only the owned change through the project's authorized procedure. Re-measure the affected guardrail and restore the full test suite.
