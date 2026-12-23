# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
import pytest

from pagespec.ranges import RangeError, format_ranges, parse_ranges


def test_single_page():
    assert parse_ranges("7", 10) == [7]


def test_range():
    assert parse_ranges("2-4", 10) == [2, 3, 4]


def test_open_end():
    assert parse_ranges("8-", 10) == [8, 9, 10]


def test_open_start():
    assert parse_ranges("-3", 10) == [1, 2, 3]


def test_several_parts():
    assert parse_ranges("1-3,7", 10) == [1, 2, 3, 7]


def test_garbage_is_an_error():
    with pytest.raises(RangeError):
        parse_ranges("abc", 10)


def test_format():
    assert format_ranges([1, 2, 3, 5]) == "1-3,5"
