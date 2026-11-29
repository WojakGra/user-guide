#!/usr/bin/env python3
"""Looks in the guide for data that must not reach the customer.

Usage: python3 scan_leaks.py <file.pdf | file.md | directory> [...] [--patterns file ...]
Patterns: the skill's assets/leak-patterns.txt plus the project's .leak-patterns.txt,
looked up next to each target, up to three directories above it and in docs/user-guide.
HTML comments in markdown are skipped, because they do not reach the PDF.
Exit code: 0 - no hits, 1 - hits for a person to review.
"""

import re
import shutil
import subprocess
import sys
from pathlib import Path

DEFAULT = Path(__file__).resolve().parent.parent / "assets" / "leak-patterns.txt"
PROJECT_FILE = ".leak-patterns.txt"
COMMENT = re.compile(r"<!--.*?-->", re.S)


def project_pattern_files(args):
    """Candidates that do not depend on the directory the script is run from."""
    found = [Path("docs/user-guide") / PROJECT_FILE]
    for a in args:
        p = Path(a).resolve()
        found += [d / PROJECT_FILE for d in [p, *p.parents][:4]]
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
        if not shutil.which("pdftotext"):
            sys.exit("pdftotext (poppler) not found. Install it or scan the .md files.")
        r = subprocess.run(
            ["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True
        )
        if r.returncode != 0:
            sys.exit(f"pdftotext failed for {path}: {r.stderr.strip()}")
        return r.stdout
    text = path.read_text(encoding="utf-8", errors="ignore")
    # comments become blank lines so the line numbers stay right
    return COMMENT.sub(lambda m: "\n" * m.group(0).count("\n"), text)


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
    hits = 0
    for t in [x for a in args for x in targets(a)]:
        for n, line in enumerate(read_text(t).splitlines(), 1):
            for raw, rx in patterns:
                if rx.search(line):
                    hits += 1
                    print(f"{t}:{n}  [{raw}]  {line.strip()[:160]}")
    if hits:
        print(f"\nHits: {hits}. Review each one before the document goes to the customer.")
        return 1
    print("No hits.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
