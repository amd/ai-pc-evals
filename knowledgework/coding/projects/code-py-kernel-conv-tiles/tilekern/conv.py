# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""The int8 3x3 convolution kernel: the untiled reference and the part one compute tile runs."""


def sat8(value):
    """Saturate an integer to the int8 range."""
    if value < -128:
        return -128
    if value > 127:
        return 127
    return value


def check_args(image, width, height, kernel, shift):
    if width < 1 or height < 1:
        raise ValueError("width and height must be at least 1")
    if len(image) != width * height:
        raise ValueError("image must hold width * height values")
    if len(kernel) != 9:
        raise ValueError("kernel must hold 9 values")
    if shift < 0:
        raise ValueError("shift must not be negative")


def conv3x3_valid(buf, buf_width, height, kernel, shift):
    """Convolve a buffer `buf_width` columns wide into `buf_width - 2` output columns.

    Horizontally only the columns with both neighbours inside the buffer are produced.
    Vertically rows outside the buffer count as 0.
    """
    out_width = buf_width - 2
    out = [0] * (out_width * height)
    for y in range(height):
        for x in range(out_width):
            acc = 0
            for ky in range(3):
                sy = y + ky - 1
                if sy < 0 or sy >= height:
                    continue
                at = sy * buf_width + x
                k = ky * 3
                acc += buf[at] * kernel[k] + buf[at + 1] * kernel[k + 1] + buf[at + 2] * kernel[k + 2]
            out[y * out_width + x] = sat8(acc >> shift)
    return out


def conv3x3_ref(image, width, height, kernel, shift):
    """The untiled reference: same-size output, zeros outside the image."""
    check_args(image, width, height, kernel, shift)
    padded = []
    for y in range(height):
        padded.append(0)
        padded.extend(image[y * width:(y + 1) * width])
        padded.append(0)
    return conv3x3_valid(padded, width + 2, height, kernel, shift)
