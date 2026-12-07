"""Finds the external tools the scripts call, on Windows, macOS and Linux.

The system's own tool comes first. Without it, the PyPI package that
`uv run --with pypandoc_binary --with typst --with pypdf` adds takes its place
(SKILL.md, "Python and tools"). Only the standard library is required: the packages
are imported when they are there.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path


def utf8_output():
    """Print UTF-8 even where the console or pipe uses a code page (Windows)."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def run(cmd, **kw):
    """subprocess.run with text decoded as UTF-8, whatever the system code page."""
    return subprocess.run(
        cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw
    )


def pandoc():
    """Path to pandoc: the installed one, else the one in pypandoc_binary. None if neither."""
    found = shutil.which("pandoc")
    if found:
        return found
    try:
        import pypandoc

        return pypandoc.get_pandoc_path()
    except (ImportError, OSError):
        return None


def typst_package():
    """The typst package, used when there is no typst command. None otherwise."""
    if shutil.which("typst"):
        return None
    try:
        import typst

        return typst
    except ImportError:
        return None


def soffice():
    """LibreOffice, also where its installer leaves it off PATH (Windows, macOS)."""
    found = shutil.which("soffice") or shutil.which("libreoffice")
    if found:
        return found
    for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)")):
        if base and (Path(base) / "LibreOffice/program/soffice.exe").is_file():
            return str(Path(base) / "LibreOffice/program/soffice.exe")
    mac = Path("/Applications/LibreOffice.app/Contents/MacOS/soffice")
    return str(mac) if mac.is_file() else None


def pdf_source():
    """What reads text out of a PDF: "pdftotext", "pypdf" or None."""
    if shutil.which("pdftotext"):
        return "pdftotext"
    try:
        import pypdf  # noqa: F401

        return "pypdf"
    except ImportError:
        return None


def pdf_text(path, layout=True):
    """Text of a PDF, pages separated by form feeds. Raises RuntimeError on failure."""
    source = pdf_source()
    if source == "pdftotext":
        r = run(["pdftotext", "-enc", "UTF-8", *(["-layout"] * layout), str(path), "-"])
        if r.returncode:
            raise RuntimeError(f"pdftotext failed for {path}: {r.stderr.strip()}")
        return r.stdout
    if source == "pypdf":
        import pypdf

        mode = "layout" if layout else "plain"
        try:
            pages = pypdf.PdfReader(str(path)).pages
            return "\f".join(p.extract_text(extraction_mode=mode) for p in pages)
        except Exception as e:  # pypdf raises many types for a damaged file
            raise RuntimeError(f"pypdf could not read {path}: {e}") from e
    raise RuntimeError("Neither pdftotext (poppler) nor pypdf found.")
