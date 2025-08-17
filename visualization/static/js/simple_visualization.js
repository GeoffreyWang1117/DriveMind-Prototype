// 简化的2D Canvas可视化
class SimpleVisualization {
    constructor() {
        this.canvas = null;
        this.ctx = null;
        this.data = null;
        this.currentFrame = 0;
        this.scale = 1;
        this.offsetX = 0;
        this.offsetY = 0;
        this.animationId = null;
        
        this.vehicleColors = {
            'Car': '#4CAF50',
            'Truck': '#FF9800',
            'default': '#2196F3'
        };
        
        this.riskColors = {
            'low': '#4CAF50',
            'moderate': '#FFC107', 
            'high': '#FF5722',
            'critical': '#D32F2F'
        };
    }
    
    initialize() {
        console.log('🎨 初始化简化2D可视化...');
        
        const container = document.getElementById('three-container');
        if (!container) {
            console.error('❌ 容器未找到');
            return false;
        }
        
        // 清除容器
        container.innerHTML = '';
        
        // 创建Canvas
        this.canvas = document.createElement('canvas');
        this.canvas.width = container.clientWidth || 800;
        this.canvas.height = container.clientHeight || 600;
        this.canvas.style.width = '100%';
        this.canvas.style.height = '100%';
        this.canvas.style.background = '#1a1a2e';
        this.canvas.style.borderRadius = '12px';
        
        container.appendChild(this.canvas);
        
        this.ctx = this.canvas.getContext('2d');
        
        // 添加调试信息
        this.addDebugInfo(container);
        
        // 绘制初始状态
        this.drawWelcomeScreen();
        
        console.log('✅ 2D Canvas 可视化初始化成功');
        return true;
    }
    
    addDebugInfo(container) {
        const debugInfo = document.createElement('div');
        debugInfo.style.cssText = `
            position: absolute;
            top: 10px;
            right: 10px;
            background: rgba(0,0,0,0.8);
            color: white;
            padding: 10px;
            font-family: monospace;
            font-size: 12px;
            border-radius: 5px;
            z-index: 1000;
        `;
        
        debugInfo.innerHTML = `
            <div>渲染器: Canvas 2D ✅</div>
            <div>尺寸: ${this.canvas.width}x${this.canvas.height}</div>
            <div>状态: 就绪 ✅</div>
        `;
        
        container.appendChild(debugInfo);
        this.debugInfo = debugInfo;
    }
    
    drawWelcomeScreen() {
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
        
        // 绘制欢迎信息
        this.ctx.fillStyle = '#ffffff';
        this.ctx.font = '24px Arial';
        this.ctx.textAlign = 'center';
        this.ctx.fillText('DriveMind 风险可视化', this.canvas.width / 2, this.canvas.height / 2 - 50);
        
        this.ctx.font = '16px Arial';
        this.ctx.fillStyle = '#aaaaaa';
        this.ctx.fillText('请加载数据以开始可视化', this.canvas.width / 2, this.canvas.height / 2 - 10);
        
        // 绘制网格
        this.drawGrid();
    }
    
    drawGrid() {
        this.ctx.strokeStyle = 'rgba(255,255,255,0.1)';
        this.ctx.lineWidth = 1;
        
        const gridSize = 50;
        
        // 垂直线
        for (let x = 0; x < this.canvas.width; x += gridSize) {
            this.ctx.beginPath();
            this.ctx.moveTo(x, 0);
            this.ctx.lineTo(x, this.canvas.height);
            this.ctx.stroke();
        }
        
        // 水平线
        for (let y = 0; y < this.canvas.height; y += gridSize) {
            this.ctx.beginPath();
            this.ctx.moveTo(0, y);
            this.ctx.lineTo(this.canvas.width, y);
            this.ctx.stroke();
        }
    }
    
    updateData(visualizationData) {
        console.log('📊 更新可视化数据:', visualizationData);
        this.data = visualizationData;
        this.currentFrame = 0;
        
        if (this.data && this.data.trajectories) {
            console.log(`✅ 数据加载成功: ${this.data.trajectories.length} 车辆轨迹`);
            
            // 计算合适的缩放比例和偏移
            this.calculateViewport();
            
            // 开始动画
            this.startAnimation();
            
            // 更新调试信息
            if (this.debugInfo) {
                this.debugInfo.innerHTML = `
                    <div>渲染器: Canvas 2D ✅</div>
                    <div>尺寸: ${this.canvas.width}x${this.canvas.height}</div>
                    <div>车辆: ${this.data.trajectories.length}</div>
                    <div>事件: ${this.data.events?.length || 0}</div>
                    <div>帧: ${this.currentFrame}/${this.data.total_frames || 0}</div>
                `;
            }
        } else {
            console.error('❌ 无效的数据格式');
        }
    }
    
    calculateViewport() {
        if (!this.data || !this.data.bounds) return;
        
        const bounds = this.data.bounds;
        const margin = 50;
        
        const scaleX = (this.canvas.width - margin * 2) / (bounds.x_max - bounds.x_min);
        const scaleY = (this.canvas.height - margin * 2) / (bounds.y_max - bounds.y_min);
        
        this.scale = Math.min(scaleX, scaleY) * 0.8; // 留一些边距
        
        this.offsetX = margin - bounds.x_min * this.scale + (this.canvas.width - (bounds.x_max - bounds.x_min) * this.scale) / 2;
        this.offsetY = margin - bounds.y_min * this.scale + (this.canvas.height - (bounds.y_max - bounds.y_min) * this.scale) / 2;
        
        console.log('📐 视口计算:', { scale: this.scale, offsetX: this.offsetX, offsetY: this.offsetY });
    }
    
    startAnimation() {
        if (this.animationId) {
            cancelAnimationFrame(this.animationId);
        }
        
        const animate = () => {
            this.render();
            this.animationId = requestAnimationFrame(animate);
        };
        
        animate();
        console.log('🎬 动画开始');
    }
    
    render() {
        if (!this.data) return;
        
        // 清除画布
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
        
        // 绘制背景网格
        this.drawGrid();
        
        // 绘制道路
        this.drawRoad();
        
        // 绘制车辆
        this.drawVehicles();
        
        // 绘制风险区域  
        this.drawRiskAreas();
        
        // 绘制UI信息
        this.drawUI();
        
        // 更新帧
        this.currentFrame = (this.currentFrame + 1) % (this.data.total_frames || 100);
    }
    
    drawRoad() {
        if (!this.data.map_data) return;
        
        this.ctx.strokeStyle = '#ffffff';
        this.ctx.lineWidth = 2;
        
        // 绘制车道线（简化版）
        const laneWidth = 3.5 * this.scale; // 3.5米车道宽度
        const roadCenter = this.canvas.height / 2;
        
        for (let i = -2; i <= 2; i++) {
            this.ctx.beginPath();
            this.ctx.moveTo(0, roadCenter + i * laneWidth);
            this.ctx.lineTo(this.canvas.width, roadCenter + i * laneWidth);
            this.ctx.stroke();
        }
    }
    
    drawVehicles() {
        if (!this.data.trajectories) return;
        
        this.data.trajectories.forEach(trajectory => {
            if (trajectory.frames && trajectory.frames[this.currentFrame]) {
                const frame = trajectory.frames[this.currentFrame];
                this.drawVehicle(frame, trajectory.vehicle_class);
            }
        });
    }
    
    drawVehicle(frame, vehicleClass) {
        const x = frame.x * this.scale + this.offsetX;
        const y = frame.y * this.scale + this.offsetY;
        const width = frame.width * this.scale;
        const height = frame.height * this.scale;
        
        // 绘制车辆矩形
        this.ctx.fillStyle = this.vehicleColors[vehicleClass] || this.vehicleColors.default;
        this.ctx.fillRect(x - width/2, y - height/2, width, height);
        
        // 绘制车辆轮廓
        this.ctx.strokeStyle = '#ffffff';
        this.ctx.lineWidth = 1;
        this.ctx.strokeRect(x - width/2, y - height/2, width, height);
        
        // 绘制速度指示器
        const velocity = Math.sqrt(frame.x_velocity**2 + frame.y_velocity**2);
        if (velocity > 0.1) {
            this.ctx.strokeStyle = '#ffff00';
            this.ctx.lineWidth = 2;
            this.ctx.beginPath();
            this.ctx.moveTo(x, y);
            this.ctx.lineTo(x + frame.x_velocity * 2, y + frame.y_velocity * 2);
            this.ctx.stroke();
        }
    }
    
    drawRiskAreas() {
        if (!this.data.events) return;
        
        this.data.events.forEach(event => {
            if (this.currentFrame >= event.start_frame && this.currentFrame <= event.end_frame) {
                // 绘制风险区域
                this.ctx.fillStyle = this.riskColors[event.risk_level] || this.riskColors.low;
                this.ctx.globalAlpha = 0.3;
                
                const x = event.center_x * this.scale + this.offsetX;
                const y = event.center_y * this.scale + this.offsetY;
                const radius = 30; // 固定半径
                
                this.ctx.beginPath();
                this.ctx.arc(x, y, radius, 0, Math.PI * 2);
                this.ctx.fill();
                
                this.ctx.globalAlpha = 1.0;
            }
        });
    }
    
    drawUI() {
        // 绘制时间信息
        this.ctx.fillStyle = '#ffffff';
        this.ctx.font = '14px Arial';
        this.ctx.textAlign = 'left';
        this.ctx.fillText(`帧: ${this.currentFrame}/${this.data.total_frames || 0}`, 10, 30);
        
        const time = this.currentFrame / 25.0; // 25fps
        this.ctx.fillText(`时间: ${time.toFixed(2)}s`, 10, 50);
    }
    
    setFrame(frame) {
        this.currentFrame = Math.max(0, Math.min(frame, (this.data?.total_frames || 100) - 1));
    }
}

// 全局实例
let simpleViz = null;

// 初始化函数
function initializeSimpleVisualization() {
    simpleViz = new SimpleVisualization();
    return simpleViz.initialize();
}

// 更新数据函数
function updateSimpleVisualizationData(data) {
    if (simpleViz) {
        simpleViz.updateData(data);
    }
}

// 设置时间函数
function updateSimpleVisualizationTime(time) {
    if (simpleViz && simpleViz.data) {
        const frame = Math.floor(time * 25); // 25fps
        simpleViz.setFrame(frame);
    }
}

// 导出函数
window.initializeSimpleVisualization = initializeSimpleVisualization;
window.updateSimpleVisualizationData = updateSimpleVisualizationData;
window.updateSimpleVisualizationTime = updateSimpleVisualizationTime;
