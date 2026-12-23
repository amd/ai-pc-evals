# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""A backend that keeps its data in a file: an append-only log of JSON lines, compacted now and then."""
import json
import os

from kvstore.backends.base import Backend
from kvstore.errors import StoreCorruptError


class JsonlBackend(Backend):
    """Every write appends one line to the log at *path*; opening replays the log.

    When more than *compact_after* lines of the log are stale (the store would be the same without them), the
    log is rewritten with one line per key.
    """

    def __init__(self, path, compact_after=100):
        self._path = os.fspath(path)
        self._compact_after = compact_after
        self._data = {}
        self._lines = 0
        self._replay()

    def _replay(self):
        try:
            handle = open(self._path, encoding="utf-8", newline="")
        except FileNotFoundError:
            return
        with handle:
            for number, line in enumerate(handle, start=1):
                self._apply(line, number)
                self._lines += 1

    def _apply(self, line, number):
        try:
            entry = json.loads(line)
        except ValueError:
            entry = None
        if isinstance(entry, dict) and isinstance(entry.get("key"), str):
            if entry.get("op") == "set" and isinstance(entry.get("value"), str):
                self._data[entry["key"]] = entry["value"]
                return
            if entry.get("op") == "delete":
                self._data.pop(entry["key"], None)
                return
        raise StoreCorruptError(f"{self._path}, line {number}: not a set or delete entry")

    def _append(self, entry):
        with open(self._path, "a", encoding="utf-8", newline="") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
        self._lines += 1
        if self._lines - len(self._data) > self._compact_after:
            self.compact()

    def get(self, key):
        return self._data[key]

    def set(self, key, value):
        self._data[key] = value
        self._append({"op": "set", "key": key, "value": value})

    def delete(self, key):
        del self._data[key]
        self._append({"op": "delete", "key": key})

    def keys(self):
        return sorted(self._data)

    def compact(self):
        """Rewrite the log as one ``set`` line per key, in ascending order of the keys."""
        scratch = self._path + ".compacting"
        with open(scratch, "w", encoding="utf-8", newline="") as handle:
            for key in sorted(self._data):
                handle.write(json.dumps({"op": "set", "key": key, "value": self._data[key]}, ensure_ascii=False) + "\n")
        os.replace(scratch, self._path)
        self._lines = len(self._data)
