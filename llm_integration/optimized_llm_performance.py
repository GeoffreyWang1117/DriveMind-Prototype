# 🤖 LLM实时建议系统开发计划

## 📊 项目现状分析

### ✅ 已完成基础架构
1. **实时LLM建议系统核心模块** (`realtime_llm_advisory_v2.py`)
   - NC Field数据处理器：处理风险场数据并提取关键特征
   - LLM建议生成器：支持Ollama本地模型和模板降级
   - 实时性能优化：平均响应时间控制在5秒内
   - 多层次建议生成：风险分析→建议类型→具体行动

2. **集成框架** (`integrated_llm_nc_field_advisor.py`)
   - 完整集成NC Field + 传统风险 + LLM建议的架构
   - 组件状态监控和降级策略
   - 性能监控和统计分析
   - 可扩展的模块化设计

3. **基础能力验证**
   - ✅ 演示成功运行，生成了多种场景的建议
   - ✅ 风险等级自动识别（low/medium/high/critical）
   - ✅ 建议类型智能分类（速度控制/跟车距离/一般警示）
   - ✅ 行动建议优先级排序

### 🎯 核心优势
- **数据驱动**: 基于NC Field真实风险数据，不是简单规则
- **智能理解**: LLM能理解复杂场景并生成自然语言建议
- **实时响应**: 平均5秒内完成分析和建议生成
- **降级机制**: 系统组件故障时仍能提供基础建议

## 🚀 Phase 2 开发重点：实时性优化

### 🎯 目标：将响应时间从5秒降低到200ms以内

#### 1. LLM推理优化
```python
# 当前瓶颈分析：
- Ollama本地模型响应时间：3-5秒
- 网络超时导致降级：频繁发生
- 模板匹配性能：优秀(<10ms)

# 优化策略：
1. 模型量化和加速
2. 预计算常见场景响应
3. 异步并行处理
4. 智能缓存机制
```

#### 实现方案
<function_calls>
<invoke name="create_file">
<parameter name="content">#!/usr/bin/env python3
"""
LLM实时性能优化模块 - Phase 2
Real-time Performance Optimization for LLM Advisory System

目标：将响应时间从5秒优化到200ms以内
"""

import asyncio
import time
import numpy as np
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
import hashlib
import pickle
from collections import defaultdict
import threading
from concurrent.futures import ThreadPoolExecutor

class ScenarioCache:
    """场景缓存系统 - 预计算常见驾驶场景的建议"""
    
    def __init__(self, max_cache_size: int = 1000):
        self.cache = {}
        self.access_count = defaultdict(int)
        self.max_cache_size = max_cache_size
        
        # 预热常见场景
        self._precompute_common_scenarios()
        
    def _precompute_common_scenarios(self):
        """预计算常见场景"""
        
        common_scenarios = [
            # 高风险场景
            {
                "risk_pattern": "high_front_risk",
                "response": {
                    "message": "前方存在高风险，立即减速并增加跟车距离",
                    "reasoning": "前方车辆距离过近，碰撞风险较高",
                    "urgency": "high",
                    "actions": ["立即减速", "增加跟车距离", "准备紧急制动"]
                }
            },
            # 中风险场景
            {
                "risk_pattern": "medium_multi_vehicle",
                "response": {
                    "message": "周围车辆较多，建议保持警惕并适当调整速度",
                    "reasoning": "多车辆环境存在潜在风险",
                    "urgency": "medium",
                    "actions": ["保持警惕", "适当调整速度", "观察周围动态"]
                }
            },
            # 低风险场景
            {
                "risk_pattern": "low_normal_driving",
                "response": {
                    "message": "当前驾驶环境良好，保持正常驾驶状态",
                    "reasoning": "风险水平较低，交通状况正常",
                    "urgency": "low",
                    "actions": ["保持当前状态", "继续观察环境"]
                }
            }
        ]
        
        for scenario in common_scenarios:
            self.cache[scenario["risk_pattern"]] = scenario["response"]
    
    def get_scenario_key(self, nc_field_data: Dict, traditional_risk: Dict) -> str:
        """生成场景特征键"""
        
        # 提取关键特征
        max_risk = nc_field_data.get("max_risk", 0.0)
        mean_risk = nc_field_data.get("mean_risk", 0.0)
        ttc = traditional_risk.get("min_ttc", float("inf"))
        hotspot_count = len(nc_field_data.get("hotspot_analysis", []))
        
        # 量化场景特征
        risk_level = "high" if max_risk > 0.7 else "medium" if max_risk > 0.3 else "low"
        ttc_level = "critical" if ttc < 2 else "warning" if ttc < 4 else "safe"
        hotspot_level = "many" if hotspot_count > 2 else "some" if hotspot_count > 0 else "none"
        
        return f"{risk_level}_{ttc_level}_{hotspot_level}"
    
    def get_cached_response(self, scenario_key: str) -> Optional[Dict]:
        """获取缓存的响应"""
        
        if scenario_key in self.cache:
            self.access_count[scenario_key] += 1
            return self.cache[scenario_key].copy()
        
        # 尝试模糊匹配
        for cached_key, response in self.cache.items():
            if self._is_similar_scenario(scenario_key, cached_key):
                return self._adapt_cached_response(response, scenario_key)
        
        return None
    
    def cache_response(self, scenario_key: str, response: Dict):
        """缓存新响应"""
        
        if len(self.cache) >= self.max_cache_size:
            # 移除最少使用的缓存
            least_used = min(self.access_count.items(), key=lambda x: x[1])[0]
            del self.cache[least_used]
            del self.access_count[least_used]
        
        self.cache[scenario_key] = response
        self.access_count[scenario_key] = 1
    
    def _is_similar_scenario(self, key1: str, key2: str) -> bool:
        """判断场景相似性"""
        
        parts1 = key1.split("_")
        parts2 = key2.split("_")
        
        # 至少有2个特征相同
        matches = sum(1 for p1, p2 in zip(parts1, parts2) if p1 == p2)
        return matches >= 2
    
    def _adapt_cached_response(self, cached_response: Dict, scenario_key: str) -> Dict:
        """适配缓存响应到当前场景"""
        
        adapted = cached_response.copy()
        
        # 根据场景调整置信度
        if "high" in scenario_key:
            adapted["urgency"] = "high"
        elif "medium" in scenario_key:
            adapted["urgency"] = "medium"
        else:
            adapted["urgency"] = "low"
        
        return adapted

class FastLLMProcessor:
    """快速LLM处理器 - 优化推理速度"""
    
    def __init__(self):
        self.scenario_cache = ScenarioCache()
        self.executor = ThreadPoolExecutor(max_workers=2)
        
        # 性能监控
        self.performance_stats = {
            "cache_hits": 0,
            "cache_misses": 0,
            "llm_calls": 0,
            "avg_response_time": 0.0
        }
    
    async def fast_generate_advice(self, 
                                 nc_field_data: Dict,
                                 traditional_risk: Dict,
                                 vehicle_state: Dict) -> Dict:
        """快速生成建议"""
        
        start_time = time.time()
        
        # 1. 尝试缓存命中 (目标: <5ms)
        scenario_key = self.scenario_cache.get_scenario_key(nc_field_data, traditional_risk)
        cached_response = self.scenario_cache.get_cached_response(scenario_key)
        
        if cached_response:
            self.performance_stats["cache_hits"] += 1
            
            # 轻微定制化
            customized = self._customize_cached_response(
                cached_response, nc_field_data, vehicle_state
            )
            
            response_time = time.time() - start_time
            self._update_performance_stats(response_time)
            
            print(f"⚡ 缓存命中 (耗时: {response_time*1000:.1f}ms)")
            return customized
        
        # 2. 缓存未命中，并行处理 (目标: <200ms)
        self.performance_stats["cache_misses"] += 1
        
        # 并行任务
        tasks = [
            self._quick_risk_assessment(nc_field_data, traditional_risk),
            self._generate_template_advice(nc_field_data, traditional_risk),
            self._async_llm_call(nc_field_data, traditional_risk, vehicle_state)
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 3. 智能合并结果
        merged_advice = self._intelligent_merge_results(results, scenario_key)
        
        # 4. 缓存新结果
        self.scenario_cache.cache_response(scenario_key, merged_advice)
        
        response_time = time.time() - start_time
        self._update_performance_stats(response_time)
        
        print(f"🔄 新建议生成 (耗时: {response_time*1000:.1f}ms)")
        return merged_advice
    
    async def _quick_risk_assessment(self, nc_field_data: Dict, traditional_risk: Dict) -> Dict:
        """快速风险评估"""
        
        max_risk = nc_field_data.get("max_risk", 0.0)
        ttc = traditional_risk.get("min_ttc", float("inf"))
        
        # 快速风险分类
        if max_risk > 0.8 or ttc < 2.0:
            risk_level = "critical"
            urgency = "critical"
        elif max_risk > 0.6 or ttc < 3.0:
            risk_level = "high"
            urgency = "high"
        elif max_risk > 0.3 or ttc < 5.0:
            risk_level = "medium"
            urgency = "medium"
        else:
            risk_level = "low"
            urgency = "low"
        
        return {
            "type": "risk_assessment",
            "risk_level": risk_level,
            "urgency": urgency,
            "confidence": 0.9
        }
    
    async def _generate_template_advice(self, nc_field_data: Dict, traditional_risk: Dict) -> Dict:
        """生成模板建议"""
        
        max_risk = nc_field_data.get("max_risk", 0.0)
        hotspots = nc_field_data.get("hotspot_analysis", [])
        
        # 模板匹配
        if max_risk > 0.8:
            message = "检测到高风险情况，立即采取预防措施"
            actions = ["立即减速", "增加安全距离", "准备紧急避让"]
        elif any("前方" in spot.get("description", "") for spot in hotspots):
            message = "前方车辆存在风险，建议调整跟车距离"
            actions = ["适当减速", "增加跟车距离", "保持警惕"]
        elif max_risk > 0.3:
            message = "存在一定风险，建议提高注意力"
            actions = ["保持警惕", "观察周围环境", "准备应对"]
        else:
            message = "当前环境相对安全，保持正常驾驶"
            actions = ["保持当前状态", "继续观察"]
        
        return {
            "type": "template_advice",
            "message": message,
            "actions": actions,
            "reasoning": "基于风险模式匹配的快速建议",
            "confidence": 0.8
        }
    
    async def _async_llm_call(self, nc_field_data: Dict, traditional_risk: Dict, vehicle_state: Dict) -> Dict:
        """异步LLM调用"""
        
        try:
            # 设置更短的超时时间
            loop = asyncio.get_event_loop()
            
            # 在独立线程中执行LLM调用
            future = loop.run_in_executor(
                self.executor,
                self._blocking_llm_call,
                nc_field_data, traditional_risk, vehicle_state
            )
            
            # 设置200ms超时
            result = await asyncio.wait_for(future, timeout=0.2)
            self.performance_stats["llm_calls"] += 1
            
            return {
                "type": "llm_advice",
                "result": result,
                "confidence": 0.9
            }
            
        except asyncio.TimeoutError:
            return {
                "type": "llm_timeout",
                "message": "LLM响应超时，使用快速模板",
                "confidence": 0.6
            }
        except Exception as e:
            return {
                "type": "llm_error",
                "error": str(e),
                "confidence": 0.5
            }
    
    def _blocking_llm_call(self, nc_field_data: Dict, traditional_risk: Dict, vehicle_state: Dict) -> Dict:
        """阻塞式LLM调用"""
        
        # 这里可以集成更快的LLM模型或API
        # 当前使用简化模拟
        time.sleep(0.1)  # 模拟快速LLM响应
        
        max_risk = nc_field_data.get("max_risk", 0.0)
        
        if max_risk > 0.7:
            return {
                "message": "高风险检测，建议立即减速并保持安全距离",
                "reasoning": "基于风险场分析，当前存在碰撞风险",
                "actions": ["立即减速", "增加跟车距离", "提高警惕"]
            }
        else:
            return {
                "message": "当前风险可控，建议保持正常驾驶并注意观察",
                "reasoning": "风险水平在可接受范围内",
                "actions": ["保持当前状态", "继续观察环境"]
            }
    
    def _intelligent_merge_results(self, results: List, scenario_key: str) -> Dict:
        """智能合并多个结果"""
        
        risk_assessment = None
        template_advice = None
        llm_advice = None
        
        # 分离不同类型的结果
        for result in results:
            if isinstance(result, dict):
                if result.get("type") == "risk_assessment":
                    risk_assessment = result
                elif result.get("type") == "template_advice":
                    template_advice = result
                elif result.get("type") == "llm_advice":
                    llm_advice = result
        
        # 确定主要建议来源
        if llm_advice and llm_advice.get("confidence", 0) > 0.8:
            # LLM建议可用且质量高
            main_advice = llm_advice["result"]
            confidence = 0.9
            source = "llm"
        elif template_advice:
            # 使用模板建议
            main_advice = template_advice
            confidence = 0.8
            source = "template"
        else:
            # 降级到基础建议
            main_advice = {
                "message": "系统正在分析，请保持安全驾驶",
                "reasoning": "系统处理中的临时建议",
                "actions": ["保持警惕", "正常驾驶"]
            }
            confidence = 0.6
            source = "fallback"
        
        # 融合风险评估
        if risk_assessment:
            urgency = risk_assessment.get("urgency", "medium")
        else:
            urgency = "medium"
        
        return {
            "message": main_advice.get("message", "保持安全驾驶"),
            "reasoning": main_advice.get("reasoning", "基于当前分析"),
            "urgency": urgency,
            "confidence": confidence,
            "suggested_actions": main_advice.get("actions", ["保持警惕"]),
            "source": source,
            "scenario_key": scenario_key
        }
    
    def _customize_cached_response(self, cached: Dict, nc_field_data: Dict, vehicle_state: Dict) -> Dict:
        """定制化缓存响应"""
        
        customized = cached.copy()
        
        # 根据当前数据微调
        speed = vehicle_state.get("speed", 60)
        if speed > 80:
            customized["message"] += "，注意当前车速较高"
        
        max_risk = nc_field_data.get("max_risk", 0.0)
        if max_risk > 0.9:
            customized["urgency"] = "critical"
        
        customized["confidence"] = 0.85  # 缓存响应置信度略低
        customized["source"] = "cache"
        
        return customized
    
    def _update_performance_stats(self, response_time: float):
        """更新性能统计"""
        
        # 指数移动平均
        alpha = 0.1
        if self.performance_stats["avg_response_time"] == 0:
            self.performance_stats["avg_response_time"] = response_time
        else:
            self.performance_stats["avg_response_time"] = (
                alpha * response_time + 
                (1 - alpha) * self.performance_stats["avg_response_time"]
            )
    
    def get_performance_summary(self) -> Dict:
        """获取性能摘要"""
        
        total_requests = self.performance_stats["cache_hits"] + self.performance_stats["cache_misses"]
        cache_hit_rate = (
            self.performance_stats["cache_hits"] / total_requests 
            if total_requests > 0 else 0.0
        )
        
        return {
            "cache_hit_rate": cache_hit_rate,
            "avg_response_time_ms": self.performance_stats["avg_response_time"] * 1000,
            "total_requests": total_requests,
            "llm_calls": self.performance_stats["llm_calls"],
            "performance_grade": self._calculate_performance_grade()
        }
    
    def _calculate_performance_grade(self) -> str:
        """计算性能等级"""
        
        avg_time_ms = self.performance_stats["avg_response_time"] * 1000
        
        if avg_time_ms < 50:
            return "A+ (优秀)"
        elif avg_time_ms < 100:
            return "A (良好)"
        elif avg_time_ms < 200:
            return "B (达标)"
        elif avg_time_ms < 500:
            return "C (一般)"
        else:
            return "D (需要优化)"

# 集成到原有系统的优化版本
class OptimizedRealTimeLLMAdvisorySystem:
    """优化版实时LLM建议系统"""
    
    def __init__(self):
        self.fast_processor = FastLLMProcessor()
        
        print("⚡ 优化版实时LLM建议系统初始化完成")
        print("🎯 目标响应时间: <200ms")
        print("🔧 优化策略: 场景缓存 + 并行处理 + 快速模板")
    
    async def generate_optimized_advice(self, 
                                      nc_field_data: Dict,
                                      traditional_risk: Dict,
                                      vehicle_state: Dict) -> Dict:
        """生成优化的建议"""
        
        return await self.fast_processor.fast_generate_advice(
            nc_field_data, traditional_risk, vehicle_state
        )
    
    def get_optimization_report(self) -> Dict:
        """获取优化报告"""
        
        return self.fast_processor.get_performance_summary()

# 演示优化效果
async def demo_optimized_llm_advisory():
    """演示优化版LLM建议系统"""
    
    print("⚡ 启动优化版LLM建议系统演示")
    print("=" * 50)
    
    # 创建优化系统
    optimized_system = OptimizedRealTimeLLMAdvisorySystem()
    
    # 测试场景
    test_scenarios = [
        {
            "name": "高风险紧急场景",
            "nc_field_data": {"max_risk": 0.9, "mean_risk": 0.5, "hotspot_analysis": [{"description": "前方车辆附近"}]},
            "traditional_risk": {"min_ttc": 1.5},
            "vehicle_state": {"speed": 100}
        },
        {
            "name": "中风险场景",
            "nc_field_data": {"max_risk": 0.5, "mean_risk": 0.3, "hotspot_analysis": []},
            "traditional_risk": {"min_ttc": 4.0},
            "vehicle_state": {"speed": 70}
        },
        {
            "name": "重复高风险场景 (测试缓存)",
            "nc_field_data": {"max_risk": 0.9, "mean_risk": 0.5, "hotspot_analysis": [{"description": "前方车辆附近"}]},
            "traditional_risk": {"min_ttc": 1.5},
            "vehicle_state": {"speed": 100}
        }
    ]
    
    # 运行测试
    for i, scenario in enumerate(test_scenarios):
        print(f"\n📋 场景 {i+1}: {scenario['name']}")
        print("-" * 30)
        
        start_time = time.time()
        
        advice = await optimized_system.generate_optimized_advice(
            scenario["nc_field_data"],
            scenario["traditional_risk"],
            scenario["vehicle_state"]
        )
        
        total_time = time.time() - start_time
        
        print(f"💬 建议: {advice['message']}")
        print(f"⚡ 紧急程度: {advice['urgency']}")
        print(f"📊 置信度: {advice['confidence']:.1%}")
        print(f"🔧 来源: {advice['source']}")
        print(f"⏱️ 响应时间: {total_time*1000:.1f}ms")
        
        await asyncio.sleep(0.5)
    
    # 性能报告
    print(f"\n📊 优化性能报告")
    print("-" * 30)
    report = optimized_system.get_optimization_report()
    print(f"缓存命中率: {report['cache_hit_rate']:.1%}")
    print(f"平均响应时间: {report['avg_response_time_ms']:.1f}ms")
    print(f"性能等级: {report['performance_grade']}")
    print(f"LLM调用次数: {report['llm_calls']}")

if __name__ == "__main__":
    asyncio.run(demo_optimized_llm_advisory())
