# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""Row sources: where the kernel gets its lines from."""


class ListSource:
    """A tensor held as a list of rows (each a list of ints of the same length)."""

    def __init__(self, rows, width=None):
        self._rows = [list(row) for row in rows]
        self.height = len(self._rows)
        self.width = width if width is not None else (len(self._rows[0]) if self._rows else 0)
        for row in self._rows:
            if len(row) != self.width:
                raise ValueError("every row must be `width` long")

    def read_row(self, y):
        if not 0 <= y < self.height:
            raise IndexError(f"no row {y}")
        return self._rows[y]
