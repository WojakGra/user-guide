#!/usr/bin/env bash
# Checks the tools the user-guide skill needs. Installs nothing.
set -u

check() {  # name, version flag, description
  if command -v "$1" >/dev/null 2>&1; then
    printf 'OK       %-10s %s\n' "$1" "$("$1" "$2" 2>&1 | head -n 1)"
  else
    printf 'MISSING  %-10s %s\n' "$1" "$3"
  fi
}

check pandoc    --version "required for the PDF, the DOCX and importing a DOCX"
check typst     --version "PDF engine (preferred)"
check xelatex   --version "PDF engine (fallback)"
check soffice   --version "only to turn a DOCX build into a PDF"
check mmdc      --version "only for Mermaid diagrams"
check pdftotext -v        "for the leak scan of the PDF and importing a PDF"
check git       --version "for the refresh mode"
check python3   --version "for the skill's scripts (3.9+)"
check uv        --version "runs the scripts when python3 is missing or older than 3.9"

if command -v fc-list >/dev/null 2>&1; then
  if fc-list | grep -qi "IBM Plex Sans"; then
    echo "OK       font       IBM Plex Sans"
  else
    echo "MISSING  font       IBM Plex Sans (the PDF will use the default font)"
  fi
else
  echo "?        font       cannot check (no fc-list)"
fi
