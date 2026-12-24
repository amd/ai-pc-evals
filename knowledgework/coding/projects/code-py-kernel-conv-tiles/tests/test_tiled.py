# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
import random

import pytest

from tilekern import conv3x3_ref, conv3x3_tiled, plan_tiles, sat8

SHARPEN = [0, -1, 0, -1, 5, -1, 0, -1, 0]
BOX = [1, 1, 1, 1, 1, 1, 1, 1, 1]


def image_of(width, height, seed):
    rng = random.Random(seed)
    return [rng.randint(-128, 127) for _ in range(width * height)]


def test_sat8():
    assert [sat8(v) for v in (-300, -128, 0, 127, 128)] == [-128, -128, 0, 127, 127]


def test_reference_on_a_single_pixel():
    assert conv3x3_ref([10], 1, 1, SHARPEN, 0) == [50]
    assert conv3x3_ref([100], 1, 1, SHARPEN, 0) == [127]
    assert conv3x3_ref([-7], 1, 1, BOX, 1) == [-4]


def test_plan_widths():
    assert [t.width for t in plan_tiles(8, 4)] == [2, 2, 2, 2]
    assert [t.width for t in plan_tiles(10, 4)] == [3, 3, 2, 2]
    assert [t.index for t in plan_tiles(10, 4)] == [0, 1, 2, 3]
    assert [t.width for t in plan_tiles(3, 5)] == [1, 1, 1]


def test_plan_rejects_nonsense():
    with pytest.raises(ValueError):
        plan_tiles(0, 2)
    with pytest.raises(ValueError):
        plan_tiles(8, 0)


@pytest.mark.parametrize("width,height,tiles", [(8, 4, 1), (8, 4, 2), (8, 4, 4), (12, 3, 3), (12, 5, 4)])
def test_tiled_matches_reference_when_tiles_are_equal(width, height, tiles):
    image = image_of(width, height, seed=width * 100 + tiles)
    for kernel, shift in ((SHARPEN, 0), (BOX, 3)):
        assert conv3x3_tiled(image, width, height, kernel, shift, tiles) == conv3x3_ref(image, width, height, kernel, shift)


def test_bad_image_size_is_rejected():
    with pytest.raises(ValueError):
        conv3x3_tiled([0] * 7, 4, 2, BOX, 0, 2)
