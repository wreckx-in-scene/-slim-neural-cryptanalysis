"""Reproducible dataset splits for SLIM neural-cryptanalysis experiments."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from data.generator import DataGenerator


DATASET_SCHEMA_VERSION = 1
SPLITS = ("train", "validation", "test")


def _key_fingerprint(key: int) -> str:
    """Return a non-secret identifier used to audit disjoint key pools."""
    return hashlib.sha256(key.to_bytes(10, byteorder="big")).hexdigest()


def _unique_keys(rng: np.random.Generator, count: int, excluded: set[int]) -> list[int]:
    """Generate `count` distinct 80-bit keys outside `excluded`."""
    keys = []
    while len(keys) < count:
        key = (int(rng.integers(0, 1 << 16, dtype=np.uint64)) << 64) | int(
            rng.integers(0, 1 << 64, dtype=np.uint64)
        )
        if key not in excluded:
            excluded.add(key)
            keys.append(key)
    return keys


def dataset_paths(output_dir: str | Path, rounds: int, seed: int) -> dict[str, Path]:
    """Return stable, versioned paths for one experiment's three splits."""
    output_dir = Path(output_dir)
    prefix = f"slim32_80_r{rounds}_seed{seed}"
    return {split: output_dir / f"{prefix}_{split}.npz" for split in SPLITS}


def load_metadata(path: str | Path) -> dict:
    """Load the JSON experiment metadata stored alongside an NPZ dataset."""
    with np.load(path) as data:
        if "metadata" not in data:
            raise ValueError(f"{path} is a legacy dataset without experiment metadata")
        return json.loads(str(data["metadata"].item()))


def create_dataset_splits(
    *,
    output_dir: str | Path,
    rounds: int,
    input_diff: int,
    seed: int,
    samples: dict[str, int],
    keys_per_split: int,
    force: bool = False,
) -> dict[str, Path]:
    """
    Create auditable train/validation/test datasets with disjoint key pools.

    Reusing a key across splits would let a distinguisher benefit from key-
    specific artefacts. This function creates all three splits together and
    records one-way fingerprints of their keys so that disjointness can be
    checked without saving the raw master keys in the dataset.
    """
    if set(samples) != set(SPLITS):
        raise ValueError(f"samples must contain exactly: {', '.join(SPLITS)}")
    if any(count <= 0 for count in samples.values()):
        raise ValueError("every split must contain at least one sample")
    if keys_per_split <= 0:
        raise ValueError("keys_per_split must be positive")

    paths = dataset_paths(output_dir, rounds, seed)
    existing = [path for path in paths.values() if path.exists()]
    if existing and not force:
        if len(existing) == len(paths):
            return paths
        raise FileExistsError(
            "only part of this experiment exists; remove it manually or use "
            "force=True to regenerate all three splits"
        )

    rng = np.random.default_rng(seed)
    used_keys: set[int] = set()
    split_keys = {
        split: _unique_keys(rng, keys_per_split, used_keys) for split in SPLITS
    }

    for split_index, split in enumerate(SPLITS):
        split_seed = seed + split_index + 1
        generator = DataGenerator(
            num_rounds=rounds,
            input_diff=input_diff,
            seed=split_seed,
        )
        metadata = {
            "schema_version": DATASET_SCHEMA_VERSION,
            "split": split,
            "experiment_seed": seed,
            "split_seed": split_seed,
            "rounds": rounds,
            "input_difference": f"0x{input_diff:08X}",
            "samples": samples[split],
            "keys_per_split": keys_per_split,
            "key_fingerprints": [_key_fingerprint(key) for key in split_keys[split]],
        }
        generator.generate_dataset(
            num_samples=samples[split],
            keys=split_keys[split],
            save_path=str(paths[split]),
            metadata=metadata,
        )

    return paths


def validate_split_isolation(paths: dict[str, str | Path]) -> None:
    """Raise if metadata shows a split mismatch or a reused master key."""
    if set(paths) != set(SPLITS):
        raise ValueError(f"paths must contain exactly: {', '.join(SPLITS)}")

    fingerprints: dict[str, set[str]] = {}
    reference = None
    for split, path in paths.items():
        metadata = load_metadata(path)
        if metadata["split"] != split:
            raise ValueError(f"{path} claims to be '{metadata['split']}', not '{split}'")
        experiment = (
            metadata["schema_version"], metadata["experiment_seed"],
            metadata["rounds"], metadata["input_difference"],
        )
        if reference is None:
            reference = experiment
        elif experiment != reference:
            raise ValueError("dataset splits do not belong to the same experiment")
        fingerprints[split] = set(metadata["key_fingerprints"])

    for index, left in enumerate(SPLITS):
        for right in SPLITS[index + 1:]:
            if fingerprints[left] & fingerprints[right]:
                raise ValueError(f"key overlap between {left} and {right} splits")
