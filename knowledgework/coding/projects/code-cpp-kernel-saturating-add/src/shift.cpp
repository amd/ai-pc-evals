// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

#include "kernels.h"

namespace linekern {

void shift_right_round_i16(const std::int16_t* in, std::int16_t* out, std::size_t n, int shift) {
    if (shift <= 0) {
        for (std::size_t i = 0; i < n; ++i) {
            out[i] = in[i];
        }
        return;
    }
    const std::int32_t divisor = std::int32_t{1} << shift;
    const std::int32_t half = divisor / 2;
    for (std::size_t i = 0; i < n; ++i) {
        // Floor division written without shifting a negative number.
        const std::int32_t biased = static_cast<std::int32_t>(in[i]) + half;
        std::int32_t q = biased / divisor;
        if (biased % divisor < 0) {
            --q;
        }
        out[i] = static_cast<std::int16_t>(q);
    }
}

}  // namespace linekern
