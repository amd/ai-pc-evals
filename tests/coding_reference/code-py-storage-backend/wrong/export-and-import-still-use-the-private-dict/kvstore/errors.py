# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""The errors of the store. A missing key is a plain KeyError."""


class KVError(Exception):
    """Base of the store's own errors."""


class UnknownBackendError(KVError):
    """No backend is registered under the name asked for."""


class TransferError(KVError):
    """An export file that cannot be read or is not an export."""


class StoreCorruptError(KVError):
    """A store's file holds something the store did not write."""
