# Screenshots mode

Takes the screenshots listed in `screenshots-todo.md` from the running application and marks on each one what the step tells the user to click or fill in.

Web applications only. For a desktop or mobile application leave the list for a person and say so.

## 1. What you need

Check all three before anything else. If one is missing, say which, leave `screenshots-todo.md` as it is and stop.

- **A browser you can drive.** A browser tool of your agent, or Playwright or Puppeteer already installed in the project (its E2E tests are a sign). It has to run JavaScript in the page and save a screenshot. Check that it starts: a package without its browser binary does not count. Install nothing.
- **The application running with test data.** Ask the user for the address and a test account in one question. The leak scan cannot read images, so whatever is on the screen reaches the customer: real names, real invoices, real email addresses. Never take screenshots from production.
- **The guide's pages.** The steps you click through are the ones written in the page, so this mode runs after creation or refresh, not before.

Use the test account only in the browser. Keep the password out of the guide, `screenshots-todo.md` and any script you leave in the repository.

## 2. Plan

Run `python3 <skill>/scripts/verify_labels.py docs/user-guide <code directories>` first. A label missing from the code means the page is wrong, and so would its screenshot be: leave those entries.

Read `screenshots-todo.md`. Show the user which entries you will take and which you will leave, with the reason (a missing label, a state you cannot produce such as a server error or an expired licence). Wait for approval.

## 3. Take each screenshot

Set the window once: 1280×800, device scale factor 2 (sharp in the PDF), light colour scheme. In Chrome DevTools MCP that is one `emulate` call with `viewport: "1280x800x2"` and `colorScheme: "light"` (each call replaces the previous settings); in Playwright `viewport: {width: 1280, height: 800}, deviceScaleFactor: 2, colorScheme: 'light'`. The Claude in Chrome extension cannot change the scale factor. Without the light scheme a dark-mode system produces dark screenshots that do not match the rest of the guide. Show the interface in the guide's `lang`, through the browser's locale or the application's language setting.

For each entry:

1. **Follow the page's steps** in the application up to the state the entry describes. If the application does not behave as the page says, stop on this entry: the page is wrong. Add `<!-- TODO: verify <what differs> -->` to the page, leave the entry unticked and move on. A screenshot that contradicts the text next to it is worse than a missing one, and correcting the page belongs to the refresh mode.
   - Type invented example values into fields. The test account's login in a picture is a leak like any other.
   - Take the focus off the last field before the picture. A focus ring reads as one more mark.
2. **Mark the step.** Evaluate the text of `<skill>/assets/mark.js` in the page (again after every page load, which removes it). In DevTools MCP pass the text inline to `evaluate_script` with `format: "script"`: a `sourcePath` outside its workspace is refused, and the skill's directory usually lies outside it. Then call `userGuideMark(<CSS selector or element>, <number>)` for the element the step tells the user to click or fill in. The number is the step's number in the page's list, so the reader can match picture and text. Find the element by the label the step bolds.
   - Mark the steps written between the previous picture on the page and this one. When there are more than three, mark the last three: with more, the picture stops pointing at anything.
   - A picture of a result (a confirmation, a filled list) has no step to mark. Frame the result without a number, `userGuideMark(<element>)`, or leave the picture unmarked.
   - Everything marked in one picture has to fit in the window. Marking scrolls only as far as it must, but it cannot keep two distant elements in view.
3. **Save the window** as PNG to the path in the entry, which is relative to `docs/user-guide/`. When the content ends well above the bottom of the window, cut the picture off below the content and keep the full width: the empty part would take half a page in the PDF, and equal widths keep the pictures at one scale.
4. **Call `userGuideMark.clear()`** before the next picture on the same page load. Marks do not follow the page when its content changes.
5. **Look at the saved image.** The frame is on the right element, the number matches the step, nothing is cut off, and the screen shows no real personal data and no developer overlay (debug toolbar, framework error badge). If something is off, take it again.
6. **Tick the entry:** `- [x]`.

## 4. Close

- Append the reason to every entry you leave unticked.
- Leave `VERSION` alone. The creation and refresh modes change it.
- Add a row to `history.md` with the current version (`references/examples.md`, section "Document history").
- Report: screenshots taken, entries left and why, and every place where the application differed from the guide. Then ask whether to build the PDF (`references/pdf.md`).

## Limitations

- The marks are a frame and a number. Arrows and free-form callouts are not supported.
- A step number is part of the image. When a refresh renumbers the steps of a page, its screenshots have to be taken again.
