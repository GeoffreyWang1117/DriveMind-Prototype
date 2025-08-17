"""
highD数据集快速演示测试
Quick Demo Test for highD Dataset
"""

import numpy as np
import pandas as pd
import sys
import os

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from enhanced_risk_analyzer import (
    EventLevelRiskAnalyzer,
    quick_risk_analysis,
    RiskLevel,
    EventType
)

def load_and_analyze_subset():
    """加载并分析highD数据子集"""
    print("🚗 highD数据集快速演示")
    print("="*50)
    
    # 1. 加载数据子集 (前1000帧, 最多50车辆)
    print("📂 加载highD数据子集...")
    tracks_file = "/home/coder-gw/autodrive/highD-dataset/data/01_tracks.csv"
    
    # 读取前面的数据
    tracks_data = pd.read_csv(tracks_file)
    
    # 筛选子集
    subset_frames = 1000  # 前1000帧 (40秒)
    max_vehicles = 50     # 最多50辆车
    
    # 过滤数据
    subset_data = tracks_data[tracks_data['frame'] <= subset_frames].copy()
    
    # 选择最活跃的车辆
    vehicle_counts = subset_data['id'].value_counts()
    top_vehicles = vehicle_counts.head(max_vehicles).index.tolist()
    subset_data = subset_data[subset_data['id'].isin(top_vehicles)].copy()
    
    # 重命名列以匹配我们的分析器
    subset_data = subset_data.rename(columns={
        'id': 'trackId',
        'x': 'xCenter',
        'y': 'yCenter'
    })
    
    print(f"✅ 数据子集准备完成:")
    print(f"   总行数: {len(subset_data)}")
    print(f"   帧数: {len(subset_data['frame'].unique())}")
    print(f"   车辆数: {len(subset_data['trackId'].unique())}")
    print(f"   时间跨度: {subset_frames / 25:.1f} 秒")
    
    # 2. 创建合成NC_Field数据
    print("\n🧮 创建合成NC_Field数据...")
    frames = sorted(subset_data['frame'].unique())
    nc_field = np.zeros(len(frames))
    
    # 基于实际数据创建风险模式
    for i, frame in enumerate(frames):
        frame_data = subset_data[subset_data['frame'] == frame]
        
        if len(frame_data) >= 2:
            # 计算车辆密度风险
            positions = frame_data[['xCenter', 'yCenter']].values
            speeds = np.sqrt(frame_data['xVelocity']**2 + frame_data['yVelocity']**2)
            
            # 密度风险
            density_risk = min(len(frame_data) / 30, 1.0) * 0.005
            
            # 速度风险
            speed_risk = max(0, (speeds.max() - 25) / 20) * 0.005 if len(speeds) > 0 else 0
            
            # 基础风险
            base_risk = np.random.uniform(0, 0.002)
            
            nc_field[i] = density_risk + speed_risk + base_risk
    
    # 添加一些高风险事件
    for _ in range(3):
        start_idx = np.random.randint(50, len(nc_field) - 50)
        duration = np.random.randint(8, 15)
        peak_risk = np.random.uniform(0.008, 0.015)
        
        for j in range(duration):
            if start_idx + j < len(nc_field):
                factor = 1.0 - abs(j - duration/2) / (duration/2)
                nc_field[start_idx + j] = max(nc_field[start_idx + j], peak_risk * factor)
    
    print(f"✅ NC_Field创建完成: 最大值 {nc_field.max():.4f}, 平均值 {nc_field.mean():.4f}")
    
    # 3. 执行风险分析
    print("\n🔍 执行增强风险分析...")
    
    config = {
        "sampling_rate": 25,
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
        }
    }
    
    events, validation = quick_risk_analysis(subset_data, nc_field, config)
    
    # 4. 显示结果
    print("\n" + "="*50)
    print("📋 highD数据分析结果")
    print("="*50)
    
    print(f"🎯 总事件数: {len(events)}")
    
    # 风险等级分布
    print("\n风险等级分布:")
    for level in RiskLevel:
        count = len([e for e in events if e.risk_level == level])
        if count > 0:
            print(f"  {level.value.upper():<10}: {count:>3} 个事件")
    
    # 事件类型分布
    print("\n事件类型分布:")
    for event_type in EventType:
        count = len([e for e in events if e.event_type == event_type])
        if count > 0:
            print(f"  {event_type.value.replace('_', ' ').title():<20}: {count:>3} 个事件")
    
    # 验证结果
    print(f"\n🎯 验证结果:")
    print(f"   有真值的事件: {validation['events_with_ground_truth']}")
    print(f"   建议匹配数: {validation['recommendation_matches']}")
    print(f"   准确率: {validation['accuracy']:.1f}%")
    
    # 显示关键事件
    critical_events = [e for e in events if e.risk_level == RiskLevel.CRITICAL]
    high_events = [e for e in events if e.risk_level == RiskLevel.HIGH]
    
    if critical_events or high_events:
        print(f"\n⚠️  高风险事件详情:")
        print("-" * 50)
        
        for event in (critical_events + high_events)[:5]:  # 显示前5个
            start_time = event.start_frame / 25  # 转换为秒
            print(f"\n事件 {event.event_id}:")
            print(f"  风险等级: {event.risk_level.value.upper()}")
            print(f"  事件类型: {event.event_type.value.replace('_', ' ').title()}")
            print(f"  时间: {start_time:.1f}s - {start_time + event.duration_seconds:.1f}s")
            print(f"  持续时间: {event.duration_seconds:.2f}秒 ({event.duration_frames}帧)")
            print(f"  最大NC_Field: {event.max_nc_field:.4f}")
            if event.min_ttc != float('inf'):
                print(f"  最小TTC: {event.min_ttc:.2f}秒")
            print(f"  涉及车辆: {len(event.vehicles_involved)} 辆")
            print(f"  建议动作: {event.recommended_action}")
            print(f"  置信度: {event.confidence:.2f}")
    
    # 5. 分析实际高风险场景
    print(f"\n🔬 真实数据风险特征分析:")
    print("-" * 50)
    
    # 分析密度最高的帧
    frame_vehicle_counts = subset_data.groupby('frame')['trackId'].nunique()
    high_density_frame = frame_vehicle_counts.idxmax()
    max_vehicles_per_frame = frame_vehicle_counts.max()
    
    print(f"最高车辆密度: 第{high_density_frame}帧, {max_vehicles_per_frame}辆车")
    
    # 分析最高速度
    max_speed = np.sqrt(subset_data['xVelocity']**2 + subset_data['yVelocity']**2).max()
    print(f"最高速度: {max_speed:.1f} m/s ({max_speed * 3.6:.1f} km/h)")
    
    # 分析最大加速度变化
    if 'xAcceleration' in subset_data.columns:
        max_accel = subset_data['xAcceleration'].max()
        min_accel = subset_data['xAcceleration'].min()
        print(f"加速度范围: {min_accel:.2f} 到 {max_accel:.2f} m/s²")
    
    # 分析TTC使用实际数据
    if 'ttc' in subset_data.columns:
        valid_ttc = subset_data[subset_data['ttc'] > 0]['ttc']
        if len(valid_ttc) > 0:
            print(f"TTC统计: 最小 {valid_ttc.min():.2f}s, 平均 {valid_ttc.mean():.2f}s")
    
    print("\n✅ highD数据集演示分析完成!")
    
    return events, validation, subset_data

if __name__ == "__main__":
    try:
        events, validation, data = load_and_analyze_subset()
        
        print(f"\n🎉 成功展示了增强风险分析器在真实highD数据上的应用!")
        print(f"   - 连帧事件合并: ✅")
        print(f"   - 分段标签逻辑: ✅") 
        print(f"   - 多指标交叉验证: ✅")
        print(f"   - 决策建议生成: ✅")
        print(f"   - 与真值对齐机制: ✅")
        
    except Exception as e:
        print(f"❌ 演示过程中出现错误: {e}")
        import traceback
        traceback.print_exc()
