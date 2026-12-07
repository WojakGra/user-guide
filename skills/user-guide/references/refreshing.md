# Refresh mode

Goal: bring the guide in line with the current code with as few changes as possible. Every unnecessary rewording is text someone has to read again before it goes to the customer, and a chance to overwrite someone's correction.

## 1. Reference point

- Read `docs/user-guide/.doc-state.json` → `source_commit`.
- No file: use `git log -1 --format=%H -- docs/user-guide` and say plainly that it is an approximation.
- `source_commit` is not in the history (rebase, squash): say so and compare from the `updated_at` date (`git log --since=<date>`).
- No git: skip steps 2–3, do step 4 and note that the refresh is incomplete.

## 2. Code changes

`git diff --name-status <source_commit>..HEAD`. Keep only what the user sees: routing, screens and UI components, i18n, forms and validation, roles and permissions, error messages. For the relevant files read the diff itself (`git diff <source_commit>..HEAD -- <file>`), not just the file name.

## 3. Mapping to pages

Map changes to pages through the `<!-- sources: ... -->` comments.

| Change in the code                          | Action                                               |
| ------------------------------------------- | ---------------------------------------------------- |
| changed label or text                       | fix in place                                         |
| changed flow (steps, fields, order)         | rewrite that page's steps                            |
| new screen or feature                       | propose a new page                                   |
| removed feature                             | propose removing the page, the user decides          |
| change in a file no page lists as a source  | "needs a decision"                                   |
| change touches a manual fragment            | "needs a manual decision", leave the fragment alone  |

## 4. Label verification

Always, even when the diff is empty: `python3 <skill>/scripts/verify_labels.py docs/user-guide <code directories>`. It catches drift the diff will not show, for example on pages without a sources comment or missed in an earlier refresh.

## 5. Plan

Format: `references/examples.md`, section "Refresh plan". Wait for approval. If nothing changed, say so in one sentence and, once confirmed, update only `source_commit`.

## 6. Editing

- Only the items from the approved plan. Leave the style of untouched text alone.
- Leave manual fragments unchanged. Next to them add `<!-- TODO: manual fragment may be out of date after the change in <file> -->`.
- Changed screen, or steps renumbered on a page whose screenshots carry step numbers: add an entry `- [ ] img/<file> – update: <what changed>` to `screenshots-todo.md`.
- Update the sources comments in the pages you edit. Add new pages to `README.md`.

## 7. Closing

- `changelog.md`: a new section at the top, under the page's top-level heading (format in `references/examples.md`). If the file does not exist yet, create it with that heading and link it in `README.md`. Write about what the user can now do differently, not about refactors.
- `VERSION`: new pages → minor, only fixes → patch.
- `history.md`: a new row for that version (`references/examples.md`, section "Document history"). If the file does not exist yet, create it and link it last in `README.md`. Before that, add a row for each author and day that changed `docs/user-guide/` without the skill since the last row: `git log --since=<date of the last row> --format='%as %an %s' -- docs/user-guide`.
- `.doc-state.json`: `version`, `source_commit` = HEAD, `updated_at` = today's date.
- If `screenshots-todo.md` has open entries and the application is a web application, ask whether to take them (`references/screenshots.md`).
- Ask whether to build the PDF (`references/pdf.md`).

## Rewriting from scratch

Only on an explicit request. First copy `docs/user-guide/` to `docs/user-guide-archive-<YYYY-MM-DD>/`. List every manual fragment from the old version, because that knowledge is lost otherwise. Carry `history.md` over to the new guide and add a row for the rewrite: the customer's record of earlier versions stays valid. Confirm with the user and continue with `references/creating.md`.
