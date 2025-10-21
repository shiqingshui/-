"""
Scenario generator for creating different obstacle configurations.
"""

import numpy as np
from typing import List, Tuple
from .obstacle import StaticObstacle, DynamicObstacle


class ScenarioGenerator:
    """Generate different scenarios with fixed random seeds for reproducibility."""
    
    def __init__(self, grid_size: float = 20.0, obstacle_radius: float = 0.3, 
                 agent_radius: float = 0.2, goal_threshold: float = 0.5):
        """
        Args:
            grid_size: Size of the square environment
            obstacle_radius: Default obstacle radius
            agent_radius: Agent radius for collision checking
            goal_threshold: Minimum distance from obstacles to start/goal
        """
        self.grid_size = grid_size
        self.obstacle_radius = obstacle_radius
        self.agent_radius = agent_radius
        self.goal_threshold = goal_threshold
        self.bounds = (0, grid_size, 0, grid_size)
        
    def generate_scenario_1(self, seed: int = 42) -> Tuple[np.ndarray, np.ndarray, List]:
        """
        Generate Scenario 1: 50 static obstacles (sparse).
        
        Returns:
            start_pos: Agent start position
            goal_pos: Goal position
            obstacles: List of Obstacle objects
        """
        np.random.seed(seed)
        
        # Generate start and goal positions
        start_pos = np.array([1.0, 1.0])
        goal_pos = np.array([self.grid_size - 1.0, self.grid_size - 1.0])
        
        # Generate 50 static obstacles
        obstacles = []
        num_obstacles = 50
        
        while len(obstacles) < num_obstacles:
            pos = np.random.uniform(0, self.grid_size, 2)
            
            # Check distance from start and goal
            if (np.linalg.norm(pos - start_pos) < 2.0 or 
                np.linalg.norm(pos - goal_pos) < 2.0):
                continue
                
            # Check overlap with existing obstacles
            overlap = False
            for obs in obstacles:
                if np.linalg.norm(pos - obs.position) < 2 * self.obstacle_radius:
                    overlap = True
                    break
                    
            if not overlap:
                obstacles.append(StaticObstacle(pos, self.obstacle_radius))
                
        return start_pos, goal_pos, obstacles
    
    def generate_scenario_2(self, seed: int = 42) -> Tuple[np.ndarray, np.ndarray, List]:
        """
        Generate Scenario 2: 100 static obstacles (dense, ~2x complexity of Scenario 1).
        
        Returns:
            start_pos: Agent start position
            goal_pos: Goal position
            obstacles: List of Obstacle objects
        """
        np.random.seed(seed)
        
        # Generate start and goal positions
        start_pos = np.array([1.0, 1.0])
        goal_pos = np.array([self.grid_size - 1.0, self.grid_size - 1.0])
        
        # Generate 100 static obstacles
        obstacles = []
        num_obstacles = 100
        
        while len(obstacles) < num_obstacles:
            pos = np.random.uniform(0, self.grid_size, 2)
            
            # Check distance from start and goal
            if (np.linalg.norm(pos - start_pos) < 2.0 or 
                np.linalg.norm(pos - goal_pos) < 2.0):
                continue
                
            # Check overlap with existing obstacles (slightly relaxed for dense scenario)
            overlap = False
            for obs in obstacles:
                if np.linalg.norm(pos - obs.position) < 1.5 * self.obstacle_radius:
                    overlap = True
                    break
                    
            if not overlap:
                obstacles.append(StaticObstacle(pos, self.obstacle_radius))
                
        return start_pos, goal_pos, obstacles
    
    def generate_scenario_3(self, seed: int = 42, 
                           dynamic_speed: float = 0.05) -> Tuple[np.ndarray, np.ndarray, List]:
        """
        Generate Scenario 3: 50 static + 10 dynamic obstacles (mixed).
        
        Args:
            seed: Random seed
            dynamic_speed: Speed of dynamic obstacles
            
        Returns:
            start_pos: Agent start position
            goal_pos: Goal position
            obstacles: List of Obstacle objects (static + dynamic)
        """
        np.random.seed(seed)
        
        # Generate start and goal positions
        start_pos = np.array([1.0, 1.0])
        goal_pos = np.array([self.grid_size - 1.0, self.grid_size - 1.0])
        
        obstacles = []
        
        # Generate 50 static obstacles
        num_static = 50
        while len(obstacles) < num_static:
            pos = np.random.uniform(0, self.grid_size, 2)
            
            if (np.linalg.norm(pos - start_pos) < 2.0 or 
                np.linalg.norm(pos - goal_pos) < 2.0):
                continue
                
            overlap = False
            for obs in obstacles:
                if np.linalg.norm(pos - obs.position) < 2 * self.obstacle_radius:
                    overlap = True
                    break
                    
            if not overlap:
                obstacles.append(StaticObstacle(pos, self.obstacle_radius))
        
        # Generate 10 dynamic obstacles
        num_dynamic = 10
        dynamic_count = 0
        
        while dynamic_count < num_dynamic:
            pos = np.random.uniform(2.0, self.grid_size - 2.0, 2)
            
            if (np.linalg.norm(pos - start_pos) < 2.0 or 
                np.linalg.norm(pos - goal_pos) < 2.0):
                continue
            
            # Random velocity direction
            angle = np.random.uniform(0, 2 * np.pi)
            velocity = dynamic_speed * np.array([np.cos(angle), np.sin(angle)])
            
            overlap = False
            for obs in obstacles:
                if np.linalg.norm(pos - obs.position) < 2 * self.obstacle_radius:
                    overlap = True
                    break
                    
            if not overlap:
                obstacles.append(DynamicObstacle(pos, self.obstacle_radius, 
                                                velocity, self.bounds))
                dynamic_count += 1
                
        return start_pos, goal_pos, obstacles
    
    def generate_random_scenario(self, num_static: int, num_dynamic: int = 0,
                                 seed: int = None) -> Tuple[np.ndarray, np.ndarray, List]:
        """
        Generate a random scenario with specified number of obstacles.
        
        Args:
            num_static: Number of static obstacles
            num_dynamic: Number of dynamic obstacles
            seed: Random seed (optional)
            
        Returns:
            start_pos, goal_pos, obstacles
        """
        if seed is not None:
            np.random.seed(seed)
            
        start_pos = np.random.uniform(1.0, 3.0, 2)
        goal_pos = np.random.uniform(self.grid_size - 3.0, self.grid_size - 1.0, 2)
        
        obstacles = []
        
        # Static obstacles
        for _ in range(num_static):
            while True:
                pos = np.random.uniform(0, self.grid_size, 2)
                if (np.linalg.norm(pos - start_pos) > 2.0 and 
                    np.linalg.norm(pos - goal_pos) > 2.0):
                    obstacles.append(StaticObstacle(pos, self.obstacle_radius))
                    break
        
        # Dynamic obstacles
        for _ in range(num_dynamic):
            while True:
                pos = np.random.uniform(2.0, self.grid_size - 2.0, 2)
                angle = np.random.uniform(0, 2 * np.pi)
                velocity = 0.05 * np.array([np.cos(angle), np.sin(angle)])
                
                if (np.linalg.norm(pos - start_pos) > 2.0 and 
                    np.linalg.norm(pos - goal_pos) > 2.0):
                    obstacles.append(DynamicObstacle(pos, self.obstacle_radius,
                                                    velocity, self.bounds))
                    break
                    
        return start_pos, goal_pos, obstacles
