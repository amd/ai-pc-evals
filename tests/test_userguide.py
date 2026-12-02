# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""The user guide (Markdown, HTML, PDF), the website and llms.txt: the files and anchors they link exist, and
the counts they state (tasks, difficulty, grader, traps) are the current ones. They are written by hand, so
this keeps them honest."""
import html
import json
import re
import unicodedata
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
GUIDE_MD, GUIDE_HTML, GUIDE_PDF = (REPO / "docs" / f"USERGUIDE.{ext}" for ext in ("md", "html", "pdf"))
SITE, LLMS = REPO / "website" / "index.html", REPO / "website" / "llms.txt"
PAGES = [GUIDE_MD, GUIDE_HTML, SITE, LLMS]
PROSE = PAGES[:3]                                     # the pages that state the counts
#: A link to a file in this repository on GitHub: raw, or the blob view of main.
REPO_LINK = re.compile(r"https://(?:raw\.githubusercontent\.com/amd/ai-pc-evals/main|github\.com/amd/ai-pc-evals/blob/main)"
                       r"/([\w./-]+?)(?=[#)\"'\s<]|$)")


def _name(page: Path) -> str:
    return page.relative_to(REPO).as_posix()


def _text(page: Path) -> str:
    """The page as a reader sees it: tags, entities and Markdown emphasis removed, spaces collapsed."""
    source = page.read_text(encoding="utf-8")
    text = re.sub(r"<(script|style)\b.*?</\1>", " ", source, flags=re.S)
    text += " " + " ".join(re.findall(r'content="([^"]*)"', source))   # <meta> text readers and search engines see
    text = html.unescape(re.sub(r"<[^>]+>", " ", text)).replace("*", "")
    return re.sub(r"\s+", " ", text)


def _tasks() -> list:
    data = json.loads((REPO / "knowledgework" / "tasks.public.json").read_text(encoding="utf-8"))
    tasks = data["tasks"] if isinstance(data, dict) else data
    return [t for t in tasks if t["id"] != "kw-00-smoke"]            # the scored tasks: no smoke test


def _counts() -> dict:
    """What the pages state, from the data behind USE_CASES.md: the task file and difficulty.json."""
    tasks = _tasks()
    level = json.loads((REPO / "knowledgework" / "difficulty.json").read_text(encoding="utf-8"))["tasks"]
    by = lambda key, value: sum(1 for t in tasks if key(t) == value)  # noqa: E731
    return {
        "tasks": len(tasks),
        "easy": by(lambda t: level[t["id"]]["level"], "easy"),
        "medium": by(lambda t: level[t["id"]]["level"], "medium"),
        "hard": by(lambda t: level[t["id"]]["level"], "hard"),
        "script": by(lambda t: t["check"], "mechanical"),
        "judge": by(lambda t: t["check"], "stated"),
        "both": by(lambda t: t["check"], "both"),
        "traps": sum(1 for t in tasks if any(str(tag).startswith("risk:") for tag in t.get("tags", []))),
    }


#: Where each count sits on a page: the label it must stand next to (either order, a few words apart).
LABELS = {"tasks": r"(?:scored |realistic |real-world )?(?:work )?tasks", "easy": "easy", "medium": "medium",
          "hard": "hard", "script": "(?:checker(?: script)?|script)", "judge": "judge", "both": "both", "traps": "traps?"}


def _near(text: str, n: int, label: str) -> bool:
    gap = r"[^.;]{0,40}?"
    return bool(re.search(rf"(?<![\d.]){n}(?![\d.]){gap}\b{label}\b|\b{label}\b{gap}(?<![\d.]){n}(?![\d.])", text, re.I))


def test_the_counts_come_from_the_data():
    counts = _counts()
    assert all(counts.values()), f"a count came out as 0: {counts}"
    assert counts["easy"] + counts["medium"] + counts["hard"] == counts["tasks"]
    assert counts["script"] + counts["judge"] + counts["both"] == counts["tasks"]


@pytest.mark.parametrize("page", PROSE, ids=_name)
@pytest.mark.parametrize("name", list(LABELS))
def test_each_count_a_page_states_is_current(page, name):
    n = _counts()[name]
    assert _near(_text(page), n, LABELS[name]), f"{page.name} doesn't state {n} next to '{name}'"


@pytest.mark.parametrize("page", PAGES, ids=_name)
def test_no_page_states_a_stale_task_total(page):
    # "ran 62 tasks" is the guide's made-up example table, not a claim about the suite
    stated = {int(n) for n in re.findall(r"(?<!ran )\b(\d+) (?:scored |realistic |real-world )?(?:work )?tasks\b", _text(page))}
    assert {n for n in stated if n >= 50} == {_counts()["tasks"]}, f"{page.name} states task totals {sorted(stated)}"


@pytest.mark.parametrize("page", PAGES, ids=_name)
def test_every_repo_file_a_page_links_exists(page):
    links = set(REPO_LINK.findall(page.read_text(encoding="utf-8")))
    missing = sorted(path for path in links if not (REPO / path).exists())
    assert not missing, f"{page.name} links files this repository doesn't have: {missing}"


@pytest.mark.parametrize("page", [GUIDE_HTML, SITE], ids=_name)
def test_every_relative_link_and_anchor_in_the_html_resolves(page):
    source = page.read_text(encoding="utf-8")
    broken = []
    for href in re.findall(r'href="([^"]+)"', source):
        if href.startswith(("http:", "https:", "mailto:")):
            continue
        path, _, anchor = href.partition("#")
        target = (page.parent / path) if path else page
        if not target.exists():
            broken.append(href)
        elif anchor and target.suffix == ".html" and f'id="{anchor}"' not in target.read_text(encoding="utf-8"):
            broken.append(href)
    assert not broken, f"{page.name}: links that don't resolve: {broken}"


def test_llms_txt_lists_the_skill_and_the_user_guide():
    text = LLMS.read_text(encoding="utf-8")
    for path in (".claude/skills/ai-pc-evals/SKILL.md", "docs/USERGUIDE.md", "CLAUDE.md"):
        assert f"/main/{path}" in text, f"llms.txt doesn't list {path}"


def test_the_pdf_has_every_section_of_the_html():
    from pypdf import PdfReader  # in requirements.txt, so CI runs this
    raw = " ".join(page.extract_text() or "" for page in PdfReader(GUIDE_PDF).pages)
    pdf = re.sub(r"\s+", " ", unicodedata.normalize("NFKC", raw))   # NFKC turns ligatures such as "ﬃ" into letters
    headings = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", h))).strip()
                for h in re.findall(r"<h[23][^>]*>(.*?)</h[23]>", GUIDE_HTML.read_text(encoding="utf-8"), re.S)]
    missing = [h for h in headings if h and h not in pdf]
    assert not missing, f"USERGUIDE.pdf is older than USERGUIDE.html: print it again (docs/TASKS.md). Missing: {missing}"


def _by_use_case() -> dict:
    """Scored tasks per use case, keyed by its category (document_qa, it_troubleshooting, ...)."""
    counts = {}
    for t in _tasks():
        counts[t["category"]] = counts.get(t["category"], 0) + 1
    return counts


def _use_case_name(category: str) -> str:
    """A pattern for how the guide names a category: every word, in order ("Review and compliance",
    "Document Q&A", "Software development")."""
    words = [r"q\W*a" if w == "qa" else rf"{w}\w*" for w in category.split("_")]
    return r"\b" + r"\W+(?:and\W+)?".join(words) + r"\b"


@pytest.mark.parametrize("page", [GUIDE_MD, GUIDE_HTML], ids=_name)
def test_each_use_case_count_in_the_guide_is_current(page):
    text = _text(page)
    wrong = {k: n for k, n in _by_use_case().items()
             if not re.search(rf"{_use_case_name(k)}[\s|(]+{n}\b", text, re.I)}
    assert not wrong, f"{page.name}: these use cases don't show their current task counts: {wrong}"


@pytest.mark.parametrize("page", PROSE, ids=_name)
def test_use_case_and_time_limit_ranges_are_current(page):
    text, tasks = _text(page), _tasks()
    cases = len(_by_use_case())
    low, high = min(t["max_minutes"] for t in tasks), max(t["max_minutes"] for t in tasks)
    assert re.search(rf"\b{cases} use cases\b", text), f"{page.name} doesn't say {cases} use cases"
    assert re.search(rf"\b{low}(?: to |[–-]){high}\b", text), f"{page.name} doesn't give the time limits as {low} to {high}"
