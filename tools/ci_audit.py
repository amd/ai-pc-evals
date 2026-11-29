# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""Turn a scheduled Claude audit's reply into GitHub issues (doc audit) or SARIF (security audit).

usage: python tools/ci_audit.py issues REPLY.json [--dry-run] [--limit N]
       python tools/ci_audit.py sarif REPLY.json --out audit.sarif

REPLY.json is `claude -p --output-format json`'s envelope; its "result" holds a JSON list of findings, bare or in
a ```json block. The doc audit (.github/workflows/doc-audit.yml) files one short issue per finding, keyed by the
doc and what it names (never a line number), and skips a finding an open issue already tracks. The security audit
(.github/workflows/security-audit.yml) writes SARIF for the private code-scanning tab: the repository is public,
so its findings never go to an issue, a comment, the log or an artifact. Standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

#: Marks an issue filed by the doc audit; the key follows.
MARKER = "doc-audit-key:"
#: An issue body's word cap, so a finding stays short.
MAX_WORDS = 200
#: Issues filed per run at most: a bad run can't flood the tracker.
DEFAULT_LIMIT = 10
SEVERITIES = {"high": "error", "medium": "warning", "low": "note"}


class ReplyError(ValueError):
    """The reply holds no list of findings."""


def findings(envelope_text: str) -> List[Dict[str, Any]]:
    """The findings in a `claude -p --output-format json` envelope (or in a bare reply)."""
    try:
        envelope = json.loads(envelope_text)
    except ValueError:
        envelope = envelope_text
    if isinstance(envelope, dict):
        if envelope.get("is_error"):
            raise ReplyError(f"claude reported an error: {str(envelope.get('result'))[:200]}")
        text = envelope.get("result")
        if not isinstance(text, str):
            raise ReplyError("the envelope has no result text")
    elif isinstance(envelope, list):
        return [f for f in envelope if isinstance(f, dict)]
    else:
        text = str(envelope)
    block = re.search(r"```(?:json)?\s*\n(.*?)```", text, re.S)
    body = block.group(1) if block else text[text.find("["):text.rfind("]") + 1]
    try:
        data = json.loads(body)
    except ValueError as exc:
        raise ReplyError(f"the reply's findings are not JSON: {exc}") from exc
    if not isinstance(data, list):
        raise ReplyError("the reply's findings are not a list")
    return [f for f in data if isinstance(f, dict)]


def key(finding: Dict[str, Any]) -> str:
    """A stable key from the doc and what it names, so the same defect found next week matches its issue."""
    subject = re.sub(r"\s+", " ", str(finding.get("subject", ""))).strip().lower()
    raw = f"{str(finding.get('doc', '')).strip().lower()}|{subject}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _cap(text: str, words: int) -> str:
    parts = text.split()
    return text.strip() if len(parts) <= words else " ".join(parts[:words]) + " …"


def issue(finding: Dict[str, Any]) -> Dict[str, str]:
    """{title, body} of the issue for one doc finding."""
    doc = str(finding.get("doc", "")).strip() or "docs"
    subject = str(finding.get("subject", "")).strip() or "a command"
    body = "\n\n".join(_cap(str(finding.get(f, "")), 70) for f in ("says", "code", "fix") if finding.get(f))
    body = _cap(f"**{doc}**: {subject}\n\n{body}", MAX_WORDS)
    title = f"Docs: {doc}: {subject}"
    return {"title": title if len(title) <= 120 else title[:119] + "…",
            "body": f"{body}\n\n<!-- {MARKER} {key(finding)} -->\n"}


def gh(*args: str) -> str:
    return subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def open_keys(run: Callable[..., str] = gh) -> set:
    """The keys of the doc-audit issues still open, or closed as not planned (a false positive a maintainer
    dismissed must not come back every week). One closed as completed is filed again if the defect returns."""
    issues = json.loads(run("issue", "list", "--state", "all", "--limit", "1000",
                            "--json", "body,state,stateReason") or "[]")
    tracked = [i for i in issues if i.get("state", "OPEN").upper() == "OPEN"
               or str(i.get("stateReason") or "").upper() == "NOT_PLANNED"]
    return {m.group(1) for i in tracked for m in re.finditer(re.escape(MARKER) + r"\s*([0-9a-f]{16})", i.get("body") or "")}


def file_issues(found: Sequence[Dict[str, Any]], run: Callable[..., str] = gh, dry_run: bool = False,
                limit: int = DEFAULT_LIMIT) -> List[str]:
    """File an issue per new finding; return one summary line per finding."""
    known, seen = open_keys(run), set()
    lines, filed = [], 0
    for f in found:
        k = key(f)
        new = issue(f)
        if k in known:
            lines.append(f"- already open (or dismissed): {new['title']}")
            continue
        if k in seen:
            lines.append(f"- same defect twice in this reply: {new['title']}")
            continue
        seen.add(k)
        if filed >= limit:
            lines.append(f"- over this run's limit of {limit}, next run: {new['title']}")
            continue
        filed += 1
        if dry_run:
            lines.append(f"- would file: {new['title']}")
        else:
            url = run("issue", "create", "--title", new["title"], "--body", new["body"]).strip()
            lines.append(f"- filed: {new['title']} {url}")
    return lines


def sarif(found: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """SARIF 2.1.0 for the security audit's findings."""
    rules: Dict[str, Dict[str, Any]] = {}
    results = []
    for f in found:
        rule = re.sub(r"[^A-Za-z0-9._-]+", "-", str(f.get("rule") or "claude-security")).strip("-") or "claude-security"
        rules.setdefault(rule, {"id": rule, "shortDescription": {"text": str(f.get("title") or rule)[:200]}})
        try:
            line = max(1, int(f.get("line") or 1))
        except (TypeError, ValueError):
            line = 1
        results.append({
            "ruleId": rule,
            "level": SEVERITIES.get(str(f.get("severity", "")).lower(), "warning"),
            "message": {"text": _cap(f"{f.get('title', '')}. {f.get('detail', '')}".strip(". "), 150) or rule},
            "locations": [{"physicalLocation": {"artifactLocation": {"uri": str(f.get("file") or "README.md")},
                                                "region": {"startLine": line}}}],
        })
    return {"version": "2.1.0", "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
            "runs": [{"tool": {"driver": {"name": "claude-security-audit", "rules": list(rules.values())}},
                      "results": results}]}


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("issues", help="file the doc audit's findings as issues")
    p.add_argument("reply", type=Path)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--limit", type=int, default=DEFAULT_LIMIT)
    p = sub.add_parser("sarif", help="write the security audit's findings as SARIF")
    p.add_argument("reply", type=Path)
    p.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        found = findings(args.reply.read_text(encoding="utf-8"))
    except (OSError, ReplyError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if args.cmd == "sarif":
        args.out.write_text(json.dumps(sarif(found), indent=1), encoding="utf-8")
        print(f"{len(found)} finding(s) written as SARIF")  # counts only: the log is public
        return 0
    lines = file_issues(found, dry_run=args.dry_run, limit=args.limit)
    print(f"{len(found)} finding(s)")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
