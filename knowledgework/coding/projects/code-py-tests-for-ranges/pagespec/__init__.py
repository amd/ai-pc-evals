# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""Helpers for choosing and naming the pages of a document."""
from pagespec.labels import page_label
from pagespec.ranges import RangeError, format_ranges, parse_ranges

__all__ = ["RangeError", "format_ranges", "page_label", "parse_ranges"]
