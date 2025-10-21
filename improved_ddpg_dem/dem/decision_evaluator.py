"""
Decision Evaluation Module (DEM) - Core innovation of the paper.

DEM consists of three components:
1. Cost Evaluation (w): Evaluates obstacle cost based on visibility and dynamics
2. Path Evaluation (θ): Evaluates yaw angle deviation from goal direction
3. Action Evaluation (flag): Identifies effective obstacle avoidance actions
"""

import numpy as np
from typing import List, Tuple, Optional
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from env.obstacle import Obstacle


class DecisionEvaluator:
    """
    Decision Evaluation Module (DEM) that produces triplet (w, θ, flag).
    """
    
    def __init__(self,
                 cost_weight_static: float = 1.0,
                 cost_weight_dynamic: float = 2.0,
                 visibility_decay: float = 0.5,
                 angle_weight: float = 1.0,
                 history_window: int = 10,
                 collision_avoidance_threshold: float = 0.3,
                 observation_radius: float = 3.0):
        """
        Args:
            cost_weight_static: Weight for static obstacle cost
            cost_weight_dynamic: Weight for dynamic obstacle cost (higher)
            visibility_decay: Decay factor for cost with distance
            angle_weight: Weight for path angle evaluation
            history_window: Number of steps to consider in trajectory history
            collision_avoidance_threshold: Threshold for detecting avoidance action
            observation_radius: Observation radius r_o
        """
        self.cost_weight_static = cost_weight_static
        self.cost_weight_dynamic = cost_weight_dynamic
        self.visibility_decay = visibility_decay
        self.angle_weight = angle_weight
        self.history_window = history_window
        self.collision_avoidance_threshold = collision_avoidance_threshold
        self.observation_radius = observation_radius
        
    def evaluate(self,
                 agent_pos: np.ndarray,
                 goal_pos: np.ndarray,
                 visible_obstacles: List[Obstacle],
                 trajectory_history: List[np.ndarray],
                 current_action: Optional[np.ndarray] = None) -> Tuple[float, float, int]:
        """
        Compute the decision evaluation triplet (w, θ, flag).
        
        Args:
            agent_pos: Current agent position [x, y]
            goal_pos: Goal position [x, y]
            visible_obstacles: List of visible obstacles
            trajectory_history: Recent trajectory history
            current_action: Current action (for action evaluation)
            
        Returns:
            w: Obstacle cost evaluation
            theta: Yaw angle (path evaluation)
            flag: Avoidance action flag (0 or 1)
        """
        # 1. Cost Evaluation (w)
        w = self._evaluate_cost(agent_pos, visible_obstacles)
        
        # 2. Path Evaluation (θ - theta, yaw angle)
        theta = self._evaluate_path(agent_pos, goal_pos)
        
        # 3. Action Evaluation (flag)
        flag = self._evaluate_action(agent_pos, visible_obstacles, 
                                     trajectory_history, current_action)
        
        return w, theta, flag
    
    def _evaluate_cost(self, agent_pos: np.ndarray, 
                      visible_obstacles: List[Obstacle]) -> float:
        """
        Cost Evaluation (w): Compute obstacle cost within observation radius.
        
        Dynamic obstacles have higher cost (cost_weight_dynamic > cost_weight_static).
        Cost decays with distance to encourage sparse obstacle regions.
        
        Formula (from paper):
        w = Σ (weight_i * exp(-decay * distance_i))
        where weight_i depends on obstacle type (static/dynamic)
        
        Args:
            agent_pos: Agent position
            visible_obstacles: Visible obstacles
            
        Returns:
            Total obstacle cost w
        """
        if not visible_obstacles:
            return 0.0
        
        total_cost = 0.0
        
        for obs in visible_obstacles:
            distance = np.linalg.norm(obs.position - agent_pos)
            
            # Different weights for static vs dynamic
            if obs.is_dynamic:
                weight = self.cost_weight_dynamic
            else:
                weight = self.cost_weight_static
            
            # Cost decays with distance (exponential decay)
            cost = weight * np.exp(-self.visibility_decay * distance / self.observation_radius)
            total_cost += cost
        
        return total_cost
    
    def _evaluate_path(self, agent_pos: np.ndarray, goal_pos: np.ndarray) -> float:
        """
        Path Evaluation (θ): Compute yaw angle deviation from goal direction.
        
        This measures how well the agent is oriented toward the goal.
        Formula (16) from paper:
        θ = arctan2(goal_y - agent_y, goal_x - agent_x)
        
        Smaller angle deviation is better (more direct path to goal).
        
        Args:
            agent_pos: Agent position
            goal_pos: Goal position
            
        Returns:
            Yaw angle θ in radians
        """
        direction_to_goal = goal_pos - agent_pos
        theta = np.arctan2(direction_to_goal[1], direction_to_goal[0])
        
        return theta
    
    def _evaluate_action(self,
                        agent_pos: np.ndarray,
                        visible_obstacles: List[Obstacle],
                        trajectory_history: List[np.ndarray],
                        current_action: Optional[np.ndarray] = None) -> int:
        """
        Action Evaluation (flag): Determine if current action is an effective
        obstacle avoidance action.
        
        Based on hypothesis from paper (Formula 17):
        If the action increases distance from nearby obstacles while maintaining
        reasonable progress toward goal, flag = 1 (avoidance action).
        
        This gives additional reward to encourage learning effective avoidance.
        
        Args:
            agent_pos: Current agent position
            visible_obstacles: Visible obstacles
            trajectory_history: Recent trajectory
            current_action: Current action taken
            
        Returns:
            flag: 1 if avoidance action, 0 otherwise
        """
        if not visible_obstacles or current_action is None:
            return 0
        
        # Check if there are nearby obstacles (within threshold)
        nearby_obstacles = []
        for obs in visible_obstacles:
            distance = np.linalg.norm(obs.position - agent_pos)
            if distance < self.collision_avoidance_threshold * self.observation_radius:
                nearby_obstacles.append(obs)
        
        if not nearby_obstacles:
            return 0  # No nearby obstacles, not an avoidance situation
        
        # Check trajectory history
        if len(trajectory_history) < 2:
            return 0
        
        # Get previous position
        prev_pos = trajectory_history[-2] if len(trajectory_history) >= 2 else agent_pos
        
        # Check if agent is moving away from nearest obstacle
        nearest_obs = min(nearby_obstacles, 
                         key=lambda obs: np.linalg.norm(obs.position - agent_pos))
        
        prev_distance = np.linalg.norm(nearest_obs.position - prev_pos)
        curr_distance = np.linalg.norm(nearest_obs.position - agent_pos)
        
        # If moving away from obstacle (increasing distance), it's an avoidance action
        if curr_distance > prev_distance:
            return 1
        
        return 0
    
    def compute_dem_reward(self,
                          w: float,
                          theta: float,
                          flag: int,
                          agent_pos: np.ndarray,
                          goal_pos: np.ndarray,
                          prev_distance_to_goal: float,
                          collision: bool,
                          reached_goal: bool,
                          lambda_reach_goal: float = 10.0,
                          lambda_collision: float = -10.0,
                          lambda_step: float = -0.01,
                          lambda_distance: float = 1.0,
                          lambda_angle: float = 0.5,
                          lambda_cost: float = -0.3,
                          lambda_avoidance_bonus: float = 0.5) -> float:
        """
        Compute reward using DEM triplet (w, θ, flag) and multi-objective terms.
        
        Reward function from paper with weighted components (λ_i):
        - Goal reaching reward
        - Collision penalty
        - Step penalty (encourage efficiency)
        - Distance reduction reward
        - Angle alignment reward (based on θ)
        - Obstacle cost penalty (based on w)
        - Avoidance bonus (based on flag)
        
        Args:
            w: Obstacle cost
            theta: Yaw angle to goal
            flag: Avoidance action indicator
            agent_pos: Current position
            goal_pos: Goal position
            prev_distance_to_goal: Previous distance to goal
            collision: Whether collision occurred
            reached_goal: Whether goal was reached
            lambda_*: Reward weights (from config)
            
        Returns:
            Total reward
        """
        reward = 0.0
        
        # Terminal rewards
        if reached_goal:
            reward += lambda_reach_goal
            
        if collision:
            reward += lambda_collision
        
        # Step penalty (encourage shorter paths)
        reward += lambda_step
        
        # Distance reduction reward
        current_distance = np.linalg.norm(goal_pos - agent_pos)
        distance_reduction = prev_distance_to_goal - current_distance
        reward += lambda_distance * distance_reduction
        
        # Angle alignment reward (prefer moving toward goal)
        # Smaller angle deviation from goal direction is better
        direction_to_goal = goal_pos - agent_pos
        if np.linalg.norm(direction_to_goal) > 0:
            goal_angle = np.arctan2(direction_to_goal[1], direction_to_goal[0])
            angle_diff = abs(self._angle_difference(theta, goal_angle))
            # Reward for small angle difference (good alignment)
            angle_reward = lambda_angle * (1.0 - angle_diff / np.pi)
            reward += angle_reward
        
        # Obstacle cost penalty (encourage low-cost regions)
        reward += lambda_cost * w
        
        # Avoidance action bonus (when flag=1)
        if flag == 1:
            reward += lambda_avoidance_bonus
        
        return reward
    
    @staticmethod
    def _angle_difference(angle1: float, angle2: float) -> float:
        """Compute smallest difference between two angles."""
        diff = angle1 - angle2
        while diff > np.pi:
            diff -= 2 * np.pi
        while diff < -np.pi:
            diff += 2 * np.pi
        return diff
