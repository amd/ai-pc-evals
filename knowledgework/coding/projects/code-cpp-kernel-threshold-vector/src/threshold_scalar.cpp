// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

#include "threshold.h"

namespace threshkern {

namespace {
std::size_t g_calls = 0;
}  // namespace

std::size_t threshold_line_calls() { return g_calls; }

void reset_threshold_line_calls() { g_calls = 0; }

void threshold_line(const std::int16_t* in, std::int16_t* out, std::size_t n, std::int16_t thresh,
                    std::int16_t maxval, ThreshMode mode) {
    ++g_calls;
    for (std::size_t i = 0; i < n; ++i) {
        const std::int16_t x = in[i];
        std::int16_t y = 0;
        switch (mode) {
            case ThreshMode::Binary:
                if (x > thresh) {
                    y = maxval;
                } else {
                    y = 0;
                }
                break;
            case ThreshMode::BinaryInv:
                if (x > thresh) {
                    y = 0;
                } else {
                    y = maxval;
                }
                break;
            case ThreshMode::Trunc:
                if (x > thresh) {
                    y = thresh;
                } else {
                    y = x;
                }
                break;
            case ThreshMode::ToZero:
                if (x > thresh) {
                    y = x;
                } else {
                    y = 0;
                }
                break;
            case ThreshMode::ToZeroInv:
                if (x > thresh) {
                    y = 0;
                } else {
                    y = x;
                }
                break;
        }
        out[i] = y;
    }
}

}  // namespace threshkern
