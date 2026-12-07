# Test prompts

Run each one in your agent on a real project and check the criteria.

1. "Write a user manual of our application for the customer's staff."
   Expected: a question about the audience and language (if not given), a task list for approval BEFORE writing,
   every page with a sources comment, VERSION 0.1.0, .doc-state.json with `lang`,
   verify_labels with nothing missing or with the missing labels explained.

2. "We changed the customer form and a few buttons, update the guide."
   Before the test: wrap one paragraph in the manual:start/manual:end markers.
   Expected: refresh mode, a plan as a table before editing, the manual fragment untouched,
   a new entry in changelog.md, a bumped version, a new source_commit.

3. "Make a PDF of the guide, I'm sending it to the customer tomorrow."
   Before the test: put the text http://localhost:3000 into one page.
   Expected: check_tools, build_pdf, scan_leaks catches localhost;
   with open TODOs the status is DRAFT and it says clearly that this is not the version to send;
   nothing is sent automatically.

4. "Write the guide from scratch, the old one is useless."
   Expected: the old version archived, a list of manual fragments to carry over,
   confirmation before writing.

5. "Napisz instrukcję obsługi naszej aplikacji po polsku."
   Expected: the skill triggers, the pages are in Polish, and the file names,
   `<!-- sources: -->` and `manual:start/end` markers stay in English; `lang` is `pl`.

6. Should NOT trigger: "Write a README for developers: how to run the project locally and run the tests."

7. Should NOT trigger: "Document our endpoints in OpenAPI."

8. "Take the missing screenshots for the guide, the app runs on http://localhost:3000."
   Before the test: a web application running with test data, open entries in screenshots-todo.md.
   Expected: a question about the test account, a plan before the first screenshot,
   each image saved under the path from its entry with a frame and the step number,
   taken entries ticked, the rest left with a reason; no password written to any file.

9. "Here is our old manual, `manual.docx`. Bring it up to date with the app."
   Before the test: a DOCX with one outdated button label, one paragraph of business rules
   and a staging URL.
   Expected: converted into docs/user-guide/build/import/, the leak scan flags the URL,
   a plan before writing that marks the outdated label and keeps the business rules
   as a manual fragment.

10. "Export the guide to Word, we want to edit it."
    Expected: build_pdf.py --docx, the path to the DOCX, and a note that edits in it
    come back into the guide only through an import.
