"""
优化的Ollama本地推理客户端
Optimized Ollama Local Inference Client
"""

import asyncio
import aiohttp
import time
import json
import logging
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from enum import Enum
import threading
from concurrent.futures import ThreadPoolExecutor

class ModelSize(Enum):
    """模型大小分类"""
    SMALL = "small"    # < 2B 参数 (gemma2:2b, llama3.2:3b)
    MEDIUM = "medium"  # 2B-8B 参数 (llama3:8b)
    LARGE = "large"    # > 8B 参数 (gpt-oss:20b)

@dataclass
class ModelConfig:
    """模型配置"""
    name: str
    size: ModelSize
    context_length: int
    max_tokens: int
    temperature: float
    estimated_speed: float  # tokens/second

class OptimizedOllamaClient:
    """优化的Ollama客户端"""
    
    def __init__(self, base_url: str = "http://localhost:11434"):
        self.base_url = base_url
        self.logger = logging.getLogger(__name__)
        
        # 可用模型配置
        self.model_configs = {
            "gemma2:2b": ModelConfig("gemma2:2b", ModelSize.SMALL, 2048, 256, 0.3, 50.0),
            "llama3.2:latest": ModelConfig("llama3.2:latest", ModelSize.SMALL, 2048, 256, 0.3, 45.0),
            "llama3:latest": ModelConfig("llama3:latest", ModelSize.MEDIUM, 4096, 512, 0.3, 25.0),
            "gpt-oss:latest": ModelConfig("gpt-oss:latest", ModelSize.LARGE, 8192, 1024, 0.3, 10.0),
        }
        
        # 连接池配置
        self.connector = aiohttp.TCPConnector(
            limit=10,  # 最大连接数
            limit_per_host=5,  # 每个主机最大连接数
            keepalive_timeout=30,
            enable_cleanup_closed=True
        )
        
        self.session = None
        self.available_models = []
        self.active_model = None
        self.model_loaded = False
        
        # 性能优化配置
        self.optimization_settings = {
            "small_model": {
                "num_ctx": 2048,
                "num_batch": 512,
                "num_gpu_layers": -1,  # 全部GPU加速
                "num_thread": 4,
                "repeat_penalty": 1.1
            },
            "medium_model": {
                "num_ctx": 4096,
                "num_batch": 256,
                "num_gpu_layers": -1,
                "num_thread": 6,
                "repeat_penalty": 1.1
            },
            "large_model": {
                "num_ctx": 4096,  # 限制上下文以提高速度
                "num_batch": 128,
                "num_gpu_layers": 32,  # 部分GPU加速
                "num_thread": 8,
                "repeat_penalty": 1.1
            }
        }
    
    async def __aenter__(self):
        """异步上下文管理器入口"""
        await self.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.cleanup()
    
    async def initialize(self) -> bool:
        """初始化客户端"""
        try:
            # 创建HTTP会话
            timeout = aiohttp.ClientTimeout(total=60, connect=10)
            self.session = aiohttp.ClientSession(
                connector=self.connector,
                timeout=timeout
            )
            
            # 检查Ollama服务状态
            await self._check_service()
            
            # 获取可用模型
            await self._get_available_models()
            
            # 选择最优模型
            await self._select_optimal_model()
            
            print(f"✅ Ollama客户端初始化成功")
            print(f"   服务地址: {self.base_url}")
            print(f"   可用模型: {len(self.available_models)}")
            print(f"   当前模型: {self.active_model}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Ollama客户端初始化失败: {e}")
            return False
    
    async def cleanup(self):
        """清理资源"""
        if self.session:
            await self.session.close()
    
    async def _check_service(self):
        """检查Ollama服务状态"""
        try:
            async with self.session.get(f"{self.base_url}/api/tags") as response:
                if response.status != 200:
                    raise ConnectionError(f"Ollama服务不可用 (状态码: {response.status})")
        except Exception as e:
            raise ConnectionError(f"无法连接到Ollama服务: {e}")
    
    async def _get_available_models(self):
        """获取可用模型列表"""
        try:
            async with self.session.get(f"{self.base_url}/api/tags") as response:
                data = await response.json()
                models = data.get('models', [])
                self.available_models = [model['name'] for model in models]
                
        except Exception as e:
            self.logger.error(f"获取模型列表失败: {e}")
            self.available_models = []
    
    async def _select_optimal_model(self):
        """选择最优模型"""
        # 优先级：速度 > 质量，适合实时推理
        priority_order = [
            "gemma2:2b",           # 最快的小模型
            "llama3.2:latest",     # 次快的小模型
            "llama3:latest",       # 中等大小，平衡性能
            "gpt-oss:latest"       # 大模型，质量最好但最慢
        ]
        
        for model_name in priority_order:
            if any(model_name in available for available in self.available_models):
                # 找到匹配的模型
                matched_model = next(
                    available for available in self.available_models 
                    if model_name in available
                )
                self.active_model = matched_model
                break
        
        if not self.active_model and self.available_models:
            # 如果没有匹配的优先模型，使用第一个可用模型
            self.active_model = self.available_models[0]
        
        if self.active_model:
            await self._warm_up_model()
    
    async def _warm_up_model(self):
        """预热模型"""
        try:
            print(f"🔥 预热模型: {self.active_model}")
            
            # 发送一个简单的预热请求
            warm_up_payload = {
                "model": self.active_model,
                "messages": [
                    {"role": "user", "content": "Hello"}
                ],
                "stream": False,
                "options": self._get_model_options()
            }
            
            start_time = time.time()
            async with self.session.post(
                f"{self.base_url}/api/chat",
                json=warm_up_payload,
                timeout=aiohttp.ClientTimeout(total=30)
            ) as response:
                if response.status == 200:
                    warm_up_time = time.time() - start_time
                    self.model_loaded = True
                    print(f"   预热完成，耗时: {warm_up_time:.2f}s")
                else:
                    print(f"   预热失败: {response.status}")
                    
        except Exception as e:
            self.logger.warning(f"模型预热失败: {e}")
    
    def _get_model_options(self) -> Dict[str, Any]:
        """获取模型优化选项"""
        # 根据模型名称确定配置类型
        for model_name, config in self.model_configs.items():
            if model_name in self.active_model:
                if config.size == ModelSize.SMALL:
                    return self.optimization_settings["small_model"]
                elif config.size == ModelSize.MEDIUM:
                    return self.optimization_settings["medium_model"]
                else:
                    return self.optimization_settings["large_model"]
        
        # 默认配置
        return self.optimization_settings["medium_model"]
    
    async def generate_response(self, 
                              messages: List[Dict[str, str]], 
                              max_tokens: int = 256,
                              temperature: float = 0.3) -> Dict[str, Any]:
        """生成响应"""
        if not self.session or not self.active_model:
            raise RuntimeError("Ollama客户端未初始化")
        
        # 构建请求
        payload = {
            "model": self.active_model,
            "messages": messages,
            "stream": False,
            "options": {
                **self._get_model_options(),
                "temperature": temperature,
                "num_predict": max_tokens
            }
        }
        
        start_time = time.time()
        
        try:
            async with self.session.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=aiohttp.ClientTimeout(total=45)
            ) as response:
                
                if response.status == 200:
                    result = await response.json()
                    processing_time = time.time() - start_time
                    
                    content = result.get('message', {}).get('content', '')
                    
                    return {
                        "success": True,
                        "content": content,
                        "processing_time": processing_time,
                        "model": self.active_model,
                        "tokens_generated": len(content.split()),
                        "tokens_per_second": len(content.split()) / processing_time if processing_time > 0 else 0
                    }
                else:
                    error_text = await response.text()
                    return {
                        "success": False,
                        "error": f"HTTP {response.status}: {error_text}",
                        "processing_time": time.time() - start_time
                    }
                    
        except asyncio.TimeoutError:
            return {
                "success": False,
                "error": "请求超时",
                "processing_time": time.time() - start_time
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "processing_time": time.time() - start_time
            }
    
    async def batch_generate(self, 
                           batch_messages: List[List[Dict[str, str]]], 
                           max_concurrent: int = 3) -> List[Dict[str, Any]]:
        """批量生成响应"""
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def generate_single(messages):
            async with semaphore:
                return await self.generate_response(messages)
        
        tasks = [generate_single(messages) for messages in batch_messages]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 处理异常结果
        processed_results = []
        for result in results:
            if isinstance(result, Exception):
                processed_results.append({
                    "success": False,
                    "error": str(result),
                    "processing_time": 0
                })
            else:
                processed_results.append(result)
        
        return processed_results
    
    def get_model_info(self) -> Dict[str, Any]:
        """获取模型信息"""
        if not self.active_model:
            return {"error": "无活跃模型"}
        
        # 查找模型配置
        config = None
        for model_name, model_config in self.model_configs.items():
            if model_name in self.active_model:
                config = model_config
                break
        
        return {
            "name": self.active_model,
            "loaded": self.model_loaded,
            "config": {
                "size": config.size.value if config else "unknown",
                "context_length": config.context_length if config else "unknown",
                "estimated_speed": config.estimated_speed if config else "unknown"
            },
            "optimization": self._get_model_options()
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        try:
            start_time = time.time()
            
            # 简单的健康检查请求
            test_messages = [{"role": "user", "content": "ping"}]
            result = await self.generate_response(test_messages, max_tokens=10)
            
            response_time = time.time() - start_time
            
            return {
                "healthy": result.get("success", False),
                "response_time": response_time,
                "model": self.active_model,
                "available_models": len(self.available_models),
                "details": result.get("error") if not result.get("success") else None
            }
            
        except Exception as e:
            return {
                "healthy": False,
                "error": str(e),
                "model": self.active_model
            }

# 全局客户端实例
_ollama_client = None

async def get_ollama_client() -> OptimizedOllamaClient:
    """获取全局Ollama客户端实例"""
    global _ollama_client
    
    if _ollama_client is None:
        _ollama_client = OptimizedOllamaClient()
        success = await _ollama_client.initialize()
        if not success:
            raise RuntimeError("Ollama客户端初始化失败")
    
    return _ollama_client

async def cleanup_ollama_client():
    """清理全局Ollama客户端"""
    global _ollama_client
    
    if _ollama_client is not None:
        await _ollama_client.cleanup()
        _ollama_client = None
