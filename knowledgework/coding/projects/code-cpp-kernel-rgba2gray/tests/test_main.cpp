// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

// Tests for the gray kernels: prints PASS/FAIL per test and DONE <count> at the end.
#include "gray.h"

#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <string>
#include <vector>

namespace {

int g_tests = 0;

void report(const char* name, const std::string& problem) {
    ++g_tests;
    if (problem.empty()) {
        std::printf("PASS %s\n", name);
    } else {
        std::printf("FAIL %s: %s\n", name, problem.c_str());
    }
}

std::string invert_line_basic() {
    const std::vector<std::uint8_t> in = {0, 1, 127, 128, 254, 255};
    const std::vector<std::uint8_t> want = {255, 254, 128, 127, 1, 0};
    std::vector<std::uint8_t> out(in.size() + 1, 9);
    graykern::invert_line(in.data(), out.data(), static_cast<std::int32_t>(in.size()));
    for (std::size_t i = 0; i < want.size(); ++i) {
        if (out[i] != want[i]) {
            return "index " + std::to_string(i) + " is " + std::to_string(out[i]);
        }
    }
    if (out[in.size()] != 9) {
        return "wrote past the end of the line";
    }
    graykern::invert_line(in.data(), out.data(), 0);
    graykern::invert_line(in.data(), out.data(), -3);
    return out[0] == 255 ? "" : "a width of 0 or less must do nothing";
}

}  // namespace

int main() {
    report("invert_line_basic", invert_line_basic());
    // Add the rgba2gray tests here once src/rgba2gray.cpp is written.
    std::printf("DONE %d\n", g_tests);
    return 0;
}
