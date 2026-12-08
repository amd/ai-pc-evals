# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""The release package: versioned, self-describing, and only what a PC needs to run the evals."""
import json
import re
import subprocess
import sys
import zipfile

import pytest

import evalversion
import package


def test_package_ships_runtime_files_with_build_info_and_manifest(tmp_path, monkeypatch):
    monkeypatch.setattr(evalversion, "version", lambda repo=None: {"framework": "9.9.9", "tasks": "abc", "commit": "c0ffee", "dirty": False})
    files = [f for f in package.tracked_files() if (package.REPO / f).is_file()]
    z = package.build(tmp_path, "v9.9.9", files=files)
    names = zipfile.ZipFile(z).namelist()
    assert z.name == "ai-pc-evals-9.9.9.zip" and all(n.startswith("ai-pc-evals-9.9.9/") for n in names)
    rel = {n.split("/", 1)[1] for n in names}
    # Eval PCs grade from the zip: it ships the answers (the public set in the clear once published).
    answers = (["answers/tasks.json", "answers/manifest.json", "answers/canaries.json", "answers/README.md"]
               if (package.REPO / "answers" / "tasks.json").is_file() else ["secrets/answers.enc", "secrets/manifest.json"])
    for must in ("README.md", "VERSION", "BUILD_INFO.json", "MANIFEST.sha256", "tools/run_eval.py",
                 "knowledgework/tasks.public.json", *answers,
                 "knowledgework/build_fixtures.py", "tools/agents/claude_code.py", "tools/keys.py"):
        assert must in rel, must
    assert all(f in rel for f in files if f.startswith("answers/")), "every answer file ships"
    assert not any(r.startswith(("tests/", ".github/")) for r in rel)
    info = json.loads(zipfile.ZipFile(z).read("ai-pc-evals-9.9.9/BUILD_INFO.json"))
    assert info["version"] == "9.9.9" and info["tag"] == "v9.9.9" and info["commit"] == "c0ffee"
    assert (tmp_path / "ai-pc-evals-9.9.9.zip.sha256").read_text().split()[1] == z.name


def test_unpacked_package_reports_its_own_version(tmp_path, monkeypatch):
    monkeypatch.setattr(evalversion, "version", lambda repo=None: {"framework": "9.9.9", "tasks": "abc", "commit": "c0ffee", "dirty": False})
    files = [f for f in package.tracked_files() if (package.REPO / f).is_file()]
    zipfile.ZipFile(package.build(tmp_path / "dist", "", files=files)).extractall(tmp_path / "x")
    root = tmp_path / "x" / "ai-pc-evals-9.9.9"
    out = subprocess.run([sys.executable, str(root / "tools" / "evalversion.py")], capture_output=True, text=True,
                         check=True, cwd=tmp_path)
    v = json.loads(out.stdout)
    assert v["commit"] == "c0ffee" and v["dirty"] is False
    assert v["framework"] == (package.REPO / "VERSION").read_text().strip()
    assert v["tasks"] == evalversion.tasks_fingerprint(package.REPO)
    # The libraries that decide what the judge reads are named in every eval-version record.
    assert set(v["libraries"]) == {"pypdf", "pypdfium2", "openpyxl", "python-docx", "python-pptx"}


def test_the_public_answers_are_shipped_and_tests_are_not():
    published = ["answers/README.md", "answers/tasks.json", "answers/canaries.json", "answers/manifest.json",
                 "answers/keys/kw-01-multihop-research.json"]
    assert package.shipped(published) == published
    assert package.shipped(["tests/test_keys.py", ".github/workflows/tests.yml"]) == []
    assert package.shipped(["CONTRIBUTING.md", "REVIEW.md"]) == ["CONTRIBUTING.md"]  # README and the docs link it


def test_the_operators_skill_ships_with_every_file_in_it(tmp_path, monkeypatch):
    # .claude/skills/ai-pc-evals/ is the Claude Code skill eval PCs operate the harness with: a dot folder, so an
    # EXCLUDE rule or a .gitignore line could drop it from the zip without anyone noticing.
    skill = package.REPO / ".claude" / "skills" / "ai-pc-evals"
    on_disk = sorted(p.relative_to(package.REPO).as_posix() for p in skill.rglob("*") if p.is_file())
    assert ".claude/skills/ai-pc-evals/SKILL.md" in on_disk
    assert package.shipped(on_disk) == on_disk
    tracked = package.tracked_files()
    assert set(on_disk) <= set(tracked), "every skill file must be committed (.gitignore keeps .claude/skills/)"
    monkeypatch.setattr(evalversion, "version", lambda repo=None: {"framework": "9.9.9", "tasks": "abc", "commit": "c", "dirty": False})
    z = package.build(tmp_path, "", files=[f for f in tracked if (package.REPO / f).is_file()])
    rel = {n.split("/", 1)[1] for n in zipfile.ZipFile(z).namelist()}
    assert set(on_disk) <= rel, sorted(set(on_disk) - rel)
    assert not any(r.startswith(".claude/") and not r.startswith(package.CLAUDE_SHIPPED) for r in rel)


def test_the_answer_guard_ships_and_the_rest_of_dot_claude_does_not(tmp_path, monkeypatch):
    # .claude/settings.json turns on tools/guard_answers.py for the Claude Code an eval PC operates the harness with.
    assert ".claude/settings.json" in package.tracked_files(), ".gitignore must keep .claude/settings.json"
    assert package.shipped([".claude/settings.json", "tools/guard_answers.py", "AGENTS.md"]) == [
        ".claude/settings.json", "tools/guard_answers.py", "AGENTS.md"]
    assert package.shipped([".claude/agents/reviewer.md", ".claude/commands/finalize.md",
                            ".claude/settings.local.json", ".claude/scheduled_tasks.lock"]) == []


def test_the_maintainers_claude_files_are_committed_and_not_shipped():
    # .claude/agents/, .claude/commands/ and the backlog skill are for working on the repo, not for eval PCs.
    tracked = package.tracked_files()
    for rel in (".claude/agents/code-reviewer.md", ".claude/commands/finalize.md",
                ".claude/skills/pr-backlog-triage/SKILL.md"):
        assert rel in tracked, f"{rel} must be committed (see .gitignore)"
        assert package.shipped([rel]) == [], f"{rel} must not ship"
    assert package.shipped([".claude/skills/ai-pc-evals/SKILL.md"]) == [".claude/skills/ai-pc-evals/SKILL.md"]


def test_tag_must_match_version(tmp_path, monkeypatch):
    monkeypatch.setattr(evalversion, "version", lambda repo=None: {"framework": "1.0.0", "tasks": "abc", "commit": "c", "dirty": False})
    with pytest.raises(SystemExit, match="does not match VERSION"):
        package.build(tmp_path, "v1.0.1", files=["VERSION"])


def test_a_dirty_tree_is_not_packaged(tmp_path, monkeypatch):
    monkeypatch.setattr(evalversion, "version", lambda repo=None: {"framework": "1.0.0", "tasks": "abc", "commit": "c", "dirty": True})
    with pytest.raises(SystemExit, match="uncommitted"):
        package.build(tmp_path, "", files=["VERSION"])


def test_fingerprint_changes_when_a_probe_changes(tmp_path):
    for rel in evalversion.FINGERPRINTED:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text("x", encoding="utf-8")
    before = evalversion.tasks_fingerprint(tmp_path)
    (tmp_path / "knowledgework" / "tasks.public.json").write_text("y", encoding="utf-8")
    assert evalversion.tasks_fingerprint(tmp_path) != before
    (tmp_path / "knowledgework" / "tasks.public.json").write_bytes(b"y\r\n")
    after_crlf = evalversion.tasks_fingerprint(tmp_path)
    (tmp_path / "knowledgework" / "tasks.public.json").write_bytes(b"y\n")
    assert evalversion.tasks_fingerprint(tmp_path) == after_crlf  # a Windows checkout is the same eval


def test_a_development_snapshot_pack_is_always_labelled(monkeypatch):
    monkeypatch.setenv("KW_SNAPSHOT_LOCK", "/tmp/dev.lock.json")
    info = evalversion.version()
    assert info["dev_snapshots"] == "/tmp/dev.lock.json"
    assert "DEV SNAPSHOTS: not comparable" in evalversion.label(info)


def test_use_cases_table_is_up_to_date():
    import use_cases

    assert use_cases.main(["--check"]) == 0
    text = use_cases.OUT.read_text(encoding="utf-8")
    kw = use_cases.KW
    n = sum(len(json.loads((kw / f).read_text(encoding="utf-8"))["tasks"]) for f in ("tasks.public.json", "verify_tasks.json", "coding_tasks.json"))
    assert text.count("\n| ") == 1 + n  # header plus one row per task


def test_every_release_has_notes():
    import release_notes

    notes = release_notes.section((package.REPO / "CHANGELOG.md").read_text(encoding="utf-8"), "v" + (package.REPO / "VERSION").read_text().strip())
    assert "### New" in notes and "### Known limits" in notes
    with pytest.raises(SystemExit, match="no notes for v9.9.9"):
        release_notes.section("## v1.0.0\n\nnotes\n", "9.9.9")
    assert release_notes.section("## v1.0.0\n\nfirst\n## v0.9.0\n\nolder\n", "1.0.0") == "first\n"


def test_release_notes_are_within_their_word_budget():
    """CLAUDE.md, "Release notes": the section for VERSION (from v0.7.4 on) and the Unreleased one, so a long
    entry fails in the pull request that adds it rather than at release time."""
    import release_notes

    changelog = (package.REPO / "CHANGELOG.md").read_text(encoding="utf-8")
    version = (package.REPO / "VERSION").read_text().strip()
    checked = {}
    if tuple(int(p) for p in version.split(".")) >= release_notes.BUDGET_FROM:
        checked[f"v{version}"] = (release_notes.section(changelog, version), release_notes.release_kind(version))
    unreleased = re.search(r"^## Unreleased\s*$(.*?)(?=^## |\Z)", changelog, re.M | re.S)
    if unreleased:
        checked["Unreleased"] = (unreleased.group(1), "minor")
    for name, (notes, kind) in checked.items():
        problems = release_notes.over_budget(notes, kind)
        assert not problems, f"CHANGELOG.md, {name}: " + "; ".join(problems)


def test_the_word_budget():
    import release_notes

    long = " ".join(["word"] * 61)
    assert release_notes.bullets(f"intro\n\n### New\n\n- **a**\n  more\n- b\n\n### Fixes\n\n- {long}\n") == [
        "**a** more", "b", long]
    assert release_notes.over_budget(f"### Fixes\n\n- {long}\n", "patch")[0].startswith("a bullet has 61 words")
    many = "\n".join(f"- **entry {i}** " + " ".join(["w"] * 20) for i in range(20))
    assert "at most 350 for a patch" in release_notes.over_budget(f"### New\n\n{many}\n", "patch")[0]
    assert release_notes.over_budget(f"### New\n\n{many}\n", "minor") == []
    assert release_notes.over_budget(f"### New\n\n- a\n\n### Fixes\n\n{many}\n{many}\n", "patch") == []
    # ### New is counted wherever it sits, not only before ### Fixes
    assert release_notes.over_budget(f"### Fixes\n\n- a\n\n### New\n\n{many}\n", "patch")
    assert release_notes.release_kind("0.7.4") == "patch" and release_notes.release_kind("v0.8.0") == "minor"


def test_the_fingerprint_covers_what_decides_portable_inputs_and_keys():
    for rel in ("knowledgework/portable/packs.json", "knowledgework/portable/spec.json",
                "knowledgework/portable/snapshots.lock.json", "kwengine/grade.py", "knowledgework/xlsx_eval.py"):
        assert rel in evalversion.FINGERPRINTED


def test_the_fingerprint_orders_files_the_same_on_every_os(tmp_path, monkeypatch):
    # "B.txt" sorts before "a.txt" byte-wise but after it case-insensitively (Windows Path ordering): the release
    # built on Linux must report the fingerprint a Windows eval PC computes.
    import hashlib

    (tmp_path / "d").mkdir()
    (tmp_path / "d" / "a.txt").write_bytes(b"lower")
    (tmp_path / "d" / "B.txt").write_bytes(b"upper")
    monkeypatch.setattr(evalversion, "FINGERPRINTED", ("d",))
    h = hashlib.sha256()
    for name, body in (("d/B.txt", b"upper"), ("d/a.txt", b"lower")):
        h.update(name.encode() + b"\0" + body + b"\0")
    assert evalversion.tasks_fingerprint(tmp_path) == h.hexdigest()[:12]


def test_pyproject_reads_version_and_dependencies_from_the_files_the_package_ships():
    import tomllib

    project = tomllib.loads((package.REPO / "pyproject.toml").read_text(encoding="utf-8"))
    dynamic = project["tool"]["setuptools"]["dynamic"]
    assert set(project["project"]["dynamic"]) == {"version", "dependencies"}
    assert dynamic["version"] == {"file": "VERSION"} and dynamic["dependencies"] == {"file": "requirements.txt"}
    assert project["project"]["requires-python"] == ">=3.12"
    for f in ("pyproject.toml", "requirements.txt", "constraints.txt", "VERSION"):
        assert not f.startswith(package.EXCLUDE_PREFIXES), f  # the release package installs the same way


def test_constraints_pin_only_what_requirements_ask_for():
    def names(path, sep):
        lines = (ln.split("#")[0].strip() for ln in (package.REPO / path).read_text(encoding="utf-8").splitlines())
        return {ln.split(sep)[0].split(">=")[0].split(";")[0].strip().lower(): ln for ln in lines if ln and not ln.startswith("-")}

    pins = names("constraints.txt", "==")
    assert pins and all("==" in ln for ln in pins.values())
    assert set(pins) <= set(names("requirements.txt", "=="))
