---
name: user-guide
description: Creates, refreshes, imports (from DOCX or PDF) and exports (PDF, DOCX) an end-user guide for an application, a "how to use the app" manual organised around user tasks and derived from the code. Use whenever someone asks for a user guide, user manual, help center, user-facing FAQ, customer documentation, screenshots for it, or an existing guide updated or synced with the code, in any language (e.g. Polish "instrukcja obsługi"). Not for developer docs (API docs, architecture, developer README).
argument-hint: "[create | refresh | pdf | docx [template.docx] | import <file> | screenshots <url>]"
---

# User guide

This skill writes documentation for the people who click through the application, not for the people who build it. Every rule below follows from two facts:

1. A user opens the guide when they want to get something done. They look for a task ("how to issue an invoice"), not a description of a screen. So the guide is made of task pages.
2. The guide goes to the customer. Anything internal (credentials, test environments, endpoints, admin panels, known bugs) is a leak. So nothing counts as ready to send before the checks and the leak scan.

## Choosing the mode

| Situation                                     | Mode                  | Read                                                          |
| --------------------------------------------- | --------------------- | ------------------------------------------------------------- |
| No `docs/user-guide/`                         | Creation              | `references/creating.md`                                      |
| `docs/user-guide/` exists                     | Refresh               | `references/refreshing.md`                                    |
| Request for a PDF or export                   | PDF                   | `references/pdf.md`                                           |
| Request for a DOCX, plain or in a template    | PDF (DOCX section)    | `references/pdf.md`                                           |
| An existing guide in DOCX/PDF to build on     | Import                | `references/importing.md`                                     |
| Request for screenshots, web application      | Screenshots           | `references/screenshots.md`                                   |
| Request to start over, and the guide exists   | Archive, then create  | `references/refreshing.md`, section "Rewriting from scratch"  |

Before you write or change any page, read `references/examples.md`. It shows the difference between a page that helps the user and a page that only looks like documentation.

## Language

Write the guide in the language the user chose. Creation mode asks for it and stores it as `lang` in `.doc-state.json`. Translate the template's section labels into that language.

File names, directory names and the HTML comment markers below stay in English and ASCII whatever the guide's language. The scripts and the refresh mode find things by these names.

## Rules for every mode

- **Write only what follows from the code.** If behaviour is ambiguous, insert `<!-- TODO: verify <what and why> -->`. A confident but wrong step is worse than a gap, because the user will believe it.
- **Copy UI labels verbatim** from the code (i18n files, components) and bold them: **Save**. The user looks for exactly that text on the screen. Keep the colon out of a bolded label, because the verification script treats bold text ending in a colon as a template heading.
- **Manual fragments are untouchable.** Text between `<!-- manual:start -->` and `<!-- manual:end -->` was written by a person, often with knowledge that is not in the code. Leave it as it is. If it may be out of date, add a TODO next to it.
- **Every page except `changelog.md` and `history.md` has a sources comment on its first line:** `<!-- sources: path1, path2 -->`. Without it the refresh mode cannot tell which page a code change affects.
- **Plan before editing.** Before you write or change pages, show the plan and wait for approval. Fixing a list takes a minute, fixing twenty pages takes an hour.
- **Install nothing and send nothing yourself.** If a tool is missing, give the install command and wait. The one exception is the PyPI tools below, and only after the user said yes: uv keeps them in one directory they can delete. For a finished PDF, give its path. Sending is a human decision.

## Layout in the project repository

```
docs/user-guide/
├── README.md               # table of contents; link order = chapter order in the PDF
├── 01-getting-started.md
├── tasks/<task>.md         # one page per task
├── faq.md
├── troubleshooting.md
├── changelog.md            # "What's new" for the customer
├── history.md              # document history table, always the last chapter of the PDF
├── img/                    # screenshots
├── screenshots-todo.md     # missing screenshots as checkboxes
├── VERSION
├── .doc-state.json         # state for the refresh mode, guide language
├── .leak-patterns.txt      # optional project-specific scan patterns
├── .leak-allow.txt         # optional scan hits a person has accepted
├── build/                  # generated, in .gitignore
└── output/                 # finished PDFs, in .gitignore
```

## Skill resources

Paths are relative to the directory that contains this SKILL.md. In the reference files `<skill>` stands for that directory.

- `assets/task-template.md`: template of a task page
- `assets/doc-state.example.json`: format of the state file
- `assets/leak-patterns.txt`: default scan patterns
- `assets/mark.js`: run in the application's page, draws a frame and a step number on an element before a screenshot
- `scripts/check_tools.py`: checks for pandoc, typst, xelatex, soffice, mmdc, pdftotext, git, Python, uv, the font
- `scripts/import_doc.py <file>`: turns a DOCX, PDF, ODT, HTML or Markdown guide into text for the import mode
- `scripts/verify_labels.py [docs] [code_dirs...]`: checks that every bolded label exists in the code
- `scripts/build_pdf.py`: assembles and compiles the PDF, detects a draft by itself; `--docx` builds an editable DOCX, `--reference-doc <template.docx>` one in the user's own template
- `scripts/scan_leaks.py <pdf|docx|md|directory>`: looks for internal data

Run the scripts instead of reproducing their logic by hand or in another language. They give the same result every time, and a label check or leak scan only means something when it is the same every time.

The scripts run on Windows, macOS and Linux and need Python 3.9+ with only its standard library. Where these instructions say `python3`, use the first that works:

1. `python3` (on Windows `py -3` or `python`) at version 3.9 or newer.
2. `uv run --no-project --no-python-downloads --python ">=3.9" <script> <args>` when `uv` is installed. `--no-project` stops uv from installing the application's own dependencies; `--no-python-downloads` makes it fail instead of downloading a Python.
3. Otherwise ask the user to install Python 3.9+, or to let uv fetch one (`uv python install 3.12`), and wait. Writing pages can go on meanwhile, but the guide is not ready until the scripts have run.

When pandoc, typst or pdftotext is missing (`check_tools.py`) and uv is installed, offer the PyPI tools before install commands. Tell the user first: about 70 MB to download, about 250 MB in `.venv-user-guide/` in the project root, ignored by git, and deleting that directory removes all of it. After a yes, run every script, `check_tools.py` included, as:

```
uv run --cache-dir .venv-user-guide --no-project --python ">=3.9" --with pypandoc_binary --with typst --with pypdf <skill>/scripts/<script> <args>
```

If `.venv-user-guide/` already exists, the user said yes earlier: use the command without asking again. It works in bash, PowerShell and cmd, from the project root. The scripts take pandoc from `pypandoc_binary`, compile with the `typst` package and read PDFs with `pypdf` when the system has no such commands. A Python that uv has to download for this goes to uv's own directory, not to `.venv-user-guide/`: say so when there is no Python 3.9+. LibreOffice, xelatex, mermaid-cli and fonts are not on PyPI; for those give the install command.

## Final report (every mode)

Keep it short: what was created or changed (files), the version, open TODOs and missing screenshots, the `verify_labels.py` result, and for a PDF also the FINAL/DRAFT status and the leak scan result. Leave out the steps you took.
