"""
Training Script for SLIM Neural Distinguisher
Trains the model on generated ciphertext pairs
"""

import argparse

import torch
import torch.nn as nn
import torch.optim as optim
from torch.optim.lr_scheduler import ReduceLROnPlateau
from torch.utils.data import TensorDataset, DataLoader
import numpy as np
import matplotlib.pyplot as plt
from tqdm import tqdm
import os
import sys

# Import our modules
from models.distinguisher import NeuralDistinguisher, count_parameters
from data.generator import DataGenerator
from data.experiments import create_dataset_splits, validate_split_isolation


class Trainer:
    def __init__(self, model, device='cpu', learning_rate=0.001):
        self.model = model.to(device)
        self.device = device
        self.learning_rate = learning_rate

        self.criterion = nn.BCELoss()
        self.optimizer = optim.Adam(model.parameters(), lr=learning_rate)

        self.scheduler = ReduceLROnPlateau(
            self.optimizer,
            mode='max',
            factor=0.5,
            patience=7,
            min_lr=1e-6
        )

        self.history = {
            'train_loss': [],
            'train_acc': [],
            'val_loss': [],
            'val_acc': [],
            'train_tpr': [],
            'train_tnr': [],
            'val_tpr': [],
            'val_tnr': []
        }

    def calculate_metrics(self, predictions, labels):
        predictions = (predictions >= 0.5).float()
        accuracy = (predictions == labels).float().mean().item()

        tp = ((predictions == 1) & (labels == 1)).float().sum().item()
        tn = ((predictions == 0) & (labels == 0)).float().sum().item()
        fp = ((predictions == 1) & (labels == 0)).float().sum().item()
        fn = ((predictions == 0) & (labels == 1)).float().sum().item()

        tpr = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        tnr = tn / (tn + fp) if (tn + fp) > 0 else 0.0

        return {
            'accuracy': accuracy,
            'tpr': tpr,
            'tnr': tnr
        }

    def train_epoch(self, train_loader):
        self.model.train()

        epoch_loss = 0.0
        all_predictions = []
        all_labels = []

        for batch_x, batch_y in tqdm(train_loader, desc="Training", leave=False):
            batch_x = batch_x.to(self.device)
            batch_y = batch_y.to(self.device).unsqueeze(1)

            predictions = self.model(batch_x)
            loss = self.criterion(predictions, batch_y)

            self.optimizer.zero_grad()
            loss.backward()
            self.optimizer.step()

            epoch_loss += loss.item()
            all_predictions.append(predictions.detach().cpu())
            all_labels.append(batch_y.detach().cpu())

        avg_loss = epoch_loss / len(train_loader)
        all_predictions = torch.cat(all_predictions)
        all_labels = torch.cat(all_labels)

        metrics = self.calculate_metrics(all_predictions, all_labels)
        metrics['loss'] = avg_loss

        return metrics

    def validate(self, val_loader):
        self.model.eval()

        epoch_loss = 0.0
        all_predictions = []
        all_labels = []

        with torch.no_grad():
            for batch_x, batch_y in tqdm(val_loader, desc="Validating", leave=False):
                batch_x = batch_x.to(self.device)
                batch_y = batch_y.to(self.device).unsqueeze(1)

                predictions = self.model(batch_x)
                loss = self.criterion(predictions, batch_y)

                epoch_loss += loss.item()
                all_predictions.append(predictions.cpu())
                all_labels.append(batch_y.cpu())

        avg_loss = epoch_loss / len(val_loader)
        all_predictions = torch.cat(all_predictions)
        all_labels = torch.cat(all_labels)

        metrics = self.calculate_metrics(all_predictions, all_labels)
        metrics['loss'] = avg_loss

        return metrics

    def train(self, train_loader, val_loader, num_epochs=50,
              save_path='models/best_model.pth', run_metadata=None,
              target_val_acc=None, early_stopping_patience=None):
        print("\nStarting Training")
        print("=" * 60)
        print(f"Device: {self.device}")
        print(f"Epochs: {num_epochs}")
        print(f"Learning rate: {self.learning_rate}")
        print(f"Model parameters: {count_parameters(self.model):,}")
        print("=" * 60)

        best_val_acc = 0.0
        epochs_without_improvement = 0

        for epoch in range(num_epochs):
            train_metrics = self.train_epoch(train_loader)
            val_metrics = self.validate(val_loader)

            self.history['train_loss'].append(train_metrics['loss'])
            self.history['train_acc'].append(train_metrics['accuracy'])
            self.history['train_tpr'].append(train_metrics['tpr'])
            self.history['train_tnr'].append(train_metrics['tnr'])

            self.history['val_loss'].append(val_metrics['loss'])
            self.history['val_acc'].append(val_metrics['accuracy'])
            self.history['val_tpr'].append(val_metrics['tpr'])
            self.history['val_tnr'].append(val_metrics['tnr'])

            # Step scheduler
            self.scheduler.step(val_metrics['accuracy'])

            current_lr = self.optimizer.param_groups[0]['lr']

            print(f"Epoch {epoch + 1}/{num_epochs}")
            print(f"  Train - Loss: {train_metrics['loss']:.4f}, "
                  f"Acc: {train_metrics['accuracy']:.4f}, "
                  f"TPR: {train_metrics['tpr']:.4f}, "
                  f"TNR: {train_metrics['tnr']:.4f}")
            print(f"  Val   - Loss: {val_metrics['loss']:.4f}, "
                  f"Acc: {val_metrics['accuracy']:.4f}, "
                  f"TPR: {val_metrics['tpr']:.4f}, "
                  f"TNR: {val_metrics['tnr']:.4f}")
            print(f"  LR: {current_lr:.6f}")

            if val_metrics['accuracy'] > best_val_acc:
                best_val_acc = val_metrics['accuracy']
                epochs_without_improvement = 0
                os.makedirs(os.path.dirname(save_path), exist_ok=True)
                torch.save({
                    'epoch': epoch,
                    'model_state_dict': self.model.state_dict(),
                    'optimizer_state_dict': self.optimizer.state_dict(),
                    'val_acc': best_val_acc,
                    'history': self.history,
                    'run_metadata': run_metadata,
                }, save_path)
                print(f"  ✓ Saved best model (acc: {best_val_acc:.4f})")

            print()

            if target_val_acc is not None and best_val_acc >= target_val_acc:
                print(f"Early stop: target validation accuracy "
                      f"{target_val_acc:.4f} reached.")
                break

        print("=" * 60)
        print(f"Training Complete!")
        print(f"Best validation accuracy: {best_val_acc:.4f}")
        print(f"Model saved to: {save_path}")

    def plot_training_history(self, save_path='results/training_history.png'):
        fig, axes = plt.subplots(2, 2, figsize=(12, 10))

        axes[0, 0].plot(self.history['train_loss'], label='Train Loss')
        axes[0, 0].plot(self.history['val_loss'], label='Val Loss')
        axes[0, 0].set_xlabel('Epoch')
        axes[0, 0].set_ylabel('Loss')
        axes[0, 0].set_title('Training and Validation Loss')
        axes[0, 0].legend()
        axes[0, 0].grid(True, alpha=0.3)

        axes[0, 1].plot(self.history['train_acc'], label='Train Acc')
        axes[0, 1].plot(self.history['val_acc'], label='Val Acc')
        axes[0, 1].set_xlabel('Epoch')
        axes[0, 1].set_ylabel('Accuracy')
        axes[0, 1].set_title('Training and Validation Accuracy')
        axes[0, 1].legend()
        axes[0, 1].grid(True, alpha=0.3)

        axes[1, 0].plot(self.history['train_tpr'], label='Train TPR')
        axes[1, 0].plot(self.history['val_tpr'], label='Val TPR')
        axes[1, 0].set_xlabel('Epoch')
        axes[1, 0].set_ylabel('TPR (Sensitivity)')
        axes[1, 0].set_title('True Positive Rate')
        axes[1, 0].legend()
        axes[1, 0].grid(True, alpha=0.3)

        axes[1, 1].plot(self.history['train_tnr'], label='Train TNR')
        axes[1, 1].plot(self.history['val_tnr'], label='Val TNR')
        axes[1, 1].set_xlabel('Epoch')
        axes[1, 1].set_ylabel('TNR (Specificity)')
        axes[1, 1].set_title('True Negative Rate')
        axes[1, 1].legend()
        axes[1, 1].grid(True, alpha=0.3)

        plt.tight_layout()
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"✓ Training history plot saved to: {save_path}")
        plt.close()


def main():
    parser = argparse.ArgumentParser(description='Train a reproducible reduced-round SLIM distinguisher.')
    parser.add_argument('--rounds', type=int, default=4)
    parser.add_argument('--train-samples', type=int, default=20000)
    parser.add_argument('--validation-samples', type=int, default=5000)
    parser.add_argument('--test-samples', type=int, default=5000)
    parser.add_argument('--epochs', type=int, default=20)
    parser.add_argument('--seed', type=int, default=20261124)
    parser.add_argument('--output-model')
    args = parser.parse_args()
    if args.rounds < 1 or args.rounds > 32:
        raise ValueError('--rounds must be in 1..32')
    if min(args.train_samples, args.validation_samples, args.test_samples, args.epochs) <= 0:
        raise ValueError('sample counts and --epochs must be positive')

    CONFIG = {
        'num_rounds': args.rounds,
        'input_diff': 0x00400000,
        # First reproducible CPU baseline. Larger sweeps are configured only
        # after this end-to-end experiment is verified.
        'train_samples': args.train_samples,
        'val_samples': args.validation_samples,
        'test_samples': args.test_samples,
        'num_keys': 50,
        'batch_size': 512,
        'num_epochs': args.epochs,
        'learning_rate': 0.001,
        'num_residual_blocks': 10,
        'num_filters': 32,
        'experiment_seed': args.seed,
    }
    output_model = args.output_model or (
        'saved_models/best_distinguisher.pth' if args.rounds == 4 else
        f"saved_models/experiments/slim32_80_r{args.rounds}_seed{args.seed}.pth"
    )

    print("SLIM Neural Distinguisher - Training")
    print("=" * 60)
    print("Configuration:")
    for key, value in CONFIG.items():
        print(f"  {key}: {value}")
    print("=" * 60)

    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"\nUsing device: {device}")
    if device.type == 'cuda':
        print(f"GPU: {torch.cuda.get_device_name(0)}")

    generator = DataGenerator(
        num_rounds=CONFIG['num_rounds'],
        input_diff=CONFIG['input_diff']
    )

    experiment_paths = create_dataset_splits(
        output_dir='datasets/experiments',
        rounds=CONFIG['num_rounds'],
        input_diff=CONFIG['input_diff'],
        seed=CONFIG['experiment_seed'],
        samples={
            'train': CONFIG['train_samples'],
            'validation': CONFIG['val_samples'],
            'test': CONFIG['test_samples'],
        },
        keys_per_split=CONFIG['num_keys'],
    )
    validate_split_isolation(experiment_paths)
    print("Loading reproducible, key-disjoint training and validation splits...")
    X_train, y_train = generator.load_dataset(str(experiment_paths['train']))
    X_val, y_val = generator.load_dataset(str(experiment_paths['validation']))

    X_train = torch.FloatTensor(X_train)
    y_train = torch.FloatTensor(y_train)
    X_val = torch.FloatTensor(X_val)
    y_val = torch.FloatTensor(y_val)

    train_dataset = TensorDataset(X_train, y_train)
    val_dataset = TensorDataset(X_val, y_val)

    train_loader = DataLoader(
        train_dataset,
        batch_size=CONFIG['batch_size'],
        shuffle=True,
        num_workers=0
    )

    val_loader = DataLoader(
        val_dataset,
        batch_size=CONFIG['batch_size'],
        shuffle=False,
        num_workers=0
    )

    model = NeuralDistinguisher(
        num_filters=CONFIG['num_filters'],
        num_residual_blocks=CONFIG['num_residual_blocks'],
        word_size=16
    )

    print(f"Model created with {count_parameters(model):,} parameters")

    trainer = Trainer(
        model=model,
        device=device,
        learning_rate=CONFIG['learning_rate']
    )

    trainer.train(
        train_loader=train_loader,
        val_loader=val_loader,
        num_epochs=CONFIG['num_epochs'],
        save_path=output_model,
        target_val_acc=0.98,
        run_metadata={
            'experiment_seed': CONFIG['experiment_seed'],
            'rounds': CONFIG['num_rounds'],
            'input_difference': f"0x{CONFIG['input_diff']:08X}",
            'dataset_paths': {name: str(path) for name, path in experiment_paths.items()},
        },
    )

    trainer.plot_training_history(save_path='results/training_history.png')

    print("\n" + "=" * 60)
    print("Training completed successfully!")
    print("=" * 60)


if __name__ == "__main__":
    main()
