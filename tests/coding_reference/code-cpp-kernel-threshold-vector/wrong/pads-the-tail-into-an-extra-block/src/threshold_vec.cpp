// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

#include "threshold.h"

#include "vec16.h"

namespace threshkern {

namespace {

inline std::int16_t threshold_one(std::int16_t x, std::int16_t thresh, std::int16_t maxval, ThreshMode mode) {
    const bool above = x > thresh;
    switch (mode) {
        case ThreshMode::Binary:
            return above ? maxval : static_cast<std::int16_t>(0);
        case ThreshMode::BinaryInv:
            return above ? static_cast<std::int16_t>(0) : maxval;
        case ThreshMode::Trunc:
            return above ? thresh : x;
        case ThreshMode::ToZero:
            return above ? x : static_cast<std::int16_t>(0);
        case ThreshMode::ToZeroInv:
            return above ? static_cast<std::int16_t>(0) : x;
    }
    return x;
}

}  // namespace

void threshold_line_vec(const std::int16_t* in, std::int16_t* out, std::size_t n, std::int16_t thresh,
                        std::int16_t maxval, ThreshMode mode) {
    const std::size_t body = n - n % v16::LANES;
    std::size_t i = 0;
    if (body > 0) {
        // Constants once per call; the mode is decided outside the pixel loop.
        const v16::Vec16 vthresh = v16::splat(thresh);
        const v16::Vec16 vmax = v16::splat(maxval);
        const v16::Vec16 zero;
        switch (mode) {
            case ThreshMode::Binary:
                for (; i < body; i += v16::LANES) {
                    v16::store(out + i, v16::select(v16::cmp_gt(v16::load(in + i), vthresh), vmax, zero));
                }
                break;
            case ThreshMode::BinaryInv:
                for (; i < body; i += v16::LANES) {
                    v16::store(out + i, v16::select(v16::cmp_gt(v16::load(in + i), vthresh), zero, vmax));
                }
                break;
            case ThreshMode::Trunc:
                for (; i < body; i += v16::LANES) {
                    v16::store(out + i, v16::min(v16::load(in + i), vthresh));
                }
                break;
            case ThreshMode::ToZero:
                for (; i < body; i += v16::LANES) {
                    const v16::Vec16 x = v16::load(in + i);
                    v16::store(out + i, v16::select(v16::cmp_gt(x, vthresh), x, zero));
                }
                break;
            case ThreshMode::ToZeroInv:
                for (; i < body; i += v16::LANES) {
                    const v16::Vec16 x = v16::load(in + i);
                    v16::store(out + i, v16::select(v16::cmp_gt(x, vthresh), zero, x));
                }
                break;
        }
    }
    // The last n % 16 pixels.
    if (body < n) {
        std::int16_t padded_in[v16::LANES] = {};
        std::int16_t padded_out[v16::LANES] = {};
        for (std::size_t j = 0; body + j < n; ++j) {
            padded_in[j] = in[body + j];
        }
        threshold_line_vec(padded_in, padded_out, v16::LANES, thresh, maxval, mode);
        for (std::size_t j = 0; body + j < n; ++j) {
            out[body + j] = padded_out[j];
        }
    }
}

}  // namespace threshkern
