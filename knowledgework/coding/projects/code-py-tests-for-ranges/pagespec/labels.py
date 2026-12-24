# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""What is printed at the foot of a page: front matter in roman numerals, the rest in digits."""

_ROMAN = [(1000, "m"), (900, "cm"), (500, "d"), (400, "cd"), (100, "c"), (90, "xc"), (50, "l"), (40, "xl"),
          (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")]


def roman(number):
    """*number* (1 to 3999) in lower-case roman numerals."""
    if not 1 <= number <= 3999:
        raise ValueError("roman numerals go from 1 to 3999")
    out = []
    for value, letters in _ROMAN:
        while number >= value:
            out.append(letters)
            number -= value
    return "".join(out)


def page_label(page, front_matter=0):
    """The label of *page* (counted from 1) in a document whose first *front_matter* pages are front matter."""
    if page < 1:
        raise ValueError("pages are numbered from 1")
    return roman(page) if page <= front_matter else str(page - front_matter)
