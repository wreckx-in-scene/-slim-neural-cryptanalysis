"""
Neural Distinguisher for SLIM Cipher
Based on Gohr's architecture (CRYPTO 2019)
Simplified version with configurable depth
"""

import torch
import torch.nn as nn
import torch.nn.functional as F


class ResidualBlock(nn.Module):
    """
    Residual block with two 1D convolutional layers
    Input is added to output (skip connection)
    """

    def __init__(self, num_filters=32, kernel_size=3):
        super(ResidualBlock, self).__init__()

        self.conv1 = nn.Conv1d(
            in_channels=num_filters,
            out_channels=num_filters,
            kernel_size=kernel_size,
            padding=kernel_size // 2,  # Same padding
            stride=1
        )
        self.bn1 = nn.BatchNorm1d(num_filters)

        self.conv2 = nn.Conv1d(
            in_channels=num_filters,
            out_channels=num_filters,
            kernel_size=kernel_size,
            padding=kernel_size // 2,
            stride=1
        )
        self.bn2 = nn.BatchNorm1d(num_filters)

    def forward(self, x):
        # Save input for skip connection
        identity = x

        # First conv block
        out = self.conv1(x)
        out = self.bn1(out)
        out = F.relu(out)

        # Second conv block
        out = self.conv2(out)
        out = self.bn2(out)

        # Add skip connection
        out += identity
        out = F.relu(out)

        return out


class NeuralDistinguisher(nn.Module):
    """
    Neural Distinguisher for SLIM cipher
    Architecture based on Gohr's work with configurable depth

    Input: 64-bit binary array [c1_left, c1_right, c2_left, c2_right]
    Output: Probability that pair is 'real' (0-1)
    """

    def __init__(self, num_filters=32, num_residual_blocks=5, word_size=16):
        """
        Initialize Neural Distinguisher

        Args:
            num_filters (int): Number of convolutional filters
            num_residual_blocks (int): Number of residual blocks (depth)
            word_size (int): Word size in bits (16 for SLIM)
        """
        super(NeuralDistinguisher, self).__init__()

        self.num_filters = num_filters
        self.num_residual_blocks = num_residual_blocks
        self.word_size = word_size

        # Block 1: Initial convolutional layer
        # Input: (batch, 4, 16) - 4 words of 16 bits each
        # Output: (batch, 32, 16) - 32 feature maps
        self.conv_init = nn.Conv1d(
            in_channels=4,  # 4 words: c1_left, c1_right, c2_left, c2_right
            out_channels=num_filters,
            kernel_size=1,
            stride=1
        )
        self.bn_init = nn.BatchNorm1d(num_filters)

        # Block 2: Residual blocks (configurable depth)
        self.residual_blocks = nn.ModuleList([
            ResidualBlock(num_filters=num_filters, kernel_size=3)
            for _ in range(num_residual_blocks)
        ])

        # Block 3: Classification head (MLP)
        # Flatten: (batch, 32, 16) -> (batch, 512)
        self.flatten_size = num_filters * word_size

        self.fc1 = nn.Linear(self.flatten_size, 64)
        self.bn_fc1 = nn.BatchNorm1d(64)

        self.fc2 = nn.Linear(64, 64)
        self.bn_fc2 = nn.BatchNorm1d(64)

        self.fc3 = nn.Linear(64, 1)

    def forward(self, x):
        """
        Forward pass

        Args:
            x: Input tensor of shape (batch_size, 64)
               64 bits = 4 words × 16 bits

        Returns:
            Tensor of shape (batch_size, 1) with probabilities
        """
        batch_size = x.shape[0]

        # Reshape input: (batch, 64) -> (batch, 4, 16)
        # Split 64 bits into 4 words of 16 bits each
        x = x.view(batch_size, 4, self.word_size)

        # Block 1: Initial convolution
        x = self.conv_init(x)
        x = self.bn_init(x)
        x = F.relu(x)

        # Block 2: Residual blocks
        for residual_block in self.residual_blocks:
            x = residual_block(x)

        # Flatten for fully connected layers
        x = x.view(batch_size, -1)

        # Block 3: Classification head
        x = self.fc1(x)
        x = self.bn_fc1(x)
        x = F.relu(x)

        x = self.fc2(x)
        x = self.bn_fc2(x)
        x = F.relu(x)

        x = self.fc3(x)
        x = torch.sigmoid(x)  # Output probability [0, 1]

        return x

    def predict(self, x, threshold=0.5):
        """
        Make binary predictions

        Args:
            x: Input tensor
            threshold: Classification threshold (default 0.5)

        Returns:
            Binary predictions (0 or 1)
        """
        with torch.no_grad():
            probs = self.forward(x)
            predictions = (probs >= threshold).float()
        return predictions

    def get_scores(self, x):
        """
        Get raw prediction scores

        Args:
            x: Input tensor

        Returns:
            Prediction scores [0, 1]
        """
        with torch.no_grad():
            scores = self.forward(x)
        return scores


def count_parameters(model):
    """Count trainable parameters in model"""
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


# Test/Demo code
if __name__ == "__main__":
    print("SLIM Neural Distinguisher - Model Architecture")
    print("=" * 60)

    # Create model with different depths
    depths = [1, 3, 5, 10]

    for depth in depths:
        model = NeuralDistinguisher(
            num_filters=32,
            num_residual_blocks=depth,
            word_size=16
        )

        num_params = count_parameters(model)
        print(f"\nModel with {depth} residual blocks:")
        print(f"  Total parameters: {num_params:,}")

    print("\n" + "=" * 60)
    print("Testing forward pass with sample data:")
    print("-" * 60)

    # Create model
    model = NeuralDistinguisher(num_filters=32, num_residual_blocks=5)

    # Create dummy input (batch of 10 samples, 64 bits each)
    batch_size = 10
    dummy_input = torch.randn(batch_size, 64)

    print(f"Input shape: {dummy_input.shape}")

    # Forward pass
    output = model(dummy_input)
    print(f"Output shape: {output.shape}")
    print(f"Output values (probabilities):")
    print(output.squeeze().detach().numpy())

    # Test prediction function
    predictions = model.predict(dummy_input, threshold=0.5)
    print(f"\nBinary predictions (threshold=0.5):")
    print(predictions.squeeze().detach().numpy())

    print("\n" + "=" * 60)
    print("Model Architecture Summary:")
    print("-" * 60)
    print(model)

    print("\n✓ Model architecture test passed!")
