[![Flamegraph Kit — Find the cost. Prove the fix.](assets/cover.svg)](https://ironlegends.github.io/flamegraph-kit/)

# Flamegraph Kit

Trace a slow operation to its most expensive calls. Rank the changes worth trying, measure them in pairs and check what got worse.

[Try the interactive example](https://ironlegends.github.io/flamegraph-kit/) · [Open the report](https://ironlegends.github.io/flamegraph-kit/report.html) · [Install guide](docs/install.md) · [Releases](https://github.com/ironlegends/flamegraph-kit/releases)

## Get started

```sh
npx skills add ironlegends/flamegraph-kit -g
```

Select the seven modules and your preferred tools. Start a new session and try a focused request.

> Use flamegraph to investigate slow search. Start with the existing trace. Rank the top two costs by time we could save per request. Keep the code unchanged until we have a baseline.

For native catalogs, an offline installer, updates and removal, see the [installation guide](docs/install.md). You can also run the [command line tools](#run-the-example) directly with Python 3.10+ and its standard library.

For Claude Code, install directly from the catalog.

```text
/plugin install flamegraph-kit --marketplace ironlegends/flamegraph-kit
```

## Five benchmarks, three decisions

A change can save milliseconds on one path and lose time on another. These trials checked the output, median, p95 and the cost of extra memory where measured. The times belong to the code under test.

| Workload | Median before → after | Time change | Result under the example budgets |
| --- | ---: | ---: | --- |
| [Parse 1,024 events](examples/events.json) | 337.30 → 83.75 µs | −75.17% | **Pass** · p95 also fell by 269.6 µs |
| [Write 4,096 records](examples/io-large.json) | 554.70 → 269.65 µs | −51.39% | **Pass** · 4,096 write calls became 32 |
| [Write 16 records](examples/io-small.json) | 12.40 → 11.50 µs | −7.26% | **Hold** · a p95 slowdown remains possible |
| [Look up 256 keys](examples/batch.json) | 4,243.90 → 52.90 µs | −98.75% | **Reject** · traced peak exceeds 128 KiB |
| [Look up one key](examples/tiny.json) | 15.00 → 25.70 µs | +71.33% | **Reject** · rebuilding the index slows the request |

Each row uses 20 paired blocks and 200 calls per method. The example screen requires a gain of at least 0.5 µs at the median, no p95 loss and a 128 KiB traced peak where recorded. The event trial covers latency only.

[Explore the numbers](https://ironlegends.github.io/flamegraph-kit/) · [Reproduce the five trials](examples/README.md) · [Inspect all paired intervals](https://ironlegends.github.io/flamegraph-kit/report.html)

### What changes with volume?

In a [separate 10,000-call run](examples/volume.json), parsing each row once saved **2.593 s**. Indexing saved **27.197 s** across batches and **added 0.115 s** across single lookups. Switch the call count in the interactive example to see how these differences scale at the same rate.

### Where does the time go?

The [CPU profile](docs/events.svg) places 236 of 249 samples in the original event loop. The code parses each row four times. Moving the parse outside the category loop cuts repeated work.

In the separate pipeline below, the sort took 13.53 ms and encoding took 9.31 ms over eight rounds. Start with the sort. The [captured signals](examples/captures) also show CPU time, live allocations and logical I/O.

[![Measured elapsed time in the synthetic pipeline, ranked by frame width](docs/pipeline.svg)](https://ironlegends.github.io/flamegraph-kit/pipeline.svg)

## Start where the evidence leads

Use [flamegraph](skills/flamegraph/SKILL.md) for the whole investigation, or choose a single stage.

| Question | Module | Output |
| --- | --- | --- |
| Where does the work happen? | [flamegraph-profile](skills/flamegraph-profile/SKILL.md) | Weighted call stacks and an SVG flame graph |
| Which cost matters most? | [flamegraph-prioritize](skills/flamegraph-prioritize/SKILL.md) | Ranked savings with volume and assumptions |
| What change can we isolate? | [flamegraph-optimize](skills/flamegraph-optimize/SKILL.md) | Reversible experiments and correctness checks |
| Did it help? | [flamegraph-benchmark](skills/flamegraph-benchmark/SKILL.md) | Paired observations, medians, tails and uncertainty |
| Did anything break? | [flamegraph-regression](skills/flamegraph-regression/SKILL.md) | Pass, hold or reject against explicit budgets |
| What should we ship? | [flamegraph-report](skills/flamegraph-report/SKILL.md) | Offline HTML comparison across workloads |

Parallelize independent investigations. Measure competing changes one at a time on shared hardware. Recheck the combined result against the original baseline.

## Run the example

From a [release checkout](https://github.com/ironlegends/flamegraph-kit/releases/latest), choose fresh output paths. First, profile a bounded synthetic pipeline and render elapsed time.

```sh
python kit.py profile --input skills/flamegraph-profile/examples/workload.json --out run
python kit.py render run/wall.folded --unit "elapsed ns" --out run/wall.svg
```

For your own application, [choose a profiler](skills/flamegraph-profile/references/signals.md) and [import folded stacks or a V8 CPU profile](skills/flamegraph-profile/references/profiling.md). Keep private traces local. A wide frame shows weight in the selected metric. Confirm it lies on the path users wait for.

Next, reproduce the last two rows from the recorded membership experiments.

```sh
python kit.py compare examples/batch.json > run/batch.json
python kit.py compare examples/tiny.json > run/tiny.json
python kit.py report run/batch.json run/tiny.json --out run/report.html
```

Open `run/report.html`. To rerun the benchmark, use `python kit.py measure batch` or `python kit.py measure tiny` and save the JSON separately. [Check the input format](skills/flamegraph-benchmark/references/measurement.md) before bringing your own measurements.

### Try a budget that fails

The membership benchmark checks each output. For its batch result, ask for a median gain of at least 1,000 ns, no p95 loss and a peak up to 131,072 bytes.

```sh
python kit.py check run/batch.json --min-gain 1000 --max-tail 0 --max-peak-bytes 131072 --correct yes
```

Expected result **REJECT**, exit 1. The allocation peak exceeds the limit. Use `--correct yes` only with verified equivalence. The [decision rules](skills/flamegraph-regression/SKILL.md) also distinguish inconclusive evidence from invalid input.

## Project

[Contribute](CONTRIBUTING.md) · [Evaluation results](evals/README.md) · [Security and privacy](SECURITY.md) · [Changelog](CHANGELOG.md) · [MIT license](LICENSE)
