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


W_NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
R_NS = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
PKG = "http://schemas.openxmlformats.org/package/2006/relationships"


def docx_file(path, numbering="", parts=None):
    """The smallest DOCX the structure check accepts, with the given <w:numbering> body."""
    path.parent.mkdir(parents=True, exist_ok=True)
    files = {
        "[Content_Types].xml": '<Types xmlns="http://schemas.openxmlformats.org/package/2006/'
        'content-types"><Default Extension="rels" ContentType="a"/>'
        '<Default Extension="xml" ContentType="b"/></Types>',
        "_rels/.rels": f'<Relationships xmlns="{PKG}">'
        '<Relationship Id="rId1" Type="t" Target="word/document.xml"/></Relationships>',
        "word/document.xml": f"<w:document {W_NS} {R_NS}><w:body><w:p><w:r>"
        "<w:t>Spis treści</w:t></w:r></w:p></w:body></w:document>",
        "word/_rels/document.xml.rels": f'<Relationships xmlns="{PKG}">'
        '<Relationship Id="rId1" Type="t" Target="numbering.xml"/></Relationships>',
        "word/numbering.xml": f"<w:numbering {W_NS}>{numbering}</w:numbering>",
        **(parts or {}),
    }
    with zipfile.ZipFile(path, "w") as z:
        for name, text in files.items():
            if text is not None:
                z.writestr(name, text)


PIC = '<w:numPicBullet w:numPicBulletId="0"><w:pict/></w:numPicBullet>'
LISTS = (
    '<w:abstractNum w:abstractNumId="1"><w:lvl w:ilvl="0"><w:lvlPicBulletId w:val="0"/>'
    '</w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="1"/></w:num>'
)


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve() / "my project"
    docs = root / "docs" / "user-guide"
    write(root / "src" / "pl.json", '{"a": "Faktury", "b": "Zatwierd\\u017a i wy\\u015blij"}')
    write(
        docs / "README.md",
        "# Guide\n- [History](history.md)\n- [Issue](tasks/issue-invoice.md)\n"
        "- [Add](tasks/add-customer.md)\n- [New](changelog.md)\n",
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
    write(
        docs / "history.md",
        "# Historia zmian\n\n| Wersja | Zmiany |\n| --- | --- |\n"
        "| 0.2.0 | **Wystaw i wyślij** to teraz **Zatwierdź i wyślij**. |\n",
    )
    write(docs / "VERSION", "0.2.0\n")
    write(docs / ".doc-state.json", '{"lang": "pl"}')

    # verify_labels: the renamed label in changelog.md and history.md is not reported, a wrong one is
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
    # hits a person has accepted stay out of the list, but are counted
    write(docs / "faq.md", "# FAQ\n\nThe app says: cannot reach localhost.\n\nSee localhost:8080.\n")
    write(docs / ".leak-allow.txt", "# accepted 2026-12-07\nThe app says: cannot reach localhost\n")
    code, out = run("scan_leaks.py", docs, cwd=tmp)
    assert code == 1 and "faq.md:5" in out and "faq.md:3" not in out, out
    assert "Skipped 1 hit(s)" in out, out
    (docs / ".leak-allow.txt").unlink()

    # scan_leaks reads a DOCX with its footers and link targets: a template's own text
    # reaches the customer there and is in no .md file
    guide_docx = Path(tmp) / "guide.docx"
    with zipfile.ZipFile(guide_docx, "w") as z:
        z.writestr("word/document.xml", "<w:p><w:r><w:t>Kliknij Faktury.</w:t></w:r></w:p>")
        z.writestr(
            "word/footer1.xml",
            '<w:p><w:pPr/><w:r><w:t xml:space="preserve">Intranet: http://local</w:t></w:r>'
            "<w:r><w:t>host:3000 &amp; more</w:t></w:r></w:p>",
        )
        z.writestr(
            "word/_rels/footer1.xml.rels",
            '<Relationship Id="r1" Target="https://staging.example.com/x" TargetMode="External"/>'
            '<Relationship Id="r2" Target="media/staging.png"/>',
        )
    code, out = run("scan_leaks.py", guide_docx, cwd=tmp)
    assert code == 1 and "guide.docx:footer1:1  [localhost]" in out, out
    assert "host:3000 & more" in out, out
    assert out.count("staging.example.com") == 1 and "media/" not in out, out
    write(Path(tmp) / "broken.docx", "not a zip")
    code, out = run("scan_leaks.py", Path(tmp) / "broken.docx", cwd=tmp)
    assert code != 0 and "Not a DOCX" in out, out

    # build_pdf: file-name slug, links between pages, language
    assert build_pdf.slug("Księgowość Żółw") == "ksiegowosc-zolw"
    assert build_pdf.guide_lang(docs, None) == "pl"
    files = build_pdf.chapter_order(docs)
    assert files == [issue, add, docs / "changelog.md", docs / "history.md"], files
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
        'echo "$@" >> "$0.args"\n'
        'while [ $# -gt 1 ]; do [ "$1" = -o ] && /bin/cp "$0.docx" "$2"; shift; done',
    )
    docx_file(fake / "pandoc.docx")
    docx_file(root / "brand.docx")
    args = ("build_pdf.py", "--project", "Księgowość Żółw", "--reference-doc", "brand.docx")
    docx_out = docs / "output" / "instrukcja-ksiegowosc-zolw-v0.2.0.docx"
    pdf_out = docs / "output" / "instrukcja-ksiegowosc-zolw-v0.2.0-libreoffice.pdf"
    typst_pdf = docx_out.with_suffix(".pdf")  # from an earlier build without --docx
    write(typst_pdf, "")
    code, out = run(*args, cwd=root, env={"PATH": str(fake)})
    assert code == 0 and docx_out.is_file(), out
    assert typst_pdf.is_file(), "a DOCX build must not delete the typst PDF"
    called = (fake / "pandoc.args").read_text(encoding="utf-8")
    assert f"--reference-doc={root / 'brand.docx'}" in called, called
    assert "toc-title=Spis treści" in called, called
    assert not pdf_out.exists() and "export it to PDF" in out, out
    # soffice --headless --convert-to pdf --outdir <dir> <docx>
    fake_tool(fake / "soffice", 'f=${6##*/}; : > "$5/${f%.docx}.pdf"')
    code, out = run(*args, cwd=root, env={"PATH": str(fake)})
    assert code == 0 and pdf_out.is_file() and f"PDF: {pdf_out}" in out, out
    assert typst_pdf.is_file(), out
    # LibreOffice leaves the contents field empty, so its PDF gets none and says so
    assert "has no table of contents" in out, out

    # --docx without a template: the same DOCX path in pandoc's default styles
    (fake / "pandoc.args").unlink()
    docx_out.unlink()
    code, out = run("build_pdf.py", "--project", "Księgowość Żółw", "--docx", cwd=root,
                    env={"PATH": str(fake)})
    called = (fake / "pandoc.args").read_text(encoding="utf-8")
    assert code == 0 and docx_out.is_file() and "--reference-doc" not in called, (out, called)

    # pandoc keeps the template's w:lvlPicBulletId but drops its <w:numPicBullet>,
    # and Word then reports unreadable content: the build puts them back
    docx_file(fake / "pandoc.docx", LISTS)
    docx_file(root / "brand.docx", PIC + LISTS)
    code, out = run(*args, cwd=root, env={"PATH": str(fake)})
    assert code == 0, out
    assert zipfile.ZipFile(docx_out).read("word/numbering.xml").decode().count("<w:numPicBullet ") == 1
    assert not build_pdf.docx_problems(docx_out)
    # without a template to take them from, the check stops the build
    code, out = run("build_pdf.py", "--project", "Księgowość Żółw", "--docx", cwd=root,
                    env={"PATH": str(fake)})
    assert code == 2 and "picture bullet 0 not defined" in out, out
    docx_file(fake / "pandoc.docx")

    # the structure check catches what makes Word refuse a file
    bad = Path(tmp) / "bad.docx"
    docx_file(bad, '<w:num w:numId="1"><w:abstractNumId w:val="7"/></w:num>', {
        "word/_rels/document.xml.rels": f'<Relationships xmlns="{PKG}">'
        '<Relationship Id="rId1" Type="t" Target="numbering.xml"/>'
        '<Relationship Id="rId2" Type="t" Target="media/gone.png"/>'
        '<Relationship Id="rId3" Type="t" Target="https://x" TargetMode="External"/>'
        "</Relationships>",
        "word/document.xml": f'<w:document {W_NS} {R_NS}><w:body r:id="rId9"/></w:document>',
        "word/media/logo.emf": "",
        "word/styles.xml": "<w:styles",
    })
    problems = "\n".join(build_pdf.docx_problems(bad))
    for expected in ("missing media/gone.png", "rId9 not defined", "logo.emf: no content type",
                     "styles.xml:", "list definition 7 not defined"):
        assert expected in problems, problems
    assert "https://x" not in problems, problems
    assert build_pdf.docx_problems(Path(tmp) / "broken.docx") == ["not a DOCX (zip) file"]

    # the copy for LibreOffice failing does not take the finished DOCX down with it,
    # and the PDF of the earlier run does not stay behind as if it were this run's
    half = Path(tmp).resolve() / "bin-half"
    fake_tool(
        half / "pandoc",
        'case "$*" in *--toc*) ;; *) echo boom >&2; exit 1 ;; esac\n'
        'while [ $# -gt 1 ]; do [ "$1" = -o ] && /bin/cp "$0.docx" "$2"; shift; done',
    )
    docx_file(half / "pandoc.docx")
    code, out = run(*args, cwd=root, env={"PATH": str(half)})
    assert code == 0 and "DOCX: " in out and "No PDF (boom)" in out, out
    assert not pdf_out.exists(), out

    # a pandoc that fails without a message still counts as a failure
    silent = Path(tmp).resolve() / "bin-silent"
    fake_tool(silent / "pandoc", "exit 1")
    code, out = run(*args, cwd=root, env={"PATH": str(silent)})
    assert code == 2 and "Could not build the DOCX" in out and "exited with 1" in out, out

    # without the commands, the PyPI packages uv run --with adds take over
    # (stand-ins here, so the test needs no network)
    mods = Path(tmp).resolve() / "mods"
    write(mods / "pypandoc" / "__init__.py",
          f"def get_pandoc_path():\n    return {str(fake / 'pandoc')!r}\n")
    write(mods / "typst" / "__init__.py",
          "class TypstError(Exception): pass\n"
          "def compile(src, output, root):\n"
          "    assert src.endswith('guide.typ'), src\n"
          "    open(output, 'w').close()\n")
    empty = Path(tmp).resolve() / "bin-empty"
    empty.mkdir()
    pypi = {"PATH": str(empty), "PYTHONPATH": str(mods)}
    code, out = run("build_pdf.py", "--project", "Księgowość Żółw", cwd=root, env=pypi)
    assert code == 0 and "engine typst (package)" in out, out
    assert "--extract-media=media" in (fake / "pandoc.args").read_text(encoding="utf-8")
    code, out = run("check_tools.py", cwd=root, env=pypi)
    assert "pandoc 3" not in out and "(PyPI)" in out, out

    # import_doc: a DOCX goes through pandoc to source.md, a missing file is an error
    code, out = run("import_doc.py", guide_docx, cwd=root, env=pypi)
    assert code == 0 and (docs / "build" / "import" / "source.md").is_file(), out
    code, out = run("import_doc.py", "nope.pdf", cwd=root, env=pypi)
    assert code != 0 and "File not found" in out, out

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
