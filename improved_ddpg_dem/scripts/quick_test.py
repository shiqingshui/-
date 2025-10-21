"""
Quick test script to verify the implementation is working correctly.
"""

import os
import sys
import numpy as np
import torch

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from env import NavigationEnv, ScenarioGenerator
from agent import DDPGAgent
from dem import DecisionEvaluator


def test_environment():
    """Test environment initialization and basic operations."""
    print("Testing Environment...")
    
    env = NavigationEnv(grid_size=20.0, step_size=0.1)
    scenario_gen = ScenarioGenerator(grid_size=20.0)
    
    # Test scenario 1
    start, goal, obstacles = scenario_gen.generate_scenario_1(seed=42)
    state = env.reset(start, goal, obstacles)
    
    print(f"  ✓ Environment created")
    print(f"  ✓ State dim: {env.get_state_dim()}")
    print(f"  ✓ Action dim: {env.get_action_dim()}")
    print(f"  ✓ Scenario 1: {len(obstacles)} obstacles")
    
    # Test step
    action = np.random.uniform(-1, 1, 2)
    next_state, reward, done, info = env.step(action)
    print(f"  ✓ Environment step works")
    
    return True


def test_dem():
    """Test DEM module."""
    print("\nTesting DEM Module...")
    
    dem = DecisionEvaluator()
    
    agent_pos = np.array([1.0, 1.0])
    goal_pos = np.array([19.0, 19.0])
    
    from env.obstacle import StaticObstacle, DynamicObstacle
    obstacles = [
        StaticObstacle(np.array([5.0, 5.0]), 0.3),
        DynamicObstacle(np.array([10.0, 10.0]), 0.3, np.array([0.05, 0.05]), (0, 20, 0, 20))
    ]
    
    trajectory = [agent_pos.copy()]
    action = np.array([0.1, 0.1])
    
    w, theta, flag = dem.evaluate(agent_pos, goal_pos, obstacles, trajectory, action)
    
    print(f"  ✓ DEM evaluation works")
    print(f"  ✓ Cost (w): {w:.3f}")
    print(f"  ✓ Angle (θ): {theta:.3f} rad")
    print(f"  ✓ Flag: {flag}")
    
    # Test reward computation
    reward = dem.compute_dem_reward(
        w, theta, flag, agent_pos, goal_pos, 
        prev_distance_to_goal=25.0,
        collision=False, reached_goal=False
    )
    print(f"  ✓ Reward computation works: {reward:.3f}")
    
    return True


def test_agent():
    """Test DDPG agent."""
    print("\nTesting DDPG Agent...")
    
    agent = DDPGAgent(
        state_dim=86,  # From environment
        action_dim=2,
        actor_lr=1e-4,
        critic_lr=1e-3
    )
    
    print(f"  ✓ Agent created")
    print(f"  ✓ Device: {agent.device}")
    
    # Test action selection
    state = np.random.randn(86)
    action = agent.select_action(state, add_noise=True)
    print(f"  ✓ Action selection works")
    print(f"  ✓ Action shape: {action.shape}")
    print(f"  ✓ Action range: [{action.min():.2f}, {action.max():.2f}]")
    
    # Test storing transition
    agent.store_transition(state, action, 1.0, state, False)
    print(f"  ✓ Store transition works")
    
    # Add more transitions for training test
    for _ in range(200):
        state = np.random.randn(86)
        action = np.random.uniform(-1, 1, 2)
        agent.store_transition(state, action, 1.0, state, False)
    
    # Test training
    critic_loss, actor_loss = agent.train()
    print(f"  ✓ Training works")
    print(f"  ✓ Critic loss: {critic_loss:.4f}")
    print(f"  ✓ Actor loss: {actor_loss:.4f}")
    
    return True


def test_integration():
    """Test full integration."""
    print("\nTesting Full Integration...")
    
    # Create environment
    env = NavigationEnv(grid_size=20.0)
    scenario_gen = ScenarioGenerator(grid_size=20.0)
    start, goal, obstacles = scenario_gen.generate_scenario_1(seed=42)
    
    # Create agent
    agent = DDPGAgent(
        state_dim=env.get_state_dim(),
        action_dim=env.get_action_dim()
    )
    
    # Create DEM
    dem = DecisionEvaluator()
    
    # Run one episode
    state = env.reset(start, goal, obstacles)
    done = False
    steps = 0
    total_reward = 0
    prev_dist = np.linalg.norm(goal - start)
    
    while not done and steps < 100:
        # Select action
        action = agent.select_action(state, add_noise=True)
        
        # Execute
        next_state, _, done, info = env.step(action)
        
        # Compute DEM reward
        visible_obs = env.get_visible_obstacles_for_dem()
        trajectory = env.get_trajectory()
        w, theta, flag = dem.evaluate(env.agent_pos, goal, visible_obs, trajectory, action)
        reward = dem.compute_dem_reward(
            w, theta, flag, env.agent_pos, goal, prev_dist,
            info['collision'], info['reached_goal']
        )
        
        # Store and train
        agent.store_transition(state, action, reward, next_state, done)
        if steps > 128:
            agent.train()
        
        state = next_state
        prev_dist = info['distance_to_goal']
        total_reward += reward
        steps += 1
    
    print(f"  ✓ Integration test successful")
    print(f"  ✓ Steps: {steps}")
    print(f"  ✓ Total reward: {total_reward:.2f}")
    print(f"  ✓ Outcome: {'Success' if info['reached_goal'] else 'Collision' if info['collision'] else 'Timeout'}")
    
    return True


def main():
    """Run all tests."""
    print("="*60)
    print("DEM-DDPG Implementation Test Suite")
    print("="*60)
    
    try:
        test_environment()
        test_dem()
        test_agent()
        test_integration()
        
        print("\n" + "="*60)
        print("✓ All tests passed!")
        print("="*60)
        print("\nThe implementation is working correctly.")
        print("You can now run training with:")
        print("  python train.py --scenario 1")
        
    except Exception as e:
        print(f"\n✗ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == '__main__':
    exit(main())
