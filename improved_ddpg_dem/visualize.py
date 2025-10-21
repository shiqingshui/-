"""
Visualization script for trained models.
"""

import os
import numpy as np
import torch
import yaml
import argparse
from tqdm import tqdm

from env import NavigationEnv, ScenarioGenerator
from agent import DDPGAgent
from viz import Visualizer2D
from viz.unity_interface import UnityInterface


def visualize_episodes(config_path: str, model_path: str, scenario: int,
                       num_episodes: int = 5, export_unity: bool = False,
                       save_dir: str = 'visualizations'):
    """
    Visualize multiple episodes with a trained model.
    
    Args:
        config_path: Path to config file
        model_path: Path to trained model
        scenario: Scenario number
        num_episodes: Number of episodes to visualize
        export_unity: Whether to export for Unity3D
        save_dir: Directory to save visualizations
    """
    # Load config
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    # Initialize environment
    env_config = config['environment']
    env = NavigationEnv(
        grid_size=env_config['grid_size'],
        step_size=env_config['step_size'],
        observation_radius=env_config['observation_radius'],
        observation_angle=env_config['observation_angle'],
        agent_radius=env_config['agent_radius'],
        goal_threshold=env_config['goal_threshold'],
        max_steps=env_config['max_steps']
    )
    
    # Initialize scenario generator
    scenario_gen = ScenarioGenerator(
        grid_size=env_config['grid_size'],
        obstacle_radius=env_config['obstacle_radius'],
        agent_radius=env_config['agent_radius'],
        goal_threshold=env_config['goal_threshold']
    )
    
    # Initialize agent
    ddpg_config = config['ddpg']
    actor_config = config['actor']
    critic_config = config['critic']
    
    agent = DDPGAgent(
        state_dim=env.get_state_dim(),
        action_dim=env.get_action_dim(),
        actor_lr=actor_config['learning_rate'],
        critic_lr=critic_config['learning_rate'],
        gamma=ddpg_config['gamma'],
        tau=ddpg_config['tau'],
        buffer_size=ddpg_config['buffer_size'],
        batch_size=ddpg_config['batch_size'],
        hidden_dims=actor_config['hidden_layers']
    )
    
    # Load model
    agent.load(model_path)
    agent.set_training_mode(False)
    
    # Initialize visualizers
    viz = Visualizer2D(grid_size=env_config['grid_size'])
    unity = UnityInterface(grid_size=env_config['grid_size'])
    
    # Create save directory
    os.makedirs(save_dir, exist_ok=True)
    
    print(f"Visualizing {num_episodes} episodes...")
    
    successful_trajectories = []
    
    for ep in tqdm(range(num_episodes)):
        # Generate scenario
        if scenario == 1:
            start_pos, goal_pos, obstacles = scenario_gen.generate_scenario_1(seed=ep)
        elif scenario == 2:
            start_pos, goal_pos, obstacles = scenario_gen.generate_scenario_2(seed=ep)
        elif scenario == 3:
            start_pos, goal_pos, obstacles = scenario_gen.generate_scenario_3(
                seed=ep, 
                dynamic_speed=config['scenarios']['scenario_3']['dynamic_obstacle_speed']
            )
        else:
            raise ValueError(f"Unknown scenario: {scenario}")
        
        # Run episode
        state = env.reset(start_pos, goal_pos, obstacles)
        done = False
        trajectory = [start_pos.copy()]
        
        while not done:
            action = agent.select_action(state, add_noise=False)
            next_state, _, done, info = env.step(action)
            trajectory.append(env.agent_pos.copy())
            state = next_state
        
        # Visualize
        success_str = "success" if info['reached_goal'] else "collision" if info['collision'] else "timeout"
        title = f"Episode {ep+1} - {success_str.capitalize()} (Steps: {len(trajectory)})"
        
        viz.plot_environment(
            start_pos, goal_pos, obstacles, trajectory,
            title=title,
            save_path=f"{save_dir}/episode_{ep+1}_{success_str}.png",
            show=False
        )
        
        # Export to Unity if requested
        if export_unity and info['reached_goal']:
            unity.export_scenario(
                start_pos, goal_pos, obstacles, trajectory,
                output_path=f"{save_dir}/episode_{ep+1}_unity.json"
            )
        
        if info['reached_goal']:
            successful_trajectories.append({
                'trajectory': trajectory,
                'obstacles': obstacles,
                'start': start_pos,
                'goal': goal_pos
            })
    
    print(f"\nVisualizations saved to {save_dir}/")
    
    # Create a comparison plot if multiple successful episodes
    if len(successful_trajectories) >= 2:
        # Use first episode's environment
        ref = successful_trajectories[0]
        trajectories = [ep['trajectory'] for ep in successful_trajectories[:5]]
        labels = [f"Episode {i+1}" for i in range(len(trajectories))]
        
        viz.plot_multiple_trajectories(
            ref['start'], ref['goal'], ref['obstacles'],
            trajectories, labels,
            title="Trajectory Comparison",
            save_path=f"{save_dir}/comparison.png",
            show=False
        )
    
    return successful_trajectories


def main():
    parser = argparse.ArgumentParser(description='Visualize DEM-DDPG trajectories')
    parser.add_argument('--config', type=str, default='configs/hyperparameters.yaml',
                       help='Path to config file')
    parser.add_argument('--model', type=str, required=True,
                       help='Path to trained model')
    parser.add_argument('--scenario', type=int, default=1, choices=[1, 2, 3],
                       help='Scenario number')
    parser.add_argument('--num_episodes', type=int, default=5,
                       help='Number of episodes to visualize')
    parser.add_argument('--export_unity', action='store_true',
                       help='Export data for Unity3D visualization')
    parser.add_argument('--save_dir', type=str, default='visualizations',
                       help='Directory to save visualizations')
    
    args = parser.parse_args()
    
    visualize_episodes(
        args.config,
        args.model,
        args.scenario,
        args.num_episodes,
        args.export_unity,
        args.save_dir
    )


if __name__ == '__main__':
    main()
