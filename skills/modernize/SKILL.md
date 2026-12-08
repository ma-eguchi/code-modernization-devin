---
name: "modernize"
description: "Start here — say what you want done with your code and get the plan and the first step"
argument-hint: "[system] [--source <path>]"
---
## Devin compatibility notes (generated)

These notes are part of the conversion and take precedence over Claude Code-specific wording below.

- Parse positional tokens from `$ARGUMENTS` in this order: `system`. Do not treat flags or flag values as positional arguments. In the rest of this skill, references such as `$system` mean the parsed values, not literal text. Where the upstream instructions define their own parsing (for example `--portfolio` mode or a multi-word target vision), those instructions win. If a required positional value is missing, stop and ask for exactly that value.
- `${DEVIN_PLUGIN_ROOT}` below means the root of this installed plugin. When this skill is invoked, Devin shows the skill base directory, normally `<plugin-root>/skills/modernize`; resolve the root from that location before running or reading a path under it. Do not treat `${DEVIN_PLUGIN_ROOT}` as an automatically expanded variable inside prompt text.
- Devin does not provide Claude Code's `Workflow` tool. Do not attempt the `Workflow({...})` calls shown below; use the explicit fallback/direct-subagent method in the same instructions. Files under `workflows/` are reference material only.
- Claude Code hooks, telemetry, the progress pane, x-ray reads, sign-off dialogs, and `.claude/settings.json` permission enforcement do not carry over to Devin cloud sessions. Treat those passages as manual safety checks or report them as unavailable rather than implying they ran.
- Named specialist agents below are prompt profiles under `${DEVIN_PLUGIN_ROOT}/agents/`. In a cloud Devin session they are not auto-registered as Claude subagents; when a specialist is needed, read the profile and use it as instructions for a Devin subagent or child session. Run such work in the foreground and wait for completion as the instructions require.
- Interactive prompts written for Claude's `AskUserQuestion` mean Devin's interactive user-question message where available; in a headless run, follow the fallback the instructions specify and never invent a human answer.

## Converted upstream instructions

You are the front door of a guided modernization. The person may know nothing about modernization: ask
little, explain in plain words, and always end on one exact command to run next.

## 1 — Find where things stand

- If `$system` was given, use it. Otherwise look at `analysis/` and `legacy/`: one system means use it, several means
  ask which (pop-up), none means ask where the code is (step 2).
- If `analysis/$system/` already has files, this is a return visit: do what
  `/code-modernization:modernize-status $system` does (where they are, what is stale) in five lines, and end on the exact
  next command. Stop there.

## 2 — Find the code

The code is `legacy/$system` (a copy, or a symlink to where it really lives). If it is not there yet, ask where it is
(this folder, another folder, or a git URL: clone into `legacy/<name>` after they agree). If `$ARGUMENTS` has
`--source <path>`, use that path. Pick a short name for it (letters, digits, `-` and `_`) if none was given. Say in one
line what you found there (languages and rough size: `scc` or a quick file count is enough).

## 3 — Ask what they want (two short pop-ups at most)

Use the Devin interactive user-question, never chat text; without it (a headless run) pick the defaults and record them as open
items. A pop-up allows at most four options per question, and the person can always type their own answer.

**Pop-up 1, two questions:**

1. **What do you want to do with it?** *Move to a newer version of the same technology* (for example .NET Framework to
   modern .NET, Java 8 to the current LTS, Python 2 to 3), *Rewrite it in a different technology, one piece at a time,
   while the old system keeps running*, *Rebuild it from scratch on a new architecture*, *Understand it first: map it and
   list what it does* (also the right choice when they are not sure: the assessment then recommends one of the other
   three).
2. **What must stay true?** Pick any: *The old system keeps running during the move*, *Behavior must match exactly,
   including known quirks*, *Fix known bugs as we go*, *A security review comes first*. Choosing none means nothing
   special.

**Pop-up 2, one question, only after the first answer and never for "understand it first":** *What should it become?*
Tailor it to what you found in step 2: for a version move, the newest supported versions of the code's stack, looked up
now as `${DEVIN_PLUGIN_ROOT}/references/target-versions.md` says (web tools first, never from memory; if every lookup
fails, offer "the newest LTS", unverified, with no number); for a rewrite, two or three common target technologies for this kind of code, with no
version numbers (a later command checks and picks those); for a rebuild, the architecture options that fit (a REST API
with a separate front end, a few services, a modular monolith). The person can type any other target; check a version
they name the same way.

## 4 — Write it down once

Write `analysis/$system/INTENT.md`: the goal (uplift, transform, reimagine or understand), from and to (or the target
and vision), what must stay true, and today's date, with their answers word for word, plus the **Target versions** rows
for any version you checked. Later commands read it so nobody is asked twice: `brief` takes its target stack from it
and never overrides it with a guess.

## 5 — Show the road

In at most eight lines, tailored to their goal, list the commands they will run in order (`preflight`, `assess`, `map`,
`extract-rules`, `review` when rules are flagged for a person, `brief`, then `uplift`, `transform` or `reimagine`, then `verify` and `harden`), one line each on what they get
and where a person decides. For "understand it first" stop after `brief`. For "not sure", run `preflight` and `assess`
first and let the assessment's recommended pattern pick the road. Name the places a person decides (the preflight answers, the rules that look wrong, approving the brief, accepting each difference the proof finds, signing the proof, applying the security patch) so nothing surprises them. If they chose *A security review comes first*, put `harden` right after `assess`, before any build.

## 6 — First step

Give the exact command with everything filled in, for example
`/code-modernization:modernize-preflight billing "<the target from INTENT.md>" --source /work/billing`, and ask "Shall I start it?". On yes, or in a
headless run, read `${DEVIN_PLUGIN_ROOT}/skills/modernize-preflight/SKILL.md` and carry it out with those arguments as if they had
typed it. After it finishes, name the next command.

<!-- Generated from anthropics/claude-plugins-official c089d18a459b7dbe7f9bef0b72051eff412c5f80; do not edit directly. -->
