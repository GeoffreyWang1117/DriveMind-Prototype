#!/bin/bash

# DriveMind 可视化系统启动脚本
# 使用方法: bash start_visualization.sh

echo "🎯 DriveMind 可视化系统启动脚本"
echo "=================================="

# 检查当前目录
CURRENT_DIR=$(pwd)
EXPECTED_DIR="/home/coder-gw/autodrive/DriveMind/visualization"

if [ "$CURRENT_DIR" != "$EXPECTED_DIR" ]; then
    echo "📂 切换到可视化目录..."
    cd "$EXPECTED_DIR" || {
        echo "❌ 无法找到可视化目录: $EXPECTED_DIR"
        exit 1
    }
fi

echo "📁 当前目录: $(pwd)"

# 检查必需文件
echo "🔍 检查必需文件..."
FILES=(
    "risk_visualization_server.py"
    "templates/index.html"
    "static/css/style.css"
    "static/js/app.js"
    "static/js/visualization.js"
    "static/js/charts.js"
)

for file in "${FILES[@]}"; do
    if [ -f "$file" ]; then
        echo "✅ $file"
    else
        echo "❌ 缺失文件: $file"
        exit 1
    fi
done

# 检查数据集
echo "🗃️ 检查highD数据集..."
HIGHD_PATH="/home/coder-gw/autodrive/highD-dataset/data"
if [ -d "$HIGHD_PATH" ]; then
    RECORD_COUNT=$(ls -1 ${HIGHD_PATH}/*_tracks.csv 2>/dev/null | wc -l)
    echo "✅ highD数据集找到，包含 $RECORD_COUNT 个记录"
else
    echo "❌ highD数据集未找到: $HIGHD_PATH"
fi

# 配置Python环境
echo "🐍 配置Python环境..."
PYTHON_CMD="/home/coder-gw/anaconda3/bin/conda run -p /home/coder-gw/anaconda3 --no-capture-output python"

# 检查Python依赖
echo "📦 检查Python依赖..."
$PYTHON_CMD -c "
import sys
required_packages = ['flask', 'pandas', 'numpy']
missing_packages = []

for package in required_packages:
    try:
        __import__(package)
        print(f'✅ {package}')
    except ImportError:
        missing_packages.append(package)
        print(f'❌ {package}')

if missing_packages:
    print(f'缺失包: {missing_packages}')
    sys.exit(1)
else:
    print('所有依赖已安装')
"

if [ $? -ne 0 ]; then
    echo "❌ Python依赖检查失败"
    exit 1
fi

# 清理旧进程
echo "🧹 清理旧进程..."
pkill -f "risk_visualization_server.py" 2>/dev/null || true
sleep 2

# 启动服务器
echo "🚀 启动Flask服务器..."
echo "   访问地址: http://localhost:8080"
echo "   按 Ctrl+C 停止服务器"
echo ""

# 使用生产模式启动，禁用自动重载
FLASK_ENV=production $PYTHON_CMD risk_visualization_server.py

echo ""
echo "👋 服务器已停止"
