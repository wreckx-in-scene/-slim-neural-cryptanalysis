"""
Loads real-world English text and converts it to/from SLIM's 32-bit block
format, so the key-recovery demo can decrypt meaningful text instead of
random hex blocks.
"""

import os
import numpy as np


class TextBlockCodec:
    """
    Converts text <-> a list of 32-bit integer blocks (4 bytes each),
    the format SLIM.encrypt / SLIM.decrypt expect.
    """

    def __init__(self, pad_byte=0x00):
        self.pad_byte = pad_byte

    def text_to_blocks(self, text: str):
        """
        Convert a string into a list of 32-bit ints.
        Pads the final block with pad_byte if the text length
        isn't a multiple of 4 bytes.
        """
        data = text.encode('utf-8')

        remainder = len(data) % 4
        if remainder != 0:
            data += bytes([self.pad_byte]) * (4 - remainder)

        blocks = []
        for i in range(0, len(data), 4):
            chunk = data[i:i + 4]
            block = int.from_bytes(chunk, byteorder='big')
            blocks.append(block)

        return blocks

    def blocks_to_text(self, blocks, strip_padding=True):
        """
        Convert a list of 32-bit ints back into a string.
        If strip_padding, trailing pad_byte bytes are removed before decoding
        (so decryption output doesn't show trailing null characters).
        """
        data = b''.join(
            block.to_bytes(4, byteorder='big') for block in blocks
        )

        if strip_padding:
            data = data.rstrip(bytes([self.pad_byte]))

        return data.decode('utf-8', errors='replace')


def load_text_dataset(path, max_chars=None):
    """
    Load raw text from a local file (downloaded from Hugging Face / Kaggle
    ahead of time). Returns a single string.

    Example:
        # after downloading e.g. tiny_shakespeare / wikitext-2 as a .txt file
        text = load_text_dataset('datasets/sample_text.txt', max_chars=2000)
    """
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"No text file at {path}. Download a small text dataset "
            f"(e.g. tiny_shakespeare or wikitext-2 from Hugging Face) "
            f"and save it there first."
        )

    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
        text = f.read()

    if max_chars is not None:
        text = text[:max_chars]

    return text


# Demo / self-test
if __name__ == "__main__":
    codec = TextBlockCodec()

    sample = "Attack at dawn! The key recovery demo works."
    print(f"Original text: {sample!r}")

    blocks = codec.text_to_blocks(sample)
    print(f"Number of 32-bit blocks: {len(blocks)}")
    print(f"First few blocks: {[hex(b) for b in blocks[:3]]}")

    recovered = codec.blocks_to_text(blocks)
    print(f"Recovered text: {recovered!r}")

    assert recovered == sample, "Round-trip through blocks failed!"
    print("\n✓ Text <-> block round-trip passed!")