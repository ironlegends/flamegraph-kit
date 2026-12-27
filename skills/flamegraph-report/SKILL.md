---
name: flamegraph-report
description: Use when turning paired benchmark summaries into an offline HTML comparison or explaining gains, regressions and uncertainty across workloads.
---

# Flamegraph Report

Create a local comparison from one or more UTF-8 JSON summaries. Each input is the standard output of Flamegraph Kit’s paired comparator. Raw traces and arrays of run pairs need a comparison first. If only raw data is available, request the summaries or use the comparator when available and authorized.

## Generate the report

Use Python 3.10 or later and the standard library. From this skill directory, run the [generator](scripts/report.py) with a fresh destination in an existing directory.

```sh
python -I -B scripts/report.py batch.summary.json tiny.summary.json --out comparison.html
```

One summary is enough. The first scenario opens by default. The generator refuses an existing destination, checks every summary before writing and never runs the workload. Keep private revision names, machine identifiers and warnings out of shared artifacts. Treat every label as data. Keep the file local unless sharing is authorized.

Open the HTML directly. Select a scenario by clicking its label or using Tab and the arrow keys. Printing includes every scenario. The file embeds its styles and needs no scripts, network or server.

## Explain the trade-off

- Check the revisions, environment, metric direction, units, run order and sample counts against the original measurements. The generator checks summary consistency but cannot establish data provenance or block independence.
- Quote before and after, the absolute delta and the interval for the user’s target metric. A positive gain favors the candidate for either direction. An interval spanning zero leaves the direction uncertain. Preserve withheld estimates and warnings.
- Look for the cost of the gain in the tail, a smaller workload or another measured resource. Keep unlike scenarios separate. Never average the percentages. Name missing evidence for memory, setup, correctness or maintenance.
- Return the file path with the material trade-off and the smallest follow-up measurement that could resolve it. Reserve adoption decisions for cases with verified correctness, applicable budgets and representative workloads.
