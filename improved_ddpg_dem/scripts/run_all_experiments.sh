#!/bin/bash

# Script to run all experiments from the paper
# This will train all models for Tables 2-5

echo "================================================"
echo "Running All DEM-DDPG Experiments"
echo "================================================"
echo ""

# Create experiments directory
mkdir -p experiments

# Function to train a model
train_model() {
    local scenario=$1
    local mode=$2
    local ablation=$3
    
    echo "Training: Scenario $scenario, Mode: $mode, Ablation: $ablation"
    
    if [ "$mode" == "baseline" ]; then
        python train.py --scenario $scenario --baseline
    elif [ "$ablation" == "full" ]; then
        python train.py --scenario $scenario
    else
        python train.py --scenario $scenario --ablation $ablation
    fi
    
    echo "Completed: Scenario $scenario, Mode: $mode, Ablation: $ablation"
    echo "---"
}

# ============================================
# Table 2: Scenario 1 (50 static obstacles)
# ============================================
echo "Table 2: Training models for Scenario 1..."
train_model 1 "dem" "full"
train_model 1 "baseline" "full"

# ============================================
# Table 3: Scenario 2 (100 static obstacles)
# ============================================
echo "Table 3: Training models for Scenario 2..."
train_model 2 "dem" "full"
train_model 2 "baseline" "full"

# ============================================
# Table 4: Scenario 3 (mixed obstacles)
# ============================================
echo "Table 4: Training models for Scenario 3..."
train_model 3 "dem" "full"
train_model 3 "baseline" "full"

# ============================================
# Table 5: Ablation Study (Scenario 3)
# ============================================
echo "Table 5: Ablation study on Scenario 3..."
train_model 3 "dem" "cost_only"
train_model 3 "dem" "path_only"
train_model 3 "dem" "action_only"

echo ""
echo "================================================"
echo "All experiments completed!"
echo "================================================"
echo ""
echo "Results saved in experiments/ directory"
echo ""
echo "To evaluate and compare results, run:"
echo "  python scripts/compare_all_results.py"
