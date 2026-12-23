# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
import pytest

from linefilt import ListOps, ListSource, vbox


def test_one_tap_copies_the_image():
    rows = [[1, 2, 3], [4, 5, 6]]
    assert list(vbox(ListSource(rows), 1)) == rows


def test_three_taps_with_replicated_borders():
    rows = [[0, 30], [3, 60], [9, 90], [30, 0]]
    assert list(vbox(ListSource(rows), 3)) == [[1, 40], [4, 60], [14, 50], [23, 30]]


def test_five_taps_on_a_ramp():
    rows = [[10 * y] for y in range(6)]
    assert list(vbox(ListSource(rows), 5)) == [[6], [12], [20], [30], [38], [44]]


def test_image_shorter_than_the_window():
    rows = [[10, 0], [20, 7]]
    assert list(vbox(ListSource(rows), 5)) == [[14, 3], [16, 4]]


def test_rounding_is_to_nearest():
    rows = [[1], [1], [2]]
    assert list(vbox(ListSource(rows), 3)) == [[1], [1], [2]]


def test_empty_image():
    assert list(vbox(ListSource([], width=4), 5)) == []


def test_even_or_non_positive_taps_are_rejected():
    for taps in (0, 2, 4, -3):
        with pytest.raises(ValueError):
            list(vbox(ListSource([[1]]), taps))


def test_explicit_ops():
    rows = [[5, 5], [5, 5]]
    assert list(vbox(ListSource(rows), 3, ListOps())) == rows
