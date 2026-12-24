# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""A bit-exact model of the accelerator's RMSNorm stage."""
from .pipeline import normalize
from .qformat import FRACTION_BITS, INT16_MAX, INT16_MIN, ONE, from_q12, sat16, to_q12
from .reference import rmsnorm_float
from .rmsnorm import inv_sqrt_q15, rmsnorm_row, rmsnorm_rows
from .source import ListSource

__all__ = ["FRACTION_BITS", "INT16_MAX", "INT16_MIN", "ListSource", "ONE", "from_q12", "inv_sqrt_q15", "normalize",
           "rmsnorm_float", "rmsnorm_row", "rmsnorm_rows", "sat16", "to_q12"]
