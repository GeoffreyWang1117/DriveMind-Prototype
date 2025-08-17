"""
传统风险场模型 - DriveMind项目
Traditional Risk Field Model for Risk Assessment

集成现有的风险场模型，为DriveMind提供基础风险评估能力
"""

import sys
import os
from pathlib import Path
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Union
import warnings
warnings.filterwarnings('ignore')

# 添加已有的风险场模型路径
risk_model_path = Path("/home/coder-gw/autodrive/risk-field-model-python")
sys.path.append(str(risk_model_path))

try:
    from risk_field_model import RiskFieldModel
    RISK_MODEL_AVAILABLE = True
except ImportError:
    print("⚠️  未能导入现有风险场模型，将使用简化版本")
    RISK_MODEL_AVAILABLE = False

class TraditionalRiskAssessment:
    """
    传统风险评估类
    
    功能：
    1. 集成现有的风险场模型
    2. 计算多车辆场景的风险分布
    3. 定义风险阈值和等级
    4. 提供风险量化指标
    """
    
    def __init__(self, performance_mode: str = "balanced"):
        """
        初始化风险评估模型
        
        Args:
            performance_mode: 性能模式 ("fast", "balanced", "accurate")
        """
        self.performance_mode = performance_mode
        
        # 初始化风险场模型
        if RISK_MODEL_AVAILABLE:
            self.risk_model = RiskFieldModel(performance_mode=performance_mode)
            print("✅ 使用完整风险场模型")
        else:
            self.risk_model = None
            print("⚠️  使用简化风险评估模型")
        
        # 风险阈值定义（基于自然驾驶数据NDD）
        self.risk_thresholds = {
            'low': {'min': 0.0, 'max': 0.3, 'description': '低风险 - 正常驾驶'},
            'medium': {'min': 0.3, 'max': 0.7, 'description': '中风险 - 需要注意'},
            'high': {'min': 0.7, 'max': 1.0, 'description': '高风险 - 立即行动'}
        }
        
        # 风险指标权重
        self.risk_weights = {
            'spatial_proximity': 0.4,   # 空间距离
            'velocity_conflict': 0.3,   # 速度冲突
            'acceleration_risk': 0.2,   # 加速度风险
            'trajectory_conflict': 0.1  # 轨迹冲突
        }
        
        # 场景特定参数
        self.scenario_params = {
            'highway': {
                'typical_speed': 25.0,      # m/s (90 km/h)
                'safe_distance': 50.0,      # m
                'lane_width': 3.75          # m
            },
            'intersection': {
                'typical_speed': 10.0,      # m/s (36 km/h)
                'safe_distance': 20.0,      # m
                'conflict_zone_radius': 15.0 # m
            },
            'roundabout': {
                'typical_speed': 8.0,       # m/s (28.8 km/h)
                'safe_distance': 15.0,      # m
                'yield_distance': 10.0      # m
            }
        }
    
    def assess_scenario_risk(self, tracks_df: pd.DataFrame, scenario_type: str = "highway",
                           current_frame: Optional[int] = None) -> Dict:
        """
        评估场景风险
        
        Args:
            tracks_df: 轨迹数据
            scenario_type: 场景类型 ("highway", "intersection", "roundabout")
            current_frame: 当前帧，None表示分析整个时间序列
            
        Returns:
            风险评估结果字典
        """
        print(f"🔍 开始风险评估 - 场景类型: {scenario_type}")
        
        if current_frame is not None:
            # 分析特定时刻
            frame_data = tracks_df[tracks_df['frame'] == current_frame]
            if frame_data.empty:
                return {'error': f'帧 {current_frame} 无数据'}
            
            risk_result = self._assess_frame_risk(frame_data, scenario_type)
            
        else:
            # 分析时间序列
            risk_result = self._assess_temporal_risk(tracks_df, scenario_type)
        
        # 添加风险等级判断
        risk_result['risk_classification'] = self._classify_risk_levels(risk_result)
        
        print(f"  ✅ 风险评估完成 - 总体风险等级: {risk_result['risk_classification']['overall_level']}")
        
        return risk_result
    
    def _assess_frame_risk(self, frame_data: pd.DataFrame, scenario_type: str) -> Dict:
        """评估单帧风险"""
        vehicles = []
        
        # 准备车辆数据
        for _, vehicle in frame_data.iterrows():
            vehicle_params = [
                vehicle.get('id', vehicle.get('trackId', 0)),
                vehicle.get('x', vehicle.get('xCenter', 0)),
                vehicle.get('y', vehicle.get('yCenter', 0)),
                vehicle.get('velocity_x', vehicle.get('xVelocity', 0)),
                vehicle.get('velocity_y', vehicle.get('yVelocity', 0)),
                vehicle.get('width', 2.0),
                vehicle.get('height', vehicle.get('length', 4.5))
            ]
            vehicles.append(vehicle_params)
        
        if len(vehicles) < 2:
            return {
                'frame_risk': 0.0,
                'vehicle_risks': {},
                'interactions': [],
                'num_vehicles': len(vehicles)
            }
        
        # 计算车辆间相互作用风险
        interactions = self._calculate_vehicle_interactions(vehicles, scenario_type)
        
        # 计算总体风险
        frame_risk = self._calculate_aggregate_risk(interactions)
        
        # 计算每辆车的风险值
        vehicle_risks = self._calculate_individual_risks(vehicles, interactions)
        
        return {
            'frame_risk': frame_risk,
            'vehicle_risks': vehicle_risks,
            'interactions': interactions,
            'num_vehicles': len(vehicles)
        }
    
    def _assess_temporal_risk(self, tracks_df: pd.DataFrame, scenario_type: str) -> Dict:
        """评估时间序列风险"""
        frame_risks = []
        high_risk_frames = []
        
        # 按帧分析
        for frame in tracks_df['frame'].unique()[::5]:  # 每5帧分析一次以提高效率
            frame_data = tracks_df[tracks_df['frame'] == frame]
            frame_result = self._assess_frame_risk(frame_data, scenario_type)
            
            frame_risks.append({
                'frame': frame,
                'risk': frame_result['frame_risk'],
                'num_vehicles': frame_result['num_vehicles']
            })
            
            # 记录高风险帧
            if frame_result['frame_risk'] > self.risk_thresholds['high']['min']:
                high_risk_frames.append({
                    'frame': frame,
                    'risk': frame_result['frame_risk'],
                    'details': frame_result
                })
        
        # 计算统计信息
        risk_values = [f['risk'] for f in frame_risks]
        
        temporal_result = {
            'temporal_analysis': {
                'max_risk': float(np.max(risk_values)) if risk_values else 0.0,
                'mean_risk': float(np.mean(risk_values)) if risk_values else 0.0,
                'risk_variance': float(np.var(risk_values)) if risk_values else 0.0,
                'high_risk_frame_count': len(high_risk_frames),
                'total_frames_analyzed': len(frame_risks)
            },
            'frame_risks': frame_risks,
            'high_risk_events': high_risk_frames
        }
        
        return temporal_result
    
    def _calculate_vehicle_interactions(self, vehicles: List, scenario_type: str) -> List[Dict]:
        """计算车辆间相互作用"""
        interactions = []
        params = self.scenario_params[scenario_type]
        
        for i in range(len(vehicles)):
            for j in range(i+1, len(vehicles)):
                v1, v2 = vehicles[i], vehicles[j]
                
                # 空间距离
                dx = v1[1] - v2[1]  # x位置差
                dy = v1[2] - v2[2]  # y位置差
                distance = np.sqrt(dx**2 + dy**2)
                
                # 相对速度
                dvx = v1[3] - v2[3]  # x速度差
                dvy = v1[4] - v2[4]  # y速度差
                relative_speed = np.sqrt(dvx**2 + dvy**2)
                
                # 计算风险组件
                spatial_risk = self._calculate_spatial_risk(distance, params['safe_distance'])
                velocity_risk = self._calculate_velocity_risk(relative_speed, params['typical_speed'])
                
                # TTC计算
                ttc = self._calculate_ttc(dx, dy, dvx, dvy)
                
                interaction = {
                    'vehicle_pair': (v1[0], v2[0]),
                    'distance': distance,
                    'relative_speed': relative_speed,
                    'ttc': ttc,
                    'spatial_risk': spatial_risk,
                    'velocity_risk': velocity_risk,
                    'total_risk': spatial_risk * self.risk_weights['spatial_proximity'] + 
                                velocity_risk * self.risk_weights['velocity_conflict']
                }
                
                interactions.append(interaction)
        
        return interactions
    
    def _calculate_spatial_risk(self, distance: float, safe_distance: float) -> float:
        """计算空间风险"""
        if distance >= safe_distance:
            return 0.0
        else:
            # 距离越近风险越高，使用指数衰减
            return np.exp(-(distance / safe_distance * 3))
    
    def _calculate_velocity_risk(self, relative_speed: float, typical_speed: float) -> float:
        """计算速度风险"""
        if relative_speed <= typical_speed * 0.1:  # 10%的典型速度
            return 0.0
        else:
            # 相对速度越高风险越大
            return min(1.0, relative_speed / typical_speed)
    
    def _calculate_ttc(self, dx: float, dy: float, dvx: float, dvy: float) -> float:
        """计算碰撞时间(TTC)"""
        if abs(dvx) < 1e-6 and abs(dvy) < 1e-6:
            return float('inf')  # 相对速度为0
        
        # 计算最短距离时间
        relative_velocity_squared = dvx**2 + dvy**2
        dot_product = dx * dvx + dy * dvy
        
        if dot_product >= 0:
            return float('inf')  # 车辆正在分离
        
        ttc = -(dot_product) / relative_velocity_squared
        return max(0.0, ttc)
    
    def _calculate_aggregate_risk(self, interactions: List[Dict]) -> float:
        """计算聚合风险"""
        if not interactions:
            return 0.0
        
        # 使用最大风险作为聚合风险（保守估计）
        max_risk = max(interaction['total_risk'] for interaction in interactions)
        
        # 考虑交互数量的影响
        interaction_factor = 1.0 + 0.1 * (len(interactions) - 1)  # 交互越多，风险略有增加
        
        return min(1.0, max_risk * interaction_factor)
    
    def _calculate_individual_risks(self, vehicles: List, interactions: List[Dict]) -> Dict:
        """计算每辆车的个体风险"""
        vehicle_risks = {}
        
        for vehicle in vehicles:
            vehicle_id = vehicle[0]
            
            # 找到涉及该车辆的所有交互
            relevant_interactions = [
                inter for inter in interactions 
                if vehicle_id in inter['vehicle_pair']
            ]
            
            if relevant_interactions:
                max_risk = max(inter['total_risk'] for inter in relevant_interactions)
                vehicle_risks[vehicle_id] = max_risk
            else:
                vehicle_risks[vehicle_id] = 0.0
        
        return vehicle_risks
    
    def _classify_risk_levels(self, risk_result: Dict) -> Dict:
        """分类风险等级"""
        classification = {}
        
        if 'frame_risk' in risk_result:
            # 单帧分析
            risk_value = risk_result['frame_risk']
            classification['overall_level'] = self._get_risk_level(risk_value)
            classification['overall_risk'] = risk_value
            
        elif 'temporal_analysis' in risk_result:
            # 时间序列分析
            max_risk = risk_result['temporal_analysis']['max_risk']
            mean_risk = risk_result['temporal_analysis']['mean_risk']
            
            classification['peak_level'] = self._get_risk_level(max_risk)
            classification['average_level'] = self._get_risk_level(mean_risk)
            classification['overall_level'] = self._get_risk_level(max_risk)  # 使用峰值风险
            classification['overall_risk'] = max_risk
        
        return classification
    
    def _get_risk_level(self, risk_value: float) -> str:
        """获取风险等级"""
        for level, threshold in self.risk_thresholds.items():
            if threshold['min'] <= risk_value <= threshold['max']:
                return level
        return 'unknown'
    
    def generate_risk_report(self, risk_result: Dict, scenario_type: str) -> str:
        """生成风险评估报告"""
        report = []
        report.append("=" * 50)
        report.append("    风险评估报告")
        report.append("=" * 50)
        
        report.append(f"场景类型: {scenario_type}")
        
        if 'risk_classification' in risk_result:
            classification = risk_result['risk_classification']
            report.append(f"总体风险等级: {classification['overall_level']}")
            report.append(f"风险值: {classification['overall_risk']:.3f}")
        
        if 'temporal_analysis' in risk_result:
            temporal = risk_result['temporal_analysis']
            report.append("\n时间序列分析:")
            report.append(f"  最大风险: {temporal['max_risk']:.3f}")
            report.append(f"  平均风险: {temporal['mean_risk']:.3f}")
            report.append(f"  高风险事件数: {temporal['high_risk_frame_count']}")
            report.append(f"  总分析帧数: {temporal['total_frames_analyzed']}")
        
        if 'high_risk_events' in risk_result and risk_result['high_risk_events']:
            report.append("\n高风险事件:")
            for event in risk_result['high_risk_events'][:5]:  # 显示前5个
                report.append(f"  帧 {event['frame']}: 风险值 {event['risk']:.3f}")
        
        report.append("\n风险阈值说明:")
        for level, threshold in self.risk_thresholds.items():
            report.append(f"  {level}: {threshold['min']:.1f}-{threshold['max']:.1f} - {threshold['description']}")
        
        return "\n".join(report)


def main():
    """测试函数"""
    print("🧪 测试传统风险评估模块...")
    
    # 创建测试数据
    test_data = pd.DataFrame({
        'frame': [1, 1, 1, 2, 2, 2],
        'trackId': [1, 2, 3, 1, 2, 3],
        'xCenter': [10, 15, 25, 11, 16, 24],
        'yCenter': [5, 5, 5, 5, 5, 5],
        'xVelocity': [10, 8, 12, 10, 8, 12],
        'yVelocity': [0, 0, 0, 0, 0, 0],
        'width': [2.0, 2.0, 2.0, 2.0, 2.0, 2.0],
        'length': [4.5, 4.5, 4.5, 4.5, 4.5, 4.5]
    })
    
    # 初始化风险评估
    risk_assessor = TraditionalRiskAssessment()
    
    # 测试单帧风险评估
    print("\n📊 测试单帧风险评估...")
    frame_result = risk_assessor.assess_scenario_risk(test_data, "highway", current_frame=1)
    print(f"单帧风险: {frame_result.get('frame_risk', 0):.3f}")
    
    # 测试时间序列风险评估
    print("\n📈 测试时间序列风险评估...")
    temporal_result = risk_assessor.assess_scenario_risk(test_data, "highway")
    
    # 生成报告
    report = risk_assessor.generate_risk_report(temporal_result, "highway")
    print("\n" + report)


if __name__ == "__main__":
    main()
