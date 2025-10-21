# 实验复现指南 / Experiment Reproduction Guide

本文档提供详细的实验复现步骤，用于重现论文中的所有实验结果。

This document provides detailed steps to reproduce all experimental results from the paper.

---

## 目录 / Table of Contents

1. [环境配置](#环境配置)
2. [验证安装](#验证安装)
3. [复现实验表格](#复现实验表格)
4. [理解结果](#理解结果)
5. [常见问题](#常见问题)

---

## 环境配置

### 1. 系统要求

- Python 3.8+
- CUDA (可选，用于GPU加速)
- 8GB+ RAM
- 10GB+ 硬盘空间

### 2. 安装依赖

```bash
cd improved_ddpg_dem
pip install -r requirements.txt
```

### 3. 验证安装

运行快速测试脚本：

```bash
python scripts/quick_test.py
```

如果所有测试通过，您将看到：
```
✓ All tests passed!
```

---

## 复现实验表格

### Table 2: 场景1结果 (50个静态障碍物)

#### 训练模型

```bash
# DEM-DDPG
python train.py --scenario 1 --config configs/hyperparameters.yaml

# 基线DDPG (无DEM)
python train.py --scenario 1 --baseline
```

#### 评估结果

```bash
# 评估DEM-DDPG
python eval.py --model experiments/scenario_1_dem/model_final.pt --scenario 1 --num_episodes 100

# 评估基线DDPG
python eval.py --model experiments/scenario_1_baseline/model_final.pt --scenario 1 --num_episodes 100
```

#### 可视化

```bash
python visualize.py --model experiments/scenario_1_dem/model_final.pt --scenario 1 --num_episodes 5
```

---

### Table 3: 场景2结果 (100个静态障碍物)

#### 训练模型

```bash
# DEM-DDPG
python train.py --scenario 2

# 基线DDPG
python train.py --scenario 2 --baseline
```

#### 评估

```bash
python eval.py --model experiments/scenario_2_dem/model_final.pt --scenario 2 --num_episodes 100
python eval.py --model experiments/scenario_2_baseline/model_final.pt --scenario 2 --num_episodes 100
```

**预期结果**：
- DEM-DDPG应显示更快的收敛速度
- 更低的碰撞率（由于成本评估w）
- 更高的成功率

---

### Table 4: 场景3结果 (混合静态-动态障碍物)

#### 训练模型

```bash
# DEM-DDPG
python train.py --scenario 3

# 基线DDPG
python train.py --scenario 3 --baseline
```

#### 评估

```bash
python eval.py --model experiments/scenario_3_dem/model_final.pt --scenario 3 --num_episodes 100
python eval.py --model experiments/scenario_3_baseline/model_final.pt --scenario 3 --num_episodes 100
```

**注意**：在场景3中，DEM-DDPG在到达时间上可能略慢，这是因为：
1. DEM计算增加了一定的计算开销
2. 动态障碍物需要更保守的策略
3. 论文中也提到了这一现象

---

### Table 5: 消融实验 (场景3)

消融实验验证DEM三个组件的各自贡献。

#### 训练所有变体

```bash
# 完整DEM (已在Table 4中训练)
python train.py --scenario 3

# CEDDPG: 仅成本评估
python train.py --scenario 3 --ablation cost_only

# PEDDPG: 仅路径评估
python train.py --scenario 3 --ablation path_only

# AEDDPG: 仅动作评估
python train.py --scenario 3 --ablation action_only
```

#### 评估所有变体

```bash
# 完整DEM
python eval.py --model experiments/scenario_3_dem/model_final.pt --scenario 3

# CEDDPG
python eval.py --model experiments/scenario_3_dem_cost_only/model_final.pt --scenario 3

# PEDDPG
python eval.py --model experiments/scenario_3_dem_path_only/model_final.pt --scenario 3

# AEDDPG
python eval.py --model experiments/scenario_3_dem_action_only/model_final.pt --scenario 3
```

#### 预期结果

| 变体 | 主要优势 |
|------|---------|
| **CEDDPG** | 更好的障碍物规避，更低的碰撞率 |
| **PEDDPG** | 更直的路径，更好的角度对齐 |
| **AEDDPG** | 更快的避障学习 |
| **完整DEM** | 综合最佳性能 |

---

## 自动运行所有实验

使用提供的脚本自动运行所有实验：

```bash
# 运行所有训练实验 (Tables 2-5)
bash scripts/run_all_experiments.sh

# 生成所有对比表格
python scripts/compare_all_results.py
```

这将生成所有结果表格到 `results/` 目录：
- `table2_scenario1.csv`
- `table3_scenario2.csv`
- `table4_scenario3.csv`
- `table5_ablation.csv`

---

## 理解结果

### 七项评估指标

#### 训练评估指标

1. **收敛速度 (Convergence Speed)**
   - 查看训练曲线中成功率达到稳定的episode数
   - DEM-DDPG应该更快收敛

2. **成功率 (Success Rate)**
   - 公式(24): Success Rate = (成功episodes数) / (总episodes数) × 100%
   - 目标：> 80% (场景1), > 60% (场景2), > 70% (场景3)

3. **标准差 (Standard Deviation)**
   - 多次运行的稳定性度量
   - 越小越稳定

#### 路径质量指标 (仅成功的episodes)

4. **路径长度 (Path Length)**
   - 总欧几里得距离
   - 越短越好（更直接）

5. **平滑度 (Smoothness)**
   - 公式(26): 平均转角 = (1/N) × Σ|θ_i|
   - 越小越平滑（减少震荡）

6. **碰撞率 (Collision Rate)**
   - 碰撞终止的episodes百分比
   - 越低越好

7. **到达时间 (Arrival Time)**
   - 到达目标的步数
   - 通常越少越好，但场景3中DEM可能略慢（权衡安全性）

---

### 训练曲线解读

训练过程中会生成 `training_metrics.png`，包含四个子图：

1. **Episode Rewards**
   - 应该随时间增加
   - 初期波动较大，后期趋于稳定

2. **Success and Collision Rates**
   - 成功率应该上升
   - 碰撞率应该下降
   - 两者应该最终稳定

3. **Episode Lengths**
   - 成功的episodes长度应该减少（学会更直接的路径）
   - 碰撞的episodes长度很短

4. **Training Losses**
   - Critic loss应该下降并稳定
   - 正常范围：0.01-1.0

---

## 常见问题

### Q1: 训练不稳定怎么办？

**解决方案**：
- 增加 warmup episodes (在config中设置)
- 降低学习率
- 增加 batch size
- 检查奖励函数权重是否合理

```yaml
# configs/hyperparameters.yaml
training:
  warmup_episodes: 100  # 增加warmup
actor:
  learning_rate: 0.00005  # 降低学习率
ddpg:
  batch_size: 256  # 增加batch size
```

### Q2: 成功率很低怎么办？

**可能原因和解决方案**：

1. **障碍物太密集**
   - 检查scenario生成是否正确
   - 确保起点和目标附近没有障碍物

2. **最大步数太少**
   ```yaml
   environment:
     max_steps: 1000  # 增加最大步数
   ```

3. **奖励函数不平衡**
   - 增加到达目标的奖励
   - 增加碰撞惩罚
   ```yaml
   rewards:
     lambda_reach_goal: 20.0  # 增加
     lambda_collision: -20.0  # 增加惩罚
   ```

### Q3: CUDA内存不足

**解决方案**：

```bash
# 使用CPU训练
python train.py --scenario 1 --device cpu

# 或在代码中减少batch size
```

### Q4: 如何确保可复现性？

**关键点**：

1. **固定随机种子**（已在代码中设置）
   ```python
   np.random.seed(42)
   torch.manual_seed(42)
   ```

2. **使用相同的评估seeds**
   ```python
   # eval.py中已实现
   seeds = list(range(100))
   ```

3. **多次运行并取平均**
   ```bash
   # 运行3次独立训练
   for i in 1 2 3; do
       python train.py --scenario 1 --seed $((42 + i))
   done
   ```

### Q5: 如何加速训练？

**优化建议**：

1. **使用GPU**
   ```bash
   python train.py --scenario 1  # 自动使用CUDA if available
   ```

2. **并行评估**
   - 训练时减少eval_interval
   ```yaml
   training:
     eval_interval: 200  # 减少评估频率
   ```

3. **减少episodes用于快速测试**
   ```bash
   python train.py --scenario 1 --num_episodes 1000  # 快速测试
   ```

### Q6: Unity3D可视化如何使用？

**步骤**：

1. **导出数据**
   ```bash
   python visualize.py --model path/to/model.pt --export_unity
   ```

2. **在Unity中导入**
   - 创建新的Unity项目
   - 复制 `viz/unity_interface.py` 中的C#脚本模板
   - 创建GameObject并附加脚本
   - 设置jsonFilePath为导出的JSON文件
   - 运行场景

---

## 多seed实验 (统计显著性)

为了论文级别的严谨性，应该运行多个随机种子：

```bash
# 创建脚本
cat > run_multi_seed.sh << 'EOF'
#!/bin/bash
for seed in 42 123 456 789 1024; do
    echo "Training with seed $seed"
    python train.py --scenario 1 --seed $seed
done
EOF

chmod +x run_multi_seed.sh
./run_multi_seed.sh
```

然后计算所有runs的统计：

```python
# 在Python中
import numpy as np
import glob

# 收集所有运行的结果
results = []
for stats_file in glob.glob('experiments/*/training_stats.npy'):
    stats = np.load(stats_file, allow_pickle=True).item()
    results.append(stats['success_rates'][-1])

mean_success = np.mean(results)
std_success = np.std(results)
print(f"Success Rate: {mean_success:.3f} ± {std_success:.3f}")
```

---

## 预期训练时间

| 场景 | Episodes | GPU时间 | CPU时间 |
|------|----------|---------|---------|
| 场景1 | 10000 | ~2-3小时 | ~8-12小时 |
| 场景2 | 10000 | ~3-4小时 | ~12-16小时 |
| 场景3 | 10000 | ~4-5小时 | ~16-20小时 |

*时间基于单个NVIDIA RTX 3090或Intel i9 CPU*

---

## 检查点保存

模型会自动保存在：
```
experiments/
├── scenario_1_dem/
│   ├── model_ep_500.pt
│   ├── model_ep_1000.pt
│   ├── ...
│   ├── model_final.pt
│   ├── training_metrics.png
│   └── training_stats.npy
```

---

## 联系支持

如果遇到问题：

1. 检查 `training_metrics.png` 中的训练曲线
2. 运行 `python scripts/quick_test.py` 验证安装
3. 查看终端输出的错误信息
4. 提交issue到GitHub仓库

---

## 总结检查清单

实验完成后，确保：

- [ ] 所有三个场景的DEM-DDPG模型已训练
- [ ] 所有三个场景的基线DDPG模型已训练
- [ ] 场景3的四个消融变体已训练
- [ ] 所有模型已评估（100+ episodes）
- [ ] 生成了对比表格（Tables 2-5）
- [ ] 训练曲线显示收敛
- [ ] 成功率达到预期范围
- [ ] 可视化结果合理

完成这些后，您就成功复现了论文的全部实验！🎉
