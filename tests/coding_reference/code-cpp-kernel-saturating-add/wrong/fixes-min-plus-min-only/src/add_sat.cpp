// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

#include "kernels.h"

#include <limits>

namespace linekern {

namespace {

// Add in 16 bits with wrap-around, then repair the result when the signs show an overflow.
inline std::int16_t add_one(std::int16_t x, std::int16_t y) {
    const std::uint16_t wrapped = static_cast<std::uint16_t>(static_cast<std::uint16_t>(x) + static_cast<std::uint16_t>(y));
    const std::int16_t sum = static_cast<std::int16_t>(wrapped);
    if (x > 0 && y > 0 && sum < 0) {
        return std::numeric_limits<std::int16_t>::max();
    }
    if (x < 0 && y < 0 && sum >= 0) {
        return std::numeric_limits<std::int16_t>::min();
    }
    return sum;
}

}  // namespace

void add_sat_i16(const std::int16_t* a, const std::int16_t* b, std::int16_t* out, std::size_t n) {
    std::size_t i = 0;
    // Four elements per iteration.
    for (; i + 4 <= n; i += 4) {
        out[i] = add_one(a[i], b[i]);
        out[i + 1] = add_one(a[i + 1], b[i + 1]);
        out[i + 2] = add_one(a[i + 2], b[i + 2]);
        out[i + 3] = add_one(a[i + 3], b[i + 3]);
    }
    // The last n % 4 elements.
    for (; i < n; ++i) {
        out[i] = static_cast<std::int16_t>(a[i] + b[i]);
    }
}

}  // namespace linekern
