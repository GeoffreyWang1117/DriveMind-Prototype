#!/usr/bin/env python3
"""
DriveMind 简化本地演示
基于risk-field-model-python和highD官方工具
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

# 添加risk-field-model-python路径
sys.path.append('/home/coder-gw/autodrive/risk-field-model-python')

try:
    from data_processor import HighDDataProcessor
    from risk_field_model import RiskFieldModel
except ImportError as e:
    print(f"导入错误: {e}")
    print("请确保risk-field-model-python在正确路径")

class SimpleHighDVisualizer:
    """简化的highD可视化器"""
    
    def __init__(self):
        self.data_processor = None
        self.risk_model = None
        self.tracks_df = None
        self.current_frame = 1
        self.total_frames = 100
        self.fig = None
        self.ax = None
        self.vehicles = {}
        self.max_vehicles = 20  # 限制显示车辆数量以提高性能
        
        print("🎯 初始化简化highD可视化器")
    
    def load_data(self, data_path, record_id="01", max_frames=1000):
        """加载highD数据"""
        print(f"📂 加载highD记录 {record_id}...")
        
        try:
            # 初始化数据处理器
            self.data_processor = HighDDataProcessor()
            
            # 构建文件路径
            tracks_file = os.path.join(data_path, f"{record_id}_tracks.csv")
            tracks_meta_file = os.path.join(data_path, f"{record_id}_tracksMeta.csv")
            recording_meta_file = os.path.join(data_path, f"{record_id}_recordingMeta.csv")
            
            # 检查文件是否存在
            for file_path in [tracks_file, tracks_meta_file, recording_meta_file]:
                if not os.path.exists(file_path):
                    print(f"❌ 文件不存在: {file_path}")
                    return False
            
            # 加载数据
            print("📊 读取CSV文件...")
            self.tracks_df = pd.read_csv(tracks_file)
            tracks_meta_df = pd.read_csv(tracks_meta_file)
            recording_meta_df = pd.read_csv(recording_meta_file)
            
            # 限制帧数以提高性能
            self.total_frames = min(self.tracks_df['frame'].max(), max_frames)
            self.tracks_df = self.tracks_df[self.tracks_df['frame'] <= self.total_frames]
            
            # 限制车辆数量
            unique_vehicles = self.tracks_df['id'].unique()[:self.max_vehicles]
            self.tracks_df = self.tracks_df[self.tracks_df['id'].isin(unique_vehicles)]
            
            print(f"✅ 数据加载完成:")
            print(f"   总帧数: {self.total_frames}")
            print(f"   车辆数: {len(unique_vehicles)}")
            
            # 初始化风险模型
            self.risk_model = RiskFieldModel()
            
            return True
            
        except Exception as e:
            print(f"❌ 加载数据失败: {e}")
            return False
    
    def get_frame_data(self, frame):
        """获取指定帧的车辆数据"""
        frame_data = self.tracks_df[self.tracks_df['frame'] == frame]
        return frame_data
    
    def calculate_risk_for_frame(self, frame):
        """计算指定帧的风险场"""
        frame_data = self.get_frame_data(frame)
        if frame_data.empty:
            return None
        
        # 转换为风险计算所需格式
        vehicles_data = []
        for _, vehicle in frame_data.iterrows():
            x = vehicle['x']
            y = vehicle['y']
            vx = vehicle['xVelocity']
            vy = vehicle['yVelocity']
            speed = np.sqrt(vx**2 + vy**2)
            vehicles_data.append([int(vehicle['id']), x, y, speed])
        
        if not vehicles_data:
            return None
            
        try:
            # 使用risk-field-model计算风险
            risk_result = self.risk_model.calculate_risks(vehicles_data)
            return risk_result
        except Exception as e:
            print(f"⚠️ 计算风险场失败: {e}")
            return None
    
    def initialize_plot(self):
        """初始化matplotlib界面"""
        plt.style.use('default')
        self.fig, self.ax = plt.subplots(figsize=(16, 8))
        plt.subplots_adjust(bottom=0.15)
        
        self.ax.set_title('DriveMind - HighD 风险可视化演示', fontsize=16, fontweight='bold')
        self.ax.set_xlabel('纵向位置 (m)')
        self.ax.set_ylabel('横向位置 (m)')
        self.ax.grid(True, alpha=0.3)
        
        # 创建滑块
        ax_slider = plt.axes([0.15, 0.05, 0.5, 0.03])
        self.slider = Slider(ax_slider, '帧', 1, self.total_frames, 
                           valinit=1, valfmt='%d')
        self.slider.on_changed(self.update_frame)
        
        # 创建按钮
        ax_prev = plt.axes([0.7, 0.05, 0.05, 0.04])
        ax_next = plt.axes([0.76, 0.05, 0.05, 0.04])
        ax_play = plt.axes([0.82, 0.05, 0.05, 0.04])
        
        self.btn_prev = Button(ax_prev, '◀')
        self.btn_next = Button(ax_next, '▶')
        self.btn_play = Button(ax_play, '▶▶')
        
        self.btn_prev.on_clicked(lambda x: self.change_frame(-1))
        self.btn_next.on_clicked(lambda x: self.change_frame(1))
        self.btn_play.on_clicked(self.auto_play)
        
        # 初始化显示
        self.update_visualization()
        
    def update_frame(self, val):
        """更新当前帧"""
        self.current_frame = int(self.slider.val)
        self.update_visualization()
    
    def change_frame(self, delta):
        """改变帧数"""
        new_frame = max(1, min(self.total_frames, self.current_frame + delta))
        self.current_frame = new_frame
        self.slider.set_val(new_frame)
    
    def auto_play(self, event):
        """自动播放"""
        start_frame = self.current_frame
        for frame in range(start_frame, min(start_frame + 100, self.total_frames + 1)):
            self.current_frame = frame
            self.slider.set_val(frame)
            plt.pause(0.05)
            if not plt.fignum_exists(self.fig.number):
                break
    
    def update_visualization(self):
        """更新可视化内容"""
        # 清除之前的内容
        self.ax.clear()
        
        # 重新设置坐标轴
        self.ax.set_xlabel('纵向位置 (m)')
        self.ax.set_ylabel('横向位置 (m)')
        self.ax.grid(True, alpha=0.3)
        
        # 获取当前帧数据
        frame_data = self.get_frame_data(self.current_frame)
        
        if frame_data.empty:
            self.ax.text(0.5, 0.5, f'帧 {self.current_frame}: 无车辆数据', 
                        transform=self.ax.transAxes, ha='center', va='center')
            self.fig.canvas.draw()
            return
        
        # 绘制道路（简化的车道线）
        self.draw_highway()
        
        # 计算并绘制风险场
        risk_data = self.calculate_risk_for_frame(self.current_frame)
        if risk_data is not None:
            self.draw_risk_field(frame_data, risk_data)
        
        # 绘制车辆
        for _, vehicle in frame_data.iterrows():
            self.draw_vehicle(vehicle)
        
        # 添加信息文本
        time_text = f"帧: {self.current_frame}/{self.total_frames} | " \
                   f"时间: {self.current_frame/25.0:.1f}s | " \
                   f"车辆: {len(frame_data)}"
        
        self.ax.text(0.02, 0.98, time_text, transform=self.ax.transAxes, 
                    bbox=dict(boxstyle="round,pad=0.3", facecolor="lightblue", alpha=0.8),
                    verticalalignment='top', fontsize=10)
        
        # 设置坐标轴范围
        if not frame_data.empty:
            x_min, x_max = frame_data['x'].min() - 20, frame_data['x'].max() + 20
            y_min, y_max = frame_data['y'].min() - 5, frame_data['y'].max() + 5
            self.ax.set_xlim(x_min, x_max)
            self.ax.set_ylim(y_min, y_max)
        
        self.fig.canvas.draw()
    
    def draw_highway(self):
        """绘制简化的高速公路"""
        # 绘制车道线
        for lane_y in [2, 6, 10]:  # 假设的车道中心线
            self.ax.axhline(y=lane_y, color='white', linestyle='-', linewidth=2, alpha=0.6)
        
        # 绘制边界线
        self.ax.axhline(y=0, color='yellow', linestyle='-', linewidth=3)
        self.ax.axhline(y=12, color='yellow', linestyle='-', linewidth=3)
    
    def draw_vehicle(self, vehicle):
        """绘制单个车辆"""
        x, y = vehicle['x'], vehicle['y']
        width, height = vehicle['width'], vehicle['height']
        
        # 根据车辆类别选择颜色
        vehicle_class = vehicle.get('class', 'Car')
        colors = {
            'Car': 'blue',
            'Truck': 'orange', 
            'Motorcycle': 'green',
            'default': 'cyan'
        }
        color = colors.get(vehicle_class, colors['default'])
        
        # 创建车辆矩形
        rect = patches.Rectangle((x - width/2, y - height/2), width, height,
                               linewidth=1, edgecolor='white', facecolor=color, alpha=0.8)
        self.ax.add_patch(rect)
        
        # 添加车辆ID
        self.ax.text(x, y, str(int(vehicle['id'])), 
                    ha='center', va='center', fontsize=8, color='white', weight='bold')
        
        # 绘制速度向量
        vx, vy = vehicle['xVelocity'], vehicle['yVelocity']
        if np.sqrt(vx**2 + vy**2) > 1.0:  # 只显示有意义的速度
            self.ax.arrow(x, y, vx*0.5, vy*0.5, head_width=0.5, head_length=0.3, 
                         fc='yellow', ec='yellow', alpha=0.7)
    
    def draw_risk_field(self, frame_data, risk_data):
        """绘制风险场"""
        # 简化版本：在高风险车辆周围绘制红色圆圈
        try:
            if hasattr(risk_data, 'vehicle_risks'):
                for vehicle_id, risk_level in risk_data.vehicle_risks.items():
                    if risk_level > 0.5:  # 高风险阈值
                        vehicle_info = frame_data[frame_data['id'] == vehicle_id]
                        if not vehicle_info.empty:
                            x, y = vehicle_info.iloc[0]['x'], vehicle_info.iloc[0]['y']
                            circle = patches.Circle((x, y), 5.0, 
                                                  facecolor='red', alpha=0.2, edgecolor='red', linewidth=2)
                            self.ax.add_patch(circle)
        except:
            # 如果没有详细风险数据，就在所有车辆周围绘制简单的影响区域
            for _, vehicle in frame_data.iterrows():
                x, y = vehicle['x'], vehicle['y']
                circle = patches.Circle((x, y), 3.0, 
                                      facecolor='orange', alpha=0.1, edgecolor='orange')
                self.ax.add_patch(circle)
    
    def show(self):
        """显示可视化"""
        if self.tracks_df is None:
            print("❌ 请先加载数据")
            return
            
        self.initialize_plot()
        plt.show()

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='DriveMind HighD 简化演示')
    parser.add_argument('--data_path', default='/home/coder-gw/autodrive/highD-dataset/data',
                       help='highD数据集路径')
    parser.add_argument('--record_id', default='01', help='记录ID')
    parser.add_argument('--max_frames', type=int, default=500, help='最大帧数')
    
    args = parser.parse_args()
    
    print("🚀 启动DriveMind HighD风险可视化演示")
    print(f"   数据路径: {args.data_path}")
    print(f"   记录ID: {args.record_id}")
    print(f"   最大帧数: {args.max_frames}")
    
    # 检查数据路径
    if not os.path.exists(args.data_path):
        print(f"❌ 数据路径不存在: {args.data_path}")
        return
    
    # 创建可视化器
    visualizer = SimpleHighDVisualizer()
    
    # 加载数据
    if not visualizer.load_data(args.data_path, args.record_id, args.max_frames):
        print("❌ 数据加载失败")
        return
    
    print("✅ 数据加载成功，启动可视化界面...")
    print("   使用滑块或按钮控制播放")
    print("   蓝色=小车, 橙色=卡车, 黄色箭头=速度方向")
    print("   红色圆圈=高风险区域")
    
    # 显示可视化
    visualizer.show()

if __name__ == "__main__":
    main()
