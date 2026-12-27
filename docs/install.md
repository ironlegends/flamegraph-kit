# Install Flamegraph Kit

Choose one route per client. Review the [source](https://github.com/ironlegends/flamegraph-kit)
and your client's permission prompts before installation. The repository
commands do not pin a revision. To use a specific revision, check it out first
and use a local route. Start a new session after installation.

## Personal installation from a checkout

Run [install.py](../install.py) with Python 3.10 or newer from the checkout
root. It uses only the standard library. Set `--dest` to the directory where
your client looks for individual skills. For example, to use a personal
`.agents/skills` directory, run these commands in PowerShell or a POSIX shell.

```sh
python install.py --dest "$HOME/.agents/skills"
python install.py --dest "$HOME/.agents/skills" --check
```

The first command creates missing directories and copies the seven skills
side by side. It leaves identical copies and unrelated skills alone. A
different file, extra file or incomplete skill blocks installation before
any copies are made. The installer skips Python caches and rejects symbolic
links and Windows junctions at the source and destination roots and inside
the skills. Use a regular directory outside the checkout's `skills/` tree.

`--check` compares all seven copies with the checkout without writing. A
successful check exits with code 0. A missing or different skill returns 1.
If copying is interrupted, inspect any partial directories before retrying.

### Alternative with the Skills CLI

For clients supported by the [Skills CLI](https://github.com/vercel-labs/skills/blob/main/docs/commands.md),
use the global installation option
and select the seven skills and your intended clients when prompted.

```sh
npx skills add ironlegends/flamegraph-kit -g
```

## Claude Code

In Claude Code 2.1.275 or later, run the following command in chat.

```text
/plugin install flamegraph-kit --marketplace ironlegends/flamegraph-kit
```

To try a local checkout for one session, start `claude --plugin-dir .` from
the repository root. Invoke `/flamegraph-kit:flamegraph`. See the
[Claude Code marketplace guide](https://code.claude.com/docs/en/plugin-marketplaces).

## Codex

Run these commands in a terminal with a Codex CLI that includes `plugin add`.

```sh
codex plugin marketplace add ironlegends/flamegraph-kit
codex plugin add flamegraph-kit@flamegraph-kit-marketplace
codex plugin list --marketplace flamegraph-kit-marketplace
```

For a checkout, replace `ironlegends/flamegraph-kit` with `./` in the first
command from the repository root. Clients with a Plugins Directory can also
install from the **Flamegraph Kit** marketplace after registering the source.
See [OpenAI plugin packaging](https://developers.openai.com/plugins/build/plugins/).

## GitHub Copilot CLI

Use the [direct repository install](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference).

```sh
copilot plugin install ironlegends/flamegraph-kit
copilot plugin list
```

## Antigravity

Install the [Antigravity plugin](https://antigravity.google/docs/build-plugins/)
from the repository.

```sh
agy plugin install https://github.com/ironlegends/flamegraph-kit
```

Check **Plugins → Installed** in the [Antigravity app](https://antigravity.google/docs/plugins/).

## Gemini CLI

The [extension manifest](https://geminicli.com/docs/extensions/reference/)
uses Gemini CLI's built-in discovery of the bundled skills.

```sh
gemini extensions install https://github.com/ironlegends/flamegraph-kit
gemini extensions list
```

## Cursor and manual skill discovery

From a reviewed checkout, copy the seven individual directories under
[`skills/`](../skills/) into your project's `.cursor/skills/` for
[Cursor](https://cursor.com/docs/skills). For another client, use its documented
skills directory. Keep the directories side by side, including their scripts and
references. For example, the entry point in Cursor should be
`.cursor/skills/flamegraph/SKILL.md`. Check existing names and local edits
before copying. Avoid a second copy in a shared skills directory.

## Check the installation

Look for `flamegraph`, `flamegraph-profile`, `flamegraph-prioritize`,
`flamegraph-optimize`, `flamegraph-benchmark`, `flamegraph-regression` and
`flamegraph-report` in the client's skills list. Some clients prefix the plugin
name. Try this prompt in a new session.

> Use flamegraph to plan an investigation of a slower checkout request. State
> the first measurement you need. Do not execute commands or change files.

The plugin registers no server or lifecycle hooks. The optional analysis
scripts need Python 3.10 or newer. Review any proposed profiling command and
keep sensitive traces out of prompts and source control.

## Remove, upgrade or migrate

Before switching from a single skill or another installation method, save
local edits outside the client's discovery directories. Remove the previous
installation through the tool that installed it. For a Skills CLI install,
run `npx skills remove -g` and select only the skills and clients you used.
For a plugin, uninstall `flamegraph-kit` in the same client.
Remove the `flamegraph-kit-marketplace` registration separately if you added
it and no longer need it. For manual copies or `install.py`, move only the
skill directories you installed out of the discovery directory. Restart
the session and verify the old entries are gone.

To upgrade or migrate, install from the desired revision using one route
above. Start a new session and check that each skill appears once. Compare
any saved edits with the new files before reapplying them.

## Release checks for maintainers

Run these checks from the root with the corresponding tools installed.

```sh
python -B -m unittest discover -s tests -v
claude plugin validate .claude-plugin/plugin.json --strict --profile directory
claude plugin validate .claude-plugin/marketplace.json --strict
agy plugin validate .
```

Validate [plugin.json](../plugin.json) against its declared
[Agent Plugins schema](https://agent-plugins.org/schemas/1.0.0/plugin.schema.json).
Codex and Copilot CLI use that portable manifest. Cursor follows
the [single-plugin layout](https://github.com/cursor/plugin-template).
Use clean client profiles to check installation, all seven skills, the prompt
above and removal for each target release. Record client versions and results.
Manifest checks alone cannot verify those interactions.

Antigravity uses `.antigravity-plugin/plugin.json` for its logo and suggested
prompts. Its validator warns that this file takes precedence over the portable
manifest. This is the one expected warning in a
[multi-client repository](https://antigravity.google/docs/build-plugins/#warnings-in-multi-tool-repositories).
Review any other findings before submitting the repository through Google's
[partner intake process](https://antigravity.google/docs/build-plugins/#publish-to-the-antigravity-marketplace).

The repository catalogs provide their own install sources. Public directory
listings require separate submissions and review by each directory operator.
