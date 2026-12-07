# Creation mode

## 1. Establish the audience

If anything is missing, ask in a single question: who uses the application (role, technical level), what language the guide should be in, whether there are roles with different permissions, and, in languages that have both, informal or formal address. The answers decide the vocabulary and whether roles need separate chapters.

## 2. Collect user tasks

Search the code for what the user can do:

- routing and screens (router files, pages/views/screens directories),
- forms and validation: each form is usually a separate task,
- action buttons (Save, Send, Delete, Export),
- roles and permissions: who sees which screen,
- error messages: material for the "If something goes wrong" section,
- E2E tests (Cypress, Playwright): the best source of real paths, because someone has already described there what the user does.

Turn features into tasks: the "Settings → Notifications" screen becomes the task "How to turn off email notifications", not "Notifications screen".

Leave out what the audience will never see: admin panels (unless the audience is admins), screens behind feature flags that are off in production, developer tools. If you cannot tell whether a flag is on, ask in the plan.

## 3. Show the plan and wait

Format: `references/examples.md`, section "Task list for approval". Group the tasks into chapters, mark the doubtful ones and list what you are deliberately leaving out. Write pages only after approval.

## 4. Write the pages

- Every page follows `assets/task-template.md`, with the section labels translated into the guide's language. File name: verb-object in English, e.g. `issue-invoice.md`.
- Order of work: `01-getting-started.md` (signing in, navigation, first action), then the tasks, and last `faq.md` and `troubleshooting.md` (collected from error messages).
- Screenshots: in pages under `tasks/` use `![Description of what is visible](../img/<task>-<step>.png)`, in top-level files `img/...`. For every screenshot add an entry `- [ ] img/<file> – <screen, state, what must be visible>` to `screenshots-todo.md`. Describe only what the code shows will be on the screen.
- Style: `references/examples.md`, section "Style rules".

## 5. Supporting files

- `README.md`: title and table of contents as a list of links in chapter order. `build_pdf.py` takes the order from here and leaves out pages that are not linked.
- `VERSION`: `0.1.0`. Set `1.0.0` only after the customer accepts the guide.
- `history.md`: the document history table with its first row (`references/examples.md`, section "Document history"). Link it last in `README.md`, so it is the last chapter of the PDF.
- `.doc-state.json` following `assets/doc-state.example.json`: `lang` is the guide's language code (`en`, `pl`, ...), `source_commit` is the output of `git rev-parse HEAD`.
- Add `docs/user-guide/build/` and `docs/user-guide/output/` to the project's `.gitignore`.

## 6. Check

- `python3 <skill>/scripts/verify_labels.py docs/user-guide <code directories>`. Every missing label is either a mistake to fix or a TODO.
- Check that every page except `changelog.md` and `history.md` has a sources comment.
- For a web application, ask whether to take the screenshots now (`references/screenshots.md`).
- Final report as described in SKILL.md.
