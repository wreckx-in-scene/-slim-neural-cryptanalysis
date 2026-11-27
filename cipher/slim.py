"""
SLIM Cipher Implementation (Simplified version for Neural Cryptanalysis)
Based on: "SLIM: A Lightweight Block Cipher for IoT" (Aboshosha et al., 2020)
"""

import numpy as np

# PRESENT S-box used in SLIM
SBOX = [0xC, 0x5, 0x6, 0xB, 0x9, 0x0, 0xA, 0xD,
        0x3, 0xE, 0xF, 0x8, 0x4, 0x7, 0x1, 0x2]

# Inverse S-box for decryption
INV_SBOX = [0x5, 0xE, 0xF, 0x8, 0xC, 0x1, 0x2, 0xD,
            0xB, 0x4, 0x6, 0x3, 0x0, 0x7, 0x9, 0xA]

# SLIM's key-schedule S-box.  It is distinct from the data-path S-box above.
# Source: Table 10 in Sugio et al. (2024), which reconstructs the schedule
# from the designers' published test vectors.
KEY_SBOX = [0x0, 0x8, 0x6, 0xD, 0x5, 0xF, 0x7, 0xC,
            0x4, 0xE, 0x2, 0x3, 0x9, 0x1, 0xB, 0xA]

# SLIM P-box (0-indexed, subtract 1 from paper's 1-indexed version)
PBOX = [7, 13, 1, 8, 11, 14, 2, 5, 4, 10, 15, 0, 3, 6, 9, 12]

# Inverse P-box for decryption
INV_PBOX = [11, 2, 6, 12, 8, 7, 13, 0, 3, 14, 9, 4, 15, 1, 5, 10]


class SLIM:
    """
    SLIM Cipher - Simplified implementation for cryptanalysis research
    Block size: 32 bits
    Key size: 80 bits
    Rounds: Configurable (default 4 for experiments)
    """

    def __init__(self, num_rounds=4):
        """
        Initialize SLIM cipher

        Args:
            num_rounds (int): Number of rounds (default 4 for reduced-round analysis)
        """
        self.num_rounds = num_rounds
        self.block_size = 32  # bits
        self.key_size = 80  # bits

    def _apply_sbox(self, nibble):
        """Apply S-box to a 4-bit nibble"""
        return SBOX[nibble & 0xF]

    def _apply_inv_sbox(self, nibble):
        """Apply inverse S-box to a 4-bit nibble"""
        return INV_SBOX[nibble & 0xF]

    def _substitution_layer(self, data, inverse=False):
        """
        Apply substitution layer (4 S-boxes in parallel)

        Args:
            data (int): 16-bit input
            inverse (bool): Use inverse S-box if True

        Returns:
            int: 16-bit output after substitution
        """
        result = 0
        sbox = INV_SBOX if inverse else SBOX

        for i in range(4):  # 4 nibbles in 16 bits
            nibble = (data >> (i * 4)) & 0xF
            result |= (sbox[nibble] << (i * 4))

        return result

    def _permutation_layer(self, data, inverse=False):
        """
        Apply permutation layer

        Args:
            data (int): 16-bit input
            inverse (bool): Use inverse P-box if True

        Returns:
            int: 16-bit output after permutation
        """
        result = 0
        pbox = INV_PBOX if inverse else PBOX

        for i in range(16):
            if data & (1 << i):
                result |= (1 << pbox[i])

        return result

    @staticmethod
    def _rotl16(value, amount):
        """Circular left rotation of a 16-bit value."""
        amount %= 16
        value &= 0xFFFF
        return ((value << amount) | (value >> (16 - amount))) & 0xFFFF

    @staticmethod
    def _read_circular_word(value, start_nibble):
        """Read four nibbles from a 40-bit register, wrapping at its end."""
        word = 0
        for offset in range(4):
            nibble_index = (start_nibble + offset) % 10
            nibble = (value >> (4 * nibble_index)) & 0xF
            word |= nibble << (4 * offset)
        return word

    @staticmethod
    def _write_circular_word(value, start_nibble, word):
        """Replace four nibbles in a 40-bit register, wrapping at its end."""
        for offset in range(4):
            nibble_index = (start_nibble + offset) % 10
            shift = 4 * nibble_index
            value &= ~(0xF << shift)
            value |= ((word >> (4 * offset)) & 0xF) << shift
        return value & ((1 << 40) - 1)

    @staticmethod
    def _apply_key_sbox(data):
        """Apply SLIM's key-schedule S-box to four nibbles in parallel."""
        result = 0
        for i in range(4):
            result |= KEY_SBOX[(data >> (4 * i)) & 0xF] << (4 * i)
        return result

    def _generate_round_keys(self, master_key):
        """
        Generate round keys from master key

        Args:
            master_key (int): 80-bit master key

        Returns:
            list: List of 16-bit round keys
        """
        if not 0 <= master_key < (1 << self.key_size):
            raise ValueError("master_key must be an unsigned 80-bit integer")

        round_keys = []

        # The first five subkeys are the master key's consecutive least-
        # significant 16-bit words: K1 occupies bits 0..15, then K2, etc.
        for i in range(min(5, self.num_rounds)):
            round_keys.append((master_key >> (i * 16)) & 0xFFFF)

        # Real SLIM-32/80 key schedule for K6 onward.  The 80-bit key is
        # separated into 40-bit MSB/LSB registers.  Each step operates on a
        # 16-bit (four-nibble) window; the window advances by four nibbles and
        # wraps around the 10-nibble registers.
        #
        #   t = S'(rotl2(LSB_window) XOR MSB_window)
        #   Ki = rotl3(MSB_window) XOR t
        #
        # The generated Ki and t replace their corresponding windows before
        # the next step.  This is the schedule reconstructed from the official
        # test vectors by later SLIM cryptanalysis literature.
        if self.num_rounds > 5:
            key_msb = (master_key >> 40) & ((1 << 40) - 1)
            key_lsb = master_key & ((1 << 40) - 1)

            for round_index in range(5, self.num_rounds):
                start_nibble = (4 * (round_index - 5)) % 10
                msb_word = self._read_circular_word(key_msb, start_nibble)
                lsb_word = self._read_circular_word(key_lsb, start_nibble)

                transformed_lsb = self._apply_key_sbox(
                    self._rotl16(lsb_word, 2) ^ msb_word
                )
                round_key = self._rotl16(msb_word, 3) ^ transformed_lsb

                key_msb = self._write_circular_word(
                    key_msb, start_nibble, round_key
                )
                key_lsb = self._write_circular_word(
                    key_lsb, start_nibble, transformed_lsb
                )
                round_keys.append(round_key)

        return round_keys

    @staticmethod
    def master_key_from_initial_round_keys(round_keys):
        """
        Reconstruct an 80-bit master-key candidate from K1..K5.

        SLIM stores K1 in bits 0..15 of the master key, K2 in bits 16..31,
        and so on. Fewer than five keys do not determine the full master key;
        missing words are set to zero only to form a candidate that is
        equivalent for the recovered number of rounds.
        """
        if len(round_keys) > 5:
            raise ValueError("provide at most the first five SLIM round keys")

        master_key = 0
        for index, round_key in enumerate(round_keys):
            if not 0 <= round_key <= 0xFFFF:
                raise ValueError("round keys must be unsigned 16-bit integers")
            master_key |= round_key << (16 * index)
        return master_key

    def _round_function(self, right_half, round_key):
        """
        SLIM round function: F(R, K) = P(S(K ⊕ R))

        Args:
            right_half (int): 16-bit right half
            round_key (int): 16-bit round key

        Returns:
            int: 16-bit output
        """
        # XOR with round key
        temp = right_half ^ round_key

        # Apply S-box layer
        temp = self._substitution_layer(temp)

        # Apply P-box layer
        temp = self._permutation_layer(temp)

        return temp

    def encrypt(self, plaintext, key):
        """
        Encrypt plaintext using SLIM cipher

        Args:
            plaintext (int): 32-bit plaintext
            key (int): 80-bit key

        Returns:
            int: 32-bit ciphertext
        """
        # Generate round keys
        round_keys = self._generate_round_keys(key)

        # Split plaintext into left and right halves (16 bits each)
        left = (plaintext >> 16) & 0xFFFF
        right = plaintext & 0xFFFF

        # Perform encryption rounds
        for i in range(self.num_rounds):
            # Feistel structure
            new_left = right
            new_right = left ^ self._round_function(right, round_keys[i])

            left = new_left
            right = new_right

        # Combine halves to form ciphertext
        ciphertext = (left << 16) | right

        return ciphertext

    def decrypt(self, ciphertext, key):
        """
        Decrypt ciphertext using SLIM cipher

        Args:
            ciphertext (int): 32-bit ciphertext
            key (int): 80-bit key

        Returns:
            int: 32-bit plaintext
        """
        # Generate round keys
        round_keys = self._generate_round_keys(key)

        # Split ciphertext into left and right halves
        left = (ciphertext >> 16) & 0xFFFF
        right = ciphertext & 0xFFFF

        # Perform decryption rounds (reverse order)
        for i in range(self.num_rounds - 1, -1, -1):
            # Reverse Feistel structure
            new_right = left
            new_left = right ^ self._round_function(left, round_keys[i])

            left = new_left
            right = new_right

        # Combine halves to form plaintext
        plaintext = (left << 16) | right

        return plaintext

    def decrypt_rounds(self, ciphertext, key, num_rounds_to_decrypt):
        """
        Partially decrypt ciphertext for specified number of rounds
        Useful for analyzing intermediate round outputs

        Args:
            ciphertext (int): 32-bit ciphertext
            key (int): 80-bit key
            num_rounds_to_decrypt (int): Number of rounds to decrypt

        Returns:
            int: 32-bit intermediate state
        """
        # Generate round keys
        round_keys = self._generate_round_keys(key)

        # Split ciphertext
        left = (ciphertext >> 16) & 0xFFFF
        right = ciphertext & 0xFFFF

        # Decrypt specified rounds
        for i in range(self.num_rounds - 1,
                       self.num_rounds - num_rounds_to_decrypt - 1, -1):
            new_right = left
            new_left = right ^ self._round_function(left, round_keys[i])

            left = new_left
            right = new_right

        return (left << 16) | right


# Utility functions
def int_to_binary_array(value, bits=32):
    """Convert integer to binary array"""
    return np.array([int(b) for b in format(value, f'0{bits}b')], dtype=np.uint8)


def binary_array_to_int(arr):
    """Convert binary array to integer"""
    return int(''.join(str(b) for b in arr), 2)


def random_plaintext():
    """Generate random 32-bit plaintext"""
    return np.random.randint(0, 2 ** 32, dtype=np.uint64)


def random_key():
    """Generate random 80-bit key"""
    return np.random.randint(0, 2 ** 80, dtype=object)


# Test function
if __name__ == "__main__":
    print("Testing SLIM Cipher Implementation")
    print("=" * 50)

    # Initialize cipher with 4 rounds
    cipher = SLIM(num_rounds=4)

    # Test encryption/decryption
    plaintext = 0x12345678
    key = 0x0123456789ABCDEF0123

    print(f"Plaintext:  {plaintext:08X}")
    print(f"Key:        {key:020X}")

    ciphertext = cipher.encrypt(plaintext, key)
    print(f"Ciphertext: {ciphertext:08X}")

    decrypted = cipher.decrypt(ciphertext, key)
    print(f"Decrypted:  {decrypted:08X}")

    print(f"\nEncryption/Decryption {'✓ PASSED' if plaintext == decrypted else '✗ FAILED'}")

    # Test with differential pair
    print("\n" + "=" * 50)
    print("Testing Differential Pair")
    input_diff = 0x00400000  # Input difference

    p1 = random_plaintext()
    p2 = p1 ^ input_diff

    c1 = cipher.encrypt(p1, key)
    c2 = cipher.encrypt(p2, key)

    output_diff = c1 ^ c2

    print(f"Plaintext 1:    {p1:08X}")
    print(f"Plaintext 2:    {p2:08X}")
    print(f"Input Diff:     {input_diff:08X}")
    print(f"Ciphertext 1:   {c1:08X}")
    print(f"Ciphertext 2:   {c2:08X}")
    print(f"Output Diff:    {output_diff:08X}")
