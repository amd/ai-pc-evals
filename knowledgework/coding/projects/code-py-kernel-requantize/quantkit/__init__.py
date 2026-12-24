# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""Integer-only building blocks for an int8 quantized pipeline."""
from .layers import dense_int8
from .params import quantize_multiplier
from .requant import requantize, requantize_line
from .sat import INT8_MAX, INT8_MIN, INT32_MAX, INT32_MIN, saturate_int8

__all__ = ["INT32_MAX", "INT32_MIN", "INT8_MAX", "INT8_MIN", "dense_int8", "quantize_multiplier", "requantize",
           "requantize_line", "saturate_int8"]
