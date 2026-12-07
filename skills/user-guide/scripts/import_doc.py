#!/usr/bin/env python3
"""Turns an existing guide into text for the import mode (references/importing.md).

Usage: python3 import_doc.py <file> [--out docs/user-guide/build/import]
PDF → <out>/source.txt (pdftotext, else pypdf). Pictures are lost.
DOCX, ODT, HTML, Markdown → <out>/source.md (pandoc), pictures in <out>/media.
"""

import argparse
import sys
from pathlib import Path

import tools


def main():
    tools.utf8_output()
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("file")
    ap.add_argument("--out", default="docs/user-guide/build/import")
    a = ap.parse_args()
    src, out = Path(a.file).resolve(), Path(a.out).resolve()
    if not src.is_file():
        sys.exit(f"File not found: {src}")
    out.mkdir(parents=True, exist_ok=True)

    if src.suffix.lower() == ".pdf":
        try:
            text = tools.pdf_text(src)
        except RuntimeError as e:
            sys.exit(str(e))
        if not text.strip():
            sys.exit("The PDF has no text, it is probably scanned. Ask for the source file.")
        target = out / "source.txt"
        target.write_text(text, encoding="utf-8")
    else:
        pandoc = tools.pandoc()
        if not pandoc:
            sys.exit("pandoc not found. Install it and run again; this script installs nothing.")
        target = out / "source.md"
        # run in out, so the picture paths in source.md are relative to it
        cmd = [pandoc, str(src), "-t", "gfm", "--extract-media=.", "-o", str(target)]
        r = tools.run(cmd, cwd=out)
        if r.returncode:
            sys.exit(f"pandoc failed: {r.stderr.strip()[:300] or r.returncode}")
    print(f"Text: {target}")


if __name__ == "__main__":
    main()
