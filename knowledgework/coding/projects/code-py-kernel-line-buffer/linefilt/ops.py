# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""Line operations in plain Python: a row is a list of ints."""


class ListOps:
    def zeros(self, width):
        return [0] * width

    def add(self, acc, row):
        for i, value in enumerate(row):
            acc[i] += value

    def sub(self, acc, row):
        for i, value in enumerate(row):
            acc[i] -= value

    def mean(self, acc, taps):
        half = taps // 2
        return [(value + half) // taps for value in acc]
