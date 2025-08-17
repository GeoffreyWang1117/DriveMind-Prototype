# DriveMind 风险分析可视化系统 - 当前状况文档

## 📅 日期
2025年8月16日

## 🎯 项目概述
DriveMind是一个基于highD数据集的增强风险分析可视化系统，提供Web界面用于实时观看和分析高速公路驾驶场景中的风险事件。

## 📁 项目结构

```
DriveMind/
├── enhanced_risk_analyzer.py          # 增强风险分析核心模块
├── highd_risk_analysis_app.py         # highD数据集集成应用
├── simple_test.py                     # 简单测试脚本
└── visualization/                     # Web可视化系统
    ├── risk_visualization_server.py   # Flask后端服务器
    ├── templates/
    │   └── index.html                 # 主页面模板
    └── static/
        ├── css/
        │   └── style.css              # 界面样式
        ├── js/
        │   ├── app.js                 # 主应用逻辑
        │   ├── visualization.js       # Three.js 3D可视化
        │   ├── charts.js              # Chart.js图表
        │   └── test_threejs.html      # Three.js测试页面
        └── test_threejs.html          # 调试测试页面
```

## 🚀 系统功能

### 1. 核心分析功能
- **增强风险分析器** (`enhanced_risk_analyzer.py`)
  - 连帧事件合并逻辑
  - 分段标签逻辑  
  - NC_Field风险指标计算
  - 多级风险等级判定 (low/moderate/high/critical)
  - 事件检测和推荐动作生成

### 2. 数据集成
- **highD数据集支持** (`highd_risk_analysis_app.py`)
  - 支持60个highD记录 (01-60)
  - 车辆轨迹数据预处理
  - 地图信息提取 (车道标记、道路边界)
  - 车辆元数据分析 (轿车/卡车分类)

### 3. Web可视化系统
- **Flask后端服务器** (`risk_visualization_server.py`)
  - RESTful API接口
  - 数据加载和预处理
  - 实时风险分析
  - 多记录管理

- **现代Web前端**
  - 响应式HTML5界面
  - Three.js 3D车辆可视化
  - Chart.js数据图表
  - 时间控制和动画播放

## 🔧 技术栈

### 后端
- **Python 3.12**
- **Flask** - Web框架
- **pandas** - 数据处理
- **numpy** - 数值计算

### 前端
- **Three.js r128** - 3D可视化
- **Chart.js 3.9** - 数据图表
- **HTML5/CSS3/JavaScript** - 界面开发

### 数据
- **highD数据集** - 德国高速公路真实驾驶数据
- **CSV格式** - 轨迹和元数据存储

## 📊 API接口

### 数据管理
- `GET /api/recordings` - 获取所有记录列表
- `GET /api/recording_info/{id}` - 获取记录详细信息
- `GET /api/map_data/{id}` - 获取地图数据
- `GET /api/load_data?recording={id}&max_frames={n}&max_vehicles={n}` - 加载分析数据

### 可视化数据
- `GET /api/visualization_data` - 获取可视化数据
- `GET /` - 主页面

## 🎮 使用流程

1. **启动服务器**
   ```bash
   cd /home/coder-gw/autodrive/DriveMind/visualization
   /home/coder-gw/anaconda3/bin/conda run -p /home/coder-gw/anaconda3 --no-capture-output python risk_visualization_server.py
   ```

2. **访问界面**
   - URL: http://localhost:8080
   - 选择记录 (01-60)
   - 点击 "🚀 加载记录" 按钮
   - 等待数据处理 (1-2分钟)
   - 观看3D可视化和图表

3. **交互控制**
   - 时间滑块控制播放位置
   - 播放/暂停按钮
   - 速度调节 (0.1x - 3.0x)
   - 事件点击查看详情

## ⚠️ 当前问题

### 1. Three.js加载问题
- **现象**: 3D可视化区域空白，没有显示内容
- **原因**: OrbitControls导入方式问题，CDN加载不稳定
- **状态**: 已添加错误处理和fallback机制
- **修复**: 需要测试不同的Three.js版本和导入方式

### 2. 数据加载流程
- **现象**: 用户选择记录后显示信息，但可视化未启动
- **原因**: 用户需要手动点击"加载记录"按钮触发数据处理
- **状态**: 已改进UI指导和状态提示
- **解决**: 用户操作流程已明确化

### 3. 服务器稳定性
- **现象**: 服务器在文件更改时频繁重启
- **原因**: Flask开发模式的文件监控
- **影响**: 数据处理可能中断
- **建议**: 使用生产模式或禁用文件监控

## 🔄 最近更改 (8月16日)

### 界面改进
- 添加了操作说明面板
- 突出显示"加载记录"按钮
- 改进了3D容器的占位符显示
- 增强了状态指示器

### 错误处理
- Three.js初始化增加try-catch
- OrbitControls加载失败的fallback
- 渲染循环的空值检查

### 用户体验
- 明确的4步操作流程
- 视觉化的加载状态
- 更好的错误信息显示

## 🧪 测试状态

### 已测试功能
- ✅ Flask服务器启动
- ✅ 记录列表加载 (60个记录)
- ✅ 记录信息显示
- ✅ 地图数据显示
- ✅ 数据处理流程
- ✅ API接口响应

### 待测试功能
- ⏳ Three.js 3D可视化渲染
- ⏳ 完整数据加载到可视化
- ⏳ 时间控制和动画播放
- ⏳ 事件检测和显示
- ⏳ Chart.js图表渲染

## 🚨 需要重启的原因

### 1. 环境问题
- conda环境可能有依赖冲突
- Python路径和模块导入问题
- 文件权限和缓存问题

### 2. 浏览器缓存
- JavaScript文件缓存导致更新不生效
- 静态资源版本问题
- Service Worker干扰

### 3. 服务器状态
- Flask开发服务器累积的状态问题
- 内存中的数据缓存
- 文件监控器状态异常

## 🔧 重启后的操作计划

1. **环境重置**
   - 重新配置Python环境
   - 清理临时文件和缓存
   - 验证依赖安装

2. **服务器重启**
   - 使用生产模式启动Flask
   - 禁用自动重载功能
   - 监控服务器日志

3. **浏览器测试**
   - 清除浏览器缓存
   - 使用无痕模式测试
   - 检查开发者工具错误

4. **功能验证**
   - 逐步测试各个模块
   - 记录任何错误信息
   - 确认完整数据流程

## 📝 联系信息
- 项目路径: `/home/coder-gw/autodrive/DriveMind/`
- 服务器地址: `http://localhost:8080`
- 数据集路径: `/home/coder-gw/autodrive/highD-dataset/data`

---
**文档版本**: 1.0  
**最后更新**: 2025年8月16日 00:54 UTC  
**状态**: 等待重启验证
