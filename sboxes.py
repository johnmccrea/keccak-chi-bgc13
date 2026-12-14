"""S-box lookup tables for the S-box project.

Provenance: copied from Ko Stoffelen's published code (github.com/Ko-/sboxoptimization, getanf.py,
commit adb61779dc1cbbd293e1e50b168491d1912807bb), the code behind Stoffelen 2016 (ePrint 2016/198).
Using his tables keeps our calibration rungs on exactly the S-boxes his numbers are for.

Bit order (Stoffelen's): input index i is written in binary, most significant bit first, as x0..x(n-1);
the output value likewise gives y0..y(m-1), most significant bit first.

Checks done on Nov 20, 2026 (Claude-sbox-Mini):
- keccak equals chi, y_j = x_j XOR (NOT x_(j+1) AND x_(j+2)), with x0 the most significant bit.
- ascon is identical to the table in the Project's recheck_affine_claude_main.py, which reproduced the
  Ascon specification's bitslice description 32/32 on Oct 22.
"""

SBOXES = {
    # 5-bit targets
    "keccak":    [0, 5, 10, 11, 20, 17, 22, 23, 9, 12, 3, 2, 13, 8, 15, 14,
                  18, 21, 24, 27, 6, 1, 4, 7, 26, 29, 16, 19, 30, 25, 28, 31],
    "ascon":     [4, 11, 31, 20, 26, 21, 9, 2, 27, 5, 8, 18, 29, 3, 6, 28,
                  30, 19, 7, 14, 0, 13, 17, 24, 16, 12, 1, 25, 22, 10, 15, 23],
    # 4-bit calibration S-boxes
    "joltik":    [14, 4, 11, 2, 3, 8, 0, 9, 1, 10, 7, 15, 6, 12, 5, 13],   # Joltik = Piccolo S-box
    "rectangle": [6, 5, 12, 10, 1, 14, 7, 9, 11, 0, 3, 13, 8, 15, 4, 2],
}


def width(name):
    n = (len(SBOXES[name]) - 1).bit_length()
    assert len(SBOXES[name]) == 1 << n
    return n


def bits(value, n):
    """Most significant bit first, as Stoffelen writes them."""
    return [(value >> (n - 1 - j)) & 1 for j in range(n)]
