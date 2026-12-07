# user-guide: a skill for end-user guides

An Agent Skill for Claude Code, Codex, Cursor and other tools that read `SKILL.md`. It:

- writes an end-user guide for an application from its code, organised around user tasks,
- refreshes the guide after code changes without overwriting manual edits, and keeps a document history table (version, date, author, changes) at the end,
- takes screenshots of a web application and marks the step on each one,
- builds a PDF or DOCX (plain or in your template) and scans it for leaked internal data,
- imports an existing guide from DOCX or PDF and checks it against the code.

The guide can be in any language. File names and markers in the guide stay in English.

## Installation

### Claude Code plugin

Send these as two separate prompts:

```
/plugin marketplace add WojakGra/user-guide
```
```
/plugin install user-guide@user-guide
```

In the Claude Code Desktop app the same commands work in the Code tab, or use **+** → **Plugins** → **Add plugin**.

### Codex plugin

```bash
codex plugin marketplace add WojakGra/user-guide
codex plugin add user-guide@user-guide
```

Start a new thread afterwards. The Codex desktop app picks the plugin up after a restart.

### Any agent

```
npx skills add WojakGra/user-guide
```

### By hand

Clone the repository (`git clone https://github.com/WojakGra/user-guide.git`) and copy `skills/user-guide/` into the skills directory of your tool:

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

- python3 (3.9+) or uv, git; Windows, macOS or Linux. With uv the agent can, after asking, get pandoc, typst and a PDF reader from PyPI into `.venv-user-guide/` in your project; delete that directory to remove them
- PDF: pandoc + typst (or xelatex); DOCX: pandoc
- optional: mermaid-cli (`mmdc`), `pdftotext` (poppler), the IBM Plex Sans font, LibreOffice (PDF from a DOCX build), a browser the agent can drive (screenshots)

Check: `python3 skills/user-guide/scripts/check_tools.py`

## Usage

- "Write a user guide for this application"
- "Refresh the guide after the latest changes"
- "Make a PDF of the guide"
- "Take the missing screenshots, the app runs on localhost:3000"
- "Give me the guide as a Word file"
- "Make the guide in our company template, it is in `brand.docx`"
- "Here is our old manual, `manual.docx`, update it to match the app"

When the skill creates the guide, it adds these lines to the project's `.gitignore`:

```
docs/user-guide/build/
docs/user-guide/output/
```

If you don't want the skill to edit `.gitignore`, say so in the prompt and add the lines yourself.

## Working on this repository

Agents changing the repository read [AGENTS.md](AGENTS.md) (Claude Code reaches it through `CLAUDE.md`).

## Tests

- `python3 tests/test_scripts.py` checks the scripts. The PDF build is included when pandoc and typst or xelatex are installed.
- `tests/test-prompts.md` lists prompts to run by hand on a real project.
