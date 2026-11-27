# Neural Cryptanalysis of Reduced-Round SLIM

> A reproducible study of neural distinguishers and chosen-plaintext key recovery for reduced-round **SLIM-32/80**.

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-neural%20distinguisher-EE4C2C?logo=pytorch&logoColor=white)
![Scope](https://img.shields.io/badge/scope-reduced--round%20SLIM-28558B)
![Tests](https://img.shields.io/badge/tests-11%20passed-2D7A3E)

**Authors:** Amogh Dandotiya (1062) and Anshu Kumar (1067)<br>
**Guide:** Prof. S K Hafizul Islam<br>
**Institute:** IIIT Kalyani

## What this project demonstrates

This project turns an early classifier demonstration into an auditable reduced-round cryptanalysis pipeline:

```mermaid
flowchart LR
    A[Chosen plaintext pairs] --> B[Key-disjoint datasets]
    B --> C[Residual CNN distinguisher]
    C --> D[Rank K4 and K3]
    D --> E[Solve K1 and K2]
    E --> F[Verify on a held-out pair]
    F --> G[Decrypt a short message]
```

The result is a verified **four-round equivalent-key recovery** under a chosen-plaintext setting, backed by fixed seeds, stored JSON records, benchmark plots, and automated tests.

## Headline results

| Experiment | Result | Evidence |
| --- | ---: | --- |
| Four-round neural distinguisher | **97.50%** held-out accuracy | Key-disjoint test split, 5,000 pairs |
| Four-round ROC-AUC | **0.9927** | ROC curve and confusion matrix |
| Classical difference-only baseline | **83.12%** accuracy, 0.9094 AUC | Same held-out r4 split |
| Round sweep | r1–r4 strong; **r5 = 51.64%** | Saved r1–r5 benchmark JSON |
| Chosen-plaintext recovery | **K1–K4 recovered exactly** | 16 pairs, LLR scoring, held-out verification |
| Test suite | **11 passed** | Cipher, split, recovery, and text round-trip checks |

### Recovered four-round keys

| Key | Recovered value | Verification |
| --- | ---: | --- |
| K1 | `0xE437` | Match |
| K2 | `0x9C3C` | Match |
| K3 | `0x2484` | Match |
| K4 | `0x0D1C` | Match |

The successful run uses 16 chosen plaintext pairs, retains one K4 candidate and a beam of 16 K3 candidates, then solves K1/K2 through known plaintext/state equations. A separate plaintext/ciphertext pair verifies the recovered four-round equivalent key.

## Research scope

> This repository **does not claim to break full 32-round SLIM** or recover its unique 80-bit master key.

The attack targets four reduced SLIM rounds and assumes chosen plaintext pairs with a fixed XOR difference (`0x00400000`). Four recovered 16-bit round keys do not uniquely determine the full 80-bit master key because later schedule words remain unused in the four-round experiment.

The text demonstration performs normal decryption *after* verified key recovery. It is not ciphertext-only recovery of English text.

## Quick start

```powershell
git clone <your-repository-url>
cd SLIM_Neural_Cryptanalyisis
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### Reproduce the core evidence

Run the regression suite:

```powershell
python -m pytest tests -q
```

Compare the neural model against the transparent classical baseline:

```powershell
python classical_baseline.py --train datasets/experiments/slim32_80_r4_seed20261124_train.npz --test datasets/experiments/slim32_80_r4_seed20261124_test.npz
```

Recreate the saved r1–r5 held-out benchmark:

```powershell
python benchmark_rounds.py
```

Run the verified four-round key-recovery experiment:

```powershell
python run_key_recovery.py --pairs 16 --rounds 4 --beam-widths 4:1,3:16,2:1 --score-mode llr --seed 20261127
```

Run post-recovery text decryption:

```powershell
python text_recovery_demo.py
```

Launch the live dashboard:

```powershell
streamlit run web_dashboard.py
```

## Repository guide

| Path | Purpose |
| --- | --- |
| `cipher/slim.py` | SLIM encryption, decryption, reduced-round execution, and key scheduling |
| `data/experiments.py` | Auditable key-disjoint train/validation/test splits |
| `models/distinguisher.py` | Residual-CNN neural distinguisher |
| `train.py` | Reproducible distinguisher training |
| `benchmark_rounds.py` | Held-out r1–r5 evaluation sweep |
| `classical_baseline.py` | Difference-only Naive Bayes baseline |
| `key_recovery.py` | K4/K3 ranking, initial-key solving, and verification |
| `run_key_recovery.py` | Saved end-to-end recovery experiment |
| `text_recovery_demo.py` | Post-recovery message decryption demonstration |
| `tests/` | Automated cipher and attack checks |
| `results/` | Saved JSON records and plots |
| `docs/` | Method notes, result summary, and project log |

## Evidence files

The main claims map directly to machine-readable outputs:

- `results/classical_baseline_r4.json`
- `results/round_sweep_r1_r5.json`
- `results/key_recovery/slim_r4_pairs16_llr_beam4-1-3-16-2-1_seed20261127.json`
- `results/text_recovery_demo.json`

The four-round recovery trace records the configuration, candidate ranks, recovered subkeys, elapsed time, and verification outcome.

## Method in brief

1. Generate positive chosen-plaintext pairs with the fixed input difference and random negative pairs.
2. Keep master-key pools disjoint across training, validation, and held-out test datasets.
3. Train a residual CNN to distinguish real differential pairs from random pairs.
4. Partially decrypt ciphertexts under every 16-bit K4 guess and rank candidates using model scores.
5. Repeat for K3 with a small candidate beam, solve K1/K2 exactly from known plaintext/state equations, and verify the candidate against a separate pair.

## References

- A. Gohr, *Improving Attacks on Round-Reduced Speck32/64 Using Deep Learning*, CRYPTO 2019. [IACR ePrint 2019/037](https://eprint.iacr.org/2019/037)
- S. Aboushosha et al., *SLIM: A Lightweight Block Cipher for Internet of Health Things*, 2020.

## Presentation

The project presentation is available in [`output/presentation/`](output/presentation/). It includes the evaluation curves, recovery trace, terminal evidence, reproducibility protocol, and the scope boundary.
