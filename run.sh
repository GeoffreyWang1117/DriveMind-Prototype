#!/bin/bash

# DriveMind 快速启动脚本
# DriveMind Quick Start Script

echo "=========================================="
echo "    DriveMind 自动驾驶决策框架启动器"
echo "=========================================="

# 检查Python版本
echo "检查Python环境..."
python3 --version
if [ $? -ne 0 ]; then
    echo "❌ Python3 未安装或不在PATH中"
    exit 1
fi

# 检查当前目录
if [ ! -f "main.py" ]; then
    echo "❌ 请在DriveMind项目根目录运行此脚本"
    exit 1
fi

# 检查依赖库
echo "检查Python依赖..."
python3 -c "import pandas, numpy, matplotlib" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "⚠️  缺少必要的Python库，正在安装..."
    pip3 install pandas numpy matplotlib pathlib2 aiofiles
fi

# 检查数据目录
echo "检查数据目录..."
if [ ! -d "../highD-dataset" ] && [ ! -d "../inD-dataset" ] && [ ! -d "../round-dataset" ]; then
    echo "⚠️  未检测到数据集目录，请确保数据集在正确位置："
    echo "   - ../highD-dataset/"
    echo "   - ../inD-dataset/"
    echo "   - ../round-dataset/"
fi

# 创建输出目录
echo "创建输出目录..."
mkdir -p results reports corpus visualizations

# 启动应用
echo "🚀 启动 DriveMind..."
echo ""
python3 main.py

echo ""
echo "=========================================="
echo "          感谢使用 DriveMind!"
echo "=========================================="
