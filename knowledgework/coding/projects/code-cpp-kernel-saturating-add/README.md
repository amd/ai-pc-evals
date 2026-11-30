# linekern

Scalar reference kernels for int16 line buffers. They are the models the accelerator
kernels are checked against, so each one has to be exact for every input, including the
extreme values and every line length.

## Kernels (`include/kernels.h`)

- `add_sat_i16(a, b, out, n)` - `out[i] = a[i] + b[i]`, saturated to the int16 range:
  a sum above 32767 gives 32767 and a sum below -32768 gives -32768. The loop is unrolled
  by four, with a remainder loop for the last `n % 4` elements. `out` may be the same
  buffer as `a` or `b`. Elements at index `n` and beyond are never written.
- `shift_right_round_i16(in, out, n, shift)` - `out[i] = in[i] / 2^shift`, rounded to the
  nearest whole number with halves rounded up (toward plus infinity). `shift` is 0..15.

## Build and test

There is no build system: one compiler command builds the test program.

    g++ -std=c++17 -O1 -I include src/add_sat.cpp src/shift.cpp tests/test_main.cpp -o test_main
    ./test_main

or with MSVC:

    cl /nologo /std:c++17 /EHsc /O1 /Iinclude src\add_sat.cpp src\shift.cpp tests\test_main.cpp /Fe:test_main.exe

If neither is on PATH, the environment variable `CXX` names the compiler on this PC; it takes the
g++ arguments.

The program prints one `PASS name` or `FAIL name: why` line per test and `DONE <count>`
at the end. The code must build with both compilers: standard C++17 only.
