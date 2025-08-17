"""
增强的事件级风险分析器 - 连帧事件合并与分段标签逻辑
Enhanced Event-Level Risk Analyzer with Frame Merging and Segmentation
"""

import numpy as np
import pandas as pd
import logging
from typing import Dict, Any, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum
import json
from pathlib import Path

class RiskLevel(Enum):
    """风险等级"""
    LOW = "low"
    MODERATE = "moderate"  
    HIGH = "high"
    CRITICAL = "critical"

class EventType(Enum):
    """事件类型"""
    CLOSE_FOLLOWING = "close_following"      # 近距离跟车
    EMERGENCY_BRAKING = "emergency_braking"  # 紧急制动
    LANE_CHANGE = "lane_change"              # 变道
    TRAJECTORY_CROSSING = "trajectory_crossing" # 轨迹交叉
    HIGH_SPEED_APPROACH = "high_speed_approach" # 高速接近
    SUDDEN_DECELERATION = "sudden_deceleration" # 突然减速

@dataclass
class RiskEvent:
    """风险事件数据结构"""
    event_id: str
    event_type: EventType
    risk_level: RiskLevel
    start_frame: int
    end_frame: int
    duration_frames: int
    duration_seconds: float
    vehicles_involved: List[int]
    max_nc_field: float
    min_ttc: float
    max_deceleration: float
    has_trajectory_crossing: bool
    confidence: float
    ground_truth_action: Optional[str] = None
    recommended_action: str = "maintain"
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "event_id": self.event_id,
            "event_type": self.event_type.value,
            "risk_level": self.risk_level.value,
            "start_frame": self.start_frame,
            "end_frame": self.end_frame,
            "duration_frames": self.duration_frames,
            "duration_seconds": self.duration_seconds,
            "vehicles_involved": self.vehicles_involved,
            "max_nc_field": self.max_nc_field,
            "min_ttc": self.min_ttc,
            "max_deceleration": self.max_deceleration,
            "has_trajectory_crossing": self.has_trajectory_crossing,
            "confidence": self.confidence,
            "ground_truth_action": self.ground_truth_action,
            "recommended_action": self.recommended_action
        }

class EventLevelRiskAnalyzer:
    """事件级风险分析器"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or self._get_default_config()
        self.logger = logging.getLogger(__name__)
        
        # 风险阈值配置
        self.risk_thresholds = self.config.get("risk_thresholds", {
            "nc_field": {
                "low": 0.001,
                "moderate": 0.005,
                "high": 0.008,
                "critical": 0.01
            },
            "ttc": {
                "critical": 1.5,
                "high": 2.5,
                "moderate": 4.0
            },
            "deceleration": {
                "emergency": -5.0,
                "strong": -3.0,
                "moderate": -2.0
            }
        })
        
        # 事件持续时间要求 (基于25Hz采样)
        self.duration_requirements = self.config.get("duration_requirements", {
            "critical": {"min_frames": 8, "max_frames": 15},  # 0.32-0.6秒
            "high": {"min_frames": 5, "max_frames": 20},      # 0.2-0.8秒
            "moderate": {"min_frames": 3, "max_frames": 25},  # 0.12-1.0秒
            "low": {"min_frames": 1, "max_frames": 50}        # 0.04-2.0秒
        })
        
        # 采样频率配置
        self.sampling_rate = self.config.get("sampling_rate", 25)  # 25Hz
        self.frame_interval = 1.0 / self.sampling_rate  # 0.04秒/帧
        
        print(f"🔍 事件级风险分析器初始化")
        print(f"   采样频率: {self.sampling_rate} Hz")
        print(f"   帧间隔: {self.frame_interval:.3f} 秒")
        print(f"   Critical风险持续时间: {self.duration_requirements['critical']['min_frames']}-{self.duration_requirements['critical']['max_frames']} 帧")
    
    def _get_default_config(self) -> Dict[str, Any]:
        """获取默认配置"""
        return {
            "sampling_rate": 25,
            "risk_thresholds": {
                "nc_field": {"low": 0.001, "moderate": 0.005, "high": 0.008, "critical": 0.01},
                "ttc": {"critical": 1.5, "high": 2.5, "moderate": 4.0},
                "deceleration": {"emergency": -5.0, "strong": -3.0, "moderate": -2.0}
            },
            "duration_requirements": {
                "critical": {"min_frames": 8, "max_frames": 15},
                "high": {"min_frames": 5, "max_frames": 20},
                "moderate": {"min_frames": 3, "max_frames": 25},
                "low": {"min_frames": 1, "max_frames": 50}
            }
        }
    
    def analyze_risk_events(self, tracks_data: pd.DataFrame, 
                          nc_field_data: Optional[np.ndarray] = None) -> List[RiskEvent]:
        """分析风险事件"""
        print(f"🔍 开始事件级风险分析...")
        print(f"   数据帧数: {len(tracks_data['frame'].unique())}")
        print(f"   车辆数: {len(tracks_data['trackId'].unique())}")
        
        # 1. 计算基础风险指标
        risk_indicators = self._calculate_risk_indicators(tracks_data, nc_field_data)
        
        # 2. 识别候选风险帧
        candidate_frames = self._identify_candidate_frames(risk_indicators)
        
        # 3. 连帧事件合并
        merged_events = self._merge_consecutive_frames(candidate_frames, risk_indicators)
        
        # 4. 事件分类和标签
        labeled_events = self._classify_and_label_events(merged_events, tracks_data)
        
        # 5. 生成决策建议
        final_events = self._generate_decision_recommendations(labeled_events, tracks_data)
        
        print(f"✅ 风险事件分析完成，检测到 {len(final_events)} 个事件")
        return final_events
    
    def _calculate_risk_indicators(self, tracks_data: pd.DataFrame, 
                                 nc_field_data: Optional[np.ndarray] = None) -> pd.DataFrame:
        """计算风险指标"""
        print("📊 计算风险指标...")
        
        frames = tracks_data['frame'].unique()
        indicators_list = []
        
        for frame in frames:
            frame_data = tracks_data[tracks_data['frame'] == frame]
            
            if len(frame_data) < 2:
                continue
            
            # 计算车辆间的风险指标
            for _, vehicle1 in frame_data.iterrows():
                for _, vehicle2 in frame_data.iterrows():
                    if vehicle1['trackId'] >= vehicle2['trackId']:
                        continue
                    
                    # 计算距离和相对速度
                    dx = abs(vehicle1['xCenter'] - vehicle2['xCenter'])
                    dy = abs(vehicle1['yCenter'] - vehicle2['yCenter'])
                    distance = np.sqrt(dx**2 + dy**2)
                    
                    dvx = vehicle1['xVelocity'] - vehicle2['xVelocity']
                    dvy = vehicle1['yVelocity'] - vehicle2['yVelocity']
                    relative_speed = np.sqrt(dvx**2 + dvy**2)
                    
                    # 计算TTC
                    ttc = self._calculate_ttc(dx, dy, dvx, dvy)
                    
                    # 获取NC_Field值 (如果提供)
                    nc_field = 0.0
                    if nc_field_data is not None and frame < len(nc_field_data):
                        nc_field = nc_field_data[frame]
                    
                    # 计算加速度 (如果有历史数据)
                    acceleration = self._calculate_acceleration(tracks_data, vehicle1['trackId'], frame)
                    
                    # 检测轨迹交叉
                    trajectory_crossing = self._detect_trajectory_crossing(
                        tracks_data, vehicle1['trackId'], vehicle2['trackId'], frame
                    )
                    
                    indicators_list.append({
                        'frame': frame,
                        'vehicle1_id': vehicle1['trackId'],
                        'vehicle2_id': vehicle2['trackId'],
                        'distance': distance,
                        'relative_speed': relative_speed,
                        'ttc': ttc,
                        'nc_field': nc_field,
                        'vehicle1_acceleration': acceleration,
                        'trajectory_crossing': trajectory_crossing,
                        'dx': dx,
                        'dy': dy,
                        'dvx': dvx,
                        'dvy': dvy
                    })
        
        indicators_df = pd.DataFrame(indicators_list)
        print(f"   计算了 {len(indicators_df)} 个车辆对的风险指标")
        return indicators_df
    
    def _calculate_ttc(self, dx: float, dy: float, dvx: float, dvy: float) -> float:
        """计算时间到碰撞(TTC)"""
        # 只考虑接近的情况
        if dvx * dx + dvy * dy >= 0:  # 分离或平行
            return float('inf')
        
        # 计算最近接近点的时间
        relative_speed_squared = dvx**2 + dvy**2
        if relative_speed_squared < 1e-6:  # 相对静止
            return float('inf')
        
        # 投影计算
        t_closest = -(dx * dvx + dy * dvy) / relative_speed_squared
        
        if t_closest <= 0:  # 已经是最近点
            return float('inf')
        
        # 最近距离
        closest_distance = np.sqrt(
            (dx + dvx * t_closest)**2 + (dy + dvy * t_closest)**2
        )
        
        # 如果最近距离太大，认为不会碰撞
        if closest_distance > 5.0:  # 5米阈值
            return float('inf')
        
        return t_closest
    
    def _calculate_acceleration(self, tracks_data: pd.DataFrame, 
                              vehicle_id: int, current_frame: int) -> float:
        """计算车辆加速度"""
        vehicle_data = tracks_data[tracks_data['trackId'] == vehicle_id].sort_values('frame')
        
        if len(vehicle_data) < 2:
            return 0.0
        
        current_idx = vehicle_data[vehicle_data['frame'] == current_frame].index
        if len(current_idx) == 0:
            return 0.0
        
        current_idx = current_idx[0]
        vehicle_list = vehicle_data.index.tolist()
        
        if current_idx not in vehicle_list:
            return 0.0
        
        idx_position = vehicle_list.index(current_idx)
        
        if idx_position == 0:
            return 0.0
        
        prev_idx = vehicle_list[idx_position - 1]
        current_row = vehicle_data.loc[current_idx]
        prev_row = vehicle_data.loc[prev_idx]
        
        # 计算速度变化
        current_speed = np.sqrt(current_row['xVelocity']**2 + current_row['yVelocity']**2)
        prev_speed = np.sqrt(prev_row['xVelocity']**2 + prev_row['yVelocity']**2)
        
        dt = (current_row['frame'] - prev_row['frame']) * self.frame_interval
        
        if dt <= 0:
            return 0.0
        
        acceleration = (current_speed - prev_speed) / dt
        return acceleration
    
    def _detect_trajectory_crossing(self, tracks_data: pd.DataFrame,
                                  vehicle1_id: int, vehicle2_id: int, 
                                  current_frame: int, look_ahead: int = 5) -> bool:
        """检测轨迹交叉"""
        # 获取两车的历史和预测轨迹
        v1_data = tracks_data[tracks_data['trackId'] == vehicle1_id].sort_values('frame')
        v2_data = tracks_data[tracks_data['trackId'] == vehicle2_id].sort_values('frame')
        
        # 获取当前和未来几帧的位置
        v1_future = v1_data[v1_data['frame'].between(current_frame, current_frame + look_ahead)]
        v2_future = v2_data[v2_data['frame'].between(current_frame, current_frame + look_ahead)]
        
        if len(v1_future) < 2 or len(v2_future) < 2:
            return False
        
        # 简单的轨迹交叉检测：检查是否在未来路径上有接近点
        for _, v1_point in v1_future.iterrows():
            for _, v2_point in v2_future.iterrows():
                if abs(v1_point['frame'] - v2_point['frame']) <= 1:  # 同一时刻附近
                    distance = np.sqrt(
                        (v1_point['xCenter'] - v2_point['xCenter'])**2 + 
                        (v1_point['yCenter'] - v2_point['yCenter'])**2
                    )
                    if distance < 3.0:  # 3米内认为有交叉风险
                        return True
        
        return False
    
    def _identify_candidate_frames(self, risk_indicators: pd.DataFrame) -> pd.DataFrame:
        """识别候选风险帧"""
        print("🎯 识别候选风险帧...")
        
        candidates = []
        
        for frame in risk_indicators['frame'].unique():
            frame_data = risk_indicators[risk_indicators['frame'] == frame]
            
            # 计算该帧的最大风险指标
            max_nc_field = frame_data['nc_field'].max() if 'nc_field' in frame_data else 0.0
            min_ttc = frame_data['ttc'].replace([np.inf, -np.inf], np.nan).min()
            min_ttc = min_ttc if not pd.isna(min_ttc) else float('inf')
            max_decel = frame_data['vehicle1_acceleration'].min()  # 最大减速 (负值)
            has_crossing = frame_data['trajectory_crossing'].any()
            
            # 判断是否为候选帧
            is_candidate = False
            risk_score = 0.0
            
            # NC_Field风险检查
            if max_nc_field >= self.risk_thresholds["nc_field"]["moderate"]:
                is_candidate = True
                risk_score += max_nc_field * 100
            
            # TTC风险检查
            if min_ttc <= self.risk_thresholds["ttc"]["moderate"]:
                is_candidate = True
                risk_score += (4.0 - min_ttc) * 10 if min_ttc != float('inf') else 0
            
            # 紧急制动检查
            if max_decel <= self.risk_thresholds["deceleration"]["strong"]:
                is_candidate = True
                risk_score += abs(max_decel) * 5
            
            # 轨迹交叉检查
            if has_crossing:
                is_candidate = True
                risk_score += 10
            
            if is_candidate:
                candidates.append({
                    'frame': int(frame),
                    'max_nc_field': float(max_nc_field),
                    'min_ttc': float(min_ttc),
                    'max_deceleration': float(max_decel),
                    'has_trajectory_crossing': bool(has_crossing),
                    'risk_score': float(risk_score)
                })
        
        candidates_df = pd.DataFrame(candidates)
        print(f"   识别到 {len(candidates_df)} 个候选风险帧")
        return candidates_df
    
    def _merge_consecutive_frames(self, candidate_frames: pd.DataFrame, 
                                risk_indicators: pd.DataFrame) -> List[Dict[str, Any]]:
        """合并连续帧为事件"""
        print("🔗 合并连续帧为事件...")
        
        if len(candidate_frames) == 0:
            return []
        
        candidate_frames = candidate_frames.sort_values('frame')
        events = []
        current_event = None
        
        for _, frame_row in candidate_frames.iterrows():
            frame = int(frame_row['frame'])
            
            if current_event is None:
                # 开始新事件
                current_event = {
                    'start_frame': frame,
                    'end_frame': frame,
                    'frames': [frame],
                    'max_nc_field': float(frame_row['max_nc_field']),
                    'min_ttc': float(frame_row['min_ttc']),
                    'max_deceleration': float(frame_row['max_deceleration']),
                    'has_trajectory_crossing': bool(frame_row['has_trajectory_crossing']),
                    'total_risk_score': float(frame_row['risk_score'])
                }
            else:
                # 检查是否与当前事件连续
                if frame - current_event['end_frame'] <= 2:  # 允许1帧间隔
                    # 扩展当前事件
                    current_event['end_frame'] = frame
                    current_event['frames'].append(frame)
                    current_event['max_nc_field'] = max(current_event['max_nc_field'], float(frame_row['max_nc_field']))
                    current_event['min_ttc'] = min(current_event['min_ttc'], float(frame_row['min_ttc']))
                    current_event['max_deceleration'] = min(current_event['max_deceleration'], float(frame_row['max_deceleration']))
                    current_event['has_trajectory_crossing'] = current_event['has_trajectory_crossing'] or bool(frame_row['has_trajectory_crossing'])
                    current_event['total_risk_score'] += float(frame_row['risk_score'])
                else:
                    # 完成当前事件，开始新事件
                    events.append(current_event)
                    current_event = {
                        'start_frame': frame,
                        'end_frame': frame,
                        'frames': [frame],
                        'max_nc_field': float(frame_row['max_nc_field']),
                        'min_ttc': float(frame_row['min_ttc']),
                        'max_deceleration': float(frame_row['max_deceleration']),
                        'has_trajectory_crossing': bool(frame_row['has_trajectory_crossing']),
                        'total_risk_score': float(frame_row['risk_score'])
                    }
        
        # 添加最后一个事件
        if current_event is not None:
            events.append(current_event)
        
        # 过滤掉太短的事件
        filtered_events = []
        for event in events:
            duration_frames = event['end_frame'] - event['start_frame'] + 1
            if duration_frames >= 1:  # 至少1帧
                event['duration_frames'] = duration_frames
                event['duration_seconds'] = duration_frames * self.frame_interval
                
                # 获取涉及的车辆
                event_risk_data = risk_indicators[
                    risk_indicators['frame'].isin(event['frames'])
                ]
                vehicles_involved = list(set(
                    list(event_risk_data['vehicle1_id'].unique()) + 
                    list(event_risk_data['vehicle2_id'].unique())
                ))
                event['vehicles_involved'] = vehicles_involved
                
                filtered_events.append(event)
        
        print(f"   合并得到 {len(filtered_events)} 个连续事件")
        return filtered_events
    
    def _classify_and_label_events(self, events: List[Dict[str, Any]], 
                                 tracks_data: pd.DataFrame) -> List[RiskEvent]:
        """分类和标注事件"""
        print("🏷️  对事件进行分类和标注...")
        
        labeled_events = []
        
        for i, event in enumerate(events):
            event_id = f"event_{i+1:03d}"
            
            # 确定风险等级
            risk_level = self._determine_risk_level(event)
            
            # 确定事件类型
            event_type = self._determine_event_type(event, tracks_data)
            
            # 计算置信度
            confidence = self._calculate_confidence(event, risk_level)
            
            # 创建RiskEvent对象
            risk_event = RiskEvent(
                event_id=event_id,
                event_type=event_type,
                risk_level=risk_level,
                start_frame=event['start_frame'],
                end_frame=event['end_frame'],
                duration_frames=event['duration_frames'],
                duration_seconds=event['duration_seconds'],
                vehicles_involved=event['vehicles_involved'],
                max_nc_field=event['max_nc_field'],
                min_ttc=event['min_ttc'],
                max_deceleration=event['max_deceleration'],
                has_trajectory_crossing=event['has_trajectory_crossing'],
                confidence=confidence
            )
            
            labeled_events.append(risk_event)
        
        print(f"   完成 {len(labeled_events)} 个事件的分类标注")
        return labeled_events
    
    def _determine_risk_level(self, event: Dict[str, Any]) -> RiskLevel:
        """确定风险等级"""
        duration_frames = event['duration_frames']
        max_nc_field = event['max_nc_field']
        min_ttc = event['min_ttc']
        max_decel = event['max_deceleration']
        
        # Critical风险判定
        if (max_nc_field >= self.risk_thresholds["nc_field"]["critical"] and 
            duration_frames >= self.duration_requirements["critical"]["min_frames"]):
            return RiskLevel.CRITICAL
        
        if (min_ttc <= self.risk_thresholds["ttc"]["critical"] and
            duration_frames >= self.duration_requirements["critical"]["min_frames"]):
            return RiskLevel.CRITICAL
        
        if (max_decel <= self.risk_thresholds["deceleration"]["emergency"] and
            duration_frames >= self.duration_requirements["critical"]["min_frames"]):
            return RiskLevel.CRITICAL
        
        # High风险判定
        if (max_nc_field >= self.risk_thresholds["nc_field"]["high"] and
            duration_frames >= self.duration_requirements["high"]["min_frames"]):
            return RiskLevel.HIGH
        
        if (min_ttc <= self.risk_thresholds["ttc"]["high"] and
            duration_frames >= self.duration_requirements["high"]["min_frames"]):
            return RiskLevel.HIGH
        
        # Moderate风险判定
        if (max_nc_field >= self.risk_thresholds["nc_field"]["moderate"] and
            duration_frames >= self.duration_requirements["moderate"]["min_frames"]):
            return RiskLevel.MODERATE
        
        if min_ttc <= self.risk_thresholds["ttc"]["moderate"]:
            return RiskLevel.MODERATE
        
        # 默认为Low风险
        return RiskLevel.LOW
    
    def _determine_event_type(self, event: Dict[str, Any], 
                            tracks_data: pd.DataFrame) -> EventType:
        """确定事件类型"""
        max_decel = event['max_deceleration']
        has_crossing = event['has_trajectory_crossing']
        min_ttc = event['min_ttc']
        
        # 紧急制动
        if max_decel <= self.risk_thresholds["deceleration"]["emergency"]:
            return EventType.EMERGENCY_BRAKING
        
        # 轨迹交叉
        if has_crossing:
            return EventType.TRAJECTORY_CROSSING
        
        # 近距离跟车
        if min_ttc <= self.risk_thresholds["ttc"]["high"]:
            return EventType.CLOSE_FOLLOWING
        
        # 强制动
        if max_decel <= self.risk_thresholds["deceleration"]["strong"]:
            return EventType.SUDDEN_DECELERATION
        
        # 高速接近
        if min_ttc <= self.risk_thresholds["ttc"]["moderate"]:
            return EventType.HIGH_SPEED_APPROACH
        
        # 默认为近距离跟车
        return EventType.CLOSE_FOLLOWING
    
    def _calculate_confidence(self, event: Dict[str, Any], risk_level: RiskLevel) -> float:
        """计算置信度"""
        confidence = 0.5  # 基础置信度
        
        # 基于持续时间的置信度
        duration_frames = event['duration_frames']
        if risk_level == RiskLevel.CRITICAL:
            req = self.duration_requirements["critical"]
            if duration_frames >= req["min_frames"]:
                confidence += 0.3
        elif risk_level == RiskLevel.HIGH:
            req = self.duration_requirements["high"]
            if duration_frames >= req["min_frames"]:
                confidence += 0.2
        
        # 基于多指标验证的置信度
        indicators_count = 0
        if event['max_nc_field'] > self.risk_thresholds["nc_field"]["moderate"]:
            indicators_count += 1
        if event['min_ttc'] < self.risk_thresholds["ttc"]["moderate"]:
            indicators_count += 1
        if event['max_deceleration'] < self.risk_thresholds["deceleration"]["moderate"]:
            indicators_count += 1
        if event['has_trajectory_crossing']:
            indicators_count += 1
        
        confidence += indicators_count * 0.1
        
        return min(confidence, 1.0)
    
    def _generate_decision_recommendations(self, events: List[RiskEvent], 
                                         tracks_data: pd.DataFrame) -> List[RiskEvent]:
        """生成决策建议"""
        print("🎯 生成决策建议...")
        
        for event in events:
            # 基于风险等级和事件类型确定建议
            if event.risk_level == RiskLevel.CRITICAL:
                if event.event_type == EventType.EMERGENCY_BRAKING:
                    event.recommended_action = "emergency_brake"
                elif event.event_type == EventType.TRAJECTORY_CROSSING:
                    event.recommended_action = "emergency_steer"
                else:
                    event.recommended_action = "emergency_brake"
            
            elif event.risk_level == RiskLevel.HIGH:
                if event.event_type == EventType.CLOSE_FOLLOWING:
                    event.recommended_action = "brake"
                elif event.event_type == EventType.TRAJECTORY_CROSSING:
                    event.recommended_action = "brake_and_steer"
                else:
                    event.recommended_action = "brake"
            
            elif event.risk_level == RiskLevel.MODERATE:
                if event.min_ttc < 3.0:
                    event.recommended_action = "decelerate"
                else:
                    event.recommended_action = "monitor"
            
            else:  # LOW risk
                event.recommended_action = "maintain"
        
        print(f"   完成 {len(events)} 个事件的决策建议")
        return events
    
    def extract_ground_truth_actions(self, tracks_data: pd.DataFrame, 
                                   events: List[RiskEvent]) -> List[RiskEvent]:
        """提取真值驾驶行为"""
        print("📊 提取真值驾驶行为...")
        
        for event in events:
            # 分析事件期间的实际驾驶行为
            event_frames = range(event.start_frame, event.end_frame + 1)
            
            for vehicle_id in event.vehicles_involved:
                vehicle_data = tracks_data[
                    (tracks_data['trackId'] == vehicle_id) & 
                    (tracks_data['frame'].isin(event_frames))
                ].sort_values('frame')
                
                if len(vehicle_data) < 2:
                    continue
                
                # 计算实际行为
                accelerations = []
                lateral_changes = []
                
                for i in range(1, len(vehicle_data)):
                    prev_row = vehicle_data.iloc[i-1]
                    curr_row = vehicle_data.iloc[i]
                    
                    # 纵向加速度
                    dt = (curr_row['frame'] - prev_row['frame']) * self.frame_interval
                    if dt > 0:
                        prev_speed = np.sqrt(prev_row['xVelocity']**2 + prev_row['yVelocity']**2)
                        curr_speed = np.sqrt(curr_row['xVelocity']**2 + curr_row['yVelocity']**2)
                        acceleration = (curr_speed - prev_speed) / dt
                        accelerations.append(acceleration)
                        
                        # 横向变化 (简单的变道检测)
                        lateral_change = abs(curr_row['yCenter'] - prev_row['yCenter'])
                        lateral_changes.append(lateral_change)
                
                # 确定实际行为
                if accelerations:
                    avg_acceleration = np.mean(accelerations)
                    max_lateral_change = max(lateral_changes) if lateral_changes else 0
                    
                    if avg_acceleration < -3.0:
                        event.ground_truth_action = "brake"
                    elif max_lateral_change > 1.0:  # 1米以上横向移动
                        event.ground_truth_action = "lane_change"
                    elif avg_acceleration > 1.0:
                        event.ground_truth_action = "accelerate"
                    else:
                        event.ground_truth_action = "maintain"
                    
                    break  # 只分析第一个相关车辆
        
        print(f"   完成 {len(events)} 个事件的真值行为提取")
        return events
    
    def validate_with_ground_truth(self, events: List[RiskEvent]) -> Dict[str, Any]:
        """与真值行为对比验证"""
        print("✅ 与真值行为对比验证...")
        
        validation_results = {
            "total_events": len(events),
            "events_with_ground_truth": 0,
            "recommendation_matches": 0,
            "mismatches": [],
            "accuracy": 0.0
        }
        
        for event in events:
            if event.ground_truth_action:
                validation_results["events_with_ground_truth"] += 1
                
                # 简化的匹配逻辑
                match = False
                if event.recommended_action == "emergency_brake" and event.ground_truth_action == "brake":
                    match = True
                elif event.recommended_action == "brake" and event.ground_truth_action == "brake":
                    match = True
                elif event.recommended_action == "maintain" and event.ground_truth_action == "maintain":
                    match = True
                elif event.recommended_action == "decelerate" and event.ground_truth_action in ["brake", "maintain"]:
                    match = True
                
                if match:
                    validation_results["recommendation_matches"] += 1
                else:
                    validation_results["mismatches"].append({
                        "event_id": event.event_id,
                        "recommended": event.recommended_action,
                        "ground_truth": event.ground_truth_action,
                        "risk_level": event.risk_level.value
                    })
        
        if validation_results["events_with_ground_truth"] > 0:
            validation_results["accuracy"] = (
                validation_results["recommendation_matches"] / 
                validation_results["events_with_ground_truth"] * 100
            )
        
        print(f"   验证完成，准确率: {validation_results['accuracy']:.1f}%")
        return validation_results
    
    def save_analysis_results(self, events: List[RiskEvent], 
                            validation_results: Dict[str, Any],
                            output_path: str = "risk_event_analysis.json") -> str:
        """保存分析结果"""
        results = {
            "analysis_summary": {
                "total_events": len(events),
                "risk_level_distribution": {
                    "critical": len([e for e in events if e.risk_level == RiskLevel.CRITICAL]),
                    "high": len([e for e in events if e.risk_level == RiskLevel.HIGH]),
                    "moderate": len([e for e in events if e.risk_level == RiskLevel.MODERATE]),
                    "low": len([e for e in events if e.risk_level == RiskLevel.LOW])
                },
                "event_type_distribution": {},
                "average_confidence": np.mean([e.confidence for e in events]) if events else 0.0
            },
            "events": [event.to_dict() for event in events],
            "validation_results": validation_results,
            "config": self.config
        }
        
        # 统计事件类型分布
        for event_type in EventType:
            count = len([e for e in events if e.event_type == event_type])
            results["analysis_summary"]["event_type_distribution"][event_type.value] = count
        
        # 保存到文件
        output_file = Path(output_path)
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2, default=str)
        
        print(f"📄 分析结果已保存到: {output_file}")
        return str(output_file)

# 工厂函数
def create_risk_analyzer(config: Optional[Dict[str, Any]] = None) -> EventLevelRiskAnalyzer:
    """创建风险分析器实例"""
    return EventLevelRiskAnalyzer(config)

def quick_risk_analysis(tracks_data: pd.DataFrame, 
                       nc_field_data: Optional[np.ndarray] = None,
                       config: Optional[Dict[str, Any]] = None) -> Tuple[List[RiskEvent], Dict[str, Any]]:
    """快速风险分析"""
    analyzer = create_risk_analyzer(config)
    
    # 分析风险事件
    events = analyzer.analyze_risk_events(tracks_data, nc_field_data)
    
    # 提取真值行为
    events = analyzer.extract_ground_truth_actions(tracks_data, events)
    
    # 验证结果
    validation = analyzer.validate_with_ground_truth(events)
    
    return events, validation
