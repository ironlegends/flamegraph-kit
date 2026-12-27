# Reproduce the measurements

Run from the repository root. Use a fresh output directory and keep one benchmark active at a time. The recorded examples use synthetic inputs. They contain no production traces.

For the [interactive flame graph](https://ironlegends.github.io/flamegraph-kit/), see the [sales report example](sales/). Its two CPU captures show where the work went. A separate run timed 10,000 reports per version. To refresh the site data from these results and the three examples in `volume.json`, run `node scripts/site-data.cjs`.

## Capture and rank

[The pipeline](../skills/flamegraph-profile/scripts/profile_workload.py) generates, sorts and encodes 20,000 integers. It then writes and reads them back. Over eight rounds the timed phases took 30.1043 ms. Sorted by [elapsed time](captures/wall.txt), the first investigation would be the sort.

| Phase | Elapsed, all rounds |
| --- | ---: |
| Sort | 13.5332 ms |
| Encode | 9.3091 ms |
| Generate | 6.8069 ms |
| Write | 0.2339 ms |
| Read | 0.2212 ms |

[View the graph](../docs/pipeline.svg). The [CPU clock](captures/cpu.txt) recorded only two 15.625 ms ticks and cannot distinguish the fastest phases. The [read and write counters](captures/io.txt) cover 2,560,000 logical bytes. A separate [allocation snapshot](captures/memory.txt) retained 1,132,961 traced bytes at the checkpoint. [Scope and exclusions](../skills/flamegraph-profile/references/profiling.md) matter when interpreting these [totals](captures/pipeline.json).

## Profile a running program

[The event aggregator](events.cjs) reads 1,024 JSON records and sums four categories. The baseline parses each row for each category. The candidate parses once per row. The [V8 capture](captures/events.txt) puts 236 of 249 samples in `repeated`. Inspect the [CPU flame graph](../docs/events.svg) and look at the loop before deciding what to change. One frame cannot separate parsing from the surrounding work.

With Node 22+ and Python 3.10+, use a new directory called `run`. The commands below start with a fresh synthetic pipeline capture.

```sh
python kit.py profile --input skills/flamegraph-profile/examples/workload.json --out run
node --test examples/events.test.cjs
node --cpu-prof --cpu-prof-dir=run --cpu-prof-name=events.cpuprofile examples/events.cjs profile
python kit.py import-v8 run/events.cpuprofile --out run/events.folded
python kit.py render run/events.folded --out run/events.svg --unit samples
node examples/events.cjs > run/events.json
```

The CPU pass runs the original aggregator 1,000 times, including output checks. Timings come from a separate unprofiled run. A fixture with known category totals checks every result. In the recorded trial the median fell from 337.30 to 83.75 µs. The p95 fell from 386.40 to 116.80 µs. No memory trial was run for this case.

## Isolate the other changes

The [file writer](record_io.py) writes fixed 64-byte records to a private buffered file. Combining up to 128 records reduces Python write calls from 4,096 to 32 for 256 KiB and from 16 to 1 for 1 KiB. File creation, reset, exact readback and close are outside the timer. Each timing includes flush with an 8 KiB buffer. The benchmark makes no durability or physical disk claim. The larger input raises the median traced peak from 388 to 19,553 bytes.

The [membership experiment](../skills/flamegraph-benchmark/references/examples.md) trades scanning for a temporary set. The tiny case catches a regression. Reusing a persistent set would change the freshness contract.

```sh
python examples/record_io.py large > run/io-large.json
python examples/record_io.py small > run/io-small.json
python kit.py measure batch > run/batch.json
python kit.py measure tiny > run/tiny.json
```

Assign each investigation its own fixture and source files. Independent reviewers can inspect the event loop, file buffering and index lifetime in parallel. Serialize timings. These workloads cover separate operations. Never add their gains to claim an integrated speedup.

## Decide and report

Each recorded latency comparison uses 10 warmups per method, then 20 alternating AB/BA blocks with 10 observations per side. Memory trials use the median of 11 separate traced peaks when present. Use the following commands to reproduce the [published report](../docs/report.html). Substitute `run/` for `examples/` to study your own runs.

```sh
python kit.py compare examples/events.json > run/events-summary.json
python kit.py compare examples/io-large.json > run/large-summary.json
python kit.py compare examples/io-small.json > run/small-summary.json
python kit.py compare examples/batch.json > run/batch-summary.json
python kit.py compare examples/tiny.json > run/tiny-summary.json
python kit.py report run/events-summary.json run/large-summary.json run/small-summary.json run/batch-summary.json run/tiny-summary.json --out run/five.html
python kit.py check run/small-summary.json --min-gain 500 --max-tail 0 --max-peak-bytes 131072 --correct yes
```

The last command exits 3. The small write's p95 change interval spans −13.4 to +52.2 µs. With no tail loss allowed, repeat under controlled load. The budget is an illustrative screen applied to existing data. For a deployment decision, choose your thresholds first and collect fresh evidence.

## Measure volume separately

```sh
python -I -B examples/volume.py > run/volume.json
```

[The volume run](volume.json) records the sum of individual elapsed times for 100 calls in each of 100 balanced blocks per method per workload. The same output checks run outside the timers. The ten warmups per method are excluded. Timed calls exclude verification, setup outside the operation and unrelated work. Use the paired latency trials for percentiles. The block totals cannot recover per-call tails.

On the small write workload, the slowest 100-call blocks reached 659.1 ms and 640.6 ms. Both are included. The volume totals are sensitive to these stalls.

For another count N, multiply the difference between the two measured totals by N / 10,000. This assumes the same workload and mean cost per call. Cumulative operation time does not measure end-to-end time saved by one person. Concurrency, contention, hardware, buffering and traffic mix can change the result.
