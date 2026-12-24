# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""Layers built from the integer kernels."""
from .requant import requantize_line
from .sat import in_int32


def dense_int8(inputs, weights, bias, input_zero_point, multiplier, shift, output_zero_point):
    """A fully connected int8 layer.

    `inputs` is a list of int8 values, `weights` one list of int8 values per output (each
    as long as `inputs`), `bias` one 32-bit value per output. Output `j` is the
    requantized sum `bias[j] + sum((inputs[i] - input_zero_point) * weights[j][i])`.
    """
    if len(weights) != len(bias):
        raise ValueError("one bias per output")
    accs = []
    for row, b in zip(weights, bias):
        if len(row) != len(inputs):
            raise ValueError("each weight row must be as long as the inputs")
        acc = b
        for x, w in zip(inputs, row):
            acc += (x - input_zero_point) * w
        if not in_int32(acc):
            raise OverflowError("accumulator does not fit 32 bits")
        accs.append(acc)
    return requantize_line(accs, multiplier, shift, output_zero_point)
