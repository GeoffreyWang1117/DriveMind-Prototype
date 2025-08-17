"""
高性能本地推理系统 - 消息队列与数据结构优化
High-Performance Local Inference System with Message Queue
"""

import asyncio
import time
import uuid
from collections import deque
from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List, Callable, Union
from enum import Enum
import threading
import queue
import json
import logging
from concurrent.futures import ThreadPoolExecutor
import numpy as np

class MessagePriority(Enum):
    """消息优先级"""
    EMERGENCY = 0    # 紧急情况（碰撞预警）
    HIGH = 1        # 高优先级（决策关键）
    NORMAL = 2      # 正常优先级（常规分析）
    LOW = 3         # 低优先级（后台处理）

class MessageType(Enum):
    """消息类型"""
    SCENARIO_ANALYSIS = "scenario_analysis"
    RISK_ASSESSMENT = "risk_assessment"
    DECISION_MAKING = "decision_making"
    BATCH_PROCESSING = "batch_processing"
    STATUS_QUERY = "status_query"

@dataclass
class InferenceMessage:
    """推理消息数据结构"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    type: MessageType = MessageType.SCENARIO_ANALYSIS
    priority: MessagePriority = MessagePriority.NORMAL
    data: Dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)
    timeout: float = 30.0  # 超时时间（秒）
    callback: Optional[Callable] = None
    
    def __lt__(self, other):
        """优先级比较 - 用于优先队列"""
        if self.priority.value != other.priority.value:
            return self.priority.value < other.priority.value
        return self.timestamp < other.timestamp

@dataclass
class InferenceResult:
    """推理结果数据结构"""
    message_id: str
    success: bool
    result: Dict[str, Any]
    processing_time: float
    timestamp: float = field(default_factory=time.time)
    error: Optional[str] = None

class CircularBuffer:
    """高效循环缓冲区 - 用于历史数据存储"""
    
    def __init__(self, capacity: int):
        self.capacity = capacity
        self.buffer = np.zeros(capacity, dtype=object)
        self.head = 0
        self.size = 0
        self.lock = threading.RLock()
    
    def push(self, item: Any) -> None:
        """添加项目到缓冲区"""
        with self.lock:
            self.buffer[self.head] = item
            self.head = (self.head + 1) % self.capacity
            if self.size < self.capacity:
                self.size += 1
    
    def get_recent(self, n: int) -> List[Any]:
        """获取最近的n个项目"""
        with self.lock:
            if n >= self.size:
                return self.get_all()
            
            recent = []
            start = (self.head - n) % self.capacity
            for i in range(n):
                idx = (start + i) % self.capacity
                recent.append(self.buffer[idx])
            return recent
    
    def get_all(self) -> List[Any]:
        """获取所有项目"""
        with self.lock:
            if self.size == 0:
                return []
            
            all_items = []
            start = (self.head - self.size) % self.capacity
            for i in range(self.size):
                idx = (start + i) % self.capacity
                all_items.append(self.buffer[idx])
            return all_items

class LRUCache:
    """LRU缓存 - 用于推理结果缓存"""
    
    def __init__(self, capacity: int):
        self.capacity = capacity
        self.cache = {}
        self.access_order = deque()
        self.lock = threading.RLock()
    
    def get(self, key: str) -> Optional[Any]:
        """获取缓存项"""
        with self.lock:
            if key in self.cache:
                # 更新访问顺序
                self.access_order.remove(key)
                self.access_order.append(key)
                return self.cache[key]
            return None
    
    def put(self, key: str, value: Any) -> None:
        """添加缓存项"""
        with self.lock:
            if key in self.cache:
                # 更新现有项
                self.access_order.remove(key)
                self.access_order.append(key)
                self.cache[key] = value
            else:
                # 添加新项
                if len(self.cache) >= self.capacity:
                    # 移除最久未使用的项
                    oldest = self.access_order.popleft()
                    del self.cache[oldest]
                
                self.cache[key] = value
                self.access_order.append(key)

class PerformanceMonitor:
    """性能监控器"""
    
    def __init__(self, window_size: int = 100):
        self.window_size = window_size
        self.processing_times = CircularBuffer(window_size)
        self.message_counts = {"total": 0, "success": 0, "error": 0}
        self.lock = threading.RLock()
    
    def record_processing_time(self, processing_time: float) -> None:
        """记录处理时间"""
        with self.lock:
            self.processing_times.push(processing_time)
    
    def record_message(self, success: bool) -> None:
        """记录消息处理结果"""
        with self.lock:
            self.message_counts["total"] += 1
            if success:
                self.message_counts["success"] += 1
            else:
                self.message_counts["error"] += 1
    
    def get_stats(self) -> Dict[str, Any]:
        """获取性能统计"""
        with self.lock:
            times = [t for t in self.processing_times.get_all() if t is not None]
            
            if times:
                avg_time = np.mean(times)
                min_time = np.min(times)
                max_time = np.max(times)
                p95_time = np.percentile(times, 95)
            else:
                avg_time = min_time = max_time = p95_time = 0
            
            success_rate = (
                self.message_counts["success"] / max(self.message_counts["total"], 1)
            ) * 100
            
            return {
                "avg_processing_time": avg_time,
                "min_processing_time": min_time,
                "max_processing_time": max_time,
                "p95_processing_time": p95_time,
                "total_messages": self.message_counts["total"],
                "success_rate": success_rate,
                "error_count": self.message_counts["error"]
            }

class HighPerformanceInferenceEngine:
    """高性能推理引擎"""
    
    def __init__(self, 
                 max_workers: int = 4,
                 queue_size: int = 1000,
                 cache_size: int = 500,
                 history_size: int = 1000):
        
        # 核心配置
        self.max_workers = max_workers
        self.queue_size = queue_size
        
        # 消息队列 (优先队列)
        self.message_queue = asyncio.PriorityQueue(maxsize=queue_size)
        self.result_store = {}  # 结果存储
        
        # 高效数据结构
        self.cache = LRUCache(cache_size)
        self.history = CircularBuffer(history_size)
        self.monitor = PerformanceMonitor()
        
        # 线程池
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        
        # 控制标志
        self.running = False
        self.worker_tasks = []
        
        # 日志
        self.logger = logging.getLogger(__name__)
        
        print(f"🚀 高性能推理引擎初始化:")
        print(f"   最大工作线程: {max_workers}")
        print(f"   队列容量: {queue_size}")
        print(f"   缓存大小: {cache_size}")
        print(f"   历史记录: {history_size}")
    
    async def start(self) -> None:
        """启动推理引擎"""
        if self.running:
            return
        
        self.running = True
        
        # 启动工作线程
        for i in range(self.max_workers):
            task = asyncio.create_task(self._worker(f"worker-{i}"))
            self.worker_tasks.append(task)
        
        print(f"✅ 推理引擎已启动，{self.max_workers} 个工作线程运行中")
    
    async def stop(self) -> None:
        """停止推理引擎"""
        if not self.running:
            return
        
        self.running = False
        
        # 等待所有工作线程完成
        for task in self.worker_tasks:
            task.cancel()
        
        await asyncio.gather(*self.worker_tasks, return_exceptions=True)
        self.worker_tasks.clear()
        
        # 关闭线程池
        self.executor.shutdown(wait=True)
        
        print("🛑 推理引擎已停止")
    
    async def submit_message(self, 
                           message_type: MessageType,
                           data: Dict[str, Any],
                           priority: MessagePriority = MessagePriority.NORMAL,
                           timeout: float = 30.0) -> str:
        """提交推理消息"""
        
        message = InferenceMessage(
            type=message_type,
            priority=priority,
            data=data,
            timeout=timeout
        )
        
        try:
            await self.message_queue.put(message)
            self.logger.info(f"消息提交成功: {message.id} (类型: {message_type.value})")
            return message.id
        except asyncio.QueueFull:
            self.logger.error("消息队列已满，消息提交失败")
            raise RuntimeError("推理引擎队列已满")
    
    async def get_result(self, message_id: str, timeout: float = 30.0) -> Optional[InferenceResult]:
        """获取推理结果"""
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            if message_id in self.result_store:
                result = self.result_store.pop(message_id)
                return result
            
            await asyncio.sleep(0.1)  # 100ms轮询间隔
        
        return None  # 超时
    
    async def submit_and_wait(self,
                            message_type: MessageType,
                            data: Dict[str, Any],
                            priority: MessagePriority = MessagePriority.NORMAL,
                            timeout: float = 30.0) -> Optional[InferenceResult]:
        """提交消息并等待结果"""
        message_id = await self.submit_message(message_type, data, priority, timeout)
        return await self.get_result(message_id, timeout)
    
    def _generate_cache_key(self, message: InferenceMessage) -> str:
        """生成缓存键"""
        # 基于消息类型和关键数据生成缓存键
        key_data = {
            "type": message.type.value,
            "data_hash": hash(json.dumps(message.data, sort_keys=True))
        }
        return json.dumps(key_data, sort_keys=True)
    
    async def _worker(self, worker_name: str) -> None:
        """工作线程处理消息"""
        self.logger.info(f"工作线程 {worker_name} 已启动")
        
        while self.running:
            try:
                # 获取消息 (带超时)
                message = await asyncio.wait_for(
                    self.message_queue.get(), 
                    timeout=1.0
                )
                
                # 检查消息是否超时
                if time.time() - message.timestamp > message.timeout:
                    self.logger.warning(f"消息 {message.id} 已超时，跳过处理")
                    continue
                
                # 处理消息
                start_time = time.time()
                result = await self._process_message(message)
                processing_time = time.time() - start_time
                
                # 记录性能
                self.monitor.record_processing_time(processing_time)
                self.monitor.record_message(result.success)
                
                # 存储结果
                self.result_store[message.id] = result
                
                # 清理过期结果 (每处理100个消息清理一次)
                if len(self.result_store) % 100 == 0:
                    await self._cleanup_results()
                
                self.logger.debug(f"消息 {message.id} 处理完成 (耗时: {processing_time:.3f}s)")
                
            except asyncio.TimeoutError:
                # 正常的超时，继续循环
                continue
            except Exception as e:
                self.logger.error(f"工作线程 {worker_name} 处理异常: {e}")
        
        self.logger.info(f"工作线程 {worker_name} 已停止")
    
    async def _process_message(self, message: InferenceMessage) -> InferenceResult:
        """处理单个消息"""
        try:
            # 检查缓存
            cache_key = self._generate_cache_key(message)
            cached_result = self.cache.get(cache_key)
            
            if cached_result is not None:
                self.logger.debug(f"使用缓存结果: {message.id}")
                return InferenceResult(
                    message_id=message.id,
                    success=True,
                    result=cached_result,
                    processing_time=0.001  # 缓存命中很快
                )
            
            # 实际处理
            start_time = time.time()
            result_data = await self._execute_inference(message)
            processing_time = time.time() - start_time
            
            # 缓存结果
            self.cache.put(cache_key, result_data)
            
            # 记录历史
            self.history.push({
                "message_id": message.id,
                "type": message.type.value,
                "processing_time": processing_time,
                "timestamp": time.time()
            })
            
            return InferenceResult(
                message_id=message.id,
                success=True,
                result=result_data,
                processing_time=processing_time
            )
            
        except Exception as e:
            self.logger.error(f"消息处理失败 {message.id}: {e}")
            return InferenceResult(
                message_id=message.id,
                success=False,
                result={},
                processing_time=0,
                error=str(e)
            )
    
    async def _execute_inference(self, message: InferenceMessage) -> Dict[str, Any]:
        """执行具体的推理任务"""
        
        if message.type == MessageType.SCENARIO_ANALYSIS:
            return await self._analyze_scenario(message.data)
        elif message.type == MessageType.RISK_ASSESSMENT:
            return await self._assess_risk(message.data)
        elif message.type == MessageType.DECISION_MAKING:
            return await self._make_decision(message.data)
        elif message.type == MessageType.STATUS_QUERY:
            return self._get_status()
        else:
            raise ValueError(f"未知消息类型: {message.type}")
    
    async def _analyze_scenario(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """场景分析推理"""
        # 模拟推理过程
        await asyncio.sleep(0.1)  # 模拟计算时间
        
        scenario_type = data.get('scenario_type', 'unknown')
        vehicle_count = data.get('vehicle_count', 0)
        
        analysis = {
            "scenario_understanding": f"检测到{scenario_type}场景，包含{vehicle_count}辆车",
            "complexity_score": min(vehicle_count * 0.1, 1.0),
            "attention_points": ["车辆间距", "速度变化", "路径预测"],
            "confidence": 0.85
        }
        
        return analysis
    
    async def _assess_risk(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """风险评估推理"""
        await asyncio.sleep(0.05)  # 模拟计算时间
        
        traditional_risk = data.get('traditional_risk', 0.5)
        scenario_data = data.get('scenario_data', {})
        
        # 简单的风险融合
        llm_adjustment = 0.1 if 'dangerous' in str(scenario_data) else -0.1
        fused_risk = max(0, min(1, traditional_risk + llm_adjustment))
        
        return {
            "fused_risk_score": fused_risk,
            "risk_factors": ["距离过近", "速度差异大"],
            "mitigation_suggestions": ["保持安全距离", "减速行驶"],
            "confidence": 0.9
        }
    
    async def _make_decision(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """决策生成推理"""
        await asyncio.sleep(0.08)  # 模拟计算时间
        
        risk_level = data.get('risk_level', 'medium')
        
        if risk_level == 'high':
            action = 'decelerate'
            confidence = 0.95
        elif risk_level == 'low':
            action = 'maintain'
            confidence = 0.8
        else:
            action = 'monitor'
            confidence = 0.85
        
        return {
            "recommended_action": action,
            "confidence": confidence,
            "reasoning": f"基于{risk_level}风险等级的决策",
            "alternatives": ["emergency_brake", "change_lane"]
        }
    
    def _get_status(self) -> Dict[str, Any]:
        """获取系统状态"""
        return {
            "queue_size": self.message_queue.qsize(),
            "cache_stats": {
                "size": len(self.cache.cache),
                "capacity": self.cache.capacity
            },
            "performance": self.monitor.get_stats(),
            "worker_count": len(self.worker_tasks),
            "running": self.running
        }
    
    async def _cleanup_results(self) -> None:
        """清理过期结果"""
        current_time = time.time()
        expired_ids = []
        
        for msg_id, result in self.result_store.items():
            if current_time - result.timestamp > 300:  # 5分钟过期
                expired_ids.append(msg_id)
        
        for msg_id in expired_ids:
            del self.result_store[msg_id]
        
        if expired_ids:
            self.logger.info(f"清理了 {len(expired_ids)} 个过期结果")

# 全局推理引擎实例
_inference_engine = None

async def get_inference_engine(max_workers: int = 4) -> HighPerformanceInferenceEngine:
    """获取全局推理引擎实例"""
    global _inference_engine
    
    if _inference_engine is None:
        _inference_engine = HighPerformanceInferenceEngine(max_workers=max_workers)
        await _inference_engine.start()
    
    return _inference_engine

async def cleanup_inference_engine():
    """清理全局推理引擎"""
    global _inference_engine
    
    if _inference_engine is not None:
        await _inference_engine.stop()
        _inference_engine = None
