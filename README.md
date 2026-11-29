# user-guide: a skill for end-user guides

An Agent Skill for Claude Code, Codex, Cursor and other tools that read `SKILL.md`. It:

- writes an end-user guide for an application from its code, organised around user tasks,
- refreshes the guide after code changes without overwriting manual edits,
- builds a PDF and scans it for leaked internal data.

The guide can be in any language. File names and markers in the guide stay in English.

## Installation

### Claude Code plugin

```
/plugin marketplace add <owner>/<repo>
/plugin install user-guide@user-guide
```

### Any agent

```
npx skills add <owner>/<repo>
```

### By hand

Copy `skills/user-guide/` into the skills directory of your tool:

| Tool        | All projects        | One project                           |
| ----------- | ------------------- | ------------------------------------- |
| Claude Code | `~/.claude/skills/` | `.claude/skills/`                     |
| Codex       | `~/.agents/skills/` | `.agents/skills/`                     |
| Cursor      | `~/.cursor/skills/` | `.cursor/skills/` or `.agents/skills/` |

### Zip (e.g. for claude.ai)

```
cd skills && zip -r ../user-guide.zip user-guide
```

Git, the scripts and the PDF need an agent that can read the project repository and run commands.

## Requirements

- python3 (3.9+), git
- PDF: pandoc + typst (or xelatex)
- optional: mermaid-cli (`mmdc`), `pdftotext` (poppler), the IBM Plex Sans font

Check: `bash skills/user-guide/scripts/check_tools.sh`

## Usage

- "Write a user guide for this application"
- "Refresh the guide after the latest changes"
- "Make a PDF of the guide"

In the project add to `.gitignore`:

```
docs/user-guide/build/
docs/user-guide/output/
```

## Tests

- `python3 tests/test_scripts.py` checks the scripts. The PDF build is included when pandoc and typst or xelatex are installed.
- `tests/test-prompts.md` lists prompts to run by hand on a real project.
