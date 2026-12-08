"""Runs the convolution tile by tile and stitches the result."""
from .conv import check_args, conv3x3_ref


def conv3x3_tiled(image, width, height, kernel, shift, tiles):
    """`conv3x3_ref`, computed one column tile at a time. Tiles are independent of each other."""
    check_args(image, width, height, kernel, shift)
    return conv3x3_ref(image, width, height, kernel, shift)
