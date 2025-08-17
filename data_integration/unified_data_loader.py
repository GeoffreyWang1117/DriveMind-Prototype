"""
统一数据加载器 - DriveMind项目
Unified Data Loader for Multi-dataset Integration

支持highD, inD, rounD数据集的统一加载和处理
"""

import os
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Union
import warnings
warnings.filterwarnings('ignore')

class UnifiedDataLoader:
    """
    统一数据加载器类
    
    功能：
    1. 自动检测和加载多个数据集
    2. 统一数据格式和坐标系
    3. 提供场景筛选和分类功能
    4. 支持批量数据处理
    """
    
    def __init__(self, base_path: str = "/home/coder-gw/autodrive"):
        """
        初始化数据加载器
        
        Args:
            base_path: 数据集根目录路径
        """
        self.base_path = Path(base_path)
        self.datasets = {}
        self.available_datasets = []
        
        # 数据集路径配置
        self.dataset_paths = {
            'highd': self.base_path / "highD-dataset" / "data",
            'ind': self.base_path / "inD-dataset" / "data", 
            'round': self.base_path / "round-dataset" / "data"
        }
        
        # 统一字段映射
        self.field_mapping = {
            'highd': {
                'frame': 'frame',
                'id': 'id', 
                'x': 'x',
                'y': 'y',
                'velocity_x': 'xVelocity',
                'velocity_y': 'yVelocity',
                'acceleration_x': 'xAcceleration',
                'acceleration_y': 'yAcceleration',
                'width': 'width',
                'height': 'height'
            },
            'ind': {
                'frame': 'frame',
                'id': 'trackId',
                'x': 'xCenter', 
                'y': 'yCenter',
                'velocity_x': 'xVelocity',
                'velocity_y': 'yVelocity',
                'acceleration_x': 'xAcceleration', 
                'acceleration_y': 'yAcceleration',
                'width': 'width',
                'height': 'length'
            },
            'round': {
                'frame': 'frame',
                'id': 'trackId',
                'x': 'xCenter',
                'y': 'yCenter', 
                'velocity_x': 'xVelocity',
                'velocity_y': 'yVelocity',
                'acceleration_x': 'xAcceleration',
                'acceleration_y': 'yAcceleration',
                'width': 'width',
                'height': 'length'
            }
        }
        
        self._check_available_datasets()
    
    def _check_available_datasets(self):
        """检查可用的数据集"""
        print("🔍 检查可用数据集...")
        
        for name, path in self.dataset_paths.items():
            if path.exists():
                # 检查是否有数据文件
                data_files = list(path.glob("*_tracks.csv"))
                if data_files:
                    self.available_datasets.append(name)
                    print(f"  ✅ {name.upper()}: {len(data_files)} 个记录文件")
                else:
                    print(f"  ⚠️  {name.upper()}: 路径存在但无数据文件")
            else:
                print(f"  ❌ {name.upper()}: 路径不存在 - {path}")
        
        print(f"\n📊 可用数据集: {', '.join(self.available_datasets)}")
    
    def load_dataset(self, dataset_name: str, recording_ids: Optional[List[int]] = None, 
                    max_recordings: Optional[int] = None) -> Dict:
        """
        加载指定数据集
        
        Args:
            dataset_name: 数据集名称 ('highd', 'ind', 'round')
            recording_ids: 指定要加载的记录ID列表，None表示加载所有
            max_recordings: 最大加载记录数，用于快速测试
            
        Returns:
            包含轨迹数据和元数据的字典
        """
        if dataset_name not in self.available_datasets:
            raise ValueError(f"数据集 {dataset_name} 不可用。可用数据集: {self.available_datasets}")
        
        print(f"📚 加载 {dataset_name.upper()} 数据集...")
        
        dataset_path = self.dataset_paths[dataset_name]
        tracks_files = sorted(list(dataset_path.glob("*_tracks.csv")))
        meta_files = sorted(list(dataset_path.glob("*_tracksMeta.csv")))
        recording_meta_files = sorted(list(dataset_path.glob("*_recordingMeta.csv")))
        
        # 应用过滤条件
        if recording_ids is not None:
            tracks_files = [f for f in tracks_files if self._extract_recording_id(f) in recording_ids]
            meta_files = [f for f in meta_files if self._extract_recording_id(f) in recording_ids]
            recording_meta_files = [f for f in recording_meta_files if self._extract_recording_id(f) in recording_ids]
        
        if max_recordings is not None:
            tracks_files = tracks_files[:max_recordings]
            meta_files = meta_files[:max_recordings]
            recording_meta_files = recording_meta_files[:max_recordings]
        
        # 加载数据
        all_tracks = []
        all_tracks_meta = []
        all_recording_meta = []
        
        for i, (tracks_file, meta_file, rec_meta_file) in enumerate(zip(tracks_files, meta_files, recording_meta_files)):
            try:
                recording_id = self._extract_recording_id(tracks_file)
                print(f"  📁 加载记录 {recording_id} ({i+1}/{len(tracks_files)})")
                
                # 加载轨迹数据
                tracks_df = pd.read_csv(tracks_file)
                tracks_df['recording_id'] = recording_id
                tracks_df['dataset'] = dataset_name
                
                # 统一字段名
                tracks_df = self._standardize_fields(tracks_df, dataset_name)
                all_tracks.append(tracks_df)
                
                # 加载元数据
                if meta_file.exists():
                    meta_df = pd.read_csv(meta_file)
                    meta_df['recording_id'] = recording_id
                    all_tracks_meta.append(meta_df)
                
                if rec_meta_file.exists():
                    rec_meta_df = pd.read_csv(rec_meta_file)
                    rec_meta_df['recording_id'] = recording_id
                    all_recording_meta.append(rec_meta_df)
                    
            except Exception as e:
                print(f"    ⚠️  加载记录 {recording_id} 失败: {e}")
                continue
        
        # 合并所有数据
        dataset_data = {
            'tracks': pd.concat(all_tracks, ignore_index=True) if all_tracks else pd.DataFrame(),
            'tracks_meta': pd.concat(all_tracks_meta, ignore_index=True) if all_tracks_meta else pd.DataFrame(),
            'recording_meta': pd.concat(all_recording_meta, ignore_index=True) if all_recording_meta else pd.DataFrame(),
            'dataset_name': dataset_name,
            'num_recordings': len(tracks_files),
            'num_vehicles': len(all_tracks[0]['id'].unique()) if all_tracks else 0
        }
        
        # 计算基础统计信息
        if not dataset_data['tracks'].empty:
            dataset_data['statistics'] = self._calculate_statistics(dataset_data['tracks'])
        
        self.datasets[dataset_name] = dataset_data
        
        print(f"  ✅ {dataset_name.upper()} 加载完成:")
        print(f"     📊 记录数: {dataset_data['num_recordings']}")
        print(f"     🚗 车辆数: {dataset_data['num_vehicles']}")
        print(f"     📈 轨迹点数: {len(dataset_data['tracks'])}")
        
        return dataset_data
    
    def _extract_recording_id(self, file_path: Path) -> int:
        """从文件名提取记录ID"""
        return int(file_path.stem.split('_')[0])
    
    def _standardize_fields(self, df: pd.DataFrame, dataset_name: str) -> pd.DataFrame:
        """标准化字段名"""
        mapping = self.field_mapping[dataset_name]
        
        # 重命名字段
        rename_dict = {v: k for k, v in mapping.items() if v in df.columns}
        df = df.rename(columns=rename_dict)
        
        # 确保必要字段存在
        required_fields = ['frame', 'id', 'x', 'y']
        for field in required_fields:
            if field not in df.columns:
                print(f"    ⚠️  缺少必要字段: {field}")
        
        return df
    
    def _calculate_statistics(self, tracks_df: pd.DataFrame) -> Dict:
        """计算数据集统计信息"""
        stats = {
            'total_frames': tracks_df['frame'].max() - tracks_df['frame'].min() + 1,
            'total_vehicles': tracks_df['id'].nunique(),
            'avg_speed': np.sqrt(tracks_df['velocity_x']**2 + tracks_df['velocity_y']**2).mean() if 'velocity_x' in tracks_df.columns else 0,
            'max_speed': np.sqrt(tracks_df['velocity_x']**2 + tracks_df['velocity_y']**2).max() if 'velocity_x' in tracks_df.columns else 0,
            'spatial_extent': {
                'x_range': [tracks_df['x'].min(), tracks_df['x'].max()],
                'y_range': [tracks_df['y'].min(), tracks_df['y'].max()]
            }
        }
        return stats
    
    def load_all_datasets(self, max_recordings_per_dataset: int = 5) -> Dict[str, Dict]:
        """
        加载所有可用数据集
        
        Args:
            max_recordings_per_dataset: 每个数据集最大加载记录数
            
        Returns:
            包含所有数据集的字典
        """
        print("🚀 开始加载所有可用数据集...")
        
        all_datasets = {}
        for dataset_name in self.available_datasets:
            try:
                dataset_data = self.load_dataset(dataset_name, max_recordings=max_recordings_per_dataset)
                all_datasets[dataset_name] = dataset_data
            except Exception as e:
                print(f"❌ 加载 {dataset_name} 失败: {e}")
        
        print(f"\n✅ 数据集加载完成! 成功加载: {list(all_datasets.keys())}")
        return all_datasets
    
    def get_scenario_data(self, dataset_name: str, scenario_type: str = "all", 
                         time_window: Optional[Tuple[int, int]] = None) -> pd.DataFrame:
        """
        获取特定场景数据
        
        Args:
            dataset_name: 数据集名称
            scenario_type: 场景类型 ("highway", "intersection", "roundabout", "all")
            time_window: 时间窗口 (start_frame, end_frame)
            
        Returns:
            筛选后的轨迹数据
        """
        if dataset_name not in self.datasets:
            raise ValueError(f"数据集 {dataset_name} 未加载")
        
        tracks_df = self.datasets[dataset_name]['tracks'].copy()
        
        # 应用时间窗口过滤
        if time_window is not None:
            start_frame, end_frame = time_window
            tracks_df = tracks_df[(tracks_df['frame'] >= start_frame) & 
                                 (tracks_df['frame'] <= end_frame)]
        
        # 应用场景类型过滤
        if scenario_type != "all":
            # 这里可以根据数据集特点添加更复杂的场景分类逻辑
            if scenario_type == "highway" and dataset_name == "highd":
                # highD本身就是高速公路场景
                pass
            elif scenario_type == "intersection" and dataset_name == "ind":
                # inD本身就是交叉路口场景
                pass
            elif scenario_type == "roundabout" and dataset_name == "round":
                # rounD本身就是环形交叉路口场景
                pass
        
        return tracks_df
    
    def export_unified_format(self, output_path: Union[str, Path], datasets: Optional[List[str]] = None):
        """
        导出统一格式的数据
        
        Args:
            output_path: 输出路径
            datasets: 要导出的数据集列表，None表示导出所有已加载的数据集
        """
        if datasets is None:
            datasets = list(self.datasets.keys())
        
        output_dir = Path(output_path)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        print(f"📤 导出统一格式数据到: {output_dir}")
        
        for dataset_name in datasets:
            if dataset_name in self.datasets:
                tracks_df = self.datasets[dataset_name]['tracks']
                output_file = output_dir / f"{dataset_name}_unified.csv"
                tracks_df.to_csv(output_file, index=False)
                print(f"  ✅ 导出 {dataset_name}: {output_file}")


def main():
    """测试函数"""
    print("🧪 测试统一数据加载器...")
    
    # 初始化加载器
    loader = UnifiedDataLoader()
    
    # 加载一个小样本进行测试
    if 'highd' in loader.available_datasets:
        print("\n📚 测试加载 highD 数据集...")
        highd_data = loader.load_dataset('highd', max_recordings=2)
        
        # 显示基础信息
        tracks_df = highd_data['tracks']
        print(f"轨迹数据形状: {tracks_df.shape}")
        print(f"数据列: {list(tracks_df.columns)}")
        print(f"时间范围: {tracks_df['frame'].min()} - {tracks_df['frame'].max()}")
        
        # 获取场景数据
        scenario_data = loader.get_scenario_data('highd', time_window=(1, 100))
        print(f"场景数据形状: {scenario_data.shape}")


if __name__ == "__main__":
    main()
