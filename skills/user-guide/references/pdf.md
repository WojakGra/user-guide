# Building the PDF

## 1. Tools

Run `bash <skill>/scripts/check_tools.sh`. You need pandoc and at least one engine: typst (preferred, fast, small install) or xelatex. `mmdc` is needed only for Mermaid diagrams, `pdftotext` for the leak scan.

If something is missing, give the install command for the user's system and wait, e.g.:

- macOS: `brew install pandoc typst poppler`
- Debian/Ubuntu: `sudo apt install pandoc poppler-utils`, typst from GitHub releases or `cargo install typst-cli`
- Mermaid: `npm i -g @mermaid-js/mermaid-cli`

The user installs, not you.

## 2. Build

`python3 <skill>/scripts/build_pdf.py --project "<application name>" --author "<company>"`

The script:

- takes the chapter order from the links in `README.md` and warns about pages that are not linked,
- takes the language from `lang` in `.doc-state.json` (override with `--lang`),
- removes HTML comments, so sources, TODOs and manual markers stay out of the PDF,
- turns links between pages into links inside the PDF,
- renders Mermaid diagrams if `mmdc` is installed,
- marks the result as DRAFT when there are open TODOs, unchecked items in `screenshots-todo.md` or missing images,
- tries typst, then xelatex, and builds with the default font when the requested one is missing.

Leave the version alone in this step. The creation and refresh modes change it.

## 3. Verification

- `python3 <skill>/scripts/scan_leaks.py <path to the PDF>`. Show every hit with its context. Until a person has explained the hits, do not call the document ready to send.
- `pdftotext <pdf> - | head -n 60`: check that the guide's non-ASCII characters came out right (e.g. ą ę ł ż in Polish) and that the table of contents makes sense.
- If the project has internal domains, environment names or table names that are missing from `docs/user-guide/.leak-patterns.txt`, propose adding them.

## 4. Report

Path to the PDF, version, FINAL/DRAFT (and for DRAFT, why), script warnings (font, diagrams, dropped links), scan result. Send nothing.

## Limitations

- Pandoc's default template puts the title on the first page, not on a separate cover. A cover with a logo needs a custom template (`--template`).
- Pandoc supports typst as an engine from version 3.1.x. On an older version only xelatex works.
- The title, the draft banner and the placeholders for missing images exist in English and Polish. Other languages get the English ones: pass `--title` and add the language to `STRINGS` in `build_pdf.py`.
