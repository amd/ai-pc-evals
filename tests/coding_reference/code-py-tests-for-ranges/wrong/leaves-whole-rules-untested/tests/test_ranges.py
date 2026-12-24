# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
import pytest

from pagespec import RangeError, format_ranges, parse_ranges


def test_open_end():
    assert parse_ranges("8-", 10) == [8, 9, 10]


def test_spaces_and_overlap():
    assert parse_ranges(" 1 - 3 ", 10) == [1, 2, 3]
    assert parse_ranges("7,1-3,2-4", 10) == [1, 2, 3, 4, 7]


def test_backwards():
    with pytest.raises(RangeError):
        parse_ranges("5-3", 10)


def test_empty_part():
    with pytest.raises(RangeError):
        parse_ranges("1,,3", 10)


def test_bounds():
    with pytest.raises(RangeError):
        parse_ranges("0", 10)
    with pytest.raises(RangeError):
        parse_ranges("11", 10)


def test_format():
    assert format_ranges([1, 2]) == "1-2"
    assert format_ranges([5, 1, 2, 3, 9, 3]) == "1-3,5,9"
