# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
import random

import pytest

from pagespec.ranges import RangeError, format_ranges, parse_ranges


@pytest.mark.parametrize("spec, pages", [
    ("7", [7]),
    ("2-4", [2, 3, 4]),
    ("8-", [8, 9, 10]),
    ("-3", [1, 2, 3]),
    ("4-4", [4]),
    ("1", [1]),
    ("10", [10]),
    ("1-10", list(range(1, 11))),
    ("10-", [10]),
    ("-1", [1]),
    ("-10", list(range(1, 11))),
    ("1-", list(range(1, 11))),
])
def test_one_part(spec, pages):
    assert parse_ranges(spec, 10) == pages


def test_open_ranges_follow_the_document_length():
    assert parse_ranges("3-", 5) == [3, 4, 5]
    assert parse_ranges("3-", 3) == [3]
    assert parse_ranges("-2", 2) == [1, 2]
    assert parse_ranges("1", 1) == [1]


def test_several_parts():
    assert parse_ranges("1-3,7,10-", 12) == [1, 2, 3, 7, 10, 11, 12]


def test_result_is_ascending_whatever_the_order_typed():
    assert parse_ranges("7,1-3", 10) == [1, 2, 3, 7]
    assert parse_ranges("9,8,2,1", 10) == [1, 2, 8, 9]
    assert parse_ranges("8-,-2", 10) == [1, 2, 8, 9, 10]


def test_overlapping_parts_give_each_page_once():
    assert parse_ranges("7,1-3,2-4", 10) == [1, 2, 3, 4, 7]
    assert parse_ranges("3,3,3", 10) == [3]
    assert parse_ranges("1-5,2-", 6) == [1, 2, 3, 4, 5, 6]


def test_spaces_are_ignored():
    assert parse_ranges(" 1 - 3 , 7 ", 10) == [1, 2, 3, 7]
    assert parse_ranges("2 -4", 10) == [2, 3, 4]
    assert parse_ranges("2- 4", 10) == [2, 3, 4]
    assert parse_ranges(" 8 - ", 10) == [8, 9, 10]
    assert parse_ranges(" - 3", 10) == [1, 2, 3]
    assert parse_ranges("\t5\t", 10) == [5]


@pytest.mark.parametrize("spec", ["", "   ", "1,,3", "1,", ",1", ","])
def test_empty_selection_or_part(spec):
    with pytest.raises(RangeError):
        parse_ranges(spec, 10)


@pytest.mark.parametrize("spec", ["abc", "1 2", "1-2-3", "-", " - ", "1.5", "1;2", "2--4", "x-3", "+3", "3,-"])
def test_malformed_part(spec):
    with pytest.raises(RangeError):
        parse_ranges(spec, 10)


@pytest.mark.parametrize("spec", ["0", "0-2", "-0", "11", "9-11", "1,11", "12-", "0-", "5,0"])
def test_page_out_of_bounds(spec):
    with pytest.raises(RangeError):
        parse_ranges(spec, 10)


@pytest.mark.parametrize("spec", ["5-3", "10-1", "2,5-3"])
def test_backwards_range(spec):
    with pytest.raises(RangeError):
        parse_ranges(spec, 10)


def test_range_error_is_a_value_error():
    assert issubclass(RangeError, ValueError)


@pytest.mark.parametrize("last_page", [0, -1])
def test_document_needs_a_page(last_page):
    with pytest.raises(ValueError):
        parse_ranges("1", last_page)


@pytest.mark.parametrize("pages, spec", [
    ([], ""),
    ([4], "4"),
    ([1, 2], "1-2"),
    ([1, 2, 3], "1-3"),
    ([1, 3], "1,3"),
    ([5, 1, 2, 3, 9, 3], "1-3,5,9"),
    ([3, 1, 2], "1-3"),
    ([9, 7, 8, 1, 4, 5], "1,4-5,7-9"),
    ([2, 2, 2], "2"),
    ([10, 11, 13, 14], "10-11,13-14"),
])
def test_format(pages, spec):
    assert format_ranges(pages) == spec


def test_format_takes_any_iterable():
    assert format_ranges(iter((6, 4, 5))) == "4-6"
    assert format_ranges({1, 3, 2, 8}) == "1-3,8"


@pytest.mark.parametrize("pages", [[0], [3, 0, 4], [-2, 1]])
def test_format_rejects_pages_below_one(pages):
    with pytest.raises(RangeError):
        format_ranges(pages)


def test_format_then_parse_gives_the_pages_back():
    rng = random.Random(7)
    for _ in range(200):
        last_page = rng.randint(1, 30)
        pages = [rng.randint(1, last_page) for _ in range(rng.randint(1, 20))]
        spec = format_ranges(pages)
        assert parse_ranges(spec, last_page) == sorted(set(pages)), spec
        assert format_ranges(parse_ranges(spec, last_page)) == spec


def test_random_selections_match_a_page_by_page_reading():
    rng = random.Random(11)
    for _ in range(300):
        last_page = rng.randint(1, 15)
        want, parts = set(), []
        for _ in range(rng.randint(1, 5)):
            low, high = sorted((rng.randint(1, last_page), rng.randint(1, last_page)))
            form = rng.choice(["page", "range", "open-end", "open-start"])
            if form == "page":
                parts.append(str(low))
                want.add(low)
            elif form == "range":
                parts.append(f"{low}-{high}")
                want.update(range(low, high + 1))
            elif form == "open-end":
                parts.append(f"{low}-")
                want.update(range(low, last_page + 1))
            else:
                parts.append(f"-{high}")
                want.update(range(1, high + 1))
        spec = rng.choice([",", ", ", " ,"]).join(parts)
        assert parse_ranges(spec, last_page) == sorted(want), spec
