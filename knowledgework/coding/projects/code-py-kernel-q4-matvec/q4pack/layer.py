# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""A projection layer: packed weights plus the output shift, run through the streaming kernel."""
from .format import packed_size
from .kernel import matvec_q4


class Layer:
    """One `rows x cols` projection. `packed` is kept as given (bytes, or any weight stream)."""

    def __init__(self, packed, rows, cols, shift):
        if len(packed) != packed_size(rows, cols):
            raise ValueError("the packed weights do not match the shape")
        self.packed, self.rows, self.cols, self.shift = packed, rows, cols, shift

    def __call__(self, x):
        return matvec_q4(self.packed, self.rows, self.cols, x, self.shift)
