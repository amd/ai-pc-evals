// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

#include "gray.h"

namespace graykern {

void invert_line(const std::uint8_t* in, std::uint8_t* out, std::int32_t width) {
    for (std::int32_t x = 0; x < width; ++x) {
        out[x] = static_cast<std::uint8_t>(255 - in[x]);
    }
}

}  // namespace graykern
