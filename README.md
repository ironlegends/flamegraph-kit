<a href="https://ironlegends.github.io/flamegraph-kit/">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="assets/cover.png">
    <img src="assets/cover.gif" width="100%" alt="Flamegraph Kit. Replacing repeated product searches with a price index cut the time for 10,000 sales reports from 5.048 to 1.994 seconds. Open the interactive flame graph.">
  </picture>
</a>

# Flamegraph Kit

Find the part of your code that slows people down. Flamegraph Kit guides your coding assistant through tracing the problem, testing a change and checking that the result is still correct.

**[Explore the 3D flame graph](https://ironlegends.github.io/flamegraph-kit/)** · [Install](#get-started) · [Measured results](#time-saved-in-10000-runs) · [Full report](https://ironlegends.github.io/flamegraph-kit/report.html)

## Find the bottleneck

One sales report needs **900 prices**. The original code searched the product list for every item. In the graph, follow **Price orders** up to **Product search**. Each block sits above the function that called it. A wider block means more of the recorded work happened there.

Switch to **After**. The report builds one price index and reuses it for all 900 items. The search block disappears. Both versions produced identical reports.

**3.05 seconds saved over 10,000 reports.** [See the code and measurements](examples/sales/)

## Get started

```sh
npx skills add ironlegends/flamegraph-kit -g
```

Choose your coding assistant and the seven modules. Try this prompt in a new chat.

> Use Flamegraph Kit to find what’s slowing down my app. Show me where it happens and what you’d change first.

[Choose another install method](https://ironlegends.github.io/flamegraph-kit/#install) · [Install from a checkout, update or uninstall](docs/install.md) · [Releases](https://github.com/ironlegends/flamegraph-kit/releases)

## Time saved in 10,000 runs

Each row measures the same task before and after one change. **Lower time is better.**

| Task | Before | After | Saved | What changed |
| :--- | ---: | ---: | ---: | :--- |
| [Search a list](skills/flamegraph-benchmark/references/examples.md) | 27.512 s | 0.315 s | **27.20 s** | An index sped up 256 searches but exceeded the memory limit. |
| [Save a file](examples/record_io.py) | 5.839 s | 2.742 s | **3.10 s** | Grouping records reduced 4,096 writes to 32. |
| [Count events](examples/events.cjs) | 3.470 s | 0.876 s | **2.59 s** | Reading each event once gave the same four totals. |

**The biggest gain failed a check.** The list index used 164,136 bytes at peak in a [separate memory test](examples/batch.json). With a 128 KiB limit, keep the original search.

These are separate synthetic workloads. Savings use the unrounded totals for 10,000 runs per version. [Recorded times](examples/volume.json) · [Repeat the experiments](examples/README.md) · [Inspect all five trials and trade-offs](https://ironlegends.github.io/flamegraph-kit/report.html)

## How it works

Start with [flamegraph](skills/flamegraph/SKILL.md) for the full investigation, or use a single step.

| Question | Step |
| :--- | :--- |
| Where does the time go? | [Profile](skills/flamegraph-profile/SKILL.md) the slow operation and map the calls. |
| What should we fix first? | [Prioritize](skills/flamegraph-prioritize/SKILL.md) the changes that could save users the most time. |
| Which change helped? | [Optimize](skills/flamegraph-optimize/SKILL.md) one thing at a time and check the output. |
| Is the improvement repeatable? | [Benchmark](skills/flamegraph-benchmark/SKILL.md) both versions on the same inputs. |
| Did anything get worse? | [Check regressions](skills/flamegraph-regression/SKILL.md) in slow requests, memory use and other limits. |
| Should we ship it? | [Report](skills/flamegraph-report/SKILL.md) the gains, costs and reasons for the decision. |

Investigate independent parts in parallel. On shared hardware, time one change at a time. Then compare the combined result with the original.

## Run the example

<details>
<summary>Make a flame graph and test a memory limit locally</summary>

From a fresh checkout with Python 3.10 or newer, capture a sample workload and render its time by function.

```sh
python kit.py profile --input skills/flamegraph-profile/examples/workload.json --out run
python kit.py render run/wall.folded --unit "elapsed ns" --out run/wall.svg
```

Open `run/wall.svg`. For your own code, [choose a profiler](skills/flamegraph-profile/references/signals.md) and [import a trace](skills/flamegraph-profile/references/profiling.md). Keep private traces local.

Compare the recorded searches for 256 keys and one key, then open `run/report.html`.

```sh
python kit.py compare examples/batch.json > run/batch.json
python kit.py compare examples/tiny.json > run/tiny.json
python kit.py report run/batch.json run/tiny.json --out run/report.html
```

The batch experiment checked that both versions returned the same answers. Apply the memory limit to that result.

```sh
python kit.py check run/batch.json --min-gain 1000 --max-tail 0 --max-peak-bytes 131072 --correct yes
```

Expect **REJECT** and exit code 1. The index exceeds the memory limit. Use `--correct yes` only after verifying the output. [Measurement format](skills/flamegraph-benchmark/references/measurement.md) · [Decision rules](skills/flamegraph-regression/SKILL.md)

</details>

## Project

[Contribute](CONTRIBUTING.md) · [Evaluation results](evals/README.md) · [Security and privacy](SECURITY.md) · [Changelog](CHANGELOG.md) · [MIT license](LICENSE)
