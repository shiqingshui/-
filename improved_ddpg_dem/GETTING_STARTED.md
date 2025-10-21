# 快速上手指南 / Getting Started Guide

欢迎使用DEM-DDPG！本指南将帮助您在5分钟内开始使用。

Welcome to DEM-DDPG! This guide will help you get started in 5 minutes.

---

## ⚡ 5分钟快速开始

### 1️⃣ 安装依赖 (1分钟)

```bash
cd improved_ddpg_dem
pip install numpy torch matplotlib gym tensorboard scipy pandas seaborn tqdm pyyaml
```

或使用requirements.txt:
```bash
pip install -r requirements.txt
```

### 2️⃣ 验证安装 (1分钟)

```bash
python scripts/quick_test.py
```

如果看到 "✓ All tests passed!"，说明安装成功！

### 3️⃣ 训练第一个模型 (2分钟启动)

```bash
# 训练DEM-DDPG在场景1 (50个静态障碍物)
python train.py --scenario 1
```

训练会自动开始，您会看到进度条和定期的统计输出。

### 4️⃣ 评估模型 (1分钟)

训练完成后：
```bash
python eval.py --model experiments/scenario_1_dem/model_final.pt --scenario 1
```

---

## 📚 文档导航

根据您的需求选择合适的文档：

| 如果您想... | 阅读这个文档 |
|------------|------------|
| 🚀 **快速开始训练** | 👉 本文档 (GETTING_STARTED.md) |
| 📖 **了解项目概况** | README.md |
| 🔬 **复现论文实验** | EXPERIMENT_REPRODUCTION_GUIDE.md |
| 💻 **了解实现细节** | IMPLEMENTATION_SUMMARY.md |
| ✅ **检查完成度** | PROJECT_CHECKLIST.md |
| 🎯 **项目总结** | FINAL_SUMMARY.md |

---

## 🎯 三种使用场景

### 场景A: 我想快速测试一下

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 快速测试 (100 episodes)
python train.py --scenario 1 --num_episodes 100

# 3. 查看结果
ls experiments/scenario_1_dem/
```

### 场景B: 我想复现论文实验

```bash
# 1. 运行所有实验
bash scripts/run_all_experiments.sh

# 2. 生成对比表格
python scripts/compare_all_results.py

# 3. 查看结果
cat results/table*.csv
```

### 场景C: 我想深入研究和修改

1. 阅读 `IMPLEMENTATION_SUMMARY.md` 了解架构
2. 修改 `configs/hyperparameters.yaml` 调整参数
3. 在 `dem/decision_evaluator.py` 中修改DEM逻辑
4. 运行实验并对比结果

---

## 🎮 交互式训练示例

### 示例1: 基础训练

```bash
# 训练DEM-DDPG
python train.py --scenario 1
```

**期望输出**:
```
Training DEM-DDPG (Scenario 1, DEM=ON)
State dim: 86, Action dim: 2

Episode 100/10000
  Success Rate (last 100): 0.450
  Collision Rate (last 100): 0.350
  Avg Reward: 15.23
  Avg Steps: 234.5

...
```

### 示例2: 对比实验

```bash
# 训练DEM版本
python train.py --scenario 1

# 训练基线版本
python train.py --scenario 1 --baseline

# 对比结果
python eval.py --model experiments/scenario_1_dem/model_final.pt --scenario 1
python eval.py --model experiments/scenario_1_baseline/model_final.pt --scenario 1
```

### 示例3: 消融实验

```bash
# 完整DEM
python train.py --scenario 3

# 仅成本评估
python train.py --scenario 3 --ablation cost_only

# 仅路径评估
python train.py --scenario 3 --ablation path_only

# 仅动作评估
python train.py --scenario 3 --ablation action_only
```

---

## 📊 理解输出

### 训练输出文件

```
experiments/scenario_1_dem/
├── model_ep_500.pt          # 第500轮检查点
├── model_ep_1000.pt         # 第1000轮检查点
├── model_final.pt           # 最终模型
├── training_metrics.png     # 训练曲线
└── training_stats.npy       # 统计数据
```

### 训练曲线解读

`training_metrics.png` 包含4个子图：

1. **Episode Rewards**: 应该上升
   - 初期：低且波动大
   - 后期：高且稳定

2. **Success/Collision Rates**: 
   - Success应该上升到70-90%
   - Collision应该下降到10-30%

3. **Episode Lengths**: 成功的episode应该变短

4. **Training Losses**: 应该下降并稳定

---

## 🎨 可视化结果

### 生成轨迹图

```bash
python visualize.py --model experiments/scenario_1_dem/model_final.pt --scenario 1 --num_episodes 5
```

查看 `visualizations/` 目录的PNG图像。

### 导出Unity3D

```bash
python visualize.py --model experiments/scenario_1_dem/model_final.pt --scenario 1 --export_unity
```

生成 `visualizations/episode_X_unity.json` 文件。

---

## ⚙️ 常用参数

### train.py 参数

```bash
--scenario {1,2,3}        # 场景选择
--baseline               # 使用基线DDPG (无DEM)
--ablation {cost_only,path_only,action_only}  # 消融模式
--config PATH            # 配置文件路径
```

### eval.py 参数

```bash
--model PATH             # 模型路径
--scenario {1,2,3}      # 场景
--num_episodes N         # 评估episodes数
--output PATH            # 输出CSV文件
```

### visualize.py 参数

```bash
--model PATH             # 模型路径
--scenario {1,2,3}      # 场景
--num_episodes N         # 可视化episodes数
--export_unity           # 导出Unity3D
--save_dir PATH          # 保存目录
```

---

## 🔧 自定义配置

### 修改超参数

编辑 `configs/hyperparameters.yaml`:

```yaml
# 例如：增加学习率
actor:
  learning_rate: 0.0005  # 原来是 0.0001

# 例如：增加探索
ddpg:
  noise_std: 0.3  # 原来是 0.2

# 例如：调整奖励权重
rewards:
  lambda_reach_goal: 20.0  # 原来是 10.0
```

然后重新训练：
```bash
python train.py --scenario 1 --config configs/hyperparameters.yaml
```

---

## 🐛 常见问题快速解决

### ❌ 问题1: ModuleNotFoundError

**解决**:
```bash
pip install -r requirements.txt
```

### ❌ 问题2: CUDA out of memory

**解决**:
```bash
# 方法1: 使用CPU
# 在train.py中设置device='cpu'

# 方法2: 减少batch size
# 在configs/hyperparameters.yaml中设置
ddpg:
  batch_size: 64  # 原来是 128
```

### ❌ 问题3: 训练不稳定/成功率很低

**解决**:
```bash
# 增加warmup episodes
# 在configs/hyperparameters.yaml中设置
training:
  warmup_episodes: 100  # 原来是 50
```

### ❌ 问题4: 训练太慢

**解决**:
```bash
# 减少episodes用于测试
python train.py --scenario 1 --num_episodes 1000
```

---

## 📈 性能预期

### 训练时间 (10000 episodes)

| 硬件 | 场景1 | 场景2 | 场景3 |
|------|-------|-------|-------|
| RTX 3090 | 2-3h | 3-4h | 4-5h |
| RTX 2080 | 3-4h | 4-6h | 6-8h |
| CPU (i9) | 8-12h | 12-16h | 16-20h |

### 成功率预期

| 场景 | DEM-DDPG | 基线 |
|------|----------|------|
| 场景1 | 85-90% | 70-75% |
| 场景2 | 65-75% | 45-55% |
| 场景3 | 75-85% | 55-65% |

---

## 🎓 学习路径

### 初学者路径

1. ✅ 运行quick_test验证安装
2. ✅ 训练场景1 (简单)
3. ✅ 理解训练输出
4. ✅ 可视化结果
5. ✅ 修改简单参数重新训练

### 进阶路径

1. ✅ 阅读IMPLEMENTATION_SUMMARY
2. ✅ 训练所有三个场景
3. ✅ 运行消融实验
4. ✅ 对比不同配置
5. ✅ 修改DEM逻辑

### 研究路径

1. ✅ 深入研究代码
2. ✅ 修改网络架构
3. ✅ 设计新的评估函数
4. ✅ 添加新场景
5. ✅ 发表研究成果

---

## 💡 提示和技巧

### 💡 提示1: 使用tensorboard监控

```bash
# 安装tensorboard
pip install tensorboard

# 在train.py中添加tensorboard记录
# (可选，需要修改代码)

# 启动tensorboard
tensorboard --logdir experiments/
```

### 💡 提示2: 多seed实验

```bash
# 运行多个随机种子
for seed in 42 123 456 789 1024; do
    python train.py --scenario 1 --seed $seed
done
```

### 💡 提示3: 快速原型

```bash
# 使用少量episodes快速测试
python train.py --scenario 1 --num_episodes 100
```

### 💡 提示4: 保存中间结果

模型会自动每500 episodes保存一次。可以用任何检查点评估：
```bash
python eval.py --model experiments/scenario_1_dem/model_ep_1000.pt --scenario 1
```

---

## 📞 获取帮助

### 遇到问题时的检查顺序

1. ✅ 查看本文档的"常见问题"部分
2. ✅ 运行 `python scripts/quick_test.py`
3. ✅ 检查 `training_metrics.png` 中的训练曲线
4. ✅ 阅读终端的错误信息
5. ✅ 查看 `EXPERIMENT_REPRODUCTION_GUIDE.md`
6. ✅ 提交GitHub Issue

---

## 🎉 成功标志

当您看到这些，说明一切正常：

✅ `quick_test.py` 所有测试通过  
✅ 训练进度条正常推进  
✅ Success rate逐渐上升  
✅ Collision rate逐渐下降  
✅ 生成了 `training_metrics.png`  
✅ 评估结果合理 (成功率>50%)  

---

## 🚀 下一步

完成快速开始后，您可以：

1. 📖 阅读 `README.md` 了解更多细节
2. 🔬 查看 `EXPERIMENT_REPRODUCTION_GUIDE.md` 复现论文
3. 💻 研究 `IMPLEMENTATION_SUMMARY.md` 了解实现
4. 🎨 运行更多可视化
5. ⚙️ 自定义配置和实验

---

**祝您使用愉快！如有问题，请查看文档或提交issue。** 🎊

---

*创建日期: 2025-10-21*  
*版本: 1.0.0*
