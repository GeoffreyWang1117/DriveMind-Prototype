"""
语料库构建器 - DriveMind项目
Corpus Builder for LLM Integration

构建知识增强的语料库，为LLM提供驾驶场景理解能力
"""

import json
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any
from datetime import datetime
import re

class CorpusBuilder:
    """
    语料库构建器
    
    功能：
    1. 从轨迹数据构建场景描述
    2. 标注风险等级和行为类型
    3. 生成自然语言描述
    4. 构建LLM训练语料
    """
    
    def __init__(self, output_path: str = "/home/coder-gw/autodrive/DriveMind/corpus"):
        """初始化语料库构建器"""
        self.output_path = Path(output_path)
        self.output_path.mkdir(parents=True, exist_ok=True)
        
        # 场景模板库
        self.scenario_templates = {
            'highway': {
                'normal_following': "车辆{ego_id}在高速公路上以{speed:.1f}km/h的速度跟随前车{leading_id}，保持{distance:.1f}米的安全距离。",
                'lane_change': "车辆{ego_id}从{from_lane}车道变更到{to_lane}车道，当前速度{speed:.1f}km/h。",
                'overtaking': "车辆{ego_id}正在以{speed:.1f}km/h的速度超越前方速度为{target_speed:.1f}km/h的车辆{target_id}。",
                'emergency_braking': "车辆{ego_id}在距离前车{distance:.1f}米时紧急制动，减速度达到{deceleration:.1f}m/s²。",
                'high_speed': "车辆{ego_id}在高速公路上以{speed:.1f}km/h的高速行驶，超过了推荐速度。"
            },
            'intersection': {
                'straight_through': "车辆{ego_id}直行通过交叉路口，当前速度{speed:.1f}km/h。",
                'left_turn': "车辆{ego_id}在交叉路口进行左转，注意避让对向直行车辆。",
                'right_turn': "车辆{ego_id}在交叉路口进行右转，注意避让行人和非机动车。",
                'traffic_light': "车辆{ego_id}在红绿灯路口{action}，当前信号灯状态为{light_state}。",
                'pedestrian_conflict': "行人正在穿越道路，车辆{ego_id}需要减速避让。"
            },
            'roundabout': {
                'entering': "车辆{ego_id}进入环形交叉路口，需要让行环岛内车辆。",
                'circulating': "车辆{ego_id}在环岛内以{speed:.1f}km/h的速度行驶。",
                'exiting': "车辆{ego_id}从第{exit_number}个出口离开环岛。",
                'yielding': "车辆{ego_id}在环岛入口让行，等待安全间隙进入。"
            }
        }
        
        # 风险描述模板
        self.risk_templates = {
            'low': [
                "当前场景风险较低，车辆间保持适当距离，无需特殊操作。",
                "交通环境安全，所有车辆正常行驶。",
                "风险等级：低。建议保持当前驾驶状态。"
            ],
            'medium': [
                "检测到中等风险，建议提高警惕并准备采取预防措施。",
                "当前存在潜在冲突，需要密切关注周围车辆动态。",
                "风险等级：中。建议调整速度或位置以确保安全。"
            ],
            'high': [
                "警告：检测到高风险情况，需要立即采取安全措施！",
                "紧急情况：存在碰撞风险，建议立即制动或变道避让。",
                "风险等级：高。必须立即响应以避免潜在事故。"
            ]
        }
        
        # 行为类型映射
        self.behavior_types = {
            'car_following': '跟车行为',
            'lane_changing': '变道行为', 
            'overtaking': '超车行为',
            'merging': '汇入行为',
            'turning': '转向行为',
            'yielding': '让行行为',
            'emergency_response': '紧急响应'
        }
        
        # 语料库统计信息
        self.corpus_stats = {
            'total_scenarios': 0,
            'scenario_types': {},
            'risk_levels': {},
            'behavior_types': {}
        }
    
    def extract_scenario_features(self, tracks_df: pd.DataFrame, 
                                 frame_window: Optional[Tuple[int, int]] = None) -> List[Dict]:
        """
        从轨迹数据提取场景特征
        
        Args:
            tracks_df: 轨迹数据
            frame_window: 帧窗口 (start_frame, end_frame)
            
        Returns:
            场景特征列表
        """
        print("🔍 提取场景特征...")
        
        if frame_window:
            start_frame, end_frame = frame_window
            tracks_df = tracks_df[
                (tracks_df['frame'] >= start_frame) & 
                (tracks_df['frame'] <= end_frame)
            ]
        
        scenarios = []
        
        # 按时间窗口分析
        for frame in tracks_df['frame'].unique()[::25]:  # 每秒分析一次（假设25fps）
            frame_data = tracks_df[tracks_df['frame'] == frame]
            
            if len(frame_data) < 2:
                continue
            
            # 分析每辆车的行为
            for _, ego_vehicle in frame_data.iterrows():
                scenario = self._analyze_vehicle_scenario(ego_vehicle, frame_data, tracks_df)
                if scenario:
                    scenarios.append(scenario)
        
        print(f"  ✅ 提取了 {len(scenarios)} 个场景特征")
        return scenarios
    
    def _analyze_vehicle_scenario(self, ego_vehicle: pd.Series, 
                                 frame_data: pd.DataFrame, 
                                 full_tracks: pd.DataFrame) -> Optional[Dict]:
        """分析单个车辆的场景"""
        ego_id = ego_vehicle.get('trackId', ego_vehicle.get('id'))
        current_frame = ego_vehicle['frame']
        
        # 获取车辆历史轨迹
        ego_history = full_tracks[
            (full_tracks.get('trackId', full_tracks.get('id', pd.Series(dtype=float))) == ego_id) &
            (full_tracks['frame'] <= current_frame)
        ].tail(10)  # 最近10帧
        
        if len(ego_history) < 3:
            return None
        
        # 计算运动特征
        motion_features = self._calculate_motion_features(ego_history)
        
        # 分析周围车辆
        surrounding_analysis = self._analyze_surrounding_vehicles(ego_vehicle, frame_data)
        
        # 判断场景类型
        scenario_type = self._classify_scenario_type(motion_features, surrounding_analysis)
        
        # 评估风险等级
        risk_level = self._assess_scenario_risk(motion_features, surrounding_analysis)
        
        scenario = {
            'timestamp': current_frame,
            'ego_vehicle_id': ego_id,
            'scenario_type': scenario_type,
            'risk_level': risk_level,
            'motion_features': motion_features,
            'surrounding_analysis': surrounding_analysis,
            'spatial_context': {
                'position': (float(ego_vehicle.get('xCenter', ego_vehicle.get('x', 0))),
                           float(ego_vehicle.get('yCenter', ego_vehicle.get('y', 0)))),
                'velocity': (float(ego_vehicle.get('xVelocity', 0)),
                           float(ego_vehicle.get('yVelocity', 0))),
                'heading': float(ego_vehicle.get('heading', 0))
            }
        }
        
        return scenario
    
    def _calculate_motion_features(self, ego_history: pd.DataFrame) -> Dict:
        """计算运动特征"""
        if len(ego_history) < 2:
            return {}
        
        # 速度变化
        if 'xVelocity' in ego_history.columns and 'yVelocity' in ego_history.columns:
            vx_values = ego_history['xVelocity'].to_numpy()
            vy_values = ego_history['yVelocity'].to_numpy()
            speeds = np.sqrt(vx_values**2 + vy_values**2)
            speed_change = float(speeds[-1] - speeds[0]) if len(speeds) > 1 else 0.0
        else:
            speeds = np.array([0.0])
            speed_change = 0.0
        
        # 位置变化
        x_positions = ego_history.get('xCenter', ego_history.get('x', pd.Series([0.0])))
        y_positions = ego_history.get('yCenter', ego_history.get('y', pd.Series([0.0])))
        
        # 计算轨迹曲率（简化版）
        if len(x_positions) >= 3:
            dx = np.diff(x_positions.to_numpy())
            dy = np.diff(y_positions.to_numpy())
            curvature = np.mean(np.abs(np.diff(np.arctan2(dy, dx))))
        else:
            curvature = 0.0
        
        return {
            'current_speed': float(speeds[-1]) if len(speeds) > 0 else 0.0,
            'speed_change': speed_change,
            'max_speed': float(np.max(speeds)) if len(speeds) > 0 else 0.0,
            'trajectory_curvature': float(curvature),
            'is_accelerating': speed_change > 1.0,
            'is_braking': speed_change < -2.0,
            'is_turning': curvature > 0.1
        }
    
    def _analyze_surrounding_vehicles(self, ego_vehicle: pd.Series, 
                                     frame_data: pd.DataFrame) -> Dict:
        """分析周围车辆"""
        ego_x = ego_vehicle.get('xCenter', ego_vehicle.get('x', 0))
        ego_y = ego_vehicle.get('yCenter', ego_vehicle.get('y', 0))
        ego_id = ego_vehicle.get('trackId', ego_vehicle.get('id'))
        
        # 找到周围车辆
        other_vehicles = frame_data[
            frame_data.get('trackId', frame_data.get('id', pd.Series(dtype=float))) != ego_id
        ]
        
        surrounding = {
            'vehicle_count': len(other_vehicles),
            'closest_distance': float('inf'),
            'closest_vehicle_id': None,
            'relative_positions': [],
            'potential_conflicts': 0
        }
        
        for _, other_vehicle in other_vehicles.iterrows():
            other_x = other_vehicle.get('xCenter', other_vehicle.get('x', 0))
            other_y = other_vehicle.get('yCenter', other_vehicle.get('y', 0))
            
            distance = np.sqrt((ego_x - other_x)**2 + (ego_y - other_y)**2)
            
            if distance < surrounding['closest_distance']:
                surrounding['closest_distance'] = distance
                surrounding['closest_vehicle_id'] = other_vehicle.get('trackId', other_vehicle.get('id'))
            
            # 判断相对位置
            if distance < 50:  # 50米范围内
                relative_pos = self._get_relative_position(ego_x, ego_y, other_x, other_y)
                surrounding['relative_positions'].append({
                    'vehicle_id': other_vehicle.get('trackId', other_vehicle.get('id')),
                    'distance': distance,
                    'position': relative_pos
                })
            
            # 检测潜在冲突
            if distance < 20:  # 危险距离
                surrounding['potential_conflicts'] += 1
        
        return surrounding
    
    def _get_relative_position(self, ego_x: float, ego_y: float, 
                              other_x: float, other_y: float) -> str:
        """获取相对位置描述"""
        dx = other_x - ego_x
        dy = other_y - ego_y
        
        if abs(dx) > abs(dy):
            return 'front' if dx > 0 else 'rear'
        else:
            return 'left' if dy > 0 else 'right'
    
    def _classify_scenario_type(self, motion_features: Dict, 
                               surrounding_analysis: Dict) -> str:
        """分类场景类型"""
        # 基于运动特征和周围环境判断场景类型
        if motion_features.get('is_turning', False):
            return 'turning'
        elif motion_features.get('is_braking', False) and surrounding_analysis.get('closest_distance', float('inf')) < 30:
            return 'emergency_response'
        elif motion_features.get('current_speed', 0) > 20 and surrounding_analysis.get('vehicle_count', 0) > 0:
            return 'overtaking'
        elif surrounding_analysis.get('vehicle_count', 0) > 2:
            return 'car_following'
        else:
            return 'normal_driving'
    
    def _assess_scenario_risk(self, motion_features: Dict, 
                             surrounding_analysis: Dict) -> str:
        """评估场景风险等级"""
        risk_score = 0
        
        # 基于距离的风险
        closest_distance = surrounding_analysis.get('closest_distance', float('inf'))
        if closest_distance < 10:
            risk_score += 3
        elif closest_distance < 20:
            risk_score += 2
        elif closest_distance < 50:
            risk_score += 1
        
        # 基于速度的风险
        if motion_features.get('current_speed', 0) > 30:  # 高速
            risk_score += 2
        
        # 基于行为的风险
        if motion_features.get('is_braking', False):
            risk_score += 2
        
        # 基于冲突数量的风险
        conflicts = surrounding_analysis.get('potential_conflicts', 0)
        risk_score += conflicts
        
        # 分类风险等级
        if risk_score >= 5:
            return 'high'
        elif risk_score >= 2:
            return 'medium'
        else:
            return 'low'
    
    def generate_natural_language_description(self, scenario: Dict, 
                                            dataset_type: str = 'highway') -> str:
        """生成自然语言描述"""
        ego_id = scenario['ego_vehicle_id']
        scenario_type = scenario['scenario_type']
        risk_level = scenario['risk_level']
        motion = scenario['motion_features']
        surrounding = scenario['surrounding_analysis']
        
        # 构建基础描述
        if dataset_type in self.scenario_templates and scenario_type in self.scenario_templates[dataset_type]:
            template = self.scenario_templates[dataset_type][scenario_type]
            description = template.format(
                ego_id=ego_id,
                speed=motion.get('current_speed', 0) * 3.6,  # 转换为km/h
                distance=surrounding.get('closest_distance', 0),
                target_id=surrounding.get('closest_vehicle_id', 'unknown')
            )
        else:
            # 通用描述
            description = f"车辆{ego_id}当前以{motion.get('current_speed', 0)*3.6:.1f}km/h的速度行驶"
            
            if surrounding.get('vehicle_count', 0) > 0:
                description += f"，周围有{surrounding['vehicle_count']}辆车"
                if surrounding.get('closest_distance', float('inf')) < 100:
                    description += f"，最近车辆距离{surrounding['closest_distance']:.1f}米"
        
        # 添加风险描述
        if risk_level in self.risk_templates:
            risk_desc = np.random.choice(self.risk_templates[risk_level])
            description += f" {risk_desc}"
        
        return description
    
    def build_corpus_entry(self, scenario: Dict, dataset_type: str = 'highway') -> Dict:
        """构建语料库条目"""
        # 生成自然语言描述
        description = self.generate_natural_language_description(scenario, dataset_type)
        
        # 构建语料库条目
        corpus_entry = {
            'id': f"{dataset_type}_{scenario['timestamp']}_{scenario['ego_vehicle_id']}",
            'dataset_type': dataset_type,
            'scenario_type': scenario['scenario_type'],
            'risk_level': scenario['risk_level'],
            'timestamp': scenario['timestamp'],
            'description': description,
            'structured_data': {
                'ego_vehicle': {
                    'id': scenario['ego_vehicle_id'],
                    'position': scenario['spatial_context']['position'],
                    'velocity': scenario['spatial_context']['velocity'],
                    'speed': scenario['motion_features'].get('current_speed', 0),
                    'behavior': scenario['scenario_type']
                },
                'environment': {
                    'vehicle_count': scenario['surrounding_analysis'].get('vehicle_count', 0),
                    'closest_distance': scenario['surrounding_analysis'].get('closest_distance', float('inf')),
                    'potential_conflicts': scenario['surrounding_analysis'].get('potential_conflicts', 0)
                },
                'risk_assessment': {
                    'level': scenario['risk_level'],
                    'factors': self._extract_risk_factors(scenario)
                }
            },
            'metadata': {
                'created_at': datetime.now().isoformat(),
                'source': 'trajectory_analysis',
                'quality': 'high'
            }
        }
        
        return corpus_entry
    
    def _extract_risk_factors(self, scenario: Dict) -> List[str]:
        """提取风险因素"""
        factors = []
        
        motion = scenario['motion_features']
        surrounding = scenario['surrounding_analysis']
        
        if motion.get('is_braking', False):
            factors.append('emergency_braking')
        
        if motion.get('current_speed', 0) > 25:
            factors.append('high_speed')
        
        if surrounding.get('closest_distance', float('inf')) < 15:
            factors.append('close_proximity')
        
        if surrounding.get('potential_conflicts', 0) > 0:
            factors.append('vehicle_conflicts')
        
        if motion.get('trajectory_curvature', 0) > 0.2:
            factors.append('complex_trajectory')
        
        return factors
    
    def save_corpus(self, corpus_entries: List[Dict], filename: Optional[str] = None):
        """保存语料库到文件"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"drivemind_corpus_{timestamp}.json"
        
        output_file = self.output_path / filename
        
        # 更新统计信息
        self._update_corpus_stats(corpus_entries)
        
        # 保存数据
        corpus_data = {
            'metadata': {
                'created_at': datetime.now().isoformat(),
                'total_entries': len(corpus_entries),
                'statistics': self.corpus_stats
            },
            'entries': corpus_entries
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(corpus_data, f, ensure_ascii=False, indent=2)
        
        print(f"✅ 语料库已保存: {output_file}")
        print(f"   总条目数: {len(corpus_entries)}")
        
        return output_file
    
    def _update_corpus_stats(self, corpus_entries: List[Dict]):
        """更新语料库统计信息"""
        self.corpus_stats['total_scenarios'] = len(corpus_entries)
        
        # 统计场景类型
        scenario_counts = {}
        risk_counts = {}
        behavior_counts = {}
        
        for entry in corpus_entries:
            # 场景类型统计
            scenario_type = entry.get('scenario_type', 'unknown')
            scenario_counts[scenario_type] = scenario_counts.get(scenario_type, 0) + 1
            
            # 风险等级统计
            risk_level = entry.get('risk_level', 'unknown')
            risk_counts[risk_level] = risk_counts.get(risk_level, 0) + 1
            
            # 行为类型统计
            behavior_type = entry.get('scenario_type', 'unknown')
            behavior_counts[behavior_type] = behavior_counts.get(behavior_type, 0) + 1
        
        self.corpus_stats['scenario_types'] = scenario_counts
        self.corpus_stats['risk_levels'] = risk_counts
        self.corpus_stats['behavior_types'] = behavior_counts


def main():
    """测试函数"""
    print("🧪 测试语料库构建器...")
    
    # 创建测试数据
    test_tracks = pd.DataFrame({
        'frame': list(range(1, 101)) * 3,  # 100帧，3辆车
        'trackId': [1] * 100 + [2] * 100 + [3] * 100,
        'xCenter': list(range(0, 100)) + list(range(5, 105)) + list(range(10, 110)),
        'yCenter': [5] * 100 + [5] * 100 + [5] * 100,
        'xVelocity': [10] * 100 + [8] * 100 + [12] * 100,
        'yVelocity': [0] * 100 + [0] * 100 + [0] * 100,
        'heading': [0] * 300,
        'width': [2.0] * 300,
        'length': [4.5] * 300
    })
    
    # 初始化语料库构建器
    builder = CorpusBuilder()
    
    # 提取场景特征
    scenarios = builder.extract_scenario_features(test_tracks, frame_window=(1, 50))
    
    # 构建语料库条目
    corpus_entries = []
    for scenario in scenarios[:10]:  # 限制条目数量
        entry = builder.build_corpus_entry(scenario, 'highway')
        corpus_entries.append(entry)
    
    # 保存语料库
    if corpus_entries:
        output_file = builder.save_corpus(corpus_entries, 'test_corpus.json')
        print(f"\n📚 测试语料库已生成: {output_file}")
        
        # 显示示例条目
        if corpus_entries:
            print("\n📝 示例语料库条目:")
            example = corpus_entries[0]
            print(f"ID: {example['id']}")
            print(f"描述: {example['description']}")
            print(f"风险等级: {example['risk_level']}")


if __name__ == "__main__":
    main()
