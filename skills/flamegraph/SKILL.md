---
name: flamegraph
description: Use when profiling slow application code, interpreting flame graphs, prioritizing runtime hotspots, or validating latency, throughput, CPU, memory, allocation, disk or network trade-offs. Includes performance regressions and parallel optimization experiments. For build, test or CI speed alone, prefer engineering-optimizer when available.
---

# Flamegraph Kit

Optimize the critical path under a stated workload. A target such as “10×” is a hypothesis. Accept a smaller useful gain, a rejection, or insufficient evidence.

## Define the experiment

1. Establish scope, allowed actions, baseline revision, resource and time budget, affected users and rollback. For an audit, return evidence and a plan without changing the product. Keep private traces local. Use disposable inputs. Do not infer permission to install, elevate, publish, deploy, or touch live services.
2. Choose one primary metric with units, direction and smallest useful change. Set guardrails **before** seeing B, including correctness, p95 or deadline, resource ceilings and acceptable operational cost. If thresholds are missing, state assumptions and keep recommendations conditional.
3. Freeze fixture, seed, build flags, hardware, OS, versions, concurrency, arrival pattern and cache state. Separate cold, warm, idle, burst and recovery. Capture a representative end-to-end baseline and a repeat of A against A to assess noise when needed.

## Locate and rank

Use flamegraph-profile when available to select a capture tool, render stacks and inspect weights. Use flamegraph-prioritize to check the ranking. Without them, sample the owned process with matching symbols and verify inclusive and exclusive costs against the source. Pair sampled stacks with request traces, counters and a baseline outside the profiler. Verify symbols and attribution. A wide CPU frame may be irrelevant to elapsed time.

Estimate per-call savings on the critical path as `affected time × (1 − 1/local speedup)`. If the serial fraction is f, the estimated overall speedup is `1 / (1 − f + f/local speedup)`. State assumptions. Revisit queueing and contention under load.

Rank candidates by recoverable cost × eligible volume, then evidence quality, risk, effort and reversibility. Keep milliseconds, CPU-seconds, bytes and money separate. Use means or totals for aggregate estimates. Never multiply a p95 into a daily total or add overlapping gains. A daily projection needs an observed or explicitly assumed volume.

## Run independent work

Give each worker a distinct question, owned files, isolated state, base revision, budget, invariant, benchmark and stop condition. Parallelize analysis and independent patches. Serialize measurements on shared resources, including competing builds. If no workers are available, keep the same isolation and run sequentially.

Example assignment: “Find one removable cost in this path. Try to disprove the expected gain. Return a minimal reversible change if authorized, an equivalence check, raw observations and the losing cases. Stop if the shared contract must change.”

One coordinator resolves overlaps, checks each candidate against A, then measures the integrated result against the original A. Re-profile to find displaced costs. Stop when the goal or budget is reached, or remaining gains cannot justify risk.

## Decide and report

Use flamegraph-optimize for an authorized change, flamegraph-benchmark for paired trials, flamegraph-regression for explicit budgets and flamegraph-report for an offline comparison. Load only the stages needed. If used alone, alternate adjacent A/B and B/A blocks under equivalent conditions, keep failures, check outputs and resample complete independent pairs. Require the interval to support a useful gain and stay inside the p95 budget. A faster median cannot cancel a breached tail limit.

| Evidence | Decision |
| --- | --- |
| Incorrect output, weaker checks or breached hard budget | Reject or roll back the candidate |
| Mismatched conditions, missing checks, noisy tail or uncertain material gain | Hold the claim and name the discriminating test |
| Reproducible useful gain, equivalent behavior and all guardrails met | Recommend within the tested scope |

Report revision, environment, workload, coverage, profile evidence, ranked opportunities, A/B raw units, sample and block counts, uncertainty, guardrail outcomes, integrated result, remaining risks and rollback trigger. Separate observed results, estimates and unknowns. State which checks ran, including exclusions. Preserve evidence, release task-owned resources and respect project review rules.
