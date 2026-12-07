# Importing an existing guide

The user has a guide outside `docs/user-guide/`: an old manual in Word or PDF, or a DOCX exported by this skill that someone then edited. The goal is to keep what that document knows and the code does not (business rules, contacts, explanations a person wrote) while every step still follows from the code.

## 1. Convert to text

Run the commands from the project root and put the output in `docs/user-guide/build/import/`, which is ignored by git. The source file stays where it is.

- DOCX: `pandoc <file>.docx -t gfm --extract-media=docs/user-guide/build/import -o docs/user-guide/build/import/source.md`. Pictures land in `build/import/media/`.
- PDF: `pdftotext -layout <file>.pdf docs/user-guide/build/import/source.txt`. Pictures are lost, and headings and lists come out as plain lines, so read the structure from the text.
- Markdown, HTML, ODT: `pandoc <file> -t gfm -o docs/user-guide/build/import/source.md`.
- A scanned PDF gives empty text. Say so and ask for the source file; OCR is out of scope.

Then `python3 <skill>/scripts/scan_leaks.py <the source file>`. An old manual written for the team can hold test accounts or internal addresses, and they must not move into the new guide unnoticed.

## 2. Check the content against the code

The old document is a lead, not a source. For every task it describes, find the screen in the code and sort what it says:

| The document says                            | Action                                                     |
| -------------------------------------------- | ---------------------------------------------------------- |
| matches the code                             | use it, labels copied verbatim from the code               |
| a label or step the code no longer has       | fix it from the code, list it in the plan                  |
| a task the code does not have                | leave it out, list it in the plan, the user decides        |
| knowledge the code cannot show               | keep it as a manual fragment (`manual:start`/`manual:end`) |
| a task in the code the document lacks        | propose a new page                                         |

Run `python3 <skill>/scripts/verify_labels.py docs/user-guide/build/import <code directories>` for a quick list of labels that no longer exist.

## 3. Plan and wait

Use the format of `references/examples.md`: the task list (no guide yet) or the refresh plan (guide exists), with a column saying where each item came from: the document, the code, or both. Mark what you leave out and why. Write nothing before approval.

## 4. Write

- **No `docs/user-guide/` yet:** continue with `references/creating.md` from step 4. The language and the audience usually follow from the document; ask only about what it leaves open. If the document has a version number, start `VERSION` above it rather than at 0.1.0, so the customer does not see the number go back.
- **The guide exists:** edit only the pages in the approved plan, as in `references/refreshing.md` step 6. Someone's edits in an exported DOCX are a person's knowledge: carry them into the matching page, inside manual markers unless they only fix a label or a typo.
- Pictures from `build/import/media/` that still match the screen: copy them to `img/` under the `<task>-<step>.png` name. The others become entries in `screenshots-todo.md`.
- Every page still gets its sources comment, listing the code it was checked against.

Finish with the checks and report from the creation or refresh mode.
