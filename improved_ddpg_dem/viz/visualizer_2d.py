"""
2D visualization using matplotlib for trajectory and environment display.
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.animation import FuncAnimation
from typing import List, Tuple
import os


class Visualizer2D:
    """
    2D visualizer for navigation environment and trajectories.
    
    Displays:
    - Blue circle: Start position
    - Green circle: Goal position
    - Red circles: Obstacles (bombs in paper visualization)
    - Blue line: Agent trajectory
    """
    
    def __init__(self, grid_size: float = 20.0, figsize: Tuple[int, int] = (10, 10)):
        """
        Args:
            grid_size: Size of environment
            figsize: Figure size
        """
        self.grid_size = grid_size
        self.figsize = figsize
    
    def plot_environment(self, start_pos: np.ndarray, goal_pos: np.ndarray,
                        obstacles: List, trajectory: List[np.ndarray] = None,
                        title: str = "Navigation Environment",
                        save_path: str = None, show: bool = True):
        """
        Plot static view of environment with optional trajectory.
        
        Args:
            start_pos: Start position [x, y]
            goal_pos: Goal position [x, y]
            obstacles: List of Obstacle objects
            trajectory: Optional trajectory to plot
            title: Plot title
            save_path: Path to save figure
            show: Whether to display plot
        """
        fig, ax = plt.subplots(figsize=self.figsize)
        
        # Set axis limits
        ax.set_xlim(0, self.grid_size)
        ax.set_ylim(0, self.grid_size)
        ax.set_aspect('equal')
        ax.grid(True, alpha=0.3)
        ax.set_xlabel('X Position')
        ax.set_ylabel('Y Position')
        ax.set_title(title)
        
        # Draw obstacles
        for obs in obstacles:
            if obs.is_dynamic:
                # Dynamic obstacles in orange
                circle = patches.Circle(obs.position, obs.radius, 
                                       color='orange', alpha=0.6, 
                                       edgecolor='red', linewidth=2,
                                       label='Dynamic Obstacle' if obs == obstacles[0] else "")
            else:
                # Static obstacles in red
                circle = patches.Circle(obs.position, obs.radius, 
                                       color='red', alpha=0.5,
                                       label='Static Obstacle' if obs == obstacles[0] else "")
            ax.add_patch(circle)
        
        # Draw start position (blue circle)
        start_circle = patches.Circle(start_pos, 0.3, color='blue', 
                                     alpha=0.7, edgecolor='darkblue', 
                                     linewidth=2, label='Start')
        ax.add_patch(start_circle)
        
        # Draw goal position (green circle)
        goal_circle = patches.Circle(goal_pos, 0.3, color='green', 
                                    alpha=0.7, edgecolor='darkgreen', 
                                    linewidth=2, label='Goal')
        ax.add_patch(goal_circle)
        
        # Draw trajectory if provided
        if trajectory is not None and len(trajectory) > 0:
            traj_array = np.array(trajectory)
            ax.plot(traj_array[:, 0], traj_array[:, 1], 
                   'b-', linewidth=2, alpha=0.7, label='Trajectory')
            # Mark final position
            ax.plot(traj_array[-1, 0], traj_array[-1, 1], 
                   'bo', markersize=8, label='Final Position')
        
        # Add legend (avoid duplicates)
        handles, labels = ax.get_legend_handles_labels()
        by_label = dict(zip(labels, handles))
        ax.legend(by_label.values(), by_label.keys(), loc='upper right')
        
        plt.tight_layout()
        
        if save_path:
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            print(f"Saved visualization to {save_path}")
        
        if show:
            plt.show()
        else:
            plt.close()
    
    def plot_multiple_trajectories(self, start_pos: np.ndarray, goal_pos: np.ndarray,
                                   obstacles: List, trajectories: List[List[np.ndarray]],
                                   labels: List[str] = None,
                                   title: str = "Trajectory Comparison",
                                   save_path: str = None, show: bool = True):
        """
        Plot multiple trajectories for comparison.
        
        Args:
            start_pos: Start position
            goal_pos: Goal position
            obstacles: List of obstacles
            trajectories: List of trajectories
            labels: Labels for each trajectory
            title: Plot title
            save_path: Path to save
            show: Whether to display
        """
        fig, ax = plt.subplots(figsize=self.figsize)
        
        # Set axis
        ax.set_xlim(0, self.grid_size)
        ax.set_ylim(0, self.grid_size)
        ax.set_aspect('equal')
        ax.grid(True, alpha=0.3)
        ax.set_xlabel('X Position')
        ax.set_ylabel('Y Position')
        ax.set_title(title)
        
        # Draw obstacles
        for obs in obstacles:
            color = 'orange' if obs.is_dynamic else 'red'
            circle = patches.Circle(obs.position, obs.radius, 
                                   color=color, alpha=0.4)
            ax.add_patch(circle)
        
        # Draw start and goal
        start_circle = patches.Circle(start_pos, 0.3, color='blue', 
                                     edgecolor='darkblue', linewidth=2)
        ax.add_patch(start_circle)
        goal_circle = patches.Circle(goal_pos, 0.3, color='green', 
                                    edgecolor='darkgreen', linewidth=2)
        ax.add_patch(goal_circle)
        
        # Draw trajectories
        colors = plt.cm.tab10(np.linspace(0, 1, len(trajectories)))
        
        if labels is None:
            labels = [f"Trajectory {i+1}" for i in range(len(trajectories))]
        
        for i, (traj, label) in enumerate(zip(trajectories, labels)):
            if len(traj) > 0:
                traj_array = np.array(traj)
                ax.plot(traj_array[:, 0], traj_array[:, 1], 
                       color=colors[i], linewidth=2, alpha=0.7, label=label)
        
        ax.legend(loc='upper right')
        plt.tight_layout()
        
        if save_path:
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
        
        if show:
            plt.show()
        else:
            plt.close()
    
    def create_animation(self, start_pos: np.ndarray, goal_pos: np.ndarray,
                        obstacles: List, trajectory: List[np.ndarray],
                        save_path: str = None, interval: int = 50):
        """
        Create animation of trajectory.
        
        Args:
            start_pos: Start position
            goal_pos: Goal position
            obstacles: List of obstacles
            trajectory: Trajectory to animate
            save_path: Path to save animation
            interval: Frame interval in ms
        """
        fig, ax = plt.subplots(figsize=self.figsize)
        
        # Set axis
        ax.set_xlim(0, self.grid_size)
        ax.set_ylim(0, self.grid_size)
        ax.set_aspect('equal')
        ax.grid(True, alpha=0.3)
        ax.set_xlabel('X Position')
        ax.set_ylabel('Y Position')
        ax.set_title('Navigation Animation')
        
        # Draw static elements
        for obs in obstacles:
            color = 'orange' if obs.is_dynamic else 'red'
            circle = patches.Circle(obs.position, obs.radius, 
                                   color=color, alpha=0.5)
            ax.add_patch(circle)
        
        start_circle = patches.Circle(start_pos, 0.3, color='blue')
        ax.add_patch(start_circle)
        goal_circle = patches.Circle(goal_pos, 0.3, color='green')
        ax.add_patch(goal_circle)
        
        # Initialize trajectory line and agent marker
        line, = ax.plot([], [], 'b-', linewidth=2, alpha=0.7)
        agent_marker, = ax.plot([], [], 'bo', markersize=10)
        
        def init():
            line.set_data([], [])
            agent_marker.set_data([], [])
            return line, agent_marker
        
        def update(frame):
            # Update trajectory line
            traj_array = np.array(trajectory[:frame+1])
            line.set_data(traj_array[:, 0], traj_array[:, 1])
            
            # Update agent position
            agent_marker.set_data([trajectory[frame][0]], [trajectory[frame][1]])
            
            return line, agent_marker
        
        anim = FuncAnimation(fig, update, init_func=init,
                           frames=len(trajectory), interval=interval,
                           blit=True, repeat=True)
        
        if save_path:
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            anim.save(save_path, writer='pillow', fps=20)
            print(f"Saved animation to {save_path}")
        
        plt.show()
        return anim
    
    def plot_metrics_comparison(self, metrics_dict: dict, 
                               save_path: str = None, show: bool = True):
        """
        Plot comparison of metrics across different methods.
        
        Args:
            metrics_dict: Dictionary of {method_name: metrics}
            save_path: Path to save figure
            show: Whether to display
        """
        methods = list(metrics_dict.keys())
        n_methods = len(methods)
        
        # Extract metrics
        metric_names = ['Success Rate', 'Collision Rate', 'Path Length', 
                       'Smoothness', 'Arrival Time']
        
        fig, axes = plt.subplots(2, 3, figsize=(15, 10))
        axes = axes.flatten()
        
        for idx, metric_name in enumerate(metric_names):
            ax = axes[idx]
            
            means = []
            stds = []
            for method in methods:
                if metric_name.lower().replace(' ', '_') in metrics_dict[method]:
                    metric = metrics_dict[method][metric_name.lower().replace(' ', '_')]
                    means.append(metric['mean'])
                    stds.append(metric['std'])
                else:
                    means.append(0)
                    stds.append(0)
            
            # Bar plot with error bars
            x = np.arange(n_methods)
            ax.bar(x, means, yerr=stds, capsize=5, alpha=0.7)
            ax.set_xticks(x)
            ax.set_xticklabels(methods, rotation=45, ha='right')
            ax.set_ylabel(metric_name)
            ax.set_title(metric_name)
            ax.grid(True, alpha=0.3)
        
        # Remove extra subplot
        fig.delaxes(axes[-1])
        
        plt.tight_layout()
        
        if save_path:
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
        
        if show:
            plt.show()
        else:
            plt.close()
