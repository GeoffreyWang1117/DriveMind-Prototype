"""
highD数据集增强风险分析应用
Enhanced Risk Analysis Application for highD Dataset
"""

import numpy as np
import pandas as pd
import json
from pathlib import Path
import sys
import os
import argparse
from typing import Dict, Any, List, Tuple, Optional

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from enhanced_risk_analyzer import (
    EventLevelRiskAnalyzer, 
    quick_risk_analysis,
    RiskLevel,
    EventType,
    RiskEvent
)

class HighDRiskAnalysisApp:
    """highD数据集风险分析应用"""
    
    def __init__(self, highd_data_path: str = "/home/coder-gw/autodrive/highD-dataset/data"):
        self.highd_data_path = Path(highd_data_path)
        self.results_dir = Path("highd_risk_analysis_results")
        self.results_dir.mkdir(exist_ok=True)
        
        print(f"🎯 highD风险分析应用初始化")
        print(f"   数据路径: {self.highd_data_path}")
        print(f"   结果保存路径: {self.results_dir}")
    
    def load_highd_recording(self, recording_id: str) -> Tuple[pd.DataFrame, Optional[pd.DataFrame]]:
        """加载highD记录数据"""
        print(f"📂 加载highD记录 {recording_id}...")
        
        # 加载轨迹数据
        tracks_file = self.highd_data_path / f"{recording_id}_tracks.csv"
        meta_file = self.highd_data_path / f"{recording_id}_tracksMeta.csv"
        recording_meta_file = self.highd_data_path / f"{recording_id}_recordingMeta.csv"
        
        if not tracks_file.exists():
            raise FileNotFoundError(f"轨迹文件不存在: {tracks_file}")
        
        # 读取数据
        tracks_data = pd.read_csv(tracks_file)
        
        # 读取元数据 (可选)
        meta_data = None
        if meta_file.exists():
            meta_data = pd.read_csv(meta_file)
        
        print(f"✅ 数据加载完成:")
        print(f"   轨迹数据: {len(tracks_data)} 行")
        print(f"   唯一帧数: {len(tracks_data['frame'].unique())}")
        print(f"   车辆数: {len(tracks_data['id'].unique())}")  # 使用原始列名
        
        return tracks_data, meta_data
    
    def preprocess_highd_data(self, tracks_data: pd.DataFrame) -> pd.DataFrame:
        """预处理highD数据"""
        print("🔧 预处理highD数据...")
        
        # highD数据集的列名映射
        column_mapping = {
            'id': 'trackId',
            'x': 'xCenter',
            'y': 'yCenter'
        }
        
        # 重命名列
        tracks_data = tracks_data.rename(columns=column_mapping)
        
        # 确保必要的列存在
        required_columns = ['frame', 'trackId', 'xCenter', 'yCenter', 'xVelocity', 'yVelocity']
        
        missing_columns = []
        for col in required_columns:
            if col not in tracks_data.columns:
                missing_columns.append(col)
        
        if missing_columns:
            raise ValueError(f"缺少必要列: {missing_columns}")
        
        # 添加默认的类别信息
        if 'class' not in tracks_data.columns:
            tracks_data['class'] = 'Car'
        
        # 数据清理
        tracks_data = tracks_data.dropna(subset=['frame', 'trackId', 'xCenter', 'yCenter'])
        tracks_data = tracks_data.sort_values(['frame', 'trackId'])
        
        print(f"✅ 预处理完成，保留 {len(tracks_data)} 行数据")
        print(f"   帧范围: {tracks_data['frame'].min()} - {tracks_data['frame'].max()}")
        print(f"   车辆数: {len(tracks_data['trackId'].unique())}")
        
        return tracks_data
    
    def create_synthetic_nc_field(self, tracks_data: pd.DataFrame, 
                                config: Optional[Dict] = None) -> np.ndarray:
        """为highD数据创建合成NC_Field"""
        print("🧮 创建合成NC_Field数据...")
        
        frames = sorted(tracks_data['frame'].unique())
        nc_field = np.zeros(len(frames))
        frame_to_idx = {frame: idx for idx, frame in enumerate(frames)}
        
        # 基于实际数据的风险计算
        for frame in frames:
            frame_data = tracks_data[tracks_data['frame'] == frame]
            frame_idx = frame_to_idx[frame]
            
            if len(frame_data) < 2:
                continue
            
            max_risk = 0.0
            
            # 计算车辆间的风险
            for i, vehicle1 in frame_data.iterrows():
                for j, vehicle2 in frame_data.iterrows():
                    if vehicle1['trackId'] >= vehicle2['trackId']:
                        continue
                    
                    # 计算距离
                    dx = abs(vehicle1['xCenter'] - vehicle2['xCenter'])
                    dy = abs(vehicle1['yCenter'] - vehicle2['yCenter'])
                    distance = np.sqrt(dx**2 + dy**2)
                    
                    # 计算相对速度
                    dvx = vehicle1['xVelocity'] - vehicle2['xVelocity']
                    dvy = vehicle1['yVelocity'] - vehicle2['yVelocity']
                    relative_speed = np.sqrt(dvx**2 + dvy**2)
                    
                    # 简单的风险估计
                    if distance < 50:  # 50米内
                        risk = (50 - distance) / 50 * relative_speed / 30  # 标准化
                        risk = min(risk * 0.02, 0.02)  # 限制最大风险
                        max_risk = max(max_risk, risk)
            
            # 添加基于速度和加速度的风险
            speeds = np.sqrt(frame_data['xVelocity']**2 + frame_data['yVelocity']**2)
            if len(speeds) > 0:
                high_speed_risk = max(0, (speeds.max() - 25) / 15 * 0.005)  # 高速风险
                max_risk += high_speed_risk
            
            nc_field[frame_idx] = max_risk
        
        # 添加少量噪声
        noise = np.random.uniform(0, 0.001, len(nc_field))
        nc_field += noise
        
        print(f"✅ NC_Field创建完成: 最大值 {nc_field.max():.4f}, 平均值 {nc_field.mean():.4f}")
        return nc_field
    
    def analyze_recording(self, recording_id: str, 
                         config: Optional[Dict[str, Any]] = None) -> Tuple[List[RiskEvent], Dict[str, Any]]:
        """分析单个记录"""
        print(f"\n🔍 分析记录 {recording_id}")
        print("="*60)
        
        # 1. 加载数据
        tracks_data, meta_data = self.load_highd_recording(recording_id)
        
        # 2. 预处理数据
        tracks_data = self.preprocess_highd_data(tracks_data)
        
        # 3. 创建NC_Field数据
        nc_field_data = self.create_synthetic_nc_field(tracks_data, config)
        
        # 4. 配置分析器
        if config is None:
            config = {
                "sampling_rate": 25,  # highD数据集25Hz
                "risk_thresholds": {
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
                },
                "duration_requirements": {
                    "critical": {"min_frames": 8, "max_frames": 15},  # 0.32-0.6秒
                    "high": {"min_frames": 5, "max_frames": 20},
                    "moderate": {"min_frames": 3, "max_frames": 25},
                    "low": {"min_frames": 1, "max_frames": 50}
                }
            }
        
        # 5. 执行分析
        events, validation = quick_risk_analysis(tracks_data, nc_field_data, config)
        
        # 6. 保存结果
        results_file = self.results_dir / f"{recording_id}_risk_analysis.json"
        self._save_recording_results(recording_id, events, validation, results_file)
        
        return events, validation
    
    def _save_recording_results(self, recording_id: str, events: List[RiskEvent], 
                              validation: Dict[str, Any], output_file: Path):
        """保存记录分析结果"""
        results = {
            "recording_id": recording_id,
            "analysis_timestamp": pd.Timestamp.now().isoformat(),
            "summary": {
                "total_events": len(events),
                "risk_level_distribution": {
                    level.value: len([e for e in events if e.risk_level == level])
                    for level in RiskLevel
                },
                "event_type_distribution": {
                    event_type.value: len([e for e in events if e.event_type == event_type])
                    for event_type in EventType
                },
                "average_confidence": np.mean([e.confidence for e in events]) if events else 0.0
            },
            "events": [event.to_dict() for event in events],
            "validation": validation
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2, default=str)
        
        print(f"📄 结果已保存到: {output_file}")
    
    def batch_analyze(self, recording_ids: Optional[List[str]] = None, 
                     max_recordings: int = 5) -> Dict[str, Tuple[List[RiskEvent], Dict[str, Any]]]:
        """批量分析多个记录"""
        print(f"\n🔄 批量分析highD记录")
        print("="*60)
        
        if recording_ids is None:
            # 自动发现可用记录
            recording_ids = self._discover_recordings()[:max_recordings]
        
        all_results = {}
        
        for i, recording_id in enumerate(recording_ids, 1):
            print(f"\n[{i}/{len(recording_ids)}] 处理记录: {recording_id}")
            try:
                events, validation = self.analyze_recording(recording_id)
                all_results[recording_id] = (events, validation)
                
                # 显示简要结果
                print(f"  检测事件: {len(events)} 个")
                critical_events = len([e for e in events if e.risk_level == RiskLevel.CRITICAL])
                print(f"  Critical事件: {critical_events} 个")
                print(f"  验证准确率: {validation['accuracy']:.1f}%")
                
            except Exception as e:
                print(f"  ❌ 分析失败: {e}")
                continue
        
        # 生成汇总报告
        self._generate_batch_summary(all_results)
        
        return all_results
    
    def _discover_recordings(self) -> List[str]:
        """发现可用的记录ID"""
        recordings = []
        
        # 查找tracks文件
        for tracks_file in self.highd_data_path.glob("*_tracks.csv"):
            recording_id = tracks_file.stem.replace("_tracks", "")
            recordings.append(recording_id)
        
        recordings.sort()
        print(f"🔍 发现 {len(recordings)} 个记录: {recordings[:10]}{'...' if len(recordings) > 10 else ''}")
        
        return recordings
    
    def _generate_batch_summary(self, all_results: Dict[str, Tuple[List[RiskEvent], Dict[str, Any]]]):
        """生成批量分析汇总报告"""
        print(f"\n📊 生成汇总报告...")
        
        summary = {
            "total_recordings": len(all_results),
            "total_events": 0,
            "overall_risk_distribution": {level.value: 0 for level in RiskLevel},
            "overall_event_types": {event_type.value: 0 for event_type in EventType},
            "average_accuracy": 0.0,
            "recordings_detail": {}
        }
        
        total_accuracy = 0.0
        accuracy_count = 0
        
        for recording_id, (events, validation) in all_results.items():
            summary["total_events"] += len(events)
            
            # 统计风险分布
            for event in events:
                summary["overall_risk_distribution"][event.risk_level.value] += 1
                summary["overall_event_types"][event.event_type.value] += 1
            
            # 统计准确率
            if validation["events_with_ground_truth"] > 0:
                total_accuracy += validation["accuracy"]
                accuracy_count += 1
            
            # 记录详情
            summary["recordings_detail"][recording_id] = {
                "events_count": len(events),
                "critical_events": len([e for e in events if e.risk_level == RiskLevel.CRITICAL]),
                "accuracy": validation["accuracy"]
            }
        
        if accuracy_count > 0:
            summary["average_accuracy"] = total_accuracy / accuracy_count
        
        # 保存汇总报告
        summary_file = self.results_dir / "batch_analysis_summary.json"
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(summary, f, ensure_ascii=False, indent=2, default=str)
        
        # 显示汇总结果
        print("="*60)
        print("📋 批量分析汇总")
        print("="*60)
        print(f"总记录数: {summary['total_recordings']}")
        print(f"总事件数: {summary['total_events']}")
        print(f"平均准确率: {summary['average_accuracy']:.1f}%")
        print()
        print("风险分布:")
        for level, count in summary["overall_risk_distribution"].items():
            if count > 0:
                print(f"  {level.upper():<10}: {count:>4} 个事件")
        print()
        print("事件类型分布:")
        for event_type, count in summary["overall_event_types"].items():
            if count > 0:
                print(f"  {event_type.replace('_', ' ').title():<20}: {count:>4} 个事件")
        
        print(f"\n📄 汇总报告已保存到: {summary_file}")

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="highD数据集增强风险分析")
    parser.add_argument("--data-path", type=str, 
                       default="/home/coder-gw/autodrive/highD-dataset/data",
                       help="highD数据集路径")
    parser.add_argument("--recording", type=str, help="分析特定记录ID")
    parser.add_argument("--batch", action="store_true", help="批量分析模式")
    parser.add_argument("--max-recordings", type=int, default=5, 
                       help="批量分析最大记录数")
    
    args = parser.parse_args()
    
    try:
        # 创建应用实例
        app = HighDRiskAnalysisApp(args.data_path)
        
        if args.recording:
            # 单个记录分析
            events, validation = app.analyze_recording(args.recording)
            print(f"\n✅ 记录 {args.recording} 分析完成!")
            
        elif args.batch:
            # 批量分析
            results = app.batch_analyze(max_recordings=args.max_recordings)
            print(f"\n✅ 批量分析完成，处理了 {len(results)} 个记录!")
            
        else:
            print("请指定 --recording 或 --batch 模式")
            print("示例:")
            print("  python3 highd_risk_analysis_app.py --recording 01")
            print("  python3 highd_risk_analysis_app.py --batch --max-recordings 3")
    
    except Exception as e:
        print(f"❌ 应用运行错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
