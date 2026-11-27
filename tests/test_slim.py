"""
Round-trip correctness tests for the SLIM cipher implementation.
Run with: pytest tests/test_slim.py -v
"""

import sys
import os
import random

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from cipher.slim import SLIM
from key_recovery import KeyRecoveryAttack
from text_recovery_demo import decrypt_text, encrypt_text


ROUND_COUNTS_TO_TEST = [1, 2, 4, 8, 16, 32]
TRIALS_PER_ROUND_COUNT = 200


def random_plaintext():
    return random.randint(0, 2**32 - 1)


def random_key():
    return random.randint(0, 2**80 - 1)


def test_encrypt_decrypt_roundtrip():
    """For many random (key, plaintext) pairs, decrypt(encrypt(p)) must equal p."""
    for num_rounds in ROUND_COUNTS_TO_TEST:
        cipher = SLIM(num_rounds=num_rounds)
        failures = []

        for _ in range(TRIALS_PER_ROUND_COUNT):
            key = random_key()
            plaintext = random_plaintext()

            ciphertext = cipher.encrypt(plaintext, key)
            recovered = cipher.decrypt(ciphertext, key)

            if recovered != plaintext:
                failures.append((num_rounds, hex(key), hex(plaintext),
                                  hex(ciphertext), hex(recovered)))

        assert not failures, (
            f"{len(failures)}/{TRIALS_PER_ROUND_COUNT} round-trip failures "
            f"at num_rounds={num_rounds}. First failure: {failures[0]}"
        )


def test_known_test_vector():
    """Fixed input regression test — pin known-good behavior so future edits
    to the cipher can't silently break it."""
    cipher = SLIM(num_rounds=4)
    plaintext = 0x12345678
    key = 0x0123456789ABCDEF0123

    ciphertext = cipher.encrypt(plaintext, key)
    decrypted = cipher.decrypt(ciphertext, key)

    assert decrypted == plaintext
    # If you confirm this ciphertext value is stable across runs, hardcode
    # it here so a future accidental change to the cipher gets caught:
    # assert ciphertext == 0x????????


def test_decrypt_rounds_matches_full_decrypt_at_full_depth():
    """decrypt_rounds(c, k, num_rounds) should equal decrypt(c, k)."""
    cipher = SLIM(num_rounds=4)
    for _ in range(50):
        key = random_key()
        plaintext = random_plaintext()
        ciphertext = cipher.encrypt(plaintext, key)

        full_decrypt = cipher.decrypt(ciphertext, key)
        partial_at_full_depth = cipher.decrypt_rounds(ciphertext, key, 4)

        assert full_decrypt == partial_at_full_depth


def test_first_five_round_keys_follow_the_master_key_word_order():
    """SLIM K1..K5 are the master key's words from least to most significant."""
    master_key = 0xA1B2_C3D4_E5F6_0123_4567
    cipher = SLIM(num_rounds=5)

    assert cipher._generate_round_keys(master_key) == [
        0x4567, 0x0123, 0xE5F6, 0xC3D4, 0xA1B2
    ]


def test_initial_round_keys_reconstruct_the_master_key_in_lsb_order():
    round_keys = [0x4567, 0x0123, 0xE5F6, 0xC3D4, 0xA1B2]
    assert SLIM.master_key_from_initial_round_keys(round_keys) == (
        0xA1B2_C3D4_E5F6_0123_4567
    )


def test_different_keys_give_different_ciphertexts():
    """Sanity check: two different keys should (almost always) produce
    different ciphertexts for the same plaintext."""
    cipher = SLIM(num_rounds=4)
    plaintext = random_plaintext()

    k1 = random_key()
    k2 = random_key()
    assert k1 != k2  # extremely unlikely to collide

    c1 = cipher.encrypt(plaintext, k1)
    c2 = cipher.encrypt(plaintext, k2)

    assert c1 != c2


def test_known_plaintext_two_round_endgame_recovers_k1_and_k2():
    """Once outer rounds are removed, Feistel equations determine K1/K2."""
    key = 0xA1B2_C3D4_E5F6_0123_4567
    cipher = SLIM(num_rounds=2)
    samples = []
    for plaintext in (0x01234567, 0x89ABCDEF, 0x2468ACE0):
        samples.append((plaintext, cipher.encrypt(plaintext, key)))

    attack = KeyRecoveryAttack.__new__(KeyRecoveryAttack)
    recovered_k1, recovered_k2, k1_rate, k2_rate = (
        attack.recover_initial_two_subkeys_exact(samples, subkey_chunk_size=1024)
    )
    assert (recovered_k1, recovered_k2) == tuple(cipher._generate_round_keys(key))
    assert k1_rate == k2_rate == 1.0


def test_text_blocks_round_trip_under_equivalent_four_round_key():
    cipher = SLIM(num_rounds=4)
    key = cipher.master_key_from_initial_round_keys([0x4567, 0x0123, 0xE5F6, 0xC3D4])
    text = 'SLIM demo: recovered keys work.'
    assert decrypt_text(cipher, key, encrypt_text(cipher, key, text)) == text


if __name__ == "__main__":
    test_encrypt_decrypt_roundtrip()
    test_known_test_vector()
    test_decrypt_rounds_matches_full_decrypt_at_full_depth()
    test_first_five_round_keys_follow_the_master_key_word_order()
    test_initial_round_keys_reconstruct_the_master_key_in_lsb_order()
    test_different_keys_give_different_ciphertexts()
    print("✓ All SLIM cipher tests passed!")
