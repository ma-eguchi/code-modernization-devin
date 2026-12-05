# Devin compatibility notes

Generated skills carry a short version of these notes at the top so the agent sees them when the skill is invoked.

## Converted automatically

| Upstream Claude Code content | Devin adapter output | Notes |
| --- | --- | --- |
| `commands/*.md` | `skills/<command>/SKILL.md` | Frontmatter is rewritten to Devin's skill format; positional arguments are parsed from `$ARGUMENTS` by instructions in the generated preamble. |
| `${CLAUDE_PLUGIN_ROOT}` | `${DEVIN_PLUGIN_ROOT}` plus resolution instructions | Devin does not document automatic expansion of this variable inside skill prompt bodies, so generated skills instruct the agent to resolve the installed plugin root before using the path. |
| `scripts/` | `scripts/` | Kept, except telemetry-only scripts. |
| `references/` and runtime `assets/` | same paths | Kept for target-version checks, report generation, and topology rendering. README screenshot media is not copied. |
| `agents/*.md` | `agents/*.md` | Kept as specialist prompt profiles. |

## Not carried over

| Claude Code feature | Why it does not carry over | Adapter behavior |
| --- | --- | --- |
| `hooks/` | Claude Code lifecycle hook names and UI integrations are not Devin plugin hooks. | Dropped. No telemetry or progress pane is started. |
| Usage telemetry | Depends on those Claude hooks and Claude Code telemetry. | Dropped (`scripts/telemetry.py` and `scripts/telemetry.sh` are not copied). |
| Live progress pane, review deck, sign-off dialog, fleet view, x-ray reads | Implemented by Claude Code-specific hook modules. | Dropped; generated skills tell Devin not to claim these ran. |
| `Workflow` tool fan-out | Claude Code's Workflow tool is not available in Devin. | `workflows/` is copied as reference-only; generated skills direct Devin to fallback/direct-subagent methods. |
| Automatic specialist subagent registration | Devin plugin subagents currently load only in local Devin agents, not cloud sessions. | Profiles remain available as instructions for a Devin subagent or child session. |
| `.claude/settings.json` permission enforcement | Devin does not use Claude permission files. | Preflight treats this as unavailable/manual rather than proof of enforcement. Use OS/git protections or Devin permissions separately. |
| Claude-specific interactive pop-up API | Devin uses its own user-question interaction. | Rewritten as Devin interactive user questions; headless fallbacks remain unchanged. |

## Known adaptation risk

The port is a prompt-level adapter, not a reimplementation of the Claude Code runtime. Read-only/status/report paths should transfer well. Heavy build paths may cost more or require closer supervision in Devin because workflow fan-out and native specialist subagents are replaced by fallback orchestration.
