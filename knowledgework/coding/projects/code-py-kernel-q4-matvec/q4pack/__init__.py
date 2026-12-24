# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""A bit-exact model of the accelerator's 4-bit weight format and its matrix-vector kernel."""
from .fixed import INT16_MAX, INT16_MIN, INT32_MAX, INT32_MIN, round_shift, sat16, sat32
from .format import BLOCK, BLOCK_BYTES, HEADER_BYTES, PAYLOAD_BYTES, blocks_per_row, pack, packed_size, unpack_all
from .kernel import matvec_q4
from .layer import Layer
from .reference import matvec_ref

__all__ = ["BLOCK", "BLOCK_BYTES", "HEADER_BYTES", "INT16_MAX", "INT16_MIN", "INT32_MAX", "INT32_MIN", "Layer",
           "PAYLOAD_BYTES", "blocks_per_row", "matvec_q4", "matvec_ref", "pack", "packed_size", "round_shift",
           "sat16", "sat32", "unpack_all"]
