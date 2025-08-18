#!/usr/bin/env python3
"""
DriveMind 基础演示 - 直接基于highD数据的简单可视化
无需复杂依赖，只使用matplotlib和pandas
"""

import os
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.widgets import Slider, Button
import argparse

class BasicHighDVisualizer:
    """基础highD可视化器 - 最简化版本"""
    
    def __init__(self):
        self.tracks_df = None
        self.tracks_meta_df = None
        self.recording_meta_df = None
        self.current_frame = 1
        self.total_frames = 100
        self.fig = None
        self.ax = None
        self.max_vehicles = 30  # 限制显示车辆数量
        
        print("🎯 初始化基础highD可视化器")
    
    def load_data(self, data_path, record_id="01", max_frames=500):
        """加载highD数据"""
        print(f"📂 加载highD记录 {record_id}...")
        
        try:
            # 构建文件路径
            tracks_file = os.path.join(data_path, f"{record_id}_tracks.csv")
            tracks_meta_file = os.path.join(data_path, f"{record_id}_tracksMeta.csv")
            recording_meta_file = os.path.join(data_path, f"{record_id}_recordingMeta.csv")
            
            # 检查文件是否存在
            missing_files = []
            for file_path in [tracks_file, tracks_meta_file, recording_meta_file]:
                if not os.path.exists(file_path):
                    missing_files.append(file_path)
            
            if missing_files:
                print(f"❌ 以下文件不存在:")
                for file_path in missing_files:
                    print(f"   {file_path}")
                return False
            
            # 加载数据
            print("📊 读取CSV文件...")
            self.tracks_df = pd.read_csv(tracks_file)
            self.tracks_meta_df = pd.read_csv(tracks_meta_file)
            self.recording_meta_df = pd.read_csv(recording_meta_file)
            
            # 获取基本信息
            original_frames = self.tracks_df['frame'].max()
            original_vehicles = self.tracks_df['id'].nunique()
            
            # 限制帧数和车辆数量以提高性能
            self.total_frames = min(original_frames, max_frames)
            self.tracks_df = self.tracks_df[self.tracks_df['frame'] <= self.total_frames]
            
            # 选择活跃的车辆（出现频率高的车辆）
            vehicle_counts = self.tracks_df['id'].value_counts()
            active_vehicles = vehicle_counts.head(self.max_vehicles).index
            self.tracks_df = self.tracks_df[self.tracks_df['id'].isin(active_vehicles)]
            
            self.current_frame = self.tracks_df['frame'].min()
            
            print(f"✅ 数据加载完成:")
            print(f"   原始数据: {original_frames}帧, {original_vehicles}辆车")
            print(f"   显示数据: {self.total_frames}帧, {len(active_vehicles)}辆车")
            print(f"   帧范围: {self.current_frame} - {self.total_frames}")
            
            return True
            
        except Exception as e:
            print(f"❌ 加载数据失败: {e}")
            return False
    
    def get_frame_data(self, frame):
        """获取指定帧的车辆数据"""
        frame_data = self.tracks_df[self.tracks_df['frame'] == frame]
        return frame_data
    
    def get_vehicle_color(self, vehicle_class):
        """根据车辆类别返回颜色"""
        colors = {
            'Car': '#1f77b4',      # 蓝色
            'Truck': '#ff7f0e',    # 橙色
            'Motorcycle': '#2ca02c', # 绿色
            'Bicycle': '#d62728',   # 红色
            'Pedestrian': '#9467bd', # 紫色
        }
        return colors.get(vehicle_class, '#17becf')  # 默认青色
    
    def initialize_plot(self):
        """初始化matplotlib界面"""
        plt.style.use('default')
        self.fig, self.ax = plt.subplots(figsize=(18, 10))
        plt.subplots_adjust(bottom=0.15, left=0.05, right=0.95, top=0.95)
        
        self.ax.set_title('🚗 DriveMind - HighD 交通流可视化演示', fontsize=18, fontweight='bold', pad=20)
        self.ax.set_xlabel('纵向位置 (m)', fontsize=12)
        self.ax.set_ylabel('横向位置 (m)', fontsize=12)
        self.ax.grid(True, alpha=0.3)
        
        # 创建控制组件
        self.create_controls()
        
        # 初始化显示
        self.update_visualization()
        
    def create_controls(self):
        """创建控制组件"""
        # 帧滑块
        ax_slider = plt.axes([0.15, 0.05, 0.5, 0.03])
        self.slider = Slider(ax_slider, '帧', self.current_frame, self.total_frames, 
                           valinit=self.current_frame, valfmt='%d')
        self.slider.on_changed(self.update_frame)
        
        # 控制按钮
        ax_prev10 = plt.axes([0.67, 0.05, 0.04, 0.04])
        ax_prev = plt.axes([0.72, 0.05, 0.04, 0.04])
        ax_next = plt.axes([0.77, 0.05, 0.04, 0.04])
        ax_next10 = plt.axes([0.82, 0.05, 0.04, 0.04])
        ax_play = plt.axes([0.87, 0.05, 0.05, 0.04])
        
        self.btn_prev10 = Button(ax_prev10, '◀◀')
        self.btn_prev = Button(ax_prev, '◀')
        self.btn_next = Button(ax_next, '▶')
        self.btn_next10 = Button(ax_next10, '▶▶')
        self.btn_play = Button(ax_play, 'Play')
        
        self.btn_prev10.on_clicked(lambda x: self.change_frame(-10))
        self.btn_prev.on_clicked(lambda x: self.change_frame(-1))
        self.btn_next.on_clicked(lambda x: self.change_frame(1))
        self.btn_next10.on_clicked(lambda x: self.change_frame(10))
        self.btn_play.on_clicked(self.auto_play)
        
    def update_frame(self, val):
        """更新当前帧"""
        self.current_frame = int(self.slider.val)
        self.update_visualization()
    
    def change_frame(self, delta):
        """改变帧数"""
        new_frame = max(self.tracks_df['frame'].min(), 
                       min(self.total_frames, self.current_frame + delta))
        self.current_frame = new_frame
        self.slider.set_val(new_frame)
    
    def auto_play(self, event):
        """自动播放"""
        start_frame = self.current_frame
        end_frame = min(start_frame + 200, self.total_frames + 1)
        
        for frame in range(start_frame, end_frame, 2):  # 每2帧播放一次，提高流畅度
            if not plt.fignum_exists(self.fig.number):
                break
            self.current_frame = frame
            self.slider.set_val(frame)
            plt.pause(0.08)  # 调整播放速度
    
    def update_visualization(self):
        """更新可视化内容"""
        # 清除之前的内容
        self.ax.clear()
        
        # 重新设置坐标轴
        self.ax.set_xlabel('纵向位置 (m)', fontsize=12)
        self.ax.set_ylabel('横向位置 (m)', fontsize=12)
        self.ax.grid(True, alpha=0.3)
        
        # 获取当前帧数据
        frame_data = self.get_frame_data(self.current_frame)
        
        if frame_data.empty:
            self.ax.text(0.5, 0.5, f'帧 {self.current_frame}: 无车辆数据', 
                        transform=self.ax.transAxes, ha='center', va='center', fontsize=14)
            self.fig.canvas.draw()
            return
        
        # 绘制道路背景
        self.draw_road_background(frame_data)
        
        # 绘制车辆
        vehicle_count = 0
        for _, vehicle in frame_data.iterrows():
            self.draw_vehicle(vehicle)
            vehicle_count += 1
        
        # 添加统计信息
        self.add_info_panel(frame_data, vehicle_count)
        
        # 设置合适的视图范围
        self.set_view_limits(frame_data)
        
        self.fig.canvas.draw()
    
    def draw_road_background(self, frame_data):
        """绘制道路背景"""
        if frame_data.empty:
            return
            
        # 获取坐标范围
        x_range = frame_data['x'].max() - frame_data['x'].min()
        y_range = frame_data['y'].max() - frame_data['y'].min()
        
        # 绘制道路表面（灰色背景）
        road_width = max(y_range + 4, 15)  # 确保道路足够宽
        road_left = frame_data['y'].min() - 2
        road_right = road_left + road_width
        road_start = frame_data['x'].min() - 10
        road_end = frame_data['x'].max() + 10
        
        road_rect = patches.Rectangle((road_start, road_left), road_end - road_start, road_width,
                                    facecolor='#666666', alpha=0.3, zorder=0)
        self.ax.add_patch(road_rect)
        
        # 绘制车道分隔线
        if y_range > 3:  # 多车道
            num_lanes = max(2, int(y_range / 3.5))
            lane_width = road_width / num_lanes
            
            for i in range(1, num_lanes):
                y_pos = road_left + i * lane_width
                self.ax.axhline(y=y_pos, color='white', linestyle='--', 
                              linewidth=1.5, alpha=0.8, zorder=1)
        
        # 绘制道路边界
        self.ax.axhline(y=road_left, color='yellow', linewidth=3, alpha=0.9, zorder=1)
        self.ax.axhline(y=road_right, color='yellow', linewidth=3, alpha=0.9, zorder=1)
    
    def draw_vehicle(self, vehicle):
        """绘制单个车辆"""
        x, y = vehicle['x'], vehicle['y']
        width, height = vehicle['width'], vehicle['height']
        
        # 获取车辆类别和颜色
        vehicle_class = vehicle.get('class', 'Car')
        color = self.get_vehicle_color(vehicle_class)
        
        # 创建车辆矩形
        rect = patches.Rectangle((x - width/2, y - height/2), width, height,
                               linewidth=1.5, edgecolor='white', facecolor=color, 
                               alpha=0.8, zorder=2)
        self.ax.add_patch(rect)
        
        # 添加车辆ID
        self.ax.text(x, y, str(int(vehicle['id'])), 
                    ha='center', va='center', fontsize=8, color='white', 
                    weight='bold', zorder=3)
        
        # 绘制速度向量（如果有速度数据）
        if 'xVelocity' in vehicle and 'yVelocity' in vehicle:
            vx, vy = vehicle['xVelocity'], vehicle['yVelocity']
            speed = np.sqrt(vx**2 + vy**2)
            
            if speed > 2.0:  # 只显示有意义的速度
                # 速度向量的长度比例
                arrow_scale = 0.3
                self.ax.arrow(x, y, vx * arrow_scale, vy * arrow_scale, 
                             head_width=0.8, head_length=0.5, 
                             fc='yellow', ec='orange', alpha=0.9, zorder=3,
                             linewidth=1.5)
                
                # 显示速度数值
                speed_kmh = speed * 3.6
                self.ax.text(x, y - height/2 - 1, f'{speed_kmh:.0f}km/h', 
                           ha='center', va='top', fontsize=7, 
                           color='blue', weight='bold', zorder=3)
    
    def add_info_panel(self, frame_data, vehicle_count):
        """添加信息面板"""
        # 时间和帧信息
        time_sec = self.current_frame / 25.0
        info_text = f"帧: {self.current_frame}/{self.total_frames} | " \
                   f"时间: {time_sec:.1f}s | " \
                   f"车辆: {vehicle_count}"
        
        # 如果有速度数据，计算平均速度
        if 'xVelocity' in frame_data.columns and not frame_data.empty:
            speeds = np.sqrt(frame_data['xVelocity']**2 + frame_data['yVelocity']**2)
            avg_speed_kmh = speeds.mean() * 3.6
            max_speed_kmh = speeds.max() * 3.6
            info_text += f" | 平均速度: {avg_speed_kmh:.1f}km/h | 最高速度: {max_speed_kmh:.1f}km/h"
        
        self.ax.text(0.02, 0.98, info_text, transform=self.ax.transAxes, 
                    bbox=dict(boxstyle="round,pad=0.5", facecolor="lightblue", alpha=0.9),
                    verticalalignment='top', fontsize=11, zorder=5)
        
        # 添加图例
        legend_elements = [
            patches.Patch(color='#1f77b4', label='小汽车'),
            patches.Patch(color='#ff7f0e', label='卡车'),
            patches.Patch(color='#2ca02c', label='摩托车'),
        ]
        self.ax.legend(handles=legend_elements, loc='upper right', 
                      bbox_to_anchor=(0.98, 0.98), fontsize=10, framealpha=0.9)
    
    def set_view_limits(self, frame_data):
        """设置合适的视图范围"""
        if frame_data.empty:
            return
            
        x_min, x_max = frame_data['x'].min() - 15, frame_data['x'].max() + 15
        y_min, y_max = frame_data['y'].min() - 5, frame_data['y'].max() + 5
        
        # 确保最小显示范围
        if x_max - x_min < 50:
            center_x = (x_min + x_max) / 2
            x_min, x_max = center_x - 25, center_x + 25
            
        if y_max - y_min < 15:
            center_y = (y_min + y_max) / 2
            y_min, y_max = center_y - 7.5, center_y + 7.5
        
        self.ax.set_xlim(x_min, x_max)
        self.ax.set_ylim(y_min, y_max)
    
    def show(self):
        """显示可视化"""
        if self.tracks_df is None:
            print("❌ 请先加载数据")
            return
            
        self.initialize_plot()
        plt.show()

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='DriveMind HighD 基础可视化演示')
    parser.add_argument('--data_path', default='/home/coder-gw/autodrive/highD-dataset/data',
                       help='highD数据集路径')
    parser.add_argument('--record_id', default='01', help='记录ID (01-60)')
    parser.add_argument('--max_frames', type=int, default=1000, help='最大显示帧数')
    
    args = parser.parse_args()
    
    print("🚀 启动DriveMind HighD基础可视化演示")
    print("=" * 50)
    print(f"   数据路径: {args.data_path}")
    print(f"   记录ID: {args.record_id}")
    print(f"   最大帧数: {args.max_frames}")
    print("=" * 50)
    
    # 检查数据路径
    if not os.path.exists(args.data_path):
        print(f"❌ 数据路径不存在: {args.data_path}")
        print("   请确保下载了highD数据集并解压到正确位置")
        return
    
    # 创建可视化器
    visualizer = BasicHighDVisualizer()
    
    # 加载数据
    if not visualizer.load_data(args.data_path, args.record_id, args.max_frames):
        print("❌ 数据加载失败")
        print("   请检查记录ID是否正确，以及数据文件是否完整")
        return
    
    print("\n✅ 数据加载成功，启动可视化界面...")
    print("📋 使用说明:")
    print("   • 拖动滑块或使用按钮控制播放")
    print("   • 蓝色=小汽车, 橙色=卡车, 绿色=摩托车")
    print("   • 黄色箭头=车辆运动方向和速度")
    print("   • 白色数字=车辆ID, 蓝色数字=速度(km/h)")
    print("   • 关闭窗口结束演示")
    print("=" * 50)
    
    # 显示可视化
    try:
        visualizer.show()
    except KeyboardInterrupt:
        print("\n👋 演示已结束")
    except Exception as e:
        print(f"\n❌ 运行时错误: {e}")

if __name__ == "__main__":
    main()
