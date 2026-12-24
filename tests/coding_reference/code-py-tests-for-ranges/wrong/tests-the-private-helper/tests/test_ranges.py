# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
import pytest

from pagespec import ranges
from pagespec.ranges import RangeError, format_ranges, parse_ranges


def test_bounds_of_each_form():
    assert ranges._bounds("7", 10) == (7, 7)
    assert ranges._bounds("2-4", 10) == (2, 4)
    assert ranges._bounds("8-", 10) == (8, 10)
    assert ranges._bounds("-3", 10) == (1, 3)
    assert ranges._bounds(" 1 - 3 ", 10) == (1, 3)


@pytest.mark.parametrize("part", ["", "abc", "1 2", "1-2-3", "-", "1.5", "0", "0-2", "11", "9-11", "5-3"])
def test_bounds_rejects(part):
    with pytest.raises(RangeError):
        ranges._bounds(part, 10)


def test_last_page_is_allowed():
    assert ranges._bounds("10", 10) == (10, 10)


def test_parse_sorts_and_removes_repeats():
    assert parse_ranges("7,1-3,2-4", 10) == [1, 2, 3, 4, 7]


def test_empty_parts():
    for spec in ["", "1,,3", "1,"]:
        with pytest.raises(RangeError):
            parse_ranges(spec, 10)


def test_last_page_must_be_positive():
    with pytest.raises(ValueError):
        parse_ranges("1", 0)


def test_run_helper():
    assert ranges._run(1, 1) == "1"
    assert ranges._run(1, 2) == "1-2"


def test_format():
    assert format_ranges([5, 1, 2, 3, 9, 3]) == "1-3,5,9"
    assert format_ranges([1, 2]) == "1-2"
    assert format_ranges([]) == ""
    with pytest.raises(RangeError):
        format_ranges([0])
