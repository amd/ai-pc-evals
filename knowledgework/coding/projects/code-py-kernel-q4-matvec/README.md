# q4pack

A bit-exact model of how the accelerator stores a language model's projection weights
(4 bits per weight, in blocks) and of the matrix-vector kernel that runs on them. Whole
numbers only: no floats anywhere.

## Modules

- `q4pack/format.py` - the packed format: `pack`, `unpack_all`, sizes, argument checks.
- `q4pack/fixed.py` - `sat16`, `sat32`, `round_shift`.
- `q4pack/reference.py` - `matvec_ref`: unpacks the whole matrix, then does the sums.
  It is the definition of the right answer, and far too big and slow for the device.
- `q4pack/kernel.py` - `matvec_q4`: the kernel, working straight from the packed bytes.
- `q4pack/layer.py` - `Layer`, a projection that calls the kernel.

## The packed format

A matrix of `rows x cols` weights is stored row after row. Each row is cut into
**blocks of 16 weights**; a row takes `ceil(cols / 16)` blocks, and every row starts on
a block boundary. Every block is **10 bytes**, the last block of a row included:

| byte | content |
|---|---|
| 0 | `scale`, unsigned, 0..255 |
| 1 | `offset`, signed two's complement, -128..127 |
| 2..9 | sixteen 4-bit codes, two per byte |

- Weight `i` of a block (0..15) is in payload byte `i // 2`: an **even** `i` in the
  **low** four bits, an **odd** `i` in the **high** four bits.
- A code is signed two's complement: the bit patterns 0..7 are the codes 0..7 and the
  patterns 8..15 are the codes -8..-1.
- The weight is `scale * code + offset`.
- When `cols` is not a multiple of 16, the last block of each row holds fewer than 16
  weights. It is still 10 bytes: the unused codes are **padding**. `pack` writes them
  as 0, other writers may leave anything there, and a reader must ignore them.

So the packed size is `rows * ceil(cols / 16) * 10` bytes.

## The arithmetic

`matvec_ref(packed, rows, cols, x, shift)` and `matvec_q4(packed, rows, cols, x, shift)`
both return a new list of `rows` values, one per matrix row. `x` holds `cols` int16
activations. For each row:

1. The accumulator `acc` is a 32-bit register and starts at 0.
2. For each block of the row, in order: the block's sum `B` is the exact sum of
   `weight * x[c]` over the block's real columns `c` (never the padding). `B` always
   fits in 32 bits. Then `acc = sat32(acc + B)`: the register saturates, it does not
   wrap, and it does so after every block (a later block can bring it back).
3. `r = round_shift(acc, shift)`: `acc / 2**shift` rounded to the nearest whole number,
   with an exact half going **up, toward plus infinity** (`2.5` gives `3`, `-2.5` gives
   `-2`). With `shift == 0`, `r = acc`.
4. The output is `sat16(r)`.

Both functions raise `ValueError` before reading a weight when `rows < 0`, `cols < 1`,
`len(packed)` is not the packed size, `len(x) != cols`, or `shift` is outside 0..31
(`format.check_args`). `rows == 0` gives `[]`.

## The kernel

`matvec_q4` must return exactly what `matvec_ref` returns, for every shape and every
content the format allows. On the device the weights arrive as a stream and there is no
room for the matrix, so the kernel also has to keep this contract:

1. `packed` is a **weight stream**: the kernel may call `len(packed)` and read one byte
   with `packed[i]`, `0 <= i < len(packed)`. No slices, no negative indices, no
   iteration, no `bytes(packed)`.
2. **Each byte of `packed` is read at most once** per call.
3. **Nothing the size of the matrix is built.** The kernel's working memory may grow
   with `cols`, never with `rows * cols`: it does not unpack the matrix, so it calls
   neither `unpack_all` nor `matvec_ref`.

`x` is an ordinary list and may be read freely.

## Tests

    python -m pytest -q
