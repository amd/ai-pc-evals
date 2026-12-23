# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
import io
import json

import pytest

from kvstore.cli import main


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    status = main(list(argv), out=out, err=err)
    return status, out.getvalue(), err.getvalue()


def test_set_works_and_prints_nothing():
    assert run("set", "a", "1") == (0, "", "")
    assert run("--backend", "memory", "set", "a", "1") == (0, "", "")


def test_missing_key():
    assert run("get", "a") == (1, "", "no such key: a\n")
    assert run("delete", "a") == (1, "", "no such key: a\n")


def test_list_of_an_empty_store():
    assert run("list") == (0, "", "")


def test_backends_lists_memory():
    status, out, _ = run("backends")
    assert status == 0
    assert "memory" in out.splitlines()


def test_import_into_memory(tmp_path):
    path = tmp_path / "dump.json"
    path.write_text(json.dumps({"format": 1, "items": {"a": "1", "b": "2"}}), encoding="utf-8")
    assert run("import", str(path)) == (0, "imported 2 keys\n", "")


def test_export_of_an_empty_store(tmp_path):
    path = tmp_path / "dump.json"
    assert run("export", str(path)) == (0, "exported 0 keys\n", "")
    assert json.loads(path.read_text(encoding="utf-8")) == {"format": 1, "items": {}}


def test_import_of_something_else(tmp_path):
    path = tmp_path / "dump.json"
    path.write_text("hello", encoding="utf-8")
    status, out, err = run("import", str(path))
    assert (status, out) == (1, "")
    assert err.startswith("error: ")


def test_nonsense_exits_with_2():
    with pytest.raises(SystemExit) as stop:
        main(["--backend", "punch-cards", "list"])
    assert stop.value.code == 2
    with pytest.raises(SystemExit) as stop:
        main([])
    assert stop.value.code == 2
