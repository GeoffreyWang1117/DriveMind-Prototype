// DriveMind 风险分析可视化应用主逻辑
class RiskVisualizationApp {
    constructor() {
        this.data = null;
        this.isPlaying = false;
        this.currentTime = 0;
        this.totalTime = 0;
        this.playSpeed = 1.0;
        this.animationId = null;
        
        this.initializeApp();
    }
    
    initializeApp() {
        console.log('🚀 初始化 DriveMind 可视化应用...');
        
        // 初始化UI控件
        this.initializeControls();
        
        // 加载可用记录列表
        this.loadRecordingsList();
        
        // 初始化3D可视化
        if (typeof initializeSimpleVisualization === 'function') {
            initializeSimpleVisualization();
        } else if (typeof initializeVisualization === 'function') {
            initializeVisualization();
        }
        
        // 初始化图表
        if (typeof initializeCharts === 'function') {
            initializeCharts();
        }
        
        console.log('✅ 应用初始化完成');
    }
    
    initializeControls() {
        // 时间滑块
        const timeSlider = document.getElementById('time-slider');
        timeSlider.addEventListener('input', (e) => {
            this.setTime(parseFloat(e.target.value));
        });
        
        // 速度滑块
        const speedSlider = document.getElementById('speed-slider');
        speedSlider.addEventListener('input', (e) => {
            this.playSpeed = parseFloat(e.target.value);
            document.getElementById('speed-display').textContent = `速度: ${this.playSpeed.toFixed(1)}x`;
        });
        
        // 记录选择器
        const recordingSelect = document.getElementById('recording-select');
        recordingSelect.addEventListener('change', async (e) => {
            const recordingId = e.target.value;
            console.log(`选择记录: ${recordingId}`);
            
            if (recordingId) {
                await this.loadRecordingInfo(recordingId);
                await this.loadMapData(recordingId);
            } else {
                this.hideRecordingInfo();
                this.hideMapInfo();
            }
        });
        
        // 加载记录按钮
        const loadBtn = document.getElementById('load-recording-btn');
        if (loadBtn) {
            loadBtn.addEventListener('click', () => {
                this.loadData();
            });
        }
    }
    
    async loadRecordingsList() {
        try {
            this.updateStatus('加载记录列表...');
            
            const response = await fetch('/api/recordings');
            const result = await response.json();
            
            if (result.status === 'success') {
                const select = document.getElementById('recording-select');
                select.innerHTML = '<option value="">选择记录...</option>';
                
                result.recordings.forEach(recording => {
                    const option = document.createElement('option');
                    option.value = recording;
                    option.textContent = `记录 ${recording}`;
                    select.appendChild(option);
                });
                
                this.updateStatus('记录列表加载完成');
            } else {
                throw new Error(result.message);
            }
        } catch (error) {
            console.error('加载记录列表失败:', error);
            this.updateStatus('记录列表加载失败', 'error');
        }
    }
    
    async loadRecordingInfo(recordingId) {
        try {
            const response = await fetch(`/api/recording_info/${recordingId}`);
            const result = await response.json();
            
            if (result.status === 'success') {
                this.displayRecordingInfo(result.info);
            } else {
                throw new Error(result.message);
            }
        } catch (error) {
            console.error('记录信息加载失败:', error);
        }
    }
    
    async loadMapData(recordingId) {
        try {
            const response = await fetch(`/api/map_data/${recordingId}`);
            const result = await response.json();
            
            if (result.status === 'success') {
                this.displayMapInfo(result.map_data);
            } else {
                throw new Error(result.message);
            }
        } catch (error) {
            console.error('地图数据加载失败:', error);
        }
    }
    
    displayRecordingInfo(info) {
        const container = document.getElementById('recording-details');
        const infoPanel = document.getElementById('recording-info');
        
        if (container && infoPanel) {
            container.innerHTML = `
                <div class="info-item">
                    <span class="label">记录ID:</span>
                    <span class="value">${info.recording_id}</span>
                </div>
                <div class="info-item">
                    <span class="label">持续时间:</span>
                    <span class="value">${info.duration?.toFixed(1) || 'N/A'} 秒</span>
                </div>
                <div class="info-item">
                    <span class="label">总车辆数:</span>
                    <span class="value">${info.total_vehicles || 'N/A'}</span>
                </div>
                <div class="info-item">
                    <span class="label">轿车:</span>
                    <span class="value">${info.num_cars || 'N/A'}</span>
                </div>
                <div class="info-item">
                    <span class="label">卡车:</span>
                    <span class="value">${info.num_trucks || 'N/A'}</span>
                </div>
                <div class="info-item">
                    <span class="label">时间:</span>
                    <span class="value">${info.weekday || 'N/A'} ${info.start_time || 'N/A'}</span>
                </div>
                <div class="info-item">
                    <span class="label">换道次数:</span>
                    <span class="value">${info.total_lane_changes || 'N/A'}</span>
                </div>
            `;
            
            infoPanel.style.display = 'block';
        }
    }
    
    displayMapInfo(mapData) {
        const container = document.getElementById('map-details');
        const infoPanel = document.getElementById('map-info');
        
        if (container && infoPanel && mapData) {
            container.innerHTML = `
                <div class="info-item">
                    <span class="label">位置ID:</span>
                    <span class="value">${mapData.location_id}</span>
                </div>
                <div class="info-item">
                    <span class="label">车道数:</span>
                    <span class="value">${mapData.upper_lane_markings?.length || 'N/A'}</span>
                </div>
                <div class="info-item">
                    <span class="label">道路长度:</span>
                    <span class="value">${(mapData.road_bounds?.x_max - mapData.road_bounds?.x_min)?.toFixed(0) || 'N/A'} 米</span>
                </div>
                <div class="info-item">
                    <span class="label">道路宽度:</span>
                    <span class="value">${(mapData.road_bounds?.y_max - mapData.road_bounds?.y_min)?.toFixed(0) || 'N/A'} 米</span>
                </div>
                <div class="info-item">
                    <span class="label">限速:</span>
                    <span class="value">${mapData.speed_limit ? mapData.speed_limit + ' km/h' : '无限制'}</span>
                </div>
            `;
            
            infoPanel.style.display = 'block';
        } else if (infoPanel) {
            infoPanel.style.display = 'none';
        }
    }
    
    hideRecordingInfo() {
        const infoPanel = document.getElementById('recording-info');
        if (infoPanel) {
            infoPanel.style.display = 'none';
        }
    }
    
    hideMapInfo() {
        const infoPanel = document.getElementById('map-info');
        if (infoPanel) {
            infoPanel.style.display = 'none';
        }
    }
    
    async loadData() {
        const recordingSelect = document.getElementById('recording-select');
        const selectedRecording = recordingSelect.value;
        
        console.log('🔍 开始加载数据, 选择的记录:', selectedRecording);
        
        if (!selectedRecording) {
            alert('请先选择一个记录');
            return;
        }
        
        try {
            this.updateStatus('加载数据中...', 'loading');
            console.log('📡 发起加载数据请求...');
            
            // 加载数据
            const loadUrl = `/api/load_data?recording=${selectedRecording}&max_frames=1000&max_vehicles=50`;
            console.log('📡 请求URL:', loadUrl);
            
            const loadResponse = await fetch(loadUrl);
            console.log('📡 加载响应状态:', loadResponse.status);
            
            const loadResult = await loadResponse.json();
            console.log('📡 加载结果:', loadResult);
            
            if (loadResult.status !== 'success') {
                throw new Error(loadResult.message);
            }
            
            this.updateStatus('获取可视化数据...', 'loading');
            console.log('📊 获取可视化数据...');
            
            // 获取可视化数据
            const dataResponse = await fetch('/api/visualization_data');
            console.log('📊 可视化数据响应状态:', dataResponse.status);
            
            const dataResult = await dataResponse.json();
            console.log('📊 可视化数据结果:', dataResult);
            
            if (dataResult.status !== 'success') {
                throw new Error(dataResult.message);
            }
            
            this.data = dataResult.data;
            this.totalTime = this.data.total_duration || this.data.total_time || 0;
            
            console.log('✅ 数据加载成功:', {
                vehicles: this.data.trajectories?.length || 0,
                events: this.data.events?.length || 0,
                totalTime: this.totalTime
            });
            
            // 更新UI
            this.updateUIWithData();
            
            // 更新3D可视化
            if (typeof updateSimpleVisualizationData === 'function') {
                // 隐藏加载占位符
                const placeholder = document.getElementById('loading-placeholder');
                if (placeholder) {
                    placeholder.style.display = 'none';
                }
                
                updateSimpleVisualizationData(this.data);
            } else if (typeof updateVisualizationData === 'function') {
                // 隐藏加载占位符
                const placeholder = document.getElementById('loading-placeholder');
                if (placeholder) {
                    placeholder.style.display = 'none';
                }
                
                updateVisualizationData(this.data);
            }
            
            // 更新图表
            if (typeof updateCharts === 'function') {
                updateCharts(this.data);
            }
            
            const vehicleCount = this.data.recording_info?.vehicles_count || this.data.trajectories?.length || 0;
            const eventCount = this.data.recording_info?.events_count || this.data.events?.length || 0;
            
            this.updateStatus(`数据加载完成 - ${vehicleCount} 车辆, ${eventCount} 事件`, 'success');
            
        } catch (error) {
            console.error('❌ 数据加载失败:', error);
            this.updateStatus('数据加载失败: ' + error.message, 'error');
        }
    }
    
    updateUIWithData() {
        if (!this.data) return;
        
        // 更新时间滑块
        const timeSlider = document.getElementById('time-slider');
        timeSlider.max = this.totalTime;
        timeSlider.disabled = false;
        
        // 更新控制按钮
        document.getElementById('play-btn').disabled = false;
        document.getElementById('reset-btn').disabled = false;
        
        // 更新统计信息
        this.updateStatistics();
        
        // 更新事件列表
        this.updateEventsList();
        
        // 更新时间显示
        this.updateTimeDisplay();
    }
    
    updateStatistics() {
        if (!this.data) return;
        
        const events = this.data.events;
        const criticalEvents = events.filter(e => e.risk_level === 'critical').length;
        
        document.getElementById('total-events').textContent = events.length;
        document.getElementById('critical-events').textContent = criticalEvents;
        document.getElementById('vehicle-count').textContent = this.data.recording_info.vehicles_count;
        document.getElementById('total-duration').textContent = this.formatTime(this.totalTime);
    }
    
    updateEventsList() {
        if (!this.data) return;
        
        const container = document.getElementById('events-list');
        container.innerHTML = '';
        
        if (this.data.events.length === 0) {
            container.innerHTML = '<p class="no-data">未检测到风险事件</p>';
            return;
        }
        
        this.data.events.forEach(event => {
            const eventElement = this.createEventElement(event);
            container.appendChild(eventElement);
        });
    }
    
    createEventElement(event) {
        const div = document.createElement('div');
        div.className = `event-item ${event.risk_level}`;
        div.onclick = () => this.showEventDetails(event);
        
        div.innerHTML = `
            <div class="event-header">
                <span class="event-id">${event.id}</span>
                <span class="event-risk ${event.risk_level}">${event.risk_level}</span>
            </div>
            <div class="event-details">
                <div class="event-time">⏱️ ${this.formatTime(event.start_time)} - ${this.formatTime(event.end_time)}</div>
                <div>🚗 类型: ${event.type.replace(/_/g, ' ')}</div>
                <div>⚡ 建议: ${event.recommended_action}</div>
                <div>📊 置信度: ${(event.confidence * 100).toFixed(1)}%</div>
            </div>
        `;
        
        return div;
    }
    
    showEventDetails(event) {
        const modal = document.getElementById('event-modal');
        const details = document.getElementById('event-details');
        
        details.innerHTML = `
            <div class="event-detail-card">
                <h3>🆔 ${event.id} <span class="event-risk ${event.risk_level}">${event.risk_level.toUpperCase()}</span></h3>
                
                <div class="detail-grid">
                    <div class="detail-item">
                        <strong>事件类型:</strong>
                        <span>${event.type.replace(/_/g, ' ')}</span>
                    </div>
                    
                    <div class="detail-item">
                        <strong>时间范围:</strong>
                        <span>${this.formatTime(event.start_time)} - ${this.formatTime(event.end_time)}</span>
                    </div>
                    
                    <div class="detail-item">
                        <strong>持续时间:</strong>
                        <span>${event.duration.toFixed(2)} 秒</span>
                    </div>
                    
                    <div class="detail-item">
                        <strong>涉及车辆:</strong>
                        <span>${event.vehicles_involved.length} 辆 (${event.vehicles_involved.join(', ')})</span>
                    </div>
                    
                    <div class="detail-item">
                        <strong>最大 NC Field:</strong>
                        <span>${event.max_nc_field.toFixed(4)}</span>
                    </div>
                    
                    ${event.min_ttc ? `
                    <div class="detail-item">
                        <strong>最小 TTC:</strong>
                        <span>${event.min_ttc.toFixed(2)} 秒</span>
                    </div>
                    ` : ''}
                    
                    <div class="detail-item">
                        <strong>建议动作:</strong>
                        <span class="action-${event.recommended_action}">${event.recommended_action}</span>
                    </div>
                    
                    <div class="detail-item">
                        <strong>置信度:</strong>
                        <span>${(event.confidence * 100).toFixed(1)}%</span>
                    </div>
                </div>
                
                <div class="detail-actions">
                    <button onclick="app.jumpToEvent(${event.start_time})">🎯 跳转到事件</button>
                    <button onclick="closeEventModal()">关闭</button>
                </div>
            </div>
        `;
        
        modal.style.display = 'block';
    }
    
    jumpToEvent(time) {
        this.setTime(time);
        closeEventModal();
    }
    
    togglePlayback() {
        if (!this.data) return;
        
        const playBtn = document.getElementById('play-btn');
        
        if (this.isPlaying) {
            this.pause();
            playBtn.textContent = '▶️ 播放';
        } else {
            this.play();
            playBtn.textContent = '⏸️ 暂停';
        }
        
        this.isPlaying = !this.isPlaying;
    }
    
    play() {
        if (this.animationId) return;
        
        const animate = () => {
            if (this.isPlaying && this.currentTime < this.totalTime) {
                this.currentTime += 0.04 * this.playSpeed; // 25fps 步进
                this.setTime(this.currentTime);
                this.animationId = requestAnimationFrame(animate);
            } else {
                this.animationId = null;
                if (this.currentTime >= this.totalTime) {
                    this.isPlaying = false;
                    document.getElementById('play-btn').textContent = '▶️ 播放';
                }
            }
        };
        
        this.animationId = requestAnimationFrame(animate);
    }
    
    pause() {
        if (this.animationId) {
            cancelAnimationFrame(this.animationId);
            this.animationId = null;
        }
    }
    
    resetAnimation() {
        this.pause();
        this.isPlaying = false;
        this.currentTime = 0;
        this.setTime(0);
        document.getElementById('play-btn').textContent = '▶️ 播放';
    }
    
    setTime(time) {
        this.currentTime = Math.max(0, Math.min(time, this.totalTime));
        
        // 更新UI
        document.getElementById('time-slider').value = this.currentTime;
        this.updateTimeDisplay();
        this.updateCurrentInfo();
        
        // 更新3D可视化
        if (typeof updateVisualizationTime === 'function') {
            updateVisualizationTime(this.currentTime);
        }
    }
    
    updateTimeDisplay() {
        const current = this.formatTime(this.currentTime);
        const total = this.formatTime(this.totalTime);
        document.getElementById('time-display').textContent = `${current} / ${total}`;
        document.getElementById('current-time').textContent = `时间: ${current}`;
    }
    
    updateCurrentInfo() {
        if (!this.data) return;
        
        // 计算当前帧
        const currentFrame = Math.floor(this.currentTime * this.data.fps);
        
        // 统计当前活跃车辆
        let activeVehicles = 0;
        Object.values(this.data.trajectories).forEach(trajectory => {
            const hasData = trajectory.some(point => Math.abs(point.timestamp - this.currentTime) < 0.1);
            if (hasData) activeVehicles++;
        });
        
        // 查找当前事件
        const currentEvents = this.data.events.filter(event => 
            this.currentTime >= event.start_time && this.currentTime <= event.end_time
        );
        
        // 获取当前NC Field值
        let currentNCField = 0;
        const timelinePoint = this.data.nc_field_timeline.find(point => 
            Math.abs(point.time - this.currentTime) < 0.02
        );
        if (timelinePoint) {
            currentNCField = timelinePoint.nc_field;
        }
        
        // 更新显示
        document.getElementById('active-vehicles').textContent = `活跃车辆: ${activeVehicles}`;
        document.getElementById('nc-field-value').textContent = `NC Field: ${currentNCField.toFixed(4)}`;
        
        if (currentEvents.length > 0) {
            const eventNames = currentEvents.map(e => e.id).join(', ');
            document.getElementById('current-events').innerHTML = 
                `<span style="color: #FF5722">当前事件: ${eventNames}</span>`;
        } else {
            document.getElementById('current-events').textContent = '当前事件: 无';
        }
    }
    
    formatTime(seconds) {
        const mins = Math.floor(seconds / 60);
        const secs = Math.floor(seconds % 60);
        return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
    }
    
    updateStatus(message, type = 'info') {
        const statusElement = document.getElementById('data-status-text');
        if (statusElement) {
            statusElement.textContent = message;
            
            // 移除之前的类
            statusElement.classList.remove('loading', 'error', 'success');
            
            switch (type) {
                case 'loading':
                    statusElement.classList.add('loading');
                    statusElement.style.color = '#ff9800';
                    break;
                case 'error':
                    statusElement.classList.add('error');
                    statusElement.style.color = '#f44336';
                    break;
                case 'success':
                    statusElement.classList.add('success');
                    statusElement.style.color = '#4caf50';
                    break;
                default:
                    statusElement.style.color = '#333';
                    break;
            }
        }
        
        console.log(`状态: ${message}`);
    }
}

// 全局函数
function loadData() {
    if (window.app) {
        window.app.loadData();
    }
}

function togglePlayback() {
    if (window.app) {
        window.app.togglePlayback();
    }
}

function resetAnimation() {
    if (window.app) {
        window.app.resetAnimation();
    }
}

function closeEventModal() {
    document.getElementById('event-modal').style.display = 'none';
}

// 点击模态框外部关闭
window.onclick = function(event) {
    const modal = document.getElementById('event-modal');
    if (event.target === modal) {
        modal.style.display = 'none';
    }
}

// 初始化应用
document.addEventListener('DOMContentLoaded', function() {
    console.log('🎯 DOM加载完成，启动应用...');
    window.app = new RiskVisualizationApp();
});

// 性能监控
let lastTime = performance.now();
let frameCount = 0;

function updatePerformanceInfo() {
    frameCount++;
    const currentTime = performance.now();
    
    if (currentTime - lastTime >= 1000) {
        const fps = Math.round((frameCount * 1000) / (currentTime - lastTime));
        document.getElementById('performance-info').textContent = `FPS: ${fps}`;
        
        frameCount = 0;
        lastTime = currentTime;
    }
    
    requestAnimationFrame(updatePerformanceInfo);
}

updatePerformanceInfo();
