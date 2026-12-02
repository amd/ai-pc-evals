# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""The user guide, the website and llms.txt: every file they link in this repository exists, and the
counts they state (tasks, difficulty, grader, traps) are the current ones. They are written by hand, so this
keeps them honest."""
import json
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
PAGES = [REPO / "docs" / "USERGUIDE.md", REPO / "docs" / "USERGUIDE.html", REPO / "website" / "index.html",
         REPO / "website" / "llms.txt"]
#: A link to a file in this repository on GitHub: raw, or the blob view of main.
REPO_LINK = re.compile(r"https://(?:raw\.githubusercontent\.com/amd/ai-pc-evals/main|github\.com/amd/ai-pc-evals/blob/main)"
                       r"/([\w./-]+?)(?=[#)\"'\s<]|$)")


def _scored_tasks() -> int:
    """Scored tasks: every task in USE_CASES.md but the warm-ups (verify) and the smoke test."""
    head = (REPO / "USE_CASES.md").read_text(encoding="utf-8")
    m = re.search(r"^(\d+) tasks: (.+)$", head, re.M)
    assert m, "USE_CASES.md has no 'N tasks: ...' line"
    suites = dict((name, int(n)) for name, n in re.findall(r"(\w+) (\d+)", m.group(2)))
    return int(m.group(1)) - suites.get("verify", 0) - suites.get("smoke", 0)


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.relative_to(REPO).as_posix())
def test_every_repo_file_a_page_links_exists(page):
    links = set(REPO_LINK.findall(page.read_text(encoding="utf-8")))
    missing = sorted(path for path in links if not (REPO / path).exists())
    assert not missing, f"{page.name} links files this repository doesn't have: {missing}"


def test_llms_txt_lists_the_skill_and_the_user_guide():
    text = (REPO / "website" / "llms.txt").read_text(encoding="utf-8")
    for path in (".claude/skills/ai-pc-evals/SKILL.md", "docs/USERGUIDE.md", "CLAUDE.md"):
        assert f"/main/{path}" in text, f"llms.txt doesn't list {path}"


def _splits() -> dict:
    """The other counts the pages state: by difficulty and by grader (USE_CASES.md), and tasks with a trap."""
    rows = [r.split("|") for r in (REPO / "USE_CASES.md").read_text(encoding="utf-8").splitlines()
            if r.startswith("| ") and r.split("|")[1].strip() not in ("Suite", "verify", "smoke")]
    count = lambda col, value: sum(1 for r in rows if r[col].strip() == value)  # noqa: E731
    data = json.loads((REPO / "knowledgework" / "tasks.public.json").read_text(encoding="utf-8"))
    tasks = data["tasks"] if isinstance(data, dict) else data
    traps = sum(1 for t in tasks if not t["id"].startswith(("verify", "kw-00"))
                and any(str(tag).startswith("risk:") for tag in t.get("tags", [])))
    return {"easy": count(3, "easy"), "medium": count(3, "medium"), "hard": count(3, "hard"),
            "checker only": count(9, "probe"), "judge only": count(9, "judge"), "both": count(9, "probe + judge"),
            "traps": traps}


@pytest.mark.parametrize("page", PAGES[:3], ids=lambda p: p.relative_to(REPO).as_posix())
def test_every_split_a_page_states_is_current(page):
    splits = _splits()
    assert all(splits.values()), f"a count came out as 0: {splits}"
    text = page.read_text(encoding="utf-8")
    missing = {name: n for name, n in splits.items() if not re.search(rf"\b{n}\b", text)}
    assert not missing, f"{page.name} doesn't state these current counts (USE_CASES.md, the task tags): {missing}"


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.relative_to(REPO).as_posix())
def test_the_task_count_a_page_states_is_current(page):
    scored = _scored_tasks()
    # "ran 62 tasks" is the made-up example table's count, not a claim about the suite
    stated = {int(n) for n in re.findall(r"(?<!ran )(?:<b>)?\b(\d+)(?:</b>)?(?:\s|<[^>]+>)*(?:scored |realistic |real-world )?(?:work )?tasks?\b",
                                         page.read_text(encoding="utf-8"))
              if int(n) >= 50}
    assert stated == {scored}, f"{page.name} states {sorted(stated)} tasks; USE_CASES.md has {scored} scored tasks"
