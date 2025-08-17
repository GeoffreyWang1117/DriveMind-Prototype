#!/usr/bin/env python3
"""
决策评估系统完整测试演示
Complete Decision Evaluation System Demo

这个脚本演示了如何使用决策评估模块来测试和比较不同的决策算法
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from decision_evaluation import (
    BaselineDecisionFactory,
    DecisionEvaluator,
    ScenarioData,
    DecisionAction
)

def main():
    """主演示函数"""
    
    print("🚗 DriveMind 决策评估系统演示")
    print("=" * 60)
    print("本演示将测试和比较多种自动驾驶决策算法的性能")
    print("=" * 60)
    
    # 步骤1: 创建测试场景
    print("\n📋 步骤1: 准备测试场景")
    print("-" * 30)
    
    scenario_data = ScenarioData()
    
    # 尝试加载HighD真实数据
    highd_data_path = "../highD-dataset/data"
    if os.path.exists(highd_data_path):
        print("🎯 发现HighD数据集，加载真实驾驶场景...")
        success = scenario_data.load_highd_scenarios(highd_data_path, num_scenarios=50)
        if not success:
            print("⚠️  HighD数据加载失败，使用合成场景")
            scenario_data.generate_synthetic_scenarios(50)
    else:
        print("📊 使用合成测试场景...")
        scenario_data.generate_synthetic_scenarios(50)
    
    print(f"✅ 场景准备完成，共 {len(scenario_data.scenarios)} 个测试场景")
    
    # 显示场景统计
    print("\n📈 测试场景统计:")
    risk_levels = {'low': 0, 'medium': 0, 'high': 0}
    speed_ranges = {'30-50': 0, '50-70': 0, '70+': 0}
    
    for scenario in scenario_data.scenarios:
        risk_levels[scenario.get('risk_level', 'low')] += 1
        speed = scenario.get('ego_speed', 50)
        if speed < 50:
            speed_ranges['30-50'] += 1
        elif speed < 70:
            speed_ranges['50-70'] += 1
        else:
            speed_ranges['70+'] += 1
    
    print(f"  风险等级分布: 低风险{risk_levels['low']}个, 中风险{risk_levels['medium']}个, 高风险{risk_levels['high']}个")
    print(f"  速度范围分布: 30-50km/h {speed_ranges['30-50']}个, 50-70km/h {speed_ranges['50-70']}个, 70+km/h {speed_ranges['70+']}个")
    
    # 步骤2: 创建决策算法
    print("\n🧠 步骤2: 初始化决策算法")
    print("-" * 30)
    
    # 使用不同配置创建算法实例
    algorithm_configs = {
        'rule_based': {
            'safe_following_distance': 35.0,
            'target_speed': 65.0,
            'speed_tolerance': 8.0
        },
        'pid': {
            'kp': 0.6,
            'ki': 0.12,
            'kd': 0.08,
            'target_following_distance': 30.0
        },
        'potential_field': {
            'attractive_gain': 1.2,
            'repulsive_gain': 120.0,
            'target_speed': 60.0
        },
        'idm': {
            'v0': 28.0,  # 约100km/h
            's0': 2.5,
            'T': 1.8,
            'a': 1.8,
            'b': 2.5
        }
    }
    
    algorithms = BaselineDecisionFactory.create_all_baselines(algorithm_configs)
    
    print("🔧 创建的决策算法:")
    for algo in algorithms:
        print(f"  • {algo.name}: 配置参数 {len(algo.config)} 个")
    
    # 步骤3: 单一场景测试
    print("\n🔬 步骤3: 单一场景决策测试")
    print("-" * 30)
    
    test_scenario = {
        'ego_speed': 60.0,      # km/h
        'front_distance': 25.0,  # m - 紧急情况
        'front_speed': 40.0,    # km/h
        'risk_level': 'high'
    }
    
    print(f"测试场景: 本车{test_scenario['ego_speed']}km/h, 前车距离{test_scenario['front_distance']}m, 前车{test_scenario['front_speed']}km/h")
    print("\n各算法决策结果:")
    
    for algorithm in algorithms:
        decision = algorithm.make_decision(test_scenario)
        action_desc = {
            DecisionAction.MAINTAIN_SPEED: "保持速度",
            DecisionAction.ACCELERATE: "加速",
            DecisionAction.DECELERATE: "减速", 
            DecisionAction.EMERGENCY_BRAKE: "紧急制动",
            DecisionAction.STOP: "停车"
        }
        
        print(f"  {algorithm.name:>15}: {action_desc.get(decision.action, decision.action.value)} "
              f"→ {decision.target_speed:.1f}km/h (置信度:{decision.confidence:.2f}, "
              f"安全裕度:{decision.safety_margin:.2f})")
    
    # 步骤4: 完整性能评估
    print(f"\n📊 步骤4: 完整性能评估 ({len(scenario_data.scenarios)}个场景)")
    print("-" * 30)
    
    evaluator = DecisionEvaluator(scenario_data)
    results = evaluator.compare_algorithms(algorithms, save_results=True)
    
    # 步骤5: 深度分析
    print("\n🔍 步骤5: 深度性能分析")
    print("-" * 30)
    
    # 找出最佳和最差算法
    sorted_results = sorted(results.items(), key=lambda x: x[1].overall_score, reverse=True)
    best_algo = sorted_results[0]
    worst_algo = sorted_results[-1]
    
    print(f"🏆 最佳算法: {best_algo[0]}")
    print(f"   • 综合评分: {best_algo[1].overall_score:.3f}")
    print("   • 主要优势: ", end="")
    
    metrics = best_algo[1]
    if metrics.collision_risk_score < 0.1:
        print("安全性极佳 ", end="")
    if metrics.speed_efficiency > 0.8:
        print("效率很高 ", end="")
    if metrics.comfort_score > 0.7:
        print("舒适性好 ", end="")
    if metrics.decision_latency_avg < 1.0:
        print("响应速度快", end="")
    print()
    
    print(f"\n📉 待改进算法: {worst_algo[0]}")
    print(f"   • 综合评分: {worst_algo[1].overall_score:.3f}")
    print("   • 主要问题: ", end="")
    
    metrics = worst_algo[1]
    if metrics.collision_risk_score > 0.3:
        print("安全风险较高 ", end="")
    if metrics.speed_efficiency < 0.6:
        print("效率偏低 ", end="")
    if metrics.comfort_score < 0.5:
        print("舒适性差 ", end="")
    if metrics.decision_latency_avg > 2.0:
        print("响应速度慢", end="")
    print()
    
    # 步骤6: 应用建议
    print("\n💡 步骤6: 应用建议")
    print("-" * 30)
    
    print("基于评估结果的应用建议:")
    
    for name, metrics in sorted_results:
        if metrics.overall_score > 0.8:
            print(f"  ✅ {name}: 推荐用于生产环境，性能优秀")
        elif metrics.overall_score > 0.6:
            print(f"  ⚠️  {name}: 可用于测试环境，需要进一步优化")
        else:
            print(f"  ❌ {name}: 不推荐直接使用，需要重大改进")
    
    print("\n📁 详细评估报告已保存到 evaluation_results/ 目录")
    print("   包含完整的JSON数据和可读性报告")
    
    # 步骤7: 性能特征分析
    print("\n📈 步骤7: 性能特征总结")
    print("-" * 30)
    
    print("各算法特征分析:")
    for name, metrics in results.items():
        print(f"\n{name}:")
        
        # 确定算法特征
        if name == "RuleBased":
            print("  🎯 基于规则的经典方法，逻辑清晰，易于理解和调试")
            print("  💪 优势: 可解释性强，计算简单，响应快速")
            print("  ⚠️  劣势: 难以处理复杂场景，规则可能冲突")
            
        elif name == "PIDController":
            print("  ⚙️  经典控制理论方法，平滑跟车表现")
            print("  💪 优势: 控制平滑，参数调节成熟，工程实用性强")
            print("  ⚠️  劣势: 参数调节需要经验，对突发情况响应较慢")
            
        elif name == "PotentialField":
            print("  🌊 人工势场方法，模拟物理力场")
            print("  💪 优势: 概念直观，能处理多目标冲突")
            print("  ⚠️  劣势: 容易陷入局部最优，参数敏感")
            
        elif name == "IDM":
            print("  🧮 智能驾驶员模型，模拟人类驾驶行为")
            print("  💪 优势: 心理学基础，行为自然，参数含义明确")
            print("  ⚠️  劣势: 假设简化，在极端情况下可能不够安全")
        
        # 性能指标快速总览
        safety = 1.0 - metrics.collision_risk_score
        print(f"  📊 核心指标: 安全{safety:.2f} | 效率{metrics.speed_efficiency:.2f} | "
              f"舒适{metrics.comfort_score:.2f} | 响应{metrics.decision_latency_avg:.1f}ms")
    
    print("\n🎉 决策评估演示完成！")
    print("=" * 60)
    print("这个评估框架可以帮助:")
    print("  • 🔬 客观比较不同决策算法性能")
    print("  • 📊 识别算法优劣势和适用场景") 
    print("  • 🎯 指导算法选择和参数调优")
    print("  • 📈 跟踪算法改进进展")
    print("  • 🛡️  确保自动驾驶系统安全性")

if __name__ == "__main__":
    main()
