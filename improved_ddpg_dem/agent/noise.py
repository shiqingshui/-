"""
Ornstein-Uhlenbeck noise process for exploration.
"""

import numpy as np


class OUNoise:
    """
    Ornstein-Uhlenbeck process for temporally correlated exploration noise.
    """
    
    def __init__(self, action_dim: int, mu: float = 0.0, 
                 theta: float = 0.15, sigma: float = 0.2):
        """
        Args:
            action_dim: Dimension of action space
            mu: Mean of noise
            theta: Speed of mean reversion
            sigma: Volatility of noise
        """
        self.action_dim = action_dim
        self.mu = mu * np.ones(action_dim)
        self.theta = theta
        self.sigma = sigma
        self.state = None
        self.reset()
    
    def reset(self):
        """Reset the internal state to mean."""
        self.state = self.mu.copy()
    
    def sample(self):
        """
        Generate noise sample.
        
        Returns:
            Noise vector of same dimension as action
        """
        dx = self.theta * (self.mu - self.state) + \
             self.sigma * np.random.randn(self.action_dim)
        self.state = self.state + dx
        return self.state.copy()
