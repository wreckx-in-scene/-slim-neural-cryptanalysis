"""Run and persist one reproducible reduced-round SLIM key-recovery trial."""

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from key_recovery import KeyRecoveryAttack


def parse_beam_widths(text: str | None, rounds: int, default: int) -> dict[int, int]:
    """Parse a compact per-round beam configuration such as `4:1,3:8,2:1`."""
    widths = {depth: default for depth in range(2, rounds + 1)}
    if not text:
        return widths
    for item in text.split(','):
        depth_text, width_text = item.split(':', 1)
        depth, width = int(depth_text), int(width_text)
        if depth not in widths or width <= 0:
            raise ValueError(f'invalid beam specification: {item!r}')
        widths[depth] = width
    return widths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pairs', type=int, default=32)
    parser.add_argument('--seed', type=int, default=20261210)
    parser.add_argument('--rounds', type=int, default=4)
    parser.add_argument('--beam-width', type=int, default=1,
                        help='Candidates retained at each neural peeling stage')
    parser.add_argument('--beam-widths',
                        help='Optional per-round override, e.g. 4:1,3:8,2:1')
    parser.add_argument('--score-mode', choices=('mean', 'llr'), default='mean')
    parser.add_argument('--model', default='saved_models/best_distinguisher.pth')
    parser.add_argument('--output-dir', default='results/key_recovery')
    args = parser.parse_args()

    if args.rounds < 2 or args.rounds > 5:
        raise ValueError('this pilot supports 2 through 5 rounds')
    if args.pairs <= 0:
        raise ValueError('--pairs must be positive')
    if args.beam_width <= 0:
        raise ValueError('--beam-width must be positive')
    beam_widths = parse_beam_widths(args.beam_widths, args.rounds, args.beam_width)
    beam_label = '-'.join(f'{depth}-{width}' for depth, width in sorted(
        beam_widths.items(), reverse=True
    ))

    np.random.seed(args.seed)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / (
        f'slim_r{args.rounds}_pairs{args.pairs}_{args.score_mode}_beam{beam_label}_seed{args.seed}.json'
    )

    record = {
        'schema_version': 1,
        'created_at_utc': datetime.now(timezone.utc).isoformat(),
        'status': 'running',
        'rounds': args.rounds,
        'pair_count': args.pairs,
        'beam_widths': beam_widths,
        'score_mode': args.score_mode,
        'seed': args.seed,
        'model_path': args.model,
    }
    started = time.perf_counter()

    try:
        attack = KeyRecoveryAttack(args.model, num_rounds=args.rounds,
                                   input_diff=0x00400000)
        pairs, true_key, known_pair, plaintext_ciphertexts = attack.generate_attack_pairs(
            args.pairs, return_plaintext_ciphertexts=True
        )
        recovered = attack.recover_full_key(
            pairs,
            known_pair,
            subkey_chunk_size=256,
            beam_widths=beam_widths,
            true_key=true_key,
            score_mode=args.score_mode,
            plaintext_ciphertexts=plaintext_ciphertexts,
        )
        verified = attack.verify_full_key(recovered, true_key)
        record.update({
            'status': 'complete',
            'true_round_keys': [
                int(key) for key in attack.cipher._generate_round_keys(true_key)[:args.rounds]
            ],
            'recovered_round_keys': [int(key) for key in recovered],
            'all_round_keys_match': bool(verified),
            'recovery_trace': attack.recovery_trace,
        })
    except Exception as error:
        record.update({'status': 'failed', 'error': repr(error)})
        raise
    finally:
        record['elapsed_seconds'] = round(time.perf_counter() - started, 3)
        output_path.write_text(json.dumps(record, indent=2), encoding='utf-8')
        print(f'Persisted result: {output_path}')


if __name__ == '__main__':
    main()
