"""Small correctness tests for the transparent classical comparison."""

import numpy as np

from classical_baseline import difference_nibbles, roc_auc


def test_difference_nibbles_decodes_xor_bits_msb_first():
    X = np.zeros((1, 64), dtype=np.float32)
    # C1 begins with nibble 1010 and C2 begins with nibble 0110: XOR is 1100.
    X[0, :4] = [1, 0, 1, 0]
    X[0, 32:36] = [0, 1, 1, 0]
    result = difference_nibbles(X)
    assert result.shape == (1, 8)
    assert result[0, 0] == 0xC


def test_auc_is_one_for_perfect_score_ordering():
    assert roc_auc(np.array([0.1, 0.2, 0.8, 0.9]),
                   np.array([0, 0, 1, 1])) == 1.0
