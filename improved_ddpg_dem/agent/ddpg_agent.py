"""
DDPG Agent with optional DEM integration.
"""

import torch
import torch.nn as nn
import torch.optim as optim
import numpy as np
from typing import Tuple, Optional
import copy

from .networks import Actor, Critic
from .replay_buffer import ReplayBuffer
from .noise import OUNoise


class DDPGAgent:
    """
    Deep Deterministic Policy Gradient (DDPG) agent.
    
    Can be used with or without DEM module for comparison.
    """
    
    def __init__(self,
                 state_dim: int,
                 action_dim: int,
                 actor_lr: float = 1e-4,
                 critic_lr: float = 1e-3,
                 gamma: float = 0.99,
                 tau: float = 0.001,
                 buffer_size: int = 1000000,
                 batch_size: int = 128,
                 hidden_dims: list = [400, 300],
                 noise_std: float = 0.2,
                 noise_theta: float = 0.15,
                 noise_sigma: float = 0.2,
                 device: str = 'cuda' if torch.cuda.is_available() else 'cpu'):
        """
        Args:
            state_dim: Dimension of state space
            action_dim: Dimension of action space
            actor_lr: Learning rate for actor
            critic_lr: Learning rate for critic
            gamma: Discount factor
            tau: Soft update coefficient
            buffer_size: Replay buffer size
            batch_size: Mini-batch size
            hidden_dims: Hidden layer dimensions
            noise_std: Standard deviation for OU noise
            noise_theta: Theta parameter for OU noise
            noise_sigma: Sigma parameter for OU noise
            device: Device to run on ('cpu' or 'cuda')
        """
        self.state_dim = state_dim
        self.action_dim = action_dim
        self.gamma = gamma
        self.tau = tau
        self.batch_size = batch_size
        self.device = device
        
        # Actor network and target
        self.actor = Actor(state_dim, action_dim, hidden_dims).to(device)
        self.actor_target = copy.deepcopy(self.actor)
        self.actor_optimizer = optim.Adam(self.actor.parameters(), lr=actor_lr)
        
        # Critic network and target
        self.critic = Critic(state_dim, action_dim, hidden_dims).to(device)
        self.critic_target = copy.deepcopy(self.critic)
        self.critic_optimizer = optim.Adam(self.critic.parameters(), lr=critic_lr)
        
        # Replay buffer
        self.replay_buffer = ReplayBuffer(buffer_size, state_dim, action_dim)
        
        # Exploration noise
        self.noise = OUNoise(action_dim, mu=0.0, theta=noise_theta, sigma=noise_sigma)
        self.noise_std = noise_std
        
        # Training mode flag
        self.training_mode = True
    
    def select_action(self, state: np.ndarray, add_noise: bool = True) -> np.ndarray:
        """
        Select action given state.
        
        Args:
            state: Current state
            add_noise: Whether to add exploration noise
            
        Returns:
            Action vector
        """
        state = torch.FloatTensor(state).unsqueeze(0).to(self.device)
        
        self.actor.eval()
        with torch.no_grad():
            action = self.actor(state).cpu().numpy()[0]
        self.actor.train()
        
        # Add exploration noise during training
        if add_noise and self.training_mode:
            noise = self.noise.sample() * self.noise_std
            action = action + noise
            action = np.clip(action, -1.0, 1.0)
        
        return action
    
    def store_transition(self, state, action, reward, next_state, done):
        """Store transition in replay buffer."""
        self.replay_buffer.add(state, action, reward, next_state, done)
    
    def train(self) -> Tuple[float, float]:
        """
        Update actor and critic networks.
        
        Returns:
            critic_loss: Critic loss value
            actor_loss: Actor loss value
        """
        if len(self.replay_buffer) < self.batch_size:
            return 0.0, 0.0
        
        # Sample mini-batch
        states, actions, rewards, next_states, dones = self.replay_buffer.sample(self.batch_size)
        
        # Convert to tensors
        states = torch.FloatTensor(states).to(self.device)
        actions = torch.FloatTensor(actions).to(self.device)
        rewards = torch.FloatTensor(rewards).unsqueeze(1).to(self.device)
        next_states = torch.FloatTensor(next_states).to(self.device)
        dones = torch.FloatTensor(dones).unsqueeze(1).to(self.device)
        
        # ========== Update Critic ==========
        # Compute target Q-value
        with torch.no_grad():
            next_actions = self.actor_target(next_states)
            target_q = self.critic_target(next_states, next_actions)
            target_q = rewards + (1 - dones) * self.gamma * target_q
        
        # Compute current Q-value
        current_q = self.critic(states, actions)
        
        # Critic loss (MSE)
        critic_loss = nn.MSELoss()(current_q, target_q)
        
        # Update critic
        self.critic_optimizer.zero_grad()
        critic_loss.backward()
        self.critic_optimizer.step()
        
        # ========== Update Actor ==========
        # Actor loss (maximize Q-value)
        actor_loss = -self.critic(states, self.actor(states)).mean()
        
        # Update actor
        self.actor_optimizer.zero_grad()
        actor_loss.backward()
        self.actor_optimizer.step()
        
        # ========== Soft Update Target Networks ==========
        self._soft_update(self.actor, self.actor_target)
        self._soft_update(self.critic, self.critic_target)
        
        return critic_loss.item(), actor_loss.item()
    
    def _soft_update(self, source: nn.Module, target: nn.Module):
        """
        Soft update of target network parameters.
        θ_target = τ * θ_source + (1 - τ) * θ_target
        """
        for source_param, target_param in zip(source.parameters(), target.parameters()):
            target_param.data.copy_(
                self.tau * source_param.data + (1 - self.tau) * target_param.data
            )
    
    def reset_noise(self):
        """Reset exploration noise."""
        self.noise.reset()
    
    def set_training_mode(self, mode: bool):
        """Set training mode."""
        self.training_mode = mode
        if mode:
            self.actor.train()
            self.critic.train()
        else:
            self.actor.eval()
            self.critic.eval()
    
    def save(self, filepath: str):
        """Save agent networks."""
        torch.save({
            'actor': self.actor.state_dict(),
            'actor_target': self.actor_target.state_dict(),
            'critic': self.critic.state_dict(),
            'critic_target': self.critic_target.state_dict(),
            'actor_optimizer': self.actor_optimizer.state_dict(),
            'critic_optimizer': self.critic_optimizer.state_dict(),
        }, filepath)
    
    def load(self, filepath: str):
        """Load agent networks."""
        checkpoint = torch.load(filepath, map_location=self.device)
        self.actor.load_state_dict(checkpoint['actor'])
        self.actor_target.load_state_dict(checkpoint['actor_target'])
        self.critic.load_state_dict(checkpoint['critic'])
        self.critic_target.load_state_dict(checkpoint['critic_target'])
        self.actor_optimizer.load_state_dict(checkpoint['actor_optimizer'])
        self.critic_optimizer.load_state_dict(checkpoint['critic_optimizer'])
