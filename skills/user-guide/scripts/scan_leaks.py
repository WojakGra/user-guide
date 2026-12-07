#!/usr/bin/env python3
"""Looks in the guide for data that must not reach the customer.

Usage: python3 scan_leaks.py <file.pdf | file.docx | file.md | directory> [...]
                             [--patterns file ...]
Patterns: the skill's assets/leak-patterns.txt plus the project's .leak-patterns.txt,
looked up next to each target, up to three directories above it and in docs/user-guide.
A line that matches a regex in the project's .leak-allow.txt (same places) is a hit a
person has already accepted: it is counted, not listed.
HTML comments in markdown are skipped, because they do not reach the PDF.
A DOCX is read with its headers, footers, notes and link targets.
Exit code: 0 - no hits, 1 - hits for a person to review.
"""

import html
import re
import sys
import zipfile
from pathlib import Path

import tools

DEFAULT = Path(__file__).resolve().parent.parent / "assets" / "leak-patterns.txt"
PROJECT_FILE = ".leak-patterns.txt"
ALLOW_FILE = ".leak-allow.txt"
COMMENT = re.compile(r"<!--.*?-->", re.S)
DOCX_PART = re.compile(r"word/(document|header\d*|footer\d*|footnotes|endnotes)\.xml")
DOCX_PARAGRAPH = re.compile(r"<w:p(?:\s[^>]*)?>.*?</w:p>", re.S)
DOCX_TEXT = re.compile(r"<w:t(?:\s[^>]*)?>([^<]*)</w:t>")
DOCX_LINK = re.compile(r'<Relationship\b[^>]*TargetMode="External"[^>]*>')


def project_pattern_files(args, name=PROJECT_FILE):
    """Candidates that do not depend on the directory the script is run from."""
    found = [Path("docs/user-guide") / name]
    for a in args:
        p = Path(a).resolve()
        found += [d / name for d in [p, *p.parents][:4]]
    return found


def load_patterns(files):
    patterns, loaded = [], []
    for f in files:
        f = f.resolve()
        if not f.is_file() or f in loaded:
            continue
        loaded.append(f)
        for line in f.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                try:
                    patterns.append((line, re.compile(line, re.IGNORECASE)))
                except re.error as e:
                    print(f"Skipped invalid pattern {line!r} in {f}: {e}", file=sys.stderr)
    return patterns, loaded


def read_text(path):
    if path.suffix.lower() == ".pdf":
        try:
            return tools.pdf_text(path)
        except RuntimeError as e:
            sys.exit(f"{e} Install poppler or scan the .md files.")
    text = path.read_text(encoding="utf-8", errors="ignore")
    # comments become blank lines so the line numbers stay right
    return COMMENT.sub(lambda m: "\n" * m.group(0).count("\n"), text)


def docx_lines(path):
    """(part:paragraph, text) for the document, its headers, footers and notes, then the
    targets of its links. A template's own text reaches the customer through these."""
    try:
        with zipfile.ZipFile(path) as z:
            parts = {n: z.read(n).decode("utf-8", errors="ignore") for n in z.namelist()}
    except zipfile.BadZipFile:
        sys.exit(f"Not a DOCX file: {path}")
    for name in sorted(parts):
        if DOCX_PART.fullmatch(name):
            for n, p in enumerate(DOCX_PARAGRAPH.findall(parts[name]), 1):
                # joined, because Word splits one word across several runs
                text = html.unescape("".join(DOCX_TEXT.findall(p)))
                if text.strip():
                    yield f"{Path(name).stem}:{n}", text
        elif name.endswith(".rels"):
            for n, link in enumerate(DOCX_LINK.findall(parts[name]), 1):
                target = re.search(r'Target="([^"]*)"', link)
                if target:
                    yield f"link:{n}", html.unescape(target.group(1))


def lines(path):
    """(position, line) pairs: a line number, or part:paragraph in a DOCX."""
    if path.suffix.lower() == ".docx":
        return docx_lines(path)
    return enumerate(read_text(path).splitlines(), 1)


def targets(arg):
    p = Path(arg)
    if p.is_dir():
        return [
            f
            for f in sorted(p.rglob("*.md"))
            if not {"build", "output"} & set(f.relative_to(p).parts)
        ]
    if not p.is_file():
        sys.exit(f"No such file: {p}")
    return [p]


def main():
    tools.utf8_output()
    args = sys.argv[1:]
    extra = []
    if "--patterns" in args:
        i = args.index("--patterns")
        extra, args = [Path(x) for x in args[i + 1 :]], args[:i]
    if not args:
        sys.exit(__doc__)
    patterns, loaded = load_patterns([DEFAULT, *project_pattern_files(args), *extra])
    if not patterns:
        sys.exit("No patterns to check.")
    print(f"Patterns: {len(patterns)} from {', '.join(str(f) for f in loaded)}")
    allow, allow_files = load_patterns(project_pattern_files(args, ALLOW_FILE))
    if allow:
        print(f"Accepted hits: {len(allow)} from {', '.join(str(f) for f in allow_files)}")
    hits = allowed = 0
    for t in [x for a in args for x in targets(a)]:
        for n, line in lines(t):
            for raw, rx in patterns:
                if rx.search(line):
                    if any(a.search(line) for _, a in allow):
                        allowed += 1
                        continue
                    hits += 1
                    print(f"{t}:{n}  [{raw}]  {line.strip()[:160]}")
    if allowed:
        print(f"Skipped {allowed} hit(s) accepted in {ALLOW_FILE}.")
    if hits:
        print(f"\nHits: {hits}. Review each one before the document goes to the customer.")
        return 1
    print("No hits.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
