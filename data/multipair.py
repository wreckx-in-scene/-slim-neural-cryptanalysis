"""Data generation for same-key multi-pair neural distinguishers."""

import numpy as np

from data.generator import DataGenerator


def generate_multipair_dataset(generator: DataGenerator, num_samples: int,
                               pairs_per_sample: int, num_keys: int = 50):
    """Create balanced groups of real/random pairs sharing one key per group."""
    if pairs_per_sample < 2:
        raise ValueError('pairs_per_sample must be at least 2')
    keys = [generator.generate_random_key() for _ in range(num_keys)]
    X, y = [], []
    real_count = num_samples // 2

    for index in range(num_samples):
        key = keys[index % num_keys]
        is_real = index < real_count
        group = []
        for _ in range(pairs_per_sample):
            if is_real:
                c1, c2, _ = generator.generate_real_pair(key)
            else:
                c1, c2, _ = generator.generate_random_pair(key)
            group.append(generator.ciphertext_pair_to_input(c1, c2))
        X.append(np.concatenate(group))
        y.append(float(is_real))

    X = np.asarray(X, dtype=np.float32)
    y = np.asarray(y, dtype=np.float32)
    order = generator.rng.permutation(num_samples)
    return X[order], y[order]
