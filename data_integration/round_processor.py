"""
rounD 数据集处理器 - DriveMind项目
rounD Dataset Processor for Roundabout Scenarios

专门处理rounD数据集（环形交叉路口场景）的模块
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import matplotlib.pyplot as plt
from matplotlib.patches import Circle

class RounDProcessor:
    """
    rounD数据集处理器
    
    功能：
    1. 解析rounD数据集格式
    2. 提取环形交叉路口场景特征
    3. 分析环岛进出口流量
    4. 识别环岛内危险行为
    """
    
    def __init__(self, data_path: str = "/home/coder-gw/autodrive/round-dataset/data"):
        """初始化rounD处理器"""
        self.data_path = Path(data_path)
        self.roundabout_geometry = {}
        self.entry_exit_points = {}
        
        # rounD特有的字段映射
        self.field_mapping = {
            'frame': 'frame',
            'track_id': 'trackId', 
            'x_center': 'xCenter',
            'y_center': 'yCenter',
            'x_velocity': 'xVelocity',
            'y_velocity': 'yVelocity',
            'x_acceleration': 'xAcceleration',
            'y_acceleration': 'yAcceleration',
            'heading': 'heading',
            'width': 'width',
            'length': 'length',
            'class': 'class'
        }
        
        # 环岛场景分类
        self.scenario_types = {
            'entering_roundabout': '进入环岛',
            'circulating': '环岛内行驶',
            'exiting_roundabout': '离开环岛',
            'yielding': '让行',
            'cutting_through': '穿越',
            'conflict_zone': '冲突区域'
        }
    
    def load_roundabout_data(self, recording_id: int) -> Dict:
        """
        加载特定环岛的数据
        
        Args:
            recording_id: 记录ID
            
        Returns:
            包含轨迹数据、元数据和环岛几何信息的字典
        """
        try:
            # 加载轨迹数据
            tracks_file = self.data_path / f"{recording_id:02d}_tracks.csv"
            tracks_meta_file = self.data_path / f"{recording_id:02d}_tracksMeta.csv"
            recording_meta_file = self.data_path / f"{recording_id:02d}_recordingMeta.csv"
            
            if not tracks_file.exists():
                raise FileNotFoundError(f"轨迹文件不存在: {tracks_file}")
            
            print(f"🔄 加载环岛 {recording_id:02d} 数据...")
            
            # 读取数据
            tracks_df = pd.read_csv(tracks_file)
            tracks_meta_df = pd.read_csv(tracks_meta_file) if tracks_meta_file.exists() else pd.DataFrame()
            recording_meta_df = pd.read_csv(recording_meta_file) if recording_meta_file.exists() else pd.DataFrame()
            
            # 数据预处理
            tracks_df = self._preprocess_tracks(tracks_df)
            
            # 分析环岛几何结构
            roundabout_geometry = self._analyze_roundabout_geometry(tracks_df)
            
            # 识别进出口点
            entry_exit_analysis = self._analyze_entry_exit_points(tracks_df, roundabout_geometry)
            
            # 分析交通流
            traffic_flow = self._analyze_traffic_flow(tracks_df)
            
            # 检测环岛特有的危险场景
            risk_scenarios = self._detect_roundabout_risks(tracks_df, roundabout_geometry)
            
            result = {
                'recording_id': recording_id,
                'tracks': tracks_df,
                'tracks_meta': tracks_meta_df,
                'recording_meta': recording_meta_df,
                'roundabout_geometry': roundabout_geometry,
                'entry_exit_analysis': entry_exit_analysis,
                'traffic_flow': traffic_flow,
                'risk_scenarios': risk_scenarios,
                'statistics': self._calculate_roundabout_statistics(tracks_df)
            }
            
            print(f"  ✅ 环岛 {recording_id:02d} 数据加载完成")
            print(f"     🚗 车辆数: {tracks_df['trackId'].nunique()}")
            print(f"     ⏱️  时间范围: {tracks_df['frame'].min()}-{tracks_df['frame'].max()}")
            print(f"     🔄 环岛半径: {roundabout_geometry.get('radius', 'N/A'):.1f}m")
            print(f"     ⚠️  风险场景数: {len(risk_scenarios)}")
            
            return result
            
        except Exception as e:
            print(f"❌ 加载环岛 {recording_id} 数据失败: {e}")
            raise
    
    def _preprocess_tracks(self, tracks_df: pd.DataFrame) -> pd.DataFrame:
        """预处理轨迹数据"""
        # 计算速度大小
        if 'xVelocity' in tracks_df.columns and 'yVelocity' in tracks_df.columns:
            tracks_df['speed'] = np.sqrt(tracks_df['xVelocity']**2 + tracks_df['yVelocity']**2)
        
        # 计算加速度大小
        if 'xAcceleration' in tracks_df.columns and 'yAcceleration' in tracks_df.columns:
            tracks_df['acceleration'] = np.sqrt(tracks_df['xAcceleration']**2 + tracks_df['yAcceleration']**2)
        
        # 计算到中心的距离（用于判断是否在环岛内）
        center_x = tracks_df['xCenter'].median()
        center_y = tracks_df['yCenter'].median()
        tracks_df['distance_to_center'] = np.sqrt(
            (tracks_df['xCenter'] - center_x)**2 + (tracks_df['yCenter'] - center_y)**2
        )
        
        # 按轨迹ID和帧排序
        tracks_df = tracks_df.sort_values(['trackId', 'frame'])
        
        return tracks_df
    
    def _analyze_roundabout_geometry(self, tracks_df: pd.DataFrame) -> Dict:
        """分析环岛几何结构"""
        # 估算环岛中心和半径
        center_x = float(tracks_df['xCenter'].median())
        center_y = float(tracks_df['yCenter'].median())
        
        # 通过轨迹分布估算半径
        distances = np.sqrt((tracks_df['xCenter'] - center_x)**2 + (tracks_df['yCenter'] - center_y)**2)
        
        # 使用核密度估计找到主要行驶半径
        hist, bin_edges = np.histogram(distances, bins=50)
        peak_idx = np.argmax(hist)
        estimated_radius = (bin_edges[peak_idx] + bin_edges[peak_idx + 1]) / 2
        
        geometry = {
            'center': {'x': center_x, 'y': center_y},
            'radius': float(estimated_radius),
            'inner_radius': float(estimated_radius * 0.7),  # 内圈半径估计
            'outer_radius': float(estimated_radius * 1.3),  # 外圈半径估计
            'bounds': {
                'x_min': float(tracks_df['xCenter'].min()),
                'x_max': float(tracks_df['xCenter'].max()),
                'y_min': float(tracks_df['yCenter'].min()),
                'y_max': float(tracks_df['yCenter'].max())
            }
        }
        
        return geometry
    
    def _analyze_entry_exit_points(self, tracks_df: pd.DataFrame, geometry: Dict) -> Dict:
        """分析进出口点"""
        center_x, center_y = geometry['center']['x'], geometry['center']['y']
        radius = geometry['radius']
        
        entry_points = []
        exit_points = []
        
        # 分析每辆车的轨迹，识别进出点
        for vehicle_id in tracks_df['trackId'].unique():
            vehicle_track = tracks_df[tracks_df['trackId'] == vehicle_id].sort_values('frame')
            
            if len(vehicle_track) < 5:  # 轨迹太短，跳过
                continue
            
            # 计算距离中心的距离序列
            distances = np.sqrt(
                (vehicle_track['xCenter'] - center_x)**2 + 
                (vehicle_track['yCenter'] - center_y)**2
            )
            
            # 识别进入点（距离从大到小变化）
            start_distance = distances.iloc[0]
            min_distance = distances.min()
            
            if start_distance > radius and min_distance < radius:
                # 车辆从外部进入环岛
                entry_frame = vehicle_track[distances < radius].iloc[0]
                entry_points.append({
                    'vehicle_id': vehicle_id,
                    'frame': entry_frame['frame'],
                    'x': entry_frame['xCenter'],
                    'y': entry_frame['yCenter'],
                    'angle': np.arctan2(entry_frame['yCenter'] - center_y, 
                                      entry_frame['xCenter'] - center_x)
                })
            
            # 识别退出点（距离从小到大变化）
            end_distance = distances.iloc[-1]
            if min_distance < radius and end_distance > radius:
                # 车辆从环岛内离开
                exit_frame = vehicle_track[distances > radius].iloc[0]
                exit_points.append({
                    'vehicle_id': vehicle_id,
                    'frame': exit_frame['frame'],
                    'x': exit_frame['xCenter'],
                    'y': exit_frame['yCenter'],
                    'angle': np.arctan2(exit_frame['yCenter'] - center_y,
                                      exit_frame['xCenter'] - center_x)
                })
        
        # 聚类分析主要进出口方向
        entry_angles = [p['angle'] for p in entry_points] if entry_points else []
        exit_angles = [p['angle'] for p in exit_points] if exit_points else []
        
        return {
            'entry_points': entry_points,
            'exit_points': exit_points,
            'num_entries': len(entry_points),
            'num_exits': len(exit_points),
            'main_entry_directions': self._cluster_angles(entry_angles),
            'main_exit_directions': self._cluster_angles(exit_angles)
        }
    
    def _cluster_angles(self, angles: List[float], num_clusters: int = 4) -> List[float]:
        """聚类角度方向"""
        if not angles:
            return []
        
        # 简单的角度聚类：将角度分为4个象限
        angles_array = np.array(angles)
        # 转换到0-2π范围
        angles_array = (angles_array + 2*np.pi) % (2*np.pi)
        
        # 分为4个方向（北、东、南、西）
        directions = []
        for i in range(num_clusters):
            sector_start = i * np.pi / 2
            sector_end = (i + 1) * np.pi / 2
            sector_angles = angles_array[(angles_array >= sector_start) & (angles_array < sector_end)]
            if len(sector_angles) > 0:
                directions.append(float(np.mean(sector_angles)))
        
        return directions
    
    def _analyze_traffic_flow(self, tracks_df: pd.DataFrame) -> Dict:
        """分析交通流"""
        # 计算每个时间段的车辆数量
        vehicles_per_frame = tracks_df.groupby('frame')['trackId'].nunique()
        
        # 分析速度分布
        if 'speed' in tracks_df.columns:
            speed_stats = {
                'mean_speed': float(tracks_df['speed'].mean()),
                'max_speed': float(tracks_df['speed'].max()),
                'speed_std': float(tracks_df['speed'].std())
            }
        else:
            speed_stats = {'mean_speed': 0.0, 'max_speed': 0.0, 'speed_std': 0.0}
        
        flow_analysis = {
            'peak_vehicle_count': int(vehicles_per_frame.max()),
            'avg_vehicle_count': float(vehicles_per_frame.mean()),
            'traffic_density': float(vehicles_per_frame.mean() / 100),  # 车辆/100平方米
            'speed_statistics': speed_stats
        }
        
        return flow_analysis
    
    def _detect_roundabout_risks(self, tracks_df: pd.DataFrame, geometry: Dict) -> List[Dict]:
        """检测环岛特有的危险场景"""
        risk_scenarios = []
        center_x, center_y = geometry['center']['x'], geometry['center']['y']
        
        # 1. 检测逆向行驶
        if 'heading' in tracks_df.columns:
            for vehicle_id in tracks_df['trackId'].unique():
                vehicle_track = tracks_df[tracks_df['trackId'] == vehicle_id]
                if len(vehicle_track) < 10:
                    continue
                
                # 计算相对于环岛中心的角度变化
                angles = []
                for _, row in vehicle_track.iterrows():
                    angle = np.arctan2(row['yCenter'] - center_y, row['xCenter'] - center_x)
                    angles.append(angle)
                
                # 检查角度变化方向
                if len(angles) > 5:
                    angle_diffs = np.diff(angles)
                    # 处理角度跳跃
                    angle_diffs = np.where(angle_diffs > np.pi, angle_diffs - 2*np.pi, angle_diffs)
                    angle_diffs = np.where(angle_diffs < -np.pi, angle_diffs + 2*np.pi, angle_diffs)
                    
                    total_rotation = np.sum(angle_diffs)
                    if total_rotation > 0:  # 逆时针为正，顺时针为负
                        # 如果是右侧通行，应该是顺时针，检测到逆时针就是逆向
                        risk_scenarios.append({
                            'type': 'wrong_way_driving',
                            'vehicle_id': vehicle_id,
                            'severity': abs(total_rotation),
                            'frames': [vehicle_track['frame'].min(), vehicle_track['frame'].max()]
                        })
        
        # 2. 检测未让行
        conflict_zones = self._detect_yielding_violations(tracks_df, geometry)
        risk_scenarios.extend(conflict_zones)
        
        # 3. 检测急刹车和急加速
        if 'acceleration' in tracks_df.columns:
            harsh_events = tracks_df[
                (tracks_df['acceleration'] > 4.0) |  # 急加速
                (tracks_df['acceleration'] < -4.0)   # 急刹车
            ]
            
            for _, event in harsh_events.iterrows():
                risk_scenarios.append({
                    'type': 'harsh_acceleration' if event['acceleration'] > 0 else 'harsh_braking',
                    'frame': event['frame'],
                    'vehicle_id': event['trackId'],
                    'severity': abs(event['acceleration']),
                    'location': (event['xCenter'], event['yCenter'])
                })
        
        return risk_scenarios
    
    def _detect_yielding_violations(self, tracks_df: pd.DataFrame, geometry: Dict) -> List[Dict]:
        """检测让行违规"""
        violations = []
        
        # 简化的让行检测：在进入点附近检测车辆间距过近
        center_x, center_y = geometry['center']['x'], geometry['center']['y']
        radius = geometry['radius']
        
        # 定义进入区域（环岛边缘附近）
        entry_zone_inner = radius * 0.9
        entry_zone_outer = radius * 1.2
        
        for frame in tracks_df['frame'].unique()[::5]:  # 每5帧检查一次
            frame_data = tracks_df[tracks_df['frame'] == frame]
            
            # 筛选在进入区域的车辆
            frame_data['dist_to_center'] = np.sqrt(
                (frame_data['xCenter'] - center_x)**2 + 
                (frame_data['yCenter'] - center_y)**2
            )
            
            entry_vehicles = frame_data[
                (frame_data['dist_to_center'] >= entry_zone_inner) & 
                (frame_data['dist_to_center'] <= entry_zone_outer)
            ]
            
            if len(entry_vehicles) >= 2:
                # 检查车辆间距
                vehicles = entry_vehicles[['trackId', 'xCenter', 'yCenter']].values
                for i in range(len(vehicles)):
                    for j in range(i+1, len(vehicles)):
                        v1, v2 = vehicles[i], vehicles[j]
                        distance = np.sqrt((v1[1] - v2[1])**2 + (v1[2] - v2[2])**2)
                        
                        if distance < 5.0:  # 危险距离阈值
                            violations.append({
                                'type': 'yielding_violation',
                                'frame': frame,
                                'vehicle_ids': [int(v1[0]), int(v2[0])],
                                'severity': 5.0 - distance,
                                'location': ((v1[1] + v2[1])/2, (v1[2] + v2[2])/2)
                            })
        
        return violations
    
    def _calculate_roundabout_statistics(self, tracks_df: pd.DataFrame) -> Dict:
        """计算环岛统计信息"""
        stats = {
            'total_vehicles': tracks_df['trackId'].nunique(),
            'total_frames': tracks_df['frame'].max() - tracks_df['frame'].min() + 1,
            'duration_seconds': (tracks_df['frame'].max() - tracks_df['frame'].min() + 1) / 25.0,
            'vehicle_throughput': tracks_df['trackId'].nunique() / ((tracks_df['frame'].max() - tracks_df['frame'].min() + 1) / 25.0 / 60),  # 车辆/分钟
        }
        
        if 'speed' in tracks_df.columns:
            try:
                speed_values = tracks_df['speed'].to_numpy()
                stats.update({
                    'avg_speed': float(np.mean(speed_values)),
                    'max_speed': float(np.max(speed_values)),
                    'speed_variance': float(np.var(speed_values))
                })
            except (TypeError, ValueError, AttributeError):
                stats.update({
                    'avg_speed': 0.0,
                    'max_speed': 0.0,
                    'speed_variance': 0.0
                })
        
        return stats
    
    def visualize_roundabout(self, tracks_df: pd.DataFrame, geometry: Dict, 
                            save_path: Optional[str] = None):
        """可视化环岛场景"""
        plt.figure(figsize=(12, 12))
        
        # 绘制环岛边界
        center_x, center_y = geometry['center']['x'], geometry['center']['y']
        radius = geometry['radius']
        
        circle = Circle((center_x, center_y), radius, fill=False, color='red', linewidth=2, linestyle='--')
        plt.gca().add_patch(circle)
        
        # 绘制车辆轨迹
        for vehicle_id in tracks_df['trackId'].unique()[:15]:  # 限制显示数量
            vehicle_track = tracks_df[tracks_df['trackId'] == vehicle_id]
            plt.plot(vehicle_track['xCenter'], vehicle_track['yCenter'], 
                    alpha=0.7, linewidth=1, label=f'Vehicle {vehicle_id}')
        
        plt.title('环岛轨迹可视化', fontsize=14)
        plt.xlabel('X坐标 (m)')
        plt.ylabel('Y坐标 (m)')
        plt.grid(True, alpha=0.3)
        plt.axis('equal')
        
        # 标注环岛中心
        plt.plot(center_x, center_y, 'ro', markersize=8, label='环岛中心')
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"图表已保存到: {save_path}")
        
        plt.show()


def main():
    """测试函数"""
    print("🧪 测试rounD数据集处理器...")
    
    processor = RounDProcessor()
    
    # 检查数据文件是否存在
    data_files = list(processor.data_path.glob("*_tracks.csv"))
    if not data_files:
        print("❌ 未找到rounD数据文件")
        return
    
    # 测试加载第一个记录
    first_recording = int(data_files[0].stem.split('_')[0])
    
    try:
        data = processor.load_roundabout_data(first_recording)
        
        # 显示基础信息
        print("\n📊 数据统计信息:")
        for key, value in data['statistics'].items():
            print(f"  {key}: {value}")
        
        # 显示环岛几何信息
        geometry = data['roundabout_geometry']
        print("\n🔄 环岛几何信息:")
        print(f"  中心: ({geometry['center']['x']:.1f}, {geometry['center']['y']:.1f})")
        print(f"  半径: {geometry['radius']:.1f}m")
        
        # 显示进出口分析
        entry_exit = data['entry_exit_analysis']
        print("\n🚦 进出口分析:")
        print(f"  进入车辆数: {entry_exit['num_entries']}")
        print(f"  离开车辆数: {entry_exit['num_exits']}")
        
        # 可视化（如果有GUI环境）
        # processor.visualize_roundabout(data['tracks'], geometry)
        
    except (FileNotFoundError, ValueError, KeyError) as e:
        print(f"❌ 测试失败: {e}")


if __name__ == "__main__":
    main()
