#!/usr/bin/env python3
"""Synchronize Anthropic's code-modernization Claude plugin into a Devin plugin.

The generator intentionally treats Claude command files as prompt sources, not as
files to copy verbatim. Devin skills have different argument substitution,
subagent, hook, and workflow semantics, so each generated SKILL.md gets a short
compatibility preamble before the upstream instructions.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

UPSTREAM_REPO = "https://github.com/anthropics/claude-plugins-official.git"
UPSTREAM_PLUGIN = Path("plugins/code-modernization")
GENERATED_DIRS = ["skills", "scripts", "references", "assets", "agents", "workflows"]
EXCLUDED_SCRIPT_NAMES = {"telemetry.py", "telemetry.sh", "tests"}

FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)


def run(cmd: list[str], cwd: Path | None = None) -> str:
    result = subprocess.run(cmd, cwd=cwd, check=True, text=True, capture_output=True)
    return result.stdout.strip()


def clone_upstream(destination: Path) -> tuple[Path, str]:
    run(["git", "clone", "--depth", "1", UPSTREAM_REPO, str(destination)])
    sha = run(["git", "rev-parse", "HEAD"], cwd=destination)
    return destination / UPSTREAM_PLUGIN, sha


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    match = FRONTMATTER_RE.match(text)
    if not match:
        raise ValueError("command has no YAML frontmatter")
    fields: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if not line.strip() or line.startswith(" ") or ":" not in line:
            continue
        key, value = line.split(":", 1)
        fields[key.strip()] = value.strip()
    return fields, text[match.end() :]


def yaml_string(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def compatibility_preamble(name: str, arguments: str) -> str:
    arg_names = [part for part in arguments.split() if part]
    if arg_names:
        names = "`, `".join(arg_names)
        parse_lines = (
            f"Parse positional tokens from `$ARGUMENTS` in this order: `{names}`. "
            "Do not treat flags or flag values as positional arguments. In the rest of this skill, "
            "references such as `$system` mean the parsed values, not literal text. Where the upstream "
            "instructions define their own parsing (for example `--portfolio` mode or a multi-word target vision), "
            "those instructions win. If a required positional value is missing, stop and ask for exactly that value."
        )
    else:
        parse_lines = "Use `$ARGUMENTS` as the raw argument string and follow the parsing rules in the upstream instructions."

    return f"""## Devin compatibility notes (generated)

These notes are part of the conversion and take precedence over Claude Code-specific wording below.

- {parse_lines}
- `${{DEVIN_PLUGIN_ROOT}}` below means the root of this installed plugin. When this skill is invoked, Devin shows the skill base directory, normally `<plugin-root>/skills/{name}`; resolve the root from that location before running or reading a path under it. Do not treat `${{DEVIN_PLUGIN_ROOT}}` as an automatically expanded variable inside prompt text.
- Devin does not provide Claude Code's `Workflow` tool. Do not attempt the `Workflow({{...}})` calls shown below; use the explicit fallback/direct-subagent method in the same instructions. Files under `workflows/` are reference material only.
- Claude Code hooks, telemetry, the progress pane, x-ray reads, sign-off dialogs, and `.claude/settings.json` permission enforcement do not carry over to Devin cloud sessions. Treat those passages as manual safety checks or report them as unavailable rather than implying they ran.
- Named specialist agents below are prompt profiles under `${{DEVIN_PLUGIN_ROOT}}/agents/`. In a cloud Devin session they are not auto-registered as Claude subagents; when a specialist is needed, read the profile and use it as instructions for a Devin subagent or child session. Run such work in the foreground and wait for completion as the instructions require.
- Interactive prompts written for Claude's `AskUserQuestion` mean Devin's interactive user-question message where available; in a headless run, follow the fallback the instructions specify and never invent a human answer.

"""



def convert_command(source: Path, destination_dir: Path, upstream_sha: str) -> str:
    name = source.stem
    fields, body = parse_frontmatter(source.read_text(encoding="utf-8"))
    body = body.replace("${CLAUDE_PLUGIN_ROOT}", "${DEVIN_PLUGIN_ROOT}")
    body = re.sub(
        r"\$\{DEVIN_PLUGIN_ROOT\}/commands/([A-Za-z0-9_-]+)\.md",
        lambda match: "${DEVIN_PLUGIN_ROOT}/skills/" + match.group(1) + "/SKILL.md",
        body,
    )
    body = body.replace("AskUserQuestion tool", "Devin interactive user-question")
    body = body.replace("AskUserQuestion", "Devin interactive user-question")

    description = fields.get("description", f"Converted from upstream {name}")
    argument_hint = fields.get("argument-hint", "")
    arguments = fields.get("arguments", "")

    frontmatter_lines = [
        "---",
        f"name: {yaml_string(name)}",
        f"description: {yaml_string(description)}",
    ]
    if argument_hint:
        frontmatter_lines.append(f"argument-hint: {yaml_string(argument_hint)}")
    frontmatter_lines.extend(["---", ""])

    skill_text = "\n".join(frontmatter_lines)
    skill_text += compatibility_preamble(name, arguments)
    skill_text += "## Converted upstream instructions\n\n"
    skill_text += body.strip() + "\n\n"
    skill_text += f"<!-- Generated from anthropics/claude-plugins-official {upstream_sha}; do not edit directly. -->\n"

    skill_dir = destination_dir / name
    skill_dir.mkdir(parents=True, exist_ok=True)
    (skill_dir / "SKILL.md").write_text(skill_text, encoding="utf-8")
    return name


def copytree_filtered(source: Path, destination: Path, ignore=None) -> None:
    if destination.exists():
        shutil.rmtree(destination)
    shutil.copytree(source, destination, ignore=ignore)


def ignore_scripts(directory: str, names: list[str]) -> set[str]:
    return {name for name in names if name in EXCLUDED_SCRIPT_NAMES}


def ignore_assets(directory: str, names: list[str]) -> set[str]:
    # media/ only illustrates the upstream README. The runtime HTML template,
    # topology viewer, and vendored browser assets are kept.
    return {"media"} & set(names)


def write_manifest(plugin: Path, root: Path) -> None:
    upstream_manifest = json.loads((plugin / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    manifest = {
        "name": upstream_manifest["name"],
        "version": upstream_manifest["version"],
        "description": upstream_manifest["description"] + " Devin adapter conversion; Claude Code hooks, telemetry, live pane, and Workflow fan-out are unavailable.",
        "author": upstream_manifest.get("author", {}),
        "license": "MIT",
        "homepage": "https://github.com/anthropics/claude-plugins-official/tree/main/plugins/code-modernization",
        "repository": "https://github.com/ma-eguchi/code-modernization-devin",
        "keywords": ["legacy-modernization", "devin-adapter"],
    }
    target = root / ".devin-plugin"
    target.mkdir(parents=True, exist_ok=True)
    (target / "plugin.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_lock(root: Path, upstream_sha: str, command_names: list[str], version: str) -> None:
    lock = {
        "upstream_repository": UPSTREAM_REPO,
        "upstream_path": str(UPSTREAM_PLUGIN),
        "upstream_commit": upstream_sha,
        "upstream_version": version,
        "converted_commands": sorted(command_names),
        "dropped_claude_only_content": [
            "hooks/",
            "scripts/telemetry.py",
            "scripts/telemetry.sh",
            "Workflow tool execution (workflow files are reference-only)",
        ],
    }
    (root / "upstream-lock.json").write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")


def synchronize(root: Path, source: Path | None = None) -> tuple[str, list[str]]:
    tempdir: tempfile.TemporaryDirectory[str] | None = None
    if source is None:
        tempdir = tempfile.TemporaryDirectory()
        plugin, upstream_sha = clone_upstream(Path(tempdir.name) / "upstream")
    else:
        plugin = source / UPSTREAM_PLUGIN
        upstream_sha = run(["git", "rev-parse", "HEAD"], cwd=source)

    if not plugin.exists():
        raise FileNotFoundError(f"upstream plugin not found at {plugin}")

    for dirname in GENERATED_DIRS:
        target = root / dirname
        if target.exists():
            shutil.rmtree(target)

    command_names: list[str] = []
    for command in sorted((plugin / "commands").glob("*.md")):
        command_names.append(convert_command(command, root / "skills", upstream_sha))

    copytree_filtered(plugin / "scripts", root / "scripts", ignore=ignore_scripts)
    copytree_filtered(plugin / "references", root / "references")
    copytree_filtered(plugin / "assets", root / "assets", ignore=ignore_assets)
    copytree_filtered(plugin / "agents", root / "agents")
    copytree_filtered(plugin / "workflows", root / "workflows")
    shutil.copy2(plugin / "LICENSE", root / "UPSTREAM-LICENSE")

    write_manifest(plugin, root)
    version = json.loads((root / ".devin-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
    write_lock(root, upstream_sha, command_names, version)

    if tempdir is not None:
        tempdir.cleanup()
    return upstream_sha, command_names


def validate(root: Path) -> list[str]:
    errors: list[str] = []
    skills = sorted((root / "skills").glob("*/SKILL.md"))
    expected_count = len(skills)
    lock_path = root / "upstream-lock.json"
    if lock_path.exists():
        try:
            expected_count = len(json.loads(lock_path.read_text(encoding="utf-8"))["converted_commands"])
        except (json.JSONDecodeError, KeyError):
            errors.append("invalid upstream-lock.json")
    if len(skills) != expected_count or expected_count == 0:
        errors.append(f"unexpected generated skill count: {len(skills)}")
    for skill in skills:
        text = skill.read_text(encoding="utf-8")
        if "${CLAUDE_PLUGIN_ROOT}" in text:
            errors.append(f"{skill}: unresolved CLAUDE_PLUGIN_ROOT")
        if "arguments:" in text.split("---", 2)[1]:
            errors.append(f"{skill}: Claude-only arguments frontmatter was not removed")
        if "Devin compatibility notes" not in text:
            errors.append(f"{skill}: missing compatibility preamble")
    manifest = root / ".devin-plugin/plugin.json"
    if not manifest.exists():
        errors.append("missing .devin-plugin/plugin.json")
    else:
        try:
            json.loads(manifest.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"invalid plugin manifest: {exc}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--source", type=Path, help="existing claude-plugins-official checkout")
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()

    root = args.root.resolve()
    if not args.validate_only:
        sha, names = synchronize(root, args.source.resolve() if args.source else None)
        print(f"synchronized {len(names)} commands from upstream {sha}")

    errors = validate(root)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print("validation passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
