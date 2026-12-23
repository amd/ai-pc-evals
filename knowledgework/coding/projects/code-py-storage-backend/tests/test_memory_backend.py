# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
import pytest

from kvstore.backends.base import Backend
from kvstore.backends.memory import MemoryBackend


def test_set_get_delete():
    backend = MemoryBackend()
    assert isinstance(backend, Backend)
    backend.set("a", "1")
    backend.set("b", "2")
    backend.set("a", "3")
    assert backend.get("a") == "3"
    backend.delete("a")
    with pytest.raises(KeyError):
        backend.get("a")
    with pytest.raises(KeyError):
        backend.delete("a")


def test_keys_are_sorted():
    backend = MemoryBackend()
    for key in ("pear", "apple", "fig"):
        backend.set(key, "x")
    assert backend.keys() == ["apple", "fig", "pear"]
    backend.close()
