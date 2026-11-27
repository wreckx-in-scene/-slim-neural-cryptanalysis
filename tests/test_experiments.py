"""Tests for reproducible, key-disjoint experiment datasets."""

import numpy as np

from data.experiments import (
    SPLITS,
    create_dataset_splits,
    load_metadata,
    validate_split_isolation,
)


def test_experiment_splits_are_disjoint_and_reproducible(tmp_path):
    options = {
        "output_dir": tmp_path,
        "rounds": 4,
        "input_diff": 0x00400000,
        "seed": 314159,
        "samples": {"train": 12, "validation": 8, "test": 8},
        "keys_per_split": 3,
    }
    paths = create_dataset_splits(**options)

    validate_split_isolation(paths)
    metadata = {split: load_metadata(path) for split, path in paths.items()}
    fingerprints = {
        split: set(item["key_fingerprints"]) for split, item in metadata.items()
    }
    assert fingerprints["train"].isdisjoint(fingerprints["validation"])
    assert fingerprints["train"].isdisjoint(fingerprints["test"])
    assert fingerprints["validation"].isdisjoint(fingerprints["test"])

    for split in SPLITS:
        with np.load(paths[split]) as data:
            assert len(data["X"]) == options["samples"][split]
            assert "metadata" in data

    # Re-running the same named experiment reuses the immutable split files.
    assert create_dataset_splits(**options) == paths
