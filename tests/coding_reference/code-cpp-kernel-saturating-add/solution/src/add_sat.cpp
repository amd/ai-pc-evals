// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

#include "kernels.h"

#include <limits>

namespace linekern {

namespace {

// Add in 32 bits, where the sum of two int16 values always fits, then clamp.
inline std::int16_t add_one(std::int16_t x, std::int16_t y) {
    const std::int32_t sum = static_cast<std::int32_t>(x) + static_cast<std::int32_t>(y);
    if (sum > std::numeric_limits<std::int16_t>::max()) {
        return std::numeric_limits<std::int16_t>::max();
    }
    if (sum < std::numeric_limits<std::int16_t>::min()) {
        return std::numeric_limits<std::int16_t>::min();
    }
    return static_cast<std::int16_t>(sum);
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
        out[i] = add_one(a[i], b[i]);
    }
}

}  // namespace linekern
