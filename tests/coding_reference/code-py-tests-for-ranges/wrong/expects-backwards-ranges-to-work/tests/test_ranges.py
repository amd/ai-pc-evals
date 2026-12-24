# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
import pytest

from pagespec.ranges import RangeError, format_ranges, parse_ranges


@pytest.mark.parametrize("spec, pages", [
    ("7", [7]), ("2-4", [2, 3, 4]), ("8-", [8, 9, 10]), ("-3", [1, 2, 3]), ("4-4", [4]), ("10", [10]),
    (" 1 - 3 , 7 ", [1, 2, 3, 7]), ("7,1-3,2-4", [1, 2, 3, 4, 7]),
])
def test_selections(spec, pages):
    assert parse_ranges(spec, 10) == pages


def test_backwards_range_is_read_the_other_way_round():
    assert parse_ranges("5-3", 10) == [3, 4, 5]


@pytest.mark.parametrize("spec", ["", "1,,3", "1,", "abc", "1 2", "1-2-3", "-", "1.5", "0", "0-2", "11", "9-11"])
def test_errors(spec):
    with pytest.raises(RangeError):
        parse_ranges(spec, 10)


def test_last_page_must_be_positive():
    with pytest.raises(ValueError):
        parse_ranges("1", 0)


@pytest.mark.parametrize("pages, spec", [([], ""), ([4], "4"), ([1, 2], "1-2"), ([5, 1, 2, 3, 9, 3], "1-3,5,9")])
def test_format(pages, spec):
    assert format_ranges(pages) == spec


def test_format_rejects_page_zero():
    with pytest.raises(RangeError):
        format_ranges([0])


def test_open_start_single():
    assert parse_ranges("-1", 10) == [1]
