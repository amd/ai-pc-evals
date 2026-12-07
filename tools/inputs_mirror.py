# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""The project's mirror of pinned task inputs: one GitHub release, tagged `inputs`, one asset per file.

usage: python tools/inputs_mirror.py list
       python tools/inputs_mirror.py check [--allow-no-release]
       python tools/inputs_mirror.py publish [--dry-run]

Every input knowledgework/build_fixtures.py downloads is pinned by SHA-256 (PINS). When a publisher changes a file,
the pinned bytes are gone from the web, and a PC without a copy can't build that task. So the project keeps a copy of
every pinned file whose licence allows it (build_fixtures.LICENCES) on the release tagged `inputs`, each asset named
by its SHA-256. The build takes a file from there before it asks the publisher (KW_INPUTS_URL). Files whose terms
don't allow redistribution are never put there: they always come from their publisher.

``list`` counts the pinned files that may be mirrored and those that may not, with their size in this PC's cache.

``check`` asks GitHub's API which assets the release has, and exits 1 naming every mirrorable pinned file it lacks,
or when the release doesn't exist (``--allow-no-release``: a warning instead, for CI before the first publish, and
when GitHub's API doesn't answer). An asset whose digest isn't the SHA-256 its name says counts as missing.
Set GITHUB_TOKEN to avoid the API's limit for anonymous calls.

``publish`` (a maintainer, by hand, signed in to `gh` with write access) uploads every missing mirrorable file from
this PC's cache or KW_MIRROR, after checking its SHA-256, and creates the release first if it doesn't exist. It
never uploads a file that may not be mirrored and never replaces an asset. ``--dry-run`` says what it would do.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

REPO = Path(__file__).resolve().parents[1]
for _p in (REPO, REPO / "knowledgework"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import build_fixtures as bf  # noqa: E402

GITHUB_REPO = "amd/ai-pc-evals"
TAG = "inputs"
TITLE = "Pinned task inputs"
API = "https://api.github.com"
UPLOAD_BATCH = 20  # files per `gh release upload`, to keep each command line short


def pinned() -> List[Dict[str, Any]]:
    """Every pinned source once (SOURCES and EXTRA_SOURCES): url, name, pin, licence and whether it may be mirrored."""
    seen: Dict[str, Dict[str, Any]] = {}
    for src in [s for srcs in bf.SOURCES.values() for s in srcs] + bf.EXTRA_SOURCES:
        pin = bf.PINS.get(src.url)
        if pin and src.url not in seen:
            seen[src.url] = {"src": src, "url": src.url, "name": src.name, "pin": pin, "license": src.license,
                             "redistributable": bf.redistributable(src)}
    return sorted(seen.values(), key=lambda e: (e["name"], e["url"]))


def mirrorable(entries: Sequence[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """{sha256: entry} for the files that may go on the release: one asset per distinct file."""
    out: Dict[str, Dict[str, Any]] = {}
    for e in entries:
        if e["redistributable"]:
            out.setdefault(e["pin"], e)
    return out


def local_copy(entry: Dict[str, Any], verify: bool = False) -> Optional[Path]:
    """This PC's copy of a pinned file: in the cache, else in KW_MIRROR; checked against its pin when *verify*."""
    for path in (bf.pinned_path(entry["src"], entry["pin"]),
                 bf.MIRROR / entry["pin"] / entry["name"] if bf.MIRROR else None):
        if path and path.is_file() and (not verify or bf.sha256_file(path) == entry["pin"]):
            return path
    return None


def _mb(paths: Sequence[Optional[Path]]) -> str:
    return f"{sum(p.stat().st_size for p in paths if p) / 1e6:.1f} MB"


# ---------------------------------------------------------------------------
# GitHub
# ---------------------------------------------------------------------------


def _get_json(url: str) -> Any:
    """GET a GitHub API URL; urllib.error.HTTPError for a status other than 2xx."""
    from kwengine.tls import ssl_context, use_os_trust_store

    use_os_trust_store()
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28",
               "User-Agent": bf.USER_AGENT}
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    context = ssl_context()
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60,
                                **({"context": context} if context else {})) as resp:
        return json.load(resp)


def release_assets(repo: str = GITHUB_REPO, tag: str = TAG,
                   get: Optional[Callable[[str], Any]] = None) -> Optional[Dict[str, Optional[str]]]:
    """{asset name: its digest ('sha256:...', or None)} on the release *tag*, or None if there is no such release."""
    get = get or _get_json
    try:
        release = get(f"{API}/repos/{repo}/releases/tags/{tag}")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    assets: Dict[str, Optional[str]] = {}
    page = 1
    while True:
        batch = get(f"{API}/repos/{repo}/releases/{release['id']}/assets?per_page=100&page={page}")
        assets.update({a["name"]: a.get("digest") for a in batch})
        if len(batch) < 100:
            return assets
        page += 1


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


def cmd_list(args: argparse.Namespace) -> int:
    entries = pinned()
    mirror = mirrorable(entries)
    kept = {e["pin"]: e for e in entries if not e["redistributable"] and e["pin"] not in mirror}
    for label, group in (("may be mirrored", mirror), ("may not be mirrored (always from the publisher)", kept)):
        copies = [local_copy(e) for e in group.values()]
        absent = sum(c is None for c in copies)
        print(f"{label}: {len(group)} files, {_mb(copies)} in this PC's cache"
              + (f" ({absent} not in it)" if absent else ""))
    print("\nNot mirrored, by licence:")
    by_licence: Dict[str, List[str]] = {}
    for e in kept.values():
        by_licence.setdefault(e["license"], []).append(e["name"])
    for licence, names in sorted(by_licence.items()):
        print(f"  {licence}: {len(names)} files")
    return 0


def damaged(assets: Dict[str, Optional[str]]) -> List[str]:
    """The assets whose digest, as GitHub reports it, is not the SHA-256 their name says, or is missing."""
    return sorted(n for n, d in assets.items() if d != f"sha256:{n}")


def good_assets(assets: Optional[Dict[str, Optional[str]]]) -> List[str]:
    """The assets a build can use: those whose digest GitHub reports as the SHA-256 their name says."""
    bad = set(damaged(assets or {}))
    return sorted(n for n in (assets or {}) if n not in bad)


def missing_assets(assets: Dict[str, Optional[str]], mirror: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    """The mirrorable files the release lacks, or holds with other bytes than the name says."""
    good = set(good_assets(assets))
    return [e for pin, e in sorted(mirror.items(), key=lambda kv: kv[1]["name"]) if pin not in good]


def cmd_check(args: argparse.Namespace) -> int:
    try:
        assets = release_assets(args.repo)
    except (OSError, ValueError) as e:  # GitHub's API didn't answer: not the change's fault
        msg = f"could not read the `{TAG}` release from GitHub's API ({e})"
        if args.allow_no_release:
            print(f"::warning::{msg}" if os.environ.get("GITHUB_ACTIONS") else f"WARNING: {msg}")
            return 0
        print(f"ERROR: {msg}", file=sys.stderr)
        return 1
    if assets is None:
        msg = (f"The release `{TAG}` doesn't exist on {args.repo} yet, so no pinned input is mirrored. A maintainer "
               "creates it with `python tools/inputs_mirror.py publish` (docs/TASKS.md, 'The inputs mirror').")
        if args.allow_no_release:
            print(f"::warning::{msg}" if os.environ.get("GITHUB_ACTIONS") else f"WARNING: {msg}")
            return 0
        print(f"ERROR: {msg}", file=sys.stderr)
        return 1
    mirror = mirrorable(pinned())
    missing = missing_assets(assets, mirror)
    if not missing:
        print(f"All {len(mirror)} mirrorable pinned inputs are on the `{TAG}` release.")
        return 0
    print(f"ERROR: {len(missing)} of {len(mirror)} mirrorable pinned inputs are not on the `{TAG}` release "
          "(or have other bytes there):", file=sys.stderr)
    for e in missing:
        print(f"  {e['pin']}  {e['name']}  {e['url']}", file=sys.stderr)
    print("A maintainer publishes them with `python tools/inputs_mirror.py publish` on a PC that has built the tasks "
          "(docs/TASKS.md, 'The inputs mirror').", file=sys.stderr)
    if damaged(assets):
        print(f"Delete the ones with other bytes first: gh release delete-asset {TAG} <SHA-256> --repo {args.repo}",
              file=sys.stderr)
    return 1


_US_PD = ("Work of the US federal government{}: public domain in the United States (17 USC 105).",
          "https://www.copyright.gov/title17/92chap1.html#105")
_CC_BY = "https://creativecommons.org/licenses/by/4.0/"
_CC_BY_SA = "https://creativecommons.org/licenses/by-sa/4.0/"
_CC0 = "https://creativecommons.org/publicdomain/zero/1.0/"
#: Per licence string that may be mirrored (build_fixtures.LICENCES): the notice its terms ask for, and the licence's
#: URL. "{}" takes the agency named in the licence string. Open-source files are in OPEN_SOURCE, per project.
ATTRIBUTION: Dict[str, Tuple[str, str]] = {
    "NASA media (not copyrighted; no logos/insignia)":
        ("NASA media: not copyrighted in the United States. No NASA logo or insignia is included.",
         "https://www.nasa.gov/nasa-brand-center/images-and-media/"),
    "Open Government Licence v3.0 (HM Revenue & Customs)":
        ("Contains public sector information licensed under the Open Government Licence v3.0. Source: HM Revenue "
         "& Customs.", "https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/"),
    "Public domain / CC0 per Wikimedia Commons file page":
        ("Public domain or CC0, as marked on the file's Wikimedia Commons page.", _CC0),
    "CC0 (seriesseed/equity README)": ("Series Seed documents, dedicated to the public domain under CC0 1.0.", _CC0),
    "CC BY 4.0 (Bonterms)": ("© Bonterms, licensed under CC BY 4.0. Unmodified.", _CC_BY),
    "CC BY 4.0 (Common Paper)": ("© Common Paper, licensed under CC BY 4.0. Unmodified.", _CC_BY),
    "CC BY-SA 4.0 (Benlisquare, via Wikimedia Commons; used unmodified)":
        ("© Benlisquare, via Wikimedia Commons, licensed under CC BY-SA 4.0. Unmodified.", _CC_BY_SA),
    "CC BY-SA 4.0 (Dinkun Chen, via Wikimedia Commons; used unmodified)":
        ("© Dinkun Chen, via Wikimedia Commons, licensed under CC BY-SA 4.0. Unmodified.", _CC_BY_SA),
    "CC BY-SA 4.0 (FarihF10, via Wikimedia Commons; used unmodified)":
        ("© FarihF10, via Wikimedia Commons, licensed under CC BY-SA 4.0. Unmodified.", _CC_BY_SA),
    "CC BY-ND 4.0 (Raspberry Pi Ltd; redistributed unmodified)":
        ("© Raspberry Pi Ltd, licensed under CC BY-ND 4.0. Unmodified.",
         "https://creativecommons.org/licenses/by-nd/4.0/"),
    "W3C Document License (copied unmodified, notice kept)":
        ("© World Wide Web Consortium (W3C), under the W3C Document License. Unmodified, notice kept.",
         "https://www.w3.org/copyright/document-license-2023/"),
}
#: The open-source files, per project ("owner/repo" on raw.githubusercontent.com, or the host): the licence, the
#: holder, and the licence file's name in the project.
OPEN_SOURCE: Dict[str, Tuple[str, str, str]] = {
    "expressjs/express": ("MIT", "the Express authors", "LICENSE"),
    "facebook/react": ("MIT", "Meta Platforms, Inc. and affiliates", "LICENSE"),
    "psf/requests": ("Apache-2.0", "Kenneth Reitz and the Requests authors", "LICENSE"),
    "microsoft/vscode": ("MIT", "Microsoft Corporation", "LICENSE.txt"),
    "kubernetes/kubernetes": ("Apache-2.0", "the Kubernetes Authors", "LICENSE"),
    "twbs/bootstrap": ("MIT", "The Bootstrap Authors", "LICENSE"),
    "vuejs/core": ("MIT", "Yuxi (Evan) You and Vue contributors", "LICENSE"),
    "scanny/python-pptx": ("MIT", "Steve Canny", "LICENSE"),
    "www.apache.org": ("Apache-2.0", "The Apache Software Foundation", "LICENSE-2.0.txt"),
}
NOTICES_URL = f"https://github.com/{GITHUB_REPO}/blob/main/THIRD_PARTY_NOTICES.md"


def attribution(entry: Dict[str, Any]) -> Tuple[str, str]:
    """(the notice its licence asks for, the licence's URL) for a file that may be mirrored; KeyError if unknown."""
    lic = entry["license"]
    if lic.startswith("US federal government work, public domain (17 USC 105)"):
        agency = lic[len("US federal government work, public domain (17 USC 105)"):].strip()
        return _US_PD[0].format(f" {agency}" if agency else ""), _US_PD[1]
    if lic == "Upstream open-source licence (MIT/Apache-2.0), notices kept":
        parts = urllib.parse.urlparse(entry["url"])
        if parts.netloc == "raw.githubusercontent.com":
            owner, repo, ref = parts.path.strip("/").split("/")[:3]
            spdx, holder, file = OPEN_SOURCE[f"{owner}/{repo}"]
            link = f"https://github.com/{owner}/{repo}/blob/{ref}/{file}"
        else:
            spdx, holder, file = OPEN_SOURCE[parts.netloc]
            link = "https://www.apache.org/licenses/LICENSE-2.0"
        return f"© {holder}, licensed under {spdx}. Unmodified; the project's notice is kept.", link
    return ATTRIBUTION[lic]


def release_notes(entries: Sequence[Dict[str, Any]]) -> str:
    """The release's description: what it is, and per file its source, the notice its licence asks for and the
    licence's URL (the attribution)."""
    lines = ["Copies of the task inputs that ai-pc-evals pins by SHA-256, for builds whose publisher has since "
             "changed or removed the file. Each asset is named by its SHA-256 and is the publisher's file, "
             "unmodified, under the publisher's terms below. Files whose terms don't allow redistribution are "
             f"not here. Using these files gives you no rights beyond their terms: see [THIRD_PARTY_NOTICES.md]"
             f"({NOTICES_URL}).", "",
             "| SHA-256 | File | Source | Notice | Licence |", "|---|---|---|---|---|"]
    for e in sorted(entries, key=lambda e: (e["name"], e["pin"])):
        notice, link = attribution(e)
        lines.append(f"| `{e['pin']}` | {e['name']} | {e['url']} | {notice} | {link} |")
    return "\n".join(lines) + "\n"


def _gh(*argv: str) -> None:
    subprocess.run(["gh", *argv], check=True)


def cmd_publish(args: argparse.Namespace) -> int:
    assets = release_assets(args.repo)
    mirror = mirrorable(pinned())
    todo = [e for e in mirror.values() if e["pin"] not in (assets or {})]
    have, absent = [], []
    for e in sorted(todo, key=lambda e: e["name"]):
        path = local_copy(e, verify=True)
        (have if path else absent).append((e, path))
    for e, _ in have:  # the allowlist decides, nothing else
        assert e["redistributable"] and bf.redistributable(e["src"]), e["url"]
    on_release = [e for pin, e in mirror.items() if pin in (assets or {})] + [e for e, _ in have]
    verb = "would" if args.dry_run else "will"
    if assets is None:
        print(f"The release `{TAG}` doesn't exist on {args.repo}: it {verb} be created (not marked latest).")
    print(f"{len(mirror) - len(todo)} of {len(mirror)} mirrorable files are on the release; "
          f"{len(have)} {verb} be uploaded ({_mb([p for _, p in have])}).")
    for e, _ in have:
        print(f"  {e['pin']}  {e['name']}")
    bad = damaged(assets or {})
    if bad:
        print(f"{len(bad)} assets have other bytes than their name says, and publish never replaces one: delete each "
              f"with `gh release delete-asset {TAG} <SHA-256> --repo {args.repo}`, then publish again:")
        for name in bad:
            print(f"  {name}")
    if absent:
        print(f"{len(absent)} are not in this PC's cache or KW_MIRROR with their pinned bytes (build those tasks "
              "first, or take them from another PC):")
        for e, _ in absent:
            print(f"  {e['pin']}  {e['name']}  {e['url']}")
    if args.dry_run or not have:  # nothing to upload: never an empty release
        return 1 if absent or bad else 0
    if not shutil.which("gh"):
        print("ERROR: publishing needs the GitHub CLI, `gh`, signed in with write access to the repository.",
              file=sys.stderr)
        return 1
    with tempfile.TemporaryDirectory(prefix="kw-inputs-") as tmp:
        notes = Path(tmp) / "notes.md"
        notes.write_text(release_notes(on_release), encoding="utf-8")
        if assets is None:
            _gh("release", "create", TAG, "--repo", args.repo, "--title", TITLE, "--notes-file", str(notes),
                "--latest=false")
        staged = []
        for e, path in have:  # the asset's name is the file's name: its SHA-256
            out = Path(tmp) / e["pin"]
            try:
                os.link(path, out)
            except OSError:
                shutil.copyfile(path, out)
            staged.append(str(out))
        for i in range(0, len(staged), UPLOAD_BATCH):  # no --clobber: an existing asset is never replaced
            _gh("release", "upload", TAG, "--repo", args.repo, *staged[i:i + UPLOAD_BATCH])
            print(f"uploaded {min(i + UPLOAD_BATCH, len(staged))} of {len(staged)}", flush=True)
        if assets is not None:
            _gh("release", "edit", TAG, "--repo", args.repo, "--notes-file", str(notes))
    return 1 if absent or bad else 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo", default=GITHUB_REPO, help=f"owner/name of the repository (default {GITHUB_REPO})")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="count the pinned files that may and may not be mirrored")
    c = sub.add_parser("check", help="exit 1 unless every mirrorable pinned file is on the release")
    c.add_argument("--allow-no-release", action="store_true",
                   help="only warn when the release doesn't exist yet or GitHub's API doesn't answer (CI)")
    p = sub.add_parser("publish", help="upload the missing mirrorable files (a maintainer, with gh)")
    p.add_argument("--dry-run", action="store_true", help="say what would be uploaded, upload nothing")
    args = ap.parse_args(argv)
    return {"list": cmd_list, "check": cmd_check, "publish": cmd_publish}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
