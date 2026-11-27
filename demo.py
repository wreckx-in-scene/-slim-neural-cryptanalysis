"""
Interactive Demo for SLIM Neural Distinguisher
Perfect for presentations and demonstrations
"""

import torch
import numpy as np
import os
import sys

from models.distinguisher import NeuralDistinguisher
from data.generator import DataGenerator
from cipher.slim import SLIM


class InteractiveDemo:
    """
    Interactive demonstration of neural distinguisher
    """

    def __init__(self, model_path='saved_models/best_distinguisher.pth',
                 num_rounds=4, input_diff=0x00400000):
        """
        Initialize demo

        Args:
            model_path: Path to trained model
            num_rounds: Number of SLIM rounds
            input_diff: Fixed input difference for real pairs
        """
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.num_rounds = num_rounds
        self.input_diff = input_diff

        # Load model
        print("Loading neural distinguisher model...")
        self.model = self.load_model(model_path)
        print(f"✓ Model loaded successfully!")
        print(f"  Device: {self.device}\n")

        # Initialize cipher and generator
        self.cipher = SLIM(num_rounds=num_rounds)
        self.generator = DataGenerator(num_rounds=num_rounds, input_diff=input_diff)

    def load_model(self, model_path):
        """Load trained model"""
        model = NeuralDistinguisher(num_filters=32, num_residual_blocks=10, word_size=16)
        checkpoint = torch.load(model_path, map_location=self.device)
        model.load_state_dict(checkpoint['model_state_dict'])
        model.to(self.device)
        model.eval()
        return model

    def predict_pair(self, c1, c2):
        """
        Predict if ciphertext pair is real or random

        Args:
            c1: First ciphertext
            c2: Second ciphertext

        Returns:
            tuple: (score, prediction, confidence)
        """
        # Convert to neural network input format
        nn_input = self.generator.ciphertext_pair_to_input(c1, c2)
        nn_input = torch.FloatTensor(nn_input).unsqueeze(0).to(self.device)

        # Get prediction
        with torch.no_grad():
            score = self.model(nn_input).item()

        prediction = "REAL" if score >= 0.5 else "RANDOM"
        confidence = score if score >= 0.5 else (1 - score)

        return score, prediction, confidence

    def demo_single_pair(self):
        """Demonstrate prediction on a single pair"""
        print("=" * 70)
        print("DEMO 1: Single Ciphertext Pair Prediction")
        print("=" * 70)

        key = self.generator.generate_random_key()

        # Generate a real pair
        print("\n[1] Generating REAL pair (fixed input difference):")
        print("-" * 70)

        c1_real, c2_real, _ = self.generator.generate_real_pair(key)
        print(f"  Ciphertext 1:     0x{c1_real:08X}")
        print(f"  Ciphertext 2:     0x{c2_real:08X}")
        print(f"  Output Diff:      0x{c1_real ^ c2_real:08X}")
        print(f"  True Label:       REAL")

        score, prediction, confidence = self.predict_pair(c1_real, c2_real)
        print(f"\n  Neural Distinguisher Prediction:")
        print(f"    Score:          {score:.4f}")
        print(f"    Prediction:     {prediction}")
        print(f"    Confidence:     {confidence * 100:.2f}%")
        print(f"    Result:         {'✓ CORRECT' if prediction == 'REAL' else '✗ INCORRECT'}")

        # Generate a random pair
        print("\n[2] Generating RANDOM pair (random input difference):")
        print("-" * 70)

        c1_rand, c2_rand, _ = self.generator.generate_random_pair(key)
        print(f"  Ciphertext 1:     0x{c1_rand:08X}")
        print(f"  Ciphertext 2:     0x{c2_rand:08X}")
        print(f"  Output Diff:      0x{c1_rand ^ c2_rand:08X}")
        print(f"  True Label:       RANDOM")

        score, prediction, confidence = self.predict_pair(c1_rand, c2_rand)
        print(f"\n  Neural Distinguisher Prediction:")
        print(f"    Score:          {score:.4f}")
        print(f"    Prediction:     {prediction}")
        print(f"    Confidence:     {confidence * 100:.2f}%")
        print(f"    Result:         {'✓ CORRECT' if prediction == 'RANDOM' else '✗ INCORRECT'}")

    def demo_batch_prediction(self, num_samples=20):
        """Demonstrate prediction on a batch of pairs"""
        print("\n\n" + "=" * 70)
        print(f"DEMO 2: Batch Prediction ({num_samples} pairs)")
        print("=" * 70)

        correct = 0
        high_confidence_correct = 0
        high_confidence_threshold = 0.9

        print(f"\nGenerating and testing {num_samples} ciphertext pairs...\n")
        print(f"{'Type':<10} {'Score':<8} {'Prediction':<12} {'Confidence':<12} {'Result'}")
        print("-" * 70)

        for i in range(num_samples):
            # Alternate between real and random
            if i % 2 == 0:
                c1, c2, label = self.generator.generate_real_pair()
                true_type = "REAL"
            else:
                c1, c2, label = self.generator.generate_random_pair()
                true_type = "RANDOM"

            score, prediction, confidence = self.predict_pair(c1, c2)

            is_correct = (prediction == true_type)
            correct += is_correct

            if confidence >= high_confidence_threshold and is_correct:
                high_confidence_correct += 1

            result = "✓" if is_correct else "✗"

            print(f"{true_type:<10} {score:.4f}   {prediction:<12} {confidence * 100:>5.1f}%       {result}")

        print("-" * 70)
        accuracy = correct / num_samples * 100
        print(f"\nOverall Accuracy: {correct}/{num_samples} ({accuracy:.1f}%)")
        print(f"High Confidence (≥{high_confidence_threshold}) Correct: {high_confidence_correct}")

    def demo_live_encryption(self):
        """Demonstrate live encryption and prediction"""
        print("\n\n" + "=" * 70)
        print("DEMO 3: Live Encryption & Prediction")
        print("=" * 70)

        # Generate random plaintexts
        p1 = self.generator.generate_random_plaintext()
        p2 = p1 ^ self.input_diff  # Create pair with fixed difference

        key = self.generator.generate_random_key()

        print("\n[Step 1] Plaintext Pair Generation:")
        print("-" * 70)
        print(f"  Plaintext 1:      0x{p1:08X}")
        print(f"  Plaintext 2:      0x{p2:08X}")
        print(f"  Input Diff:       0x{self.input_diff:08X} (fixed)")
        print(f"  Actual Diff:      0x{p1 ^ p2:08X}")
        print(f"  Match:            {'✓ YES' if (p1 ^ p2) == self.input_diff else '✗ NO'}")

        print(f"\n[Step 2] Encryption ({self.num_rounds} rounds of SLIM):")
        print("-" * 70)
        print(f"  Key:              0x{key:020X}")
        print(f"  Encrypting...")

        c1 = self.cipher.encrypt(p1, key)
        c2 = self.cipher.encrypt(p2, key)

        print(f"  Ciphertext 1:     0x{c1:08X}")
        print(f"  Ciphertext 2:     0x{c2:08X}")
        print(f"  Output Diff:      0x{c1 ^ c2:08X}")

        print(f"\n[Step 3] Neural Distinguisher Analysis:")
        print("-" * 70)

        score, prediction, confidence = self.predict_pair(c1, c2)

        print(f"  Score:            {score:.6f}")
        print(f"  Threshold:        0.500000")
        print(f"  Prediction:       {prediction}")
        print(f"  Confidence:       {confidence * 100:.2f}%")
        print(f"  Expected:         REAL (since we used fixed input difference)")
        print(
            f"  Result:           {'✓ CORRECT - Model identified the pattern!' if prediction == 'REAL' else '✗ INCORRECT'}")

        if score >= 0.9:
            print(f"\n  💡 High confidence prediction! The model is very sure.")
        elif score >= 0.7:
            print(f"\n  💡 Good confidence. The model detected patterns.")
        elif 0.3 <= score <= 0.7:
            print(f"\n  💡 Uncertain prediction. This pair is harder to classify.")

    def demo_output_difference_analysis(self, num_samples=100):
        """Analyze output difference frequencies"""
        print("\n\n" + "=" * 70)
        print(f"DEMO 4: Output Difference Analysis ({num_samples} real pairs)")
        print("=" * 70)

        print("\nGenerating real pairs and analyzing output differences...")

        output_diffs = {}
        high_score_diffs = {}

        for _ in range(num_samples):
            c1, c2, _ = self.generator.generate_real_pair()
            output_diff = c1 ^ c2

            output_diffs[output_diff] = output_diffs.get(output_diff, 0) + 1

            score, _, _ = self.predict_pair(c1, c2)
            if score >= 0.9:
                high_score_diffs[output_diff] = high_score_diffs.get(output_diff, 0) + 1

        # Sort by frequency
        sorted_diffs = sorted(output_diffs.items(), key=lambda x: x[1], reverse=True)

        print(f"\n✓ Analysis complete!")
        print(f"  Total unique output differences: {len(output_diffs)}")
        print(
            f"  Most frequent difference occurs: {sorted_diffs[0][1]} times ({sorted_diffs[0][1] / num_samples * 100:.1f}%)")

        print(f"\nTop 10 Most Frequent Output Differences:")
        print("-" * 70)
        print(f"{'Rank':<6} {'Difference':<12} {'Frequency':<12} {'High Score (≥0.9)'}")
        print("-" * 70)

        for i, (diff, freq) in enumerate(sorted_diffs[:10], 1):
            high_score = high_score_diffs.get(diff, 0)
            print(f"{i:<6} 0x{diff:08X}   {freq:<12} {high_score} ({high_score / freq * 100 if freq > 0 else 0:.0f}%)")

        print("\n💡 Insight: Frequent output differences often correlate with high")
        print("   prediction scores, showing the model learns differential patterns!")

    def demo_comparison_traditional_vs_neural(self):
        """Compare traditional differential cryptanalysis approach vs neural"""
        print("\n\n" + "=" * 70)
        print("DEMO 5: Traditional Differential vs Neural Distinguisher")
        print("=" * 70)

        print("\n[Traditional Differential Cryptanalysis Approach]")
        print("-" * 70)
        print("  • Relies on finding specific differential characteristics")
        print("  • Requires manual cryptanalysis to identify high-probability paths")
        print(f"  • For {self.num_rounds}-round SLIM: Complex manual analysis needed")
        print("  • Limited to explicitly identified patterns")

        print("\n[Neural Distinguisher Approach]")
        print("-" * 70)
        print("  • Automatically learns patterns from ciphertext pairs")
        print("  • No manual differential characteristic search required")
        print("  • Can detect complex, non-linear relationships")
        print("  • Learns from data, not just theoretical differentials")

        print("\n[Demonstration]")
        print("-" * 70)
        print("Testing 10 real pairs to show neural distinguisher effectiveness:\n")

        correct = 0
        for i in range(10):
            c1, c2, _ = self.generator.generate_real_pair()
            score, prediction, confidence = self.predict_pair(c1, c2)

            is_correct = (prediction == "REAL")
            correct += is_correct

            print(f"  Pair {i + 1}: Score={score:.4f}, Pred={prediction}, {'✓' if is_correct else '✗'}")

        print(f"\nAccuracy: {correct}/10 ({correct * 10}%)")
        print("\n💡 The neural distinguisher can identify patterns that might be")
        print("   difficult to find through traditional cryptanalysis alone!")


def main():
    """Main demo function"""

    print("\n")
    print("╔" + "═" * 68 + "╗")
    print("║" + " " * 68 + "║")
    print("║" + " " * 15 + "SLIM NEURAL DISTINGUISHER DEMO" + " " * 23 + "║")
    print("║" + " " * 20 + "Interactive Demonstration" + " " * 23 + "║")
    print("║" + " " * 68 + "║")
    print("╚" + "═" * 68 + "╝")
    print("\n")

    # Check if model exists
    model_path = 'saved_models/best_distinguisher.pth'
    if not os.path.exists(model_path):
        print(f"ERROR: Trained model not found at {model_path}")
        print("Please train the model first by running: python train.py")
        return

    # Initialize demo
    demo = InteractiveDemo(
        model_path=model_path,
        num_rounds=4,
        input_diff=0x00400000
    )

    # Run all demos
    try:
        demo.demo_single_pair()

        input("\n\nPress Enter to continue to Batch Prediction demo...")
        demo.demo_batch_prediction(num_samples=20)

        input("\n\nPress Enter to continue to Live Encryption demo...")
        demo.demo_live_encryption()

        input("\n\nPress Enter to continue to Output Difference Analysis...")
        demo.demo_output_difference_analysis(num_samples=100)

        input("\n\nPress Enter to continue to Traditional vs Neural comparison...")
        demo.demo_comparison_traditional_vs_neural()

    except KeyboardInterrupt:
        print("\n\nDemo interrupted by user.")

    print("\n\n" + "=" * 70)
    print("Demo completed! Thank you for watching.")
    print("=" * 70)
    print("\nFor your presentation, you can run specific demos by modifying main()")
    print("or create your own custom demonstrations using the InteractiveDemo class.")
    print("\n")


if __name__ == "__main__":
    main()