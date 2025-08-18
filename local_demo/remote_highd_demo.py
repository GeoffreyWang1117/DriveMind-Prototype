#!/usr/bin/env python3
"""
DriveMind 远程演示版本 - 支持图片保存和远程可视化
适用于远程开发环境，可以保存图片文件到本地查看
"""

import os
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')  # 使用非交互式后端
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.widgets import Slider, Button
import argparse

class RemoteHighDVisualizer:
    """远程highD可视化器 - 支持图片保存"""
    
    def __init__(self, output_dir="visualization_output"):
        self.tracks_df = None
        self.tracks_meta_df = None
        self.recording_meta_df = None
        self.current_frame = 1
        self.total_frames = 100
        self.output_dir = output_dir
        self.max_vehicles = 30
        
        # 创建输出目录
        os.makedirs(output_dir, exist_ok=True)
        
        print(f"🎯 初始化远程highD可视化器")
        print(f"📁 输出目录: {output_dir}")
    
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
            
            # 选择活跃的车辆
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
            'Car': '#1f77b4',
            'Truck': '#ff7f0e',
            'Motorcycle': '#2ca02c',
            'Bicycle': '#d62728',
            'Pedestrian': '#9467bd',
        }
        return colors.get(vehicle_class, '#17becf')
    
    def create_single_frame_plot(self, frame):
        """创建单帧可视化图片"""
        fig, ax = plt.subplots(figsize=(16, 8))
        
        # 获取当前帧数据
        frame_data = self.get_frame_data(frame)
        
        if frame_data.empty:
            ax.text(0.5, 0.5, f'Frame {frame}: No vehicle data', 
                   transform=ax.transAxes, ha='center', va='center', fontsize=14)
            plt.title(f'DriveMind - HighD Demo (Frame {frame})')
            return fig, ax
        
        # 绘制道路背景
        self.draw_road_background(ax, frame_data)
        
        # 绘制车辆
        vehicle_count = 0
        for _, vehicle in frame_data.iterrows():
            self.draw_vehicle(ax, vehicle)
            vehicle_count += 1
        
        # 添加信息
        self.add_info_panel(ax, frame_data, vehicle_count, frame)
        
        # 设置视图范围
        self.set_view_limits(ax, frame_data)
        
        # 设置标题和标签
        ax.set_title(f'🚗 DriveMind - HighD Traffic Visualization (Frame {frame})', 
                    fontsize=16, fontweight='bold', pad=20)
        ax.set_xlabel('Longitudinal Position (m)', fontsize=12)
        ax.set_ylabel('Lateral Position (m)', fontsize=12)
        ax.grid(True, alpha=0.3)
        
        return fig, ax
    
    def draw_road_background(self, ax, frame_data):
        """绘制道路背景"""
        if frame_data.empty:
            return
            
        # 获取坐标范围
        x_range = frame_data['x'].max() - frame_data['x'].min()
        y_range = frame_data['y'].max() - frame_data['y'].min()
        
        # 绘制道路表面
        road_width = max(y_range + 4, 15)
        road_left = frame_data['y'].min() - 2
        road_right = road_left + road_width
        road_start = frame_data['x'].min() - 10
        road_end = frame_data['x'].max() + 10
        
        road_rect = patches.Rectangle((road_start, road_left), road_end - road_start, road_width,
                                    facecolor='#666666', alpha=0.3, zorder=0)
        ax.add_patch(road_rect)
        
        # 绘制车道分隔线
        if y_range > 3:
            num_lanes = max(2, int(y_range / 3.5))
            lane_width = road_width / num_lanes
            
            for i in range(1, num_lanes):
                y_pos = road_left + i * lane_width
                ax.axhline(y=y_pos, color='white', linestyle='--', 
                          linewidth=1.5, alpha=0.8, zorder=1)
        
        # 绘制道路边界
        ax.axhline(y=road_left, color='yellow', linewidth=3, alpha=0.9, zorder=1)
        ax.axhline(y=road_right, color='yellow', linewidth=3, alpha=0.9, zorder=1)
    
    def draw_vehicle(self, ax, vehicle):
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
        ax.add_patch(rect)
        
        # 添加车辆ID
        ax.text(x, y, str(int(vehicle['id'])), 
               ha='center', va='center', fontsize=8, color='white', 
               weight='bold', zorder=3)
        
        # 绘制速度向量
        if 'xVelocity' in vehicle and 'yVelocity' in vehicle:
            vx, vy = vehicle['xVelocity'], vehicle['yVelocity']
            speed = np.sqrt(vx**2 + vy**2)
            
            if speed > 2.0:
                arrow_scale = 0.3
                ax.arrow(x, y, vx * arrow_scale, vy * arrow_scale, 
                        head_width=0.8, head_length=0.5, 
                        fc='yellow', ec='orange', alpha=0.9, zorder=3,
                        linewidth=1.5)
                
                # 显示速度数值
                speed_kmh = speed * 3.6
                ax.text(x, y - height/2 - 1, f'{speed_kmh:.0f}km/h', 
                       ha='center', va='top', fontsize=7, 
                       color='blue', weight='bold', zorder=3)
    
    def add_info_panel(self, ax, frame_data, vehicle_count, frame):
        """添加信息面板"""
        # 时间和帧信息
        time_sec = frame / 25.0
        info_text = f"Frame: {frame}/{self.total_frames} | " \
                   f"Time: {time_sec:.1f}s | " \
                   f"Vehicles: {vehicle_count}"
        
        # 速度统计
        if 'xVelocity' in frame_data.columns and not frame_data.empty:
            speeds = np.sqrt(frame_data['xVelocity']**2 + frame_data['yVelocity']**2)
            avg_speed_kmh = speeds.mean() * 3.6
            max_speed_kmh = speeds.max() * 3.6
            info_text += f" | Avg Speed: {avg_speed_kmh:.1f}km/h | Max Speed: {max_speed_kmh:.1f}km/h"
        
        ax.text(0.02, 0.98, info_text, transform=ax.transAxes, 
               bbox=dict(boxstyle="round,pad=0.5", facecolor="lightblue", alpha=0.9),
               verticalalignment='top', fontsize=11, zorder=5)
        
        # 添加图例
        legend_elements = [
            patches.Patch(color='#1f77b4', label='Car'),
            patches.Patch(color='#ff7f0e', label='Truck'),
            patches.Patch(color='#2ca02c', label='Motorcycle'),
        ]
        ax.legend(handles=legend_elements, loc='upper right', 
                 bbox_to_anchor=(0.98, 0.98), fontsize=10, framealpha=0.9)
    
    def set_view_limits(self, ax, frame_data):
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
        
        ax.set_xlim(x_min, x_max)
        ax.set_ylim(y_min, y_max)
    
    def generate_sample_frames(self, num_samples=10):
        """生成样本帧图片"""
        if self.tracks_df is None:
            print("❌ 请先加载数据")
            return
        
        print(f"🖼️  开始生成 {num_samples} 个样本帧...")
        
        # 选择均匀分布的帧
        frame_step = max(1, (self.total_frames - self.current_frame) // num_samples)
        sample_frames = range(self.current_frame, self.total_frames + 1, frame_step)[:num_samples]
        
        for i, frame in enumerate(sample_frames):
            print(f"   生成帧 {frame} ({i+1}/{num_samples})...")
            
            fig, ax = self.create_single_frame_plot(frame)
            
            # 保存图片
            output_path = os.path.join(self.output_dir, f'frame_{frame:06d}.png')
            plt.savefig(output_path, dpi=300, bbox_inches='tight', 
                       facecolor='white', edgecolor='none')
            plt.close(fig)
            
            print(f"     ✅ 保存到: {output_path}")
        
        print(f"🎉 完成！生成了 {len(sample_frames)} 张图片")
        print(f"📂 输出目录: {os.path.abspath(self.output_dir)}")
    
    def generate_animation_frames(self, start_frame=None, end_frame=None, step=5):
        """生成动画帧序列"""
        if self.tracks_df is None:
            print("❌ 请先加载数据")
            return
        
        start_frame = start_frame or self.current_frame
        end_frame = end_frame or min(self.current_frame + 100, self.total_frames)
        
        print(f"🎬 生成动画帧序列: {start_frame} - {end_frame} (步长: {step})")
        
        frame_list = range(start_frame, end_frame + 1, step)
        
        for i, frame in enumerate(frame_list):
            print(f"   生成帧 {frame} ({i+1}/{len(frame_list)})...")
            
            fig, ax = self.create_single_frame_plot(frame)
            
            # 保存动画帧
            output_path = os.path.join(self.output_dir, f'anim_frame_{i:04d}.png')
            plt.savefig(output_path, dpi=150, bbox_inches='tight')
            plt.close(fig)
        
        print(f"🎉 动画帧生成完成！共 {len(frame_list)} 帧")
        print(f"💡 可以使用ffmpeg制作视频:")
        print(f"   cd {self.output_dir}")
        print(f"   ffmpeg -r 10 -i anim_frame_%04d.png -c:v libx264 -pix_fmt yuv420p animation.mp4")

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='DriveMind HighD 远程可视化演示')
    parser.add_argument('--data_path', default='/home/coder-gw/autodrive/highD-dataset/data',
                       help='highD数据集路径')
    parser.add_argument('--record_id', default='01', help='记录ID (01-60)')
    parser.add_argument('--max_frames', type=int, default=1000, help='最大显示帧数')
    parser.add_argument('--output_dir', default='visualization_output', help='输出目录')
    parser.add_argument('--mode', choices=['samples', 'animation'], default='samples',
                       help='生成模式: samples=样本帧, animation=动画序列')
    parser.add_argument('--num_samples', type=int, default=10, help='样本帧数量')
    parser.add_argument('--start_frame', type=int, help='动画开始帧')
    parser.add_argument('--end_frame', type=int, help='动画结束帧')
    parser.add_argument('--step', type=int, default=5, help='动画帧步长')
    
    args = parser.parse_args()
    
    print("🚀 启动DriveMind HighD远程可视化演示")
    print("=" * 60)
    print(f"   数据路径: {args.data_path}")
    print(f"   记录ID: {args.record_id}")
    print(f"   输出目录: {args.output_dir}")
    print(f"   生成模式: {args.mode}")
    print("=" * 60)
    
    # 检查数据路径
    if not os.path.exists(args.data_path):
        print(f"❌ 数据路径不存在: {args.data_path}")
        return
    
    # 创建可视化器
    visualizer = RemoteHighDVisualizer(args.output_dir)
    
    # 加载数据
    if not visualizer.load_data(args.data_path, args.record_id, args.max_frames):
        print("❌ 数据加载失败")
        return
    
    # 根据模式生成可视化
    if args.mode == 'samples':
        visualizer.generate_sample_frames(args.num_samples)
    elif args.mode == 'animation':
        visualizer.generate_animation_frames(args.start_frame, args.end_frame, args.step)
    
    print("\n✅ 远程可视化生成完成！")
    print("📋 下一步:")
    print("   1. 下载生成的图片到Windows本地")
    print("   2. 使用图片查看器浏览结果")
    print("   3. 如果是动画序列，可以制作成视频")

if __name__ == "__main__":
    main()
