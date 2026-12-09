#!/usr/bin/env python3
"""Static checks for fixed-format mainframe source.

z/OS keeps COBOL, copybooks, JCL, PROCs, BMS maps and assembler as 80-byte
fixed-length records, and the compilers and JES read them by column. Problems
that are invisible in a workstation editor (a tab, a 90-character line, a
smart quote) are silently mangled on upload and change what the mainframe
compiles or runs. This linter catches them before code leaves the repo.

Usage: python3 scripts/lint_fixed_format.py [PATH ...]   (default: app)
Exit status is 1 when any finding is reported.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

RECORD_LENGTH = 80

COBOL_EXTENSIONS = {".cbl", ".cob", ".cpy"}
JCL_EXTENSIONS = {".jcl", ".prc", ".proc"}
OTHER_FIXED_EXTENSIONS = {".bms", ".asm", ".mac", ".psb", ".dbd", ".ctl", ".dcl"}
FIXED_FORMAT_EXTENSIONS = COBOL_EXTENSIONS | JCL_EXTENSIONS | OTHER_FIXED_EXTENSIONS

# Column 7 of a fixed-format COBOL line: blank (code), comment, page eject,
# continuation, or debugging line.
COBOL_INDICATORS = set(" *-/Dd")

# JCL names: 1-8 characters, first alphabetic or national (@ # $).
JCL_NAME = re.compile(r"[A-Za-z@#$][A-Za-z0-9@#$]{0,7}")
# JCL-name field may also carry a qualified override such as STEP1.SYSIN.
JCL_QUALIFIED_NAME = re.compile(rf"{JCL_NAME.pattern}(\.{JCL_NAME.pattern})?")

RULES = {
    "FF001": "tab character (z/OS does not expand tabs, so column positions shift)",
    "FF002": f"record longer than {RECORD_LENGTH} columns (truncated on upload)",
    "FF003": "non-printable or non-ASCII character (does not round-trip through EBCDIC)",
    "FF004": "CRLF line ending (the carriage return is uploaded as data)",
    "COB001": "invalid indicator area character in column 7 (expected space, *, /, -, D)",
    "COB002": "continuation line has code in Area A (columns 8-11 must be blank)",
    "JCL001": "invalid JCL name field (1-8 chars, starting with A-Z, @, # or $)",
}


@dataclass(frozen=True)
class Finding:
    path: Path
    line: int
    column: int
    code: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}:{self.column}: {self.code} {RULES[self.code]}"


def check_generic(path: Path, lineno: int, raw: str) -> list[Finding]:
    findings = []
    if raw.endswith("\r"):
        findings.append(Finding(path, lineno, len(raw), "FF004"))
        raw = raw[:-1]
    tab = raw.find("\t")
    if tab != -1:
        findings.append(Finding(path, lineno, tab + 1, "FF001"))
    if len(raw.expandtabs(8)) > RECORD_LENGTH:
        findings.append(Finding(path, lineno, RECORD_LENGTH + 1, "FF002"))
    for col, ch in enumerate(raw, 1):
        if ch != "\t" and not " " <= ch <= "~":
            findings.append(Finding(path, lineno, col, "FF003"))
            break
    return findings


def check_cobol(path: Path, lineno: int, line: str) -> list[Finding]:
    if len(line) < 7 or "\t" in line[:7]:
        return []
    indicator = line[6]
    if indicator not in COBOL_INDICATORS:
        return [Finding(path, lineno, 7, "COB001")]
    if indicator == "-" and line[7:11].strip():
        return [Finding(path, lineno, 8, "COB002")]
    return []


def check_jcl(path: Path, lineno: int, line: str) -> list[Finding]:
    # Only "//NAME ..." statements carry a name field; comments (//*),
    # continuations ("//  ...") and the null statement ("//") do not.
    if not line.startswith("//") or len(line) < 3 or line[2] in " *":
        return []
    name = line[2:71].split(" ", 1)[0]
    if not JCL_QUALIFIED_NAME.fullmatch(name):
        return [Finding(path, lineno, 3, "JCL001")]
    return []


def lint_file(path: Path) -> list[Finding]:
    ext = path.suffix.lower()
    text = path.read_bytes().decode("latin-1")
    findings: list[Finding] = []
    for lineno, raw in enumerate(text.split("\n"), 1):
        findings.extend(check_generic(path, lineno, raw))
        line = raw.rstrip("\r")
        if ext in COBOL_EXTENSIONS:
            findings.extend(check_cobol(path, lineno, line))
        elif ext in JCL_EXTENSIONS:
            findings.extend(check_jcl(path, lineno, line))
    return findings


def iter_sources(paths: list[Path]):
    for root in paths:
        if root.is_file():
            if root.suffix.lower() in FIXED_FORMAT_EXTENSIONS:
                yield root
            continue
        for path in sorted(root.rglob("*")):
            if path.is_file() and path.suffix.lower() in FIXED_FORMAT_EXTENSIONS:
                yield path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("paths", nargs="*", type=Path, default=[Path("app")])
    parser.add_argument("--list-rules", action="store_true", help="print rule codes and exit")
    args = parser.parse_args(argv)

    if args.list_rules:
        for code, message in RULES.items():
            print(f"{code}  {message}")
        return 0

    missing = [p for p in args.paths if not p.exists()]
    if missing:
        parser.error(f"path not found: {', '.join(map(str, missing))}")

    files = 0
    findings: list[Finding] = []
    for path in iter_sources(args.paths):
        files += 1
        findings.extend(lint_file(path))

    for finding in findings:
        print(finding)
    print(f"{files} files checked, {len(findings)} findings", file=sys.stderr)
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
