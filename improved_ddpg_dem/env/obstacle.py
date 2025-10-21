"""
Obstacle classes for the navigation environment.
"""

import numpy as np
from typing import Tuple


class Obstacle:
    """Base obstacle class."""
    
    def __init__(self, position: np.ndarray, radius: float, is_dynamic: bool = False):
        """
        Args:
            position: (x, y) position of the obstacle
            radius: Obstacle radius
            is_dynamic: Whether the obstacle moves
        """
        self.position = np.array(position, dtype=np.float32)
        self.radius = radius
        self.is_dynamic = is_dynamic
        
    def get_position(self) -> np.ndarray:
        """Get current position."""
        return self.position.copy()
    
    def update(self, dt: float = 1.0):
        """Update obstacle state (for dynamic obstacles)."""
        pass
    
    def check_collision(self, point: np.ndarray, agent_radius: float) -> bool:
        """Check if a point collides with this obstacle."""
        distance = np.linalg.norm(self.position - point)
        return distance < (self.radius + agent_radius)


class StaticObstacle(Obstacle):
    """Static obstacle that doesn't move."""
    
    def __init__(self, position: np.ndarray, radius: float):
        super().__init__(position, radius, is_dynamic=False)


class DynamicObstacle(Obstacle):
    """Dynamic obstacle that moves with constant velocity."""
    
    def __init__(self, position: np.ndarray, radius: float, 
                 velocity: np.ndarray, bounds: Tuple[float, float, float, float]):
        """
        Args:
            position: Initial (x, y) position
            radius: Obstacle radius
            velocity: (vx, vy) velocity vector
            bounds: (x_min, x_max, y_min, y_max) for boundary bounce
        """
        super().__init__(position, radius, is_dynamic=True)
        self.velocity = np.array(velocity, dtype=np.float32)
        self.bounds = bounds
        
    def update(self, dt: float = 1.0):
        """Update position and handle boundary collisions."""
        # Update position
        self.position += self.velocity * dt
        
        # Bounce off boundaries
        x_min, x_max, y_min, y_max = self.bounds
        
        if self.position[0] - self.radius < x_min or self.position[0] + self.radius > x_max:
            self.velocity[0] = -self.velocity[0]
            self.position[0] = np.clip(self.position[0], 
                                      x_min + self.radius, 
                                      x_max - self.radius)
            
        if self.position[1] - self.radius < y_min or self.position[1] + self.radius > y_max:
            self.velocity[1] = -self.velocity[1]
            self.position[1] = np.clip(self.position[1], 
                                      y_min + self.radius, 
                                      y_max - self.radius)
