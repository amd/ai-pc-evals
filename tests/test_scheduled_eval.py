# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""tools/scheduled_eval.py: the order of its steps, a failed setup check stops it, and a PR touches one file."""
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import scheduled_eval  # noqa: E402

ARGS = ["--agent", "claude-code", "--model", "sonnet", "--suite", "smoke", "--machine", "Test PC"]


def script(cmd):
    """The tool or program a printed or run command calls: 'keys.py', 'run_eval.py', 'git', 'gh'."""
    return Path(cmd[1]).name if cmd[0] == scheduled_eval.PY else cmd[0]


class Calls(list):
    """The commands run, and the fake that ran them (its .codes set a program's exit code)."""


@pytest.fixture
def calls(monkeypatch, tmp_path):
    monkeypatch.setenv("KW_EVAL_HOME", str(tmp_path / "eval"))
    monkeypatch.setenv("KW_GRADED_HOME", str(tmp_path / "graded"))
    seen = Calls()

    def fake_run(cmd, cwd=None, check=False, **kw):
        seen.append(list(cmd))
        return subprocess.CompletedProcess(cmd, fake_run.codes.get(script(cmd), 0), stdout="2.0.0 (Claude Code)\n")
    fake_run.codes = {}
    monkeypatch.setattr(scheduled_eval.subprocess, "run", fake_run)
    seen.fake = fake_run
    return seen


def test_dry_run_prints_the_steps_in_order_and_runs_none(calls, capsys):
    assert scheduled_eval.main(ARGS + ["--dry-run", "--open-pr"]) == 0
    assert calls == []
    lines = [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("$ ")]
    order = [next(w for w in ("keys.py", "preflight.py", "run_eval.py", "fetch", "worktree", "results_tables.py",
                              "add", "commit", "push", "pr create") if w in ln) for ln in lines]
    assert order == ["keys.py", "preflight.py", "run_eval.py", "fetch", "worktree", "results_tables.py",
                     "add", "commit", "push", "pr create"]
    assert "check --deep" in lines[0]
    assert "--suite smoke" in lines[2] and "--out" in lines[2]
    assert "fetch origin main" in lines[3]
    assert "=claude-code sonnet smoke" in lines[5]


@pytest.mark.parametrize("failing", ["keys.py", "preflight.py"])
def test_a_failed_setup_check_stops_before_any_run(calls, capsys, failing):
    calls.fake.codes[failing] = 1
    assert scheduled_eval.main(ARGS) == 1
    assert not any(script(c) == "run_eval.py" for c in calls)
    assert "stopped: the setup check failed" in capsys.readouterr().out


def test_a_failed_run_is_not_recorded(calls):
    calls.fake.codes["run_eval.py"] = 1
    assert scheduled_eval.main(ARGS) == 1
    assert not any(script(c) == "results_tables.py" for c in calls)


def test_the_pull_request_commits_only_the_scoreboard_file(tmp_path):
    cmds = scheduled_eval.pr_commands(tmp_path, "scoreboard/x", "scoreboard/claude-code.json", "t", "b")
    git = [c for c in cmds if c[0] == "git"]
    assert [c[3] for c in git] == ["add", "commit", "push"]
    for c in git[:2]:
        assert c[-2:] == ["--", "scoreboard/claude-code.json"]
    assert git[2][-2:] == ["origin", "scoreboard/x"], "only the new branch is pushed"
    assert not any("main" in c for c in git)
    gh = cmds[-1]
    assert gh[:3] == ["gh", "pr", "create"] and gh[gh.index("--base") + 1] == "main"


def test_the_branch_is_made_from_origin_main_and_named_for_the_run(calls, capsys):
    assert scheduled_eval.main(ARGS + ["--dry-run", "--open-pr"]) == 0
    out = capsys.readouterr().out
    assert "worktree add -b scoreboard/claude-code-sonnet-" in out and out.split("worktree add", 1)[1].split("\n")[0].endswith("origin/main")
    assert scheduled_eval.branch_name("other app", "Model/7B", dt.date(2026, 11, 28)) == \
        "scoreboard/other-app-Model-7B-2026-11-28"


def test_a_drop_in_passes_is_a_warning(tmp_path):
    board = tmp_path / "b.json"
    board.write_text(json.dumps({"arms": {"a": {"summary": {"passed": 7}}}}), encoding="utf-8")
    assert scheduled_eval.passed(board, "a") == 7 and scheduled_eval.passed(board, "b") is None
    assert scheduled_eval.passed(tmp_path / "none.json", "a") is None
    assert scheduled_eval.regression(7, 5, "a") == "warning: a passed 5 task(s), 7 before"
    assert scheduled_eval.regression(7, 7, "a") == "" and scheduled_eval.regression(None, 5, "a") == ""


def test_it_never_names_answer_material():
    text = (Path(scheduled_eval.__file__)).read_text(encoding="utf-8")
    code = text.split('"""', 2)[2]
    for name in ("scorecard.json", "judge-input.txt", "answers.enc", "manifest.json"):
        assert name not in code


def test_open_pr_commits_the_scoreboard_on_a_new_branch_of_a_real_repository(tmp_path, monkeypatch):
    """Real git against a local bare 'origin': the branch is made from origin/main, holds one new commit that
    changes only the scoreboard, is pushed there, and main and this checkout are untouched. gh is faked."""
    real_run = subprocess.run
    for var in ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME"):
        monkeypatch.setenv(var, "t")
    for var in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
        monkeypatch.setenv(var, "t@example.com")
    origin, repo = tmp_path / "origin.git", tmp_path / "repo"

    def git(*args, at=repo):
        return real_run(["git", "-C", str(at), *args], capture_output=True, text=True, check=True).stdout

    real_run(["git", "init", "-q", "--bare", str(origin)], check=True)
    real_run(["git", "init", "-q", str(repo)], check=True)
    git("checkout", "-q", "-b", "main")
    (repo / "README.md").write_text("x\n", encoding="utf-8")
    git("add", "README.md")
    git("commit", "-q", "-m", "init")
    git("remote", "add", "origin", str(origin))
    git("push", "-q", "-u", "origin", "main")
    main_before = git("rev-parse", "main", at=origin)
    monkeypatch.setattr(scheduled_eval, "REPO", repo)
    monkeypatch.setenv("KW_EVAL_HOME", str(tmp_path / "eval"))
    monkeypatch.setenv("KW_GRADED_HOME", str(tmp_path / "graded"))
    gh = []

    def fake_run(cmd, cwd=None, check=False, **kw):
        cmd = list(cmd)
        if cmd[0] == "git":
            return real_run(cmd, cwd=cwd, check=check, capture_output=True, text=True)
        if cmd[0] == "gh":
            gh.append(cmd)
        elif script(cmd) == "results_tables.py":
            board = Path(cmd[cmd.index("--scoreboard-out") + 1])
            board.parent.mkdir(parents=True, exist_ok=True)
            board.write_text(json.dumps({"arms": {"claude-code sonnet smoke": {"summary": {"passed": 1}}}}),
                             encoding="utf-8")
        return subprocess.CompletedProcess(cmd, 0, stdout="")
    monkeypatch.setattr(scheduled_eval.subprocess, "run", fake_run)

    assert scheduled_eval.main(ARGS + ["--agent-version", "2.0.0", "--open-pr"]) == 0
    branch = gh[0][gh[0].index("--head") + 1]
    assert branch.startswith("scoreboard/claude-code-sonnet-")
    log = git("log", "--format=%s", f"main..{branch}", at=origin).splitlines()
    assert len(log) == 1 and log[0].startswith("Scoreboard: claude-code sonnet smoke (")
    assert git("diff", "--name-only", f"main...{branch}", at=origin).split() == ["scoreboard/claude-code.json"]
    assert git("rev-parse", "main", at=origin) == main_before, "main is never pushed"
    assert git("branch", "--show-current").strip() == "main"
    assert not (repo / "scoreboard").exists(), "the checkout itself is left as it was"
    assert len(git("worktree", "list").splitlines()) == 1, "the temporary worktree is removed"
