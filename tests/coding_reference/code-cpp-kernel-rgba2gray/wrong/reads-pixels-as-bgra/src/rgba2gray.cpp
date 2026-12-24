// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

#include "gray.h"

#include <cstddef>

namespace graykern {

namespace {

const std::uint32_t kRed = 77;
const std::uint32_t kGreen = 150;
const std::uint32_t kBlue = 29;
const std::uint32_t kHalf = 128;

bool frame_is_valid(std::int32_t in_stride, std::int32_t out_stride, std::int32_t width, std::int32_t height,
                    std::int32_t bands) {
    if (width < 0 || height < 0 || bands < 1) {
        return false;
    }
    return static_cast<std::int64_t>(in_stride) >= 4 * static_cast<std::int64_t>(width) && out_stride >= width;
}

void convert_rows(const std::uint8_t* in, std::int32_t in_stride, std::uint8_t* out, std::int32_t out_stride,
                  std::int32_t width, const Band& band) {
    for (std::int32_t y = band.first_row; y < band.first_row + band.rows; ++y) {
        const std::ptrdiff_t row = static_cast<std::ptrdiff_t>(y);
        rgba2gray_line(in + row * in_stride, out + row * out_stride, width);
    }
}

}  // namespace

void rgba2gray_line(const std::uint8_t* in, std::uint8_t* out, std::int32_t width) {
    for (std::int32_t x = 0; x < width; ++x) {
        const std::uint8_t* px = in + 4 * static_cast<std::ptrdiff_t>(x);
        const std::uint32_t sum = kBlue * px[0] + kGreen * px[1] + kRed * px[2] + kHalf;
        out[x] = static_cast<std::uint8_t>(sum >> 8);
    }
}

Band band_of(std::int32_t height, std::int32_t bands, std::int32_t index) {
    if (height < 0 || bands < 1 || index < 0 || index >= bands) {
        return Band{0, 0};
    }
    const std::int32_t base = height / bands;
    const std::int32_t extra = height % bands;
    const std::int32_t first = index * base + (index < extra ? index : extra);
    return Band{first, base + (index < extra ? 1 : 0)};
}

bool rgba2gray_band(const std::uint8_t* in, std::int32_t in_stride, std::uint8_t* out, std::int32_t out_stride,
                    std::int32_t width, std::int32_t height, std::int32_t bands, std::int32_t index) {
    if (!frame_is_valid(in_stride, out_stride, width, height, bands) || index < 0 || index >= bands) {
        return false;
    }
    convert_rows(in, in_stride, out, out_stride, width, band_of(height, bands, index));
    return true;
}

bool rgba2gray_frame(const std::uint8_t* in, std::int32_t in_stride, std::uint8_t* out, std::int32_t out_stride,
                     std::int32_t width, std::int32_t height, std::int32_t bands) {
    if (!frame_is_valid(in_stride, out_stride, width, height, bands)) {
        return false;
    }
    for (std::int32_t index = 0; index < bands; ++index) {
        convert_rows(in, in_stride, out, out_stride, width, band_of(height, bands, index));
    }
    return true;
}

}  // namespace graykern
