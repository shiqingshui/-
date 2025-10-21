"""
Navigation environment for DEM-DDPG training.
"""

import numpy as np
from typing import List, Tuple, Dict, Optional
from .obstacle import Obstacle


class NavigationEnv:
    """
    2D omnidirectional navigation environment with static and dynamic obstacles.
    
    State space: [agent_x, agent_y, goal_x, goal_y, distance_to_goal, angle_to_goal,
                  obstacle_observations (within r_o radius)]
    Action space: [delta_x, delta_y] in [-1, 1]^2
    """
    
    def __init__(self, 
                 grid_size: float = 20.0,
                 step_size: float = 0.1,
                 observation_radius: float = 3.0,
                 observation_angle: float = 180.0,
                 agent_radius: float = 0.2,
                 goal_threshold: float = 0.5,
                 max_steps: int = 500,
                 max_obstacles_observed: int = 20):
        """
        Args:
            grid_size: Size of square environment
            step_size: STEP - maximum movement per action
            observation_radius: r_o - effective observation radius
            observation_angle: θ_o - observation angle in degrees
            agent_radius: Agent collision radius
            goal_threshold: Distance to goal for success
            max_steps: Maximum steps per episode
            max_obstacles_observed: Maximum number of obstacles in state
        """
        self.grid_size = grid_size
        self.step_size = step_size
        self.observation_radius = observation_radius
        self.observation_angle = np.deg2rad(observation_angle)
        self.agent_radius = agent_radius
        self.goal_threshold = goal_threshold
        self.max_steps = max_steps
        self.max_obstacles_observed = max_obstacles_observed
        
        # State
        self.agent_pos = None
        self.goal_pos = None
        self.obstacles: List[Obstacle] = []
        self.current_step = 0
        self.trajectory_history = []
        
        # State and action dimensions
        # State: [agent_x, agent_y, goal_x, goal_y, dist_to_goal, angle_to_goal,
        #         obstacle_1_info, ..., obstacle_N_info]
        # Each obstacle info: [relative_x, relative_y, distance, is_dynamic]
        self.state_dim = 6 + max_obstacles_observed * 4
        self.action_dim = 2
        
    def reset(self, start_pos: np.ndarray, goal_pos: np.ndarray, 
              obstacles: List[Obstacle]) -> np.ndarray:
        """
        Reset environment with new configuration.
        
        Args:
            start_pos: Agent start position [x, y]
            goal_pos: Goal position [x, y]
            obstacles: List of Obstacle objects
            
        Returns:
            Initial state observation
        """
        self.agent_pos = np.array(start_pos, dtype=np.float32)
        self.goal_pos = np.array(goal_pos, dtype=np.float32)
        self.obstacles = obstacles
        self.current_step = 0
        self.trajectory_history = [self.agent_pos.copy()]
        
        return self._get_observation()
    
    def step(self, action: np.ndarray) -> Tuple[np.ndarray, float, bool, Dict]:
        """
        Execute action and return next state.
        
        Args:
            action: [delta_x, delta_y] in [-1, 1]^2
            
        Returns:
            next_state: Next observation
            reward: Reward (computed externally with DEM)
            done: Whether episode is finished
            info: Additional information
        """
        # Clip and scale action
        action = np.clip(action, -1.0, 1.0)
        delta_pos = action * self.step_size
        
        # Update agent position
        new_pos = self.agent_pos + delta_pos
        new_pos = np.clip(new_pos, 0, self.grid_size)  # Keep within bounds
        
        # Update dynamic obstacles
        for obs in self.obstacles:
            if obs.is_dynamic:
                obs.update()
        
        # Check collision
        collision = self._check_collision(new_pos)
        
        # Update position only if no collision
        if not collision:
            self.agent_pos = new_pos
            
        self.trajectory_history.append(self.agent_pos.copy())
        self.current_step += 1
        
        # Check termination conditions
        distance_to_goal = np.linalg.norm(self.agent_pos - self.goal_pos)
        reached_goal = distance_to_goal < self.goal_threshold
        timeout = self.current_step >= self.max_steps
        done = collision or reached_goal or timeout
        
        # Get next observation
        next_state = self._get_observation()
        
        # Info dictionary
        info = {
            'collision': collision,
            'reached_goal': reached_goal,
            'timeout': timeout,
            'distance_to_goal': distance_to_goal,
            'steps': self.current_step,
            'trajectory': self.trajectory_history.copy()
        }
        
        # Reward is set to 0 here - will be computed by DEM module
        reward = 0.0
        
        return next_state, reward, done, info
    
    def _get_observation(self) -> np.ndarray:
        """
        Get current state observation.
        
        Returns:
            State vector with agent, goal, and obstacle information
        """
        # Basic info
        distance_to_goal = np.linalg.norm(self.goal_pos - self.agent_pos)
        angle_to_goal = np.arctan2(self.goal_pos[1] - self.agent_pos[1],
                                   self.goal_pos[0] - self.agent_pos[0])
        
        state = [
            self.agent_pos[0] / self.grid_size,  # Normalized
            self.agent_pos[1] / self.grid_size,
            self.goal_pos[0] / self.grid_size,
            self.goal_pos[1] / self.grid_size,
            distance_to_goal / self.grid_size,
            angle_to_goal / np.pi  # Normalized to [-1, 1]
        ]
        
        # Get visible obstacles
        visible_obstacles = self._get_visible_obstacles()
        
        # Add obstacle information
        for i in range(self.max_obstacles_observed):
            if i < len(visible_obstacles):
                obs = visible_obstacles[i]
                rel_pos = obs.position - self.agent_pos
                distance = np.linalg.norm(rel_pos)
                
                state.extend([
                    rel_pos[0] / self.observation_radius,  # Normalized
                    rel_pos[1] / self.observation_radius,
                    distance / self.observation_radius,
                    1.0 if obs.is_dynamic else 0.0
                ])
            else:
                # Padding for empty obstacle slots
                state.extend([0.0, 0.0, 0.0, 0.0])
        
        return np.array(state, dtype=np.float32)
    
    def _get_visible_obstacles(self) -> List[Obstacle]:
        """
        Get obstacles within observation radius and angle.
        
        Returns:
            List of visible obstacles, sorted by distance
        """
        visible = []
        
        for obs in self.obstacles:
            rel_pos = obs.position - self.agent_pos
            distance = np.linalg.norm(rel_pos)
            
            # Check if within observation radius
            if distance > self.observation_radius:
                continue
            
            # Check if within observation angle (relative to goal direction)
            goal_direction = self.goal_pos - self.agent_pos
            if np.linalg.norm(goal_direction) > 0:
                goal_angle = np.arctan2(goal_direction[1], goal_direction[0])
                obs_angle = np.arctan2(rel_pos[1], rel_pos[0])
                angle_diff = abs(self._angle_difference(obs_angle, goal_angle))
                
                if angle_diff > self.observation_angle / 2:
                    continue
            
            visible.append((distance, obs))
        
        # Sort by distance and return obstacles
        visible.sort(key=lambda x: x[0])
        return [obs for _, obs in visible[:self.max_obstacles_observed]]
    
    def _check_collision(self, position: np.ndarray) -> bool:
        """Check if position collides with any obstacle."""
        for obs in self.obstacles:
            if obs.check_collision(position, self.agent_radius):
                return True
        return False
    
    @staticmethod
    def _angle_difference(angle1: float, angle2: float) -> float:
        """Compute smallest difference between two angles."""
        diff = angle1 - angle2
        while diff > np.pi:
            diff -= 2 * np.pi
        while diff < -np.pi:
            diff += 2 * np.pi
        return diff
    
    def get_state_dim(self) -> int:
        """Get state dimension."""
        return self.state_dim
    
    def get_action_dim(self) -> int:
        """Get action dimension."""
        return self.action_dim
    
    def get_trajectory(self) -> List[np.ndarray]:
        """Get current trajectory history."""
        return self.trajectory_history.copy()
    
    def get_visible_obstacles_for_dem(self) -> List[Obstacle]:
        """Get visible obstacles for DEM computation."""
        return self._get_visible_obstacles()
