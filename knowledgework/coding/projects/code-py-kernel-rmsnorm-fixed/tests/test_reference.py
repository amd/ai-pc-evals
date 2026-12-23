# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
import math

import pytest

from fixednorm import ONE, ListSource, from_q12, rmsnorm_float, sat16, to_q12


def test_q12_round_trip():
    assert ONE == 4096
    assert to_q12(1.0) == 4096 and to_q12(-0.5) == -2048 and to_q12(7.99999) == 32767 and to_q12(-9) == -32768
    assert from_q12(6144) == 1.5
    assert sat16(32768) == 32767 and sat16(-32769) == -32768 and sat16(-5) == -5


def test_float_reference_on_a_constant_row():
    # every value equals the rms, so each output is the gain itself
    assert rmsnorm_float([300, 300, 300, 300], [4096, 2048, -4096, 0]) == [4096.0, 2048.0, -4096.0, 0.0]


def test_float_reference_scales_by_the_rms():
    out = rmsnorm_float([3, 4], [4096, 4096])
    rms = math.sqrt(12.5)
    assert out == pytest.approx([3 * 4096 / rms, 4 * 4096 / rms])


def test_float_reference_ignores_the_input_scale():
    small = rmsnorm_float([10, -20, 30], [4096, 4096, 4096])
    large = rmsnorm_float([1000, -2000, 3000], [4096, 4096, 4096])
    assert small == pytest.approx(large)


def test_float_reference_edge_cases():
    assert rmsnorm_float([0, 0], [4096, 4096]) == [0.0, 0.0]
    with pytest.raises(ValueError):
        rmsnorm_float([1, 2], [4096])
    with pytest.raises(ValueError):
        rmsnorm_float([], [])


def test_list_source():
    source = ListSource([[1, 2], [3, 4], [5, 6]])
    assert (source.width, source.height) == (2, 3) and source.read_row(2) == [5, 6]
    with pytest.raises(IndexError):
        source.read_row(3)
    with pytest.raises(ValueError):
        ListSource([[1, 2], [3]])
    assert ListSource([], width=4).width == 4
