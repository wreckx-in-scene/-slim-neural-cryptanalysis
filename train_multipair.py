"""Train a reproducible same-key multi-pair inner distinguisher."""

import argparse
from pathlib import Path

import torch
from torch.utils.data import DataLoader, TensorDataset

from data.generator import DataGenerator
from data.multipair import generate_multipair_dataset
from models.multipair_distinguisher import MultiPairNeuralDistinguisher
from train import Trainer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rounds', type=int, default=1)
    parser.add_argument('--pairs-per-sample', type=int, default=8)
    parser.add_argument('--train-samples', type=int, default=10000)
    parser.add_argument('--validation-samples', type=int, default=2500)
    parser.add_argument('--epochs', type=int, default=10)
    parser.add_argument('--seed', type=int, default=20261301)
    args = parser.parse_args()

    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    generator = DataGenerator(num_rounds=args.rounds, input_diff=0x00400000,
                              seed=args.seed)
    X_train, y_train = generate_multipair_dataset(
        generator, args.train_samples, args.pairs_per_sample
    )
    X_val, y_val = generate_multipair_dataset(
        generator, args.validation_samples, args.pairs_per_sample
    )
    train_loader = DataLoader(
        TensorDataset(torch.FloatTensor(X_train), torch.FloatTensor(y_train)),
        batch_size=256, shuffle=True, num_workers=0,
    )
    val_loader = DataLoader(
        TensorDataset(torch.FloatTensor(X_val), torch.FloatTensor(y_val)),
        batch_size=256, shuffle=False, num_workers=0,
    )
    model = MultiPairNeuralDistinguisher(
        pairs_per_sample=args.pairs_per_sample, num_residual_blocks=5
    )
    output_path = Path('saved_models/experiments') / (
        f'multipair_r{args.rounds}_p{args.pairs_per_sample}_seed{args.seed}.pth'
    )
    trainer = Trainer(model=model, device=device, learning_rate=0.001)
    trainer.train(
        train_loader, val_loader, num_epochs=args.epochs, save_path=str(output_path),
        target_val_acc=0.999,
        run_metadata={
            'rounds': args.rounds,
            'pairs_per_sample': args.pairs_per_sample,
            'experiment_seed': args.seed,
            'input_difference': '0x00400000',
            'model': 'MultiPairNeuralDistinguisher',
        },
    )


if __name__ == '__main__':
    main()
