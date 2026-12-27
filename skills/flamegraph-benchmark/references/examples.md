# A faster batch, a slower single lookup

The workload filters integer queries against 4,096 keys and preserves query order and duplicates. A scans a list. B builds a set inside **each** measured call and probes it. Key construction and output checking are outside timing. The tiny workload queries the last key once. The batch contains 256 deterministic mixed hits and misses.

Run from this skill's directory in a disposable copy, or substitute absolute paths and write to fresh files in a scratch directory. Use Python 3.10+.

```sh
python -I -B scripts/workload.py batch --profile
python -I -B scripts/workload.py batch > batch.json
python -I -B scripts/paired.py batch.json
python -I -B scripts/workload.py tiny > tiny.json
python -I -B scripts/paired.py tiny.json
```

The separate cProfile pass attributes calls to `scan` and `indexed`. The benchmark runs ten warmups per method, then twenty alternating AB/BA blocks of ten observations per side with `perf_counter_ns`. It checks each result against the known integer range. Eleven separate tracemalloc trials per method measure the median peak of traced Python allocations during one call, including harness overhead. This excludes prebuilt inputs and native process memory.

## Observed results

Windows 11 x64, Intel Core i5-14600K, CPython 3.13.17, one process, 200 timed calls per side for each case. Raw observations are in the repository's `examples` directory. Results vary across machines.

| Workload | A p50 | B p50 | A p95 | B p95 | B − A p50 interval | A / B peak bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Batch, µs | 4,243.9 | 52.9 | 6,036.5 | 78.6 | −4,833.8 to −3,223.95 | 1,276 / 164,136 |
| Tiny, µs | 15.0 | 25.7 | 15.6 | 30.2 | +10.6 to +10.9 | 124 / 164,136 |

The batch median fell 98.75%. The single lookup median **rose 71.33%**. The set trades repeated scans for up-front work and a higher peak. An illustrative 128 KiB limit on traced per-call peak rejects B in both workloads. With a larger budget, measure the real batch distribution, concurrency, end-to-end latency and sustained memory before choosing a threshold. Reusing a set across calls would require a separate lifetime and invalidation experiment.

The intervals use paired blocks in a single process. Adjacent blocks may share state and load. These are exploratory results. Do not project them onto other programs.

## Estimate a ceiling before delegating

Suppose sorting consumes 80% of 5 ms CPU in a 200 ms request, all serial on the critical path. A tenfold faster sort saves at most 3.6 ms under those assumptions. At 12,000 requests a day that is 43.2 cumulative seconds. Removing 12 ms of measured blocking I/O on 10,000 eligible requests offers 120 cumulative seconds. Prioritize validating the I/O path if evidence and risk are similar. Neither estimate measures host savings or actual elapsed time per day.
