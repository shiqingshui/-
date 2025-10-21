"""
Neural network architectures for Actor and Critic.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np


class Actor(nn.Module):
    """
    Actor network for DDPG.
    
    Maps state -> action (deterministic policy).
    Architecture: state_dim -> 400 -> 300 -> action_dim
    """
    
    def __init__(self, state_dim: int, action_dim: int, 
                 hidden_dims: list = [400, 300],
                 activation: str = 'relu'):
        """
        Args:
            state_dim: Dimension of state space
            action_dim: Dimension of action space
            hidden_dims: Hidden layer dimensions
            activation: Activation function ('relu', 'tanh')
        """
        super(Actor, self).__init__()
        
        self.state_dim = state_dim
        self.action_dim = action_dim
        
        # Build network
        layers = []
        input_dim = state_dim
        
        for hidden_dim in hidden_dims:
            layers.append(nn.Linear(input_dim, hidden_dim))
            layers.append(nn.ReLU() if activation == 'relu' else nn.Tanh())
            input_dim = hidden_dim
        
        self.hidden = nn.Sequential(*layers)
        self.output = nn.Linear(input_dim, action_dim)
        
        # Initialize weights
        self._init_weights()
    
    def _init_weights(self):
        """Initialize network weights."""
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.xavier_uniform_(m.weight)
                nn.init.constant_(m.bias, 0.0)
        
        # Final layer with small weights for stable initial actions
        nn.init.uniform_(self.output.weight, -3e-3, 3e-3)
        nn.init.uniform_(self.output.bias, -3e-3, 3e-3)
    
    def forward(self, state):
        """Forward pass: state -> action."""
        x = self.hidden(state)
        action = torch.tanh(self.output(x))  # Actions in [-1, 1]
        return action


class Critic(nn.Module):
    """
    Critic network for DDPG.
    
    Maps (state, action) -> Q-value.
    Architecture: (state_dim + action_dim) -> 400 -> 300 -> 1
    """
    
    def __init__(self, state_dim: int, action_dim: int,
                 hidden_dims: list = [400, 300],
                 activation: str = 'relu'):
        """
        Args:
            state_dim: Dimension of state space
            action_dim: Dimension of action space
            hidden_dims: Hidden layer dimensions
            activation: Activation function
        """
        super(Critic, self).__init__()
        
        self.state_dim = state_dim
        self.action_dim = action_dim
        
        # Build network
        layers = []
        input_dim = state_dim + action_dim
        
        for hidden_dim in hidden_dims:
            layers.append(nn.Linear(input_dim, hidden_dim))
            layers.append(nn.ReLU() if activation == 'relu' else nn.Tanh())
            input_dim = hidden_dim
        
        self.hidden = nn.Sequential(*layers)
        self.output = nn.Linear(input_dim, 1)
        
        # Initialize weights
        self._init_weights()
    
    def _init_weights(self):
        """Initialize network weights."""
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.xavier_uniform_(m.weight)
                nn.init.constant_(m.bias, 0.0)
        
        # Final layer with small weights
        nn.init.uniform_(self.output.weight, -3e-3, 3e-3)
        nn.init.uniform_(self.output.bias, -3e-3, 3e-3)
    
    def forward(self, state, action):
        """Forward pass: (state, action) -> Q-value."""
        x = torch.cat([state, action], dim=1)
        x = self.hidden(x)
        q_value = self.output(x)
        return q_value
