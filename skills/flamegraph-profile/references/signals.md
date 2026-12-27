# Select a signal before a tool

Start with the slow operation, its process tree and request boundaries. Record elapsed time, attempts, failures and load. Compare CPU time with elapsed time. Identify asynchronous work, queues, context switches and overlapping spans. Use a short, representative window with matching symbols and optimized binaries. Keep profiler overhead out of acceptance timings.

| Question | Windows | Linux | macOS |
| --- | --- | --- | --- |
| Which stacks use CPU? | WPR CPU sampling and WPA CPU Usage (Sampled) | perf record and perf report | Instruments CPU Profiler where supported, otherwise Time Profiler |
| Where does time pass while threads wait? | WPA CPU Usage (Precise), wait chains, application spans | perf sched timehist on a permitted scheduling trace, application spans | Instruments Thread State Trace and Hangs |
| What consumes memory? | Private Bytes and Working Set - Private over time, WPA heap events | /proc/PID/smaps_rollup for a permitted PID, heaptrack if available | Instruments Allocations, Leaks and VM Tracker |
| What goes to disk or the network? | WPA Disk Usage and File I/O, request and byte counters | /proc/PID/io, pidstat -d and request telemetry | Instruments File Activity, network instruments and request telemetry |

Check tool presence and local help. System-wide traces may capture other users, paths, arguments or payloads. Prefer a process-scoped runtime profiler on shared hosts. Avoid changing privileges, sampling policy or global settings. Use fresh output names in a private directory. Stop only recordings you started. Confirm closure and protect trace files.

## Capture recipes

- **Windows** — inspect `wpr -status` and `wpr -profiles`. On an authorized idle tracing host with a CPU profile, use `wpr -start CPU -filemode`, exercise the fixture, then `wpr -stop sample.etl` in cleanup if your start succeeded. Never cancel someone else's recording. In WPA select the interval and process, load matching PDBs, expand stacks by module and function, compare inclusive and exclusive weights. Add a matching I/O or heap profile only when needed. [Microsoft WPR options](https://learn.microsoft.com/en-us/windows-hardware/test/wpt/wpr-command-line-options)
- **Linux** — from a fresh capture directory run `perf record -e cycles:u --call-graph dwarf -- ./app` for the owned workload, then `perf report --stdio`. User-mode cycles omit kernel work. Verify event support, access, lost samples and stack quality. Try a runtime profiler if events are unavailable. With compatible frame pointers one can use `--call-graph fp`. [perf record](https://man7.org/linux/man-pages/man1/perf-record.1.html)
- **macOS** — use `xcrun xctrace list templates` and `xcrun xctrace help record`. Select the target in Instruments, reproduce the action, stop, narrow the interval and inspect the call tree with matching dSYMs. On supported Apple silicon prefer hardware CPU profiling for cycle attribution. For a blocked thread inspect thread state. [Apple CPU profiling](https://developer.apple.com/videos/play/wwdc2025/308/) and [hang analysis](https://developer.apple.com/videos/play/wwdc2023/10248/)

For a Linux CPU flame graph, if the reviewed [FlameGraph tools](https://github.com/brendangregg/FlameGraph) are already available, export `perf script > stacks.txt`, then `stackcollapse-perf.pl stacks.txt > stacks.folded` and `flamegraph.pl stacks.folded > cpu.svg`. Check each exit code, nonempty stacks, symbol resolution and sample counts before proceeding. Treat the SVG as sensitive active content. Do not upload profiles to online viewers by default.

## Read the evidence

In a conventional [flame graph](https://www.brendangregg.com/flamegraphs.html), width aggregates the selected weight, height shows call depth and horizontal position groups stacks. For chronological order use a timeline. Color depends on the renderer. Read parent and child together to avoid double counting. A wide parent with thin self time often delegates most work. Compare identical events, frequencies and workload units. Compare absolute cost as well as share, since a shrinking total can increase a frame's percentage.

CPU samples, blocked duration, live bytes, allocated bytes and allocation counts each need their own evidence. Check heap retention after a burst and recovery, long-run slope and peak under concurrency. Distinguish process writes, storage writes and wire bytes after compression. A profiler that sees only the server misses rendering, network and client work.

Runtime fallbacks include Python cProfile and tracemalloc, Node CPU profiles and heap sampling, browser Performance and Network panels, JVM Flight Recorder, .NET counters and traces, and native sampling with symbols for Rust or C++. For a GPU-bound frame, use the engine or platform GPU timeline and measure frame-time percentiles. For SQL, inspect plans and row counts on fixtures. Some plan commands execute the query.
