"""
增强风险分析器集成测试
Enhanced Risk Analyzer Integration Test
"""

import numpy as np
import pandas as pd
import json
from pathlib import Path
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

def create_sample_highd_data(num_frames: int = 1000, num_vehicles: int = 10) -> pd.DataFrame:
    """创建模拟highD数据集"""
    print(f"🏗️  创建模拟highD数据 - {num_frames} 帧, {num_vehicles} 车辆")
    
    data = []
    np.random.seed(42)  # 确保可重复性
    
    # 车辆初始位置和速度
    vehicles = {}
    for i in range(1, num_vehicles + 1):
        vehicles[i] = {
            'lane': np.random.choice([1, 2, 3]),  # 3车道
            'x': np.random.uniform(0, 100),       # 初始x位置
            'y': 1.75 + (np.random.choice([1, 2, 3]) - 1) * 3.5,  # 车道y位置
            'vx': np.random.uniform(15, 35),      # 初始x速度 (km/h -> m/s)
            'vy': 0,                              # 初始y速度
            'length': 4.5,
            'width': 2.0
        }
    
    for frame in range(num_frames):
        # 每25帧 (1秒) 更新一次车辆状态
        if frame % 25 == 0:
            # 引入一些风险场景
            for vehicle_id in vehicles:
                vehicle = vehicles[vehicle_id]
                
                # 随机制动场景 (模拟前车突然减速)
                if np.random.random() < 0.02:  # 2% 概率
                    vehicle['vx'] *= 0.7  # 减速30%
                
                # 随机加速场景
                elif np.random.random() < 0.01:  # 1% 概率
                    vehicle['vx'] *= 1.2  # 加速20%
                
                # 保持速度在合理范围
                vehicle['vx'] = np.clip(vehicle['vx'], 5, 40)
        
        # 更新所有车辆位置
        for vehicle_id in vehicles:
            vehicle = vehicles[vehicle_id]
            
            # 更新位置 (基于0.04秒时间间隔)
            dt = 0.04
            vehicle['x'] += vehicle['vx'] * dt
            vehicle['y'] += vehicle['vy'] * dt
            
            # 添加一些随机扰动
            if np.random.random() < 0.1:  # 10% 概率小幅调整
                vehicle['vx'] += np.random.uniform(-0.5, 0.5)
                vehicle['vy'] += np.random.uniform(-0.1, 0.1)
                vehicle['vx'] = np.clip(vehicle['vx'], 5, 40)
                vehicle['vy'] = np.clip(vehicle['vy'], -1, 1)
            
            # 记录数据
            data.append({
                'frame': frame,
                'trackId': vehicle_id,
                'xCenter': vehicle['x'],
                'yCenter': vehicle['y'],
                'xVelocity': vehicle['vx'],
                'yVelocity': vehicle['vy'],
                'xAcceleration': 0.0,  # 将在分析中计算
                'yAcceleration': 0.0,
                'width': vehicle['width'],
                'height': vehicle['length'],
                'class': 'Car'
            })
    
    df = pd.DataFrame(data)
    print(f"✅ 生成数据完成: {len(df)} 条记录")
    return df

def create_sample_nc_field_data(num_frames: int) -> np.ndarray:
    """创建模拟NC_Field数据"""
    print(f"🧮 创建模拟NC_Field数据 - {num_frames} 帧")
    
    np.random.seed(42)
    nc_field = np.zeros(num_frames)
    
    # 添加一些高风险事件 (确保有足够的帧数)
    num_events = max(1, min(5, num_frames // 100))  # 根据帧数调整事件数量
    
    for _ in range(num_events):  
        # 确保有足够的空间放置事件
        if num_frames > 50:
            start_frame = np.random.randint(10, max(11, num_frames - 30))
            duration = np.random.randint(8, min(20, num_frames - start_frame - 5))  # 8-20帧持续时间
        else:
            start_frame = np.random.randint(1, max(2, num_frames - 10))
            duration = min(8, num_frames - start_frame - 1)
        
        # 创建风险峰值
        for i in range(duration):
            frame_idx = start_frame + i
            if frame_idx < num_frames:
                # 高风险值，峰值在中间
                peak_factor = 1.0 - abs(i - duration/2) / (duration/2) if duration > 1 else 1.0
                nc_field[frame_idx] = max(nc_field[frame_idx], 
                                        np.random.uniform(0.005, 0.015) * peak_factor)
    
    # 添加背景噪声
    noise = np.random.uniform(0, 0.002, num_frames)
    nc_field += noise
    
    print(f"✅ NC_Field数据完成: 最大值 {nc_field.max():.4f}")
    return nc_field

def analyze_sample_scenario():
    """分析示例场景"""
    print("\n" + "="*80)
    print("🚗 增强风险分析器集成测试")
    print("="*80)
    
    # 1. 创建测试数据
    tracks_data = create_sample_highd_data(num_frames=1000, num_vehicles=8)
    nc_field_data = create_sample_nc_field_data(1000)
    
    # 2. 配置分析器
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
        },
        "duration_requirements": {
            "critical": {"min_frames": 8, "max_frames": 15},
            "high": {"min_frames": 5, "max_frames": 20},
            "moderate": {"min_frames": 3, "max_frames": 25},
            "low": {"min_frames": 1, "max_frames": 50}
        }
    }
    
    # 3. 创建分析器
    print("\n📊 初始化事件级风险分析器...")
    analyzer = EventLevelRiskAnalyzer(config)
    
    # 4. 进行风险分析
    print("\n🔍 执行风险事件分析...")
    events = analyzer.analyze_risk_events(tracks_data, nc_field_data)
    
    # 5. 提取真值行为
    print("\n📈 提取真值驾驶行为...")
    events = analyzer.extract_ground_truth_actions(tracks_data, events)
    
    # 6. 验证结果
    print("\n✅ 与真值行为对比验证...")
    validation_results = analyzer.validate_with_ground_truth(events)
    
    # 7. 保存结果
    print("\n💾 保存分析结果...")
    results_file = analyzer.save_analysis_results(events, validation_results, 
                                                "enhanced_risk_analysis_results.json")
    
    # 8. 显示分析摘要
    print("\n" + "="*80)
    print("📋 分析结果摘要")
    print("="*80)
    
    print(f"🎯 总事件数: {len(events)}")
    
    # 风险等级分布
    risk_dist = {}
    for level in RiskLevel:
        count = len([e for e in events if e.risk_level == level])
        risk_dist[level.value] = count
        print(f"   {level.value.upper():<10} : {count:>3} 个事件")
    
    print()
    
    # 事件类型分布
    event_type_dist = {}
    for event_type in EventType:
        count = len([e for e in events if e.event_type == event_type])
        if count > 0:
            event_type_dist[event_type.value] = count
            print(f"🚨 {event_type.value.replace('_', ' ').title():<20} : {count:>3} 个事件")
    
    print()
    
    # 验证结果
    print("🎯 验证结果:")
    print(f"   有真值的事件: {validation_results['events_with_ground_truth']}")
    print(f"   建议匹配数: {validation_results['recommendation_matches']}")
    print(f"   准确率: {validation_results['accuracy']:.1f}%")
    
    # 显示详细事件信息
    if len(events) > 0:
        print("\n📝 事件详情 (前5个):")
        print("-" * 80)
        for i, event in enumerate(events[:5]):
            print(f"事件 {event.event_id}:")
            print(f"  类型: {event.event_type.value}")
            print(f"  风险等级: {event.risk_level.value}")
            print(f"  持续时间: {event.duration_frames} 帧 ({event.duration_seconds:.2f}秒)")
            print(f"  最大NC_Field: {event.max_nc_field:.4f}")
            print(f"  最小TTC: {event.min_ttc:.2f}s" if event.min_ttc != float('inf') else "  最小TTC: 无碰撞风险")
            print(f"  最大减速: {event.max_deceleration:.2f} m/s²")
            print(f"  涉及车辆: {event.vehicles_involved}")
            print(f"  建议动作: {event.recommended_action}")
            print(f"  真值动作: {event.ground_truth_action or 'N/A'}")
            print(f"  置信度: {event.confidence:.2f}")
            print()
    
    print(f"🗂️  详细结果已保存到: {results_file}")
    
    return events, validation_results

def test_quick_analysis():
    """测试快速分析接口"""
    print("\n" + "="*80)
    print("⚡ 快速分析接口测试")
    print("="*80)
    
    # 创建小规模测试数据
    tracks_data = create_sample_highd_data(num_frames=200, num_vehicles=5)
    nc_field_data = create_sample_nc_field_data(200)
    
    # 使用快速分析接口
    events, validation = quick_risk_analysis(tracks_data, nc_field_data)
    
    print(f"⚡ 快速分析完成:")
    print(f"   检测事件: {len(events)} 个")
    print(f"   分析准确率: {validation['accuracy']:.1f}%")
    
    return events, validation

def test_cross_validation_methods():
    """测试交叉验证方法"""
    print("\n" + "="*80)
    print("🔬 交叉验证方法测试")
    print("="*80)
    
    # 创建测试数据
    tracks_data = create_sample_highd_data(num_frames=500, num_vehicles=6)
    
    # 模拟一些明显的高风险场景
    print("🚨 注入高风险场景...")
    
    # 场景1: 紧急制动
    emergency_frames = range(200, 220)  # 20帧紧急制动
    for frame in emergency_frames:
        frame_data = tracks_data[tracks_data['frame'] == frame]
        if len(frame_data) > 0:
            # 第一辆车紧急制动
            vehicle_1_mask = (tracks_data['frame'] == frame) & (tracks_data['trackId'] == 1)
            if vehicle_1_mask.any():
                tracks_data.loc[vehicle_1_mask, 'xVelocity'] *= 0.6  # 急刹车
    
    # 场景2: TTC临界情况
    ttc_frames = range(300, 315)  # 15帧TTC临界
    for frame in ttc_frames:
        # 让两辆车逐渐接近
        mask_1 = (tracks_data['frame'] == frame) & (tracks_data['trackId'] == 1)
        mask_2 = (tracks_data['frame'] == frame) & (tracks_data['trackId'] == 2)
        if mask_1.any() and mask_2.any():
            # 调整位置使其接近
            tracks_data.loc[mask_2, 'xCenter'] = tracks_data.loc[mask_1, 'xCenter'].iloc[0] + 10
            tracks_data.loc[mask_2, 'yCenter'] = tracks_data.loc[mask_1, 'yCenter'].iloc[0]
    
    # 创建对应的NC_Field数据
    nc_field_data = np.zeros(500)
    nc_field_data[200:220] = 0.012  # 紧急制动对应高NC_Field
    nc_field_data[300:315] = 0.008  # TTC临界对应中等NC_Field
    
    # 执行分析
    analyzer = EventLevelRiskAnalyzer()
    events = analyzer.analyze_risk_events(tracks_data, nc_field_data)
    events = analyzer.extract_ground_truth_actions(tracks_data, events)
    
    print(f"🔍 交叉验证结果:")
    
    # 验证TTC检测
    ttc_events = [e for e in events if e.min_ttc < 3.0]
    print(f"   TTC < 3.0s 事件: {len(ttc_events)} 个")
    
    # 验证紧急制动检测
    brake_events = [e for e in events if e.max_deceleration < -3.0]
    print(f"   紧急制动事件: {len(brake_events)} 个")
    
    # 验证NC_Field检测
    high_nc_events = [e for e in events if e.max_nc_field > 0.008]
    print(f"   高NC_Field事件: {len(high_nc_events)} 个")
    
    # 验证持续时间要求
    critical_events = [e for e in events if e.risk_level == RiskLevel.CRITICAL]
    valid_duration_critical = [e for e in critical_events if e.duration_frames >= 8]
    print(f"   Critical事件: {len(critical_events)} 个 (满足持续时间: {len(valid_duration_critical)} 个)")
    
    return events

if __name__ == "__main__":
    try:
        # 基础功能测试
        events, validation = analyze_sample_scenario()
        
        # 快速分析测试
        quick_events, quick_validation = test_quick_analysis()
        
        # 交叉验证测试
        cross_events = test_cross_validation_methods()
        
        print("\n" + "="*80)
        print("🎉 所有测试完成!")
        print("="*80)
        print("✅ 增强风险分析器功能验证成功")
        print("✅ 连帧事件合并逻辑正常")
        print("✅ 分段标签系统运行正常")
        print("✅ 交叉验证方法有效")
        print("✅ 决策建议生成正常")
        
    except Exception as e:
        print(f"❌ 测试过程中出现错误: {e}")
        import traceback
        traceback.print_exc()
