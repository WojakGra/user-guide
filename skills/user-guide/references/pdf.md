# Building the PDF

## 1. Tools

Run `python3 <skill>/scripts/check_tools.py`. You need pandoc and at least one engine: typst (preferred, fast, small install) or xelatex. `mmdc` is needed only for Mermaid diagrams, `pdftotext` for the leak scan. A build from a DOCX template (section 3) needs pandoc only; LibreOffice (`soffice`) is optional and turns the DOCX into a PDF.

If pandoc, typst or pdftotext is missing and `uv` is installed, first offer the PyPI tools (SKILL.md, after the list of scripts). Otherwise, or for what PyPI does not have, give the install command for the user's system and wait, e.g.:

- macOS: `brew install pandoc typst poppler`
- Windows: `winget install JohnMacFarlane.Pandoc Typst.Typst`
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
- puts `history.md` last, linked or not, so every PDF ends with the document history,
- marks the result as DRAFT when there are open TODOs, unchecked items in `screenshots-todo.md` or missing images,
- tries typst, then xelatex, and builds with the default font when the requested one is missing.

Leave the version alone in this step. The creation and refresh modes change it.

## 3. DOCX, plain or in the user's own template

When the user wants a file they can edit in Word, add `--docx`: the guide comes out in pandoc's default styles. When they have a company template in DOCX, add `--reference-doc <path to the .docx>` instead, and the guide takes that template's styles. Either way the script writes `output/<name>.docx` and, if LibreOffice is installed, `output/<name>-libreoffice.pdf` next to it, under its own name so it never replaces the typst PDF of the same version. Without LibreOffice it stops at the DOCX and says so: the user opens it in Word and exports the PDF. For the usual typst PDF as well, run the build a second time without these options, in either order.

The script checks the DOCX for what makes Word report "unreadable content" (XML that does not parse, missing relationships or content types, lists pointing at definitions that are not there) and exits with 2, listing the problems, when it finds any. Do not hand over such a file: Word offers to repair it and the user sees a broken document. Pandoc drops a template's picture bullets but keeps the lists that use them; the script puts them back, so that case passes.

Edits made in the DOCX do not flow back into the guide by themselves. Bring them back with `references/importing.md`, otherwise the next build overwrites them.

The LibreOffice PDF has no table of contents, because the contents in the DOCX are a field that only Word fills in. For a PDF with one, the user opens the DOCX in Word, accepts the prompt to update fields and exports the PDF there. Word also keeps the template more faithfully, so offer that route when the layout matters.

The template gives:

- the styles (headings, body text, tables, lists, captions), fonts and colours,
- the page size and margins,
- the header and footer, including a logo placed there.

It does not give its own content: a ready-made cover page, text or form fields in the template are ignored. Pandoc writes into the standard style names (`Heading 1`, `Body Text`, `Title`, `Table`…). A template that uses its own style names has to be remapped once: `pandoc -o template.docx --print-default-data-file reference.docx`, then restyle that file in Word to match the company look.

`--font` does not apply here, the fonts come from the template.

## 4. Verification

- `python3 <skill>/scripts/scan_leaks.py <path to the PDF>`. Show every hit with its context. Until a person has explained the hits, do not call the document ready to send. After a build with a DOCX template, scan the DOCX as well (`scan_leaks.py <path to the DOCX>`): it is the file the user exports from Word, and its headers and footers carry the template's own text, which is in no page of the guide.
- `pdftotext -enc UTF-8 <pdf> - | head -n 60` (without `-enc`, Windows prints a Latin-1 code page and correct letters look broken): check that the guide's non-ASCII characters came out right (e.g. ą ę ł ż in Polish) and that the table of contents makes sense.
- A hit a person has looked at and accepted (e.g. the application's own error message that mentions `localhost`) comes back on every build. Only after they accept it, add a regex for that line to `docs/user-guide/.leak-allow.txt`: the scan then counts it instead of listing it. Make the regex match the accepted sentence, not just the pattern (`localhost` alone would hide every future leak of it). Never add a hit nobody has accepted.
- If the project has internal domains, environment names or table names that are missing from `docs/user-guide/.leak-patterns.txt`, propose adding them.

## 5. Report

Path to the PDF (and to the DOCX, when a template was used), version, FINAL/DRAFT (and for DRAFT, why), script warnings (font, diagrams, dropped links), scan result. Send nothing.

## Limitations

- Pandoc's default template puts the title on the first page, not on a separate cover. A cover with a logo needs a custom template (`--template`).
- With a DOCX template only a PDF exported from Word has a table of contents (section 3).
- Pandoc supports typst as an engine from version 3.1.x. On an older version only xelatex works.
- The title, the draft banner and the placeholders for missing images exist in English and Polish. Other languages get the English ones: pass `--title` and add the language to `STRINGS` in `build_pdf.py`.
