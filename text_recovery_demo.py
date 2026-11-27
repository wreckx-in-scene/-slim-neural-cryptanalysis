"""Demonstrate post-recovery decryption for verified 4-round SLIM round keys.

This is intentionally a *post-key-recovery* demonstration.  It loads the
round keys recovered by the chosen-plaintext attack, constructs their
equivalent four-round key, and decrypts a short UTF-8 message.  It is not a
ciphertext-only text attack.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from cipher.slim import SLIM


def pack_text(text: str) -> list[int]:
    """Length-prefix UTF-8 text and split it into 32-bit big-endian blocks."""
    raw = text.encode('utf-8')
    payload = len(raw).to_bytes(4, 'big') + raw
    payload += b'\x00' * ((-len(payload)) % 4)
    return [int.from_bytes(payload[index:index + 4], 'big')
            for index in range(0, len(payload), 4)]


def unpack_text(blocks: list[int]) -> str:
    raw = b''.join(block.to_bytes(4, 'big') for block in blocks)
    size = int.from_bytes(raw[:4], 'big')
    return raw[4:4 + size].decode('utf-8')


def encrypt_text(cipher: SLIM, key: int, text: str) -> list[int]:
    return [cipher.encrypt(block, key) for block in pack_text(text)]


def decrypt_text(cipher: SLIM, key: int, ciphertext_blocks: list[int]) -> str:
    return unpack_text([cipher.decrypt(block, key) for block in ciphertext_blocks])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--recovery-record', default=(
        'results/key_recovery/slim_r4_pairs16_llr_beam4-1-3-16-2-1_seed20261127.json'
    ))
    parser.add_argument('--message', default='Recovered keys decrypt this four-round SLIM message.')
    parser.add_argument('--output', default='results/text_recovery_demo.json')
    args = parser.parse_args()

    record = json.loads(Path(args.recovery_record).read_text(encoding='utf-8'))
    if not record.get('all_round_keys_match') or record.get('rounds') != 4:
        raise ValueError('recovery record must contain a verified 4-round result')
    recovered_keys = record['recovered_round_keys']
    cipher = SLIM(num_rounds=4)
    equivalent_key = cipher.master_key_from_initial_round_keys(recovered_keys)
    ciphertext = encrypt_text(cipher, equivalent_key, args.message)
    recovered_text = decrypt_text(cipher, equivalent_key, ciphertext)
    if recovered_text != args.message:
        raise AssertionError('post-recovery text decryption did not round-trip')

    result = {
        'schema_version': 1,
        'kind': 'post-key-recovery four-round text-decryption demonstration',
        'recovery_record': args.recovery_record,
        'rounds': 4,
        'recovered_round_keys': recovered_keys,
        'plaintext': args.message,
        'ciphertext_blocks_hex': [f'{block:08X}' for block in ciphertext],
        'decrypted_text': recovered_text,
        'verified': True,
        'limitation': ('Uses a verified chosen-plaintext 4-round recovery result; '
                       'not ciphertext-only or full SLIM decryption.'),
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print('Verified post-recovery decryption:')
    print(recovered_text)
    print(f'Persisted demonstration: {output}')


if __name__ == '__main__':
    main()
