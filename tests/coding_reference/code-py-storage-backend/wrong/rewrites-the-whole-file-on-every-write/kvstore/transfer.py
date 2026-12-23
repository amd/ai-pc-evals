# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""Move the contents of a store to a file and back."""
import json

from kvstore.errors import TransferError

FORMAT = 1


def export_store(backend, path):
    """Write every key and value of *backend* to the export file at *path*; the number of keys written."""
    items = {key: backend.get(key) for key in backend.keys()}
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump({"format": FORMAT, "items": items}, handle, indent=1, sort_keys=True, ensure_ascii=False)
        handle.write("\n")
    return len(items)


def import_store(backend, path):
    """Store every key and value of the export file at *path* in *backend*; the number of keys read.

    Keys the backend already has are overwritten, its other keys stay. Raises TransferError for a file that is
    not an export, before anything is stored.
    """
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except OSError as exc:
        raise TransferError(f"cannot read {path}: {exc}") from exc
    except ValueError as exc:
        raise TransferError(f"{path} is not JSON: {exc}") from exc
    items = data.get("items") if isinstance(data, dict) else None
    if not isinstance(items, dict) or data.get("format") != FORMAT:
        raise TransferError(f"{path} is not an export of this store (format {FORMAT})")
    if not all(isinstance(value, str) for value in items.values()):
        raise TransferError(f"{path}: every value must be text")
    for key, value in items.items():
        backend.set(key, value)
    return len(items)
