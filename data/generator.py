"""
Data Generator for SLIM Neural Distinguisher
Generates real and random ciphertext pairs for training
"""

import json
import numpy as np
import sys
import os
from tqdm import tqdm

# Add parent directory to path to import cipher module
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from cipher.slim import SLIM


class DataGenerator:
    """
    Generate training/testing data for neural distinguisher
    Creates pairs of ciphertexts:
    - Real pairs: from plaintext pairs with fixed input difference
    - Random pairs: from random plaintext pairs
    """

    def __init__(self, num_rounds=4, input_diff=0x00400000, seed=None):
        """
        Initialize data generator

        Args:
            num_rounds (int): Number of SLIM rounds
            input_diff (int): Fixed input difference for real pairs (32-bit)
            seed (int | None): Local random seed for reproducible generation
        """
        self.cipher = SLIM(num_rounds=num_rounds)
        self.input_diff = input_diff
        self.num_rounds = num_rounds
        self.seed = seed
        self.rng = np.random.default_rng(seed)

    def generate_random_key(self):
        """Generate random 80-bit key"""
        # Generate as two parts to handle 80 bits
        high = self.rng.integers(0, 2 ** 16, dtype=np.uint64)  # 16 bits
        low = self.rng.integers(0, 2 ** 64, dtype=np.uint64)  # 64 bits
        return (int(high) << 64) | int(low)

    def generate_random_plaintext(self):
        """Generate random 32-bit plaintext"""
        return int(self.rng.integers(0, 2 ** 32, dtype=np.uint64))

    def generate_real_pair(self, key=None):
        """
        Generate a 'real' ciphertext pair from plaintext pair with fixed input difference

        Args:
            key (int): Encryption key (generates random if None)

        Returns:
            tuple: (ciphertext1, ciphertext2, label=1)
        """
        if key is None:
            key = self.generate_random_key()

        # Generate random plaintext
        p1 = self.generate_random_plaintext()

        # Create pair with fixed input difference
        p2 = p1 ^ self.input_diff

        # Encrypt both
        c1 = self.cipher.encrypt(p1, key)
        c2 = self.cipher.encrypt(p2, key)

        return c1, c2, 1  # Label 1 for 'real'

    def generate_random_pair(self, key=None):
        """
        Generate a 'random' ciphertext pair from random plaintext pair

        Args:
            key (int): Encryption key (generates random if None)

        Returns:
            tuple: (ciphertext1, ciphertext2, label=0)
        """
        if key is None:
            key = self.generate_random_key()

        # Generate two independent random plaintexts
        p1 = self.generate_random_plaintext()
        p2 = self.generate_random_plaintext()

        # Encrypt both
        c1 = self.cipher.encrypt(p1, key)
        c2 = self.cipher.encrypt(p2, key)

        return c1, c2, 0  # Label 0 for 'random'

    def ciphertext_pair_to_input(self, c1, c2):
        """
        Convert ciphertext pair to neural network input format
        Format: [c1_left, c1_right, c2_left, c2_right] as 64-bit binary array

        Args:
            c1 (int): First ciphertext (32 bits)
            c2 (int): Second ciphertext (32 bits)

        Returns:
            np.array: 64-bit binary array
        """
        # Split each ciphertext into left (16 bits) and right (16 bits)
        c1_left = (c1 >> 16) & 0xFFFF
        c1_right = c1 & 0xFFFF
        c2_left = (c2 >> 16) & 0xFFFF
        c2_right = c2 & 0xFFFF

        # Convert to binary arrays
        binary = []
        for val in [c1_left, c1_right, c2_left, c2_right]:
            binary.extend([int(b) for b in format(val, '016b')])

        return np.array(binary, dtype=np.float32)

    def generate_dataset(self, num_samples, num_keys=100, save_path=None,
                         keys=None, metadata=None):
        """
        Generate complete dataset with real and random pairs

        Args:
            num_samples (int): Total number of samples (split 50-50 real/random)
            num_keys (int): Number of different keys to use
            save_path (str): Path to save dataset (optional)
            keys (list[int] | None): Explicit key pool. When supplied, it is
                used instead of creating keys locally.
            metadata (dict | None): Reproducibility metadata stored in NPZ.

        Returns:
            tuple: (X, y) where X is inputs and y is labels
        """
        if keys is not None:
            if not keys:
                raise ValueError("keys must contain at least one master key")
            keys = list(keys)
            num_keys = len(keys)
        else:
            keys = [self.generate_random_key() for _ in range(num_keys)]

        print(f"Generating dataset: {num_samples} samples with {num_keys} keys")
        print(f"Input difference: 0x{self.input_diff:08X}")
        print(f"SLIM rounds: {self.num_rounds}")
        print("=" * 60)

        X = []
        y = []

        num_real = num_samples // 2
        num_random = num_samples - num_real

        # Generate real pairs
        print("Generating real pairs...")
        for i in tqdm(range(num_real)):
            key = keys[i % num_keys]  # Cycle through keys
            c1, c2, label = self.generate_real_pair(key)
            X.append(self.ciphertext_pair_to_input(c1, c2))
            y.append(label)

        # Generate random pairs
        print("Generating random pairs...")
        for i in tqdm(range(num_random)):
            key = keys[i % num_keys]  # Cycle through keys
            c1, c2, label = self.generate_random_pair(key)
            X.append(self.ciphertext_pair_to_input(c1, c2))
            y.append(label)

        X = np.array(X, dtype=np.float32)
        y = np.array(y, dtype=np.float32)

        # Shuffle dataset
        print("Shuffling dataset...")
        indices = self.rng.permutation(len(X))
        X = X[indices]
        y = y[indices]

        print(f"\n✓ Dataset generated successfully!")
        print(f"  Shape: X={X.shape}, y={y.shape}")
        print(f"  Real pairs: {np.sum(y == 1)} ({np.sum(y == 1) / len(y) * 100:.1f}%)")
        print(f"  Random pairs: {np.sum(y == 0)} ({np.sum(y == 0) / len(y) * 100:.1f}%)")

        # Save if path provided
        if save_path:
            os.makedirs(os.path.dirname(save_path) if os.path.dirname(save_path) else '.', exist_ok=True)
            payload = {"X": X, "y": y}
            if metadata is not None:
                payload["metadata"] = np.array(json.dumps(metadata, sort_keys=True))
            np.savez(save_path, **payload)
            print(f"  Saved to: {save_path}")

        return X, y

    def load_dataset(self, load_path):
        """
        Load previously generated dataset

        Args:
            load_path (str): Path to .npz file

        Returns:
            tuple: (X, y)
        """
        data = np.load(load_path)
        X = data['X']
        y = data['y']
        print(f"✓ Dataset loaded from {load_path}")
        print(f"  Shape: X={X.shape}, y={y.shape}")
        return X, y

    def analyze_output_differences(self, num_samples=10000, num_keys=100):
        """
        Analyze output difference distribution in real pairs
        Useful for understanding what the neural distinguisher learns

        Args:
            num_samples (int): Number of real pairs to analyze
            num_keys (int): Number of keys to use

        Returns:
            dict: Dictionary of output differences and their frequencies
        """
        print(f"Analyzing output differences in {num_samples} real pairs...")

        keys = [self.generate_random_key() for _ in range(num_keys)]
        output_diffs = {}

        for i in tqdm(range(num_samples)):
            key = keys[i % num_keys]
            c1, c2, _ = self.generate_real_pair(key)

            output_diff = c1 ^ c2
            output_diffs[output_diff] = output_diffs.get(output_diff, 0) + 1

        # Sort by frequency
        sorted_diffs = sorted(output_diffs.items(), key=lambda x: x[1], reverse=True)

        print(f"\n✓ Analysis complete!")
        print(f"  Unique output differences: {len(output_diffs)}")
        print(f"  Max frequency: {sorted_diffs[0][1]}")
        print(f"\nTop 10 output differences:")
        print(f"{'Difference':<12} {'Frequency':<10} {'Percentage'}")
        print("-" * 40)
        for diff, freq in sorted_diffs[:10]:
            print(f"0x{diff:08X}   {freq:<10} {freq / num_samples * 100:.2f}%")

        return dict(sorted_diffs)


# Test/Demo code
if __name__ == "__main__":
    print("SLIM Neural Distinguisher - Data Generator")
    print("=" * 60)

    # Initialize generator
    generator = DataGenerator(num_rounds=4, input_diff=0x00400000)

    print("\n1. Testing single pair generation:")
    print("-" * 60)

    # Generate single real pair
    c1, c2, label = generator.generate_real_pair()
    print(f"Real pair generated:")
    print(f"  C1: 0x{c1:08X}")
    print(f"  C2: 0x{c2:08X}")
    print(f"  Output diff: 0x{c1 ^ c2:08X}")
    print(f"  Label: {label} (real)")

    # Generate single random pair
    c1, c2, label = generator.generate_random_pair()
    print(f"\nRandom pair generated:")
    print(f"  C1: 0x{c1:08X}")
    print(f"  C2: 0x{c2:08X}")
    print(f"  Output diff: 0x{c1 ^ c2:08X}")
    print(f"  Label: {label} (random)")

    print("\n2. Testing neural network input format:")
    print("-" * 60)
    c1, c2, _ = generator.generate_real_pair()
    nn_input = generator.ciphertext_pair_to_input(c1, c2)
    print(f"Ciphertext pair: 0x{c1:08X}, 0x{c2:08X}")
    print(f"NN input shape: {nn_input.shape}")
    print(f"NN input (first 16 bits): {nn_input[:16]}")

    print("\n3. Generating small dataset:")
    print("-" * 60)

    # Generate small test dataset
    X, y = generator.generate_dataset(
        num_samples=1000,
        num_keys=10,
        save_path='datasets/test_dataset.npz'
    )

    print("\n4. Analyzing output differences:")
    print("-" * 60)

    # Analyze output differences (optional - takes a bit longer)
    # Uncomment to run:
    # diffs = generator.analyze_output_differences(num_samples=5000, num_keys=100)

    print("\n✓ All tests passed!")
