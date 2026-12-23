# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""A small key-value store with replaceable storage backends."""
from kvstore import backends  # noqa: F401 - importing it registers the built-in backends
from kvstore.errors import KVError, StoreCorruptError, TransferError, UnknownBackendError
from kvstore.registry import available, create, register

__all__ = ["KVError", "StoreCorruptError", "TransferError", "UnknownBackendError", "available", "create", "register"]
