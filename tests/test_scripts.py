#!/usr/bin/env python3
"""Smoke test for the skill's scripts. Run: python3 tests/test_scripts.py

Builds a small guide in a temporary directory and checks each script against it.
The PDF build runs only when pandoc and typst or xelatex are installed.
"""

import json
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "skills" / "user-guide" / "scripts"
sys.dont_write_bytecode = True
sys.path.insert(0, str(SCRIPTS))
import build_pdf  # noqa: E402


def run(script, *args, cwd, env=None):
    r = subprocess.run(
        [sys.executable, str(SCRIPTS / script), *map(str, args)],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
    )
    return r.returncode, r.stdout + r.stderr


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def fake_tool(path, body):
    """A stand-in executable, so the DOCX path is checked without pandoc or LibreOffice."""
    write(path, "#!/bin/sh\n" + body + "\n")
    path.chmod(0o755)


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve() / "my project"
    docs = root / "docs" / "user-guide"
    write(root / "src" / "pl.json", '{"a": "Faktury", "b": "Zatwierd\\u017a i wy\\u015blij"}')
    write(
        docs / "README.md",
        "# Guide\n- [Issue](tasks/issue-invoice.md)\n- [Add](tasks/add-customer.md)\n"
        "- [New](changelog.md)\n",
    )
    issue = docs / "tasks" / "issue-invoice.md"
    write(
        issue,
        "<!-- sources: src/pl.json -->\n\n# Jak wystawić fakturę\n\n"
        "Zobacz [Jak dodać klienta](add-customer.md) i [stare](gone.md).\n\n"
        "1. Kliknij **Faktury**, potem **Zatwierdź i wyślij**.\n",
    )
    add = docs / "tasks" / "add-customer.md"
    write(add, "# How to add a customer\n\n1. Select a customer from the list.\n")
    write(
        docs / "changelog.md",
        "# Co nowego\n\n## Wersja 0.2.0\n\n- **Zmiana:** **Wystaw i wyślij** to teraz "
        "**Zatwierdź i wyślij**.\n",
    )
    write(docs / "VERSION", "0.2.0\n")
    write(docs / ".doc-state.json", '{"lang": "pl"}')

    # verify_labels: the renamed label in changelog.md is not reported, a wrong one is
    code, out = run("verify_labels.py", docs, root, cwd=root)
    assert code == 0, out
    write(docs / "tasks" / "typo.md", "# Typo\n\nKliknij **Fakturyy**.\n")
    code, out = run("verify_labels.py", docs, root, cwd=root)
    assert code == 1 and "Fakturyy" in out, out

    # scan_leaks: plain English passes; project patterns load from any working directory
    code, out = run("scan_leaks.py", docs, cwd=root)
    assert code == 0, out
    write(docs / ".leak-patterns.txt", "intranet\\.example\n")
    write(docs / "faq.md", "# FAQ\n\nOpen http://localhost:3000 or intranet.example.\n")
    code, out = run("scan_leaks.py", docs, cwd=tmp)
    assert code == 1 and "[localhost]" in out and "[intranet\\.example]" in out, out
    write(docs / "faq.md", "# FAQ\n\nRun SELECT id FROM users, it throws a TypeError.\n")
    code, out = run("scan_leaks.py", docs, cwd=tmp)
    assert code == 1 and out.count("faq.md:3") == 2, out

    # build_pdf: file-name slug, links between pages, language
    assert build_pdf.slug("Księgowość Żółw") == "ksiegowosc-zolw"
    assert build_pdf.guide_lang(docs, None) == "pl"
    files = build_pdf.chapter_order(docs)
    assert files == [issue, add, docs / "changelog.md"], files
    b = build_pdf.Builder(docs, docs / "build", files, build_pdf.STRINGS["pl"])
    text = b.process(issue)
    assert "# Jak wystawić fakturę {#page-tasks-issue-invoice}" in text, text
    assert "[Jak dodać klienta](#page-tasks-add-customer)" in text, text
    assert "i stare." in text and len(b.warnings) == 1, (text, b.warnings)
    assert "sources" not in text

    # build_pdf --reference-doc: a DOCX in the template's styles, a PDF only with LibreOffice
    code, out = run("build_pdf.py", "--reference-doc", "nope.docx", cwd=root)
    assert code != 0 and "Template not found" in out, out
    fake = Path(tmp).resolve() / "bin"
    fake_tool(  # records its arguments, creates the file named after -o
        fake / "pandoc",
        'echo "$@" >> "$0.args"\nwhile [ $# -gt 1 ]; do [ "$1" = -o ] && : > "$2"; shift; done',
    )
    write(root / "brand.docx", "")
    args = ("build_pdf.py", "--project", "Księgowość Żółw", "--reference-doc", "brand.docx")
    docx_out = docs / "output" / "instrukcja-ksiegowosc-zolw-v0.2.0.docx"
    pdf_out = docx_out.with_suffix(".pdf")
    code, out = run(*args, cwd=root, env={"PATH": str(fake)})
    assert code == 0 and docx_out.is_file(), out
    called = (fake / "pandoc.args").read_text(encoding="utf-8")
    assert f"--reference-doc={root / 'brand.docx'}" in called, called
    assert "toc-title=Spis treści" in called, called
    assert not pdf_out.exists() and "export it to PDF" in out, out
    # soffice --headless --convert-to pdf --outdir <dir> <docx>
    fake_tool(fake / "soffice", 'f=${6##*/}; : > "$5/${f%.docx}.pdf"')
    code, out = run(*args, cwd=root, env={"PATH": str(fake)})
    assert code == 0 and pdf_out.is_file() and "PDF: " in out, out
    # LibreOffice leaves the contents field empty, so its PDF gets none and says so
    assert "has no table of contents" in out, out
    pdf_out.unlink()

    if shutil.which("pandoc"):
        ref = root / "real.docx"
        subprocess.run(
            ["pandoc", "-o", ref, "--print-default-data-file", "reference.docx"], check=True
        )
        code, out = run(*args[:-1], ref, cwd=root)
        assert code == 0, out
        text = zipfile.ZipFile(docx_out).read("word/document.xml").decode("utf-8")
        assert "Spis treści" in text and "Jak wystawić fakturę" in text, text[:2000]
        print("DOCX build: checked")
    else:
        print("DOCX build: checked with a fake pandoc only (pandoc not installed)")

    if shutil.which("pandoc") and (shutil.which("typst") or shutil.which("xelatex")):
        code, out = run("build_pdf.py", "--project", "Księgowość Żółw", cwd=root)
        assert code == 0, out
        assert (docs / "output" / "instrukcja-ksiegowosc-zolw-v0.2.0.pdf").is_file(), out
        assert "Not linked in README.md" in out and "tasks/typo.md" in out, out
        print("PDF build: checked")
    else:
        print("PDF build: skipped (pandoc with typst or xelatex not installed)")

# mark.js runs in the browser of whoever uses the skill; here only that it still parses
MARK = SCRIPTS.parent / "assets" / "mark.js"
assert MARK.is_file(), MARK
if shutil.which("node"):
    r = subprocess.run(["node", "--check", str(MARK)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    print("mark.js: syntax checked")
else:
    print("mark.js: skipped (node not installed)")

# Claude Code and Codex install the same plugin, so their manifests must agree
REPO = SCRIPTS.parents[2]
versions = {
    p: json.loads((REPO / p / "plugin.json").read_text())["version"]
    for p in (".claude-plugin", ".codex-plugin")
}
assert len(set(versions.values())) == 1, f"plugin.json versions differ: {versions}"

print("OK")
