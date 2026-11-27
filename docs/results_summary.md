# Current results and honest conclusion

## What is complete

The repository now has a reproducible four-round neural-distinguisher
benchmark for SLIM-32/80. Training, validation and test sets use disjoint
master-key pools, fixed seeds and stored metadata. The automated test suite
checks cipher round trips, direct initial-key-word ordering and split isolation.

The held-out four-round result is:

| Metric | Result |
| --- | ---: |
| Training / validation / test pairs | 20,000 / 5,000 / 5,000 |
| Best validation accuracy | 98.08% |
| Held-out accuracy | 97.50% |
| Held-out ROC-AUC | 0.9927 |
| Held-out true-positive / true-negative rate | 98.76% / 96.24% |

## Neural versus classical comparison

On exactly the same held-out r4 test split, a transparent classical baseline
that uses only the eight nibbles of `C1 XOR C2` reached 83.12% accuracy and
0.9094 ROC-AUC. The neural network reached 97.50% and 0.9927 respectively.
The baseline is a deliberately simple independent-nibble likelihood model, not
an optimal hand-derived differential trail, so this is a fair implementation
baseline rather than a publishable claim that neural methods beat every
classical SLIM attack.

## Round sweep

| Rounds | Held-out accuracy | Held-out ROC-AUC |
| ---: | ---: | ---: |
| 1 | 100.00% | 1.0000 |
| 2 | 99.88% | 1.0000 |
| 3 | 99.84% | 1.0000 |
| 4 | 97.50% | 0.9927 |
| 5 | 51.64% | 0.5317 |

These are independently held-out scores for separately trained models. The r5
model used a deliberately bounded 10,000/2,500/2,500 split and ten CPU epochs
(the prior rows use their stored experiment configurations), so it is a
measured low-budget boundary rather than a like-for-like scaling conclusion.
At this budget, the signal collapses to near chance at r5. Nothing here should
be extrapolated to full 32-round SLIM.

## Key-ranking results

All ranking tests use a chosen-plaintext differential and exhaustively score
all 65,536 candidates for the indicated 16-bit round subkey.

| Experiment | Result | Meaning |
| --- | --- | --- |
| 4-round pilot, 16 pairs | K4 rank 1; K3 rank 15 | Strong final-round signal; greedy peeling fails at K3. |
| 4-round pilot, 64 pairs, LLR score | K4 rank 1; K3 rank 8 | Better aggregation, but K3 needs a wider candidate search. |
| K2 diagnostic, known correct outer keys, 256 pairs | rank 7,494 (single pair) | K2 signal is too weak for recovery. |
| K2 diagnostic, known correct outer keys, 256 pairs | rank 3,425 (8-pair model) | Multi-pair improves rank, but is still insufficient. |

## Wrong-key response calibration

The response profile records the neural score for every possible key error
`guess XOR true_key` over several independent chosen-plaintext structures. It
is the calibration required before using a guided key search rather than a
greedy choice.

| Target key | Structures × pairs | True-key ranks | Mean rank |
| --- | ---: | --- | ---: |
| K4 | 4 × 16 | 2, 1, 1, 1 | 1.25 |
| K3, after oracle K4 peeling | 3 × 16 | 16, 14, 4 | 11.33 |

This supports a beam of about 16 candidates at K3. The original neural K2
diagnostic remains weak, but it is no longer needed in the chosen-plaintext
attack: after K4/K3 are peeled, known plaintext/state equations recover K1 and
K2 exactly.

## Verified four-round round-key recovery

One reproducible chosen-plaintext trial used 16 pairs, LLR scoring, a K4 beam
of one and a K3 beam of sixteen. It recovered the ordered round keys exactly:

| Key | Recovered value | Verified value |
| --- | ---: | ---: |
| K1 | 0xE437 | 0xE437 |
| K2 | 0x9C3C | 0x9C3C |
| K3 | 0x2484 | 0x2484 |
| K4 | 0x0D1C | 0x0D1C |

The true K4 ranked 1 and the true K3 ranked 16; K1/K2 each satisfied all 32
individual known-plaintext/state equations. A separate held-out
plaintext/ciphertext pair verified the recovered four-round equivalent key.
The machine-readable trace is in
`results/key_recovery/slim_r4_pairs16_llr_beam4-1-3-16-2-1_seed20261127.json`.

## Conclusion to present

This is **not a break of full SLIM** and not complete 80-bit master-key
recovery. It is a reproducible reduced-round study with verified four-round
round-key recovery, plus a measured five-round distinguishing failure boundary
under the current budget. Four recovered round keys do not uniquely identify
SLIM's 80-bit master key because K5 remains unused.

The defensible next research step is a wrong-key response profile plus guided
search, followed by repeated trials. Do not describe ciphertext-only plaintext
recovery from English text as an objective: modern block ciphers are designed
to prevent it; the meaningful experimental endpoint is verified recovery of a
reduced-round key using chosen plaintext pairs.
