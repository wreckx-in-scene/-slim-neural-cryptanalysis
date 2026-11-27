"""
Precomputed lookup tables for SLIM's substitution and permutation layers.
Used to vectorize round-function computation with numpy instead of
per-nibble / per-bit Python loops — this is what lets the subkey sweep
run on many candidates and many pairs at once instead of one at a time.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from cipher.slim import SLIM

# num_rounds is irrelevant here — we only use the S/P layer methods,
# which don't depend on round count.
_cipher = SLIM(num_rounds=1)


def _build_sbox_table():
    table = np.zeros(65536, dtype=np.uint16)
    for x in range(65536):
        table[x] = _cipher._substitution_layer(x)
    return table


def _build_pbox_table():
    table = np.zeros(65536, dtype=np.uint16)
    for x in range(65536):
        table[x] = _cipher._permutation_layer(x)
    return table


# Built once at import time (65536 entries each — a few ms).
SBOX_TABLE = _build_sbox_table()
PBOX_TABLE = _build_pbox_table()


def round_function_vectorized(right_half, round_key):
    """
    Vectorized version of SLIM._round_function: F(R, K) = P(S(R ^ K))

    right_half, round_key: numpy arrays, broadcastable against each other
                            (or round_key can be a plain int)
    Returns: numpy uint32 array, same broadcast shape
    """
    temp = (right_half ^ round_key).astype(np.uint16)
    sub = SBOX_TABLE[temp]
    perm = PBOX_TABLE[sub]
    return perm.astype(np.uint32)


if __name__ == "__main__":
    # Sanity check: vectorized output must match the original scalar
    # round function for random inputs.
    import random

    cipher = SLIM(num_rounds=4)
    mismatches = 0
    for _ in range(10000):
        r = random.randint(0, 0xFFFF)
        k = random.randint(0, 0xFFFF)
        scalar_result = cipher._round_function(r, k)
        vector_result = int(round_function_vectorized(np.uint32(r), np.uint32(k)))
        if scalar_result != vector_result:
            mismatches += 1

    print(f"Mismatches: {mismatches}/10000")
    assert mismatches == 0, "Vectorized round function doesn't match scalar version!"
    print("✓ Vectorized round function matches scalar implementation")