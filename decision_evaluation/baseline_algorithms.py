"""
基准决策算法模块
Baseline Decision Algorithms Module

实现多种传统决策算法作为对比基准
"""

import numpy as np
from typing import Dict, List, Optional
from dataclasses import dataclass
from enum import Enum
import time

class DecisionAction(Enum):
    """决策动作枚举"""
    MAINTAIN_SPEED = "maintain_speed"
    ACCELERATE = "accelerate"
    DECELERATE = "decelerate"
    CHANGE_LANE_LEFT = "change_lane_left"
    CHANGE_LANE_RIGHT = "change_lane_right"
    EMERGENCY_BRAKE = "emergency_brake"
    STOP = "stop"

@dataclass
class ControlCommand:
    """标准化控制命令"""
    timestamp: float
    action: DecisionAction
    target_speed: float  # km/h
    target_acceleration: float  # m/s²
    lateral_offset: float  # 车道偏移量 (m)
    confidence: float  # 决策置信度 [0-1]
    reasoning: str  # 决策理由
    safety_margin: float  # 安全裕度
    execution_time: float  # 决策用时 (ms)

class BaselineDecisionMaker:
    """基准决策算法基类"""
    
    def __init__(self, name: str, config: Optional[Dict] = None):
        self.name = name
        self.config = config or {}
        self.decision_count = 0
        self.execution_times = []
    
    def make_decision(self, scenario_data: Dict) -> ControlCommand:
        """生成决策命令"""
        start_time = time.time()
        
        # 子类实现具体决策逻辑
        command = self._generate_decision(scenario_data)
        
        execution_time = (time.time() - start_time) * 1000  # ms
        command.execution_time = execution_time
        command.timestamp = time.time()
        
        self.decision_count += 1
        self.execution_times.append(execution_time)
        
        return command
    
    def _generate_decision(self, scenario_data: Dict) -> ControlCommand:
        """子类需要实现的决策逻辑"""
        raise NotImplementedError
    
    def get_stats(self) -> Dict:
        """获取统计信息"""
        if not self.execution_times:
            return {}
        
        return {
            'name': self.name,
            'total_decisions': self.decision_count,
            'avg_execution_time_ms': np.mean(self.execution_times),
            'max_execution_time_ms': np.max(self.execution_times),
            'min_execution_time_ms': np.min(self.execution_times),
            'std_execution_time_ms': np.std(self.execution_times)
        }

class RuleBasedDecisionMaker(BaselineDecisionMaker):
    """基于规则的决策算法"""
    
    def __init__(self, config: Optional[Dict] = None):
        default_config = {
            'safe_following_distance': 30.0,  # 安全跟车距离 (m)
            'emergency_distance': 15.0,       # 紧急制动距离 (m)
            'target_speed': 60.0,             # 目标速度 (km/h)
            'speed_tolerance': 5.0,           # 速度容忍度 (km/h)
            'lane_change_threshold': 50.0,    # 变道阈值距离 (m)
        }
        if config:
            default_config.update(config)
        
        super().__init__("RuleBased", default_config)
    
    def _generate_decision(self, scenario_data: Dict) -> ControlCommand:
        """基于规则的决策逻辑"""
        
        # 提取关键信息
        ego_speed = scenario_data.get('ego_speed', 50.0)  # km/h
        front_vehicle_distance = scenario_data.get('front_distance', 100.0)  # m
        front_vehicle_speed = scenario_data.get('front_speed', 50.0)  # km/h
        # risk_level可以用于未来扩展不同风险等级的决策策略
        # risk_level = scenario_data.get('risk_level', 'low')
        
        # 转换为m/s
        ego_speed_ms = ego_speed / 3.6
        front_speed_ms = front_vehicle_speed / 3.6
        
        # 计算相对速度
        relative_speed = ego_speed_ms - front_speed_ms
        
        # 计算TTC (Time to Collision)
        if relative_speed > 0 and front_vehicle_distance > 0:
            ttc = front_vehicle_distance / relative_speed
        else:
            ttc = float('inf')
        
        # 决策逻辑
        if front_vehicle_distance < self.config['emergency_distance']:
            # 紧急情况
            action = DecisionAction.EMERGENCY_BRAKE
            target_speed = 0.0
            target_acceleration = -8.0  # 紧急制动
            confidence = 0.95
            reasoning = f"紧急制动：前车距离{front_vehicle_distance:.1f}m < 紧急阈值{self.config['emergency_distance']:.1f}m"
            safety_margin = 0.0
            
        elif ttc < 3.0 and relative_speed > 0:
            # 碰撞风险高
            action = DecisionAction.DECELERATE
            target_speed = max(0, front_vehicle_speed - 10)
            target_acceleration = -3.0
            confidence = 0.9
            reasoning = f"减速避让：TTC={ttc:.1f}s < 3s，相对速度{relative_speed:.1f}m/s"
            safety_margin = ttc / 3.0
            
        elif front_vehicle_distance < self.config['safe_following_distance']:
            # 跟车距离不足
            action = DecisionAction.DECELERATE
            target_speed = max(0, front_vehicle_speed)
            target_acceleration = -2.0
            confidence = 0.8
            reasoning = f"保持安全距离：当前距离{front_vehicle_distance:.1f}m < 安全距离{self.config['safe_following_distance']:.1f}m"
            safety_margin = front_vehicle_distance / self.config['safe_following_distance']
            
        elif ego_speed < self.config['target_speed'] - self.config['speed_tolerance']:
            # 速度过低，需要加速
            action = DecisionAction.ACCELERATE
            target_speed = self.config['target_speed']
            target_acceleration = 1.5
            confidence = 0.7
            reasoning = f"速度过低：当前{ego_speed:.1f}km/h < 目标{self.config['target_speed']:.1f}km/h"
            safety_margin = front_vehicle_distance / self.config['safe_following_distance']
            
        elif ego_speed > self.config['target_speed'] + self.config['speed_tolerance']:
            # 速度过高，需要减速
            action = DecisionAction.DECELERATE
            target_speed = self.config['target_speed']
            target_acceleration = -1.0
            confidence = 0.7
            reasoning = f"速度过高：当前{ego_speed:.1f}km/h > 目标{self.config['target_speed']:.1f}km/h"
            safety_margin = front_vehicle_distance / self.config['safe_following_distance']
            
        else:
            # 保持当前状态
            action = DecisionAction.MAINTAIN_SPEED
            target_speed = ego_speed
            target_acceleration = 0.0
            confidence = 0.6
            reasoning = f"保持当前状态：速度{ego_speed:.1f}km/h，距离{front_vehicle_distance:.1f}m"
            safety_margin = min(1.0, front_vehicle_distance / self.config['safe_following_distance'])
        
        return ControlCommand(
            timestamp=0,  # 将在基类中设置
            action=action,
            target_speed=target_speed,
            target_acceleration=target_acceleration,
            lateral_offset=0.0,
            confidence=confidence,
            reasoning=reasoning,
            safety_margin=safety_margin,
            execution_time=0  # 将在基类中设置
        )

class PIDControllerDecisionMaker(BaselineDecisionMaker):
    """基于PID控制的决策算法"""
    
    def __init__(self, config: Optional[Dict] = None):
        default_config = {
            'kp': 0.5,  # 比例系数
            'ki': 0.1,  # 积分系数
            'kd': 0.05, # 微分系数
            'target_following_distance': 35.0,  # 目标跟车距离
            'max_acceleration': 2.0,  # 最大加速度
            'max_deceleration': -4.0,  # 最大减速度
        }
        if config:
            default_config.update(config)
        
        super().__init__("PIDController", default_config)
        
        # PID控制器状态
        self.previous_error = 0.0
        self.integral_error = 0.0
        self.previous_time = time.time()
    
    def _generate_decision(self, scenario_data: Dict) -> ControlCommand:
        """基于PID控制的决策逻辑"""
        
        # 提取信息
        ego_speed = scenario_data.get('ego_speed', 50.0)  # km/h
        front_distance = scenario_data.get('front_distance', 100.0)  # m
        front_speed = scenario_data.get('front_speed', 50.0)  # km/h
        
        current_time = time.time()
        dt = current_time - self.previous_time
        self.previous_time = current_time
        
        # 计算跟车距离误差
        distance_error = front_distance - self.config['target_following_distance']
        
        # 计算速度差
        speed_diff = (front_speed - ego_speed) / 3.6  # 转换为m/s
        
        # PID控制计算
        # 比例项
        proportional = self.config['kp'] * distance_error
        
        # 积分项
        self.integral_error += distance_error * dt
        integral = self.config['ki'] * self.integral_error
        
        # 微分项
        derivative = self.config['kd'] * (distance_error - self.previous_error) / max(dt, 0.001)
        self.previous_error = distance_error
        
        # PID输出 (目标加速度)
        pid_output = proportional + integral + derivative
        
        # 添加速度跟随项
        target_acceleration = pid_output + speed_diff * 0.5
        
        # 限制加速度范围
        target_acceleration = np.clip(
            target_acceleration,
            self.config['max_deceleration'],
            self.config['max_acceleration']
        )
        
        # 确定动作类型
        if target_acceleration > 0.5:
            action = DecisionAction.ACCELERATE
        elif target_acceleration < -0.5:
            action = DecisionAction.DECELERATE
        else:
            action = DecisionAction.MAINTAIN_SPEED
        
        # 计算目标速度
        target_speed = max(0, ego_speed + target_acceleration * 2.5 * 3.6)  # 假设2.5秒响应时间
        
        # 计算置信度和安全裕度
        confidence = 0.8 - min(0.3, abs(distance_error) / 50.0)
        safety_margin = max(0, min(1.0, front_distance / 50.0))
        
        reasoning = f"PID控制：距离误差{distance_error:.1f}m，目标加速度{target_acceleration:.2f}m/s²"
        
        return ControlCommand(
            timestamp=0,
            action=action,
            target_speed=target_speed,
            target_acceleration=target_acceleration,
            lateral_offset=0.0,
            confidence=confidence,
            reasoning=reasoning,
            safety_margin=safety_margin,
            execution_time=0
        )

class PotentialFieldDecisionMaker(BaselineDecisionMaker):
    """基于人工势场的决策算法"""
    
    def __init__(self, config: Optional[Dict] = None):
        default_config = {
            'attractive_gain': 1.0,     # 目标吸引力增益
            'repulsive_gain': 100.0,    # 障碍物排斥力增益
            'safety_distance': 20.0,    # 安全距离
            'target_speed': 60.0,       # 目标速度
        }
        if config:
            default_config.update(config)
        
        super().__init__("PotentialField", default_config)
    
    def _generate_decision(self, scenario_data: Dict) -> ControlCommand:
        """基于势场的决策逻辑"""
        
        # 提取信息
        ego_speed = scenario_data.get('ego_speed', 50.0)
        front_distance = scenario_data.get('front_distance', 100.0)
        # front_speed用于扩展速度匹配算法
        # front_speed = scenario_data.get('front_speed', 50.0)
        
        # 计算吸引力 (朝向目标速度)
        speed_diff = self.config['target_speed'] - ego_speed
        attractive_force = self.config['attractive_gain'] * speed_diff
        
        # 计算排斥力 (远离前车)
        if front_distance > 0:
            repulsive_force = -self.config['repulsive_gain'] / max(front_distance, 1.0)**2
        else:
            repulsive_force = -self.config['repulsive_gain']
        
        # 合成力
        total_force = attractive_force + repulsive_force
        
        # 转换为加速度命令
        target_acceleration = np.clip(total_force * 0.1, -4.0, 2.0)
        
        # 确定动作
        if target_acceleration > 0.3:
            action = DecisionAction.ACCELERATE
        elif target_acceleration < -0.3:
            action = DecisionAction.DECELERATE
        else:
            action = DecisionAction.MAINTAIN_SPEED
        
        target_speed = max(0, ego_speed + target_acceleration * 2.0 * 3.6)
        
        confidence = 0.7
        safety_margin = min(1.0, front_distance / self.config['safety_distance'])
        reasoning = f"势场法：吸引力{attractive_force:.2f}，排斥力{repulsive_force:.2f}，合力{total_force:.2f}"
        
        return ControlCommand(
            timestamp=0,
            action=action,
            target_speed=target_speed,
            target_acceleration=target_acceleration,
            lateral_offset=0.0,
            confidence=confidence,
            reasoning=reasoning,
            safety_margin=safety_margin,
            execution_time=0
        )

class IntelligentDriverModel(BaselineDecisionMaker):
    """智能驾驶员模型 (IDM)"""
    
    def __init__(self, config: Optional[Dict] = None):
        default_config = {
            'v0': 30.0,        # 期望速度 (m/s)
            's0': 2.0,         # 最小间距 (m)
            'T': 1.5,          # 安全时间间隔 (s)
            'a': 1.5,          # 最大加速度 (m/s²)
            'b': 2.0,          # 舒适减速度 (m/s²)
            'delta': 4.0,      # 加速度指数
        }
        if config:
            default_config.update(config)
        
        super().__init__("IDM", default_config)
    
    def _generate_decision(self, scenario_data: Dict) -> ControlCommand:
        """IDM决策逻辑"""
        
        # 提取信息并转换单位
        ego_speed = scenario_data.get('ego_speed', 50.0) / 3.6  # 转换为m/s
        front_distance = scenario_data.get('front_distance', 100.0)  # m
        front_speed = scenario_data.get('front_speed', 50.0) / 3.6  # 转换为m/s
        
        # IDM参数
        v0 = self.config['v0']
        s0 = self.config['s0'] 
        T = self.config['T']
        a = self.config['a']
        b = self.config['b']
        delta = self.config['delta']
        
        # 计算期望间距
        speed_diff = ego_speed - front_speed
        s_star = s0 + ego_speed * T + (ego_speed * speed_diff) / (2 * np.sqrt(a * b))
        
        # IDM加速度公式
        free_road_term = 1 - (ego_speed / v0) ** delta
        interaction_term = (s_star / max(front_distance, 0.1)) ** 2
        
        target_acceleration = a * (free_road_term - interaction_term)
        
        # 限制加速度范围
        target_acceleration = np.clip(target_acceleration, -4.0, 2.0)
        
        # 确定动作
        if target_acceleration > 0.2:
            action = DecisionAction.ACCELERATE
        elif target_acceleration < -0.2:
            action = DecisionAction.DECELERATE
        else:
            action = DecisionAction.MAINTAIN_SPEED
        
        target_speed = max(0, (ego_speed + target_acceleration * 2.0) * 3.6)  # 转换回km/h
        
        confidence = 0.85
        safety_margin = max(0, min(1.0, front_distance / (s_star + 10)))
        reasoning = f"IDM：期望间距{s_star:.1f}m，实际间距{front_distance:.1f}m，加速度{target_acceleration:.2f}m/s²"
        
        return ControlCommand(
            timestamp=0,
            action=action,
            target_speed=target_speed,
            target_acceleration=target_acceleration,
            lateral_offset=0.0,
            confidence=confidence,
            reasoning=reasoning,
            safety_margin=safety_margin,
            execution_time=0
        )

class BaselineDecisionFactory:
    """基准决策算法工厂"""
    
    @staticmethod
    def create_all_baselines(configs: Optional[Dict] = None) -> List[BaselineDecisionMaker]:
        """创建所有基准算法实例"""
        configs = configs or {}
        
        baseline_instances = [
            RuleBasedDecisionMaker(configs.get('rule_based', {})),
            PIDControllerDecisionMaker(configs.get('pid', {})),
            PotentialFieldDecisionMaker(configs.get('potential_field', {})),
            IntelligentDriverModel(configs.get('idm', {}))
        ]
        
        return baseline_instances
    
    @staticmethod
    def create_baseline(name: str, config: Optional[Dict] = None) -> BaselineDecisionMaker:
        """创建指定的基准算法"""
        name_mapping = {
            'rule_based': RuleBasedDecisionMaker,
            'pid': PIDControllerDecisionMaker,
            'potential_field': PotentialFieldDecisionMaker,
            'idm': IntelligentDriverModel
        }
        
        if name not in name_mapping:
            raise ValueError(f"Unknown baseline algorithm: {name}")
        
        return name_mapping[name](config)

# 测试代码
if __name__ == "__main__":
    # 创建测试场景
    test_scenario = {
        'ego_speed': 55.0,      # km/h
        'front_distance': 25.0,  # m
        'front_speed': 45.0,    # km/h
        'risk_level': 'medium'
    }
    
    # 创建所有基准算法
    baselines = BaselineDecisionFactory.create_all_baselines()
    
    print("🚗 基准决策算法测试")
    print("=" * 50)
    print(f"测试场景: {test_scenario}")
    print("=" * 50)
    
    # 测试每个算法
    for baseline in baselines:
        decision = baseline.make_decision(test_scenario)
        print(f"\n📊 {baseline.name} 决策结果:")
        print(f"   动作: {decision.action.value}")
        print(f"   目标速度: {decision.target_speed:.1f} km/h")
        print(f"   目标加速度: {decision.target_acceleration:.2f} m/s²")
        print(f"   置信度: {decision.confidence:.2f}")
        print(f"   安全裕度: {decision.safety_margin:.2f}")
        print(f"   执行时间: {decision.execution_time:.2f} ms")
        print(f"   决策理由: {decision.reasoning}")
    
    print("\n📈 性能统计:")
    print("-" * 30)
    for baseline in baselines:
        stats = baseline.get_stats()
        print(f"{stats['name']}: {stats['avg_execution_time_ms']:.2f}ms")
