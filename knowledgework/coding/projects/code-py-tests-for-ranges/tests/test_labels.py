# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
import pytest

from pagespec import page_label
from pagespec.labels import roman


@pytest.mark.parametrize("number, text", [(1, "i"), (4, "iv"), (9, "ix"), (14, "xiv"), (40, "xl"), (1994, "mcmxciv")])
def test_roman(number, text):
    assert roman(number) == text


def test_roman_has_limits():
    with pytest.raises(ValueError):
        roman(0)
    with pytest.raises(ValueError):
        roman(4000)


def test_front_matter_is_roman_and_the_rest_restarts_at_one():
    assert [page_label(p, front_matter=3) for p in range(1, 6)] == ["i", "ii", "iii", "1", "2"]


def test_no_front_matter():
    assert page_label(7) == "7"
