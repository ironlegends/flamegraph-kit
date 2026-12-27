# Should each sales report build a price index?

Each report parses 180 synthetic orders, prices 900 line items against 768 unique SKUs and produces CSV in memory. A scans the catalogue for each lookup. B builds a fresh Map inside the timer. Unique SKUs matter because a scan takes the first match and a Map keeps the last.

## Check the recorded run

From the repository root with Node 24 and Python 3.10+ run the following commands.

```sh
node --test examples/sales/sales.test.cjs
python kit.py compare examples/sales/report-aa.json
python kit.py compare examples/sales/report.json
```

On Windows x64 with Node 24.24.0, one report ran at a time. After 100 warmups per method, 10 scan/scan control pairs gave identical medians of 413,800 ns. The main run alternated AB and BA across 100 pairs of 100 calls per side. Each call checked the full CSV against the fixture outside the timer. Zero failures occurred. Both files retain every timed call in nanoseconds.

| Method | Total for 10,000 reports | Median | p95 |
| --- | ---: | ---: | ---: |
| Scan | 5.0480583 s | 417,200 ns | 789,400 ns |
| Index | 1.9944908 s | 161,000 ns | 344,200 ns |

The index saved 3.0535675 s here. It allocates a Map per report. Memory was unmeasured. Keep the scan if fewer lookups erase the gain or the index exceeds your memory budget.

## Repeat locally

Choose a new directory for every run. Run each command separately and keep raw CPU profiles local.

```sh
mkdir trial
node examples/sales/sales.cjs timing trial/report
python kit.py compare trial/report-aa.json
python kit.py compare trial/report.json
node --cpu-prof --cpu-prof-dir=trial --cpu-prof-name=before.cpuprofile --cpu-prof-interval=200 --no-turbo-inlining --no-maglev-inlining examples/sales/sales.cjs before
node --cpu-prof --cpu-prof-dir=trial --cpu-prof-name=after.cpuprofile --cpu-prof-interval=200 --no-turbo-inlining --no-maglev-inlining examples/sales/sales.cjs after
python kit.py import-v8 trial/before.cpuprofile --out trial/before.folded
python kit.py import-v8 trial/after.cpuprofile --out trial/after.folded
```

Each independent CPU capture ran 12,000 reports with a requested 200 µs interval. In [profile.json](profile.json), each node lists scan then index. Width includes descendants and uses the samples under `buildReport` in each capture (8,470 and 5,230). The two regex labels identify whitespace and quote matching by caller. The `totals` array comes from the separate unprofiled timings in seconds.
