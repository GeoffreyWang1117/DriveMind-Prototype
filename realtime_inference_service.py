"""
高性能实时推理服务 - 集成消息队列和本地推理
High-Performance Real-time Inference Service
"""

import asyncio
import time
import logging
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, asdict
import json

# 导入我们的组件
from inference_engine import (
    HighPerformanceInferenceEngine, 
    MessageType, 
    MessagePriority,
    InferenceResult,
    get_inference_engine
)

class RealTimeInferenceService:
    """实时推理服务"""
    
    def __init__(self, max_workers: int = 4):
        self.max_workers = max_workers
        self.engine = None
        self.ollama_client = None
        self.logger = logging.getLogger(__name__)
        
        # 服务状态
        self.running = False
        self.stats = {
            "total_requests": 0,
            "successful_requests": 0,
            "failed_requests": 0,
            "avg_response_time": 0.0,
            "start_time": None
        }
        
        print(f"🚀 实时推理服务初始化 (工作线程: {max_workers})")
    
    async def start(self) -> bool:
        """启动服务"""
        try:
            # 启动推理引擎
            self.engine = await get_inference_engine(self.max_workers)
            
            # 尝试初始化Ollama客户端
            try:
                from optimized_ollama_client import get_ollama_client
                self.ollama_client = await get_ollama_client()
                print("✅ Ollama本地推理可用")
            except Exception as e:
                print(f"⚠️  Ollama初始化失败，将使用模拟推理: {e}")
                self.ollama_client = None
            
            self.running = True
            self.stats["start_time"] = time.time()
            
            print("🎯 实时推理服务已启动")
            return True
            
        except Exception as e:
            self.logger.error(f"服务启动失败: {e}")
            return False
    
    async def stop(self):
        """停止服务"""
        if not self.running:
            return
        
        self.running = False
        
        # 清理资源
        if self.engine:
            await self.engine.stop()
        
        if self.ollama_client:
            try:
                from optimized_ollama_client import cleanup_ollama_client
                await cleanup_ollama_client()
            except:
                pass
        
        print("🛑 实时推理服务已停止")
    
    async def analyze_scenario_realtime(self, 
                                     scenario_data: Dict[str, Any],
                                     priority: MessagePriority = MessagePriority.NORMAL,
                                     timeout: float = 5.0) -> Dict[str, Any]:
        """实时场景分析"""
        start_time = time.time()
        
        try:
            # 提交到推理引擎
            result = await self.engine.submit_and_wait(
                MessageType.SCENARIO_ANALYSIS,
                scenario_data,
                priority,
                timeout
            )
            
            if result and result.success:
                # 如果有Ollama客户端，使用LLM增强分析
                if self.ollama_client:
                    enhanced_result = await self._enhance_with_llm(
                        result.result, 
                        scenario_data, 
                        "scenario_analysis"
                    )
                    result.result.update(enhanced_result)
                
                self._update_stats(True, time.time() - start_time)
                return {
                    "success": True,
                    "analysis": result.result,
                    "processing_time": result.processing_time,
                    "enhanced": self.ollama_client is not None
                }
            else:
                self._update_stats(False, time.time() - start_time)
                return {
                    "success": False,
                    "error": result.error if result else "推理超时",
                    "processing_time": time.time() - start_time
                }
                
        except Exception as e:
            self._update_stats(False, time.time() - start_time)
            return {
                "success": False,
                "error": str(e),
                "processing_time": time.time() - start_time
            }
    
    async def assess_risk_realtime(self,
                                 scenario_data: Dict[str, Any],
                                 traditional_risk: Dict[str, Any],
                                 priority: MessagePriority = MessagePriority.HIGH,
                                 timeout: float = 3.0) -> Dict[str, Any]:
        """实时风险评估"""
        start_time = time.time()
        
        try:
            # 准备数据
            risk_data = {
                "scenario_data": scenario_data,
                "traditional_risk": traditional_risk
            }
            
            result = await self.engine.submit_and_wait(
                MessageType.RISK_ASSESSMENT,
                risk_data,
                priority,
                timeout
            )
            
            if result and result.success:
                # LLM增强风险评估
                if self.ollama_client:
                    enhanced_result = await self._enhance_with_llm(
                        result.result,
                        risk_data,
                        "risk_assessment"
                    )
                    result.result.update(enhanced_result)
                
                self._update_stats(True, time.time() - start_time)
                return {
                    "success": True,
                    "risk_assessment": result.result,
                    "processing_time": result.processing_time,
                    "enhanced": self.ollama_client is not None
                }
            else:
                self._update_stats(False, time.time() - start_time)
                return {
                    "success": False,
                    "error": result.error if result else "风险评估超时",
                    "processing_time": time.time() - start_time
                }
                
        except Exception as e:
            self._update_stats(False, time.time() - start_time)
            return {
                "success": False,
                "error": str(e),
                "processing_time": time.time() - start_time
            }
    
    async def make_decision_realtime(self,
                                   scenario_data: Dict[str, Any],
                                   risk_assessment: Dict[str, Any],
                                   priority: MessagePriority = MessagePriority.EMERGENCY,
                                   timeout: float = 2.0) -> Dict[str, Any]:
        """实时决策生成"""
        start_time = time.time()
        
        try:
            decision_data = {
                "scenario_data": scenario_data,
                "risk_assessment": risk_assessment
            }
            
            result = await self.engine.submit_and_wait(
                MessageType.DECISION_MAKING,
                decision_data,
                priority,
                timeout
            )
            
            if result and result.success:
                # LLM增强决策
                if self.ollama_client:
                    enhanced_result = await self._enhance_with_llm(
                        result.result,
                        decision_data,
                        "decision_making"
                    )
                    result.result.update(enhanced_result)
                
                self._update_stats(True, time.time() - start_time)
                return {
                    "success": True,
                    "decision": result.result,
                    "processing_time": result.processing_time,
                    "enhanced": self.ollama_client is not None
                }
            else:
                self._update_stats(False, time.time() - start_time)
                return {
                    "success": False,
                    "error": result.error if result else "决策生成超时",
                    "processing_time": time.time() - start_time
                }
                
        except Exception as e:
            self._update_stats(False, time.time() - start_time)
            return {
                "success": False,
                "error": str(e),
                "processing_time": time.time() - start_time
            }
    
    async def _enhance_with_llm(self, 
                              base_result: Dict[str, Any],
                              input_data: Dict[str, Any],
                              task_type: str) -> Dict[str, Any]:
        """使用LLM增强分析结果"""
        if not self.ollama_client:
            return {}
        
        try:
            # 构建LLM提示
            messages = self._build_llm_messages(base_result, input_data, task_type)
            
            # 调用Ollama
            llm_result = await self.ollama_client.generate_response(
                messages, 
                max_tokens=200,  # 限制token数以提高速度
                temperature=0.1   # 降低温度以获得更确定的结果
            )
            
            if llm_result.get("success"):
                return {
                    "llm_enhanced": True,
                    "llm_analysis": llm_result["content"],
                    "llm_processing_time": llm_result["processing_time"],
                    "llm_model": llm_result["model"]
                }
            else:
                return {"llm_enhanced": False, "llm_error": llm_result.get("error")}
                
        except Exception as e:
            self.logger.warning(f"LLM增强失败: {e}")
            return {"llm_enhanced": False, "llm_error": str(e)}
    
    def _build_llm_messages(self, 
                          base_result: Dict[str, Any],
                          input_data: Dict[str, Any],
                          task_type: str) -> List[Dict[str, str]]:
        """构建LLM消息"""
        
        if task_type == "scenario_analysis":
            system_prompt = "你是自动驾驶场景分析专家。基于数据分析结果，提供简洁的场景理解和关键风险点。回答要专业、简短。"
            user_prompt = f"场景数据: {json.dumps(input_data, ensure_ascii=False)}\n分析结果: {json.dumps(base_result, ensure_ascii=False)}\n请提供场景理解和风险提示："
            
        elif task_type == "risk_assessment":
            system_prompt = "你是自动驾驶安全专家。基于风险评估结果，确定最终风险等级和建议措施。回答要明确、简短。"
            user_prompt = f"风险数据: {json.dumps(input_data, ensure_ascii=False)}\n评估结果: {json.dumps(base_result, ensure_ascii=False)}\n请确定风险等级和安全建议："
            
        elif task_type == "decision_making":
            system_prompt = "你是自动驾驶决策专家。基于场景和风险分析，给出最优驾驶行为。回答要果断、简短。"
            user_prompt = f"决策数据: {json.dumps(input_data, ensure_ascii=False)}\n初步决策: {json.dumps(base_result, ensure_ascii=False)}\n请给出最终驾驶行为建议："
            
        else:
            system_prompt = "你是自动驾驶专家。"
            user_prompt = f"数据: {json.dumps(input_data, ensure_ascii=False)}\n结果: {json.dumps(base_result, ensure_ascii=False)}"
        
        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
    
    def _update_stats(self, success: bool, processing_time: float):
        """更新统计信息"""
        self.stats["total_requests"] += 1
        
        if success:
            self.stats["successful_requests"] += 1
        else:
            self.stats["failed_requests"] += 1
        
        # 更新平均响应时间
        total_time = self.stats["avg_response_time"] * (self.stats["total_requests"] - 1)
        self.stats["avg_response_time"] = (total_time + processing_time) / self.stats["total_requests"]
    
    def get_service_stats(self) -> Dict[str, Any]:
        """获取服务统计信息"""
        uptime = time.time() - self.stats["start_time"] if self.stats["start_time"] else 0
        
        base_stats = {
            "service_status": "running" if self.running else "stopped",
            "uptime_seconds": uptime,
            "requests_per_second": self.stats["total_requests"] / max(uptime, 1),
            "success_rate": (
                self.stats["successful_requests"] / max(self.stats["total_requests"], 1) * 100
            ),
            **self.stats
        }
        
        # 添加引擎统计
        if self.engine:
            engine_stats = self.engine._get_status()
            base_stats["engine_stats"] = engine_stats
        
        # 添加Ollama统计
        if self.ollama_client:
            model_info = self.ollama_client.get_model_info()
            base_stats["ollama_stats"] = model_info
        
        return base_stats
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        health_status = {
            "service": self.running,
            "engine": self.engine is not None,
            "ollama": self.ollama_client is not None,
            "timestamp": time.time()
        }
        
        # 引擎健康检查
        if self.engine:
            try:
                engine_result = await self.engine.submit_and_wait(
                    MessageType.STATUS_QUERY,
                    {},
                    MessagePriority.LOW,
                    timeout=5.0
                )
                health_status["engine_healthy"] = engine_result.success if engine_result else False
            except:
                health_status["engine_healthy"] = False
        
        # Ollama健康检查
        if self.ollama_client:
            try:
                ollama_health = await self.ollama_client.health_check()
                health_status["ollama_healthy"] = ollama_health.get("healthy", False)
                health_status["ollama_response_time"] = ollama_health.get("response_time", 0)
            except:
                health_status["ollama_healthy"] = False
        
        health_status["overall_healthy"] = all([
            health_status["service"],
            health_status["engine"],
            health_status.get("engine_healthy", True),
            health_status.get("ollama_healthy", True) or not self.ollama_client
        ])
        
        return health_status

# 全局服务实例
_inference_service = None

async def get_inference_service(max_workers: int = 4) -> RealTimeInferenceService:
    """获取全局推理服务实例"""
    global _inference_service
    
    if _inference_service is None:
        _inference_service = RealTimeInferenceService(max_workers)
        success = await _inference_service.start()
        if not success:
            raise RuntimeError("推理服务启动失败")
    
    return _inference_service

async def cleanup_inference_service():
    """清理全局推理服务"""
    global _inference_service
    
    if _inference_service is not None:
        await _inference_service.stop()
        _inference_service = None
