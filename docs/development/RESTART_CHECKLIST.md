# 🔄 重启后操作检查清单

## 📋 重启前准备
- [x] 创建了详细的状况文档 (CURRENT_STATUS.md)
- [x] 创建了启动脚本 (start_visualization.sh) 
- [x] 停止了当前运行的服务器

## 🔧 重启后立即检查

### 1. 环境验证
```bash
# 检查Python环境
/home/coder-gw/anaconda3/bin/conda run -p /home/coder-gw/anaconda3 --no-capture-output python --version

# 检查必需的Python包
/home/coder-gw/anaconda3/bin/conda run -p /home/coder-gw/anaconda3 --no-capture-output python -c "
import flask, pandas, numpy
print('✅ 所有包正常导入')
print(f'Flask: {flask.__version__}')
print(f'Pandas: {pandas.__version__}')
print(f'Numpy: {numpy.__version__}')
"
```

### 2. 文件系统检查
```bash
# 检查项目结构
ls -la /home/coder-gw/autodrive/DriveMind/
ls -la /home/coder-gw/autodrive/DriveMind/visualization/

# 检查数据集
ls -1 /home/coder-gw/autodrive/highD-dataset/data/*_tracks.csv | wc -l
```

### 3. 启动服务器
```bash
cd /home/coder-gw/autodrive/DriveMind/
bash start_visualization.sh
```

### 4. 功能测试步骤

#### 4.1 基础连接测试
- [ ] 访问 http://localhost:8080
- [ ] 检查页面是否正常加载
- [ ] 查看浏览器开发者工具是否有JavaScript错误

#### 4.2 数据加载测试
- [ ] 记录下拉菜单是否显示60个选项
- [ ] 选择记录01，查看记录信息是否显示
- [ ] 查看地图信息是否显示

#### 4.3 Three.js测试
- [ ] 访问 http://localhost:8080/static/test_threejs.html
- [ ] 检查是否显示绿色旋转立方体
- [ ] 查看控制台是否有Three.js相关错误

#### 4.4 完整数据流程测试
- [ ] 选择记录01
- [ ] 点击"🚀 加载记录"按钮
- [ ] 观察服务器控制台的数据处理日志
- [ ] 等待数据处理完成（1-2分钟）
- [ ] 检查3D可视化区域是否显示内容
- [ ] 检查时间控制是否启用
- [ ] 测试播放/暂停功能

## 🐛 常见问题排查

### Three.js加载问题
如果3D可视化仍然空白：
1. 检查CDN连接：访问 https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js
2. 检查OrbitControls：访问 https://threejs.org/examples/js/controls/OrbitControls.js
3. 尝试本地Three.js文件

### 数据加载问题
如果数据加载失败：
1. 检查highD数据集文件权限
2. 检查服务器内存使用情况
3. 查看详细错误日志

### 浏览器缓存问题
如果更新不生效：
1. 强制刷新 (Ctrl+F5)
2. 清除浏览器缓存
3. 使用无痕模式测试

## 📝 测试结果记录

### 环境信息
- Python版本: _______________
- Flask版本: _______________
- 浏览器: _______________

### 功能测试结果
- [ ] 页面加载正常
- [ ] 记录列表加载正常  
- [ ] 记录信息显示正常
- [ ] Three.js测试通过
- [ ] 数据加载正常
- [ ] 3D可视化显示正常
- [ ] 时间控制正常
- [ ] 事件显示正常

### 发现的问题
1. _______________
2. _______________
3. _______________

### 下一步行动
1. _______________
2. _______________
3. _______________

---
**检查时间**: _______________  
**检查人员**: GitHub Copilot  
**状态**: [ ] 通过 [ ] 部分通过 [ ] 失败
