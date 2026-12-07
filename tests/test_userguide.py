# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""The user guide (Markdown, HTML, PDF), the website and llms.txt: the files and anchors they link exist, and
the counts they state (tasks, difficulty, grader, traps) are the current ones. They are written by hand, so
this keeps them honest."""
import html
import shutil
import subprocess
import json
import re
import unicodedata
from html.parser import HTMLParser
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


def _site_files() -> dict:
    """The deployed site, URL path -> the repo file served there, from the layout .github/website/wrangler.jsonc
    states (website.yml gathers website/ and the guide into _site/)."""
    config = (REPO / ".github" / "website" / "wrangler.jsonc").read_text(encoding="utf-8")
    paths = re.findall(r"(?<![\w/.])(/[\w./-]+\.\w+)", next(line for line in config.splitlines() if "/llms.txt" in line))
    files = {p: REPO / ("website" if p.count("/") == 1 else "") / p.lstrip("/") for p in paths}
    assert {"/index.html", "/llms.txt", "/docs/USERGUIDE.html"} <= set(files), f"site layout not found: {paths}"
    return {**files, "/": files["/index.html"]}


@pytest.mark.parametrize("page", [SITE, LLMS], ids=_name)
def test_every_link_into_the_site_resolves_on_the_site(page):
    """A relative link on the home page, or a link to ai-pc-evals.com, must name a file the site serves (not just
    one this repository has) and, for an HTML page, an id in it."""
    from urllib.parse import urljoin, urlsplit
    site = _site_files()
    source = page.read_text(encoding="utf-8")
    base = "https://ai-pc-evals.com/" + page.name
    links = re.findall(r'(?:href|src)="([^"]+)"', source) if page.suffix == ".html" else []
    links += re.findall(r"https://(?:www\.)?ai-pc-evals\.(?:com|dev)/[^\s)\"'<>]*", source)
    broken = []
    for link in links:
        url = urlsplit(urljoin(base, link))
        if url.scheme not in ("http", "https") or url.hostname not in ("ai-pc-evals.com", "www.ai-pc-evals.com",
                                                                        "ai-pc-evals.dev", "www.ai-pc-evals.dev"):
            continue
        target = site.get(url.path)
        if target is None or not target.exists():
            broken.append(link)
        elif url.fragment and target.suffix == ".html" and f'id="{url.fragment}"' not in target.read_text(encoding="utf-8"):
            broken.append(link)
    assert not broken, f"{page.name}: links the site doesn't serve: {broken}"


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


def _suites() -> dict:
    """{suite: (task count, its tasks' time caps added up, in minutes)}, from the task files."""
    out = {}
    for name in ("tasks.public.json", "verify_tasks.json", "coding_tasks.json"):
        data = json.loads((REPO / "knowledgework" / name).read_text(encoding="utf-8"))
        caps = {t["id"]: t["max_minutes"] for t in data["tasks"]}
        out.update({s: (len(ids), sum(caps[i] for i in ids)) for s, ids in data["suites"].items()})
    return out


def test_the_suite_tables_in_the_readme_and_claude_md_are_current():
    suites = _suites()
    readme = dict(re.findall(r"^\| `([\w-]+)` \| (\d+) \|", (REPO / "README.md").read_text(encoding="utf-8"), re.M))
    assert readme == {s: str(n) for s, (n, _) in suites.items()}, "README.md's suite table: task counts are stale"
    rows = re.findall(r"^\| (\w+) \| (\d+) \| ([\d.]+ (?:h|min)) \|", (REPO / "CLAUDE.md").read_text(encoding="utf-8"),
                      re.M)
    assert rows, "CLAUDE.md has no time table"
    for suite, count, cap in rows:
        n, minutes = suites[suite]
        want = f"{minutes} min" if minutes < 60 else f"{minutes / 60:.1f} h"
        assert (int(count), cap) == (n, want), f"CLAUDE.md: {suite} has {n} tasks, time caps {want}"


def _scripts(page: Path) -> str:
    return "\n".join(re.findall(r"<script>(.*?)</script>", page.read_text(encoding="utf-8"), re.S))


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js to check the JavaScript")
def test_the_website_javascript_parses(tmp_path):
    script = tmp_path / "site.js"
    script.write_text(_scripts(SITE), encoding="utf-8")
    done = subprocess.run(["node", "--check", str(script)], capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, f"website/index.html's JavaScript doesn't parse:\n{done.stderr[-800:]}"


class _TagChecker(HTMLParser):
    """Records tags that are closed without being open, or open at the end, outside <script> and <style>."""
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
    OPTIONAL_END = {"p", "li", "dt", "dd", "tr", "td", "th", "thead", "tbody", "option"}

    def __init__(self):
        super().__init__()
        self.stack, self.problems = [], []

    def handle_starttag(self, tag, attrs):
        if tag not in self.VOID:
            self.stack.append((tag, self.getpos()[0]))

    def handle_endtag(self, tag):
        if tag in self.VOID:
            return
        while self.stack and self.stack[-1][0] != tag and self.stack[-1][0] in self.OPTIONAL_END:
            self.stack.pop()
        if self.stack and self.stack[-1][0] == tag:
            self.stack.pop()
        else:
            self.problems.append(f"line {self.getpos()[0]}: </{tag}> closes nothing open")


@pytest.mark.parametrize("page", [SITE, GUIDE_HTML], ids=_name)
def test_the_html_is_well_formed(page):
    checker = _TagChecker()
    checker.feed(page.read_text(encoding="utf-8"))
    left = [f"<{tag}> from line {line}" for tag, line in checker.stack if tag not in _TagChecker.OPTIONAL_END]
    assert not checker.problems and not left, f"{page.name}: {checker.problems + ['never closed: ' + t for t in left]}"


def test_every_element_the_website_script_uses_exists():
    source = SITE.read_text(encoding="utf-8")
    script = _scripts(SITE)
    ids = set(re.findall(r'getElementById\("([^"]+)"\)', script))
    for pair in re.findall(r'\[((?:"[\w-]+",\s*)+"[\w-]+")\]\.forEach\(id', script):
        ids |= set(re.findall(r'"([\w-]+)"', pair))
    missing = sorted(i for i in ids if f'id="{i}"' not in source)
    assert ids and not missing, f"website/index.html's script looks up elements the page doesn't have: {missing}"


def test_every_switcher_field_is_defined_for_every_app():
    source = SITE.read_text(encoding="utf-8")
    used = set(re.findall(r'data-v="(\w+)"', source)) | set(re.findall(r'data-h="(\w+)"', source))
    apps = re.search(r"const APPS = \{(.*?)\n  \};", _scripts(SITE), re.S).group(1)
    entries = re.findall(r"\n    (\w+): \{(.*?)\n    \}", apps, re.S)
    assert {name for name, _ in entries} == {"gaia", "other"}, "the app switcher's choices changed: update this test"
    for name, body in entries:
        keys = set(re.findall(r"\b(\w+):", body))
        assert used <= keys, f"APPS.{name} doesn't define {sorted(used - keys)}, which the page fills in"
