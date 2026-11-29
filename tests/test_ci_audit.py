# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""tools/ci_audit.py: the scheduled audits' replies become deduplicated issues (docs) or SARIF (security)."""
import json

import pytest

import ci_audit

FINDING = {"doc": "docs/RUNNING.md", "subject": "run_eval.py --fast", "says": "Use --fast to skip grading.",
           "code": "run_eval.py has no --fast flag.", "fix": "Use --no-grade."}


def envelope(result, is_error=False):
    return json.dumps({"type": "result", "is_error": is_error, "result": result})


def test_findings_come_from_a_json_block_or_a_bare_list():
    assert ci_audit.findings(envelope("Here:\n```json\n[" + json.dumps(FINDING) + "]\n```\n")) == [FINDING]
    assert ci_audit.findings(envelope("[" + json.dumps(FINDING) + "]")) == [FINDING]
    assert ci_audit.findings(envelope("[]")) == []


def test_an_error_or_a_reply_without_a_list_fails_loudly():
    with pytest.raises(ci_audit.ReplyError, match="error"):
        ci_audit.findings(envelope("credit balance too low", is_error=True))
    with pytest.raises(ci_audit.ReplyError):
        ci_audit.findings(envelope("I found nothing worth reporting."))


def test_the_key_ignores_wording_of_the_fix_and_line_numbers():
    moved = dict(FINDING, says="Line 40 now says --fast.", fix="Drop it.")
    assert ci_audit.key(moved) == ci_audit.key(FINDING)
    assert ci_audit.key(dict(FINDING, subject="run_eval.py --slow")) != ci_audit.key(FINDING)


def test_an_issue_is_short_and_carries_its_key():
    long = dict(FINDING, says="word " * 500)
    new = ci_audit.issue(long)
    assert len(new["body"].split()) <= ci_audit.MAX_WORDS + 10
    assert f"{ci_audit.MARKER} {ci_audit.key(long)}" in new["body"]
    assert new["title"].startswith("Docs: docs/RUNNING.md: ")


class FakeGh:
    def __init__(self, open_bodies=(), closed=()):
        self.open = [{"body": b, "state": "OPEN", "stateReason": ""} for b in open_bodies]
        self.open += [{"body": b, "state": "CLOSED", "stateReason": reason} for b, reason in closed]
        self.created = []

    def __call__(self, *args):
        if args[:2] == ("issue", "list"):
            return json.dumps(self.open)
        if args[:2] == ("issue", "create"):
            self.created.append(args)
            return "https://github.com/x/y/issues/1\n"
        raise AssertionError(args)


def test_a_finding_already_open_is_not_filed_again_and_duplicates_in_one_run_collapse():
    gh = FakeGh([ci_audit.issue(FINDING)["body"]])
    lines = ci_audit.file_issues([FINDING, dict(FINDING, fix="other")], run=gh)
    assert not gh.created and all("already open" in line for line in lines)
    gh = FakeGh()
    lines = ci_audit.file_issues([FINDING, dict(FINDING, fix="other")], run=gh)
    assert len(gh.created) == 1 and "twice in this reply" in lines[1]


def test_a_dismissed_finding_stays_dismissed_but_a_fixed_one_that_returns_is_filed_again():
    body = ci_audit.issue(FINDING)["body"]
    gh = FakeGh(closed=[(body, "NOT_PLANNED")])
    ci_audit.file_issues([FINDING], run=gh)
    assert not gh.created
    gh = FakeGh(closed=[(body, "COMPLETED")])
    ci_audit.file_issues([FINDING], run=gh)
    assert len(gh.created) == 1


def test_the_limit_and_dry_run_file_nothing_extra():
    many = [dict(FINDING, subject=f"flag {i}") for i in range(5)]
    gh = FakeGh()
    lines = ci_audit.file_issues(many, run=gh, limit=2)
    assert len(gh.created) == 2 and sum("next run" in line for line in lines) == 3
    gh = FakeGh()
    ci_audit.file_issues(many, run=gh, dry_run=True)
    assert not gh.created


def test_sarif_has_a_result_per_finding_with_a_level_and_location():
    out = ci_audit.sarif([{"file": "tools/keys.py", "line": "12", "rule": "path traversal", "severity": "high",
                           "title": "Unchecked path", "detail": "A name with .. escapes the folder."},
                          {"file": "tools/audit.py", "line": None, "severity": "odd", "title": "x"}])
    results = out["runs"][0]["results"]
    assert out["version"] == "2.1.0" and len(results) == 2
    assert results[0]["ruleId"] == "path-traversal" and results[0]["level"] == "error"
    assert results[0]["locations"][0]["physicalLocation"]["region"]["startLine"] == 12
    assert results[1]["level"] == "warning" and results[1]["ruleId"] == "claude-security"
    assert results[1]["locations"][0]["physicalLocation"]["region"]["startLine"] == 1


def test_the_sarif_command_prints_counts_only(tmp_path, capsys):
    reply = tmp_path / "reply.json"
    reply.write_text(envelope(json.dumps([{"file": "tools/keys.py", "line": 3, "title": "secret detail"}])),
                     encoding="utf-8")
    assert ci_audit.main(["sarif", str(reply), "--out", str(tmp_path / "a.sarif")]) == 0
    out = capsys.readouterr().out
    assert "secret detail" not in out and "1 finding" in out
    assert json.loads((tmp_path / "a.sarif").read_text(encoding="utf-8"))["runs"][0]["results"]


def test_a_bad_reply_exits_1(tmp_path):
    reply = tmp_path / "reply.json"
    reply.write_text(envelope("no list here"), encoding="utf-8")
    assert ci_audit.main(["issues", str(reply), "--dry-run"]) == 1
