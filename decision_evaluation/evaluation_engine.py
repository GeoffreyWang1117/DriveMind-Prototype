"""
决策评估模块
Decision Evaluation Module

用于评估和比较不同决策算法的性能
"""

import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import time
import json
from pathlib import Path

from .baseline_algorithms import BaselineDecisionMaker, ControlCommand, DecisionAction

@dataclass
class EvaluationMetrics:
    """评估指标数据类"""
    # 安全性指标
    collision_risk_score: float = 0.0      # 碰撞风险评分 [0-1, 越低越好]
    ttc_violations: int = 0                # TTC阈值违反次数
    emergency_brakes: int = 0              # 紧急制动次数
    safety_margin_avg: float = 0.0         # 平均安全裕度
    
    # 效率指标
    speed_efficiency: float = 0.0          # 速度效率 [0-1, 越高越好]
    travel_time: float = 0.0               # 总行驶时间 (s)
    fuel_consumption: float = 0.0          # 燃料消耗估算
    
    # 舒适性指标
    acceleration_variance: float = 0.0     # 加速度方差
    jerk_metric: float = 0.0              # 急动度指标
    comfort_score: float = 0.0            # 舒适性综合评分 [0-1, 越高越好]
    
    # 性能指标
    decision_latency_avg: float = 0.0     # 平均决策延迟 (ms)
    decision_latency_max: float = 0.0     # 最大决策延迟 (ms)
    cpu_usage: float = 0.0                # CPU使用率估算
    
    # 综合指标
    overall_score: float = 0.0            # 综合评分 [0-1, 越高越好]
    
    def to_dict(self) -> Dict:
        """转换为字典格式"""
        return {
            'safety': {
                'collision_risk_score': self.collision_risk_score,
                'ttc_violations': self.ttc_violations,
                'emergency_brakes': self.emergency_brakes,
                'safety_margin_avg': self.safety_margin_avg
            },
            'efficiency': {
                'speed_efficiency': self.speed_efficiency,
                'travel_time': self.travel_time,
                'fuel_consumption': self.fuel_consumption
            },
            'comfort': {
                'acceleration_variance': self.acceleration_variance,
                'jerk_metric': self.jerk_metric,
                'comfort_score': self.comfort_score
            },
            'performance': {
                'decision_latency_avg': self.decision_latency_avg,
                'decision_latency_max': self.decision_latency_max,
                'cpu_usage': self.cpu_usage
            },
            'overall_score': self.overall_score
        }

class ScenarioData:
    """场景数据管理"""
    
    def __init__(self):
        self.scenarios: List[Dict] = []
        self.current_index = 0
    
    def add_scenario(self, scenario: Dict):
        """添加测试场景"""
        self.scenarios.append(scenario)
    
    def get_next_scenario(self) -> Optional[Dict]:
        """获取下一个测试场景"""
        if self.current_index < len(self.scenarios):
            scenario = self.scenarios[self.current_index]
            self.current_index += 1
            return scenario
        return None
    
    def reset(self):
        """重置场景索引"""
        self.current_index = 0
    
    def load_highd_scenarios(self, highd_data_path: str, num_scenarios: int = 100) -> bool:
        """从HighD数据集加载测试场景"""
        try:
            import pandas as pd
            
            # 读取tracks数据 (仅读取第一个文件作为示例)
            tracks_file = f"{highd_data_path}/01_tracks.csv"
            if not Path(tracks_file).exists():
                print(f"警告: 找不到HighD数据文件 {tracks_file}")
                return False
            
            tracks_df = pd.read_csv(tracks_file)
            
            # 从轨迹数据中提取测试场景
            scenarios_generated = 0
            for frame_id in tracks_df['frame'].unique()[:num_scenarios]:
                frame_data = tracks_df[tracks_df['frame'] == frame_id]
                
                for _, vehicle in frame_data.iterrows():
                    # 查找前方车辆
                    front_vehicles = frame_data[
                        (frame_data['laneId'] == vehicle['laneId']) &
                        (frame_data['x'] > vehicle['x']) &
                        (frame_data['id'] != vehicle['id'])
                    ]
                    
                    if len(front_vehicles) > 0:
                        front_vehicle = front_vehicles.iloc[0]
                        front_distance = front_vehicle['x'] - vehicle['x']
                        
                        scenario = {
                            'frame_id': frame_id,
                            'ego_speed': vehicle['xVelocity'] * 3.6,  # 转换为km/h
                            'ego_acceleration': vehicle.get('xAcceleration', 0.0),
                            'front_distance': front_distance,
                            'front_speed': front_vehicle['xVelocity'] * 3.6,
                            'lane_id': vehicle['laneId'],
                            'timestamp': frame_id * 0.04,  # 25fps
                            'risk_level': self._calculate_risk_level(front_distance, vehicle['xVelocity'])
                        }
                        
                        self.add_scenario(scenario)
                        scenarios_generated += 1
                        
                        if scenarios_generated >= num_scenarios:
                            break
                
                if scenarios_generated >= num_scenarios:
                    break
            
            print(f"✅ 成功加载 {len(self.scenarios)} 个HighD测试场景")
            return True
            
        except Exception as e:
            print(f"❌ 加载HighD场景失败: {e}")
            return False
    
    def _calculate_risk_level(self, front_distance: float, ego_speed: float) -> str:
        """计算风险等级"""
        if front_distance < 15:
            return 'high'
        elif front_distance < 30:
            return 'medium'
        else:
            return 'low'
    
    def generate_synthetic_scenarios(self, num_scenarios: int = 50):
        """生成合成测试场景"""
        np.random.seed(42)  # 确保可重复性
        
        for i in range(num_scenarios):
            # 随机生成场景参数
            ego_speed = np.random.uniform(30, 80)  # km/h
            front_distance = np.random.exponential(35) + 10  # m，指数分布更真实
            front_speed = np.random.uniform(20, 90)  # km/h
            
            scenario = {
                'scenario_id': f'synthetic_{i:03d}',
                'ego_speed': ego_speed,
                'ego_acceleration': np.random.uniform(-2, 2),
                'front_distance': front_distance,
                'front_speed': front_speed,
                'lane_id': np.random.choice([1, 2, 3]),
                'timestamp': i * 0.1,
                'risk_level': self._calculate_risk_level(front_distance, ego_speed)
            }
            
            self.add_scenario(scenario)
        
        print(f"✅ 生成 {num_scenarios} 个合成测试场景")

class DecisionEvaluator:
    """决策评估器"""
    
    def __init__(self, scenario_data: ScenarioData):
        self.scenario_data = scenario_data
        self.evaluation_results: Dict[str, EvaluationMetrics] = {}
        
    def evaluate_algorithm(self, algorithm: BaselineDecisionMaker, 
                         algorithm_name: Optional[str] = None) -> EvaluationMetrics:
        """评估单个决策算法"""
        
        name = algorithm_name or algorithm.name
        print(f"🔬 开始评估算法: {name}")
        
        # 重置场景索引
        self.scenario_data.reset()
        
        # 收集评估数据
        decisions: List[ControlCommand] = []
        scenario_count = 0
        safety_violations = 0
        emergency_brakes = 0
        
        # 遍历所有测试场景
        while True:
            scenario = self.scenario_data.get_next_scenario()
            if scenario is None:
                break
            
            # 生成决策
            decision = algorithm.make_decision(scenario)
            decisions.append(decision)
            scenario_count += 1
            
            # 统计安全事件
            if decision.action == DecisionAction.EMERGENCY_BRAKE:
                emergency_brakes += 1
            
            if decision.safety_margin < 0.3:
                safety_violations += 1
        
        # 计算评估指标
        metrics = self._calculate_metrics(decisions, scenario_count, 
                                        safety_violations, emergency_brakes)
        
        # 保存结果
        self.evaluation_results[name] = metrics
        
        print(f"✅ {name} 评估完成: 综合评分 {metrics.overall_score:.3f}")
        return metrics
    
    def _calculate_metrics(self, decisions: List[ControlCommand], 
                         scenario_count: int, safety_violations: int, 
                         emergency_brakes: int) -> EvaluationMetrics:
        """计算详细评估指标"""
        
        if not decisions:
            return EvaluationMetrics()
        
        # 提取数据
        accelerations = [d.target_acceleration for d in decisions]
        speeds = [d.target_speed for d in decisions]
        safety_margins = [d.safety_margin for d in decisions]
        execution_times = [d.execution_time for d in decisions]
        confidences = [d.confidence for d in decisions]
        
        # 安全性指标
        collision_risk = 1.0 - np.mean(safety_margins)
        ttc_violations = safety_violations
        safety_margin_avg = np.mean(safety_margins)
        
        # 效率指标
        speed_efficiency = np.mean([min(1.0, s/60.0) for s in speeds])  # 假设目标60km/h
        travel_time = len(decisions) * 0.1  # 假设0.1s间隔
        fuel_consumption = self._estimate_fuel_consumption(speeds, accelerations)
        
        # 舒适性指标
        acceleration_variance = np.var(accelerations)
        jerk_metric = self._calculate_jerk(accelerations)
        comfort_score = self._calculate_comfort_score(acceleration_variance, jerk_metric)
        
        # 性能指标
        decision_latency_avg = np.mean(execution_times)
        decision_latency_max = np.max(execution_times)
        cpu_usage = decision_latency_avg / 10.0  # 简单估算
        
        # 综合评分 (加权平均)
        safety_score = max(0, 1.0 - collision_risk - ttc_violations/scenario_count)
        efficiency_score = speed_efficiency * 0.8 + (1.0 - min(1.0, travel_time/100.0)) * 0.2
        
        overall_score = (
            safety_score * 0.4 +      # 安全性权重40%
            efficiency_score * 0.3 +   # 效率权重30%
            comfort_score * 0.2 +      # 舒适性权重20%
            min(1.0, np.mean(confidences)) * 0.1  # 置信度权重10%
        )
        
        return EvaluationMetrics(
            collision_risk_score=collision_risk,
            ttc_violations=ttc_violations,
            emergency_brakes=emergency_brakes,
            safety_margin_avg=safety_margin_avg,
            speed_efficiency=speed_efficiency,
            travel_time=travel_time,
            fuel_consumption=fuel_consumption,
            acceleration_variance=acceleration_variance,
            jerk_metric=jerk_metric,
            comfort_score=comfort_score,
            decision_latency_avg=decision_latency_avg,
            decision_latency_max=decision_latency_max,
            cpu_usage=cpu_usage,
            overall_score=overall_score
        )
    
    def _estimate_fuel_consumption(self, speeds: List[float], 
                                 accelerations: List[float]) -> float:
        """估算燃料消耗"""
        # 简化的燃料消耗模型
        base_consumption = np.mean(speeds) * 0.1  # 基础消耗
        acceleration_penalty = sum([max(0, a) * 2 for a in accelerations])  # 加速惩罚
        return base_consumption + acceleration_penalty
    
    def _calculate_jerk(self, accelerations: List[float]) -> float:
        """计算急动度指标"""
        if len(accelerations) < 2:
            return 0.0
        
        jerks = []
        for i in range(1, len(accelerations)):
            jerk = abs(accelerations[i] - accelerations[i-1]) / 0.1  # 假设0.1s间隔
            jerks.append(jerk)
        
        return np.mean(jerks)
    
    def _calculate_comfort_score(self, acceleration_variance: float, 
                               jerk_metric: float) -> float:
        """计算舒适性评分"""
        # 舒适性评分：方差和急动度越小越好
        comfort = 1.0 / (1.0 + acceleration_variance + jerk_metric)
        return min(1.0, comfort)
    
    def compare_algorithms(self, algorithms: List[BaselineDecisionMaker], 
                         save_results: bool = True) -> Dict[str, EvaluationMetrics]:
        """比较多个决策算法"""
        
        print(f"🎯 开始比较 {len(algorithms)} 个决策算法")
        print("=" * 60)
        
        results = {}
        
        # 评估每个算法
        for algorithm in algorithms:
            metrics = self.evaluate_algorithm(algorithm)
            results[algorithm.name] = metrics
        
        # 输出比较结果
        self._print_comparison_results(results)
        
        # 保存结果
        if save_results:
            self._save_results(results)
        
        return results
    
    def _print_comparison_results(self, results: Dict[str, EvaluationMetrics]):
        """打印比较结果"""
        
        print("\n📊 算法对比结果")
        print("=" * 80)
        
        # 按综合评分排序
        sorted_results = sorted(results.items(), 
                              key=lambda x: x[1].overall_score, 
                              reverse=True)
        
        print(f"{'算法名称':<15} {'综合评分':<10} {'安全性':<10} {'效率':<10} {'舒适性':<10} {'响应时间':<10}")
        print("-" * 80)
        
        for name, metrics in sorted_results:
            safety_score = 1.0 - metrics.collision_risk_score
            print(f"{name:<15} {metrics.overall_score:<10.3f} {safety_score:<10.3f} "
                  f"{metrics.speed_efficiency:<10.3f} {metrics.comfort_score:<10.3f} "
                  f"{metrics.decision_latency_avg:<10.2f}")
        
        # 最佳算法
        best_algorithm = sorted_results[0]
        print(f"\n🏆 最佳算法: {best_algorithm[0]} (评分: {best_algorithm[1].overall_score:.3f})")
        
        # 详细指标
        print(f"\n📈 详细指标对比:")
        for name, metrics in sorted_results:
            print(f"\n{name}:")
            print(f"  🛡️  安全性: 碰撞风险{metrics.collision_risk_score:.3f}, "
                  f"安全裕度{metrics.safety_margin_avg:.3f}, 紧急制动{metrics.emergency_brakes}次")
            print(f"  ⚡ 效率性: 速度效率{metrics.speed_efficiency:.3f}, "
                  f"燃料消耗{metrics.fuel_consumption:.2f}")
            print(f"  😌 舒适性: 加速度方差{metrics.acceleration_variance:.3f}, "
                  f"急动度{metrics.jerk_metric:.3f}")
            print(f"  ⏱️  性能: 平均响应{metrics.decision_latency_avg:.2f}ms, "
                  f"最大响应{metrics.decision_latency_max:.2f}ms")
    
    def _save_results(self, results: Dict[str, EvaluationMetrics]):
        """保存评估结果"""
        
        output_dir = Path("evaluation_results")
        output_dir.mkdir(exist_ok=True)
        
        # 保存详细结果
        detailed_results = {}
        for name, metrics in results.items():
            detailed_results[name] = metrics.to_dict()
        
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        results_file = output_dir / f"evaluation_results_{timestamp}.json"
        
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(detailed_results, f, indent=2, ensure_ascii=False)
        
        print(f"\n💾 评估结果已保存到: {results_file}")
        
        # 保存汇总报告
        summary_file = output_dir / f"summary_report_{timestamp}.txt"
        with open(summary_file, 'w', encoding='utf-8') as f:
            f.write("决策算法评估报告\n")
            f.write("=" * 50 + "\n\n")
            
            # 按评分排序
            sorted_results = sorted(results.items(), 
                                  key=lambda x: x[1].overall_score, 
                                  reverse=True)
            
            for name, metrics in sorted_results:
                f.write(f"{name}:\n")
                f.write(f"  综合评分: {metrics.overall_score:.3f}\n")
                f.write(f"  安全性: {1.0 - metrics.collision_risk_score:.3f}\n")
                f.write(f"  效率性: {metrics.speed_efficiency:.3f}\n")
                f.write(f"  舒适性: {metrics.comfort_score:.3f}\n")
                f.write(f"  响应时间: {metrics.decision_latency_avg:.2f}ms\n\n")
        
        print(f"📄 汇总报告已保存到: {summary_file}")

# 测试代码
if __name__ == "__main__":
    from baseline_algorithms import BaselineDecisionFactory
    
    print("🚗 决策评估系统测试")
    print("=" * 50)
    
    # 创建场景数据
    scenario_data = ScenarioData()
    scenario_data.generate_synthetic_scenarios(30)
    
    # 创建评估器
    evaluator = DecisionEvaluator(scenario_data)
    
    # 创建基准算法
    algorithms = BaselineDecisionFactory.create_all_baselines()
    
    # 进行比较评估
    results = evaluator.compare_algorithms(algorithms)
    
    print(f"\n✅ 评估完成，共测试了 {len(results)} 个算法")
