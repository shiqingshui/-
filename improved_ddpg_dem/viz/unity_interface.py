"""
Unity3D interface for 3D visualization.

This module provides data export for Unity3D visualization.
The actual Unity rendering is done separately in Unity editor.
"""

import json
import numpy as np
from typing import List, Dict


class UnityInterface:
    """
    Interface for exporting data to Unity3D for visualization.
    
    Exports environment state and trajectories in JSON format
    that can be imported into Unity3D for 3D rendering.
    """
    
    def __init__(self, grid_size: float = 20.0):
        """
        Args:
            grid_size: Environment grid size
        """
        self.grid_size = grid_size
    
    def export_scenario(self, start_pos: np.ndarray, goal_pos: np.ndarray,
                       obstacles: List, trajectory: List[np.ndarray] = None,
                       output_path: str = 'unity_export.json'):
        """
        Export scenario to JSON for Unity3D.
        
        Args:
            start_pos: Start position
            goal_pos: Goal position
            obstacles: List of obstacles
            trajectory: Optional trajectory
            output_path: Output JSON file path
        """
        data = {
            'grid_size': self.grid_size,
            'start_position': {
                'x': float(start_pos[0]),
                'y': 0.0,  # Ground level
                'z': float(start_pos[1])
            },
            'goal_position': {
                'x': float(goal_pos[0]),
                'y': 0.0,
                'z': float(goal_pos[1])
            },
            'obstacles': [],
            'trajectory': []
        }
        
        # Add obstacles
        for obs in obstacles:
            obstacle_data = {
                'position': {
                    'x': float(obs.position[0]),
                    'y': 0.0,
                    'z': float(obs.position[1])
                },
                'radius': float(obs.radius),
                'is_dynamic': obs.is_dynamic
            }
            
            if obs.is_dynamic and hasattr(obs, 'velocity'):
                obstacle_data['velocity'] = {
                    'x': float(obs.velocity[0]),
                    'y': 0.0,
                    'z': float(obs.velocity[1])
                }
            
            data['obstacles'].append(obstacle_data)
        
        # Add trajectory
        if trajectory is not None:
            for pos in trajectory:
                data['trajectory'].append({
                    'x': float(pos[0]),
                    'y': 0.0,
                    'z': float(pos[1])
                })
        
        # Save to JSON
        with open(output_path, 'w') as f:
            json.dump(data, f, indent=2)
        
        print(f"Exported scenario to {output_path} for Unity3D")
        
        return data
    
    def export_comparison(self, start_pos: np.ndarray, goal_pos: np.ndarray,
                         obstacles: List, trajectories: Dict[str, List[np.ndarray]],
                         output_path: str = 'unity_comparison.json'):
        """
        Export multiple trajectories for comparison in Unity3D.
        
        Args:
            start_pos: Start position
            goal_pos: Goal position
            obstacles: List of obstacles
            trajectories: Dictionary of {method_name: trajectory}
            output_path: Output JSON file path
        """
        data = {
            'grid_size': self.grid_size,
            'start_position': {
                'x': float(start_pos[0]),
                'y': 0.0,
                'z': float(start_pos[1])
            },
            'goal_position': {
                'x': float(goal_pos[0]),
                'y': 0.0,
                'z': float(goal_pos[1])
            },
            'obstacles': [],
            'trajectories': {}
        }
        
        # Add obstacles
        for obs in obstacles:
            obstacle_data = {
                'position': {
                    'x': float(obs.position[0]),
                    'y': 0.0,
                    'z': float(obs.position[1])
                },
                'radius': float(obs.radius),
                'is_dynamic': obs.is_dynamic
            }
            data['obstacles'].append(obstacle_data)
        
        # Add trajectories
        for method_name, trajectory in trajectories.items():
            data['trajectories'][method_name] = []
            for pos in trajectory:
                data['trajectories'][method_name].append({
                    'x': float(pos[0]),
                    'y': 0.0,
                    'z': float(pos[1])
                })
        
        # Save to JSON
        with open(output_path, 'w') as f:
            json.dump(data, f, indent=2)
        
        print(f"Exported comparison to {output_path} for Unity3D")
        
        return data


# Unity C# script template (for reference)
UNITY_SCRIPT_TEMPLATE = """
/*
 * Unity C# Script Template for Importing Navigation Data
 * 
 * Place this script in your Unity Assets folder and attach to a GameObject.
 * Set the jsonFilePath to your exported JSON file.
 */

using System.Collections.Generic;
using UnityEngine;
using System.IO;

[System.Serializable]
public class Position
{
    public float x, y, z;
    public Vector3 ToVector3() => new Vector3(x, y, z);
}

[System.Serializable]
public class ObstacleData
{
    public Position position;
    public float radius;
    public bool is_dynamic;
}

[System.Serializable]
public class NavigationData
{
    public float grid_size;
    public Position start_position;
    public Position goal_position;
    public List<ObstacleData> obstacles;
    public List<Position> trajectory;
}

public class NavigationVisualizer : MonoBehaviour
{
    public string jsonFilePath = "unity_export.json";
    public GameObject obstaclePrefab;
    public GameObject agentPrefab;
    public Material trajectoryMaterial;
    
    void Start()
    {
        LoadAndVisualize();
    }
    
    void LoadAndVisualize()
    {
        string json = File.ReadAllText(jsonFilePath);
        NavigationData data = JsonUtility.FromJson<NavigationData>(json);
        
        // Create start marker
        GameObject start = GameObject.CreatePrimitive(PrimitiveType.Sphere);
        start.transform.position = data.start_position.ToVector3();
        start.GetComponent<Renderer>().material.color = Color.blue;
        
        // Create goal marker
        GameObject goal = GameObject.CreatePrimitive(PrimitiveType.Sphere);
        goal.transform.position = data.goal_position.ToVector3();
        goal.GetComponent<Renderer>().material.color = Color.green;
        
        // Create obstacles
        foreach (var obs in data.obstacles)
        {
            GameObject obstacle = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            obstacle.transform.position = obs.position.ToVector3();
            obstacle.transform.localScale = new Vector3(obs.radius * 2, 1, obs.radius * 2);
            obstacle.GetComponent<Renderer>().material.color = 
                obs.is_dynamic ? Color.yellow : Color.red;
        }
        
        // Draw trajectory
        if (data.trajectory != null && data.trajectory.Count > 0)
        {
            LineRenderer lr = gameObject.AddComponent<LineRenderer>();
            lr.positionCount = data.trajectory.Count;
            lr.material = trajectoryMaterial;
            lr.startWidth = 0.1f;
            lr.endWidth = 0.1f;
            
            for (int i = 0; i < data.trajectory.Count; i++)
            {
                lr.SetPosition(i, data.trajectory[i].ToVector3());
            }
        }
    }
}
"""
