# Runtime Optimizer

A portable agent skill for finding application bottlenecks and testing whether a faster path is worth its costs. It works with a single agent or a coordinated team. The skill is guidance. Its optional Python tools run only when invoked.

[Read the skill](skills/runtime-optimizer/SKILL.md) · [Choose a profiler](skills/runtime-optimizer/references/profiling.md) · [Compare paired runs](skills/runtime-optimizer/references/measurement.md) · [See measured trade-offs](skills/runtime-optimizer/references/examples.md)

## Install

Review the files. Copy only [skills/runtime-optimizer](skills/runtime-optimizer) into a personal skills directory, preserving the folder name. Skip an existing installation until you have checked local changes. Start a fresh conversation.

| Client | Personal skill directory | Example |
| --- | --- | --- |
| [Codex](https://developers.openai.com/codex/skills/) | `~/.agents/skills/runtime-optimizer` | `$runtime-optimizer Profile this request path.` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/runtime-optimizer` | `/runtime-optimizer Compare these two traces.` |
| [Antigravity](https://antigravity.google/docs/skills/) | `~/.agents/skills/runtime-optimizer` on clients with shared discovery | `Use runtime-optimizer to evaluate this patch.` |

A shared directory needs one copy. Check the installed client's discovery rules if a skill is missing. To uninstall, remove only your installed folder or link after checking its target and local edits.

## Try it

Ask your agent to evaluate a faster median with a slower tail, give the smallest test that could settle the trade-off, and identify a rollback trigger. For build pipelines or test-suite speed, use a workflow-specific skill such as `engineering-optimizer` if available.

From the repository root, Python 3.10+ needs no external packages.

```sh
python -B -m unittest discover -s tests -v
python -I -B skills/runtime-optimizer/scripts/paired.py examples/batch.json
python -I -B skills/runtime-optimizer/scripts/paired.py examples/tiny.json
```

The included measurements use synthetic integers. Keep production traces, local paths, credentials and customer data outside version control. Benchmark results are conditional on the workload and environment.
