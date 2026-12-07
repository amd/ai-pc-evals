# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""No tracked file keeps a line left over from resolving a merge conflict."""
import re
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
MARKER = re.compile(r"^(<{7}|={7}|>{7})( |$)", re.MULTILINE)
#: Exempt: task inputs (their bytes are part of the task) and the encrypted answers.
EXEMPT = ("knowledgework/assistant/corpus/", "knowledgework/developer/toybox/", "knowledgework/fixtures/", "secrets/")


def test_no_tracked_file_has_a_conflict_marker():
    try:
        out = subprocess.run(["git", "ls-files"], cwd=REPO, capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("not a git checkout")
    found = []
    for name in out.stdout.splitlines():
        path = REPO / name
        if name.startswith(EXEMPT) or not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:  # a binary file
            continue
        found += [f"{name}:{text.count(chr(10), 0, m.start()) + 1}" for m in MARKER.finditer(text)]
    assert not found, f"remove the merge-conflict lines at: {found}"
