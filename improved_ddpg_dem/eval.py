"""
Evaluation module for computing the 7 metrics from the paper:

Training Evaluation:
1. Convergence speed
2. Success rate (Formula 24)
3. Standard deviation

Path Quality:
4. Path length
5. Smoothness (average turning angle, Formula 26)
6. Collision rate
7. Arrival time
"""

import os
import numpy as np
import torch
import yaml
import argparse
from tqdm import tqdm
import pandas as pd
import matplotlib.pyplot as plt

from env import NavigationEnv, ScenarioGenerator
from agent import DDPGAgent


class Evaluator:
    """Evaluator for computing metrics on trained models."""
    
    def __init__(self, config_path: str, model_path: str, scenario: int = 1):
        """
        Args:
            config_path: Path to config file
            model_path: Path to trained model
            scenario: Scenario number
        """
        # Load configuration
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        self.scenario = scenario
        self.model_path = model_path
        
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
            hidden_dims=actor_config['hidden_layers']
        )
        
        # Load trained model
        self.agent.load(model_path)
        self.agent.set_training_mode(False)
        
    def evaluate(self, num_episodes: int = 100, seeds: list = None):
        """
        Evaluate model on multiple episodes and compute all 7 metrics.
        
        Args:
            num_episodes: Number of evaluation episodes
            seeds: List of random seeds (for reproducibility)
            
        Returns:
            Dictionary of metrics with mean and std
        """
        if seeds is None:
            seeds = list(range(num_episodes))
        
        # Metrics storage
        successes = []
        collisions = []
        timeouts = []
        path_lengths = []
        smoothnesses = []
        arrival_times = []
        trajectories = []
        
        print(f"Evaluating model on {num_episodes} episodes...")
        
        for i, seed in enumerate(tqdm(seeds[:num_episodes])):
            # Generate scenario
            start_pos, goal_pos, obstacles = self._generate_scenario(seed)
            
            # Reset environment
            state = self.env.reset(start_pos, goal_pos, obstacles)
            
            # Run episode
            done = False
            step = 0
            trajectory = [start_pos.copy()]
            
            while not done:
                # Select action (no noise during evaluation)
                action = self.agent.select_action(state, add_noise=False)
                
                # Execute action
                next_state, _, done, info = self.env.step(action)
                
                # Store trajectory
                trajectory.append(self.env.agent_pos.copy())
                
                state = next_state
                step += 1
            
            # Store metrics
            successes.append(1 if info['reached_goal'] else 0)
            collisions.append(1 if info['collision'] else 0)
            timeouts.append(1 if info['timeout'] else 0)
            
            if info['reached_goal']:
                # Compute path quality metrics only for successful episodes
                path_length = self._compute_path_length(trajectory)
                smoothness = self._compute_smoothness(trajectory)
                
                path_lengths.append(path_length)
                smoothnesses.append(smoothness)
                arrival_times.append(step)
                trajectories.append(trajectory)
        
        # Compute aggregate metrics
        metrics = {
            # Training Evaluation Metrics
            'success_rate': {
                'mean': np.mean(successes),
                'std': np.std(successes)
            },
            'collision_rate': {
                'mean': np.mean(collisions),
                'std': np.std(collisions)
            },
            
            # Path Quality Metrics (only for successful episodes)
            'path_length': {
                'mean': np.mean(path_lengths) if path_lengths else 0,
                'std': np.std(path_lengths) if path_lengths else 0
            },
            'smoothness': {
                'mean': np.mean(smoothnesses) if smoothnesses else 0,
                'std': np.std(smoothnesses) if smoothnesses else 0
            },
            'arrival_time': {
                'mean': np.mean(arrival_times) if arrival_times else 0,
                'std': np.std(arrival_times) if arrival_times else 0
            },
            
            # Additional info
            'num_successes': len(path_lengths),
            'num_episodes': num_episodes
        }
        
        return metrics, trajectories
    
    def _generate_scenario(self, seed: int):
        """Generate scenario with specific seed."""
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
    
    def _compute_path_length(self, trajectory: list) -> float:
        """
        Compute total path length.
        
        Args:
            trajectory: List of positions
            
        Returns:
            Total Euclidean distance
        """
        length = 0.0
        for i in range(1, len(trajectory)):
            length += np.linalg.norm(trajectory[i] - trajectory[i-1])
        return length
    
    def _compute_smoothness(self, trajectory: list) -> float:
        """
        Compute path smoothness as average turning angle (Formula 26 from paper).
        
        Smoothness = (1/N) * Σ|θ_i|
        where θ_i is the turning angle at each point
        
        Args:
            trajectory: List of positions
            
        Returns:
            Average turning angle in radians
        """
        if len(trajectory) < 3:
            return 0.0
        
        turning_angles = []
        
        for i in range(1, len(trajectory) - 1):
            # Vectors before and after current point
            v1 = trajectory[i] - trajectory[i-1]
            v2 = trajectory[i+1] - trajectory[i]
            
            # Compute turning angle
            if np.linalg.norm(v1) > 0 and np.linalg.norm(v2) > 0:
                cos_angle = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2))
                cos_angle = np.clip(cos_angle, -1.0, 1.0)
                angle = np.arccos(cos_angle)
                turning_angles.append(abs(angle))
        
        return np.mean(turning_angles) if turning_angles else 0.0
    
    def print_metrics(self, metrics: dict):
        """Print metrics in a formatted table."""
        print("\n" + "="*60)
        print(f"Evaluation Results (Scenario {self.scenario})")
        print("="*60)
        print(f"Number of episodes: {metrics['num_episodes']}")
        print(f"Successful episodes: {metrics['num_successes']}")
        print("\n--- Training Evaluation Metrics ---")
        print(f"Success Rate:     {metrics['success_rate']['mean']:.3f} ± {metrics['success_rate']['std']:.3f}")
        print(f"Collision Rate:   {metrics['collision_rate']['mean']:.3f} ± {metrics['collision_rate']['std']:.3f}")
        
        if metrics['num_successes'] > 0:
            print("\n--- Path Quality Metrics (Successful Episodes) ---")
            print(f"Path Length:      {metrics['path_length']['mean']:.2f} ± {metrics['path_length']['std']:.2f}")
            print(f"Smoothness:       {metrics['smoothness']['mean']:.4f} ± {metrics['smoothness']['std']:.4f} rad")
            print(f"Arrival Time:     {metrics['arrival_time']['mean']:.1f} ± {metrics['arrival_time']['std']:.1f} steps")
        print("="*60 + "\n")
    
    def save_metrics(self, metrics: dict, output_path: str):
        """Save metrics to CSV file."""
        # Create DataFrame
        data = {
            'Metric': [],
            'Mean': [],
            'Std': []
        }
        
        for metric_name, values in metrics.items():
            if isinstance(values, dict) and 'mean' in values:
                data['Metric'].append(metric_name)
                data['Mean'].append(values['mean'])
                data['Std'].append(values['std'])
        
        df = pd.DataFrame(data)
        df.to_csv(output_path, index=False)
        print(f"Metrics saved to {output_path}")


def compare_models(config_path: str, model_paths: dict, scenario: int = 1, 
                   num_episodes: int = 100):
    """
    Compare multiple models (for generating Tables 2-5 from paper).
    
    Args:
        config_path: Path to config
        model_paths: Dictionary of {model_name: model_path}
        scenario: Scenario number
        num_episodes: Number of evaluation episodes
        
    Returns:
        DataFrame with comparison results
    """
    results = {}
    
    # Use same seeds for fair comparison
    seeds = list(range(num_episodes))
    
    for model_name, model_path in model_paths.items():
        print(f"\nEvaluating {model_name}...")
        evaluator = Evaluator(config_path, model_path, scenario)
        metrics, _ = evaluator.evaluate(num_episodes, seeds)
        evaluator.print_metrics(metrics)
        
        results[model_name] = {
            'Success Rate': f"{metrics['success_rate']['mean']:.3f} ± {metrics['success_rate']['std']:.3f}",
            'Collision Rate': f"{metrics['collision_rate']['mean']:.3f} ± {metrics['collision_rate']['std']:.3f}",
            'Path Length': f"{metrics['path_length']['mean']:.2f} ± {metrics['path_length']['std']:.2f}",
            'Smoothness': f"{metrics['smoothness']['mean']:.4f} ± {metrics['smoothness']['std']:.4f}",
            'Arrival Time': f"{metrics['arrival_time']['mean']:.1f} ± {metrics['arrival_time']['std']:.1f}",
        }
    
    # Create comparison DataFrame
    df = pd.DataFrame(results).T
    
    print("\n" + "="*80)
    print(f"Model Comparison (Scenario {scenario})")
    print("="*80)
    print(df.to_string())
    print("="*80 + "\n")
    
    return df


def main():
    parser = argparse.ArgumentParser(description='Evaluate DEM-DDPG')
    parser.add_argument('--config', type=str, default='configs/hyperparameters.yaml',
                       help='Path to config file')
    parser.add_argument('--model', type=str, required=True,
                       help='Path to trained model')
    parser.add_argument('--scenario', type=int, default=1, choices=[1, 2, 3],
                       help='Scenario number')
    parser.add_argument('--num_episodes', type=int, default=100,
                       help='Number of evaluation episodes')
    parser.add_argument('--output', type=str, default='eval_results.csv',
                       help='Output CSV file')
    
    args = parser.parse_args()
    
    # Create evaluator
    evaluator = Evaluator(args.config, args.model, args.scenario)
    
    # Evaluate
    metrics, trajectories = evaluator.evaluate(args.num_episodes)
    
    # Print and save results
    evaluator.print_metrics(metrics)
    evaluator.save_metrics(metrics, args.output)


if __name__ == '__main__':
    main()
