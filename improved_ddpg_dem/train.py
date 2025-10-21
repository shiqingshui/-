"""
Training script for DEM-DDPG following Algorithm 1 from the paper.
"""

import os
import numpy as np
import torch
import yaml
import argparse
from tqdm import tqdm
from collections import deque
import matplotlib.pyplot as plt

from env import NavigationEnv, ScenarioGenerator
from agent import DDPGAgent
from dem import DecisionEvaluator


class Trainer:
    """Trainer for DEM-DDPG algorithm."""
    
    def __init__(self, config_path: str, scenario: int = 1, 
                 use_dem: bool = True, ablation_mode: str = 'full'):
        """
        Args:
            config_path: Path to hyperparameters config
            scenario: Scenario number (1, 2, or 3)
            use_dem: Whether to use DEM (False for baseline DDPG)
            ablation_mode: 'full', 'cost_only', 'path_only', 'action_only'
        """
        # Load configuration
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        self.scenario = scenario
        self.use_dem = use_dem
        self.ablation_mode = ablation_mode
        
        # Set random seeds for reproducibility
        seed = self.config['training']['random_seed']
        np.random.seed(seed)
        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed(seed)
        
        # Initialize environment
        env_config = self.config['environment']
        self.env = NavigationEnv(
            grid_size=env_config['grid_size'],
            step_size=env_config['step_size'],
            observation_radius=env_config['observation_radius'],
            observation_angle=env_config['observation_angle'],
            agent_radius=env_config['agent_radius'],
            goal_threshold=env_config['goal_threshold'],
            max_steps=env_config['max_steps']
        )
        
        # Initialize scenario generator
        self.scenario_generator = ScenarioGenerator(
            grid_size=env_config['grid_size'],
            obstacle_radius=env_config['obstacle_radius'],
            agent_radius=env_config['agent_radius'],
            goal_threshold=env_config['goal_threshold']
        )
        
        # Initialize agent
        ddpg_config = self.config['ddpg']
        actor_config = self.config['actor']
        critic_config = self.config['critic']
        
        self.agent = DDPGAgent(
            state_dim=self.env.get_state_dim(),
            action_dim=self.env.get_action_dim(),
            actor_lr=actor_config['learning_rate'],
            critic_lr=critic_config['learning_rate'],
            gamma=ddpg_config['gamma'],
            tau=ddpg_config['tau'],
            buffer_size=ddpg_config['buffer_size'],
            batch_size=ddpg_config['batch_size'],
            hidden_dims=actor_config['hidden_layers'],
            noise_std=ddpg_config['noise_std'],
            noise_theta=ddpg_config['noise_theta'],
            noise_sigma=ddpg_config['noise_sigma']
        )
        
        # Initialize DEM
        if self.use_dem:
            dem_config = self.config['dem']
            self.dem = DecisionEvaluator(
                cost_weight_static=dem_config['cost_weight_static'],
                cost_weight_dynamic=dem_config['cost_weight_dynamic'],
                visibility_decay=dem_config['visibility_decay'],
                angle_weight=dem_config['angle_weight'],
                history_window=dem_config['history_window'],
                collision_avoidance_threshold=dem_config['collision_avoidance_threshold'],
                observation_radius=env_config['observation_radius']
            )
        else:
            self.dem = None
        
        # Reward weights
        self.reward_config = self.config['rewards']
        
        # Training parameters
        train_config = self.config['training']
        self.num_episodes = train_config['num_episodes']
        self.eval_interval = train_config['eval_interval']
        self.save_interval = train_config['save_interval']
        self.warmup_episodes = train_config['warmup_episodes']
        
        # Metrics tracking
        self.episode_rewards = []
        self.episode_lengths = []
        self.success_rates = []
        self.collision_rates = []
        self.critic_losses = []
        self.actor_losses = []
        
        # Create save directory
        exp_name = f"scenario_{scenario}_{'dem' if use_dem else 'baseline'}"
        if use_dem and ablation_mode != 'full':
            exp_name += f"_{ablation_mode}"
        self.save_dir = f"experiments/{exp_name}"
        os.makedirs(self.save_dir, exist_ok=True)
        
    def train(self):
        """Main training loop following Algorithm 1."""
        print(f"Training DEM-DDPG (Scenario {self.scenario}, DEM={'ON' if self.use_dem else 'OFF'})")
        print(f"State dim: {self.env.get_state_dim()}, Action dim: {self.env.get_action_dim()}")
        print(f"Save directory: {self.save_dir}\n")
        
        # Success tracking window
        success_window = deque(maxlen=100)
        collision_window = deque(maxlen=100)
        
        for episode in tqdm(range(self.num_episodes), desc="Training"):
            # Generate scenario
            start_pos, goal_pos, obstacles = self._generate_scenario()
            
            # Reset environment and agent noise
            state = self.env.reset(start_pos, goal_pos, obstacles)
            self.agent.reset_noise()
            
            # Episode variables
            episode_reward = 0
            done = False
            step = 0
            prev_distance_to_goal = np.linalg.norm(goal_pos - start_pos)
            
            # Episode loop
            while not done:
                # Select action (with noise during warmup and training)
                add_noise = episode < self.warmup_episodes or self.agent.training_mode
                action = self.agent.select_action(state, add_noise=add_noise)
                
                # Execute action
                next_state, _, done, info = self.env.step(action)
                
                # Compute reward using DEM or baseline
                if self.use_dem:
                    reward = self._compute_dem_reward(
                        action, goal_pos, prev_distance_to_goal, info
                    )
                else:
                    reward = self._compute_baseline_reward(
                        goal_pos, prev_distance_to_goal, info
                    )
                
                # Store transition
                self.agent.store_transition(state, action, reward, next_state, done)
                
                # Train agent (after warmup)
                if episode >= self.warmup_episodes:
                    critic_loss, actor_loss = self.agent.train()
                    self.critic_losses.append(critic_loss)
                    self.actor_losses.append(actor_loss)
                
                # Update for next step
                state = next_state
                episode_reward += reward
                prev_distance_to_goal = info['distance_to_goal']
                step += 1
            
            # Episode finished
            self.episode_rewards.append(episode_reward)
            self.episode_lengths.append(step)
            
            # Track success and collision
            success = info['reached_goal']
            collision = info['collision']
            success_window.append(1 if success else 0)
            collision_window.append(1 if collision else 0)
            
            # Periodic evaluation
            if (episode + 1) % self.eval_interval == 0:
                success_rate = np.mean(success_window) if success_window else 0
                collision_rate = np.mean(collision_window) if collision_window else 0
                avg_reward = np.mean(self.episode_rewards[-100:])
                avg_length = np.mean(self.episode_lengths[-100:])
                
                self.success_rates.append(success_rate)
                self.collision_rates.append(collision_rate)
                
                print(f"\nEpisode {episode + 1}/{self.num_episodes}")
                print(f"  Success Rate (last 100): {success_rate:.3f}")
                print(f"  Collision Rate (last 100): {collision_rate:.3f}")
                print(f"  Avg Reward: {avg_reward:.2f}")
                print(f"  Avg Steps: {avg_length:.1f}")
                
                # Save metrics plot
                self._plot_metrics()
            
            # Save model
            if (episode + 1) % self.save_interval == 0:
                self.agent.save(f"{self.save_dir}/model_ep_{episode + 1}.pt")
        
        # Final save
        self.agent.save(f"{self.save_dir}/model_final.pt")
        self._save_training_stats()
        print(f"\nTraining completed! Models saved to {self.save_dir}")
    
    def _generate_scenario(self):
        """Generate scenario based on configuration."""
        seed = np.random.randint(0, 100000)
        
        if self.scenario == 1:
            return self.scenario_generator.generate_scenario_1(seed)
        elif self.scenario == 2:
            return self.scenario_generator.generate_scenario_2(seed)
        elif self.scenario == 3:
            scenario_config = self.config['scenarios']['scenario_3']
            return self.scenario_generator.generate_scenario_3(
                seed, scenario_config['dynamic_obstacle_speed']
            )
        else:
            raise ValueError(f"Unknown scenario: {self.scenario}")
    
    def _compute_dem_reward(self, action, goal_pos, prev_distance_to_goal, info):
        """Compute reward using DEM module."""
        # Get DEM triplet (w, θ, flag)
        visible_obstacles = self.env.get_visible_obstacles_for_dem()
        trajectory = self.env.get_trajectory()
        
        w, theta, flag = self.dem.evaluate(
            self.env.agent_pos,
            goal_pos,
            visible_obstacles,
            trajectory,
            action
        )
        
        # Apply ablation if needed
        if self.ablation_mode == 'cost_only':  # CEDDPG
            theta = 0
            flag = 0
        elif self.ablation_mode == 'path_only':  # PEDDPG
            w = 0
            flag = 0
        elif self.ablation_mode == 'action_only':  # AEDDPG
            w = 0
            theta = 0
        
        # Compute full reward with DEM components
        reward = self.dem.compute_dem_reward(
            w, theta, flag,
            self.env.agent_pos,
            goal_pos,
            prev_distance_to_goal,
            info['collision'],
            info['reached_goal'],
            **self.reward_config
        )
        
        return reward
    
    def _compute_baseline_reward(self, goal_pos, prev_distance_to_goal, info):
        """Compute baseline reward without DEM."""
        reward = 0.0
        
        # Terminal rewards
        if info['reached_goal']:
            reward += self.reward_config['lambda_reach_goal']
        if info['collision']:
            reward += self.reward_config['lambda_collision']
        
        # Step penalty
        reward += self.reward_config['lambda_step']
        
        # Distance reduction
        current_distance = info['distance_to_goal']
        distance_reduction = prev_distance_to_goal - current_distance
        reward += self.reward_config['lambda_distance'] * distance_reduction
        
        return reward
    
    def _plot_metrics(self):
        """Plot and save training metrics."""
        fig, axes = plt.subplots(2, 2, figsize=(12, 10))
        
        # Rewards
        axes[0, 0].plot(self.episode_rewards, alpha=0.3)
        if len(self.episode_rewards) > 100:
            smoothed = np.convolve(self.episode_rewards, 
                                  np.ones(100)/100, mode='valid')
            axes[0, 0].plot(smoothed, linewidth=2)
        axes[0, 0].set_title('Episode Rewards')
        axes[0, 0].set_xlabel('Episode')
        axes[0, 0].set_ylabel('Reward')
        axes[0, 0].grid(True)
        
        # Success/Collision rates
        eval_episodes = np.arange(self.eval_interval, 
                                 len(self.success_rates) * self.eval_interval + 1,
                                 self.eval_interval)
        axes[0, 1].plot(eval_episodes, self.success_rates, label='Success Rate', marker='o')
        axes[0, 1].plot(eval_episodes, self.collision_rates, label='Collision Rate', marker='s')
        axes[0, 1].set_title('Success and Collision Rates')
        axes[0, 1].set_xlabel('Episode')
        axes[0, 1].set_ylabel('Rate')
        axes[0, 1].legend()
        axes[0, 1].grid(True)
        
        # Episode lengths
        axes[1, 0].plot(self.episode_lengths, alpha=0.3)
        if len(self.episode_lengths) > 100:
            smoothed = np.convolve(self.episode_lengths,
                                  np.ones(100)/100, mode='valid')
            axes[1, 0].plot(smoothed, linewidth=2)
        axes[1, 0].set_title('Episode Lengths')
        axes[1, 0].set_xlabel('Episode')
        axes[1, 0].set_ylabel('Steps')
        axes[1, 0].grid(True)
        
        # Losses
        if self.critic_losses:
            axes[1, 1].plot(self.critic_losses, alpha=0.3, label='Critic Loss')
            if len(self.critic_losses) > 1000:
                smoothed = np.convolve(self.critic_losses,
                                      np.ones(1000)/1000, mode='valid')
                axes[1, 1].plot(smoothed, linewidth=2)
        axes[1, 1].set_title('Training Losses')
        axes[1, 1].set_xlabel('Training Step')
        axes[1, 1].set_ylabel('Loss')
        axes[1, 1].legend()
        axes[1, 1].grid(True)
        
        plt.tight_layout()
        plt.savefig(f"{self.save_dir}/training_metrics.png", dpi=150)
        plt.close()
    
    def _save_training_stats(self):
        """Save training statistics to file."""
        stats = {
            'episode_rewards': self.episode_rewards,
            'episode_lengths': self.episode_lengths,
            'success_rates': self.success_rates,
            'collision_rates': self.collision_rates,
            'config': self.config
        }
        np.save(f"{self.save_dir}/training_stats.npy", stats)


def main():
    parser = argparse.ArgumentParser(description='Train DEM-DDPG')
    parser.add_argument('--config', type=str, default='configs/hyperparameters.yaml',
                       help='Path to config file')
    parser.add_argument('--scenario', type=int, default=1, choices=[1, 2, 3],
                       help='Scenario number (1: 50 static, 2: 100 static, 3: mixed)')
    parser.add_argument('--baseline', action='store_true',
                       help='Train baseline DDPG without DEM')
    parser.add_argument('--ablation', type=str, default='full',
                       choices=['full', 'cost_only', 'path_only', 'action_only'],
                       help='Ablation mode (for DEM variants)')
    
    args = parser.parse_args()
    
    # Create trainer
    trainer = Trainer(
        config_path=args.config,
        scenario=args.scenario,
        use_dem=not args.baseline,
        ablation_mode=args.ablation
    )
    
    # Train
    trainer.train()


if __name__ == '__main__':
    main()
