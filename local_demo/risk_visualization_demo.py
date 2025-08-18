#!/usr/bin/env python3
"""
DriveMind 风险可视化本地演示
基于官方highD工具的简化版本，支持highD、inD、rounD数据集
"""

import os
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.widgets import Slider, Button
import argparse
from pathlib import Path

# 添加必要的路径
sys.path.append(str(Path(__file__).parent.parent))
from data_integration.highd_processor import HighDProcessor
from data_integration.ind_processor import InDProcessor
from data_integration.round_processor import RounDProcessor
from risk_field_model import calculate_risk_field

class DatasetVisualizer:
    """统一的数据集可视化器"""
    
    def __init__(self, dataset_type="highd"):
        self.dataset_type = dataset_type
        self.data = None
        self.risk_data = None
        self.current_frame = 0
        self.total_frames = 0
        self.fig = None
        self.ax = None
        self.vehicles = {}
        self.risk_patches = []
        
        # 颜色配置
        self.vehicle_colors = {
            'Car': '#1f77b4',
            'Truck': '#ff7f0e', 
            'Motorcycle': '#2ca02c',
            'Bicycle': '#d62728',
            'Pedestrian': '#9467bd',
            'default': '#17becf'
        }
        
        print(f"🎯 初始化 {dataset_type.upper()} 数据集可视化器")
    
    def load_data(self, data_path, record_id="01"):
        """加载不同数据集的数据"""
        print(f"📂 加载 {self.dataset_type.upper()} 记录 {record_id}...")
        
        try:
            if self.dataset_type == "highd":
                processor = HighDProcessor(data_path)
                self.data = processor.load_recording(record_id)
                
            elif self.dataset_type == "ind":
                processor = InDProcessor(data_path)
                self.data = processor.load_recording(record_id)
                
            elif self.dataset_type == "round":
                processor = RounDProcessor(data_path)
                self.data = processor.load_recording(record_id)
                
            else:
                raise ValueError(f"不支持的数据集类型: {self.dataset_type}")
            
            # 获取基本信息
            tracks_df = self.data['tracks']
            self.total_frames = tracks_df['frame'].max()
            self.current_frame = tracks_df['frame'].min()
            
            # 预处理数据以便快速访问
            self.prepare_frame_data()
            
            print(f"✅ 数据加载完成:")
            print(f"   总帧数: {self.total_frames}")
            print(f"   车辆数: {tracks_df['trackId'].nunique()}")
            
            return True
            
        except Exception as e:
            print(f"❌ 加载数据失败: {e}")
            return False
    
    def prepare_frame_data(self):
        """预处理数据，按帧组织"""
        tracks_df = self.data['tracks']
        self.frame_data = {}
        
        for frame in range(int(self.current_frame), int(self.total_frames) + 1):
            frame_vehicles = tracks_df[tracks_df['frame'] == frame]
            self.frame_data[frame] = frame_vehicles
    
    def calculate_risk_for_frame(self, frame):
        """计算指定帧的风险场"""
        if frame not in self.frame_data:
            return None
            
        frame_vehicles = self.frame_data[frame]
        if frame_vehicles.empty:
            return None
        
        # 转换为风险计算所需格式
        vehicles_data = []
        for _, vehicle in frame_vehicles.iterrows():
            if self.dataset_type == "highd":
                x, y = vehicle['xCenter'], vehicle['yCenter']
                vx, vy = vehicle['xVelocity'], vehicle['yVelocity']
            elif self.dataset_type == "ind":
                x, y = vehicle['xCenter'], vehicle['yCenter'] 
                vx, vy = vehicle['xVelocity'], vehicle['yVelocity']
            elif self.dataset_type == "round":
                x, y = vehicle['xCenter'], vehicle['yCenter']
                vx, vy = vehicle['xVelocity'], vehicle['yVelocity']
            
            speed = np.sqrt(vx**2 + vy**2)
            vehicles_data.append([int(vehicle['trackId']), x, y, speed])
        
        if not vehicles_data:
            return None
            
        # 计算风险场
        try:
            risk_field = calculate_risk_field(vehicles_data)
            return risk_field
        except Exception as e:
            print(f"⚠️ 计算风险场失败: {e}")
            return None
    
    def initialize_plot(self):
        """初始化matplotlib界面"""
        self.fig, self.ax = plt.subplots(figsize=(16, 8))
        plt.subplots_adjust(bottom=0.2)
        
        # 设置标题
        self.ax.set_title(f'{self.dataset_type.upper()} 数据集可视化 - DriveMind', 
                         fontsize=16, fontweight='bold')
        
        # 根据数据集类型调整坐标轴
        if self.dataset_type == "highd":
            self.ax.set_xlabel('纵向位置 (m)')
            self.ax.set_ylabel('横向位置 (m)')
        elif self.dataset_type == "ind":
            self.ax.set_xlabel('X坐标 (m)')
            self.ax.set_ylabel('Y坐标 (m)')
            self.ax.set_aspect('equal')
        elif self.dataset_type == "round":
            self.ax.set_xlabel('X坐标 (m)')
            self.ax.set_ylabel('Y坐标 (m)')
            self.ax.set_aspect('equal')
        
        self.ax.grid(True, alpha=0.3)
        
        # 创建滑块
        ax_slider = plt.axes([0.1, 0.05, 0.6, 0.03])
        self.slider = Slider(ax_slider, '帧', 
                           self.current_frame, self.total_frames, 
                           valinit=self.current_frame, valfmt='%d')
        self.slider.on_changed(self.update_frame)
        
        # 创建按钮
        ax_prev = plt.axes([0.75, 0.05, 0.05, 0.04])
        ax_next = plt.axes([0.81, 0.05, 0.05, 0.04])
        ax_play = plt.axes([0.87, 0.05, 0.05, 0.04])
        
        self.btn_prev = Button(ax_prev, '◀')
        self.btn_next = Button(ax_next, '▶')
        self.btn_play = Button(ax_play, '▶▶')
        
        self.btn_prev.on_clicked(self.prev_frame)
        self.btn_next.on_clicked(self.next_frame)
        self.btn_play.on_clicked(self.auto_play)
        
        # 初始化显示
        self.update_visualization()
        
    def update_frame(self, val):
        """更新当前帧"""
        self.current_frame = int(self.slider.val)
        self.update_visualization()
    
    def prev_frame(self, event):
        """上一帧"""
        if self.current_frame > 1:
            self.current_frame -= 1
            self.slider.set_val(self.current_frame)
    
    def next_frame(self, event):
        """下一帧"""
        if self.current_frame < self.total_frames:
            self.current_frame += 1
            self.slider.set_val(self.current_frame)
    
    def auto_play(self, event):
        """自动播放"""
        for frame in range(self.current_frame, min(self.current_frame + 50, self.total_frames)):
            self.current_frame = frame
            self.slider.set_val(frame)
            plt.pause(0.1)
    
    def update_visualization(self):
        """更新可视化内容"""
        # 清除之前的内容
        for patch in self.vehicles.values():
            if patch in self.ax.patches:
                patch.remove()
        for patch in self.risk_patches:
            if patch in self.ax.patches:
                patch.remove()
        
        self.vehicles = {}
        self.risk_patches = []
        
        # 获取当前帧数据
        if self.current_frame not in self.frame_data:
            self.fig.canvas.draw()
            return
            
        frame_vehicles = self.frame_data[self.current_frame]
        
        # 绘制风险场
        risk_data = self.calculate_risk_for_frame(self.current_frame)
        if risk_data is not None:
            self.draw_risk_field(risk_data)
        
        # 绘制车辆
        for _, vehicle in frame_vehicles.iterrows():
            self.draw_vehicle(vehicle)
        
        # 更新显示
        time_text = f"帧: {self.current_frame}/{self.total_frames} | " \
                   f"时间: {self.current_frame/25.0:.1f}s | " \
                   f"车辆: {len(frame_vehicles)}"
        self.ax.text(0.02, 0.98, time_text, transform=self.ax.transAxes, 
                    bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.8),
                    verticalalignment='top', fontsize=10)
        
        self.fig.canvas.draw()
    
    def draw_vehicle(self, vehicle):
        """绘制单个车辆"""
        if self.dataset_type == "highd":
            x, y = vehicle['xCenter'], vehicle['yCenter']
            width, height = vehicle['width'], vehicle['height']
            vehicle_class = vehicle.get('class', 'Car')
        elif self.dataset_type in ["ind", "round"]:
            x, y = vehicle['xCenter'], vehicle['yCenter']
            width, height = vehicle['width'], vehicle['height'] 
            vehicle_class = vehicle.get('class', 'Car')
        
        # 创建车辆矩形
        color = self.vehicle_colors.get(vehicle_class, self.vehicle_colors['default'])
        rect = patches.Rectangle((x - width/2, y - height/2), width, height,
                               linewidth=1, edgecolor='white', facecolor=color, alpha=0.8)
        
        self.ax.add_patch(rect)
        self.vehicles[vehicle['trackId']] = rect
        
        # 添加车辆ID
        self.ax.text(x, y, str(int(vehicle['trackId'])), 
                    ha='center', va='center', fontsize=8, color='white', weight='bold')
    
    def draw_risk_field(self, risk_data):
        """绘制风险场"""
        # 这里可以根据risk_data绘制风险区域
        # 简化版本：在高风险区域绘制红色圆圈
        try:
            if hasattr(risk_data, 'high_risk_positions'):
                for pos in risk_data.high_risk_positions:
                    circle = patches.Circle((pos[0], pos[1]), 2.0, 
                                          facecolor='red', alpha=0.3, edgecolor='red')
                    self.ax.add_patch(circle)
                    self.risk_patches.append(circle)
        except:
            pass  # 如果没有风险数据就跳过
    
    def show(self):
        """显示可视化"""
        if self.data is None:
            print("❌ 请先加载数据")
            return
            
        self.initialize_plot()
        plt.show()

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='DriveMind 多数据集可视化演示')
    parser.add_argument('--dataset', choices=['highd', 'ind', 'round'], 
                       default='highd', help='数据集类型')
    parser.add_argument('--data_path', required=True, help='数据集路径')
    parser.add_argument('--record_id', default='01', help='记录ID')
    
    args = parser.parse_args()
    
    print("🚀 启动DriveMind风险可视化演示")
    print(f"   数据集: {args.dataset.upper()}")
    print(f"   数据路径: {args.data_path}")
    print(f"   记录ID: {args.record_id}")
    
    # 检查数据路径
    if not os.path.exists(args.data_path):
        print(f"❌ 数据路径不存在: {args.data_path}")
        return
    
    # 创建可视化器
    visualizer = DatasetVisualizer(args.dataset)
    
    # 加载数据
    if not visualizer.load_data(args.data_path, args.record_id):
        print("❌ 数据加载失败")
        return
    
    # 显示可视化
    visualizer.show()

if __name__ == "__main__":
    main()
