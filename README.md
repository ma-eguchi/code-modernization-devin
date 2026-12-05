# Devin adapter for Anthropic's code-modernization plugin

This repository is an automatically synchronized Devin adapter for
[`anthropics/claude-plugins-official/plugins/code-modernization`](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/code-modernization).

It is not a manual one-time port. `tools/sync_upstream.py` pulls the upstream Claude Code plugin, converts every `commands/*.md` file into a Devin `skills/<command>/SKILL.md`, copies the runtime scripts/assets/references/agent profiles, and records the upstream commit in `upstream-lock.json`. The GitHub Action in `.github/workflows/sync-upstream.yml` runs the same conversion on a schedule and commits upstream updates automatically.

## Use in Devin

Install the repository as a Devin plugin at the scope you want (for example through Customize → Plugins → From repository). The repository also contains a repo-level `.devin/config.json` that requires `ma-eguchi/code-modernization-devin`, so a cloud Devin session started on this repository loads the plugin without choosing a personal/account-wide install scope. Once loaded, the skills are available as commands such as:

```text
/code-modernization:modernize
/code-modernization:modernize-preflight <name> --source <path>
/code-modernization:modernize-status <name>
```

Do not edit files under `skills/` directly; they are generated. Edit `tools/sync_upstream.py` when the conversion itself needs to change, then run:

```bash
python3 tools/sync_upstream.py
```

## What carries over

- All 13 upstream command prompts as Devin skills.
- Python runtime scripts used for reports, comparisons, rule extraction, proof packs, and uplift checks.
- Runtime assets used by those scripts, including the HTML report template and topology viewer.
- Specialist agent profiles as prompt material.
- Target-version reference material.

## What does not carry over

See [COMPATIBILITY.md](COMPATIBILITY.md) for the current compatibility notes. In short: Claude Code hooks, telemetry, the progress pane, x-ray reads, Claude permission settings, automatic subagent registration in cloud sessions, and direct execution of Claude `Workflow` fan-out scripts do not carry over. Converted skills explicitly steer Devin to the fallback/direct-subagent paths instead.

## Tiny pilot fixture

`examples/tiny-legacy/` contains a tiny Python legacy project used to smoke-test the converted plugin. It is intentionally small enough for `modernize-status` or a constrained preflight pilot.

## License and attribution

The upstream plugin is MIT-licensed; its license is preserved in [UPSTREAM-LICENSE](UPSTREAM-LICENSE). Conversion and synchronization glue in this repository is also MIT-licensed unless noted otherwise.
