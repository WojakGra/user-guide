---
name: user-guide
description: Creates, refreshes and exports to PDF an end-user guide for an application, a "how to use the app" manual organised around user tasks and derived from the code (screens, routing, forms, i18n, error messages). Use whenever someone asks for a user guide, user manual, help center, user-facing FAQ, customer documentation, a PDF of the guide or screenshots for it, or wants an existing guide updated or synced with the code, even if the word "guide" never comes up and in any language (e.g. Polish "instrukcja obsługi"). Do not use for technical documentation aimed at developers (API docs, architecture, developer README).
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
- **Every page has a sources comment on its first line:** `<!-- sources: path1, path2 -->`. Without it the refresh mode cannot tell which page a code change affects.
- **Plan before editing.** Before you write or change pages, show the plan and wait for approval. Fixing a list takes a minute, fixing twenty pages takes an hour.
- **Install nothing and send nothing yourself.** If a tool is missing, give the install command and wait. For a finished PDF, give its path. Sending is a human decision.

## Layout in the project repository

```
docs/user-guide/
├── README.md               # table of contents; link order = chapter order in the PDF
├── 01-getting-started.md
├── tasks/<task>.md         # one page per task
├── faq.md
├── troubleshooting.md
├── changelog.md            # "What's new" for the customer
├── img/                    # screenshots
├── screenshots-todo.md     # missing screenshots as checkboxes
├── VERSION
├── .doc-state.json         # state for the refresh mode, guide language
├── .leak-patterns.txt      # optional project-specific scan patterns
├── build/                  # generated, in .gitignore
└── output/                 # finished PDFs, in .gitignore
```

## Skill resources

Paths are relative to the directory that contains this SKILL.md. In the reference files `<skill>` stands for that directory.

- `assets/task-template.md`: template of a task page
- `assets/doc-state.example.json`: format of the state file
- `assets/leak-patterns.txt`: default scan patterns
- `assets/mark.js`: run in the application's page, draws a frame and a step number on an element before a screenshot
- `scripts/check_tools.sh`: checks for pandoc, typst, xelatex, soffice, mmdc, pdftotext, git, the font
- `scripts/verify_labels.py [docs] [code_dirs...]`: checks that every bolded label exists in the code
- `scripts/build_pdf.py`: assembles and compiles the PDF, detects a draft by itself; `--reference-doc <template.docx>` builds it in the user's own DOCX template
- `scripts/scan_leaks.py <pdf|docx|md|directory>`: looks for internal data

Run the scripts instead of reproducing their logic by hand. They give the same result every time.

## Final report (every mode)

Keep it short: what was created or changed (files), the version, open TODOs and missing screenshots, the `verify_labels.py` result, and for a PDF also the FINAL/DRAFT status and the leak scan result. Leave out the steps you took.
