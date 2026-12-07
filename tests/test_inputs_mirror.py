# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""tools/inputs_mirror.py: list, check and publish the inputs release, offline (GitHub's API and gh are faked)."""
import hashlib
import urllib.error

import pytest

import build_fixtures as bf
import inputs_mirror as im

US = "US federal government work, public domain (17 USC 105)"
CURL = "curl mailing-list archive (no license statement) - fetched at build, kept local, never redistributed"
OPEN_A = bf.Source("a.csv", "https://example.invalid/a.csv", US)
OPEN_B = bf.Source("b.pdf", "https://example.invalid/b.pdf", "CC BY 4.0 (Bonterms)")
CLOSED = bf.Source("thread.html", "https://example.invalid/thread.html", CURL)


def sha(data):
    return hashlib.sha256(data).hexdigest()


PIN = {s.url: sha(s.url.encode()) for s in (OPEN_A, OPEN_B, CLOSED)}


@pytest.fixture
def cached(tmp_path, monkeypatch):
    """Three pinned sources, all in a made-up cache: two that may be mirrored and one that may not."""
    monkeypatch.setattr(bf, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(bf, "MIRROR", None)
    monkeypatch.setattr(bf, "PINS", dict(PIN))
    monkeypatch.setattr(bf, "SOURCES", {"kw-90": [OPEN_A, CLOSED], "kw-91": [OPEN_A]})
    monkeypatch.setattr(bf, "EXTRA_SOURCES", [OPEN_B])
    for s in (OPEN_A, OPEN_B, CLOSED):
        path = bf.pinned_path(s, PIN[s.url])
        path.parent.mkdir(parents=True)
        path.write_bytes(s.url.encode())
    return tmp_path


def fake_api(monkeypatch, assets, pages=None):
    """GitHub's API: the release `inputs` with *assets* ({name: digest}), or no release when *assets* is None."""
    asked = []

    def get(url):
        asked.append(url)
        if url.endswith("/releases/tags/inputs"):
            if assets is None:
                raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)
            return {"id": 7}
        page = int(url.rsplit("page=", 1)[1])
        items = [{"name": n, "digest": d} for n, d in assets.items()]
        return (pages or {}).get(page, items if page == 1 else [])
    monkeypatch.setattr(im, "_get_json", get)
    return asked


def no_gh(monkeypatch):
    monkeypatch.setattr(im, "_gh", lambda *a: pytest.fail(f"ran gh {a}"))
    monkeypatch.setattr(im.subprocess, "run", lambda *a, **k: pytest.fail("ran a command"))


def test_list_counts_what_may_and_may_not_be_mirrored(cached, capsys):
    assert im.main(["list"]) == 0
    out = capsys.readouterr().out
    assert "may be mirrored: 2 files" in out and "may not be mirrored (always from the publisher): 1 files" in out
    assert f"{CURL}: 1 files" in out


def test_check_passes_when_every_mirrorable_file_is_there(cached, monkeypatch, capsys):
    fake_api(monkeypatch, {PIN[OPEN_A.url]: f"sha256:{PIN[OPEN_A.url]}", PIN[OPEN_B.url]: f"sha256:{PIN[OPEN_B.url]}"})
    assert im.main(["check"]) == 0
    assert "All 2 mirrorable" in capsys.readouterr().out


def test_check_names_a_missing_file_and_one_with_other_bytes(cached, monkeypatch, capsys):
    fake_api(monkeypatch, {PIN[OPEN_A.url]: "sha256:" + "0" * 64})
    assert im.main(["check"]) == 1
    err = capsys.readouterr().err
    assert "2 of 2" in err and OPEN_A.url in err and OPEN_B.url in err and CLOSED.url not in err


def test_check_reads_every_page_of_assets(cached, monkeypatch):
    filler = [{"name": f"{i:064x}", "digest": None} for i in range(100)]
    second = [{"name": p, "digest": f"sha256:{p}"} for p in (PIN[OPEN_A.url], PIN[OPEN_B.url])]
    asked = fake_api(monkeypatch, {}, pages={1: filler, 2: second})
    assert im.main(["check"]) == 0
    assert sum("/assets?" in u for u in asked) == 2


def test_check_without_the_release_fails_unless_allowed(cached, monkeypatch, capsys):
    fake_api(monkeypatch, None)
    assert im.main(["check"]) == 1
    assert "doesn't exist" in capsys.readouterr().err
    assert im.main(["check", "--allow-no-release"]) == 0
    assert "doesn't exist" in capsys.readouterr().out


def test_publish_dry_run_says_what_it_would_upload_and_uploads_nothing(cached, monkeypatch, capsys):
    fake_api(monkeypatch, None)
    no_gh(monkeypatch)
    assert im.main(["publish", "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "would be created" in out and "2 would be uploaded" in out
    assert PIN[OPEN_A.url] in out and PIN[OPEN_B.url] in out
    assert PIN[CLOSED.url] not in out  # never a file that may not be mirrored


def test_publish_dry_run_skips_assets_already_there_and_names_files_it_lacks(cached, monkeypatch, capsys):
    fake_api(monkeypatch, {PIN[OPEN_A.url]: f"sha256:{PIN[OPEN_A.url]}"})
    no_gh(monkeypatch)
    bf.pinned_path(OPEN_B, PIN[OPEN_B.url]).write_bytes(b"damaged")  # other bytes: not uploaded
    assert im.main(["publish", "--dry-run"]) == 1
    out = capsys.readouterr().out
    assert "would be created" not in out and "0 would be uploaded" in out
    assert "1 are not in this PC's cache" in out and OPEN_B.url in out


def test_publish_creates_the_release_and_never_replaces_an_asset(cached, monkeypatch):
    fake_api(monkeypatch, None)
    calls = []
    monkeypatch.setattr(im, "_gh", lambda *a: calls.append(a))
    monkeypatch.setattr(im.shutil, "which", lambda name: "gh")
    assert im.main(["publish"]) == 0
    create, upload = calls
    assert create[:2] == ("release", "create") and "--latest=false" in create
    assert upload[:2] == ("release", "upload") and "--clobber" not in upload
    names = sorted(a.replace("\\", "/").rsplit("/", 1)[-1] for a in upload[5:])
    assert names == sorted([PIN[OPEN_A.url], PIN[OPEN_B.url]])


def test_publish_never_replaces_an_asset_with_other_bytes_but_says_to_delete_it(cached, monkeypatch, capsys):
    bad = {PIN[OPEN_A.url]: "sha256:" + "0" * 64, PIN[OPEN_B.url]: f"sha256:{PIN[OPEN_B.url]}"}
    fake_api(monkeypatch, bad)
    no_gh(monkeypatch)
    assert im.main(["publish"]) == 1
    out = capsys.readouterr().out
    assert "gh release delete-asset inputs" in out and PIN[OPEN_A.url] in out
    assert im.good_assets(bad) == [PIN[OPEN_B.url]]


def test_check_only_warns_when_the_api_does_not_answer_in_ci(cached, monkeypatch, capsys):
    def down(url):
        raise urllib.error.URLError("no route")
    monkeypatch.setattr(im, "_get_json", down)
    assert im.main(["check"]) == 1
    assert im.main(["check", "--allow-no-release"]) == 0


def test_an_asset_without_a_digest_is_not_counted_as_mirrored(cached, monkeypatch):
    assert im.good_assets({PIN[OPEN_A.url]: None}) == []
    fake_api(monkeypatch, {PIN[OPEN_A.url]: None, PIN[OPEN_B.url]: f"sha256:{PIN[OPEN_B.url]}"})
    assert im.main(["check"]) == 1


def test_publish_with_nothing_to_upload_creates_no_release(cached, monkeypatch):
    fake_api(monkeypatch, None)
    monkeypatch.setattr(im, "local_copy", lambda e, verify=False: None)  # this PC has none of the files
    no_gh(monkeypatch)
    monkeypatch.setattr(im.shutil, "which", lambda name: "gh")
    assert im.main(["publish"]) == 1  # the files it lacks are named; no gh call, so no empty release


def test_every_file_that_may_be_mirrored_has_its_attribution():
    """The real sources: each gets the notice its licence asks for and a licence link, and the notes fit a release."""
    entries = list(im.mirrorable(im.pinned()).values())
    for e in entries:
        notice, link = im.attribution(e)
        assert notice and link.startswith("https://"), e["url"]
        if "CC BY" in e["license"]:
            assert "©" in notice and "Unmodified" in notice and "creativecommons.org/licenses/by" in link
        if "Open Government Licence" in e["license"]:
            assert notice.startswith("Contains public sector information licensed under the Open Government "
                                     "Licence v3.0.")
    notes = im.release_notes(entries)
    assert len(notes) < 125_000 and im.NOTICES_URL in notes  # GitHub's limit for a release's description


def test_release_notes_name_each_files_source_and_licence(cached):
    notes = im.release_notes(list(im.mirrorable(im.pinned()).values()))
    assert OPEN_A.url in notes and "public domain in the United States" in notes and CLOSED.url not in notes
    assert "© Bonterms, licensed under CC BY 4.0" in notes and "creativecommons.org/licenses/by/4.0" in notes
