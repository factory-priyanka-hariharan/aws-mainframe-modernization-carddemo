#!/usr/bin/env python3
"""Static checks for fixed-format mainframe sources (COBOL, copybooks, JCL, BMS).

Mainframe members are 80-byte fixed records. Sources are edited on
workstations and uploaded with scripts/upld_module.sh, which pads each line
to 80 bytes byte-for-byte. Anything that changes column positions between
the workstation and the mainframe silently moves code across COBOL areas
or JCL fields, so this linter rejects it.

Rules:
  FF001  Tab character (mainframe treats it as 1 byte, GnuCOBOL as a tab
         stop, so column positions differ by toolchain)
  FF002  CRLF line ending (CR is uploaded as a data byte)
  FF003  Line longer than 80 columns (record would be truncated)
  FF004  COBOL indicator area (column 7) holds an invalid character
  FF005  JCL record starts with a single '/' (not //, /*, or //*)
  FF006  Non-ASCII byte (EBCDIC code page conversion is not guaranteed)

Usage:
  python3 scripts/lint-fixed-format.py [--fix] [PATH ...]

With no PATH, the whole repository is scanned. --fix rewrites FF001
(tabs expanded to 8-column stops, trailing whitespace trimmed) and FF002.
A tab is left in place when expanding it would push COBOL code past
column 72. The other rules need a human decision.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

RECORD_LENGTH = 80
TAB_SIZE = 8

COBOL_EXTENSIONS = {".cbl", ".cob", ".cpy"}
JCL_EXTENSIONS = {".jcl", ".prc", ".proc"}
BMS_EXTENSIONS = {".bms"}
ALL_EXTENSIONS = COBOL_EXTENSIONS | JCL_EXTENSIONS | BMS_EXTENSIONS

# Column 7: blank (code), * or / (comment), - (continuation), D/d (debug).
VALID_COBOL_INDICATORS = {" ", "*", "/", "-", "D", "d"}

SKIP_DIRS = {".git", "node_modules", ".venv"}


@dataclass(frozen=True)
class Finding:
    path: Path
    line: int
    rule: str
    message: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: {self.rule} {self.message}"


def lint_text(path: Path, raw: bytes) -> list[Finding]:
    findings: list[Finding] = []
    ext = path.suffix.lower()

    try:
        text = raw.decode("ascii")
    except UnicodeDecodeError:
        text = raw.decode("utf-8", errors="replace")
        for number, line in enumerate(text.split("\n"), 1):
            if any(ord(ch) > 127 for ch in line):
                findings.append(Finding(path, number, "FF006", "non-ASCII character"))

    for number, line in enumerate(text.split("\n"), 1):
        if line.endswith("\r"):
            findings.append(Finding(path, number, "FF002", "CRLF line ending"))
            line = line[:-1]

        if "\t" in line:
            findings.append(Finding(path, number, "FF001", "tab character"))

        width = len(line.expandtabs(TAB_SIZE).rstrip())
        if width > RECORD_LENGTH:
            findings.append(
                Finding(path, number, "FF003", f"line is {width} columns (max {RECORD_LENGTH})")
            )

        if ext in COBOL_EXTENSIONS and len(line) > 6 and line.strip():
            indicator = line[6]
            if indicator not in VALID_COBOL_INDICATORS:
                findings.append(
                    Finding(path, number, "FF004", f"invalid indicator {indicator!r} in column 7")
                )

        if ext in JCL_EXTENSIONS and line.startswith("/") and not line.startswith(("//", "/*")):
            findings.append(Finding(path, number, "FF005", "JCL record must start with // or /*"))

    return findings


def expand_line(line: str, is_cobol: bool) -> str:
    expanded = line.expandtabs(TAB_SIZE).rstrip()
    # Columns 73-80 are ignored by the COBOL compiler, so expanding tabs must
    # never push code there; leave such lines for a human to realign.
    if is_cobol and expanded[6:7] not in ("*", "/") and len(expanded) > 72:
        return line
    return expanded


def fix_text(path: Path, raw: bytes) -> bytes:
    is_cobol = path.suffix.lower() in COBOL_EXTENSIONS
    text = raw.decode("utf-8", errors="surrogateescape").replace("\r\n", "\n")
    lines = [
        expand_line(line, is_cobol) if "\t" in line else line
        for line in text.split("\n")
    ]
    return "\n".join(lines).encode("utf-8", errors="surrogateescape")


def iter_sources(paths: list[Path]):
    for root in paths:
        if root.is_file():
            if root.suffix.lower() in ALL_EXTENSIONS:
                yield root
            continue
        for path in sorted(root.rglob("*")):
            if SKIP_DIRS.intersection(path.parts):
                continue
            if path.is_file() and path.suffix.lower() in ALL_EXTENSIONS:
                yield path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("paths", nargs="*", type=Path, help="files or directories to lint")
    parser.add_argument("--fix", action="store_true", help="fix tabs and CRLF line endings in place")
    args = parser.parse_args(argv)

    repo_root = Path(__file__).resolve().parent.parent
    targets = args.paths or [repo_root]

    findings: list[Finding] = []
    checked = 0
    for path in iter_sources(targets):
        checked += 1
        raw = path.read_bytes()
        if args.fix:
            fixed = fix_text(path, raw)
            if fixed != raw:
                path.write_bytes(fixed)
                raw = fixed
        display = path.relative_to(repo_root) if path.is_relative_to(repo_root) else path
        findings.extend(lint_text(display, raw))

    for finding in findings:
        print(finding)
    print(f"Checked {checked} files, {len(findings)} findings.", file=sys.stderr)
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
