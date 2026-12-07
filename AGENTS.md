# Working on user-guide

This repository ships one Agent Skill, `user-guide`, packaged as a plugin for Claude Code and Codex. These notes are for agents changing the repository, not for agents using the skill.

## Layout

- `skills/user-guide/SKILL.md`: the entry point an agent reads when the skill triggers. Details live in `references/`, templates and data in `assets/`, helper scripts in `scripts/`. `agents/openai.yaml` holds the name and short description the Codex skill picker shows; keep them in step with `interface` in `.codex-plugin/plugin.json`.
- `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json`: the Claude Code plugin and its marketplace.
- `.codex-plugin/plugin.json` and `.agents/plugins/marketplace.json`: the Codex plugin and its marketplace. The Codex marketplace installs from the tag in its `ref` on GitHub, so bump that `ref` after tagging a new release.
- `tests/test_scripts.py`: smoke test for the scripts. `tests/test-prompts.md`: prompts to try by hand on a real project.

## Rules

- Run `python3 tests/test_scripts.py` after any change to `scripts/` or the manifests.
- Scripts use only the Python standard library and must run on Python 3.9. They must work on Windows, macOS and Linux: no shell scripts, paths through `pathlib`, subprocess output through `tools.run` (UTF-8 whatever the code page). External tools (pandoc, typst, LibreOffice) are found through `scripts/tools.py`, which falls back to the PyPI packages `pypandoc_binary`, `typst` and `pypdf` when `uv run --with` adds them, and are checked in `scripts/check_tools.py`.
- `SKILL.md` and `references/` are instructions for another agent. Keep them short and say why a rule exists. Move detail into `references/` rather than growing `SKILL.md`.
- Keep the version the same in both `plugin.json` files. The test checks this.
- Write in English. Guides the skill produces can be in any language, but their file names and markers stay in English.
