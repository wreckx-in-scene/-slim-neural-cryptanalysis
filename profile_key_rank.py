"""Persist a diagnostic subkey-rank profile after known outer-round peeling.

This is an analysis tool, not an end-to-end attack: it intentionally uses the
true outer round keys to measure whether a particular inner subkey can be
distinguished at a chosen data count.
"""

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import torch

from key_recovery import KeyRecoveryAttack
from models.multipair_distinguisher import MultiPairNeuralDistinguisher


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target-round', type=int, choices=(2, 3, 4), default=2)
    parser.add_argument('--pairs', type=int, default=256)
    parser.add_argument('--seed', type=int, default=20261213)
    parser.add_argument('--score-mode', choices=('mean', 'llr'), default='llr')
    parser.add_argument('--multipair-model')
    parser.add_argument('--pairs-per-sample', type=int, default=1)
    args = parser.parse_args()

    np.random.seed(args.seed)
    started = time.perf_counter()
    attack = KeyRecoveryAttack('saved_models/best_distinguisher.pth', num_rounds=4,
                               input_diff=0x00400000)
    pairs, true_key, _ = attack.generate_attack_pairs(args.pairs)
    round_keys = attack.cipher._generate_round_keys(true_key)[:4]

    # Peel known outer keys: K4, K3, ... until only target_round remains.
    peeled = pairs
    for round_index in range(4, args.target_round, -1):
        peeled = attack.peel_pairs(peeled, round_keys[round_index - 1])

    if args.multipair_model:
        checkpoint = torch.load(args.multipair_model, map_location=attack.device)
        model = MultiPairNeuralDistinguisher(
            pairs_per_sample=args.pairs_per_sample, num_residual_blocks=5
        )
        model.load_state_dict(checkpoint['model_state_dict'])
        model.to(attack.device).eval()
    else:
        model = attack.train_distinguisher_at_depth(args.target_round - 1)
    ranked = attack.attack_vectorized(
        peeled, subkey_chunk_size=256, scoring_model=model,
        score_mode=args.score_mode, pairs_per_sample=args.pairs_per_sample,
    )
    true_subkey = round_keys[args.target_round - 1]
    rank = next(index for index, (subkey, _) in enumerate(ranked, 1)
                if subkey == true_subkey)
    score = next(score for subkey, score in ranked if subkey == true_subkey)

    result = {
        'schema_version': 1,
        'created_at_utc': datetime.now(timezone.utc).isoformat(),
        'kind': 'known-outer-key diagnostic, not end-to-end attack',
        'target_round': args.target_round,
        'pair_count': args.pairs,
        'seed': args.seed,
        'score_mode': args.score_mode,
        'pairs_per_sample': args.pairs_per_sample,
        'true_subkey': int(true_subkey),
        'true_subkey_rank': rank,
        'true_subkey_score': float(score),
        'top_candidates': [
            {'subkey': int(subkey), 'score': float(candidate_score)}
            for subkey, candidate_score in ranked[:10]
        ],
        'elapsed_seconds': round(time.perf_counter() - started, 3),
    }
    output_dir = Path('results/key_rank_profiles')
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / (
        f'r{args.target_round}_pairs{args.pairs}_p{args.pairs_per_sample}_'
        f'{args.score_mode}_seed{args.seed}.json'
    )
    output_path.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(f'True K{args.target_round} rank: {rank}/65536')
    print(f'Persisted diagnostic: {output_path}')


if __name__ == '__main__':
    main()
