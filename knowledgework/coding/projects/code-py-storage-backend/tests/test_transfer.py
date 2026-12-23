# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
import json

import pytest

from kvstore.backends.memory import MemoryBackend
from kvstore.errors import TransferError
from kvstore.transfer import export_store, import_store


def test_export_then_import(tmp_path):
    source = MemoryBackend()
    source.set("b", "2")
    source.set("a", "1")
    path = tmp_path / "dump.json"
    assert export_store(source, path) == 2
    assert json.loads(path.read_text(encoding="utf-8")) == {"format": 1, "items": {"a": "1", "b": "2"}}
    target = MemoryBackend()
    target.set("b", "old")
    target.set("c", "3")
    assert import_store(target, path) == 2
    assert {key: target.get(key) for key in target.keys()} == {"a": "1", "b": "2", "c": "3"}


@pytest.mark.parametrize("text", ["not json", "[1, 2]", '{"format": 2, "items": {}}', '{"format": 1}',
                                  '{"format": 1, "items": {"a": 1}}'])
def test_import_rejects_other_files(tmp_path, text):
    path = tmp_path / "dump.json"
    path.write_text(text, encoding="utf-8")
    target = MemoryBackend()
    with pytest.raises(TransferError):
        import_store(target, path)
    assert target.keys() == []


def test_import_of_a_missing_file(tmp_path):
    with pytest.raises(TransferError):
        import_store(MemoryBackend(), tmp_path / "nowhere.json")
