# Improved DDPG with Decision Evaluation Module (DEM)

This repository contains the implementation of the improved DDPG algorithm with Decision Evaluation Module (DEM) for 2D navigation with obstacle avoidance, as described in the paper "Improved DDPG based on enhancing experience using predicted trajectory data".

## 📋 Overview

### Core Innovation: Decision Evaluation Module (DEM)

The DEM module enhances standard DDPG by providing three key evaluations at each decision step:

1. **Cost Evaluation (w)**: Assesses obstacle cost within the observation radius
   - Dynamic obstacles have higher cost than static ones
   - Cost decays with distance to encourage sparse regions

2. **Path Evaluation (θ)**: Computes yaw angle deviation from goal direction
   - Encourages direct paths to the goal
   - Reduces unnecessary detours

3. **Action Evaluation (flag)**: Identifies effective obstacle avoidance actions
   - Provides additional reward for successful avoidance maneuvers
   - Accelerates learning of collision-free behaviors

### Three Experimental Scenarios

1. **Scenario 1**: 50 static obstacles (sparse environment)
2. **Scenario 2**: 100 static obstacles (dense environment, ~2x complexity)
3. **Scenario 3**: 50 static + 10 dynamic obstacles (mixed environment)

## 🏗️ Project Structure

```
improved_ddpg_dem/
├── configs/
│   └── hyperparameters.yaml    # All hyperparameters (Table 1 from paper)
├── env/
│   ├── obstacle.py             # Static and dynamic obstacle classes
│   ├── scenario_generator.py  # Three scenario generators
│   └── navigation_env.py       # Main environment with omnidirectional movement
├── dem/
│   └── decision_evaluator.py  # DEM module (w, θ, flag computation)
├── agent/
│   ├── networks.py             # Actor and Critic networks
│   ├── replay_buffer.py        # Experience replay buffer
│   ├── noise.py                # Ornstein-Uhlenbeck noise
│   └── ddpg_agent.py          # DDPG agent implementation
├── viz/
│   ├── visualizer_2d.py        # 2D visualization with matplotlib
│   └── unity_interface.py      # Unity3D export interface
├── train.py                    # Training script (Algorithm 1)
├── eval.py                     # Evaluation with 7 metrics
├── visualize.py                # Visualization script
└── requirements.txt            # Python dependencies
```

## 🚀 Quick Start

### 1. Installation

```bash
cd improved_ddpg_dem
pip install -r requirements.txt
```

### 2. Training

Train DEM-DDPG on Scenario 1 (50 static obstacles):
```bash
python train.py --scenario 1
```

Train on Scenario 2 (100 static obstacles):
```bash
python train.py --scenario 2
```

Train on Scenario 3 (mixed static-dynamic):
```bash
python train.py --scenario 3
```

Train baseline DDPG (without DEM):
```bash
python train.py --scenario 1 --baseline
```

### 3. Ablation Studies

Train variants with single DEM components:

```bash
# CEDDPG: Cost Evaluation only
python train.py --scenario 3 --ablation cost_only

# PEDDPG: Path Evaluation only
python train.py --scenario 3 --ablation path_only

# AEDDPG: Action Evaluation only
python train.py --scenario 3 --ablation action_only
```

### 4. Evaluation

Evaluate a trained model:
```bash
python eval.py --model experiments/scenario_1_dem/model_final.pt --scenario 1 --num_episodes 100
```

### 5. Visualization

Visualize trajectories:
```bash
python visualize.py --model experiments/scenario_1_dem/model_final.pt --scenario 1 --num_episodes 5
```

## 📊 Evaluation Metrics

The implementation computes all 7 metrics from the paper:

### Training Evaluation Metrics
1. **Convergence Speed**: Episodes required to reach stable success rate
2. **Success Rate**: Percentage of episodes reaching goal (Formula 24)
   ```
   Success Rate = (# successful episodes) / (total episodes) × 100%
   ```
3. **Standard Deviation**: Stability measure across trials

### Path Quality Metrics (for successful episodes)
4. **Path Length**: Total Euclidean distance traveled
5. **Smoothness**: Average turning angle (Formula 26)
   ```
   Smoothness = (1/N) × Σ|θ_i|
   ```
6. **Collision Rate**: Percentage of episodes ending in collision
7. **Arrival Time**: Number of steps to reach goal

## ⚙️ Hyperparameters

All hyperparameters match Table 1 from the paper. See `configs/hyperparameters.yaml` for details:

### Network Architecture
- Actor: [400, 300] hidden layers, LR = 1e-4
- Critic: [400, 300] hidden layers, LR = 1e-3

### DDPG Parameters
- Discount factor (γ): 0.99
- Soft update (τ): 0.001
- Replay buffer: 1,000,000
- Batch size: 128

### DEM Parameters
- Static obstacle cost weight: 1.0
- Dynamic obstacle cost weight: 2.0
- Observation radius (r_o): 3.0
- Observation angle (θ_o): 180°

### Reward Weights (λ_i)
- Goal reaching: +10.0
- Collision penalty: -10.0
- Step penalty: -0.01
- Distance reduction: +1.0
- Angle alignment: +0.5
- Cost penalty: -0.3
- Avoidance bonus: +0.5

## 🔬 Reproducing Paper Results

### Tables 2-4: Comparison with Baseline Algorithms

1. Train all algorithms on all scenarios:
```bash
# DEM-DDPG
for scenario in 1 2 3; do
    python train.py --scenario $scenario
done

# Baseline DDPG
for scenario in 1 2 3; do
    python train.py --scenario $scenario --baseline
done
```

2. Evaluate and compare:
```bash
python scripts/compare_methods.py --scenario 1
```

### Table 5: Ablation Study (Scenario 3)

```bash
# Full DEM
python train.py --scenario 3

# Single components
python train.py --scenario 3 --ablation cost_only
python train.py --scenario 3 --ablation path_only
python train.py --scenario 3 --ablation action_only

# Compare
python scripts/ablation_analysis.py
```

## 📈 Expected Results

### Scenario 1 (50 Static Obstacles)
- **DEM-DDPG**: Higher success rate, lower collision rate, smoother paths
- **Baseline DDPG**: Lower performance across all metrics

### Scenario 2 (100 Static Obstacles)
- **DEM-DDPG**: Faster convergence, better collision avoidance
- Demonstrates scalability to denser environments

### Scenario 3 (Mixed Static-Dynamic)
- **DEM-DDPG**: Superior in most metrics
- **Note**: Arrival time may be slightly higher due to computational overhead of DEM
- TD3/SAC may have computational advantages (as noted in paper)

### Ablation Study Results
- **CEDDPG**: Better obstacle avoidance
- **PEDDPG**: Straighter paths, better angle alignment
- **AEDDPG**: Faster learning of avoidance actions
- **Full DEM**: Best overall performance (combination of all three)

## 🎨 Visualization

### 2D Visualization
- Blue circle: Start position
- Green circle: Goal position
- Red circles: Static obstacles
- Orange circles: Dynamic obstacles
- Blue line: Agent trajectory

### Unity3D Visualization
Export data for Unity3D rendering:
```bash
python visualize.py --model path/to/model.pt --export_unity --output unity_export.json
```

Then import `unity_export.json` in Unity using the provided C# script template in `viz/unity_interface.py`.

## 🔧 Advanced Usage

### Custom Scenarios

Create custom scenarios by modifying `env/scenario_generator.py`:
```python
generator = ScenarioGenerator(grid_size=20.0)
start, goal, obstacles = generator.generate_random_scenario(
    num_static=75, 
    num_dynamic=5,
    seed=42
)
```

### Custom Reward Functions

Modify reward weights in `configs/hyperparameters.yaml` or override in code:
```python
trainer = Trainer(config_path, scenario=1)
trainer.reward_config['lambda_collision'] = -20.0  # Higher penalty
```

### Multi-Seed Training

For statistical significance:
```bash
python scripts/multi_seed_train.py --scenario 1 --num_seeds 5
```

## 📝 Implementation Notes

### Key Features Implemented
✅ Complete DEM module with all three evaluations (w, θ, flag)  
✅ Three scenarios with fixed random seeds for reproducibility  
✅ All 7 evaluation metrics from paper  
✅ Ablation study support (CEDDPG, PEDDPG, AEDDPG)  
✅ 2D visualization and Unity3D export  
✅ Comprehensive hyperparameter configuration  
✅ Multi-objective reward function with λ_i weights  
✅ Training following Algorithm 1 from paper  

### Reproducibility
- Fixed random seeds throughout
- Identical network architectures for fair comparison
- Same hyperparameters as Table 1
- Multiple independent runs with mean ± std reporting

### Performance Optimization
- Vectorized obstacle detection
- Efficient replay buffer with pre-allocated arrays
- GPU support for neural networks
- Batch training for better throughput

## 📚 Citation

If you use this code, please cite the original paper:
```
[Paper citation information]
```

## 🤝 Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📄 License

[License information]

## 🐛 Troubleshooting

### Common Issues

**Issue**: CUDA out of memory  
**Solution**: Reduce batch size or use CPU: `--device cpu`

**Issue**: Training unstable  
**Solution**: Adjust learning rates or increase warmup episodes

**Issue**: Low success rate  
**Solution**: Check obstacle density, increase max_steps, or tune reward weights

## 📧 Contact

For questions or issues, please open a GitHub issue or contact [contact information].

---

**Note**: This implementation follows the paper's methodology closely. For best results, use the provided hyperparameters and training procedures.
