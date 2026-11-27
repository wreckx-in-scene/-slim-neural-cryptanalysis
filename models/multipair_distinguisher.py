"""A neural distinguisher that learns jointly from several ciphertext pairs."""

import torch
import torch.nn as nn
import torch.nn.functional as functional

from models.distinguisher import ResidualBlock


class MultiPairNeuralDistinguisher(nn.Module):
    """
    Scores a group of ciphertext pairs produced under one key.

    Each pair contributes four 16-bit words. Concatenating `pairs_per_sample`
    pairs lets the convolutional layers see evidence from several samples at
    once, instead of averaging independent single-pair decisions afterwards.
    """

    def __init__(self, pairs_per_sample=8, num_filters=32,
                 num_residual_blocks=5, word_size=16):
        super().__init__()
        self.pairs_per_sample = pairs_per_sample
        self.num_filters = num_filters
        self.num_residual_blocks = num_residual_blocks
        self.word_size = word_size

        self.conv_init = nn.Conv1d(4 * pairs_per_sample, num_filters, 1)
        self.bn_init = nn.BatchNorm1d(num_filters)
        self.residual_blocks = nn.ModuleList([
            ResidualBlock(num_filters=num_filters, kernel_size=3)
            for _ in range(num_residual_blocks)
        ])
        self.fc1 = nn.Linear(num_filters * word_size, 64)
        self.bn_fc1 = nn.BatchNorm1d(64)
        self.fc2 = nn.Linear(64, 64)
        self.bn_fc2 = nn.BatchNorm1d(64)
        self.fc3 = nn.Linear(64, 1)

    def forward(self, x):
        batch_size = x.shape[0]
        expected = self.pairs_per_sample * 64
        if x.shape[1] != expected:
            raise ValueError(f'expected {expected} bits per group, got {x.shape[1]}')
        x = x.view(batch_size, 4 * self.pairs_per_sample, self.word_size)
        x = functional.relu(self.bn_init(self.conv_init(x)))
        for block in self.residual_blocks:
            x = block(x)
        x = x.view(batch_size, -1)
        x = functional.relu(self.bn_fc1(self.fc1(x)))
        x = functional.relu(self.bn_fc2(self.fc2(x)))
        return torch.sigmoid(self.fc3(x))
