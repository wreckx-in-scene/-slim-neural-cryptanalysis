"""
Key Recovery Attack for SLIM Neural Distinguisher
Full pipeline: train distinguishers at each depth, recover every round's
subkey by peeling, and verify the reconstructed key.
"""
import gc
import os
import time

import torch
import numpy as np
from tqdm import tqdm
import matplotlib.pyplot as plt
from torch.utils.data import TensorDataset, DataLoader

from models.distinguisher import NeuralDistinguisher
from cipher.slim import SLIM
from cipher.tables import round_function_vectorized
from data.generator import DataGenerator
from data.experiments import create_dataset_splits, validate_split_isolation
from train import Trainer


class KeyRecoveryAttack:

    def __init__(self, model_path, num_rounds=4, input_diff=0x00400000):
        self.num_rounds = num_rounds
        self.input_diff = input_diff
        self.cipher = SLIM(num_rounds=num_rounds)
        self.generator = DataGenerator(num_rounds=num_rounds, input_diff=input_diff)
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.inner_model = None
        self.inner_model_path = 'saved_models/inner_distinguisher.pth'
        self.inner_experiment_seed = 20261200

        self.model = self._load_model(model_path)

        print(f"✓ Key Recovery Attack initialized")
        print(f"  Rounds:     {num_rounds}")
        print(f"  Input diff: 0x{input_diff:08X}")
        print(f"  Device:     {self.device}")

    def _load_model(self, model_path):
        model = NeuralDistinguisher(
            num_filters=32,
            num_residual_blocks=10,
            word_size=16
        )
        checkpoint = torch.load(model_path, map_location=self.device)
        model.load_state_dict(checkpoint['model_state_dict'])
        model.to(self.device)
        model.eval()
        print(f"✓ Model loaded: {model_path}")
        print(f"  Val accuracy: {checkpoint.get('val_acc', 0)*100:.2f}%")
        return model

    # ------------------------------------------------------------------
    # Training distinguishers
    # ------------------------------------------------------------------

    def train_inner_distinguisher(self, num_samples=20000, num_epochs=20):
        """Kept for backward compatibility — trains the fixed 3-round model."""
        if False and os.path.exists(self.inner_model_path):
            print(f"\n✓ Loading cached inner distinguisher from {self.inner_model_path}")
            self.inner_model = self._load_model(self.inner_model_path)
            return
        self.inner_model = self.train_distinguisher_at_depth(
            self.num_rounds - 1, num_samples=num_samples, num_epochs=num_epochs
        )

    def train_distinguisher_at_depth(self, depth, num_samples=20000, num_epochs=20):
        """
        Train (or load cached) distinguisher for an arbitrary round depth.
        Used once per peeling step: depth = current_cipher_depth - 1.
        """
        split_seed = self.inner_experiment_seed + depth
        cache_path = (
            f'saved_models/experiments/slim32_80_r{depth}_seed{split_seed}.pth'
        )

        if os.path.exists(cache_path):
            print(f"✓ Loading cached {depth}-round distinguisher from {cache_path}")
            return self._load_model(cache_path)

        print(f"\n{'='*60}")
        print(f"Training {depth}-round distinguisher...")
        print(f"Samples: {num_samples} | Epochs: {num_epochs}")
        print(f"{'='*60}")

        experiment_paths = create_dataset_splits(
            output_dir=f'datasets/experiments/inner_r{depth}',
            rounds=depth,
            input_diff=self.input_diff,
            seed=split_seed,
            samples={
                'train': num_samples,
                'validation': max(1000, num_samples // 4),
                'test': max(1000, num_samples // 4),
            },
            keys_per_split=50,
        )
        validate_split_isolation(experiment_paths)
        gen = DataGenerator(num_rounds=depth, input_diff=self.input_diff, seed=split_seed)
        X_train, y_train = gen.load_dataset(str(experiment_paths['train']))
        X_val, y_val = gen.load_dataset(str(experiment_paths['validation']))

        train_loader = DataLoader(
            TensorDataset(torch.FloatTensor(X_train), torch.FloatTensor(y_train)),
            batch_size=512, shuffle=True, num_workers=0
        )
        val_loader = DataLoader(
            TensorDataset(torch.FloatTensor(X_val), torch.FloatTensor(y_val)),
            batch_size=512, shuffle=False, num_workers=0
        )

        model = NeuralDistinguisher(num_filters=32, num_residual_blocks=10, word_size=16)
        trainer = Trainer(model=model, device=self.device, learning_rate=0.001)
        trainer.train(train_loader=train_loader, val_loader=val_loader,
                       num_epochs=num_epochs, save_path=cache_path,
                       target_val_acc=0.999,
                       run_metadata={
                           'experiment_seed': split_seed,
                           'rounds': depth,
                           'input_difference': f"0x{self.input_diff:08X}",
                           'dataset_paths': {
                               name: str(path) for name, path in experiment_paths.items()
                           },
                       })

        print(f"✓ {depth}-round distinguisher trained and saved to {cache_path}")
        return self._load_model(cache_path)

    # ------------------------------------------------------------------
    # Scoring helpers (scalar / legacy path)
    # ------------------------------------------------------------------

    def _pair_to_input(self, c1, c2):
        c1_left  = (c1 >> 16) & 0xFFFF
        c1_right = c1 & 0xFFFF
        c2_left  = (c2 >> 16) & 0xFFFF
        c2_right = c2 & 0xFFFF

        binary = []
        for val in [c1_left, c1_right, c2_left, c2_right]:
            binary.extend([int(b) for b in format(val, '016b')])
        return np.array(binary, dtype=np.float32)

    def score_batch(self, pairs, use_inner=False):
        model = self.inner_model if use_inner else self.model
        inputs = [self._pair_to_input(c1, c2) for c1, c2 in pairs]
        batch = torch.FloatTensor(np.array(inputs)).to(self.device)
        with torch.no_grad():
            scores = model(batch).squeeze().cpu().numpy()
        if len(pairs) == 1:
            return np.array([float(scores)])
        return scores

    def score_pair(self, c1, c2, use_inner=False):
        return float(self.score_batch([(c1, c2)], use_inner=use_inner)[0])

    def partial_decrypt_last_round(self, ciphertext, subkey):
        """
        Reverse exactly one SLIM Feistel round.
        SLIM round n:
            new_left  = right
            new_right = left XOR F(right, key_n)
        Reverse:
            old_right = new_left
            old_left  = new_right XOR F(new_left, key_n)
        """
        left  = (ciphertext >> 16) & 0xFFFF
        right = ciphertext & 0xFFFF

        prev_right = left
        prev_left  = right ^ self.cipher._round_function(left, subkey)

        return (prev_left << 16) | prev_right

    def generate_attack_pairs(self, num_pairs, unknown_key=None,
                              return_plaintext_ciphertexts=False):
        if unknown_key is None:
            high = int(np.random.randint(0, 2**16, dtype=np.uint64))
            low  = int(np.random.randint(0, 2**64, dtype=np.uint64))
            unknown_key = (high << 64) | low

        print(f"\nGenerating {num_pairs} attack pairs...")
        pairs = []
        plaintext_ciphertexts = []
        for _ in tqdm(range(num_pairs)):
            p1 = int(np.random.randint(0, 2**32, dtype=np.uint64))
            p2 = p1 ^ self.input_diff
            c1 = self.cipher.encrypt(p1, unknown_key)
            c2 = self.cipher.encrypt(p2, unknown_key)
            pairs.append((c1, c2))
            plaintext_ciphertexts.extend(((p1, c1), (p2, c2)))

        # One extra known (plaintext, ciphertext) pair, held back purely to
        # verify which candidate full key is actually correct at the end.
        known_plaintext = int(np.random.randint(0, 2**32, dtype=np.uint64))
        known_ciphertext = self.cipher.encrypt(known_plaintext, unknown_key)

        result = pairs, unknown_key, (known_plaintext, known_ciphertext)
        if return_plaintext_ciphertexts:
            return (*result, plaintext_ciphertexts)
        return result

    def attack(self, pairs, num_subkeys_to_test=None, batch_size=256):
        """Original unvectorized sweep — kept as a correctness reference."""
        if self.inner_model is None:
            print("ERROR: Inner distinguisher not trained.")
            print("Call train_inner_distinguisher() first.")
            return []

        if num_subkeys_to_test is None:
            subkeys_to_test = list(range(65536))
        else:
            subkeys_to_test = list(
                np.random.choice(65536, size=num_subkeys_to_test, replace=False)
            )

        print(f"\n{'='*60}")
        print(f"LAST ROUND SUBKEY ATTACK")
        print(f"{'='*60}")
        print(f"Ciphertext pairs:    {len(pairs)}")
        print(f"Subkeys to test:     {len(subkeys_to_test)} / 65536")
        print(f"Scoring model:       {self.num_rounds - 1}-round inner distinguisher")
        print(f"{'='*60}\n")

        subkey_scores = {}

        for subkey in tqdm(subkeys_to_test, desc="Testing subkeys"):
            decrypted = [
                (self.partial_decrypt_last_round(c1, subkey),
                 self.partial_decrypt_last_round(c2, subkey))
                for c1, c2 in pairs
            ]

            all_scores = []
            for i in range(0, len(decrypted), batch_size):
                chunk = decrypted[i:i+batch_size]
                scores = self.score_batch(chunk, use_inner=True)
                all_scores.extend(scores)

            subkey_scores[subkey] = float(np.mean(all_scores))

        ranked = sorted(subkey_scores.items(), key=lambda x: x[1], reverse=True)

        print(f"\n✓ Attack complete!")
        print(f"\n{'Rank':<6} {'Subkey':<10} {'Avg Score':<12} {'Confidence'}")
        print("-" * 45)
        for i, (sk, score) in enumerate(ranked[:10], 1):
            conf = "HIGH" if score > 0.7 else "MEDIUM" if score > 0.6 else "LOW"
            print(f"{i:<6} 0x{sk:04X}      {score:.6f}      {conf}")

        return ranked

    def verify(self, ranked_candidates, true_key, top_n=10):
        round_keys  = self.cipher._generate_round_keys(true_key)
        true_subkey = round_keys[-1]
        top_keys    = [sk for sk, _ in ranked_candidates[:top_n]]

        print(f"\n{'='*60}")
        print(f"VERIFICATION")
        print(f"{'='*60}")
        print(f"True last round subkey: 0x{true_subkey:04X}")

        if true_subkey in top_keys:
            rank = top_keys.index(true_subkey) + 1
            speedup = 65536 // rank
            print(f"✓ FOUND at rank {rank}")
            print(f"  Keyspace reduced: 65,536 → {rank}")
            print(f"  Speedup vs brute force: {speedup}x")
            return True, rank
        else:
            print(f"✗ Not in top {top_n} — try more pairs or more subkeys")
            return False, None

    # ------------------------------------------------------------------
    # Vectorized path
    # ------------------------------------------------------------------

    def _words_to_bits(self, words):
        """
        words: numpy array of uint16/uint32 values, any shape.
        Returns the same shape with an extra trailing axis of 16 bits
        (MSB first), matching format(val, '016b') used elsewhere.
        """
        words = words.astype(np.uint32) & 0xFFFF
        high = ((words >> 8) & 0xFF).astype(np.uint8)
        low = (words & 0xFF).astype(np.uint8)
        high_bits = np.unpackbits(high[..., None], axis=-1)
        low_bits = np.unpackbits(low[..., None], axis=-1)
        return np.concatenate([high_bits, low_bits], axis=-1)

    def _partial_decrypt_batch(self, ciphertexts, subkeys):
        """
        Vectorized version of partial_decrypt_last_round.

        ciphertexts: numpy uint32 array, shape (N,)
        subkeys:     numpy uint32 array, shape (K,)
        Returns:     numpy uint32 array, shape (N, K) —
                     ciphertexts[i] decrypted one round under subkeys[j]
                     lands at position [i, j].
        """
        left = ((ciphertexts >> 16) & 0xFFFF).astype(np.uint32)
        right = (ciphertexts & 0xFFFF).astype(np.uint32)

        left_b = left[:, None]        # (N, 1)
        right_b = right[:, None]      # (N, 1)
        subkeys_b = subkeys[None, :]  # (1, K)

        f_out = round_function_vectorized(left_b, subkeys_b)  # (N, K)

        prev_right = np.broadcast_to(left_b, (len(ciphertexts), len(subkeys)))
        prev_left = right_b ^ f_out

        return (prev_left.astype(np.uint32) << 16) | prev_right.astype(np.uint32)

    def attack_vectorized(self, pairs, num_subkeys_to_test=None,
                           subkey_chunk_size=256, nn_batch_size=8192,
                           scoring_model=None, score_mode='mean',
                           pairs_per_sample=1, return_score_array=False):
        """
        Same last-round subkey attack as attack(), but batched:
        - all pairs x a chunk of subkeys are decrypted at once with numpy
        - the model scores them in large batches instead of per-subkey
        - scoring_model lets the peeling pipeline pass in a model trained
          at a different depth than self.inner_model
        """
        model = scoring_model if scoring_model is not None else self.inner_model
        if model is None:
            print("ERROR: No scoring model available. Train a distinguisher first.")
            return []
        if score_mode not in {'mean', 'llr'}:
            raise ValueError("score_mode must be 'mean' or 'llr'")
        if pairs_per_sample < 1 or len(pairs) % pairs_per_sample:
            raise ValueError('pair count must be divisible by pairs_per_sample')

        if num_subkeys_to_test is None:
            subkeys_to_test = np.arange(65536, dtype=np.uint32)
        else:
            subkeys_to_test = np.random.choice(
                65536, size=num_subkeys_to_test, replace=False
            ).astype(np.uint32)

        c1_arr = np.array([c1 for c1, c2 in pairs], dtype=np.uint32)
        c2_arr = np.array([c2 for c1, c2 in pairs], dtype=np.uint32)
        N = len(pairs)

        print(f"\n{'='*60}")
        print(f"LAST ROUND SUBKEY ATTACK (vectorized)")
        print(f"{'='*60}")
        print(f"Ciphertext pairs:    {N}")
        print(f"Subkeys to test:     {len(subkeys_to_test)} / 65536")
        print(f"Chunk size:          {subkey_chunk_size}")
        print(f"{'='*60}\n")

        all_scores = np.zeros(len(subkeys_to_test), dtype=np.float32)

        for start in tqdm(range(0, len(subkeys_to_test), subkey_chunk_size),
                           desc="Subkey chunks"):
            chunk_keys = subkeys_to_test[start:start + subkey_chunk_size]
            K = len(chunk_keys)

            dec_c1 = self._partial_decrypt_batch(c1_arr, chunk_keys)  # (N, K)
            dec_c2 = self._partial_decrypt_batch(c2_arr, chunk_keys)  # (N, K)

            left1 = (dec_c1 >> 16) & 0xFFFF
            right1 = dec_c1 & 0xFFFF
            left2 = (dec_c2 >> 16) & 0xFFFF
            right2 = dec_c2 & 0xFFFF
            del dec_c1, dec_c2

            bits = np.concatenate([
                self._words_to_bits(left1),
                self._words_to_bits(right1),
                self._words_to_bits(left2),
                self._words_to_bits(right2),
            ], axis=-1)  # (N, K, 64)
            del left1, right1, left2, right2

            group_count = N // pairs_per_sample
            if pairs_per_sample == 1:
                flat_bits = bits.reshape(N * K, 64).astype(np.float32)
            else:
                # Group consecutive same-key pairs so one model prediction can
                # learn cross-pair evidence for each candidate subkey.
                flat_bits = bits.reshape(
                    group_count, pairs_per_sample, K, 64
                ).transpose(0, 2, 1, 3).reshape(
                    group_count * K, pairs_per_sample * 64
                ).astype(np.float32)
            del bits

            chunk_scores = np.zeros(group_count * K, dtype=np.float32)
            for b_start in range(0, flat_bits.shape[0], nn_batch_size):
                b_end = b_start + nn_batch_size
                batch = torch.from_numpy(flat_bits[b_start:b_end]).to(self.device)
                with torch.no_grad():
                    out = model(batch).squeeze(-1).cpu().numpy()
                chunk_scores[b_start:b_end] = out
            del flat_bits

            chunk_scores = chunk_scores.reshape(group_count, K)
            if score_mode == 'llr':
                probabilities = np.clip(chunk_scores, 1e-6, 1 - 1e-6)
                all_scores[start:start + K] = np.log(
                    probabilities / (1 - probabilities)
                ).mean(axis=0)
            else:
                all_scores[start:start + K] = chunk_scores.mean(axis=0)
            del chunk_scores
            gc.collect()

        if return_score_array:
            # Keep the key order and raw scores for wrong-key response profile
            # calibration.  Ordinary attacks use the ranked list below.
            return subkeys_to_test.copy(), all_scores.copy()

        ranked = sorted(
            zip(subkeys_to_test.tolist(), all_scores.tolist()),
            key=lambda x: x[1], reverse=True
        )

        print(f"\n✓ Vectorized attack complete!")
        print(f"\n{'Rank':<6} {'Subkey':<10} {'Avg Score':<12} {'Confidence'}")
        print("-" * 45)
        for i, (sk, score) in enumerate(ranked[:10], 1):
            conf = "HIGH" if score > 0.7 else "MEDIUM" if score > 0.6 else "LOW"
            print(f"{i:<6} 0x{sk:04X}      {score:.6f}      {conf}")

        return ranked

    # ------------------------------------------------------------------
    # Deterministic innermost-round recovery (no model needed)
    # ------------------------------------------------------------------

    def recover_last_subkey_exact(self, pairs, subkey_chunk_size=256):
        """
        At round 1, undoing the round with the CORRECT subkey must reproduce
        plaintexts whose XOR equals input_diff exactly (since that's how the
        plaintexts were generated). A wrong subkey essentially never does.
        This needs no trained model.
        """
        return self.recover_subkey_for_expected_difference(
            pairs, self.input_diff, subkey_chunk_size=subkey_chunk_size
        )

    def recover_subkey_for_expected_difference(self, pairs, expected_difference,
                                               subkey_chunk_size=256):
        """Rank a trial-decrypted subkey by an exact XOR-difference test.

        This is valid for K1 because chosen plaintext pairs expose the original
        input difference.  It is deliberately not used for K2: after an
        unknown first round, matching the expected one-round difference leaves
        many key-equivalent candidates and is not a key-recovery result.
        """
        if not 0 <= expected_difference <= 0xFFFFFFFF:
            raise ValueError('expected_difference must be a 32-bit integer')
        c1_arr = np.array([c1 for c1, c2 in pairs], dtype=np.uint32)
        c2_arr = np.array([c2 for c1, c2 in pairs], dtype=np.uint32)
        all_subkeys = np.arange(65536, dtype=np.uint32)
        match_rates = np.zeros(65536, dtype=np.float32)

        for start in tqdm(range(0, 65536, subkey_chunk_size), desc="Exact-match sweep"):
            chunk = all_subkeys[start:start + subkey_chunk_size]
            dec1 = self._partial_decrypt_batch(c1_arr, chunk)
            dec2 = self._partial_decrypt_batch(c2_arr, chunk)
            diffs = dec1 ^ dec2
            matches = (diffs == expected_difference).mean(axis=0)
            match_rates[start:start + len(chunk)] = matches
            del dec1, dec2, diffs, matches
            gc.collect()

        best_idx = int(np.argmax(match_rates))
        print(f"✓ Exact-difference subkey: 0x{best_idx:04X}  "
              f"(match rate {match_rates[best_idx]:.4f})")
        return best_idx, float(match_rates[best_idx])

    # ------------------------------------------------------------------
    # Full key recovery by peeling
    # ------------------------------------------------------------------

    def peel_pairs(self, pairs, subkey):
        return [(self.partial_decrypt_last_round(c1, subkey),
                 self.partial_decrypt_last_round(c2, subkey)) for c1, c2 in pairs]

    def recover_initial_two_subkeys_exact(self, plaintext_states,
                                          subkey_chunk_size=256):
        """Recover K1 and K2 from known plaintexts and a two-round state.

        For a known plaintext ``(L0, R0)`` and the state ``(L2, R2)`` after
        two Feistel rounds:

        ``L2 = L0 XOR F(R0, K1)`` and ``R2 = R0 XOR F(L2, K2)``.

        These two equations are independent.  Once outer rounds have been
        peeled, they make the chosen-plaintext endgame exact rather than
        relying on a weak neural rank for K2.
        """
        if not plaintext_states:
            raise ValueError('at least one plaintext/state sample is required')
        plaintexts = np.array([p for p, _ in plaintext_states], dtype=np.uint32)
        states = np.array([s for _, s in plaintext_states], dtype=np.uint32)
        left0, right0 = (plaintexts >> 16) & 0xFFFF, plaintexts & 0xFFFF
        left2, right2 = (states >> 16) & 0xFFFF, states & 0xFFFF
        all_keys = np.arange(65536, dtype=np.uint32)
        k1_rates = np.zeros(65536, dtype=np.float32)
        k2_rates = np.zeros(65536, dtype=np.float32)

        for start in range(0, 65536, subkey_chunk_size):
            keys = all_keys[start:start + subkey_chunk_size]
            f1 = round_function_vectorized(right0[:, None], keys[None, :])
            f2 = round_function_vectorized(left2[:, None], keys[None, :])
            k1_rates[start:start + len(keys)] = (
                (left0[:, None] ^ f1) == left2[:, None]
            ).mean(axis=0)
            k2_rates[start:start + len(keys)] = (
                (right0[:, None] ^ f2) == right2[:, None]
            ).mean(axis=0)

        k1, k2 = int(k1_rates.argmax()), int(k2_rates.argmax())
        return k1, k2, float(k1_rates[k1]), float(k2_rates[k2])

    def recover_full_key(self, pairs, known_pair, subkey_chunk_size=256,
                      beam_widths=None, true_key=None, score_mode='mean',
                      plaintext_ciphertexts=None):
        """
        Peel rounds one at a time. At each round, keep the top `beam_widths[depth]`
        candidate subkeys (default 1 = greedy) instead of committing blindly,
        because near-ties at one round corrupt every round peeled afterward.
        Each surviving branch is a full (subkey_path, pairs) candidate.
        At the end, every finished branch's full key is checked against the
        held-out known plaintext/ciphertext pair, and whichever one decrypts
        it correctly is the answer.
        """
        if beam_widths is None:
            beam_widths = {}  # depth -> K, default 1 (greedy) for any unlisted depth

        self.recovery_trace = []
        known_plaintext, known_ciphertext = known_pair
        true_round_keys = (
            self.cipher._generate_round_keys(true_key)[:self.num_rounds]
            if true_key is not None else None
        )

        # Each branch: recovered outer keys, current pairs, and paired known
        # plaintext/current-state samples for the exact chosen-plaintext endgame.
        branches = [([], pairs, plaintext_ciphertexts)]
        current_depth = self.num_rounds
        final_candidates = []

        while current_depth > 1:
            if current_depth == 2 and plaintext_ciphertexts is not None:
                print(f"\n### Recovering K1 and K2 from known plaintext/state equations "
                      f"for {len(branches)} branch(es) ###")
                for path, _, branch_states in branches:
                    k1, k2, k1_rate, k2_rate = self.recover_initial_two_subkeys_exact(
                        branch_states, subkey_chunk_size
                    )
                    full_path = [k1, k2] + list(reversed(path))
                    final_candidates.append((full_path, min(k1_rate, k2_rate)))
                    self.recovery_trace.append({
                        'round': 'K1_K2_exact_chosen_plaintext',
                        'branch_path': [int(key) for key in path],
                        'top_candidates': [
                            {'subkey': k1, 'score': k1_rate},
                            {'subkey': k2, 'score': k2_rate},
                        ],
                    })
                branches = []
                current_depth = 1
                break
            inner_depth = current_depth - 1
            K = beam_widths.get(current_depth, 1)
            print(f"\n### Peeling round {current_depth} (inner depth {inner_depth}, "
                f"beam width {K}, {len(branches)} active branch(es)) ###")

            model = self.train_distinguisher_at_depth(inner_depth)
            new_branches = []

            for path, branch_pairs, branch_states in branches:
                ranked = self.attack_vectorized(
                    branch_pairs, num_subkeys_to_test=None,
                    subkey_chunk_size=subkey_chunk_size, scoring_model=model,
                    score_mode=score_mode,
                )
                top_candidates = ranked[:K]
                true_subkey_rank = None
                if true_round_keys is not None:
                    true_subkey = true_round_keys[current_depth - 1]
                    true_subkey_rank = next(
                        (rank for rank, (subkey, _) in enumerate(ranked, 1)
                         if subkey == true_subkey),
                        None,
                    )
                self.recovery_trace.append({
                    'round': current_depth,
                    'inner_depth': inner_depth,
                    'score_mode': score_mode,
                    'branch_path': [int(key) for key in path],
                    'true_subkey_rank': true_subkey_rank,
                    'top_candidates': [
                        {'subkey': int(subkey), 'score': float(score)}
                        for subkey, score in top_candidates
                    ],
                })
                print(f"  Branch {path}: top {K} candidates = "
                    f"{[(hex(sk), round(sc,4)) for sk, sc in top_candidates]}")

                for subkey, score in top_candidates:
                    peeled = self.peel_pairs(branch_pairs, subkey)
                    peeled_states = None if branch_states is None else [
                        (plaintext, self.partial_decrypt_last_round(state, subkey))
                        for plaintext, state in branch_states
                    ]
                    new_branches.append((path + [subkey], peeled, peeled_states))

            branches = new_branches
            current_depth -= 1

        if not final_candidates:
            # Backward-compatible fallback for calls that supplied only pairs.
            print(f"\n### Peeling round 1 (exact-match) for {len(branches)} branch(es) ###")
            for path, branch_pairs, _ in branches:
                subkey1, match_rate = self.recover_last_subkey_exact(branch_pairs, subkey_chunk_size)
                full_path = path + [subkey1]
                full_path.reverse()
                final_candidates.append((full_path, match_rate))

        # Pick whichever candidate actually decrypts the known pair correctly
        print(f"\n### Verifying {len(final_candidates)} candidate key(s) "
            f"against known plaintext/ciphertext ###")
        for full_path, match_rate in final_candidates:
            reconstructed_key = self.cipher.master_key_from_initial_round_keys(
                full_path[:5]
            )
            # For fewer than five rounds, this is an equivalent reduced-round
            # key, not a uniquely recovered 80-bit master key.

            test_cipher = SLIM(num_rounds=self.num_rounds)
            decrypted = test_cipher.decrypt(known_ciphertext, reconstructed_key)

            if decrypted == known_plaintext:
                print(f"✓ MATCH FOUND: {[hex(k) for k in full_path]}")
                if self.num_rounds < 5:
                    print("  Note: these recovered round keys do not uniquely "
                          "determine the complete 80-bit master key yet.")
                return full_path

            print(f"  ✗ {[hex(k) for k in full_path]} — does not decrypt known pair correctly")

        print("✗ No candidate branch verified correctly. Increase beam_widths or num_pairs.")
        return final_candidates[0][0]  # best guess, flagged as unverified

    def verify_full_key(self, recovered_subkeys, true_key):
        true_round_keys = self.cipher._generate_round_keys(true_key)[:self.num_rounds]
        print(f"\n{'='*60}")
        print(f"FULL KEY VERIFICATION")
        print(f"{'='*60}")
        all_match = True
        for i, (rec, true_k) in enumerate(zip(recovered_subkeys, true_round_keys), 1):
            match = "✓" if rec == true_k else "✗"
            print(f"Round {i}: recovered 0x{rec:04X}  true 0x{true_k:04X}  {match}")
            all_match = all_match and (rec == true_k)
        print(f"\n{'ALL ROUNDS MATCH!' if all_match else 'MISMATCH — see above'}")
        return all_match

    def plot_score_distribution(self, ranked_candidates, true_key=None,
                                 save_path='results/key_recovery_scores.png'):
        scores = [sc for _, sc in ranked_candidates]

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

        ax1.hist(scores, bins=60, color='steelblue', edgecolor='black', alpha=0.7)
        ax1.set_xlabel('Average Inner Distinguisher Score')
        ax1.set_ylabel('Number of Subkeys')
        ax1.set_title('Score Distribution Across Subkey Candidates')
        ax1.grid(True, alpha=0.3)

        true_subkey = None
        true_score  = None
        if true_key is not None:
            round_keys  = self.cipher._generate_round_keys(true_key)
            true_subkey = round_keys[-1]
            true_score  = dict(ranked_candidates).get(true_subkey)
            if true_score is not None:
                ax1.axvline(x=true_score, color='red', linewidth=2,
                            label=f'True subkey 0x{true_subkey:04X} ({true_score:.4f})')
                ax1.legend()

        top50   = ranked_candidates[:50]
        colors  = []
        for sk, _ in top50:
            if true_subkey is not None and sk == true_subkey:
                colors.append('red')
            else:
                colors.append('steelblue')

        ax2.bar(range(1, len(top50)+1), [sc for _, sc in top50],
                color=colors, alpha=0.7)
        ax2.set_xlabel('Rank')
        ax2.set_ylabel('Average Score')
        ax2.set_title('Top 50 Subkey Candidates (Red = True Key if present)')
        ax2.grid(True, alpha=0.3)

        plt.tight_layout()
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"✓ Plot saved to: {save_path}")
        plt.close()


def main():
    MODEL_PATH = 'saved_models/best_distinguisher.pth'
    if not os.path.exists(MODEL_PATH):
        print(f"ERROR: No trained model at {MODEL_PATH}")
        return

    attack = KeyRecoveryAttack(model_path=MODEL_PATH, num_rounds=4, input_diff=0x00400000)

    print("\nGenerating attack pairs...")
    pairs, true_key, known_pair = attack.generate_attack_pairs(num_pairs=500)

    t0 = time.time()
    recovered = attack.recover_full_key(
        pairs, known_pair, subkey_chunk_size=256,
        beam_widths={4: 1, 3: 5, 2: 1}  # widen only where the tie occurred
    )
    t1 = time.time()

    attack.verify_full_key(recovered, true_key)
    print(f"\nTotal peeling time: {t1 - t0:.1f}s")


if __name__ == "__main__":
    main()
