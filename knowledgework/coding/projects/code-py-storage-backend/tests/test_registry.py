# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
import pytest

import kvstore
from kvstore import registry
from kvstore.backends.memory import MemoryBackend


def test_memory_is_registered():
    assert "memory" in registry.available()
    assert isinstance(registry.create("memory"), MemoryBackend)
    assert kvstore.create is registry.create


def test_available_is_sorted():
    assert registry.available() == sorted(registry.available())


def test_unknown_backend():
    with pytest.raises(kvstore.UnknownBackendError):
        registry.create("punch-cards")


def test_a_name_is_registered_once():
    with pytest.raises(ValueError):
        registry.register("memory", MemoryBackend)
