#!/usr/bin/env python3
"""Checks that the bolded UI labels in the guide exist in the code.

Usage: python3 verify_labels.py [guide_dir] [code_dir ...]
Defaults: docs/user-guide and the current directory.

Bold text ending in a colon (e.g. **Steps:**) is skipped as a template heading.
changelog.md and history.md are skipped, because they name labels that were renamed or removed.
\\uXXXX sequences in files (e.g. i18n JSON) are decoded before comparing.
Exit code: 0 - every label found, 1 - some are missing.
"""

import os
import re
import sys
from pathlib import Path

import tools

BOLD = re.compile(r"\*\*(.+?)\*\*")
COMMENT = re.compile(r"<!--.*?-->", re.S)
UNICODE_ESC = re.compile(r"\\u([0-9a-fA-F]{4})")
SKIP_DIRS = {
    ".git",
    "node_modules",
    "dist",
    "build",
    "out",
    ".next",
    ".nuxt",
    ".svelte-kit",
    "vendor",
    "venv",
    ".venv",
    "__pycache__",
    "coverage",
    "target",
    "Pods",
}
EXTS = {
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".mjs",
    ".cjs",
    ".vue",
    ".svelte",
    ".html",
    ".htm",
    ".json",
    ".yml",
    ".yaml",
    ".py",
    ".php",
    ".rb",
    ".erb",
    ".cs",
    ".cshtml",
    ".razor",
    ".java",
    ".kt",
    ".swift",
    ".dart",
    ".xml",
    ".po",
    ".properties",
    ".arb",
    ".twig",
    ".jinja",
    ".j2",
    ".liquid",
    ".strings",
    ".resx",
    ".go",
    ".ex",
    ".heex",
}


def collect_labels(docs):
    labels = {}
    for md in sorted(docs.rglob("*.md")):
        if md.name in ("changelog.md", "history.md") or {"build", "output"} & set(
            md.relative_to(docs).parts
        ):
            continue
        text = COMMENT.sub(
            lambda m: "\n" * m.group(0).count("\n"), md.read_text(encoding="utf-8")
        )
        for n, line in enumerate(text.splitlines(), 1):
            for m in BOLD.finditer(line):
                label = m.group(1).strip()
                if label and not label.endswith(":"):
                    labels.setdefault(label, []).append(f"{md.relative_to(docs)}:{n}")
    return labels


def scan(roots, labels, docs):
    remaining = set(labels)
    for root in roots:
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [
                d
                for d in dirnames
                if d not in SKIP_DIRS and Path(dirpath, d).resolve() != docs
            ]
            for name in filenames:
                path = Path(dirpath, name)
                if path.suffix.lower() not in EXTS:
                    continue
                try:
                    text = path.read_text(encoding="utf-8", errors="ignore")
                except OSError:
                    continue
                text = UNICODE_ESC.sub(lambda m: chr(int(m.group(1), 16)), text)
                remaining -= {label for label in remaining if label in text}
                if not remaining:
                    return remaining
    return remaining


def main():
    tools.utf8_output()
    docs = Path(sys.argv[1] if len(sys.argv) > 1 else "docs/user-guide").resolve()
    roots = sys.argv[2:] or ["."]
    if not docs.is_dir():
        sys.exit(f"Guide directory not found: {docs}")
    labels = collect_labels(docs)
    if not labels:
        print("No bolded labels found.")
        return 0
    missing = scan(roots, labels, docs)
    print(
        f"Labels: {len(labels)}, found in the code: {len(labels) - len(missing)}, "
        f"missing: {len(missing)}"
    )
    for label in sorted(missing):
        print(f'MISSING  "{label}"  ← {", ".join(labels[label])}')
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
