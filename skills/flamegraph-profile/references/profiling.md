# Capture and import

All relative paths start in the skill directory. Choose a private writable working area for the outputs. Use absolute output paths if the skill directory is read-only. The scripts require Python 3.10+ and use the standard library.

## Import an application profile

Use an existing export when possible. The renderer reads UTF-8 folded stacks. Each line lists callers from root to leaf, separated by semicolons, followed by whitespace and a positive integer weight. Emit the weight at the point where the observation ends. Exporting every cumulative parent value would count work twice.

```text
request;lookup 20
request;lookup;decode 50
request;write 30
```

Here lookup accounts for 70 of 100 observations, including 50 in decode. Duplicate stacks add together. Horizontal position groups related calls. Color separates frames visually. A narrow frame may have space only for a tooltip.

```sh
python -I -B scripts/flamegraph.py stacks.folded --out graph.svg --unit samples
```

The default unit is samples. Supply the actual unit for other weights. Use separate files for different events. Compare each total with the original export and check the largest few paths by hand. The renderer accepts up to 8 MiB, 50,000 tree nodes, 128 frames per stack, 512 printable characters per frame and 18 decimal digits per weight. Rename embedded semicolons before export. Frames containing either slash are replaced with numbered aliases, which can also hide qualified symbols. Review every other label for private data before sharing. The static SVG embeds labels and totals.

### Node and Chromium V8 CPU profiles

Use one exported CPU profile with top-level `nodes` and `samples`. A Chromium performance timeline containing multiple event types needs a CPU profile export first. For a small authorized Node application, run the following in a private, fresh directory with the fixture available.

```sh
node --cpu-prof --cpu-prof-name=input.cpuprofile fixture.js
```

Let the process exit normally so it can finish writing. From the skill directory, replace the example input with the path to that file.

```sh
python -I -B scripts/cpuprofile.py input.cpuprofile --out cpu.folded
python -I -B scripts/flamegraph.py cpu.folded --out cpu.svg --unit samples
```

Each ID in `samples` contributes one observation to the stack ending at that node. Parent links come from `children`. Compare the SVG total with the length of `samples`. The importer ignores `timeDeltas` and `hitCount`, so uneven sampling can make a share of samples differ from a share of elapsed time. Startup, idle and garbage collection frames remain when sampled.

Only function names appear in the stacks. Empty names become `(anonymous)`. Names with path separators, colons, semicolons, nonprintable characters or more than 512 characters become numbered placeholders. File URLs and source locations are omitted. Identical name sequences merge in the graph. Review function names for sensitive content before sharing.

Input and output each have an 8 MiB limit. Use UTF-8 JSON, at most 50,000 nodes, depth at most 128 and 1–1,000,000 sample IDs. Each node needs a unique positive integer ID within JavaScript’s safe integer range. The tree must have one root, no cycles, no duplicate edges and exactly one parent per nonroot node. Missing references or missing samples stop conversion.

### Linux

On a permitted host with perf, matching symbols and reviewed FlameGraph utilities already available, use a fresh working directory and substitute the approved executable. Check each command before continuing.

```sh
perf record -e cycles:u --call-graph dwarf -- ./app
perf report --stdio
perf script > stacks.txt
stackcollapse-perf.pl stacks.txt > stacks.folded
```

This example samples user-mode cycles. Confirm that the collapsed export counts observations before using the samples label. Inspect lost records and unresolved symbols. Return to the skill directory and pass the folded file by absolute path. Keep binary recordings and text exports local.

### Windows and macOS

On Windows inspect `wpr -status` and `wpr -profiles`. Only on an authorized idle host with the CPU profile, start `wpr -start CPU -filemode`, reproduce the workload and run `wpr -stop sample.etl` in cleanup if your recording started. System tracing can capture unrelated processes. Never stop another recording. In WPA filter CPU Usage (Sampled) to the process and interval, then expand stacks with matching symbols.

On macOS inspect `xcrun xctrace list templates`. When available, use `xcrun xctrace record --template "Time Profiler" --time-limit 10s --output sample.trace --launch -- ./app` with an approved workload. Inspect the process call tree in Instruments.

For either viewer, export complete root-to-leaf paths and exclusive integer weights through a trusted exporter, or inspect the original call tree if a faithful export is unavailable. ETL, trace bundles and flat function summaries cannot be read directly. For waiting, heap allocations or file activity, select the corresponding event source and preserve its units.

## What the example measures

The example in `examples/workload.json` sets two integer fields. Use 10,000–50,000 rows and 5–20 rounds in a UTF-8 JSON object up to 4 KiB. Duplicate fields and extra keys are rejected. Each round generates deterministic values, sorts them, encodes eight bytes per row, writes to a temporary file and verifies the readback.

The output directory must be new. Treat a failed run as incomplete. Check `report.json` for totals and units. The folded paths describe instrumented phases of this fixed pipeline. They do not represent sampled application call stacks.

| File | Scope and limits |
| --- | --- |
| cpu.folded | Process CPU nanoseconds summed around each operation. Coarse clocks can credit a whole tick to one phase and leave others at zero. Zero weights are omitted. Increase the workload if ticks are sparse. |
| wall.folded | Elapsed nanoseconds inside those operations, including waits. Seeks, comparison, setup and cleanup fall outside the timed regions. |
| memory.folded | One separate tracemalloc snapshot after encoding with input, sorted list and bytes still live. Only Python allocations attributed to the three transformation functions count. Peak memory and process residency require separate measurements. |
| io.folded | Bytes returned by writes and reads across all rounds. Buffers and filesystem caches can absorb the traffic. Physical storage activity requires separate counters. |

The synthetic run demonstrates collection and rendering. Repeat the actual slow operation with its own profiler before changing application code.
