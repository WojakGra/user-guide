#!/usr/bin/env python3
"""Checks the tools the user-guide skill uses. Installs nothing.

Usage: python3 check_tools.py
A tool marked "(PyPI)" comes from the packages that uv run --with adds (tools.py).
"""

import shutil
import sys

import tools

PYPI = " (PyPI)"


def first_line(cmd):
    r = tools.run(cmd)
    lines = (r.stdout or r.stderr).strip().splitlines()
    return lines[0] if lines else "found"


def report(name, path, flag, missing, note=""):
    if path:
        print(f"OK       {name:<10} {first_line([path, flag])}{note}")
    else:
        print(f"MISSING  {name:<10} {missing}")


def main():
    tools.utf8_output()
    report("pandoc", tools.pandoc(), "--version",
           "required for the PDF, the DOCX and importing a DOCX",
           "" if shutil.which("pandoc") else PYPI)
    typst = tools.typst_package()
    if typst:
        print(f"OK       {'typst':<10} typst {typst.__version__}{PYPI}")
    else:
        report("typst", shutil.which("typst"), "--version", "PDF engine (preferred)")
    report("xelatex", shutil.which("xelatex"), "--version", "PDF engine (fallback)")
    report("soffice", tools.soffice(), "--version", "only to turn a DOCX build into a PDF")
    report("mmdc", shutil.which("mmdc"), "--version", "only for Mermaid diagrams")
    if tools.pdf_source() == "pypdf":
        print(f"OK       {'pdftotext':<10} pypdf{PYPI}")
    else:
        report("pdftotext", shutil.which("pdftotext"), "-v",
               "for the leak scan of the PDF and importing a PDF")
    report("git", shutil.which("git"), "--version", "for the refresh mode")
    ok = sys.version_info >= (3, 9)
    print(f"{'OK' if ok else 'MISSING':<8} {'python':<10} Python {sys.version.split()[0]}"
          + ("" if ok else ", the scripts need 3.9+"))
    report("uv", shutil.which("uv"), "--version",
           "runs the scripts and adds the PyPI tools (SKILL.md)")

    if not shutil.which("fc-list"):
        print(f"?        {'font':<10} cannot check (no fc-list)")
    elif "ibm plex sans" in tools.run(["fc-list"]).stdout.lower():
        print(f"OK       {'font':<10} IBM Plex Sans")
    else:
        print(f"MISSING  {'font':<10} IBM Plex Sans (the PDF will use the default font)")


if __name__ == "__main__":
    main()
