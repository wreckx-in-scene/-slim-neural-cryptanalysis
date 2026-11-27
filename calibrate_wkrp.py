"""Calibrate a wrong-key response profile for SLIM last-round ranking.

For each independent chosen-plaintext structure, every 16-bit last-round key
guess is scored with the neural distinguisher.  Scores are re-indexed by
``guess XOR true_key`` and averaged.  The result is evidence for a future
guided key search; it is explicitly not a recovered key or attack success.
"""

from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from key_recovery import KeyRecoveryAttack


def rank_of_true(keys: np.ndarray, scores: np.ndarray, true_key: int) -> int:
    true_score = float(scores[np.where(keys == true_key)[0][0]])
    return int(1 + np.sum(scores > true_score))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rounds', type=int, default=4)
    parser.add_argument('--target-round', type=int,
                        help='Round key to rank; defaults to the final round')
    parser.add_argument('--pairs', type=int, default=16)
    parser.add_argument('--trials', type=int, default=4)
    parser.add_argument('--seed', type=int, default=20261126)
    parser.add_argument('--score-mode', choices=('mean', 'llr'), default='llr')
    parser.add_argument('--model', default='saved_models/best_distinguisher.pth')
    parser.add_argument('--output', default='results/wkrp/r4_last_round_p16_t4.json')
    args = parser.parse_args()
    if args.rounds < 2 or args.pairs <= 0 or args.trials <= 0:
        raise ValueError('rounds must be >=2 and pairs/trials must be positive')
    target_round = args.target_round or args.rounds
    if not 2 <= target_round <= args.rounds:
        raise ValueError('target-round must be in 2..rounds')

    np.random.seed(args.seed)
    started = time.perf_counter()
    attack = KeyRecoveryAttack(args.model, num_rounds=args.rounds,
                               input_diff=0x00400000)
    model = attack.train_distinguisher_at_depth(target_round - 1)
    response_rows, ranks = [], []

    for trial in range(args.trials):
        pairs, true_key, _ = attack.generate_attack_pairs(args.pairs)
        round_keys = attack.cipher._generate_round_keys(true_key)
        # This is an oracle diagnostic when target_round is not final: it
        # isolates the ranking quality at this stage from previous mistakes.
        for round_index in range(args.rounds, target_round, -1):
            pairs = attack.peel_pairs(pairs, round_keys[round_index - 1])
        true_subkey = round_keys[target_round - 1]
        keys, scores = attack.attack_vectorized(
            pairs, subkey_chunk_size=256, scoring_model=model,
            score_mode=args.score_mode, return_score_array=True,
        )
        response = np.empty(65536, dtype=np.float32)
        response[np.bitwise_xor(keys, np.uint32(true_subkey))] = scores
        response_rows.append(response)
        ranks.append(rank_of_true(keys, scores, true_subkey))
        print(f'trial {trial + 1}/{args.trials}: true-key rank {ranks[-1]}/65536')

    responses = np.stack(response_rows)
    report = {
        'schema_version': 1,
        'created_at_utc': datetime.now(timezone.utc).isoformat(),
        'kind': 'wrong-key response profile calibration, not key recovery',
        'rounds': args.rounds,
        'target_round': target_round,
        'outer_rounds_peeled_with_true_keys': args.rounds - target_round,
        'pair_count_per_trial': args.pairs,
        'trials': args.trials,
        'seed': args.seed,
        'score_mode': args.score_mode,
        'true_key_ranks': ranks,
        'mean_true_key_rank': float(np.mean(ranks)),
        'median_true_key_rank': float(np.median(ranks)),
        'response_mean_by_key_xor': responses.mean(axis=0).tolist(),
        'response_std_by_key_xor': responses.std(axis=0).tolist(),
        'elapsed_seconds': round(time.perf_counter() - started, 3),
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report), encoding='utf-8')
    print(f'Persisted wrong-key response profile: {output}')


if __name__ == '__main__':
    main()
