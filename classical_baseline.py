"""Difference-only classical baseline for the SLIM distinguisher experiment.

This deliberately does not use a neural network or individual ciphertext bits.
It models the eight 4-bit nibbles of ``C1 XOR C2`` independently with Laplace-
smoothed frequency tables learned from the training split.  It is a transparent
classical differential baseline, not a claim of an optimal differential attack.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


def difference_nibbles(X: np.ndarray) -> np.ndarray:
    """Return the eight 4-bit ciphertext-difference nibbles for each sample."""
    if X.ndim != 2 or X.shape[1] != 64:
        raise ValueError('expected neural-format input with shape (samples, 64)')
    differences = np.bitwise_xor(X[:, :32].astype(np.uint8), X[:, 32:].astype(np.uint8))
    return differences.reshape(-1, 8, 4).dot(np.array([8, 4, 2, 1], dtype=np.uint8))


class NibbleDifferenceBaseline:
    """Naive-Bayes likelihood-ratio scorer over ciphertext-difference nibbles."""

    def fit(self, X: np.ndarray, y: np.ndarray) -> 'NibbleDifferenceBaseline':
        nibbles = difference_nibbles(X)
        self.log_probability = []
        for label in (0, 1):
            rows = nibbles[y.astype(bool) == bool(label)]
            counts = np.ones((8, 16), dtype=np.float64)  # Laplace smoothing
            for position in range(8):
                counts[position] += np.bincount(rows[:, position], minlength=16)
            self.log_probability.append(np.log(counts / counts.sum(axis=1, keepdims=True)))
        return self

    def score(self, X: np.ndarray) -> np.ndarray:
        nibbles = difference_nibbles(X)
        positions = np.arange(8)[None, :]
        return (self.log_probability[1][positions, nibbles] -
                self.log_probability[0][positions, nibbles]).sum(axis=1)


def roc_auc(scores: np.ndarray, labels: np.ndarray) -> float:
    """A dependency-free AUC implementation based on pairwise ranks."""
    order = np.argsort(scores, kind='mergesort')
    ranks = np.empty(len(scores), dtype=np.float64)
    ranks[order] = np.arange(1, len(scores) + 1)
    # Assign an average rank to tied scores.
    unique, inverse, counts = np.unique(scores, return_inverse=True, return_counts=True)
    for index, count in enumerate(counts):
        if count > 1:
            ranks[inverse == index] = ranks[inverse == index].mean()
    positive = labels.astype(bool)
    n_positive = int(positive.sum())
    n_negative = len(labels) - n_positive
    return float((ranks[positive].sum() - n_positive * (n_positive + 1) / 2) /
                 (n_positive * n_negative))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--train', required=True)
    parser.add_argument('--test', required=True)
    parser.add_argument('--output', default='results/classical_baseline_r4.json')
    args = parser.parse_args()

    with np.load(args.train) as train, np.load(args.test) as test:
        X_train, y_train = train['X'], train['y']
        X_test, y_test = test['X'], test['y']

    baseline = NibbleDifferenceBaseline().fit(X_train, y_train)
    scores = baseline.score(X_test)
    predictions = (scores >= 0).astype(np.float32)
    report = {
        'schema_version': 1,
        'method': 'difference-only naive Bayes over eight ciphertext-difference nibbles',
        'train_samples': int(len(y_train)),
        'test_samples': int(len(y_test)),
        'accuracy': float((predictions == y_test).mean()),
        'roc_auc': roc_auc(scores, y_test),
        'true_positive_rate': float(predictions[y_test == 1].mean()),
        'true_negative_rate': float(1 - predictions[y_test == 0].mean()),
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))
    print(f'Persisted baseline report: {output}')


if __name__ == '__main__':
    main()
