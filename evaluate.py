"""
Evaluation Script for SLIM Neural Distinguisher
Tests the trained model and generates detailed analysis
"""

import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import confusion_matrix, classification_report, roc_curve, auc
import os

from models.distinguisher import NeuralDistinguisher
from data.experiments import dataset_paths, validate_split_isolation


class Evaluator:
    """
    Evaluator class for analyzing neural distinguisher performance
    """

    def __init__(self, model, device='cpu'):
        """
        Initialize evaluator

        Args:
            model: Trained NeuralDistinguisher model
            device: 'cuda' or 'cpu'
        """
        self.model = model.to(device)
        self.model.eval()
        self.device = device

    def evaluate(self, X, y, batch_size=512):
        """
        Evaluate model on dataset

        Args:
            X: Input data
            y: Labels
            batch_size: Batch size for evaluation

        Returns:
            dict: Evaluation metrics
        """
        dataset = TensorDataset(torch.FloatTensor(X), torch.FloatTensor(y))
        loader = DataLoader(dataset, batch_size=batch_size, shuffle=False)

        all_predictions = []
        all_scores = []
        all_labels = []

        with torch.no_grad():
            for batch_x, batch_y in loader:
                batch_x = batch_x.to(self.device)

                # Get prediction scores
                scores = self.model(batch_x)
                predictions = (scores >= 0.5).float()

                all_scores.extend(scores.cpu().numpy())
                all_predictions.extend(predictions.cpu().numpy())
                all_labels.extend(batch_y.numpy())

        all_predictions = np.array(all_predictions).flatten()
        all_scores = np.array(all_scores).flatten()
        all_labels = np.array(all_labels).flatten()

        # Calculate metrics
        accuracy = np.mean(all_predictions == all_labels)

        # True Positives, True Negatives, False Positives, False Negatives
        tp = np.sum((all_predictions == 1) & (all_labels == 1))
        tn = np.sum((all_predictions == 0) & (all_labels == 0))
        fp = np.sum((all_predictions == 1) & (all_labels == 0))
        fn = np.sum((all_predictions == 0) & (all_labels == 1))

        tpr = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        tnr = tn / (tn + fp) if (tn + fp) > 0 else 0.0
        fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
        fnr = fn / (fn + tp) if (fn + tp) > 0 else 0.0

        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tpr
        f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0

        return {
            'accuracy': accuracy,
            'tpr': tpr,
            'tnr': tnr,
            'fpr': fpr,
            'fnr': fnr,
            'precision': precision,
            'recall': recall,
            'f1_score': f1_score,
            'predictions': all_predictions,
            'scores': all_scores,
            'labels': all_labels
        }

    def plot_confusion_matrix(self, results, save_path='results/confusion_matrix.png'):
        """
        Plot confusion matrix

        Args:
            results: Results from evaluate()
            save_path: Path to save plot
        """
        cm = confusion_matrix(results['labels'], results['predictions'])

        plt.figure(figsize=(8, 6))
        sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
                    xticklabels=['Random', 'Real'],
                    yticklabels=['Random', 'Real'])
        plt.title('Confusion Matrix', fontsize=14, fontweight='bold')
        plt.ylabel('True Label', fontsize=12)
        plt.xlabel('Predicted Label', fontsize=12)

        # Add percentages
        total = np.sum(cm)
        for i in range(2):
            for j in range(2):
                percentage = cm[i, j] / total * 100
                plt.text(j + 0.5, i + 0.7, f'({percentage:.1f}%)',
                         ha='center', va='center', fontsize=10, color='gray')

        plt.tight_layout()
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"✓ Confusion matrix saved to: {save_path}")
        plt.close()

    def plot_roc_curve(self, results, save_path='results/roc_curve.png'):
        """
        Plot ROC curve

        Args:
            results: Results from evaluate()
            save_path: Path to save plot
        """
        fpr, tpr, thresholds = roc_curve(results['labels'], results['scores'])
        roc_auc = auc(fpr, tpr)

        plt.figure(figsize=(8, 6))
        plt.plot(fpr, tpr, color='darkorange', lw=2,
                 label=f'ROC curve (AUC = {roc_auc:.3f})')
        plt.plot([0, 1], [0, 1], color='navy', lw=2, linestyle='--',
                 label='Random Classifier')
        plt.xlim([0.0, 1.0])
        plt.ylim([0.0, 1.05])
        plt.xlabel('False Positive Rate', fontsize=12)
        plt.ylabel('True Positive Rate', fontsize=12)
        plt.title('ROC Curve', fontsize=14, fontweight='bold')
        plt.legend(loc="lower right", fontsize=10)
        plt.grid(True, alpha=0.3)
        plt.tight_layout()

        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"✓ ROC curve saved to: {save_path}")
        plt.close()

        return roc_auc

    def plot_score_distribution(self, results, save_path='results/score_distribution.png'):
        """
        Plot distribution of prediction scores

        Args:
            results: Results from evaluate()
            save_path: Path to save plot
        """
        real_scores = results['scores'][results['labels'] == 1]
        random_scores = results['scores'][results['labels'] == 0]

        plt.figure(figsize=(10, 6))

        plt.hist(random_scores, bins=50, alpha=0.6, label='Random Pairs',
                 color='blue', density=True)
        plt.hist(real_scores, bins=50, alpha=0.6, label='Real Pairs',
                 color='red', density=True)

        plt.axvline(x=0.5, color='black', linestyle='--', linewidth=2,
                    label='Decision Threshold (0.5)')

        plt.xlabel('Prediction Score', fontsize=12)
        plt.ylabel('Density', fontsize=12)
        plt.title('Distribution of Prediction Scores', fontsize=14, fontweight='bold')
        plt.legend(fontsize=10)
        plt.grid(True, alpha=0.3)
        plt.tight_layout()

        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"✓ Score distribution saved to: {save_path}")
        plt.close()

    def analyze_high_confidence_predictions(self, results, threshold=0.9):
        """
        Analyze high-confidence predictions

        Args:
            results: Results from evaluate()
            threshold: Confidence threshold

        Returns:
            dict: Analysis of high-confidence predictions
        """
        high_conf_real = (results['scores'] >= threshold) & (results['labels'] == 1)
        high_conf_random = (results['scores'] <= (1 - threshold)) & (results['labels'] == 0)

        num_high_conf_real = np.sum(high_conf_real)
        num_high_conf_random = np.sum(high_conf_random)

        total_real = np.sum(results['labels'] == 1)
        total_random = np.sum(results['labels'] == 0)

        return {
            'threshold': threshold,
            'high_conf_real_count': num_high_conf_real,
            'high_conf_real_percent': num_high_conf_real / total_real * 100,
            'high_conf_random_count': num_high_conf_random,
            'high_conf_random_percent': num_high_conf_random / total_random * 100,
            'total_high_conf': num_high_conf_real + num_high_conf_random,
            'total_high_conf_percent': (num_high_conf_real + num_high_conf_random) / len(results['labels']) * 100
        }

    def generate_report(self, results, save_path='results/evaluation_report.txt'):
        """
        Generate comprehensive evaluation report

        Args:
            results: Results from evaluate()
            save_path: Path to save report
        """
        report = []
        report.append("=" * 60)
        report.append("SLIM NEURAL DISTINGUISHER - EVALUATION REPORT")
        report.append("=" * 60)
        report.append("")

        report.append("Overall Performance:")
        report.append("-" * 60)
        report.append(f"Accuracy:           {results['accuracy']:.4f} ({results['accuracy'] * 100:.2f}%)")
        report.append(f"Precision:          {results['precision']:.4f}")
        report.append(f"Recall (TPR):       {results['recall']:.4f}")
        report.append(f"F1 Score:           {results['f1_score']:.4f}")
        report.append("")

        report.append("Detailed Metrics:")
        report.append("-" * 60)
        report.append(f"True Positive Rate (TPR):  {results['tpr']:.4f} - Real pairs correctly identified")
        report.append(f"True Negative Rate (TNR):  {results['tnr']:.4f} - Random pairs correctly identified")
        report.append(f"False Positive Rate (FPR): {results['fpr']:.4f} - Random pairs misclassified as real")
        report.append(f"False Negative Rate (FNR): {results['fnr']:.4f} - Real pairs misclassified as random")
        report.append("")

        # High confidence analysis
        high_conf_90 = self.analyze_high_confidence_predictions(results, threshold=0.9)
        high_conf_95 = self.analyze_high_confidence_predictions(results, threshold=0.95)

        report.append("High Confidence Predictions:")
        report.append("-" * 60)
        report.append(f"Score >= 0.9 (High confidence 'Real'):")
        report.append(f"  Count: {high_conf_90['high_conf_real_count']}")
        report.append(f"  Percentage: {high_conf_90['high_conf_real_percent']:.2f}% of all real pairs")
        report.append("")
        report.append(f"Score <= 0.1 (High confidence 'Random'):")
        report.append(f"  Count: {high_conf_90['high_conf_random_count']}")
        report.append(f"  Percentage: {high_conf_90['high_conf_random_percent']:.2f}% of all random pairs")
        report.append("")

        report.append(f"Score >= 0.95 (Very high confidence 'Real'):")
        report.append(f"  Count: {high_conf_95['high_conf_real_count']}")
        report.append(f"  Percentage: {high_conf_95['high_conf_real_percent']:.2f}% of all real pairs")
        report.append("")

        report.append("=" * 60)

        # Print to console
        report_text = "\n".join(report)
        print(report_text)

        # Save to file
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        with open(save_path, 'w') as f:
            f.write(report_text)

        print(f"\n✓ Evaluation report saved to: {save_path}")


def load_model(model_path, num_filters=32, num_residual_blocks=10, device='cpu'):
    """
    Load trained model from checkpoint

    Args:
        model_path: Path to saved model
        num_filters: Number of filters (must match training)
        num_residual_blocks: Number of residual blocks (must match training)
        device: Device to load model on

    Returns:
        Loaded model
    """
    model = NeuralDistinguisher(
        num_filters=num_filters,
        num_residual_blocks=num_residual_blocks,
        word_size=16
    )

    checkpoint = torch.load(model_path, map_location=device)
    model.load_state_dict(checkpoint['model_state_dict'])
    model.to(device)
    model.eval()

    print(f"✓ Model loaded from: {model_path}")
    print(f"  Training epoch: {checkpoint['epoch']}")
    print(f"  Validation accuracy: {checkpoint['val_acc']:.4f}")

    return model, checkpoint


def main():
    """Main evaluation function"""

    print("SLIM Neural Distinguisher - Evaluation")
    print("=" * 60)

    # Configuration
    model_path = 'saved_models/best_distinguisher.pth'
    experiment_paths = dataset_paths('datasets/experiments', rounds=4, seed=20261124)
    test_data_path = experiment_paths['test']

    # Check device
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"Using device: {device}\n")

    # Load model
    print("Loading model...")
    model, checkpoint = load_model(
        model_path=model_path,
        num_filters=32,
        num_residual_blocks=10,
        device=device
    )

    # Load test data
    print("\nLoading test data...")
    if not test_data_path.exists():
        raise FileNotFoundError(
            f"Independent test data is missing at {test_data_path}. "
            "Run train.py once to create the complete experiment split."
        )
    else:
        validate_split_isolation(experiment_paths)
        run_metadata = checkpoint.get('run_metadata')
        expected_metadata = {
            'experiment_seed': 20261124,
            'rounds': 4,
            'input_difference': '0x00400000',
        }
        if run_metadata is None:
            raise ValueError(
                "This checkpoint predates the reproducible experiment protocol. "
                "Retrain it before reporting a held-out test result."
            )
        for field, expected in expected_metadata.items():
            if run_metadata.get(field) != expected:
                raise ValueError(
                    f"Checkpoint {field} does not match the requested test split: "
                    f"{run_metadata.get(field)!r} != {expected!r}"
                )
        data = np.load(test_data_path)
        X_test = data['X']
        y_test = data['y']
        print(f"✓ Test data loaded: {X_test.shape[0]} samples")

    # Create evaluator
    evaluator = Evaluator(model=model, device=device)

    # Evaluate
    print("\n" + "=" * 60)
    print("Evaluating model...")
    print("=" * 60)
    results = evaluator.evaluate(X_test, y_test)

    # Generate report
    print("\n")
    evaluator.generate_report(results)

    # Generate plots
    print("\n" + "=" * 60)
    print("Generating visualizations...")
    print("=" * 60)

    evaluator.plot_confusion_matrix(results)
    roc_auc = evaluator.plot_roc_curve(results)
    evaluator.plot_score_distribution(results)

    print("\n" + "=" * 60)
    print("Evaluation completed successfully!")
    print(f"ROC AUC Score: {roc_auc:.4f}")
    print("=" * 60)


if __name__ == "__main__":
    main()
