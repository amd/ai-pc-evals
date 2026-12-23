# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
from fractions import Fraction

import pytest

from quantkit import quantize_multiplier, saturate_int8


def test_saturate_int8():
    assert [saturate_int8(v) for v in (-1000, -129, -128, 5, 127, 128)] == [-128, -128, -128, 5, 127, 127]


def test_half_is_exact():
    assert quantize_multiplier(Fraction(1, 2)) == (2**30, 0)


def test_small_scales_use_the_shift():
    assert quantize_multiplier(Fraction(1, 8)) == (2**30, 2)
    assert quantize_multiplier(Fraction(3, 16)) == (3 * 2**29, 2)


def test_multiplier_is_normalised():
    for scale in (Fraction(1, 3), Fraction(7, 1000), Fraction(999, 1000), Fraction(1, 12345)):
        multiplier, shift = quantize_multiplier(scale)
        assert 2**30 <= multiplier < 2**31
        approx = Fraction(multiplier, 2**31) / 2**shift
        assert abs(approx - scale) <= scale / 2**30


def test_a_scale_just_below_one_does_not_overflow():
    assert quantize_multiplier(1 - Fraction(1, 2**40)) == (2**31 - 1, 0)


def test_out_of_range_scales_are_rejected():
    for scale in (Fraction(0), Fraction(1), Fraction(-1, 2), Fraction(1, 2**40)):
        with pytest.raises(ValueError):
            quantize_multiplier(scale)
