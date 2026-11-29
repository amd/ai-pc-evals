# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""Print one version's section of CHANGELOG.md, for the GitHub release.

usage: python tools/release_notes.py v0.2.0 [--changelog CHANGELOG.md]

Exits 1 if the version has no section, so a release can't go out without its notes. The word budget for a
section (CLAUDE.md, "Release notes") is checked by tests/test_package.py with over_budget().
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def section(changelog: str, version: str) -> str:
    """The text under '## v<version>' up to the next '## ' heading."""
    v = version if version.startswith("v") else f"v{version}"
    m = re.search(rf"^## {re.escape(v)}\s*$(.*?)(?=^## |\Z)", changelog, re.M | re.S)
    if not m or not m.group(1).strip():
        raise SystemExit(f"ERROR: CHANGELOG.md has no notes for {v}; add a '## {v}' section before releasing")
    return m.group(1).strip() + "\n"


#: Release notes' word budget (CLAUDE.md, "Release notes"): per bullet, and for the opening sentence plus "### New",
#: by release type. "### Fixes" and "### Known limits" are reference lists and have no total.
BULLET_WORDS = 60
NARRATIVE_WORDS = {"patch": 350, "minor": 600}
#: Sections published before the budget existed are left as they were.
BUDGET_FROM = (0, 7, 4)
REFERENCE_LISTS = re.compile(r"### (?:Fixes|Known limits)\s*$", re.M)
SUBSECTIONS = re.compile(r"^(?=### )", re.M)


def bullets(notes: str) -> list[str]:
    """Each top-level '- ' bullet with its continuation lines, joined into one line."""
    found: list[str] = []
    open_bullet = False
    for line in notes.splitlines():
        if line.startswith("- "):
            found.append(line[2:].strip())
            open_bullet = True
        elif open_bullet and line.startswith("  ") and line.strip():
            found[-1] += " " + line.strip()
        else:
            open_bullet = False
    return found


def over_budget(notes: str, kind: str) -> list[str]:
    """What in one section's *notes* is over the budget for a *kind* ('patch' or 'minor') release; [] if none."""
    problems = [f"a bullet has {len(b.split())} words (at most {BULLET_WORDS}): {b[:80]}..."
                for b in bullets(notes) if len(b.split()) > BULLET_WORDS]
    narrative = sum(len(part.split()) for part in SUBSECTIONS.split(notes) if not REFERENCE_LISTS.match(part))
    if narrative > NARRATIVE_WORDS[kind]:
        problems.append(f"the opening and ### New have {narrative} words (at most {NARRATIVE_WORDS[kind]} "
                        f"for a {kind} release): cut entries")
    return problems


def release_kind(version: str) -> str:
    return "patch" if version.lstrip("v").split(".")[-1] != "0" else "minor"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("version")
    ap.add_argument("--changelog", type=Path, default=REPO / "CHANGELOG.md")
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    print(section(args.changelog.read_text(encoding="utf-8"), args.version), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
