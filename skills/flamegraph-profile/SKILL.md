---
name: flamegraph-profile
description: Capture a bounded local example or turn V8 CPU profiles and existing folded stacks into a flame graph. Use for profiling CPU, elapsed time, live memory and I/O, choosing a profiler or checking stack weights before diagnosing a bottleneck.
---

# Profile a workload

Use [signal and tool selection](references/signals.md) to match the profiler to the runtime and the suspected resource.

Identify the operation, process, workload size and interval. Choose one metric for each graph. Confirm that the process and recording scope are authorized. Keep raw traces private and use fresh output names.

For an application, follow [the capture and import guide](references/profiling.md). Verify that symbols resolve, weights agree with the source and the selected interval contains the slow operation. Record missing frames, lost samples, profiler overhead and incomplete process coverage. If only folded stacks are available, ask for the event and unit when they are unclear.

For a Node or Chromium V8 CPU profile, import a single exported profile before rendering. Count each sampled node once per observation, even if the node has children. Keep the original profile private.

```sh
python -I -B scripts/cpuprofile.py input.cpuprofile --out cpu.folded
python -I -B scripts/flamegraph.py cpu.folded --out cpu.svg --unit samples
```

For a local demonstration, run these commands from this skill directory with Python 3.10 or newer. The example only processes synthetic integers.

```sh
python -I -B scripts/profile_workload.py --input examples/workload.json --out run
python -I -B scripts/flamegraph.py run/wall.folded --out run/wall.svg --unit "elapsed ns"
python -I -B scripts/flamegraph.py run/cpu.folded --out run/cpu.svg --unit "CPU ns"
python -I -B scripts/flamegraph.py run/memory.folded --out run/memory.svg --unit "live bytes"
python -I -B scripts/flamegraph.py run/io.folded --out run/io.svg --unit "logical bytes"
```

Read upward from the root. Compare absolute weights and shares. Use the title on each frame to distinguish its own weight from child work. Report the widest relevant stack, an alternative explanation and the smallest measurement that would distinguish them. Keep application conclusions separate from the example. Validate any later performance claim with separate unprofiled runs.
