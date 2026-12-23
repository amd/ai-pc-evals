# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""The storage backends that ship with the store. Importing this package registers them."""
from kvstore.backends.base import Backend
from kvstore.backends.jsonl import JsonlBackend
from kvstore.backends.memory import MemoryBackend
from kvstore.registry import register

register("memory", MemoryBackend)
register("jsonl", JsonlBackend)

__all__ = ["Backend", "JsonlBackend", "MemoryBackend"]
