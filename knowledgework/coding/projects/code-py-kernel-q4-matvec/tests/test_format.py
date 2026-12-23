# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
import pytest

from q4pack import blocks_per_row, pack, packed_size, round_shift, sat16, sat32, unpack_all


def test_sizes():
    assert [blocks_per_row(c) for c in (1, 15, 16, 17, 32, 33)] == [1, 1, 1, 2, 2, 3]
    assert packed_size(3, 16) == 30 and packed_size(2, 20) == 40 and packed_size(0, 5) == 0


def test_one_block_byte_for_byte():
    codes = [[1, -1, 7, -8, 0, 2, 3, -2, 4, 5, 6, -3, -4, -5, -6, -7]]
    packed = pack(codes, [[3]], [[-2]])
    assert packed == bytes([3, 0xFE, 0xF1, 0x87, 0x20, 0xE3, 0x54, 0xD6, 0xBC, 0x9A])


def test_unpack_gives_scale_times_code_plus_offset():
    codes = [[1, -1, 7, -8, 0, 2, 3, -2, 4, 5, 6, -3, -4, -5, -6, -7]]
    assert unpack_all(pack(codes, [[3]], [[-2]]), 1, 16) == [[3 * c - 2 for c in codes[0]]]


def test_a_short_row_is_padded_to_a_whole_block():
    packed = pack([[5, -6, 7], [1, 2, 3]], [[2], [10]], [[1], [0]])
    assert len(packed) == 20
    assert packed[:4] == bytes([2, 1, 0xA5, 0x07]) and packed[4:10] == bytes(6)
    assert unpack_all(packed, 2, 3) == [[11, -11, 15], [10, 20, 30]]


def test_pack_refuses_what_does_not_fit():
    with pytest.raises(ValueError):
        pack([[8]], [[1]], [[0]])
    with pytest.raises(ValueError):
        pack([[0]], [[256]], [[0]])
    with pytest.raises(ValueError):
        pack([[0]], [[1]], [[-129]])


def test_fixed_point_helpers():
    assert [round_shift(v, 1) for v in (5, 4, -5, -4, -1)] == [3, 2, -2, -2, 0]
    assert round_shift(-7, 0) == -7 and round_shift(100, 3) == 13
    assert sat16(40000) == 32767 and sat16(-40000) == -32768 and sat16(12) == 12
    assert sat32(1 << 31) == (1 << 31) - 1 and sat32(-(1 << 31) - 5) == -(1 << 31)
