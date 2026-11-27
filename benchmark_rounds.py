"""Evaluate the saved reduced-round neural distinguishers on held-out splits."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from classical_baseline import roc_auc
from models.distinguisher import NeuralDistinguisher


EXPERIMENTS = [
    (1, 'saved_models/experiments/slim32_80_r1_seed20261201.pth',
     'datasets/experiments/inner_r1/slim32_80_r1_seed20261201_test.npz'),
    (2, 'saved_models/experiments/slim32_80_r2_seed20261202.pth',
     'datasets/experiments/inner_r2/slim32_80_r2_seed20261202_test.npz'),
    (3, 'saved_models/experiments/slim32_80_r3_seed20261203.pth',
     'datasets/experiments/inner_r3/slim32_80_r3_seed20261203_test.npz'),
    (4, 'saved_models/best_distinguisher.pth',
     'datasets/experiments/slim32_80_r4_seed20261124_test.npz'),
    (5, 'saved_models/experiments/slim32_80_r5_seed20261125.pth',
     'datasets/experiments/slim32_80_r5_seed20261125_test.npz'),
]


def evaluate(model_path: str, test_path: str) -> dict:
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    checkpoint = torch.load(model_path, map_location=device)
    model = NeuralDistinguisher(num_filters=32, num_residual_blocks=10, word_size=16)
    model.load_state_dict(checkpoint['model_state_dict'])
    model.to(device).eval()
    with np.load(test_path) as data:
        X, y = data['X'], data['y']
    batches = []
    with torch.no_grad():
        for start in range(0, len(X), 2048):
            batches.append(model(torch.from_numpy(X[start:start + 2048]).to(device))
                           .squeeze(1).cpu().numpy())
    scores = np.concatenate(batches)
    pred = (scores >= 0.5).astype(np.float32)
    return {
        'test_samples': int(len(y)),
        'accuracy': float((pred == y).mean()),
        'roc_auc': roc_auc(scores, y),
        'true_positive_rate': float(pred[y == 1].mean()),
        'true_negative_rate': float(1 - pred[y == 0].mean()),
    }


def main() -> None:
    report = {'schema_version': 1, 'kind': 'held-out neural-distinguisher round sweep',
              'results': []}
    for rounds, model, test in EXPERIMENTS:
        metrics = evaluate(model, test)
        metrics.update({'rounds': rounds, 'model_path': model, 'test_path': test})
        report['results'].append(metrics)
        print(f"r{rounds}: accuracy={metrics['accuracy']:.4f}, auc={metrics['roc_auc']:.4f}")
    output = Path('results/round_sweep_r1_r5.json')
    output.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(f'Persisted round sweep: {output}')


if __name__ == '__main__':
    main()
