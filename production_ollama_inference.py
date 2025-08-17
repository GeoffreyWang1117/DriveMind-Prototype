"""
生产级Ollama推理集成 - 针对实时自动驾驶优化
Production Ollama Inference Integration for Real-time Autonomous Driving
"""

import asyncio
import aiohttp
import time
import json
import logging
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass
from enum import Enum
import threading
from concurrent.futures import ThreadPoolExecutor
import queue
import hashlib

# 配置日志
logging.basicConfig(level=logging.INFO)

class TaskPriority(Enum):
    """任务优先级"""
    EMERGENCY = 0    # 紧急制动等安全关键任务
    SAFETY = 1       # 安全相关决策
    NAVIGATION = 2   # 导航和路径规划
    ANALYSIS = 3     # 场景分析和理解
    BACKGROUND = 4   # 后台任务

@dataclass
class InferenceTask:
    """推理任务"""
    id: str
    priority: TaskPriority
    prompt: str
    system_prompt: str
    max_tokens: int
    temperature: float
    timeout: float
    callback: Optional[callable] = None
    created_at: float = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = time.time()
    
    def __lt__(self, other):
        # 优先级队列排序：优先级 > 创建时间
        if self.priority.value != other.priority.value:
            return self.priority.value < other.priority.value
        return self.created_at < other.created_at

class ProductionOllamaInference:
    """生产级Ollama推理引擎"""
    
    def __init__(self, 
                 base_url: str = "http://localhost:11434",
                 max_concurrent: int = 4,
                 queue_size: int = 1000,
                 cache_size: int = 500):
        
        self.base_url = base_url
        self.max_concurrent = max_concurrent
        self.queue_size = queue_size
        self.cache_size = cache_size
        
        # 任务队列（优先队列）
        self.task_queue = asyncio.PriorityQueue(maxsize=queue_size)
        self.result_store = {}
        
        # 响应缓存
        self.response_cache = {}
        self.cache_access_order = []
        self.cache_lock = threading.RLock()
        
        # 性能监控
        self.stats = {
            "total_requests": 0,
            "cache_hits": 0,
            "avg_response_time": 0.0,
            "active_tasks": 0,
            "errors": 0
        }
        
        # 模型配置
        self.model_name = None
        self.model_ready = False
        
        # 控制状态
        self.running = False
        self.workers = []
        self.session = None
        
        self.logger = logging.getLogger(__name__)
        
        print(f"🤖 生产级Ollama推理引擎初始化")
        print(f"   服务地址: {base_url}")
        print(f"   最大并发: {max_concurrent}")
        print(f"   队列大小: {queue_size}")
        print(f"   缓存大小: {cache_size}")
    
    async def start(self) -> bool:
        """启动推理引擎"""
        try:
            # 初始化HTTP会话
            connector = aiohttp.TCPConnector(
                limit=20,
                limit_per_host=10,
                keepalive_timeout=30
            )
            timeout = aiohttp.ClientTimeout(total=60)
            self.session = aiohttp.ClientSession(
                connector=connector,
                timeout=timeout
            )
            
            # 检查Ollama服务
            if not await self._check_service():
                await self.session.close()
                return False
            
            # 选择和预热模型
            if not await self._setup_model():
                await self.session.close()
                return False
            
            # 启动工作线程
            self.running = True
            for i in range(self.max_concurrent):
                worker = asyncio.create_task(self._worker(f"worker-{i}"))
                self.workers.append(worker)
            
            print(f"✅ Ollama推理引擎已启动")
            print(f"   使用模型: {self.model_name}")
            print(f"   工作线程: {len(self.workers)}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"推理引擎启动失败: {e}")
            return False
    
    async def stop(self):
        """停止推理引擎"""
        if not self.running:
            return
        
        self.running = False
        
        # 取消所有工作线程
        for worker in self.workers:
            worker.cancel()
        
        # 等待工作线程完成
        await asyncio.gather(*self.workers, return_exceptions=True)
        self.workers.clear()
        
        # 关闭HTTP会话
        if self.session:
            await self.session.close()
        
        print("🛑 Ollama推理引擎已停止")
    
    async def _check_service(self) -> bool:
        """检查Ollama服务状态"""
        try:
            async with self.session.get(f"{self.base_url}/api/tags") as response:
                if response.status == 200:
                    return True
                else:
                    self.logger.error(f"Ollama服务不可用: {response.status}")
                    return False
        except Exception as e:
            self.logger.error(f"无法连接Ollama服务: {e}")
            return False
    
    async def _setup_model(self) -> bool:
        """设置和预热模型"""
        try:
            # 获取可用模型
            async with self.session.get(f"{self.base_url}/api/tags") as response:
                data = await response.json()
                models = data.get("models", [])
            
            if not models:
                self.logger.error("没有可用的Ollama模型")
                return False
            
            # 选择最优模型（优先小模型，适合实时推理）
            model_priority = [
                "gemma2:2b", "llama3.2:3b", "qwen2:1.5b",  # 小模型
                "llama3:8b", "gemma2:9b",                   # 中模型
                "llama3:70b", "gpt-oss:latest"              # 大模型
            ]
            
            selected_model = None
            for preferred in model_priority:
                for model in models:
                    if preferred in model["name"]:
                        selected_model = model["name"]
                        break
                if selected_model:
                    break
            
            if not selected_model:
                selected_model = models[0]["name"]
            
            self.model_name = selected_model
            
            # 预热模型
            await self._warm_up_model()
            return True
            
        except Exception as e:
            self.logger.error(f"模型设置失败: {e}")
            return False
    
    async def _warm_up_model(self):
        """预热模型"""
        try:
            print(f"🔥 预热模型: {self.model_name}")
            
            warm_up_payload = {
                "model": self.model_name,
                "messages": [
                    {"role": "system", "content": "你是自动驾驶助手。"},
                    {"role": "user", "content": "Hello"}
                ],
                "stream": False,
                "options": {
                    "num_predict": 10,
                    "temperature": 0.1
                }
            }
            
            start_time = time.time()
            async with self.session.post(
                f"{self.base_url}/api/chat",
                json=warm_up_payload
            ) as response:
                if response.status == 200:
                    warm_up_time = time.time() - start_time
                    self.model_ready = True
                    print(f"   模型预热完成: {warm_up_time:.2f}s")
                else:
                    print(f"   模型预热失败: {response.status}")
                    
        except Exception as e:
            self.logger.warning(f"模型预热失败: {e}")
    
    def _generate_cache_key(self, system_prompt: str, user_prompt: str, 
                          max_tokens: int, temperature: float) -> str:
        """生成缓存键"""
        content = f"{system_prompt}|{user_prompt}|{max_tokens}|{temperature}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def _get_from_cache(self, cache_key: str) -> Optional[str]:
        """从缓存获取响应"""
        with self.cache_lock:
            if cache_key in self.response_cache:
                # 更新访问顺序
                if cache_key in self.cache_access_order:
                    self.cache_access_order.remove(cache_key)
                self.cache_access_order.append(cache_key)
                
                self.stats["cache_hits"] += 1
                return self.response_cache[cache_key]
            return None
    
    def _put_to_cache(self, cache_key: str, response: str):
        """添加响应到缓存"""
        with self.cache_lock:
            # 检查缓存是否已满
            if len(self.response_cache) >= self.cache_size:
                # 移除最久未使用的项
                oldest_key = self.cache_access_order.pop(0)
                del self.response_cache[oldest_key]
            
            self.response_cache[cache_key] = response
            self.cache_access_order.append(cache_key)
    
    async def submit_task(self, 
                         system_prompt: str,
                         user_prompt: str,
                         priority: TaskPriority = TaskPriority.ANALYSIS,
                         max_tokens: int = 256,
                         temperature: float = 0.3,
                         timeout: float = 10.0) -> str:
        """提交推理任务"""
        
        task = InferenceTask(
            id=hashlib.md5(f"{time.time()}{user_prompt}".encode()).hexdigest()[:8],
            priority=priority,
            prompt=user_prompt,
            system_prompt=system_prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            timeout=timeout
        )
        
        try:
            await self.task_queue.put(task)
            return task.id
        except asyncio.QueueFull:
            raise RuntimeError("推理任务队列已满")
    
    async def get_result(self, task_id: str, timeout: float = 10.0) -> Optional[Dict[str, Any]]:
        """获取推理结果"""
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            if task_id in self.result_store:
                result = self.result_store.pop(task_id)
                return result
            await asyncio.sleep(0.1)
        
        return None  # 超时
    
    async def submit_and_wait(self,
                            system_prompt: str,
                            user_prompt: str,
                            priority: TaskPriority = TaskPriority.ANALYSIS,
                            max_tokens: int = 256,
                            temperature: float = 0.3,
                            timeout: float = 10.0) -> Dict[str, Any]:
        """提交任务并等待结果"""
        task_id = await self.submit_task(
            system_prompt, user_prompt, priority, 
            max_tokens, temperature, timeout
        )
        
        result = await self.get_result(task_id, timeout)
        if result is None:
            return {
                "success": False,
                "error": "任务超时",
                "task_id": task_id
            }
        
        return result
    
    async def _worker(self, worker_name: str):
        """工作线程"""
        self.logger.info(f"推理工作线程 {worker_name} 已启动")
        
        while self.running:
            try:
                # 获取任务
                task = await asyncio.wait_for(
                    self.task_queue.get(),
                    timeout=1.0
                )
                
                # 检查任务是否超时
                if time.time() - task.created_at > task.timeout:
                    continue
                
                # 处理任务
                self.stats["active_tasks"] += 1
                start_time = time.time()
                
                result = await self._process_task(task)
                
                processing_time = time.time() - start_time
                result["processing_time"] = processing_time
                result["worker"] = worker_name
                
                # 存储结果
                self.result_store[task.id] = result
                
                # 更新统计
                self.stats["total_requests"] += 1
                self.stats["active_tasks"] -= 1
                
                # 更新平均响应时间
                total_time = self.stats["avg_response_time"] * (self.stats["total_requests"] - 1)
                self.stats["avg_response_time"] = (total_time + processing_time) / self.stats["total_requests"]
                
                self.logger.debug(f"任务 {task.id} 处理完成: {processing_time:.3f}s")
                
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                self.logger.error(f"工作线程 {worker_name} 错误: {e}")
                self.stats["errors"] += 1
        
        self.logger.info(f"推理工作线程 {worker_name} 已停止")
    
    async def _process_task(self, task: InferenceTask) -> Dict[str, Any]:
        """处理单个推理任务"""
        try:
            # 检查缓存
            cache_key = self._generate_cache_key(
                task.system_prompt, task.prompt, 
                task.max_tokens, task.temperature
            )
            
            cached_response = self._get_from_cache(cache_key)
            if cached_response:
                return {
                    "success": True,
                    "content": cached_response,
                    "cached": True,
                    "task_id": task.id
                }
            
            # 构建请求
            payload = {
                "model": self.model_name,
                "messages": [
                    {"role": "system", "content": task.system_prompt},
                    {"role": "user", "content": task.prompt}
                ],
                "stream": False,
                "options": {
                    "num_predict": task.max_tokens,
                    "temperature": task.temperature,
                    "num_ctx": 2048,  # 限制上下文以提高速度
                    "num_batch": 512,
                    "repeat_penalty": 1.1
                }
            }
            
            # 调用Ollama API
            async with self.session.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=aiohttp.ClientTimeout(total=task.timeout)
            ) as response:
                
                if response.status == 200:
                    data = await response.json()
                    content = data.get("message", {}).get("content", "")
                    
                    # 缓存响应
                    self._put_to_cache(cache_key, content)
                    
                    return {
                        "success": True,
                        "content": content,
                        "cached": False,
                        "task_id": task.id,
                        "model": self.model_name
                    }
                else:
                    error_text = await response.text()
                    return {
                        "success": False,
                        "error": f"HTTP {response.status}: {error_text}",
                        "task_id": task.id
                    }
                    
        except asyncio.TimeoutError:
            return {
                "success": False,
                "error": "推理超时",
                "task_id": task.id
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "task_id": task.id
            }
    
    def get_stats(self) -> Dict[str, Any]:
        """获取性能统计"""
        cache_hit_rate = (
            self.stats["cache_hits"] / max(self.stats["total_requests"], 1) * 100
        )
        
        return {
            **self.stats,
            "cache_hit_rate": cache_hit_rate,
            "queue_size": self.task_queue.qsize(),
            "cache_size": len(self.response_cache),
            "model_name": self.model_name,
            "model_ready": self.model_ready,
            "running": self.running
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        try:
            # 提交测试任务
            result = await self.submit_and_wait(
                "你是助手。",
                "ping",
                TaskPriority.BACKGROUND,
                max_tokens=5,
                temperature=0.1,
                timeout=5.0
            )
            
            return {
                "healthy": result.get("success", False),
                "model_ready": self.model_ready,
                "response_time": result.get("processing_time", 0),
                "stats": self.get_stats()
            }
            
        except Exception as e:
            return {
                "healthy": False,
                "error": str(e),
                "model_ready": self.model_ready
            }

# 快速推理接口函数
async def quick_scenario_analysis(inference_engine: ProductionOllamaInference,
                                scenario_data: Dict[str, Any]) -> str:
    """快速场景分析"""
    system_prompt = "你是自动驾驶场景分析专家。基于车辆数据快速识别关键风险和注意事项。回答简洁明确。"
    
    user_prompt = f"""
    场景类型: {scenario_data.get('scenario_type', 'unknown')}
    车辆数量: {scenario_data.get('vehicle_count', 0)}
    自车状态: 速度{scenario_data.get('ego_speed', 0)}km/h
    环境: {scenario_data.get('environment', {})}
    
    快速分析风险点和建议措施:
    """
    
    result = await inference_engine.submit_and_wait(
        system_prompt, user_prompt,
        TaskPriority.SAFETY,
        max_tokens=150,
        temperature=0.2,
        timeout=3.0
    )
    
    return result.get("content", "分析失败") if result.get("success") else "分析失败"

async def quick_risk_assessment(inference_engine: ProductionOllamaInference,
                              traditional_risk: float,
                              scenario_context: str) -> Tuple[str, float]:
    """快速风险评估"""
    system_prompt = "你是自动驾驶安全专家。基于传统风险值和场景，给出风险等级(低/中/高)和调整建议。"
    
    user_prompt = f"""
    传统风险值: {traditional_risk:.3f}
    场景描述: {scenario_context}
    
    风险等级和调整因子:
    """
    
    result = await inference_engine.submit_and_wait(
        system_prompt, user_prompt,
        TaskPriority.SAFETY,
        max_tokens=100,
        temperature=0.1,
        timeout=2.0
    )
    
    content = result.get("content", "") if result.get("success") else ""
    
    # 简单的风险等级解析
    if "高" in content or "危险" in content:
        risk_level = "high"
        adjustment = 1.2
    elif "低" in content or "安全" in content:
        risk_level = "low"
        adjustment = 0.8
    else:
        risk_level = "medium"
        adjustment = 1.0
    
    return risk_level, adjustment

# 全局实例
_ollama_inference = None

async def get_ollama_inference() -> ProductionOllamaInference:
    """获取全局Ollama推理实例"""
    global _ollama_inference
    
    if _ollama_inference is None:
        _ollama_inference = ProductionOllamaInference(max_concurrent=2)  # 适合开发机器
        success = await _ollama_inference.start()
        if not success:
            raise RuntimeError("Ollama推理引擎启动失败")
    
    return _ollama_inference

async def cleanup_ollama_inference():
    """清理全局Ollama推理实例"""
    global _ollama_inference
    
    if _ollama_inference is not None:
        await _ollama_inference.stop()
        _ollama_inference = None
