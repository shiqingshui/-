"""
Script to compare all trained models and generate result tables.
Reproduces Tables 2-5 from the paper.
"""

import os
import sys
import numpy as np
import pandas as pd
import yaml

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from eval import Evaluator


def evaluate_model(config_path, model_path, scenario, num_episodes=100):
    """Evaluate a single model."""
    try:
        evaluator = Evaluator(config_path, model_path, scenario)
        metrics, _ = evaluator.evaluate(num_episodes)
        return metrics
    except Exception as e:
        print(f"Error evaluating {model_path}: {e}")
        return None


def format_metric(mean, std):
    """Format metric as 'mean ± std'."""
    return f"{mean:.3f} ± {std:.3f}"


def generate_comparison_table(scenario, model_paths, config_path='configs/hyperparameters.yaml'):
    """
    Generate comparison table for a scenario.
    
    Args:
        scenario: Scenario number
        model_paths: Dictionary of {method_name: model_path}
        config_path: Path to config file
        
    Returns:
        DataFrame with comparison results
    """
    results = {}
    
    # Fixed seeds for fair comparison
    np.random.seed(42)
    seeds = list(range(100))
    
    for method_name, model_path in model_paths.items():
        if not os.path.exists(model_path):
            print(f"Warning: Model not found: {model_path}")
            continue
        
        print(f"Evaluating {method_name} on Scenario {scenario}...")
        evaluator = Evaluator(config_path, model_path, scenario)
        metrics, _ = evaluator.evaluate(100, seeds)
        
        results[method_name] = {
            'Success Rate': format_metric(
                metrics['success_rate']['mean'], 
                metrics['success_rate']['std']
            ),
            'Collision Rate': format_metric(
                metrics['collision_rate']['mean'],
                metrics['collision_rate']['std']
            ),
            'Path Length': format_metric(
                metrics['path_length']['mean'],
                metrics['path_length']['std']
            ),
            'Smoothness': format_metric(
                metrics['smoothness']['mean'],
                metrics['smoothness']['std']
            ),
            'Arrival Time': format_metric(
                metrics['arrival_time']['mean'],
                metrics['arrival_time']['std']
            )
        }
    
    df = pd.DataFrame(results).T
    return df


def main():
    config_path = 'configs/hyperparameters.yaml'
    
    # ============================================
    # Table 2: Scenario 1 Comparison
    # ============================================
    print("\n" + "="*80)
    print("TABLE 2: Scenario 1 Results (50 Static Obstacles)")
    print("="*80)
    
    table2_models = {
        'DEM-DDPG': 'experiments/scenario_1_dem/model_final.pt',
        'Baseline DDPG': 'experiments/scenario_1_baseline/model_final.pt'
    }
    
    table2 = generate_comparison_table(1, table2_models, config_path)
    print(table2.to_string())
    table2.to_csv('results/table2_scenario1.csv')
    print(f"\nSaved to results/table2_scenario1.csv\n")
    
    # ============================================
    # Table 3: Scenario 2 Comparison
    # ============================================
    print("\n" + "="*80)
    print("TABLE 3: Scenario 2 Results (100 Static Obstacles)")
    print("="*80)
    
    table3_models = {
        'DEM-DDPG': 'experiments/scenario_2_dem/model_final.pt',
        'Baseline DDPG': 'experiments/scenario_2_baseline/model_final.pt'
    }
    
    table3 = generate_comparison_table(2, table3_models, config_path)
    print(table3.to_string())
    table3.to_csv('results/table3_scenario2.csv')
    print(f"\nSaved to results/table3_scenario2.csv\n")
    
    # ============================================
    # Table 4: Scenario 3 Comparison
    # ============================================
    print("\n" + "="*80)
    print("TABLE 4: Scenario 3 Results (Mixed Obstacles)")
    print("="*80)
    
    table4_models = {
        'DEM-DDPG': 'experiments/scenario_3_dem/model_final.pt',
        'Baseline DDPG': 'experiments/scenario_3_baseline/model_final.pt'
    }
    
    table4 = generate_comparison_table(3, table4_models, config_path)
    print(table4.to_string())
    table4.to_csv('results/table4_scenario3.csv')
    print(f"\nSaved to results/table4_scenario3.csv\n")
    
    # ============================================
    # Table 5: Ablation Study (Scenario 3)
    # ============================================
    print("\n" + "="*80)
    print("TABLE 5: Ablation Study on Scenario 3")
    print("="*80)
    
    table5_models = {
        'Full DEM': 'experiments/scenario_3_dem/model_final.pt',
        'CEDDPG (Cost Only)': 'experiments/scenario_3_dem_cost_only/model_final.pt',
        'PEDDPG (Path Only)': 'experiments/scenario_3_dem_path_only/model_final.pt',
        'AEDDPG (Action Only)': 'experiments/scenario_3_dem_action_only/model_final.pt',
        'Baseline DDPG': 'experiments/scenario_3_baseline/model_final.pt'
    }
    
    table5 = generate_comparison_table(3, table5_models, config_path)
    print(table5.to_string())
    table5.to_csv('results/table5_ablation.csv')
    print(f"\nSaved to results/table5_ablation.csv\n")
    
    print("\n" + "="*80)
    print("All tables generated successfully!")
    print("="*80)
    print("\nResults saved in results/ directory:")
    print("  - table2_scenario1.csv")
    print("  - table3_scenario2.csv")
    print("  - table4_scenario3.csv")
    print("  - table5_ablation.csv")
    print("\n")


if __name__ == '__main__':
    os.makedirs('results', exist_ok=True)
    main()
