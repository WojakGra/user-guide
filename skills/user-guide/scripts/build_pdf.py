#!/usr/bin/env python3
"""Assembles the guide from docs/user-guide and compiles it to PDF with Pandoc.

Usage:
  python3 build_pdf.py [--docs docs/user-guide] [--project "Name"] [--author "Company"]
                       [--title "Title"] [--lang en] [--font "IBM Plex Sans"]
                       [--docx] [--reference-doc template.docx]

Engine: typst, falling back to xelatex. The script installs nothing. Without the
pandoc or typst commands it uses the pypandoc_binary and typst packages when
uv run --with added them (tools.py).
With --docx the guide is built as DOCX in pandoc's default styles, with
--reference-doc in the styles of that template; either DOCX is checked for what
makes Word report unreadable content, then converted to <name>-libreoffice.pdf
by LibreOffice when it is installed.
Language: --lang, else "lang" in .doc-state.json, else "en".
A draft (-DRAFT) is produced automatically when there are open TODOs,
unchecked items in screenshots-todo.md or missing images.
"""

import argparse
import datetime
import json
import posixpath
import re
import shutil
import sys
import unicodedata
import zipfile
from pathlib import Path
from urllib.parse import unquote
from xml.etree import ElementTree

import tools

LINK = re.compile(r"\]\(([^)#\s]+\.md)\)")
PAGE_LINK = re.compile(r"(?<!!)\[([^\]]+)\]\(([^)#\s]+\.md)(?:#[^)\s]*)?\)")
HEADING = re.compile(r"^#{1,6} .*$", re.M)
IMG = re.compile(r'!\[([^\]]*)\]\(([^)\s]+)(?:\s+"[^"]*")?\)')
COMMENT = re.compile(r"<!--.*?-->", re.S)
TODO = re.compile(r"<!--\s*TODO", re.I)
MERMAID = re.compile(r"```mermaid[^\n]*\n(.*?)```", re.S)
OPEN_SHOT = re.compile(r"^\s*[-*] \[ \]", re.M)
SKIP_FILES = {"README.md", "screenshots-todo.md"}
SKIP_DIRS = {"build", "output"}
NUMBERING = "word/numbering.xml"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
PKG_REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"
CT = "{http://schemas.openxmlformats.org/package/2006/content-types}"

# shortcut: the text this script puts into the PDF exists in en and pl only, other languages get en; add a row when a guide needs one
STRINGS = {
    "en": {
        "file": "user-guide",
        "title": "{project} – User Guide",
        "version": "Version {version}",
        "draft": "DRAFT – do not send to the customer",
        "no_image": "Missing screenshot: {alt}",
        "no_diagram": "Diagram omitted",
        "toc": "Table of Contents",
    },
    "pl": {
        "file": "instrukcja",
        "title": "{project} – instrukcja użytkownika",
        "version": "Wersja {version}",
        "draft": "WERSJA ROBOCZA – nie wysyłać klientowi",
        "no_image": "Brak zrzutu: {alt}",
        "no_diagram": "Diagram pominięty",
        "toc": "Spis treści",
    },
}


def pages(docs):
    """Every guide page under docs, alphabetically."""
    return [
        p.resolve()
        for p in sorted(docs.rglob("*.md"))
        if p.name not in SKIP_FILES and not SKIP_DIRS & set(p.relative_to(docs).parts)
    ]


def chapter_order(docs):
    """Order of the links in README.md; alphabetical when README links no page.
    history.md always comes last, linked or not: the document history belongs in every PDF."""
    files = []
    readme = docs / "README.md"
    if readme.is_file():
        for rel in LINK.findall(readme.read_text(encoding="utf-8")):
            path = (docs / rel).resolve()
            if path.is_file() and path.is_relative_to(docs) and path not in files:
                files.append(path)
    files = files or pages(docs)
    history = (docs / "history.md").resolve()
    if history.is_file():
        files = [f for f in files if f != history] + [history]
    return files


def slug(text):
    """ASCII slug. NFKD splits off most diacritics; ł has no decomposition."""
    text = unicodedata.normalize("NFKD", text.lower().replace("ł", "l"))
    text = text.encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-") or "app"


def guide_lang(docs, arg):
    if arg:
        return arg
    try:
        state = json.loads((docs / ".doc-state.json").read_text(encoding="utf-8"))
        return state.get("lang") or "en"
    except (OSError, ValueError, AttributeError):
        return "en"


def font_available(font):
    """True/False, or None when it cannot be checked (no fc-list)."""
    if not shutil.which("fc-list"):
        return None
    out = tools.run(["fc-list"]).stdout
    return font.lower() in out.lower()


class Builder:
    def __init__(self, docs, build, files, strings):
        self.docs, self.build, self.s = docs, build, strings
        # one heading id per page, so links between pages can point inside the PDF
        self.anchors = {
            f: "page-" + slug(f.relative_to(docs).with_suffix("").as_posix())
            for f in files
        }
        self.mmdc = shutil.which("mmdc")
        self.todos = 0
        self.diagrams = 0
        self.missing_images = []
        self.warnings = []

    def process(self, path):
        text = path.read_text(encoding="utf-8")
        self.todos += len(TODO.findall(text))
        text = COMMENT.sub("", text)
        text = HEADING.sub(
            lambda m: f"{m.group(0).rstrip()} {{#{self.anchors[path]}}}", text, count=1
        )
        text = PAGE_LINK.sub(lambda m: self._page_link(m, path), text)
        text = IMG.sub(lambda m: self._image(m, path), text)
        text = MERMAID.sub(self._mermaid, text)
        return text.strip() + "\n"

    def _page_link(self, m, path):
        label, target = m.group(1), (path.parent / m.group(2)).resolve()
        if target in self.anchors:
            return f"[{label}](#{self.anchors[target]})"
        self.warnings.append(
            f"{path.relative_to(self.docs)}: link to {m.group(2)} dropped, "
            "that page is not in the PDF."
        )
        return label

    def _image(self, m, path):
        alt, target = m.group(1), m.group(2)
        if re.match(r"^(https?:|data:)", target):
            return m.group(0)
        resolved = (path.parent / target).resolve()
        if not resolved.is_file():
            self.missing_images.append(f"{path.relative_to(self.docs)} → {target}")
            return f"*[{self.s['no_image'].format(alt=alt or target)}]*"
        return f"![{alt}]({resolved.as_posix()})"

    def _mermaid(self, m):
        self.diagrams += 1
        n = self.diagrams
        omitted = f"*[{self.s['no_diagram']}]*\n"
        if not self.mmdc:
            if n == 1:
                self.warnings.append("mermaid-cli (mmdc) not found, diagrams omitted.")
            return omitted
        src = self.build / f"diagram-{n}.mmd"
        png = self.build / f"diagram-{n}.png"
        src.write_text(m.group(1), encoding="utf-8")
        r = tools.run([self.mmdc, "-i", str(src), "-o", str(png), "-b", "white", "-s", "2"])
        if r.returncode != 0 or not png.is_file():
            self.warnings.append(
                f"Diagram {n} failed to render: {r.stderr.strip()[:200]}"
            )
            return omitted
        return f"![]({png.as_posix()})\n"


def compile_pdf(src, pdf, font, cwd):
    typst_package = tools.typst_package()
    engines = [e for e in ("typst", "xelatex") if shutil.which(e)]
    engines += ["typst (package)"] if typst_package else []
    errors = []
    for engine in engines:
        for f in ([font] if font else []) + [None]:
            opts = ["--toc", "-V", "papersize=a4"] + (["-V", f"mainfont={f}"] if f else [])
            if typst_package and engine == "typst (package)":
                error = compile_typst_package(typst_package, src, pdf, opts, cwd)
            else:
                cmd = [tools.pandoc(), str(src), "-o", str(pdf), f"--pdf-engine={engine}"]
                r = tools.run(cmd + opts, cwd=cwd)
                error = r.returncode and (r.stderr.strip()[:300] or f"exited with {r.returncode}")
            if not error:
                return engine, f, errors
            errors.append(f"{engine} ({f or 'default font'}): {error}")
    if not engines:
        errors.append("No PDF engine: install typst or xelatex.")
    return None, None, errors


def compile_typst_package(typst, src, pdf, opts, cwd):
    """What --pdf-engine=typst does, with the typst package instead of the command:
    pandoc writes Typst with the images copied next to it, typst compiles it.
    Returns the error, or None."""
    typ = Path(cwd) / "guide.typ"
    cmd = [tools.pandoc(), str(src), "-s", "-t", "typst", "--extract-media=media"]
    r = tools.run(cmd + ["-o", str(typ)] + opts, cwd=cwd)
    if r.returncode:
        return r.stderr.strip()[:300] or f"pandoc exited with {r.returncode}"
    try:
        typst.compile(str(typ), output=str(pdf), root=str(cwd))
    except typst.TypstError as e:
        return str(e)[:300]
    return None


def compile_docx(src, docx, reference, toc_title, cwd):
    """DOCX in the styles of the reference document (pandoc's own without one), with
    a table of contents when toc_title is given. Returns pandoc's error, or None."""
    cmd = [tools.pandoc(), str(src), "-o", str(docx)]
    if reference:
        cmd.append(f"--reference-doc={reference}")
    if toc_title:  # pandoc does not translate this heading in DOCX
        cmd += ["--toc", "-M", f"toc-title={toc_title}"]
    r = tools.run(cmd, cwd=cwd)
    if r.returncode:
        return r.stderr.strip()[:300] or f"pandoc exited with {r.returncode}"
    if reference:
        restore_pic_bullets(docx, reference)
    return None


def read_part(docx, name):
    try:
        with zipfile.ZipFile(docx) as z:
            return z.read(name).decode("utf-8")
    except (OSError, KeyError, zipfile.BadZipFile):
        return None


def restore_pic_bullets(docx, template):
    """pandoc drops <w:numPicBullet> from the template's numbering.xml but keeps the
    w:lvlPicBulletId references to them, and Word then reports unreadable content.
    Puts the template's picture bullets back. Returns True when it changed the DOCX."""
    tpl, num = read_part(template, NUMBERING), read_part(docx, NUMBERING)
    if not tpl or not num or "<w:numPicBullet" in num or "w:lvlPicBulletId" not in num:
        return False  # nothing lost, or pandoc fixed it
    bullets = "".join(re.findall(r"<w:numPicBullet\b.*?</w:numPicBullet>", tpl, re.S))
    root_tpl = re.search(r"<w:numbering\b[^>]*>", tpl)
    root_out = re.search(r"<w:numbering\b[^>]*>", num)
    if not bullets or not root_tpl or not root_out:
        return False
    root_out = root_out.group(0)
    have = set(re.findall(r"xmlns:(\w+)=", root_out))
    extra = "".join(
        f' xmlns:{p}="{u}"'
        for p, u in re.findall(r'xmlns:(\w+)="([^"]+)"', root_tpl.group(0))
        if p not in have
    )
    num = num.replace(root_out, root_out[:-1] + extra + ">" + bullets, 1)
    tmp = docx.with_name(docx.name + ".tmp")
    with zipfile.ZipFile(docx) as src, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as out:
        for i in src.infolist():
            # by name: passing the source ZipInfo makes writestr overwrite its CRC and size
            data = num.encode("utf-8") if i.filename == NUMBERING else src.read(i.filename)
            out.writestr(i.filename, data)
    tmp.replace(docx)
    return True


def docx_problems(docx):
    """What makes Word report unreadable content, as far as the standard library can
    tell: parts that do not parse, missing relationship targets or ids, parts without a
    content type, numbering that points at nothing. Returns a list, empty when fine."""
    try:
        z = zipfile.ZipFile(docx)
    except (OSError, zipfile.BadZipFile):
        return ["not a DOCX (zip) file"]
    problems, xml = [], {}
    with z:
        names = {n for n in z.namelist() if not n.endswith("/")}
        for n in sorted(names):
            if n.endswith((".xml", ".rels")):
                try:
                    xml[n] = ElementTree.fromstring(z.read(n))
                except ElementTree.ParseError as e:
                    problems.append(f"{n}: {e}")
    types = xml.get("[Content_Types].xml")
    if types is None:
        return problems + ["[Content_Types].xml missing or broken"]
    defaults = {e.get("Extension", "").lower() for e in types.iter(CT + "Default")}
    overrides = {e.get("PartName", "").lower() for e in types.iter(CT + "Override")}
    for n in sorted(names - {"[Content_Types].xml"}):
        if "/" + n.lower() not in overrides and n.rsplit(".", 1)[-1].lower() not in defaults:
            problems.append(f"{n}: no content type")
    # "" is the package itself, its relationships are _rels/.rels
    for part in [""] + sorted(xml):
        if part.endswith(".rels") or part == "[Content_Types].xml":
            continue
        folder, base = posixpath.split(part)
        rels = xml.get(posixpath.join(folder, "_rels", base + ".rels"))
        ids = set()
        for rel in [] if rels is None else rels.iter(PKG_REL + "Relationship"):
            ids.add(rel.get("Id"))
            target = unquote(rel.get("Target", ""))
            if rel.get("TargetMode") != "External":
                path = target[1:] if target.startswith("/") else posixpath.join(folder, target)
                if posixpath.normpath(path) not in names:
                    problems.append(f"{part}: relationship {rel.get('Id')} → missing {target}")
        if part not in xml:
            continue
        used = {v for el in xml[part].iter() for k, v in el.attrib.items() if k.startswith(R)}
        problems += [f"{part}: relationship {i} not defined" for i in sorted(used - ids)]
    numbering = xml.get(NUMBERING)
    if numbering is not None:
        def vals(tag, attr):
            return {e.get(W + attr) for e in numbering.iter(W + tag)}
        for missing in sorted(vals("lvlPicBulletId", "val") - vals("numPicBullet", "numPicBulletId")):
            problems.append(f"{NUMBERING}: picture bullet {missing} not defined")
        for missing in sorted(vals("abstractNumId", "val") - vals("abstractNum", "abstractNumId")):
            problems.append(f"{NUMBERING}: list definition {missing} not defined")
    return problems


def docx_to_pdf(docx, outdir):
    """PDF of the DOCX in outdir, made by LibreOffice. Returns why there is none, or None.
    soffice can exit 0 without writing anything, so the file decides: the caller removes
    a PDF left by an earlier run first."""
    pdf = outdir / docx.with_suffix(".pdf").name
    soffice = tools.soffice()
    if not soffice:
        return "LibreOffice (soffice) not found"
    r = tools.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", str(outdir), str(docx)])
    if not pdf.is_file():
        return f"LibreOffice failed: {(r.stderr or r.stdout).strip()[:300]}"
    return None


def main():
    tools.utf8_output()
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--docs", default="docs/user-guide")
    ap.add_argument("--project", default=Path.cwd().name)
    ap.add_argument("--author", default="")
    ap.add_argument("--title")
    ap.add_argument("--lang")
    ap.add_argument("--font", default="IBM Plex Sans")
    ap.add_argument("--docx", action="store_true", help="build an editable DOCX")
    ap.add_argument(
        "--reference-doc", help="a .docx template whose styles the DOCX takes, implies --docx"
    )
    a = ap.parse_args()

    reference = Path(a.reference_doc).resolve() if a.reference_doc else None
    if reference and not reference.is_file():
        sys.exit(f"Template not found: {reference}")
    if not tools.pandoc():
        sys.exit(
            "pandoc not found. Install it and run again; this script installs nothing."
        )
    docs = Path(a.docs).resolve()
    if not docs.is_dir():
        sys.exit(f"Guide directory not found: {docs}")
    build, out = docs / "build", docs / "output"
    build.mkdir(exist_ok=True)
    out.mkdir(exist_ok=True)

    files = chapter_order(docs)
    if not files:
        sys.exit(f"No chapters (.md) in {docs}")
    lang = guide_lang(docs, a.lang)
    s = STRINGS.get(lang.split("-")[0].lower(), STRINGS["en"])
    b = Builder(docs, build, files, s)
    body = "\n\n".join(b.process(f) for f in files)
    unlinked = [p for p in pages(docs) if p not in files]
    if unlinked:
        b.warnings.append(
            "Not linked in README.md, left out of the PDF: "
            + ", ".join(p.relative_to(docs).as_posix() for p in unlinked)
        )

    shots = docs / "screenshots-todo.md"
    open_shots = (
        len(OPEN_SHOT.findall(shots.read_text(encoding="utf-8")))
        if shots.is_file()
        else 0
    )
    draft = bool(b.todos or open_shots or b.missing_images)

    vf = docs / "VERSION"
    version = vf.read_text(encoding="utf-8").strip() if vf.is_file() else "0.1.0"
    meta = {
        "title": a.title or s["title"].format(project=a.project),
        "subtitle": s["version"].format(version=version)
        + (f" · {s['draft']}" if draft else ""),
        "date": datetime.date.today().isoformat(),
        "lang": lang,
    }
    if a.author:
        meta["author"] = a.author
    header = (
        "---\n"
        + "\n".join(
            f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in meta.items()
        )
        + "\n---\n\n"
    )
    src = build / "guide.md"
    src.write_text(header + body, encoding="utf-8")

    pdf = (
        out
        / f"{s['file']}-{slug(a.project)}-v{version}{'-DRAFT' if draft else ''}.pdf"
    )
    if a.docx or reference:  # fonts come from the template or Word, --font does not apply
        docx = pdf.with_suffix(".docx")
        error = compile_docx(src, docx, reference, s["toc"], build)
        if error:
            print(f"Could not build the DOCX:\n{error}")
            return 2
        print(f"DOCX: {docx}")
        broken = docx_problems(docx)
        if broken:
            print("The DOCX is broken, Word will report unreadable content:")
            print("\n".join(broken))
            return 2
        # The contents are a field that Word fills in and LibreOffice leaves empty,
        # so LibreOffice converts a copy without one. The DOCX above stands either way.
        # Its own name, so it does not replace a typst PDF of the same version.
        pdf = out / f"{docx.stem}-libreoffice.pdf"
        plain = build / f"{pdf.stem}.docx"
        pdf.unlink(missing_ok=True)  # one from an earlier run would pass for this run's
        no_pdf = compile_docx(src, plain, reference, None, build) or docx_to_pdf(plain, out)
        engine = "none, DOCX only" if no_pdf else "libreoffice"
        b.warnings.append(
            f"No PDF ({no_pdf}). Open the DOCX in Word and export it to PDF."
            if no_pdf
            else "The PDF has no table of contents, LibreOffice cannot fill it in. "
            "For one, open the DOCX in Word, update the contents and export the PDF there."
        )
    else:
        no_pdf = None
        font_ok = font_available(a.font)
        if font_ok is False:
            b.warnings.append(f"Font {a.font} is not installed, used the default font.")
        engine, font_used, errors = compile_pdf(
            src, pdf, None if font_ok is False else a.font, build
        )
        if not engine:
            print("Could not build the PDF:")
            print("\n".join(errors))
            return 2
        if a.font and font_ok is not False and font_used is None:
            b.warnings.append(f"Compiling with font {a.font} failed, used the default font.")

    if not no_pdf:
        print(f"PDF: {pdf}")
    print(
        f"Status: {'DRAFT' if draft else 'FINAL'} | version {version} | language {lang} | "
        f"engine {engine} | chapters {len(files)}"
    )
    if b.todos:
        print(f"Open TODOs: {b.todos}")
    if open_shots:
        print(f"Missing screenshots (screenshots-todo.md): {open_shots}")
    for item in b.missing_images:
        print(f"Missing image: {item}")
    for w in b.warnings:
        print(f"Warning: {w}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
